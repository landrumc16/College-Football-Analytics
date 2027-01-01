"""A1 integrity boundary (independent acceptance review, 2027-01-01; corrective directive).

The review's stress case, fixed in the frozen scenario: both CFBD snapshots restamped to a retrieval time later than
every official-source observation, so 35 official finals arrive older than the open games they complete. The review's
per-game dispositions (tests/fixtures/pass0/independent-review-dispositions.csv) are the regression evidence.
"""
from __future__ import annotations

import csv
import json
import os
from pathlib import Path

import pytest
import scenario

from cfa_knowledge import Catalog
from cfa_knowledge.identity import cfa_id
from cfa_knowledge.importers import populate
from cfa_knowledge.intake import Intake

STRESS = "2027-01-01T12:25:32.456635+00:00"
ROWS = list(csv.DictReader((Path(__file__).parents[1] / "fixtures/pass0/independent-review-dispositions.csv").open()))
EXCEPTION = "older_observation_reports_absent_state"


@pytest.fixture(scope="module")
def stressed_root(tmp_path_factory):
    overlay = scenario.frozen_dir(tmp_path_factory.mktemp("stress-overlay"))
    for rel in ("data/cfbd-2026-games.json", "data/cfbd-2026-postseason.json"):
        doc = json.loads((overlay / rel).read_bytes())
        doc["retrieved_at"] = STRESS               # only the top-level retrieval time, as in the review
        (overlay / rel).write_text(json.dumps(doc))
    root = tmp_path_factory.mktemp("stress-catalog")
    previous = os.environ.get("CFA_OVERLAY")
    os.environ["CFA_OVERLAY"] = str(overlay)
    try:
        populate(Catalog(root / "catalog.sqlite", root / "objects", durable=False), history=False)
    finally:
        os.environ.pop("CFA_OVERLAY") if previous is None else os.environ.__setitem__("CFA_OVERLAY", previous)
    return root


@pytest.fixture
def cat(stressed_root, tmp_path):
    from .conftest import catalog_copy
    return catalog_copy(stressed_root, tmp_path / "copy")


def game(cat, gid):
    return cat.resolve(cfa_id("game", f"cfbd-game/{gid}"))


def exceptions(cat):
    return [e for e in cat.control_events() if e["action"] == EXCEPTION]


def test_the_review_dispositions_are_recovered_event_by_event(cat):
    fast = scenario.load("web/public/fast-results.json")
    before = {int(r["game_id"]): game(cat, r["game_id"]) for r in ROWS}
    assert len(ROWS) == 35 and all(not b["payload"]["completed"] for b in before.values())
    out = Intake(cat).fast_results(fast)
    events = {e["game_id"]: e for e in fast["events"]}
    for r in ROWS:
        gid = int(r["game_id"])
        assert out["events"][gid] == r["A1_outcome"] == "result", gid
        rec, e = game(cat, gid), events[gid]
        p = rec["payload"]
        assert p["completed"] and (p["home_score"], p["away_score"]) == (e["home_score"], e["away_score"])
        assert p["result_status"] == r["status"]                 # confirmed stays confirmed, provisional stays provisional
        assert rec["verification"] == ("provisional" if r["status"] == "provisional" else "verified")
        assert rec["observed_at"] == e["observed_at"]             # filed with its true observation time
        assert cat.resolve(rec["record_id"], version=before[gid]["version"])["payload"] == before[gid]["payload"]  # history kept
        for k, v in before[gid]["payload"].items():               # schedule information is never rolled back
            if k not in Catalog.RESULT_FIELDS:
                assert p.get(k) == v, (gid, k)
    others = {g: o for g, o in out["events"].items() if g not in {int(r["game_id"]) for r in ROWS}}
    assert set(others.values()) == {"unchanged"} and len(others) == 17
    assert sorted(e["record_id"] for e in exceptions(cat)) == sorted(game(cat, r["game_id"])["record_id"] for r in ROWS)
    again = Intake(cat).fast_results(fast)                        # replay is idempotent and uses no further exception
    assert set(again["events"].values()) == {"unchanged"} and len(exceptions(cat)) == 35


def _envelope(rec, payload, observed, **extra):
    return dict(record_id=rec["record_id"], kind="game", cabinet=rec["cabinet"], title=rec["title"], payload=payload,
                source_ids=["cfbd"], facets={k: v for k, v in rec["facets"].items() if k not in {"information_type", "source"}},
                verification="verified", observed_at=observed, expected_version=rec["version"], **extra)


def test_the_catalog_enforces_the_exception_itself(cat):
    gid = int(ROWS[0]["game_id"])
    rec = game(cat, gid)
    older = "2026-12-20T00:00:00+00:00"
    final = {**rec["payload"], "completed": True, "home_score": 29, "away_score": 23}
    # A caller's request is not enough: a moved kickoff in an older observation is a schedule rollback.
    with pytest.raises(ValueError, match="stale observation"):
        cat.put(**_envelope(rec, {**final, "start_date": "2026-12-01T00:00:00.000Z"}, older, reports_absent_state=True))
    with pytest.raises(ValueError, match="stale observation"):      # not a final
        cat.put(**_envelope(rec, {**rec["payload"], "week": 99}, older, reports_absent_state=True))
    with pytest.raises(ValueError, match="stale observation"):      # no request: the ordinary rule stands
        cat.put(**_envelope(rec, final, older))
    # An interrupted exception leaves neither a version nor a control entry.
    with pytest.raises(RuntimeError):
        cat.put(**_envelope(rec, final, older, reports_absent_state=True, fail_before_commit=True))
    assert game(cat, gid)["version"] == rec["version"] and not exceptions(cat)
    filed = cat.put(**_envelope(rec, final, older, reports_absent_state=True))
    assert filed["version"] == rec["version"] + 1 and len(exceptions(cat)) == 1
    # Once a final is filed, an older contrary final is refused even with the request (the review's home score 11).
    now = game(cat, gid)
    with pytest.raises(ValueError, match="stale observation"):
        cat.put(**_envelope(now, {**final, "home_score": 11}, "2026-12-19T00:00:00+00:00", reports_absent_state=True))
    # And observation order now follows the newest observation of any version (the restamped snapshot), not the final's.
    with pytest.raises(ValueError, match="stale observation"):
        cat.put(**_envelope(now, {**final, "home_score": 30}, "2026-12-25T00:00:00+00:00"))
    assert game(cat, gid)["payload"]["home_score"] == 29 and len(exceptions(cat)) == 1


