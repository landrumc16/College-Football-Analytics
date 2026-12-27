"""Weekly engineering review (owner directive, 2026-12-24): a dated report from existing records, for independent review.

It adds no monitoring of its own. It reads what the institution already records (workflow runs, the freshness alert
issue, the latency ledger, the integrity audit, the Records Room manifest, the research journal, open pull requests and
issues) and writes docs/operations/weekly-reviews/<date>.md. Problems that need the owner go into one issue,
"Weekly engineering review: owner attention", which is closed again when nothing needs attention. When everything is
operating correctly the report says so. Routine recovery stays with the mechanisms that already do it (watch_keeper,
the rapid retry, the publication check); the review reports whether they worked.
Usage (Actions): python -m cfb_analytics.weekly_review --write
"""
from __future__ import annotations

import argparse
import json
import re
import os
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[2]
REPORTS = ROOT / "docs" / "operations" / "weekly-reviews"
ISSUE_TITLE = "Weekly engineering review: owner attention"
JOURNAL = "landrumc16/cfb-research-journal"
# Workflows whose latest run must not stay failed: they acquire, publish or keep the data current.
CORE = {"refresh-data.yml": "Data refresh and score publication", "refresh-polls.yml": "Official polls",
        "dashboard.yml": "Site build and deployment", "event-watcher.yml": "Game-day watcher",
        "latency-ledger.yml": "Latency ledger", "records-room-stage2.yml": "Records Room filing",
        "publication-check.yml": "Live publication check", "cloudflare-mirror.yml": "Cloudflare parallel site"}


def _t(value):
    try:
        t = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return t if t.tzinfo else None


def github_api(repo=None, token=None):
    repo, token = repo or os.environ.get("GITHUB_REPOSITORY"), token or os.environ.get("GITHUB_TOKEN")

    def call(path, method="GET", body=None, absolute=False):
        url = path if absolute else f"https://api.github.com/repos/{repo}/{path}"
        headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28",
                   "User-Agent": "cfb-analytics-weekly-review"}
        if token and not absolute:
            headers["Authorization"] = f"Bearer {token}"
        req = Request(url, method=method, headers=headers | {"Content-Type": "application/json"},
                      data=json.dumps(body).encode() if body is not None else None)
        with urlopen(req, timeout=30) as r:
            raw = r.read()
            return json.loads(raw) if raw else None
    return call


def _runs(github, workflow, since):
    out, page = [], 1
    while page <= 10:
        batch = (github(f"actions/workflows/{workflow}/runs?per_page=100&page={page}&created=>={since:%Y-%m-%dT%H:%M:%SZ}")
                 or {}).get("workflow_runs", [])
        out += batch
        if len(batch) < 100:
            break
        page += 1
    return out


def reliability(github, now, days=7):
    since = now - timedelta(days=days)
    rows, problems = [], []
    for workflow, label in CORE.items():
        try:
            runs = _runs(github, workflow, since)
        except Exception as error:                         # a workflow not yet on main, or an API error
            missing = "404" in str(error) or "Not Found" in str(error)
            rows.append({"workflow": workflow, "label": label, "error": "not installed on main" if missing else str(error)[:100]})
            continue
        done = [r for r in runs if r.get("status") == "completed"]
        counts = Counter(r.get("conclusion") for r in done)
        latest = max(done, key=lambda r: r["created_at"], default=None)
        recovered = None
        if latest and latest.get("conclusion") == "failure":
            problems.append(f"{label}: latest run failed and no later run succeeded ({latest.get('html_url')})")
        failures = [r for r in done if r.get("conclusion") == "failure"]
        if failures:
            later_success = [r for r in done if r.get("conclusion") == "success" and r["created_at"] > max(f["created_at"] for f in failures)]
            recovered = bool(later_success)
        rows.append({"workflow": workflow, "label": label, "runs": len(runs), "success": counts.get("success", 0),
                     "failure": counts.get("failure", 0), "cancelled": counts.get("cancelled", 0),
                     "latest": latest and latest.get("conclusion"), "recovered_after_failure": recovered})
    return {"window_days": days, "workflows": rows}, problems


