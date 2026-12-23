"""The 2026 weeks 1-4 replay is labelled retrospective, uses only earlier results, and never mixes with forecasts."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import retrospective_weeks_replay as rr  # noqa: E402

DOC = json.loads((ROOT / "research/retrospective/2026-weeks-1-4-replay.json").read_text())


def test_the_replay_is_labelled_and_never_claims_to_be_a_pregame_forecast():
    assert DOC["authentic_pregame"] is False and DOC["kind"] == "retrospective_replay"
    assert DOC["label"].startswith("RETROSPECTIVE REPLAY, not a pregame forecast")
    assert "RETROSPECTIVE REPLAY, not a pregame forecast" in (ROOT / "research/retrospective/2026-weeks-1-4-replay.md").read_text()
    assert sorted(DOC["weeks"]) == ["1", "2", "3", "4"]
    assert all(set(g) >= {"home_win_probability", "actual_home_score"} and "forecast_recorded_at" not in g for g in DOC["games"])


def test_each_week_uses_only_earlier_results():
    snap = {"season": 2026, "source": "collegefootballdata.com/games", "games": [
        {"game_id": w, "week": w, "completed": True, "home_score": 30, "away_score": 20} for w in range(1, 7)]}
    s = rr.as_of(snap, 3)
    assert [g["game_id"] for g in s["games"]] == [1, 2, 3]
    assert s["games"][2]["completed"] is False and s["games"][2]["home_score"] is None
    assert all(g["completed"] for g in s["games"][:2]) and snap["games"][2]["completed"] is True   # input untouched


def test_replay_rows_never_enter_the_forecast_ledger_or_the_application():
    history = json.loads((ROOT / "data/pregame-2026-history.json").read_text())
    weeks = {str(g["game_id"]): g["week"] for g in DOC["games"]}
    assert not any(k in history for k in weeks)                          # the ledger holds no week 1-4 rows
    for path in (ROOT / "web/src").rglob("*.ts*"):
        assert "retrospective/2026-weeks-1-4" not in path.read_text(), path
