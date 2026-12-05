"""Name the actual reason a publication did not happen (V10 recovery authorization D, December 5 2026).

On December 5 the alerts said only that a final was "not visible on the live site after two refreshes". The real
reason, a failing test gate in every refresh, took hours to find. Alerts now name the cause from the failed run's own
record: provider failure, quota, test gate, deployment, verification, stale data or exhausted retries.

Only GitHub run metadata (the run and its jobs) is read, at most once per failed run (cached): no provider or CFBD
request, no log download, no new workflow.
"""
from __future__ import annotations

# Failed step (or job) name -> (category, plain-language reason). First match wins; checked as substrings.
STEPS = (
    ("game_day_gate", "quota", "the game-day quota gate withheld the refresh to protect the CFBD allowance"),
    ("Reserve quota", "quota", "the CFBD quota reserve withheld the refresh"),
    ("Refresh validated CFBD snapshot", "provider failure", "the CFBD snapshot request failed"),
    ("Refresh postseason games", "provider failure", "the CFBD postseason request failed"),
    ("Verify live kickoff timestamps", "provider failure", "CFBD returned games without kickoff times"),
    ("Validate exactly the data about to be published", "test gate",
     "the tests on the refreshed data failed, so nothing was published"),
    ("Validate and publish licensed rapid observations", "test gate", "the rapid-result validation failed"),
    ("Commit", "publication", "the commit was refused (newer data landed first); the next refresh re-derives it"),
    ("Deploy the site", "deployment", "the deployment request failed"),
)
PROVIDER_STEPS = ("Fetch", "Refresh official", "Acquire")          # poll workflow sources


def classify(run, jobs=()):
    """(category, reason) for one workflow run and its jobs (GitHub's jobs API rows)."""
    if not run:
        return "deployment", "no refresh run started after the request (dispatch not accepted or still queued)"
    if run.get("status") != "completed":
        return "stale data", f"the refresh is still {run.get('status') or 'running'}"
    conclusion = run.get("conclusion")
    if conclusion == "success":
        return "verification", "the refresh succeeded, but the live site does not show the change (deployment or caching)"
    if conclusion == "cancelled":
        return "stale data", "the refresh was cancelled before publishing"
    for job in jobs or ():
        if job.get("conclusion") != "failure":
            continue
        names = [job.get("name") or ""] + [s.get("name") or "" for s in job.get("steps") or () if s.get("conclusion") == "failure"]
        for name in reversed(names):                            # the failed step first, then its job
            for marker, category, reason in STEPS:
                if marker in name:
                    return category, f"{reason} (step: {name})"
            if name.startswith(PROVIDER_STEPS):
                return "provider failure", f"a source request failed (step: {name})"
        failed = [n for n in names[1:] if n]
        return "refresh failure", f"step failed: {failed[0] if failed else job.get('name')}"
    return "refresh failure", f"the refresh ended {conclusion or 'without a result'}"


_CACHE: dict = {}


def diagnose(providers, workflow, after=None, run=None):
    """The reason text for `run`, or else the latest `workflow` run started at or after `after` (an ISO time or
    datetime), e.g. 'test gate: the tests on the refreshed data failed, so nothing was published (step: ...) - run
    URL'. Never raises."""
    try:
        runs = [run] if run is not None else \
            [r for r in providers.workflow_runs(workflow, 10) or [] if r.get("head_branch", "main") == "main"]
        if after is not None and run is None:
            floor = after if isinstance(after, str) else after.isoformat()
            floor = floor.replace("+00:00", "Z")[:19]
            runs = [r for r in runs if (r.get("created_at") or "")[:19] >= floor]
        run = max(runs, key=lambda r: r.get("created_at") or "", default=None)
        key = (run or {}).get("id")
        if key is not None and (run.get("status"), run.get("conclusion")) == _CACHE.get(key, (None, None, None))[:2]:
            return _CACHE[key][2]
        jobs = []
        if run and run.get("status") == "completed" and run.get("conclusion") not in ("success", "cancelled"):
            jobs = (providers.github(f"actions/runs/{key}/jobs?per_page=50") or {}).get("jobs", [])
        category, reason = classify(run, jobs)
        text = f"{category}: {reason}" + (f" - {run['html_url']}" if run and run.get("html_url") else "")
        if key is not None:
            _CACHE[key] = (run.get("status"), run.get("conclusion"), text)
        return text
    except Exception as error:
        return f"reason unavailable ({type(error).__name__})"
