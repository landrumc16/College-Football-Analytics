"""Durable incident tracking for repeated deterministic refresh failures (plan A2).

This was corrected after the independent acceptance review of fee9f967.

In January 2027, ten consecutive refreshes each spent CFBD requests and then failed the same validation step with
unchanged code. The first version decided from the most recent workflow run. Its state was therefore lost across
skipped runs, cleared by any success, and blind to whether a recovery was actually published.

This version keeps one incident record, on the existing shared-ledger branch (`operations/quota-ledger`, file
`operations/refresh-incident.json`). It uses the ledger's optimistic compare-and-swap; no new branch or service is
added.

Record (after every refresh that reached the refresh job)
  * A failure with metered CFBD acquisition, at a deterministic stage (a build or validation step that runs on retained
    inputs), is keyed by:
      - the code fingerprint (Git tree IDs of src, tests, scripts, pyproject.toml and the workflow);
      - the failure signature (the failed steps and the failing test IDs).
    The first such failure is `suspected`. A second one with the same fingerprint and signature is `confirmed`, and only
    a confirmed incident suppresses. A transient failure (acquisition, checkout, runner) never opens or escalates one.
  * A run that acquired nothing (retained snapshot, quota withheld, rapid publication) changes no incident state.
  * A successful refresh that acquired moves a suspected or confirmed incident to `recovering`, with the report's
    `generated_at`.
  * A deterministic failure during recovery reopens the incident as `confirmed`.

Clear
  * A recovering incident clears only when the live site's season-report.json carries a `generated_at` at or after
    the recovery's. That readback is the publication, not the commit or a passing test.

Decide (before acquisition; the gate)
  * Acquire when:
      - a person started the run;
      - no incident is confirmed;
      - the code fingerprint changed;
      - an eligible game has not yet had its one acquisition under this incident. Eligible means overdue (expected final
        passed, no CFBD final), resolved only provisionally, or an official correction or dispute against a CFBD final;
      - a bounded probe is due: one a day, counted from the last acquisition.
  * Otherwise suppress. A suppressed run spends nothing. Monitoring continues: the gate job runs the watch keeper
    itself when it suppresses. Official finals keep publishing through rapid_publication, which makes no CFBD request.
  * A gate failure (store or API unavailable) never suppresses: it fails open for acquisition, and the quota ledger
    still bounds spending.
"""
from __future__ import annotations

import base64
import copy
import hashlib
import json
import os
import subprocess
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.error import HTTPError

ROOT = Path(__file__).resolve().parents[2]
BRANCH = "operations/quota-ledger"
PATH = "operations/refresh-incident.json"
QUOTA_PATH = "operations/cfbd-quota.json"
SITE = "https://landrumc16.github.io/College-Football-Analytics/"
CODE_PATHS = ("src", "tests", "scripts", "pyproject.toml", ".github/workflows/refresh-data.yml")
DETERMINISTIC_STEPS = ("Validate exactly the data about to be published", "Build season rankings and predictions",
                       "Verify archived forecast provenance and accuracy", "Pair the committed scenario packet with the refreshed report",
                       "Rebuild reviewed V5 Report Cards from retained history and refreshed incumbent ratings")
COMPLETION_ALLOWANCE = timedelta(hours=3, minutes=30)   # kickoff to expected final (game_completion_gate)
PROBE_INTERVAL = timedelta(hours=24)
BOTS = {"github-actions[bot]"}
KEEP_ATTEMPTS, KEEP_HISTORY = 30, 20
OPEN = ("suspected", "confirmed", "recovering")


def parse(ts):
    return datetime.fromisoformat(str(ts).replace("Z", "+00:00"))


def fingerprint(sha="HEAD", git=None):
    git = git or (lambda *a: subprocess.run(["git", *a], cwd=ROOT, check=True, capture_output=True, text=True).stdout)
    return hashlib.sha256(git("ls-tree", sha, "--", *CODE_PATHS).encode()).hexdigest()


def signature(failed_steps, failing_tests):
    return hashlib.sha256(json.dumps([sorted(failed_steps), sorted(failing_tests)]).encode()).hexdigest()


def empty():
    return {"schema_version": 1, "state": "none", "attempts": [], "history": [], "exceptions_used": []}


def _close(inc, why, now):
    summary = {k: inc.get(k) for k in ("state", "fingerprint", "signature", "failed_steps", "failing_tests", "opened_at", "recovery")}
    out = empty()
    out["history"] = (inc.get("history", []) + [{**summary, "closed_at": now.isoformat(), "closed_because": why}])[-KEEP_HISTORY:]
    out["attempts"] = inc.get("attempts", [])
    return out


