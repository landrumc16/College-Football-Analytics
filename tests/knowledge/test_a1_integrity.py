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
    # A "corrected" label alone is not authority (re-review counterexample: it replaced 29-23 with 31-23). It is a
    # single unsupported claim: refused as a conflict, and the accepted score stands.
    bare = {**one, "events": [{**one["events"][0], "status": "corrected", "observed_at": "2027-01-01T13:10:00+00:00"}]}
    out = Intake(cat).fast_results(bare)
    assert out["events"] == {gid: "conflict"} and out["outcomes"]["corrected_without_evidence"] == 1
    assert game(cat, gid)["version"] == accepted["version"] and game(cat, gid)["payload"]["home_score"] == 29
    # The rapid pipeline's real correction carries its evidence (CFBD and two official publishers agree on 30-23): it is
    # the correction authority, closes the case whose claim it matches, and keeps the earlier version.
    fixed = {**one, "events": [corrected_event(one["events"][0], 30, 23, "2027-01-01T13:20:00+00:00")]}
    assert Intake(cat).fast_results(fixed)["events"] == {gid: "correction"}
    now = game(cat, gid)
    assert now["payload"]["home_score"] == 30 and now["payload"]["result_status"] == "corrected"
    assert cat.resolve(now["record_id"], version=accepted["version"])["payload"]["home_score"] == 29   # history kept
    states = {c["payload"]["claims"][1]["home_score"]: c["payload"] for c in cat.current(["conflict_case"])
              if c["payload"]["game_id"] == accepted["record_id"]}
    assert states[30]["status"] == "resolved" and states[30]["resolution"]["authority"] == "rapid_evidence"
    assert states[31]["status"] == "open"                      # 31-23 was never supported: still under review


def corrected_event(base, home, away, at, publishers=("a.edu", "b.edu"), cfbd_host="api.collegefootballdata.com"):
    """A corrected rapid event shaped as rapid_results.review writes it when two official publishers agree with CFBD."""
    return {**base, "home_score": home, "away_score": away, "status": "corrected", "observed_at": at,
            "source": f"https://{cfbd_host}/games",
            "reconciliation": {"status": "official_sources_agree_with_cfbd", "opened_at": at, "resolved_at": at},
            "competing_evidence": [{"home_score": home, "away_score": away, "source": "cfbd", "url": f"https://{cfbd_host}/games", "observed_at": at},
                                   {"home_score": home, "away_score": away, "source": "official", "url": "https://a.edu/calendar.ics",
                                    "observed_at": at, "publishers": list(publishers)}]}


@pytest.mark.parametrize("change, why", [
    (dict(publishers=("a.edu",)), "one publisher"),
    (dict(publishers=("a.edu", " A.EDU ")), "the same publisher twice"),
    (dict(cfbd_host="api.collegefootballdata.com.evil.example"), "a look-alike provider host"),
])
def test_incomplete_correction_evidence_is_not_authority(cat, change, why):
    Intake(cat).fast_results(scenario.load("web/public/fast-results.json"))
    gid, rec = 401874403, game(cat, 401874403)
    p = rec["payload"]
    claim = corrected_event({"game_id": gid, "home": p["home"], "away": p["away"]}, 30, 23, "2027-01-01T13:20:00+00:00", **change)
    assert Intake(cat).fast_results({"generated_at": claim["observed_at"], "events": [claim]})["events"] == {gid: "conflict"}, why
    assert game(cat, gid)["payload"]["home_score"] == 29


def test_a_different_score_in_the_evidence_is_not_authority(cat):
    Intake(cat).fast_results(scenario.load("web/public/fast-results.json"))
    gid, p = 401874403, game(cat, 401874403)["payload"]
    claim = corrected_event({"game_id": gid, "home": p["home"], "away": p["away"]}, 30, 23, "2027-01-01T13:20:00+00:00")
    claim["competing_evidence"][1]["home_score"] = 31           # the publishers reported another score
    assert Intake(cat).fast_results({"generated_at": claim["observed_at"], "events": [claim]})["events"] == {gid: "conflict"}


