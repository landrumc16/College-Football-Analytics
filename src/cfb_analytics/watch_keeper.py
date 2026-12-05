"""Keep the event watcher running and report freshness problems, from any workflow run.

  python -m cfb_analytics.watch_keeper     # run after the data refresh, poll refresh, deployment and watcher jobs

GitHub's scheduler has started runs many hours late, so the watcher chain must not depend on it. Every workflow that
runs for another reason (a data commit, a deployment, a poll check) also checks that a watcher is running or queued while
games or releases are due, restarts the chain if it has stopped (rate-capped, never a second concurrent watcher), and
runs one freshness monitor pass, and re-starts a daily data or statistics refresh whose scheduled run GitHub did not
start. No CFBD calls here (a re-started refresh spends within its own quota rules).
"""
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import event_calendar as cal
from . import freshness_monitor
from .event_watcher import ACTIVE_RUN, MAX_STARTS_PER_HOUR, Providers

HANDOFF_GRACE = freshness_monitor.HANDOFF_GRACE


def ensure_watcher(runs, now, needed, dispatch, *, max_per_hour=MAX_STARTS_PER_HOUR, me=None):
    """Restart the watcher chain when monitoring is needed and no watcher is running or queued. Returns the action.
    `me` is the calling run's id: a watcher job checking at its own end does not count itself as the chain."""
    runs = [r for r in runs if me is None or int(r.get("id", 0)) != int(me)]
    if not needed:
        return "not needed: nothing due within 48 hours"
    if any(r.get("status") in ACTIVE_RUN for r in runs):
        return "watcher running or queued"
    ended = [t for r in runs if (t := cal.parse_time(r.get("updated_at")))]
    if ended and now - max(ended) < HANDOFF_GRACE:
        return "handoff in progress"
    recent = [r for r in runs if (t := cal.parse_time(r.get("created_at"))) and t >= now - timedelta(hours=1)]
    if len(recent) > max_per_hour:
        return f"not restarted: {len(recent)} watcher starts in the last hour (possible crash loop)"
    dispatch("event-watcher.yml", {"dry_run": "false"})
    return "restarted the watcher chain"


# Scheduled refreshes whose missed run is re-started here. GitHub drops scheduled starts for hours (Dec 1: the daily
# 11:23 data refresh and the 10:41 statistics refresh never started), and the CFBD snapshot must never age past the
# 72-hour rule because of that. Each missed run is started once; the workflows keep their own quota and concurrency.
def _recoverable():
    """Workflows whose missed scheduled runs the keeper starts, from the specialist registry (V10-1.1)."""
    try:
        from .intelligence import load_registry
        return tuple(sorted({s["workflow"] for s in load_registry()["specialists"]
                             if s.get("workflow") and "recover_missed" in (s.get("recovery") or {}).get("mechanism", "")}))
    except Exception:
        return ("refresh-data.yml", "v8-stats-refresh.yml")


RECOVERABLE = _recoverable()
INTEGRITY_SEVERITY = {"live_is_current": "warning"}     # a lagging deployment is a warning; wrong data is critical


def integrity_alerts(result):
    """Freshness alerts from a failed integrity audit (V10-2.1)."""
    return [{"key": f"integrity:{c['id']}", "area": "Data integrity", "severity": INTEGRITY_SEVERITY.get(c["id"], "critical"),
             "text": f"Integrity check {c['id']} failed: {c['detail'] or 'see the keeper log'}"}
            for c in result.get("checks", []) if not c["ok"]]


def committed_audit(head, head_time, *, cwd=".", audit=None):
    """The live integrity audit of the commit itself, never of uncommitted files.

    The keeper also runs at the end of a data refresh whose test gate failed. That workspace still holds the refreshed,
    unpublished files, so auditing it reported the live site as not matching the repository (a false critical alert).
    Each false alert, and its clearance a minute later, redeployed the site: 16 redundant deployments on December 5.
    A workspace with uncommitted changes is therefore audited from a clean checkout of HEAD."""
    import subprocess
    import tempfile
    from . import integrity_audit
    audit = audit or integrity_audit.audit
    dirty = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"], cwd=cwd, capture_output=True,
                           text=True, check=True).stdout.strip()
    if not dirty:
        return audit(live=True, head=head, head_time=head_time)
    with tempfile.TemporaryDirectory() as scratch:
        clean = str(Path(scratch) / "head")
        subprocess.run(["git", "worktree", "add", "--detach", clean, head], cwd=cwd, capture_output=True, check=True)
        try:
            return audit(root=Path(clean), live=True, head=head, head_time=head_time)
        finally:
            subprocess.run(["git", "worktree", "remove", "--force", clean], cwd=cwd, capture_output=True)


