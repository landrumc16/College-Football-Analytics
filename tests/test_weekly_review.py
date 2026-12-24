"""Weekly engineering review: built from existing records, says 'operating correctly' when it is, escalates otherwise."""
import json
from datetime import datetime, timezone

from cfb_analytics import weekly_review as wr

NOW = datetime(2026, 12, 27, 22, 41, tzinfo=timezone.utc)


class GitHub:
    def __init__(self, latest="success", journal_cycles=3, issues=()):
        self.latest, self.journal_cycles, self.issues, self.writes = latest, journal_cycles, list(issues), []

    def __call__(self, path, method="GET", body=None, absolute=False):
        if method != "GET":
            self.writes.append((path, method, body))
            return {}
        if absolute:
            return [{"commit": {"message": f"C-2026122{i}T0408Z-Q-1: finding"}} for i in range(self.journal_cycles)]
        if path.startswith("actions/workflows/"):
            runs = [{"id": 1, "status": "completed", "conclusion": "failure", "created_at": "2026-12-25T00:00:00Z", "html_url": "u"},
                    {"id": 2, "status": "completed", "conclusion": self.latest, "created_at": "2026-12-26T00:00:00Z", "html_url": "u2"}]
            return {"workflow_runs": runs}
        if path.startswith("actions/runs/"):
            return {"jobs": [{"steps": [{"name": "Install the AI research client only when the owner enabled it", "conclusion": "skipped"}]}]}
        if path.startswith("pulls"):
            return [{"number": 245, "title": "Season rollover", "created_at": "2026-12-24T00:00:00Z"}]
        if path.startswith("issues"):
            return [dict(i) for i in self.issues]
        return {}


def stub(monkeypatch):
    monkeypatch.setattr(wr, "publication", lambda root, days=7: ({"due": 3}, []))
    monkeypatch.setattr(wr, "integrity", lambda root: ({"audit": {"ok": True}}, []))


def test_a_healthy_week_says_so_and_closes_nothing_new(monkeypatch):
    stub(monkeypatch)
    gh = GitHub()
    review = wr.build(gh, now=NOW)
    assert review["status"] == "operating correctly" and review["attention"] == []
    assert review["sections"]["reliability"]["workflows"][0]["recovered_after_failure"] is True
    assert review["sections"]["costs"]["paid_ai_client_runs"] == 0
    text = wr.markdown(review)
    assert "All reviewed systems are operating correctly" in text and "week ending 2026-12-27" in text
    assert wr.sync_issue(gh, review) == "clear" and gh.writes == []


def test_problems_are_escalated_in_one_issue_and_it_closes_when_resolved(monkeypatch):
    stub(monkeypatch)
    gh = GitHub(latest="failure", journal_cycles=0, issues=[{"number": 207, "title": "Data freshness alert"}])
    review = wr.build(gh, now=NOW)
    assert any("latest run failed" in a for a in review["attention"])
    assert any("No research cycle" in a for a in review["attention"])
    assert any("freshness alert issue is open" in a for a in review["attention"])
    assert wr.sync_issue(gh, review) == "open" and gh.writes[0][:2] == ("issues", "POST")
    healthy = GitHub(issues=[{"number": 300, "title": wr.ISSUE_TITLE}])
    assert wr.sync_issue(healthy, wr.build(healthy, now=NOW)) == "closed"
    assert ("issues/300", "PATCH", {"state": "closed", "state_reason": "completed"}) in healthy.writes


def test_one_unreadable_record_never_stops_the_review(monkeypatch):
    stub(monkeypatch)
    monkeypatch.setattr(wr, "research", lambda github, now: (_ for _ in ()).throw(OSError("journal down")))
    review = wr.build(GitHub(), now=NOW)
    assert review["sections"]["research"] == {"error": "journal down"} and "research: could not be reviewed" in review["attention"][0]


def test_serious_dependency_vulnerabilities_are_escalated(tmp_path):
    audit = tmp_path / "a.json"
    audit.write_text(json.dumps({"metadata": {"vulnerabilities": {"critical": 0, "high": 2, "moderate": 1, "low": 0}}}))
    out, problems = wr.security(audit)
    assert out["npm_audit"]["high"] == 2 and "2 high or critical" in problems[0]
    assert wr.security(None) == ({"npm_audit": "not run"}, [])
    audit.write_text(json.dumps({"error": {"code": "ENOLOCK", "summary": "This command requires an existing lockfile."}}))
    out, problems = wr.security(audit)
    assert out["npm_audit"].startswith("not available") and problems == ["security: the dependency audit did not run"]


def test_the_workflow_runs_weekly_before_monday_and_commits_a_dated_report():
    text = open(".github/workflows/weekly-review.yml").read()
    assert "cron: '41 22 * * 0'" in text and "weekly_review --write" in text and "docs/operations/weekly-reviews" in text


def test_quota_floor_alone_is_expected_maintenance_not_owner_attention():
    from datetime import datetime, timezone
    from cfb_analytics import weekly_review as wr
    now = datetime(2026, 12, 24, tzinfo=timezone.utc)
    def issue(alerts):
        body = "x\n<!-- freshness-status " + json.dumps({"alerts": alerts}) + " -->"
        return lambda path, *a: [] if path.startswith("pulls") else [{"number": 207, "title": "Data freshness alert", "body": body}]
    out, problems = wr.maintenance(issue([{"key": "quota-floor", "severity": "critical"}]), now)
    assert problems == [] and out["freshness_alert"]["alerts"] == ["quota-floor"]
    out, problems = wr.maintenance(issue([{"key": "quota-floor"}, {"key": "cfp-overdue"}]), now)
    assert problems and "cfp-overdue" in problems[0]
    out, problems = wr.maintenance(lambda path, *a: [] if path.startswith("pulls") else [{"number": 207, "title": "Data freshness alert", "body": "no block"}], now)
    assert problems                                    # unreadable: escalate, never assume healthy
