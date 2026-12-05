"""Alerts name the actual reason a publication did not happen (V10 recovery authorization D, December 5 2026)."""
from datetime import timedelta

import pytest

from cfb_analytics import failure_reasons as fr
from cfb_analytics import freshness_monitor as fm
from test_event_driven import T0, game, setup, finals_of


def run(conclusion="failure", status="completed", rid=47466745264, created="2026-12-05T02:18:00Z"):
    return {"id": rid, "status": status, "conclusion": conclusion, "head_branch": "main", "created_at": created,
            "html_url": f"https://github.com/o/r/actions/runs/{rid}"}


def job(name, failed_step=None):
    steps = [{"name": "Set up job", "conclusion": "success"}]
    if failed_step:
        steps.append({"name": failed_step, "conclusion": "failure"})
    return {"name": name, "conclusion": "failure" if failed_step or name == "game_day_gate" else "success", "steps": steps}


@pytest.mark.parametrize("jobs,category", [
    ([job("game_day_gate", "Check")], "quota"),
    ([job("refresh", "Refresh validated CFBD snapshot")], "provider failure"),
    ([job("refresh", "Refresh postseason games (conference championships filed as postseason, bowls, CFP)")], "provider failure"),
    ([job("refresh", "Validate exactly the data about to be published")], "test gate"),       # December 5
    ([job("rapid_publication", "Validate and publish licensed rapid observations without provider requests")], "test gate"),
    ([job("refresh", "Commit changed snapshot")], "publication"),
    ([job("refresh", "Deploy the site when automation started this run")], "deployment"),
    ([job("polls", "Fetch official AP poll")], "provider failure"),
    ([job("refresh", "Build season rankings and predictions")], "refresh failure"),
])
def test_failed_step_names_the_reason(jobs, category):
    got, reason = fr.classify(run(), jobs)
    assert got == category and reason


@pytest.mark.parametrize("row,category", [
    (None, "deployment"),                                       # the refresh never started
    (run(status="in_progress", conclusion=None), "stale data"),
    (run(conclusion="cancelled"), "stale data"),
    (run(conclusion="success"), "verification"),                # refreshed, but the site does not show it
])
def test_run_state_names_the_reason(row, category):
    assert fr.classify(row, [])[0] == category


class GitHubOnly:
    """GitHub metadata only: any provider (CFBD) method would raise AttributeError and fail the test."""

    def __init__(self, runs, jobs):
        self.runs, self.jobs, self.job_reads = runs, jobs, 0

    def workflow_runs(self, workflow, per_page=30):
        return self.runs

    def github(self, path, method="GET", body=None):
        self.job_reads += 1
        return {"jobs": self.jobs}


def test_diagnosis_reads_each_failed_run_once_and_never_calls_a_provider():
    fr._CACHE.clear()
    p = GitHubOnly([run(rid=1, created="2026-12-05T02:18:00Z"), run(rid=2, conclusion="success", created="2026-12-05T01:00:00Z")],
                   [job("refresh", "Validate exactly the data about to be published")])
    text = fr.diagnose(p, "refresh-data.yml")
    assert text.startswith("test gate: the tests on the refreshed data failed") and text.endswith("/runs/1")
    assert fr.diagnose(p, "refresh-data.yml") == text and p.job_reads == 1           # cached per failed run
    assert fr.diagnose(p, "refresh-data.yml", after="2026-12-05T03:00:00+00:00").startswith("deployment: no refresh run")


def test_diagnosis_never_raises():
    assert fr.diagnose(object(), "refresh-data.yml").startswith("reason unavailable")


def test_monitor_alert_names_a_failed_refresh_until_a_later_success():
    failed, ok = run(created="2026-12-05T02:18:00Z"), run(conclusion="success", rid=9, created="2026-12-05T06:39:00Z")
    assert fm.failed_refresh([failed]) and not fm.failed_refresh([failed, ok])
    assert fm.failed_refresh([failed, run(status="in_progress", conclusion=None, rid=8, created="2026-12-05T06:40:00Z")])
    alerts = fm.assess(T0, runs={}, crons={}, snapshot={"games": []},
                       refresh_failure="test gate: the tests on the refreshed data failed, so nothing was published")
    alert = next(a for a in alerts if a["key"] == "refresh-failed")
    assert alert["severity"] == "critical" and "test gate" in alert["text"]
    routine = fm.assess(T0, runs={}, crons={}, snapshot={"games": []}, refresh_failure="publication: the commit was refused")
    assert next(a for a in routine if a["key"] == "refresh-failed")["severity"] == "warning"


def test_exhausted_retries_alert_carries_the_reason():
    fr._CACHE.clear()
    clock, p, w = setup([game(1, T0 - timedelta(hours=3))], deploy_minutes=10_000)    # the change never appears
    p.finals[1] = (T0, 7, 3)
    p.workflow_runs = lambda workflow, per_page=30: [dict(run(), created_at=(T0 + timedelta(minutes=30)).isoformat())]
    p.github = lambda path, method="GET", body=None: {"jobs": [job("refresh", "Validate exactly the data about to be published")]}
    w.run(T0 + timedelta(hours=2))
    assert finals_of(w)[0].status == "alerted" and len(p.dispatches) == 2              # unchanged retry policy
    alert = next(a for a in w.alerts if "not visible on the live site" in a)
    assert "retries exhausted" in alert and "reason: test gate" in alert


def test_monitor_diagnoses_the_failed_run_not_a_newer_retry():
    """A failed test gate followed by a retry still running stays a critical test-gate alert (review of PR #145)."""
    fr._CACHE.clear()
    failed = run(rid=1, created="2026-12-05T02:18:00Z")
    retry = run(rid=2, status="in_progress", conclusion=None, created="2026-12-05T02:40:00Z")
    p = GitHubOnly([retry, failed], [job("refresh", "Validate exactly the data about to be published")])
    chosen = fm.failed_refresh([failed, retry])
    assert chosen["id"] == 1
    assert fr.diagnose(p, "refresh-data.yml").startswith("stale data")              # newest run alone would hide it
    text = fr.diagnose(p, "refresh-data.yml", run=chosen)
    assert text.startswith("test gate") and text.endswith("/runs/1")
    alerts = fm.assess(T0, runs={}, crons={}, snapshot={"games": []}, refresh_failure=text)
    assert next(a for a in alerts if a["key"] == "refresh-failed")["severity"] == "critical"