def recover_missed(runs, now, crons, dispatch, *, grace=freshness_monitor.SCHEDULE_GRACE):
    """Start each recoverable workflow whose latest scheduled run is more than `grace` overdue and that has not run at
    all since (any trigger, so the recovery run itself prevents a repeat). Returns the actions taken."""
    actions = []
    for workflow in RECOVERABLE:
        due = freshness_monitor.last_fire(crons.get(workflow, ()), now - grace) if crons.get(workflow) else None
        if due is None:
            continue
        rows = runs.get(workflow, [])
        if any(r.get("status") in ACTIVE_RUN for r in rows):
            continue
        if any((t := cal.parse_time(r.get("created_at"))) and t >= due - timedelta(minutes=2) for r in rows):
            continue
        dispatch(workflow, None)
        actions.append(f"{workflow}: scheduled run due {due:%b %d %H:%M} UTC did not start; started it")
    return actions


def load_snapshot():
    snapshot = json.loads(Path("data/cfbd-2026-games.json").read_text())
    post = Path("data/cfbd-2026-postseason.json")
    if post.exists():
        snapshot = {**snapshot, "games": snapshot["games"] + [dict(g, season_type="postseason") for g in json.loads(post.read_text()).get("games", [])]}
    return snapshot


def main():
    providers = Providers(os.environ.get("CFBD_API_KEY", ""), os.environ.get("GITHUB_TOKEN", ""))
    now = datetime.now(timezone.utc)
    snapshot = load_snapshot()
    try:
        action = ensure_watcher(providers.watcher_runs(), now, cal.horizon_active(snapshot, now), providers.dispatch,
                                me=os.environ.get("GITHUB_RUN_ID"))
    except Exception as error:
        action = f"could not check the watcher: {str(error)[:200]}"
    print(f"keeper: {action}")
    try:
        recovered = recover_missed({w: providers.workflow_runs(w, 10) for w in RECOVERABLE}, now,
                                   freshness_monitor.workflow_crons(), providers.dispatch)
    except Exception as error:
        recovered = [f"could not check missed refreshes: {str(error)[:200]}"]
    for line in recovered:
        print(f"keeper: {line}")
    from .intelligence import record
    for line in recovered:
        record("operations.keeper", "recovery", {"action": line})
    try:
        import subprocess
        head = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
        stamp = subprocess.run(["git", "log", "-1", "--format=%cI"], capture_output=True, text=True, check=True).stdout.strip()
        audit = committed_audit(head, datetime.fromisoformat(stamp))
        problems = integrity_alerts(audit)
        record("operations.integrity_audit", "passed" if audit["ok"] else "failed", {"failed": [a["key"] for a in problems]})
        print(f"keeper: integrity audit {'passed' if audit['ok'] else 'failed: ' + ', '.join(a['key'] for a in problems)}")
    except Exception as error:
        problems = None                          # unknown: keep whatever integrity alerts are already open
        print(f"keeper: integrity audit unavailable: {str(error)[:160]}")
    alerts = freshness_monitor.run_pass(providers, now=now, snapshot=snapshot, watcher_running=action.startswith(("watcher running", "restarted", "handoff")),
                                        integrity_alerts=problems)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            f.write(f"## Freshness keeper\n\n{action}\n\n" + "".join(f"- {line}\n" for line in recovered) + "".join(f"- **{a['severity']}** {a['area']}: {a['text']}\n" for a in alerts))
    for a in alerts:
        print(f"::warning::{a['area']}: {a['text']}")


if __name__ == "__main__":
    main()