def costs(github, now, days=7):
    """Evidence that no paid service ran: the watcher's paid AI client step stays skipped unless the owner enabled it."""
    problems, installed = [], 0
    try:
        for run in _runs(github, "event-watcher.yml", now - timedelta(days=days))[:40]:
            for job in (github(f"actions/runs/{run['id']}/jobs") or {}).get("jobs", []):
                installed += sum(1 for s in job.get("steps", []) if s.get("name", "").startswith("Install the AI research client")
                                 and s.get("conclusion") == "success")
    except Exception as error:
        return {"error": str(error)[:100]}, []
    if installed:
        problems.append(f"The paid AI research client was installed in {installed} watcher run(s): confirm this was authorized")
    return {"paid_ai_client_runs": installed, "paid_services": "none observed" if not installed else "see problems"}, problems


def publication(root, days=7):
    from . import latency_ledger
    try:
        r = latency_ledger.window_report(days, root=root)
    except Exception as error:
        return {"error": str(error)[:120]}, []
    ledger = latency_ledger.load(root / "operations" / "latency-ledger.json")
    live = ledger.get("batches_live") or {}
    checked = [g for b in live.values() for g in b.get("games", []) if g.get("minutes_to_app") is not None]
    out = {"due": r["denominator"], "counts": r["counts"], "within_share": r["within_share"],
           "objective_status": r["objective_status"], "outages": len(r.get("outages", [])),
           "live_checked_games": len(checked), "live_within_5_min": sum(1 for g in checked if g.get("within_objective"))}
    problems = [f"{r['counts']['missed']} due result(s) never published"] if r["counts"].get("missed") else []
    return out, problems


def integrity(root):
    from . import integrity_audit
    problems = []
    try:
        result = integrity_audit.audit()
        failed = [c for c in result["checks"] if not c["ok"]]
        problems += [f"Integrity check {c['id']} failed: {c.get('detail', '')}"[:200] for c in failed]
        audit = {"ok": result["ok"], "checks": len(result["checks"]), "failed": [c["id"] for c in failed]}
    except Exception as error:
        audit = {"ok": None, "error": str(error)[:120]}
    try:
        manifest = json.loads((root / "web" / "public" / "knowledge" / "manifest.json").read_text())
        library = {k: manifest.get(k) for k in ("generation", "published_at", "generated_at") if k in manifest}
    except (OSError, ValueError) as error:
        library = {"error": str(error)[:100]}
    return {"audit": audit, "library": library}, problems


def acquisition(root, now):
    # The latest season with a retained CFBD schedule (season.py, once merged, applies the same rule with readiness).
    seasons = sorted(int(f.name.split("-")[1]) for f in (root / "data").glob("cfbd-[0-9][0-9][0-9][0-9]-games.json"))
    season = seasons[-1] if seasons else None
    out, problems = {"season": season}, []
    try:
        snap = json.loads((root / "data" / f"cfbd-{season}-games.json").read_text())
        retrieved = _t(snap.get("retrieved_at"))
        out["cfbd_snapshot_age_days"] = round((now - retrieved).total_seconds() / 86400, 1) if retrieved else None
        out["cfbd_pending_games"] = sum(1 for g in snap.get("games", []) if not g.get("completed"))
    except (OSError, ValueError) as error:
        out["cfbd_error"] = str(error)[:100]
    try:
        polls = json.loads((root / "data" / f"poll-{season}-snapshot.json").read_text())
        out["polls_retrieved_at"] = polls.get("retrieved_at")
    except (OSError, ValueError):
        pass
    nxt = root / "data" / f"season-{(season or 0) + 1}-teams.json"
    out["next_season_roster"] = "ready" if nxt.exists() and json.loads(nxt.read_text()).get("ready") else "not yet built"
    return out, problems


