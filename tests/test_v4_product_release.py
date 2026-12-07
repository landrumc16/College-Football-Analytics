"""Ensure the descriptive V4 release cannot quietly swap forecasting engines."""
import json
from pathlib import Path

import pytest

from scripts.verify_v4_product_release import validate_product_report


def report():
    return {
        "model_metadata": {
            "model_id": "workbook_2026_baseline",
            "model_status": "incumbent_not_v3_promoted",
            "historical_study": "retrospective_research_only",
        },
        "predictions": [{"game_id": 1, "home": "A", "away": "B",
                         "predicted_winner": "A", "home_win_probability": .7}],
        "schedule": [{"game_id": 0, "home": "C", "away": "D", "completed": True, "home_score": 21, "away_score": 14},
                     {"game_id": 1, "home": "A", "away": "B", "completed": False, "home_score": None, "away_score": None}],
    }


def finished():
    """Every scheduled game played with a final score: nothing remains to predict."""
    candidate = report()
    candidate["schedule"][1].update(completed=True, home_score=10, away_score=7)
    candidate["predictions"] = []
    return candidate


def test_existing_incumbent_is_allowed():
    assert validate_product_report(report())["challenger_promoted"] is False


@pytest.mark.parametrize("key,value", [
    ("model_id", "v4_challenger"),
    ("model_status", "promoted"),
    ("historical_study", "prospective_verified"),
])
def test_challenger_or_misleading_metadata_rejected(key, value):
    candidate = report()
    candidate["model_metadata"][key] = value
    with pytest.raises(ValueError):
        validate_product_report(candidate)


def test_invalid_prediction_rejected():
    candidate = report()
    candidate["predictions"][0]["home_win_probability"] = 1.2
    with pytest.raises(ValueError):
        validate_product_report(candidate)


def test_finished_season_with_no_predictions_is_legitimate():
    result = validate_product_report(finished())
    assert result["predictions"] == 0 and result["season_complete"] is True and result["challenger_promoted"] is False


def test_finished_season_still_requires_the_exact_incumbent_identity():
    candidate = finished()
    candidate["model_metadata"]["model_id"] = "v4_challenger"
    with pytest.raises(ValueError, match="incumbent model identity"):
        validate_product_report(candidate)


@pytest.mark.parametrize("damage,message", [
    (lambda r: r.update(predictions=[]), "nonempty incumbent predictions"),                  # games remain
    (lambda r: r.pop("predictions"), "missing or corrupted"),
    (lambda r: r.update(predictions=None), "missing or corrupted"),
    (lambda r: r.update(predictions={"game_id": 1}), "missing or corrupted"),
    (lambda r: r.pop("schedule"), "season schedule"),
    (lambda r: r.update(schedule=[]), "season schedule"),
    (lambda r: r["schedule"].append("game"), "malformed"),
    (lambda r: r["schedule"][0].update(home_score=None), "no valid final score"),
    (lambda r: r["schedule"][0].update(away_score=True), "no valid final score"),
    (lambda r: r["schedule"].append({"game_id": 2, "completed": False}), "missing 1 remaining"),
])
def test_missing_or_corrupted_predictions_are_never_mistaken_for_a_finished_season(damage, message):
    candidate = report()
    damage(candidate)
    with pytest.raises(ValueError, match=message):
        validate_product_report(candidate)


def test_empty_predictions_with_a_corrupted_schedule_are_rejected():
    candidate = finished()
    candidate["schedule"][1]["home_score"] = -3
    with pytest.raises(ValueError, match="no valid final score"):
        validate_product_report(candidate)


def test_committed_product_data_uses_incumbent():
    root = Path(__file__).resolve().parents[1]
    # The full product guard (identity and nonempty incumbent predictions) on real season data with games to predict.
    frozen = root / "tests" / "fixtures" / "pre-championship-2026" / "season-2026-report.json"
    assert validate_product_report(json.loads(frozen.read_text()))["predictions"] > 0
    # The live report: the same season-aware guard in every phase. While games remain they must all be predicted;
    # once every game is played (Army-Navy, Dec 12) an empty list is legitimate and the identity is still exact.
    live = json.loads((root / "data" / "season-2026-report.json").read_text())
    result = validate_product_report(live)
    assert result["season_complete"] == all(g.get("completed") for g in live["schedule"])
    assert result["season_complete"] or result["predictions"] > 0
