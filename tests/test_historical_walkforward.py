"""The historical walk-forward replay is labelled, never reads reserved samples, and never enters the application."""
import gzip
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import historical_walkforward_replay as hw  # noqa: E402

DOC = json.loads((ROOT / "research/retrospective/historical-walkforward-2016-2025.json").read_text())


def test_labelled_as_a_retrospective_replay():
    assert DOC["authentic_pregame"] is False and DOC["label"].startswith("RETROSPECTIVE REPLAY, not a pregame forecast")
    assert DOC["label"] in (ROOT / "research/retrospective/historical-walkforward-2016-2025.md").read_text()
    assert DOC["samples"]["fitted_or_tuned"] == "nothing"


def test_reserved_samples_are_never_read():
    for season in hw.SEASONS:
        games, _ = hw.load_season(season)
        weeks = {g["week"] for g in games}
        assert games and (max(weeks) <= 5 if season == 2025 else True)
        raw = json.loads(gzip.decompress((hw.GAMES / f"{season}.json.gz").read_bytes()))["rows"]
        post = {r["game_id"] for r in raw if r["season_type"] != "regular"}
        assert not post & {g["game_id"] for g in games}
    assert 2026 not in hw.SEASONS


def test_each_week_is_predicted_from_earlier_games_only(monkeypatch):
    seen = []
    real = hw.calculate_ratings
    def spy(teams, played, settings):
        seen.append(max((g.week for g in played), default=0))
        return real(teams, played, settings)
    monkeypatch.setattr(hw, "SEASONS", range(2019, 2020))
    monkeypatch.setattr(hw, "calculate_ratings", spy)
    hw.replay("results_only", json.loads(hw.MEMBERSHIP.read_bytes()))
    weeks = sorted({g["week"] for g in hw.load_season(2019)[0]})
    assert len(seen) == len(weeks) + 1                                   # one rating per week, then the season's final
    assert all(latest < week for latest, week in zip(seen, weeks))       # never a game from the predicted week or later
    assert seen[1:len(weeks)] == weeks[:-1]                              # and every earlier week is used


def test_carry_over_does_not_score_its_burn_in_season():
    assert "2016" not in DOC["variants"]["carry_over"]["by_season"]
    assert DOC["paired_2017_2025"]["carry_over"]["games"] == DOC["paired_2017_2025"]["results_only"]["games"]


def test_replay_never_reaches_the_application():
    for path in (ROOT / "web/src").rglob("*.ts*"):
        assert "historical-walkforward" not in path.read_text(), path
