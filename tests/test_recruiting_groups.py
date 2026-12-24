"""Team-level recruiting position groups: aggregates only, refused when malformed, lowest quota tier."""
import json

import pytest

from cfb_analytics import quota_client, recruiting_groups as rg

ROW = {"team": "Texas Tech", "conference": "Big 12", "positionGroup": "Defensive Line", "averageRating": 0.88,
       "totalRating": 7.04, "commits": 8, "averageStars": 3.25}


def test_only_team_aggregates_are_kept(tmp_path):
    out = tmp_path / "groups.json"
    calls = []
    fetch = lambda year, key: calls.append(year) or [ROW, {**ROW, "positionGroup": "Quarterback", "commits": 1}]
    assert rg.refresh(2015, 2016, "k", output=out, fetch=fetch) == {"rows": 4, "years": 2}
    data = json.loads(out.read_text())
    assert calls == [2015, 2016] and data["historical_asof_verified"] is False and data["level"] == "team aggregates only"
    assert {r["side"] for r in data["rows"]} == {"defense", "other"}
    assert set(data["rows"][0]) == {"year", "team", "conference", "position_group", "side", "commits", "average_rating",
                                    "total_rating", "average_stars"}           # no person-level field can be stored


def test_malformed_or_empty_responses_write_nothing(tmp_path):
    out = tmp_path / "groups.json"
    with pytest.raises(ValueError, match="Malformed"):
        rg.refresh(2015, 2015, "k", output=out, fetch=lambda y, k: [{**ROW, "commits": "8"}])
    with pytest.raises(ValueError, match="empty"):
        rg.refresh(2015, 2015, "k", output=out, fetch=lambda y, k: [])
    assert not out.exists()


def test_research_calls_are_the_lowest_quota_tier():
    url = "https://api.collegefootballdata.com/recruiting/groups?startYear=2015&endYear=2015"
    assert quota_client.priority(url, 2026) == "supplemental"


def test_the_workflow_is_manual_and_never_commits_research_data():
    text = open(".github/workflows/research-recruiting-groups.yml").read()
    assert "workflow_dispatch" in text and "schedule" not in text and "git push" not in text
    assert "upload-artifact" in text and "CFBD_SHARED_QUOTA: github" in text