def record(inc, run, now):
    """Fold one refresh-job outcome into the incident. run: {run, fingerprint, metered, conclusion, failed_steps,
    failing_tests, generated_at, inputs}."""
    inc = copy.deepcopy(inc or empty())
    deterministic = bool(run["failed_steps"]) and all(s in DETERMINISTIC_STEPS for s in run["failed_steps"])
    acquired = run["metered"] > 0
    kind = ("not-acquired" if not acquired else "succeeded" if run["conclusion"] == "success"
            else "failed-deterministic" if deterministic else "failed-transient")
    sig = signature(run["failed_steps"], run["failing_tests"])
    inc["attempts"] = (inc["attempts"] + [{"run": run["run"], "at": now.isoformat(), "outcome": kind, "metered": run["metered"],
                                           "signature": sig if kind == "failed-deterministic" else None}])[-KEEP_ATTEMPTS:]
    inc["updated_at"] = now.isoformat()
    if acquired:
        inc["last_acquired_at"] = now.isoformat()
    if kind == "succeeded" and inc["state"] in ("suspected", "confirmed"):
        inc["state"], inc["recovery"] = "recovering", {"run": run["run"], "generated_at": run.get("generated_at"), "at": now.isoformat()}
    elif kind == "failed-deterministic":
        same = inc["state"] in OPEN and inc.get("fingerprint") == run["fingerprint"] and inc.get("signature") == sig
        if not same:
            if inc["state"] in OPEN:
                used = inc.get("exceptions_used", [])
                inc = _close(inc, "superseded by a different failure", now)
                inc["exceptions_used"] = used
            inc.update(state="suspected", fingerprint=run["fingerprint"], signature=sig, failed_steps=run["failed_steps"],
                       failing_tests=run["failing_tests"][:50], opened_at=now.isoformat(), inputs=run.get("inputs"),
                       first_run=run["run"])
        else:
            inc["state"] = "confirmed"
            inc.pop("recovery", None)
        inc["last_failed_run"] = run["run"]
    return inc, kind


def readback(inc, live_generated_at, now):
    """Clear a recovering incident once the live site shows the recovered publication."""
    if inc.get("state") != "recovering" or not live_generated_at:
        return inc, False
    want = (inc.get("recovery") or {}).get("generated_at")
    if want and parse(live_generated_at) >= parse(want):
        return _close(inc, f"recovery live (generated_at {live_generated_at})", now), True
    return inc, False


def eligible(games, events, now):
    """{key: reason} for games that justify one acquisition under an incident."""
    out = {}
    official = {}
    for e in events:
        official.setdefault(e.get("game_id"), []).append(e)
    for g in games:
        gid, start = g["game_id"], g.get("start_date")
        evs = official.get(gid, [])
        if g.get("completed"):
            if any(e.get("status") in ("corrected", "disputed") or (e.get("home_score"), e.get("away_score")) !=
                   (g.get("home_score"), g.get("away_score")) for e in evs if e.get("status") not in ("withdrawn", "mismatch")):
                out[f"correction:{gid}"] = "official correction or dispute against the CFBD final"
            continue
        if not start or parse(start) + COMPLETION_ALLOWANCE > now:
            continue
        statuses = {e.get("status") for e in evs}
        if not evs or statuses <= {"withdrawn", "mismatch"}:
            out[f"overdue:{gid}"] = "expected final passed without any final"
        elif statuses & {"provisional", "disputed"} and not statuses & {"confirmed", "corrected"}:
            out[f"provisional:{gid}"] = "resolved only provisionally"
        else:
            out[f"confirmation:{gid}"] = "official final awaiting the CFBD record"
    return out


def decide(inc, current, games, events, now):
    """Returns ({"acquire": bool, "reason": str, ...}, updated incident). Every acquisition covers every game eligible at
    that moment, so a game justifies at most one acquisition until a recovery is verified live."""
    inc = copy.deepcopy(inc or empty())
    inc.setdefault("exceptions_used", [])
    fresh = {k: v for k, v in eligible(games, events, now).items() if k not in inc["exceptions_used"]}
    base = {"incident": inc.get("state"), "since": inc.get("opened_at")}

    def acquire(reason, **extra):
        inc["exceptions_used"] = sorted(set(inc["exceptions_used"]) | set(fresh))
        return {"acquire": True, "reason": reason, **base, **extra}, inc

    if current.get("event") == "workflow_dispatch" and current.get("actor") not in BOTS:
        return acquire("started by a person (owner recovery or correction)")
    if inc.get("state") != "confirmed":
        return acquire(f"no confirmed incident (state {inc.get('state')})")
    if inc.get("fingerprint") != current["fingerprint"]:
        return acquire("executable code or contracts changed since the confirmed failure")
    if fresh:
        return acquire(f"{len(fresh)} game(s) newly eligible under the incident", eligible=fresh)
    last = inc.get("last_acquired_at")
    if not last or now - parse(last) >= PROBE_INTERVAL:
        return acquire("bounded recovery probe (one a day while the incident is confirmed)")
    return {"acquire": False, "reason": "confirmed deterministic failure with unchanged code; no eligible game or probe due", **base}, inc


# ---- store and workflow integration ----------------------------------------------------------------------------------