def test_a_contrary_later_final_against_an_accepted_one_is_adjudicated_not_replaced(cat):
    """The review's 401874403 case: accepted 29-23 (two official sources), then a later provider row of 30-23."""
    Intake(cat).fast_results(scenario.load("web/public/fast-results.json"))
    gid = 401874403
    accepted = game(cat, gid)
    assert (accepted["payload"]["home_score"], accepted["payload"]["away_score"], accepted["payload"]["result_status"]) == (29, 23, "confirmed")
    post = scenario.load("data/cfbd-2026-postseason.json")
    row = next(r for r in post["games"] if r["game_id"] == gid)
    later = "2027-01-01T13:00:00+00:00"
    contrary = Intake(cat).games({**post, "retrieved_at": later, "games": [dict(row, completed=True, home_score=30, away_score=23)]},
                                 mechanism="cfbd_postseason")
    assert contrary["outcomes"] == {"conflict": 1}
    assert game(cat, gid)["version"] == accepted["version"] and game(cat, gid)["payload"]["home_score"] == 29
    cases = [c for c in cat.current(["conflict_case"]) if c["payload"]["game_id"] == accepted["record_id"]]
    assert len(cases) == 1 and cases[0]["payload"]["status"] == "open" and cases[0]["verification"] == "unresolved"
    # A single publisher's different provisional final cannot replace it either.
    one = {"generated_at": later, "events": [{"game_id": gid, "home": row["home"], "away": row["away"], "home_score": 31,
                                              "away_score": 23, "observed_at": "2027-01-01T13:05:00+00:00", "status": "provisional",
                                              "source": "https://example-school.edu/calendar.ics"}]}
    assert Intake(cat).fast_results(one)["events"] == {gid: "conflict"} and game(cat, gid)["payload"]["home_score"] == 29
    # An explicitly corrected result (the rapid pipeline's corroborated correction) is the correction authority.
    fixed = {**one, "events": [{**one["events"][0], "home_score": 30, "status": "corrected", "observed_at": "2027-01-01T13:10:00+00:00"}]}
    assert Intake(cat).fast_results(fixed)["events"] == {gid: "correction"}
    now = game(cat, gid)
    assert now["payload"]["home_score"] == 30 and now["version"] == accepted["version"] + 1
    assert cat.resolve(now["record_id"], version=accepted["version"])["payload"]["home_score"] == 29   # history kept


def test_a_provider_final_may_supersede_a_single_publisher_provisional_final(cat):
    Intake(cat).fast_results(scenario.load("web/public/fast-results.json"))
    row = next(r for r in ROWS if r["status"] == "provisional")
    gid = int(row["game_id"])
    prov = game(cat, gid)["payload"]
    post = scenario.load("data/cfbd-2026-postseason.json")
    snap = next(r for r in post["games"] if r["game_id"] == gid)
    out = Intake(cat).games({**post, "retrieved_at": "2027-01-01T13:00:00+00:00",
                             "games": [dict(snap, completed=True, home_score=prov["home_score"] + 7, away_score=prov["away_score"])]},
                            mechanism="cfbd_postseason")
    assert out["outcomes"] == {"correction": 1}, cat.resolve(out["receipt"])["payload"].get("held")
    assert game(cat, gid)["payload"]["result_status"] == "confirmed"


def test_a_single_publishers_matching_final_never_downgrades_a_provider_final(cat):
    """Found while replaying the simulated post-reset refresh: a newer provisional event with the provider's own score
    was classified as a confirmation and would have filed the provider final as provisional."""
    post = scenario.load("data/cfbd-2026-postseason.json")
    snap = next(r for r in post["games"] if r["game_id"] == 401874296)
    Intake(cat).games({**post, "retrieved_at": "2027-01-01T13:00:00+00:00",
                       "games": [dict(snap, completed=True, home_score=24, away_score=25)]}, mechanism="cfbd_postseason")
    before = game(cat, 401874296)
    assert before["payload"].get("result_status") is None and before["verification"] == "verified"
    newer = {"generated_at": "2027-01-01T13:05:00+00:00", "events": [{"game_id": 401874296, "home": snap["home"], "away": snap["away"],
             "home_score": 24, "away_score": 25, "observed_at": "2027-01-01T13:05:00+00:00", "status": "provisional",
             "source": "https://example-school.edu/calendar.ics"}]}
    assert Intake(cat).fast_results(newer)["events"] == {401874296: "unchanged"}
    assert game(cat, 401874296)["version"] == before["version"] and game(cat, 401874296)["verification"] == "verified"
