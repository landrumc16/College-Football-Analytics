"""Suppress repeated CFBD acquisition for a refresh that is already known to fail deterministically (plan A2).

In January 2027, nine consecutive refreshes each spent 2-4 CFBD requests and then failed the same validation step. Each
had a different run ID and repository SHA. The SHAs differed only because automated data commits (research knowledge,
Records Room facts, latency records) had landed in between, while the executable code and tests were unchanged. The
per-event retry limit in the watcher could not see this, because every watcher run starts afresh.

Before a refresh acquires anything, this gate finds the most recent refresh that reached the acquisition stage. It
refuses a new acquisition when all of these hold:

  * that refresh failed at a deterministic stage (a validation or build step after acquisition, not the acquisition
    request, the checkout or the runner);
  * the code fingerprint is unchanged: src/, tests/, scripts/, pyproject.toml and this workflow, as Git tree IDs. Data,
    research and site files are excluded, so an automated data commit does not unlock a re-fetch;
  * no exception applies.

The exceptions:

  * a game has become due since the failure (its kickoff passed the completion allowance after the failed attempt and
    it is not already resolved by an official final): a new essential event;
  * a person started the run (owner recovery or correction);
  * the failure is older than PROBE_INTERVAL: one bounded recovery probe a day per fingerprint, which also lets the daily
    reconciliation pick up CFBD corrections;
  * a transient failure (any stage other than a deterministic one) never suppresses.

A suppressed refresh changes nothing and spends nothing. Official-source finals keep publishing through the
rapid_publication job, which makes no CFBD request.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CODE_PATHS = ("src", "tests", "scripts", "pyproject.toml", ".github/workflows/refresh-data.yml")
# Steps that run after acquisition on retained inputs: their failure recurs with unchanged code and inputs.
DETERMINISTIC_STEPS = ("Validate exactly the data about to be published", "Build season rankings and predictions",
                       "Verify archived forecast provenance and accuracy", "Pair the committed scenario packet with the refreshed report")
COMPLETION_ALLOWANCE = timedelta(hours=3, minutes=30)   # kickoff to expected final (game_completion_gate)
PROBE_INTERVAL = timedelta(hours=24)
BOTS = {"github-actions[bot]"}
SCAN = 25


def parse(ts):
    return datetime.fromisoformat(ts.replace("Z", "+00:00"))


def fingerprint(sha, git=None):
    """sha256 of the Git tree entries for the executable code and contract paths at SHA."""
    git = git or (lambda *a: subprocess.run(["git", *a], cwd=ROOT, check=True, capture_output=True, text=True).stdout)
    return hashlib.sha256(git("ls-tree", sha, "--", *CODE_PATHS).encode()).hexdigest()


def classify(run):
    """'acquired-failed-deterministic' | 'acquired-failed-transient' | 'acquired-succeeded' | 'not-acquired'."""
    refresh = run.get("refresh")
    if not refresh or refresh.get("conclusion") in (None, "skipped", "cancelled"):
        return "not-acquired"
    if refresh["conclusion"] == "success":
        return "acquired-succeeded"
    failed = refresh.get("failed_steps") or []
    return "acquired-failed-deterministic" if failed and all(s in DETERMINISTIC_STEPS for s in failed) else "acquired-failed-transient"


def newly_due(games, since, now):
    """Games whose expected completion passed between SINCE and NOW and that no official final already resolves."""
    out = []
    for g in games:
        if g.get("completed") or g.get("resolved"):
            continue
        start = g.get("start_date")
        if not start:
            continue
        due = parse(start) + COMPLETION_ALLOWANCE
        if since < due <= now:
            out.append(g["game_id"])
    return sorted(out)


def decide(runs, current, games, now):
    """runs: earlier refresh runs, newest first, each {id, created_at, head_sha, fingerprint, refresh}. current: {fingerprint,
    event, actor}. Returns {"acquire": bool, "reason": str, ...}."""
    if current.get("event") == "workflow_dispatch" and current.get("actor") not in BOTS:
        return {"acquire": True, "reason": "started by a person (owner recovery or correction)"}
    last = next((r for r in runs if classify(r) != "not-acquired"), None)
    if last is None:
        return {"acquire": True, "reason": "no earlier acquisition in the scanned history"}
    kind = classify(last)
    base = {"last_run": last["id"], "last_sha": last["head_sha"], "last_outcome": kind}
    if kind != "acquired-failed-deterministic":
        return {"acquire": True, "reason": f"last acquisition: {kind}", **base}
    if last["fingerprint"] != current["fingerprint"]:
        return {"acquire": True, "reason": "executable code or contracts changed since the failed refresh", **base}
    failed_at = parse(last["created_at"])
    due = newly_due(games, failed_at, now)
    if due:
        return {"acquire": True, "reason": f"{len(due)} game(s) became due since the failed refresh", "due": due, **base}
    if now - failed_at >= PROBE_INTERVAL:
        return {"acquire": True, "reason": "bounded recovery probe (one a day per unchanged fingerprint)", **base}
    return {"acquire": False, "reason": "the same code failed the same deterministic stage; unrelated data commits do not "
                                        "authorize a repeated acquisition", **base}


def _api(path, token):
    req = urllib.request.Request(f"https://api.github.com/repos/{os.environ['GITHUB_REPOSITORY']}/{path}",
                                 headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def history(token, current_run, git=None):
    git = git or (lambda *a: subprocess.run(["git", *a], cwd=ROOT, check=True, capture_output=True, text=True).stdout)
    runs = _api(f"actions/workflows/refresh-data.yml/runs?branch=main&status=completed&per_page={SCAN}", token)["workflow_runs"]
    out = []
    for r in runs:
        if str(r["id"]) == str(current_run):
            continue
        jobs = _api(f"actions/runs/{r['id']}/jobs", token)["jobs"]
        job = next((j for j in jobs if j["name"] == "refresh"), None)
        refresh = job and {"conclusion": job["conclusion"],
                           "failed_steps": [s["name"] for s in job.get("steps", []) if s.get("conclusion") == "failure"]}
        entry = {"id": r["id"], "created_at": r["created_at"], "head_sha": r["head_sha"], "refresh": refresh}
        if classify(entry) != "not-acquired":
            subprocess.run(["git", "fetch", "-q", "--depth=1", "origin", r["head_sha"]], cwd=ROOT, check=False)
            entry["fingerprint"] = fingerprint(r["head_sha"], git)
            out.append(entry)
            break                      # only the most recent acquisition decides
        out.append(entry)
    return out


def tracked_games(season):
    """The season's games as the repository knows them, with official finals marked resolved."""
    games = {}
    for rel in (f"data/cfbd-{season}-games.json", f"data/cfbd-{season}-postseason.json"):
        path = ROOT / rel
        if path.exists():
            for g in json.loads(path.read_bytes()).get("games", []):
                games[g["game_id"]] = {"game_id": g["game_id"], "start_date": g.get("start_date"), "completed": g.get("completed")}
    fast = ROOT / "web/public/fast-results.json"
    if fast.exists():
        for e in json.loads(fast.read_bytes()).get("events", []):
            # Any official-source final (provisional included) is published by rapid_publication without CFBD.
            if e.get("game_id") in games and e.get("status") not in ("disputed", "withdrawn", "mismatch"):
                games[e["game_id"]]["resolved"] = True
    return list(games.values())


def main():
    token, now = os.environ.get("GITHUB_TOKEN"), datetime.now(timezone.utc)
    current = {"fingerprint": fingerprint("HEAD"), "event": os.environ.get("EVENT_NAME"), "actor": os.environ.get("ACTOR")}
    try:
        runs = history(token, os.environ.get("GITHUB_RUN_ID"))
    except Exception as error:   # the gate never blocks a refresh on its own failure
        verdict = {"acquire": True, "reason": f"history unavailable ({type(error).__name__}); not suppressing"}
    else:
        verdict = decide(runs, current, tracked_games(os.environ.get("SEASON", "2026")), now)
    print(json.dumps(verdict))
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            f.write(f"**Repeated-failure gate:** {'acquire' if verdict['acquire'] else 'SUPPRESSED'} - {verdict['reason']}\n")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.write(f"acquire={'true' if verdict['acquire'] else 'false'}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