class Store:
    """Optimistic compare-and-swap on the shared-ledger branch (the same contents API pattern as quota_client)."""

    def __init__(self, repo, token):
        self.repo, self.token = repo, token

    def api(self, path, method="GET", body=None):
        req = urllib.request.Request(f"https://api.github.com/repos/{self.repo}/{path}", method=method,
                                     data=json.dumps(body).encode() if body is not None else None,
                                     headers={"Authorization": f"Bearer {self.token}", "Accept": "application/vnd.github+json",
                                              "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.load(r)

    def read(self, path=PATH):
        try:
            row = self.api(f"contents/{path}?ref={BRANCH}")
        except HTTPError as error:
            if error.code == 404:
                return None, None
            raise
        return json.loads(base64.b64decode(row["content"])), row["sha"]

    def write(self, state, sha, message):
        body = {"message": message, "branch": BRANCH,
                "content": base64.b64encode((json.dumps(state, indent=1, sort_keys=True) + "\n").encode()).decode()}
        if sha:
            body["sha"] = sha
        try:
            self.api(f"contents/{PATH}", "PUT", body)
            return True
        except HTTPError as error:
            if error.code in (409, 422):
                return False
            raise

    def update(self, change, message, attempts=6):
        for _ in range(attempts):
            state, sha = self.read()
            new, result = change(state)
            if new == state or self.write(new, sha, message):
                return new, result
        raise RuntimeError("incident store is busy")


def tracked(season):
    games, events = {}, []
    for rel in (f"data/cfbd-{season}-games.json", f"data/cfbd-{season}-postseason.json"):
        p = ROOT / rel
        if p.exists():
            for g in json.loads(p.read_bytes()).get("games", []):
                games[g["game_id"]] = {k: g.get(k) for k in ("game_id", "start_date", "completed", "home_score", "away_score")}
    fast = ROOT / "web/public/fast-results.json"
    if fast.exists():
        events = [e for e in json.loads(fast.read_bytes()).get("events", []) if e.get("game_id") in games]
    return list(games.values()), events


def live_generated_at():
    with urllib.request.urlopen(f"{SITE}season-report.json?t={int(datetime.now().timestamp())}", timeout=20) as r:
        return json.load(r).get("generated_at")


def failing_tests(junit):
    try:
        root = ET.parse(junit).getroot()
    except (OSError, ET.ParseError):
        return []
    return sorted(f"{c.get('classname')}::{c.get('name')}" for c in root.iter("testcase")
                  if c.find("failure") is not None or c.find("error") is not None)


def _summary(text):
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            f.write(text + "\n")


def gate():
    now, store = datetime.now(timezone.utc), Store(os.environ["GITHUB_REPOSITORY"], os.environ["GITHUB_TOKEN"])
    current = {"fingerprint": fingerprint(), "event": os.environ.get("EVENT_NAME"), "actor": os.environ.get("ACTOR")}
    games, events = tracked(os.environ.get("SEASON", "2026"))
    try:
        live = live_generated_at()
    except Exception:   # readback unavailable: the incident stays open
        live = None

    def change(state):
        inc, cleared = readback(state or empty(), live, now)
        verdict, inc = decide(inc, current, games, events, now)
        return inc, {**verdict, **({"cleared": True} if cleared else {})}

    try:
        _, verdict = store.update(change, "Refresh incident: gate decision")
    except Exception as error:
        verdict = {"acquire": True, "reason": f"incident store unavailable ({type(error).__name__}); not suppressing"}
    print(json.dumps(verdict))
    _summary(f"**Repeated-failure gate:** {'acquire' if verdict['acquire'] else 'SUPPRESSED'} - {verdict['reason']}")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.write(f"acquire={'true' if verdict['acquire'] else 'false'}\n")
    return 0


def _job_steps(store, run_id):
    jobs = store.api(f"actions/runs/{run_id}/jobs")["jobs"]
    job = next((j for j in jobs if j["name"] == "refresh"), None)
    return [s["name"] for s in (job or {}).get("steps", []) if s.get("conclusion") == "failure"]


def record_main():
    now, store = datetime.now(timezone.utc), Store(os.environ["GITHUB_REPOSITORY"], os.environ["GITHUB_TOKEN"])
    run_id = os.environ["GITHUB_RUN_ID"]
    quota, _ = store.read(QUOTA_PATH)
    metered = ((quota or {}).get("runs", {}).get(run_id) or {}).get("attempts", 0)
    report = ROOT / f"data/season-{os.environ.get('SEASON', '2026')}-report.json"
    inputs = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((ROOT / "data").glob("cfbd-*-*.json"))}
    run = {"run": run_id, "fingerprint": fingerprint(), "metered": metered, "conclusion": os.environ.get("JOB_STATUS"),
           "failed_steps": _job_steps(store, run_id) if os.environ.get("JOB_STATUS") != "success" else [],
           "failing_tests": failing_tests(os.environ.get("JUNIT", "")),
           "generated_at": json.loads(report.read_bytes()).get("generated_at") if report.exists() else None,
           "inputs": hashlib.sha256(json.dumps(inputs, sort_keys=True).encode()).hexdigest()}
    inc, kind = store.update(lambda s: record(s or empty(), run, now), f"Refresh incident: run {run_id}")
    _summary(f"**Refresh incident:** run outcome {kind}; incident {inc['state']}")
    print(json.dumps({"outcome": kind, "state": inc["state"]}))
    return 0


if __name__ == "__main__":
    import sys
    raise SystemExit(record_main() if sys.argv[1:] == ["record"] else gate())
