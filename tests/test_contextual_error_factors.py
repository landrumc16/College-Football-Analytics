"""Contextual error factors (research only): pre-kickoff factors, preregistered splits, honest verdicts."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import contextual_error_factors as cef  # noqa: E402


def s(mean, low, high, n=100):
    return {"n": n, "mean": mean, "low": low, "high": high}


def test_verdicts_never_relabel_a_failed_hypothesis_as_support():
    assert cef.verdict(">0", s(1, .2, 2), s(1, .1, 2)) == "replicated"
    assert cef.verdict("<0", s(1, .2, 2), s(1, .1, 2)) == "not supported; opposite direction replicated"
    assert cef.verdict("<0", s(-1, -2, -.1), s(0, -1, 1)) == "discovery only"
    assert cef.verdict("0", s(0, -1, 1), s(.2, -.5, .9)) == "replicated"
    assert cef.verdict(">0", s(0, -1, 1), s(0, -1, 1)) == "not supported"


def test_samples_are_preregistered_and_exclude_the_reserved_weeks():
    assert list(cef.DISCOVERY) == [2017, 2018, 2019, 2020, 2021] and list(cef.CONFIRMATION) == [2022, 2023, 2024, 2025]
    assert cef.hw.LAST_WEEK[2025] == 5          # 2025 weeks 6-14 (R-2025-W6-14) never enter the replay


def test_factors_use_only_pre_kickoff_information():
    rows = [{"season": 2018, "week": 2, "game_id": "g1", "home": "A", "away": "B", "neutral": False, "home_margin": 24.0,
             "actual_home_margin": 30, "games_before": 1, "turnover_margin_home": 5},
            {"season": 2018, "week": 3, "game_id": "g2", "home": "C", "away": "A", "neutral": True, "home_margin": -3.0,
             "actual_home_margin": -10, "games_before": 2, "turnover_margin_home": -4}]
    membership = {"2018": {"A": "SEC", "B": "SEC", "C": "ACC"}}
    out = cef.factor_rows(rows, membership, {"g1": {"A": 14, "B": 7}, "g2": {"C": 7, "A": 7}})
    assert [v for _, v in out["F1"]] == [6.0]                   # A rested, beat the prediction by 6
    assert [v for _, v in out["F3"]] == [6.0] and [v for _, v in out["F4"]] == [6.0]
    assert [v for _, v in out["F5"]] == [-7.0]
    assert out["F6"] == []                                      # A beat g1 by 6, below the 17-point threshold
    assert "turnover" not in Path(cef.__file__).read_text().split("def factor_rows")[1].split("def ")[0]


def test_published_result_is_labelled_research_and_names_its_samples():
    doc = json.loads((ROOT / "research/retrospective/contextual-error-factors-2017-2025.json").read_text())
    assert doc["authentic_pregame"] is False and doc["reserved_excluded"] == "R-2025-W6-14"
    assert set(doc["factors"]) >= {"F1", "F2", "F3", "F4", "F5", "F6"}
    note = (ROOT / "research/retrospective/contextual-error-factors-2017-2025.md").read_text()
    assert "no model change" in note and "C1–C6" in note
