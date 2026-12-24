import json
import re

import pytest

from cfb_analytics import season_recap as sr
from cfb_analytics.parity import load_baseline

PUBLIC = sr.PUBLIC


def test_win_distribution_and_verdict_tails():
    dist = sr.win_distribution([0.5, 0.5])
    assert dist == pytest.approx([0.25, 0.5, 0.25])
    assert sum(sr.win_distribution([0.9, 0.2, 0.65, 0.4])) == pytest.approx(1.0)
    assert sr.verdict(sr.win_distribution([0.5] * 10), 9)[0] == "above"      # P(>=9) = 1.1%
    assert sr.verdict(sr.win_distribution([0.5] * 10), 1)[0] == "below"
    assert sr.verdict(sr.win_distribution([0.5] * 10), 5)[0] == "in_line"


def _current():
    membership = sr.membership()
    records = {s: sr.regular_records(s, membership[str(s)]) for s in sr.HISTORY_SEASONS}
    report = json.loads((sr.ROOT / "data/season-2026-report.json").read_text())
    snapshot = json.loads((sr.ROOT / "data/cfbd-2026-games.json").read_text())
    postseason = json.loads((sr.ROOT / "web/public/postseason-2026.json").read_text())
    return report, sr.build_current(2026, report, snapshot, postseason, load_baseline()[0], records)


def test_current_season_reproduces_production_ratings_and_preseason_priors():
    report, data = _current()
    final = {r["team"]: r["rating"] for r in report["rankings"]}
    priors = {t["name"]: t["prior"] for t in load_baseline()[0]}
    assert set(data["schools"]) == set(final)
    for team, r in data["schools"].items():
        assert r["quality"]["final_rating"] == pytest.approx(final[team], abs=0.006)
        assert r["preseason"]["rating"] == pytest.approx(priors[team], abs=0.006)
        assert r["in_season"]["points"][0][1] == r["preseason"]["expected_wins"]
        assert r["in_season"]["provenance"] == "in_season" and r["preseason"]["provenance"] == "current_preseason"


def test_regular_season_and_postseason_stay_separate():
    report, data = _current()
    by_team = {r["team"]: r for r in report["rankings"]}
    for team, r in data["schools"].items():
        assert (r["regular_season"]["wins"], r["regular_season"]["losses"]) == (by_team[team]["wins"], by_team[team]["losses"])
    ttu = data["schools"]["Texas Tech"]["postseason"]
    assert ttu["losses"] == 1 and ttu["games"][0]["opponent"] == "Miami (FL)"


def test_reserved_2025_sample_is_never_rated_or_predicted(monkeypatch):
    seen = []
    real = sr.calculate_ratings
    def spy(teams, games, settings):
        seen.append(max((g.week for g in games), default=0))
        return real(teams, games, settings)
    monkeypatch.setattr(sr, "calculate_ratings", spy)
    monkeypatch.setattr(sr, "predict", lambda *a, **k: pytest.fail("no 2025 prediction may be made"))
    membership = sr.membership()
    records = {s: sr.regular_records(s, membership[str(s)]) for s in sr.HISTORY_SEASONS}
    regular, post = sr.history_games(2025)
    out = sr.build_season(2025, membership["2025"], regular, post, None, provenance_key="history_preseason",
                          context={}, history_rates=sr.history_rates(2025, records), last_model_week=5)
    assert seen == []
    for r in out.values():
        assert r["preseason"] == {"withheld": True} and r["in_season"] == {"withheld": True}
        assert "quality" not in r and "schedule" not in r


def test_history_uses_only_earlier_seasons_and_excludes_2020():
    records = {2018: {"A": (8, 4)}, 2019: {"A": (6, 6)}, 2020: {"A": (0, 5)}, 2021: {"A": (9, 3)}, 2022: {"A": (12, 0)}}
    rate = sr.history_rates(2022, records)["A"]
    assert rate["seasons"] == [2018, 2019, 2021] and rate["win_pct"] == round(23 / 36, 4)


def test_archive_is_written_once_and_ledger_never_rewrites(tmp_path, monkeypatch):
    monkeypatch.setattr(sr, "PUBLIC", tmp_path)
    first = sr.archive(2030, {"season": 2030, "schools": {"A": 1}})
    again = sr.archive(2030, {"season": 2030, "schools": {"A": 2}})
    assert again == first and again["schools"] == {"A": 1} and first["archived_at"]
    report = {"generated_at": "2030-10-01T12:00:00+00:00", "rankings": [{"team": "A", "projected_wins": 7.04, "rating": 3.1, "rank": 9}]}
    ledger = tmp_path / "ledger.jsonl"
    sr.append_ledger(ledger, report)
    sr.append_ledger(ledger, {**report, "rankings": [{"team": "A", "projected_wins": 9.0, "rating": 9.0, "rank": 1}]})
    lines = ledger.read_text().splitlines()
    assert len(lines) == 1 and json.loads(lines[0])["teams"]["A"] == [7.04, 3.1, 9]
    sr.append_ledger(ledger, {**report, "generated_at": "2030-10-02T12:00:00+00:00"})
    assert len(ledger.read_text().splitlines()) == 2 and ledger.read_text().splitlines()[0] == lines[0]


def test_headline_rules_have_no_weights():
    base = {"regular_season": {"games": 12, "scheduled": 12, "wins": 9, "losses": 3}}
    h = lambda pre, hist: sr.headline({**base, "preseason": {"verdict": pre}, "history": {"verdict": hist}})["verdict"]
    assert h("above", "in_line") == "successful" and h("in_line", "below") == "disappointing"
    assert h("above", "below") == "mixed" and h("in_line", "in_line") == "as_expected" and h(None, None) is None
    assert sr.headline({"regular_season": {"games": 5, "scheduled": 12, "wins": 4, "losses": 1}})["verdict"] == "in_progress"


def test_published_recaps():
    index = json.loads((PUBLIC / "index.json").read_text())
    seasons = [s["season"] for s in index["seasons"]]
    assert seasons == sorted(seasons, reverse=True) and set(range(2017, 2027)) <= set(seasons)
    membership = sr.membership()
    causal = re.compile(r"\b(because|caused|due to|led to|resulted in|eliminated)\b", re.I)
    for s in seasons:
        data = json.loads((PUBLIC / f"{s}.json").read_text())
        assert data["season"] == s and data["provenance"] == sr.PROVENANCE
        if s <= 2025:
            assert data["status"] == "final" and data["archived_at"] and set(data["schools"]) == set(membership[str(s)])
        for r in data["schools"].values():
            assert not any(causal.search(x) for x in r["summary"] + r["context_notes"] + [r["headline"]["text"]])
            if r["context_notes"]:
                assert r["context_notes"][-1].startswith("These are context, not causes")
    assert json.loads((PUBLIC / "2025.json").read_text())["withheld"]
