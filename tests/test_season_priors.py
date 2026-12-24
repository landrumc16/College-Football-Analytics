"""Any-season roster and priors with the unchanged 2026 formula; missing inputs stay missing (owner decision D1)."""
import json

import pytest

from cfb_analytics import season_priors as sp
from cfb_analytics.parity import load_baseline

# Rows of the workbook's PreseasonPrior sheet (CFB Ranks 09.09.2026): last rating, talent z, returning z, new coach.
WORKBOOK = {"Texas Tech": (28.21, 0.706, 0.414, 0), "Massachusetts": (-34.06, -1.075, -3.528, 0),
            "Utah": (22.09, 0.175, 0.934, 1), "Miami (FL)": (22.27, 1.575, -0.176, 0),
            "Sacramento State": (None, -0.814, None, None), "North Dakota State": (None, -1.151, None, None)}


def test_the_formula_reproduces_the_production_2026_priors_including_teams_new_to_fbs():
    production = {t["name"]: t["prior"] for t in load_baseline()[0]}
    for team, (last, tz, rz, coach) in WORKBOOK.items():
        value = sp.prior(sp.DEFAULT_LAST_RATING if last is None else last, tz, rz or 0.0, bool(coach))
        assert abs(value - production[team]) < 1e-6, team


def test_2026_keeps_the_frozen_baseline_and_a_later_season_needs_a_ready_roster(tmp_path):
    assert len(sp.load_roster(2026)) == 138
    with pytest.raises(FileNotFoundError, match="2027"):
        sp.load_roster(2027, root=tmp_path)
    (tmp_path / "data").mkdir()
    sp.roster_path(2027, tmp_path).write_text(json.dumps({"season": 2027, "ready": False, "missing": ["x"]}))
    with pytest.raises(ValueError, match="not ready"):
        sp.load_roster(2027, root=tmp_path)


def inputs(**over):
    block = lambda teams: {"source": "test", "retrieved_at": "2027-07-01T00:00:00+00:00", "teams": teams}
    base = {"season": 2027, "definitions_verified": True,
            "universe": block([{"team": "A", "conference": "X"}, {"team": "B", "conference": "X"}, {"team": "New", "conference": "Y"}]),
            "last_ratings": block({"A": 10.0, "B": -10.0}),
            "talent": block({"A": 900.0, "B": 700.0, "New": 500.0}),
            "returning": block({"A": 0.6, "B": 0.4}),
            "head_coaches": block({"A": False, "B": True})}
    return {**base, **over}


def test_a_complete_input_builds_priors_and_new_fbs_teams_follow_the_workbook_rule():
    r = sp.build(inputs())
    assert r["ready"]
    by = {t["name"]: t for t in r["teams"]}
    tz = sp.zscores({"A": 900.0, "B": 700.0, "New": 500.0})
    assert by["New"]["new_to_fbs"] and by["New"]["prior"] == pytest.approx(sp.prior(-12.0, tz["New"], 0.0, False))
    assert by["A"]["prior"] == pytest.approx(sp.prior(10.0, tz["A"], 1.0, False))
    assert by["B"]["prior"] == pytest.approx(sp.prior(-10.0, tz["B"], -1.0, True))
    assert set(r["provenance"]) == set(sp.INPUTS)


def test_unknown_inputs_stay_unknown_and_nothing_is_built():
    assert sp.build({"season": 2027})["missing"] == [f"{k}: not yet available" for k in sp.INPUTS]
    i = inputs()
    del i["talent"]["teams"]["B"]
    del i["returning"]["teams"]["A"]
    i["head_coaches"]["teams"]["B"] = None
    r = sp.build(i)
    assert not r["ready"] and r["missing"] == ["A: returning production", "B: talent", "B: head coach change"]
    r = sp.build(inputs(definitions_verified=False))
    assert not r["ready"] and "not yet confirmed" in r["problems"][0]


def test_report_builder_uses_the_season_roster_instead_of_a_2026_only_refusal():
    text = open("src/cfb_analytics/report.py").read()
    assert "Only 2026 is supported" not in text and "load_roster(args.season)" in text