def research(github, now, days=7):
    since = now - timedelta(days=days)
    try:
        commits = github(f"https://api.github.com/repos/{JOURNAL}/commits?since={since:%Y-%m-%dT%H:%M:%SZ}&per_page=100",
                         absolute=True) or []
    except Exception as error:
        return {"error": str(error)[:100]}, []
    cycles = [c for c in commits if c.get("commit", {}).get("message", "").startswith("C-")]
    out = {"journal_commits": len(commits), "filed_cycles": len(cycles)}
    problems = [] if cycles else ["No research cycle was filed in the journal this week"]
    return out, problems


EXPECTED_ALERTS = {"quota-floor"}
_MARKER = re.compile(r"<!-- freshness-status (\{.*?\}) -->", re.S)


def freshness_alert_keys(body):
    """Alert keys from the freshness issue's machine-readable block; [] when it cannot be read (then escalated)."""
    m = _MARKER.search(body)
    try:
        return sorted({a["key"] for a in json.loads(m.group(1))["alerts"]}) if m else []
    except (ValueError, KeyError, TypeError):
        return []


def maintenance(github, now):
    problems = []
    try:
        pulls = github("pulls?state=open&per_page=100") or []
        issues = [i for i in (github("issues?state=open&per_page=100") or []) if "pull_request" not in i]
    except Exception as error:
        return {"error": str(error)[:100]}, []
    alert = next((i for i in issues if i.get("title") == "Data freshness alert"), None)
    expected = None
    if alert:
        keys = freshness_alert_keys(alert.get("body") or "")
        if keys and set(keys) <= EXPECTED_ALERTS:
            # The CFBD quota floor is the cost restriction working as designed until the monthly reset; finals keep
            # arriving from the official sources. Reported here, not escalated.
            expected = {"issue": alert["number"], "alerts": keys, "status": "expected until the CFBD quota resets; "
                        "official-source publication continues"}
        else:
            problems.append(f"The data freshness alert issue is open (#{alert['number']})"
                            + (f": {', '.join(keys)}" if keys else ""))
    out = {**({"freshness_alert": expected} if expected else {}),"open_pull_requests": [{"number": p["number"], "title": p["title"],
                                   "age_days": round((now - _t(p["created_at"])).total_seconds() / 86400)} for p in pulls],
           "open_issues": [{"number": i["number"], "title": i["title"]} for i in issues if i.get("title") != ISSUE_TITLE]}
    return out, problems


def security(audit_path=None):
    """Production web dependency vulnerabilities, from `npm audit --omit=dev --json` run by the workflow."""
    if not audit_path:
        return {"npm_audit": "not run"}, []
    try:
        data = json.loads(Path(audit_path).read_text())
    except (OSError, ValueError) as error:
        return {"npm_audit": f"unreadable ({str(error)[:80]})"}, ["security: the dependency audit could not be read"]
    meta = (data.get("metadata") or {}).get("vulnerabilities")
    if not isinstance(meta, dict):                 # an npm error is never reported as zero vulnerabilities
        summary = (data.get("error") or {}).get("summary", "no vulnerability summary")
        return {"npm_audit": f"not available ({str(summary)[:80]})"}, ["security: the dependency audit did not run"]
    serious = meta.get("high", 0) + meta.get("critical", 0)
    problems = [f"{serious} high or critical vulnerability(ies) in production web dependencies (npm audit)"] if serious else []
    return {"npm_audit": {k: meta.get(k, 0) for k in ("critical", "high", "moderate", "low")}}, problems


