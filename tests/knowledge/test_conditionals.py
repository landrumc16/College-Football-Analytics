"""The librarian settles conditional playoff listings from verified results (owner directive, 2026-12-23).

The live case: Texas Tech's calendar listed a quarterfinal against Utah if Texas Tech beat Miami (FL); Miami won 35-33.
The listing must be retired with its history kept, and the actual pairing, Miami (FL) vs Utah, presented instead.
"""
from __future__ import annotations

import copy
import json
from datetime import datetime, timezone

import pytest

from cfa_knowledge.conditionals import resolve
from cfa_knowledge.identity import cfa_id
from cfa_knowledge.intake import ARTIFACTS, Intake
from cfa_knowledge.publish import publish

import scenario

# The December 2026 bracket, frozen (tests/scenario.py): the live files move on as CFBD confirms the games.
ANNOUNCED = scenario.load("data/postseason-announced-2026.json")
RESULTS = scenario.load("web/public/fast-results.json")
TTU_LISTING = {"home": "Texas Tech", "away": "Utah", "neutral_site": True, "start_date": "2026-12-31T00:30:00Z",
               "venue": "Glendale, Ariz. / State Farm Stadium", "label": "", "status": "verified"}


def _listing_doc(*games, retrieved_at=None):
    doc = copy.deepcopy(ANNOUNCED)
    doc["games"] = list(games)
    doc["retrieved_at"] = retrieved_at or ANNOUNCED["retrieved_at"]
    return doc


def _quarterfinals(cat, ids, school):
    sid = ids.require(school)
    return [g for g in cat.current(["game"]) if g["payload"].get("round") == "quarterfinal"
            and sid in (g["payload"]["home_id"], g["payload"]["away_id"])]


@pytest.fixture()
def cat(tmp_path, scenario_populated_root):
    from .conftest import catalog_copy
    return catalog_copy(scenario_populated_root, tmp_path / "catalog")


@pytest.fixture(scope="module")
def ids():
    from cfa_knowledge.identity import Identities, load_registry
    return Identities(load_registry())


def _ttu_listing(cat):
    """The Dec 19 state: Texas Tech's calendar lists the conditional quarterfinal; the first round is not yet played."""
    out = Intake(cat).announced(_listing_doc(TTU_LISTING))
    assert out["outcomes"] == {"filed": 1}
    rid = cfa_id("game", "school-calendar/2026/Texas Tech|Utah|2026-12-31")
    assert cat.resolve(rid)["payload"]["condition"] == "Texas Tech must win the CFP First Round game Texas Tech at Miami (FL)"
    assert resolve(cat) == {"confirmed": [], "withdrawn": [], "derived": [], "derived_superseded": [], "rejected": []}
    return rid


def test_a_failed_condition_retires_the_listing_and_the_official_pairing_is_presented(cat, ids, tmp_path):
    rid = _ttu_listing(cat)
    Intake(cat).fast_results(RESULTS)                                    # Miami (FL) 35, Texas Tech 33 (verified)
    out = resolve(cat)
    assert rid in out["withdrawn"] and not out["derived"] and not out["rejected"]   # the calendars already name Miami-Utah
    assert not cat.resolve(rid)["available"]
    assert cat.history(rid)                                              # retired, never deleted: its versions remain
    withdrawn = [e for e in cat.control_events("withdraw") if e["record_id"] == rid]
    assert withdrawn and "Texas Tech lost the CFP First Round game (Texas Tech 33, Miami (FL) 35)" in withdrawn[-1]["reason"]
    [qf] = _quarterfinals(cat, ids, "Utah")
    assert {qf["payload"]["home"], qf["payload"]["away"]} == {"Miami (FL)", "Utah"}
    assert qf["payload"]["participation"] == "confirmed" and qf["payload"]["condition"] is None
    assert not _quarterfinals(cat, ids, "Texas Tech")
    pub = tmp_path / "pub"
    publish(cat, pub)
    facts = json.loads((pub / "facts.json").read_bytes())
    games = {g["id"]: g for g in facts["games"]}
    assert facts["by_school"][ids.require("Texas Tech")]["next_game"] is None
    nxt = games[facts["by_school"][ids.require("Miami (FL)")]["next_game"]]
    assert {nxt["home"], nxt["away"]} == {"Miami (FL)", "Utah"} and nxt["round"] == "quarterfinal"
    assert games[facts["by_school"][ids.require("Utah")]["next_game"]]["id"] == nxt["id"]
    assert rid not in games
    assert resolve(cat)["withdrawn"] == []                               # idempotent
    assert Intake(cat).announced(_listing_doc(TTU_LISTING, retrieved_at=datetime.now(timezone.utc).isoformat()))["outcomes"] == {"unchanged": 1}
    assert not cat.resolve(rid)["available"]                             # a retired listing is never filed again


def test_before_calendars_name_the_winner_the_pairing_is_derived_from_the_bracket(cat, ids):
    observed = _quarterfinals(cat, ids, "Utah")
    for g in observed:                                                   # the state before the schools updated calendars
        cat.withdraw(g["record_id"], "test: calendars not yet updated")
    rid = _ttu_listing(cat)
    Intake(cat).fast_results(RESULTS)
    out = resolve(cat)
    assert out["withdrawn"] == [rid] and len(out["derived"]) == 1
    [qf] = _quarterfinals(cat, ids, "Utah")
    p = qf["payload"]
    assert qf["record_id"] == out["derived"][0] and {p["home"], p["away"]} == {"Miami (FL)", "Utah"}
    assert (p["participation"], p["start_date"], p["venue"]) == ("determined", TTU_LISTING["start_date"], TTU_LISTING["venue"])
    assert p["home_seed"] == 7 and p["away_seed"] == 2 and p["resolution"].startswith("Miami (FL) advanced")
    assert qf["verification"] == "verified"
    # When the provider later lists the same game, the observed record is the only record of it.
    post = scenario.load("data/cfbd-2026-postseason.json")
    row = dict(post["games"][0], game_id=990000001, home="Miami (FL)", away="Utah", neutral_site=True,
               start_date=p["start_date"], completed=False, home_score=None, away_score=None)
    now = datetime.now(timezone.utc).isoformat()
    assert Intake(cat).games({**post, "games": [row], "retrieved_at": now}, mechanism="cfbd_postseason")["outcomes"] == {"new": 1}
    out = resolve(cat)
    assert out["derived_superseded"] == [qf["record_id"]] and not cat.resolve(qf["record_id"])["available"]
    assert resolve(cat)["derived_superseded"] == []


def test_a_met_condition_is_confirmed(cat, ids):
    Intake(cat).fast_results(RESULTS)
    out = resolve(cat)
    assert len(out["confirmed"]) == 2 and not out["withdrawn"]          # Miami (FL)-Utah and Boise State/Texas-Wake Forest
    for school in ("Utah", "Wake Forest"):
        [qf] = _quarterfinals(cat, ids, school)
        assert qf["payload"]["participation"] == "confirmed" and qf["payload"]["resolution"].startswith("condition met")
    assert resolve(cat)["confirmed"] == []


def test_an_undecided_game_changes_nothing(cat):
    assert resolve(cat) == {"confirmed": [], "withdrawn": [], "derived": [], "derived_superseded": [], "rejected": []}


def test_every_cycle_reads_the_official_calendar_listings():
    assert ARTIFACTS["postseason_announced"] == ("data/postseason-announced-{season}.json", "announced")
