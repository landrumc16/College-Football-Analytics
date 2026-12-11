"""Bounded NFL draft acquisition: 14 approved calls, program-level aggregates only, raw data never in the repository."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from cfa_knowledge import draft_acquisition as d

ROOT = Path(__file__).resolve().parents[2]
PERSON = {"name", "collegeAthleteId", "nflAthleteId", "hometownInfo", "height", "weight", "preDraftGrade",
          "preDraftRanking", "preDraftPositionRanking"}


def _pick(college, rnd, pos, name):
    return {"collegeTeam": college, "collegeConference": "Big 12", "round": rnd, "position": pos, "name": name,
            "collegeAthleteId": 7, "nflAthleteId": 9, "hometownInfo": {"city": "Lubbock"}, "height": 74, "weight": 220,
            "preDraftGrade": 80, "overall": 1, "pick": 1, "year": 2024}


def _fetch(path):
    if path.startswith("/draft/positions"):
        return [{"name": "Quarterback", "abbreviation": "QB"}]
    return [_pick("Texas Tech", 1, "QB", "Person A"), _pick("Texas Tech", 5, "CB", "Person B"),
            _pick("Baylor", 3, "EDGE", "Person C"), _pick(None, 7, "K", "Person D")]


def test_plan_is_the_approved_bounded_scope():
    calls = d.plan()
    req = json.loads((ROOT / "data/knowledge/draft-request.json").read_text())
    assert len(calls) == 14 <= req["limits"]["max_calls"]
    assert [c[1] for c in calls if c[0] == "picks"] == list(range(2014, 2027))


def test_only_program_level_aggregates_are_written(tmp_path):
    receipt = d.acquire(_fetch, tmp_path / "out")
    assert receipt["ok_calls"] == 14 and receipt["failed_calls"] == 0
    text = "".join(p.read_text() for p in (tmp_path / "out").iterdir())
    assert "Person" not in text and "Lubbock" not in text
    for f in (tmp_path / "out").glob("draft-*.json"):
        doc = json.loads(f.read_text())
        assert doc["limitation"] == d.LIMITATION
        for row in doc["programs"].values():
            assert not PERSON & set(row)
    year = json.loads((tmp_path / "out/draft-2014.json").read_text())
    assert year["programs"]["Texas Tech"] == {"total": 2, "round_1": 1, "rounds_2_3": 0, "rounds_4_7": 1,
                                              "conference": "Big 12"}
    assert set(year["programs"]["Texas Tech"]) == {"total", "round_1", "rounds_2_3", "rounds_4_7", "conference"}
    groups = json.loads((tmp_path / "out/draft-position-groups.json").read_text())
    assert groups["programs"]["Baylor"] == {"defensive line": 13}


def test_raw_responses_never_go_into_the_repository(tmp_path):
    with pytest.raises(ValueError):
        d.acquire(_fetch, tmp_path / "out", store=ROOT / "data/raw-draft")
    d.acquire(_fetch, tmp_path / "out", store=tmp_path / "private")
    assert len(list((tmp_path / "private").glob("*.json.gz"))) == 14


def test_a_failed_call_is_recorded_not_estimated(tmp_path):
    def flaky(path):
        if "2020" in path:
            raise OSError("timeout")
        return _fetch(path)
    receipt = d.acquire(flaky, tmp_path / "out")
    assert receipt["failed_calls"] == 1 and not (tmp_path / "out/draft-2020.json").exists()


def test_workflow_is_bounded_nonproduction_and_private():
    text = (ROOT / ".github/workflows/knowledge-draft-acquisition.yml").read_text()
    assert "branches: [foundation/library-administration]" in text and "data/knowledge/draft-request.json" in text
    assert "CFBD_ACQUISITION_LIMIT: '15'" in text and "CFBD_SHARED_QUOTA: github" in text
    assert '"private"' in text and "gh-pages" not in text and "deploy" not in text.lower()


def test_program_study_is_descriptive_and_carries_its_limitation(tmp_path):
    assert d.program_study(tmp_path)["status"] == "not acquired"
    d.acquire(_fetch, tmp_path / "out")
    s = d.program_study(tmp_path / "out")
    assert s["status"] == "computed" and s["missing_years"] == [] and s["limitation"] == d.LIMITATION
    assert s["programs"]["Texas Tech"] == {"selections": 26, "round_1": 13, "round_1_share": 0.5, "per_year_early": 2.0,
                                           "per_year_late": 2.0, "change_per_year": 0.0}
    assert "no causal" in s["design"]