def build(github, root=ROOT, now=None, audit_path=None):
    now = now or datetime.now(timezone.utc)
    sections, attention = {}, []
    for name, fn in (("reliability", lambda: reliability(github, now)), ("acquisition", lambda: acquisition(root, now)),
                     ("publication", lambda: publication(root)), ("integrity", lambda: integrity(root)),
                     ("research", lambda: research(github, now)), ("security", lambda: security(audit_path)),
                     ("costs", lambda: costs(github, now)),
                     ("maintenance", lambda: maintenance(github, now))):
        try:
            sections[name], problems = fn()
        except Exception as error:                          # one unreadable record never stops the review
            sections[name], problems = {"error": str(error)[:120]}, [f"{name}: could not be reviewed ({str(error)[:80]})"]
        attention += problems
    return {"week_ending": now.date().isoformat(), "generated_at": now.isoformat(timespec="seconds"),
            "status": "attention" if attention else "operating correctly", "attention": attention, "sections": sections}


def markdown(review) -> str:
    s = review["sections"]
    lines = [f"# Weekly engineering review: week ending {review['week_ending']}", "",
             f"Generated automatically at {review['generated_at']} from existing records (`cfb_analytics.weekly_review`).", ""]
    if review["attention"]:
        lines += ["## Needs owner attention", ""] + [f"- {a}" for a in review["attention"]] + [""]
    else:
        lines += ["## Status", "", "All reviewed systems are operating correctly. No owner action is needed.", ""]
    rel = s.get("reliability", {})
    lines += ["## Reliability (last 7 days)", "", "| Workflow | Runs | Succeeded | Failed | Cancelled | Latest | Recovered after failure |",
              "| --- | --- | --- | --- | --- | --- | --- |"]
    for r in rel.get("workflows", []):
        if "error" in r:
            lines.append(f"| {r['label']} | {r['error'].splitlines()[0]} | | | | | |")
        else:
            rec = "" if r["recovered_after_failure"] is None else ("yes" if r["recovered_after_failure"] else "no")
            lines.append(f"| {r['label']} | {r['runs']} | {r['success']} | {r['failure']} | {r['cancelled']} | {r['latest'] or 'none'} | {rec} |")
    lines += ["", "Cancelled runs of the watcher, the site build and the Records Room filing are expected: a queued run is "
              "replaced by a newer one, or a deployment by a later one."]
    for title, key in (("Data acquisition", "acquisition"), ("Publication and the 5-minute objective", "publication"),
                       ("Library integrity", "integrity"), ("Research operations", "research"), ("Security", "security"),
                       ("Costs", "costs"),
                       ("Outstanding maintenance", "maintenance")):
        lines += ["", f"## {title}", "", "```json", json.dumps(s.get(key), indent=2, default=str), "```"]
    return "\n".join(lines) + "\n"


def sync_issue(github, review):
    issue = next((i for i in github("issues?state=open&per_page=100") or [] if i.get("title") == ISSUE_TITLE
                  and "pull_request" not in i), None)
    link = f"docs/operations/weekly-reviews/{review['week_ending']}.md"
    if review["attention"]:
        body = (f"Weekly engineering review, week ending {review['week_ending']} ({link}).\n\n"
                + "\n".join(f"- {a}" for a in review["attention"]) + "\n\nThis issue closes itself when a later review finds nothing.\n")
        if issue:
            github(f"issues/{issue['number']}", "PATCH", {"body": body})
        else:
            github("issues", "POST", {"title": ISSUE_TITLE, "body": body})
        return "open"
    if issue:
        github(f"issues/{issue['number']}/comments", "POST", {"body": f"The review for the week ending {review['week_ending']} found nothing needing attention. Closing."})
        github(f"issues/{issue['number']}", "PATCH", {"state": "closed", "state_reason": "completed"})
        return "closed"
    return "clear"


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--write", action="store_true", help="write the dated report and update the attention issue")
    p.add_argument("--npm-audit", type=Path, help="output of npm audit --omit=dev --json")
    a = p.parse_args(argv)
    github = github_api()
    review = build(github, audit_path=a.npm_audit)
    text = markdown(review)
    if a.write:
        REPORTS.mkdir(parents=True, exist_ok=True)
        (REPORTS / f"{review['week_ending']}.md").write_text(text)
        print("attention issue:", sync_issue(github, review))
    print(text)


if __name__ == "__main__":
    main()
