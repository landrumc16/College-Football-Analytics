"""Approved team-level acquisition: offline tests (no network)."""
import json

import pytest

from cfa_knowledge import team_acquisition as t

PORTAL = [{"firstName": "A", "lastName": "B", "origin": "Texas Tech", "destination": "Baylor", "position": "QB", "stars": 3},
          {"firstName": "C", "lastName": "D", "origin": "Baylor", "destination": None, "position": "WR"},
          {"firstName": "E", "lastName": "F", "origin": "TCU", "destination": "Texas Tech"}]


def fake_fetch(path):
    if path.startswith("/player/portal"):
        return PORTAL
    if path.startswith("/stats/season/advanced"):
        return [{"team": "Texas Tech", "offense": {"fieldPosition": {"averageStart": 71.2}, "ppa": 0.2}, "defense": {"fieldPosition": {"averageStart": 73.9}}}]
    if path.startswith("/stats/season"):
        return [{"team": "Texas Tech", "statName": "kickReturns", "statValue": 20}, {"team": "Texas Tech", "statName": "kickReturnYards", "statValue": 450}]
    if path.startswith("/player/returning"):
        return [{"team": "Texas Tech", "season": 2020, "percentPPA": 0.61, "usage": 0.55}]
    if path.startswith("/games"):
        return [{"id": 1, "season": 2014, "week": 1, "startDate": "2014-08-30T23:00:00Z", "homeTeam": "Texas Tech", "awayTeam": "Central Arkansas",
                 "homePoints": 42, "awayPoints": 35, "homeClassification": "fbs", "awayClassification": "fcs", "completed": True}]
    if path.startswith("/records"):
        return [{"team": "Texas Tech", "total": {"wins": 4, "losses": 8}, "conferenceGames": {"wins": 2, "losses": 7}}]
    if path.startswith("/teams/fbs"):
        return [{"school": "Texas Tech", "conference": "Big 12"}]
    if path.startswith("/rankings"):
        raise OSError("provider timeout")
    return []


def test_plan_is_bounded_and_matches_the_approval():
    calls = t.plan()
    assert len(calls) == 54 <= json.loads(t.REQUEST.read_text())["limits"]["max_calls"]
    assert {k for k, *_ in calls} == set(t.DERIVE)
    assert {s for k, s, _ in calls if k == "portal"} == set(range(2021, 2027))
    assert {s for k, s, _ in calls if k == "games"} == {2014, 2015}


def test_portal_files_counts_only(tmp_path):
    receipt = t.acquire(fake_fetch, tmp_path / "out")
    text = (tmp_path / "out" / "portal-2023.json").read_text()
    data = json.loads(text)["data"]
    assert data["Texas Tech"] == {"transfers_in": 1, "transfers_out": 1, "net": 0}
    assert data["Baylor"] == {"transfers_in": 1, "transfers_out": 1, "net": 0}
    for name in ("firstName", "lastName", "position", "stars", '"A"', '"QB"'):
        assert name not in text
    assert receipt["raw_retained"] == "not retained (hash only)"


def test_failed_calls_are_recorded_not_estimated(tmp_path):
    receipt = t.acquire(fake_fetch, tmp_path / "out")
    failed = [c for c in receipt["calls"] if c["status"] == "failed"]
    assert {c["kind"] for c in failed} == {"rankings", "rankings_post"} and receipt["failed_calls"] == 4
    assert not list((tmp_path / "out").glob("rankings*"))
    ok = [c for c in receipt["calls"] if c["status"] == "ok"]
    assert all(len(c["raw_sha256"]) == 64 for c in ok)


def test_special_teams_and_games(tmp_path):
    t.acquire(fake_fetch, tmp_path / "out")
    st = json.loads((tmp_path / "out" / "special_teams-2020.json").read_text())["data"]["Texas Tech"]
    assert st["kickReturn_average"] == 22.5 and st["puntReturn_average"] is None
    assert st["offense_average_start"] == 71.2 and st["defense_average_start"] == 73.9
    g = json.loads((tmp_path / "out" / "games-2014.json").read_text())["data"][0]
    assert (g["home"], g["home_score"], g["away_division"]) == ("Texas Tech", 42, "fcs")


def test_raw_store_must_be_outside_the_repository(tmp_path):
    with pytest.raises(ValueError):
        t.acquire(fake_fetch, tmp_path / "out", store=t.ROOT / "build" / "raw")
    t.acquire(fake_fetch, tmp_path / "out", store=tmp_path / "private")
    assert (tmp_path / "private" / "portal-2021.json.gz").exists()