def test_same_provider_authority_follows_filed_provenance_not_an_absent_status(cat):
    """Re-review counterexample: a school-calendars final with no status, then a later different CFBD final, was taken
    as the provider revising its own final."""
    post = scenario.load("data/cfbd-2026-postseason.json")
    gid = 401874296
    snap = next(r for r in post["games"] if r["game_id"] == gid)
    Intake(cat).games({**post, "retrieved_at": "2027-01-01T13:00:00+00:00", "games": [dict(snap, completed=True, home_score=24, away_score=25)]},
                      mechanism="school_calendar_listing", source="school-calendars")
    assert cat.result_origin(game(cat, gid)["record_id"])["sources"] == ["school-calendars"]
    out = Intake(cat).games({**post, "retrieved_at": "2027-01-01T14:00:00+00:00", "games": [dict(snap, completed=True, home_score=27, away_score=25)]},
                            mechanism="cfbd_postseason")
    assert out["outcomes"] == {"conflict": 1} and game(cat, gid)["payload"]["home_score"] == 24
    # The provider genuinely revising a final it filed itself remains possible (positive control).
    other = next(r for r in post["games"] if r["game_id"] == 401874404)
    first = Intake(cat).games({**post, "retrieved_at": "2027-01-01T13:00:00+00:00", "games": [dict(other, completed=True, home_score=14, away_score=10)]},
                              mechanism="cfbd_postseason")
    assert first["outcomes"] in ({"result": 1}, {"correction": 1}, {"update": 1}), first
    origin = cat.result_origin(game(cat, 401874404)["record_id"])
    assert origin["sources"] == ["cfbd"] and origin["provenance"] == "observed"
    revised = Intake(cat).games({**post, "retrieved_at": "2027-01-01T14:00:00+00:00", "games": [dict(other, completed=True, home_score=17, away_score=10)]},
                                mechanism="cfbd_postseason")
    assert revised["outcomes"] == {"correction": 1} and game(cat, 401874404)["payload"]["home_score"] == 17


def test_a_rapid_event_never_carries_provider_authority_and_attribution_is_by_exact_host(cat):
    post = scenario.load("data/cfbd-2026-postseason.json")
    other = next(r for r in post["games"] if r["game_id"] == 401874404)
    Intake(cat).games({**post, "retrieved_at": "2027-01-01T13:00:00+00:00", "games": [dict(other, completed=True, home_score=14, away_score=10)]},
                      mechanism="cfbd_postseason")
    rec = game(cat, 401874404)
    look_alike = {"game_id": 401874404, "home": other["home"], "away": other["away"], "home_score": 21, "away_score": 10,
                  "observed_at": "2027-01-01T14:00:00+00:00", "status": "confirmed",
                  "source": "https://example.org/api.collegefootballdata.com/games"}
    assert Intake(cat).fast_results({"generated_at": "2027-01-01T14:00:00+00:00", "events": [look_alike]})["events"] == {401874404: "conflict"}
    assert game(cat, 401874404)["version"] == rec["version"]
    provider_url = dict(look_alike, source="https://api.collegefootballdata.com/games", observed_at="2027-01-01T14:05:00+00:00")
    assert Intake(cat).fast_results({"generated_at": "2027-01-01T14:05:00+00:00", "events": [provider_url]})["events"] == {401874404: "conflict"}


def _publish(cat, out):
    from cfa_knowledge.publish import publish
    publish(cat, out)
    facts = json.loads((out / "facts.json").read_bytes())
    return {g["provider_game_id"]: g for g in facts["games"]}, (out / "facts.json").read_bytes()


def _case(cat, rid):
    return next(c for c in cat.current(["conflict_case"]) if c["payload"]["game_id"] == rid and c["payload"]["status"] == "open")


def test_an_open_case_is_published_as_under_review_and_adjudication_resolves_it_with_evidence(cat, tmp_path):
    Intake(cat).fast_results(scenario.load("web/public/fast-results.json"))
    gid, rec = 401874403, game(cat, 401874403)
    post = scenario.load("data/cfbd-2026-postseason.json")
    row = next(r for r in post["games"] if r["game_id"] == gid)
    before, _ = _publish(cat, tmp_path / "g1")
    assert (before[gid]["home_score"], before[gid].get("review")) == (29, None)
    Intake(cat).games({**post, "retrieved_at": "2027-01-01T13:00:00+00:00", "games": [dict(row, completed=True, home_score=30, away_score=23)]},
                      mechanism="cfbd_postseason")
    case = _case(cat, rec["record_id"])
    during, _ = _publish(cat, tmp_path / "g2")
    # The accepted score stays published, marked under review; the competing score is not published.
    assert (during[gid]["home_score"], during[gid]["verification"]) == (29, "verified")
    assert during[gid]["review"] == {"status": "under_review", "cases": [f"{case['record_id']}@{case['version']}"]}
    decision = {"decision_id": "adj-2027-001", "case_id": case["record_id"], "accepted": {"home_score": 30, "away_score": 23},
                "authority": "owner", "decided_by": "owner", "decided_at": "2027-01-01T15:00:00+00:00",
                "evidence": [{"url": "https://a.edu/boxscore/401874403", "publisher": "a.edu", "observed_at": "2027-01-01T14:50:00+00:00"}]}
    refusals = {
        "refused: authority": dict(decision, authority="implementer"),
        "refused: evidence": dict(decision, evidence=[{"url": "http://a.edu/x"}]),
        "refused: decided_at": dict(decision, decided_at="2027-01-01T15:00:00"),
        "refused: accepted score is not one of the case's claims": dict(decision, accepted={"home_score": 44, "away_score": 0}),
        "refused: newer observations since the decision (re-adjudicate)": dict(decision, decided_at="2027-01-01T12:00:00+00:00"),
        "refused: unknown case": dict(decision, case_id="cfa:conflict_case:nope"),
    }
    for expected, d in refusals.items():
        assert Intake(cat).adjudications({"decisions": [d]}) == {d["case_id"]: expected}
        assert game(cat, gid)["version"] == rec["version"]
    assert Intake(cat).adjudications({"decisions": [decision]}) == {case["record_id"]: "applied"}
    now = game(cat, gid)
    assert (now["payload"]["home_score"], now["payload"]["result_status"], now["payload"]["result_source"]) == (30, "corrected", "adjudication:adj-2027-001")
    closed = cat.resolve(case["record_id"])["payload"]
    assert closed["status"] == "resolved" and closed["resolution"]["evidence"] == decision["evidence"]
    assert cat.resolve(case["record_id"], version=case["version"])["payload"]["status"] == "open"     # history kept
    assert cat.resolve(rec["record_id"], version=rec["version"])["payload"]["home_score"] == 29
    # Idempotent: reapplying changes nothing, and republication is byte-identical.
    after, first = _publish(cat, tmp_path / "g3")
    assert Intake(cat).adjudications({"decisions": [decision]}) == {case["record_id"]: "already_resolved"}
    again, second = _publish(cat, tmp_path / "g4")
    assert (after[gid]["home_score"], after[gid].get("review")) == (30, None)
    assert json.loads(first)["games"] == json.loads(second)["games"]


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


def test_the_authority_check_itself_refuses_a_corrected_label_without_evidence(cat):
    """Defence in depth: fast_results already files an unsupported "corrected" label as provisional; the authority check
    refuses it on its own as well, so no other caller can rely on the label."""
    Intake(cat).fast_results(scenario.load("web/public/fast-results.json"))
    rec = game(cat, 401874403)
    new = {**rec["payload"], "home_score": 30, "result_status": "corrected"}
    intake = Intake(cat)
    assert intake._correction_authorized(rec["record_id"], rec["payload"], new, provider=False, evidence=None) is False
    assert intake._correction_authorized(rec["record_id"], rec["payload"], new, provider=True, evidence={"status": "corrected"}) is False
    good = corrected_event({"game_id": 401874403}, 30, rec["payload"]["away_score"], "2027-01-01T13:20:00+00:00")
    assert intake._correction_authorized(rec["record_id"], rec["payload"], new, provider=False, evidence=good) is True
