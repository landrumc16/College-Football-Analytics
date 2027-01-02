"""Universal intake: existing acquisition artifacts filed through the filing service, in an isolated catalog."""
from __future__ import annotations

import copy
import json
from datetime import datetime, timedelta

import pytest

from cfa_knowledge import Catalog
from cfa_knowledge.identity import cfa_id
from cfa_knowledge.importers import ROOT, populate
from cfa_knowledge.intake import Intake, Interrupted, run
from cfa_knowledge.publish import publish

DONE, UPCOMING = 401856634, 401874403  # Alabama-East Carolina (final); Tulsa-Kennesaw State bowl (scheduled, forecast pinned)


def _newest_artifact():
    times = [json.loads((ROOT / rel).read_bytes())[key] for rel, key in (("data/cfbd-2026-games.json", "retrieved_at"),
             ("data/cfbd-2026-postseason.json", "retrieved_at"), ("data/poll-2026-snapshot.json", "retrieved_at"))]
    return max(datetime.fromisoformat(t) for t in times)


def T(seconds):
    """Observation times a few seconds after the newest artifact: later than what is filed, never in the future."""
    return (_newest_artifact() + timedelta(seconds=seconds)).isoformat()


def ST(seconds):
    """Observation times just after the frozen scenario's newest observation (tests/scenario.py)."""
    import scenario
    return (datetime.fromisoformat(scenario.latest_observation()) + timedelta(seconds=seconds)).isoformat()


def artifact(rel):
    return json.loads((ROOT / rel).read_bytes())


def one_game(snapshot, game_id, retrieved_at, **change):
    doc = copy.deepcopy(snapshot)
    doc["games"] = [dict(g, **change) for g in doc["games"] if g["game_id"] == game_id]
    doc["retrieved_at"] = retrieved_at
    return doc


@pytest.fixture(scope="module")
def cat(tmp_path_factory, populated_root):
    from .conftest import catalog_copy
    return catalog_copy(populated_root, tmp_path_factory.mktemp("intake"))


def game(cat, gid):
    return cat.resolve(cfa_id("game", f"cfbd-game/{gid}"))


def test_replaying_every_current_artifact_changes_nothing(cat, tmp_path):
    # On a copy: replaying files today's official-source finals, which must not change the shared catalog that the
    # other tests read (their scheduled games become finals as the real season goes on).
    from .conftest import catalog_copy
    cat = catalog_copy(cat.path.parent, tmp_path / "copy")
    expectations = replay_expectations(cat, json.loads((ROOT / "web/public/fast-results.json").read_bytes()))
    before = cat.fingerprint()
    result = run(cat, ROOT, publish_dir=tmp_path / "pub")
    outcomes = {r["mechanism"]: r["outcomes"] for r in result["receipts"]}
    assert set(outcomes["cfbd_refresh"]) <= {"unchanged", "held_for_review"} and outcomes["cfbd_refresh"]["held_for_review"] == 1
    assert set(outcomes["poll_refresh"]) == {"unchanged"} and outcomes["cfp_selections"] == {"unchanged": 1}
    # Each event is checked against its own game's state before the replay (no aggregate allowance):
    #   * an open game becomes a result (issue #230; owner decision 2027-01-01: a later-retrieved snapshot that lacks the
    #     final is not superior evidence);
    #   * a final with the same score is unchanged, or refused as stale only when the event is older than that game's
    #     newest observation (a newer CFBD snapshot already records it);
    #   * nothing else happens: no conflict, identity case, held game or new game.
    fast = json.loads((ROOT / "web/public/fast-results.json").read_bytes())
    fast_out = next(r for r in result["receipts"] if r["mechanism"] == "rapid_results")
    assert expectations and fast_out["events"] == expectations, {
        g: (fast_out["events"].get(g), want) for g, want in expectations.items() if fast_out["events"].get(g) != want}
    again = Intake(cat).fast_results(fast)["events"]
    # Replaying the same artifact files nothing twice: every filed result is now unchanged, every refusal repeats.
    assert again == {g: ("unchanged" if o in {"result", "confirmation"} else o) for g, o in fast_out["events"].items()}
    assert result["publication"]["verified_readback"]
    records = {k: v for k, v in cat.verify()["counts"].items() if k == "records"}
    assert records and cat.verify()["ok"] and before != cat.fingerprint()  # only run receipts were added


def replay_expectations(cat, fast):
    """The outcome each rapid event must have, from its own game's state in CAT (independent of Intake's code path)."""
    out = {}
    for e in fast["events"]:
        if e.get("status") not in Intake.RESULT_STATUSES:
            out[e["game_id"]] = f"not_filed_{e.get('status')}"
            continue
        rec = game(cat, e["game_id"])
        assert rec["available"], f"rapid event for a game the library does not list: {e['game_id']}"
        p = rec["payload"]
        if not p["completed"]:
            out[e["game_id"]] = "result"
            continue
        assert (p["home_score"], p["away_score"]) == (e["home_score"], e["away_score"]), f"live score conflict: {e['game_id']}"
        standing = p.get("result_status") or "confirmed"       # a provider final without official standing
        claimed = Intake.RESULT_STATUSES[e["status"]]
        if claimed == "provisional" and standing in {"confirmed", "corrected"}:
            claimed = standing                                  # a confirmed final is never downgraded
        older = (e.get("observed_at") or "") < (cat.newest_observation(rec["record_id"]) or "")
        out[e["game_id"]] = "unchanged" if claimed == standing else ("stale_refused" if older else "confirmation")
    return out


def test_correction_then_stale_then_conflict(cat):
    base = artifact("data/cfbd-2026-games.json")
    intake = Intake(cat)
    corrected = intake.games(one_game(base, DONE, T(4), home_score=49))
    assert corrected["outcomes"] == {"correction": 1}
    assert game(cat, DONE)["payload"]["home_score"] == 49 and game(cat, DONE)["version"] == 2
    stale = intake.games(one_game(base, DONE, T(2)))  # an older snapshot arrives late
    assert stale["outcomes"] == {"stale_refused": 1} and game(cat, DONE)["payload"]["home_score"] == 49
    clash = intake.games(one_game(base, DONE, T(4), home_score=50), mechanism="second_source")
    assert clash["outcomes"] == {"conflict": 1} and game(cat, DONE)["payload"]["home_score"] == 49
    cases = [c for c in cat.current(["conflict_case"]) if c["payload"].get("game_id") == game(cat, DONE)["record_id"]]
    assert len(cases) == 1 and cases[0]["payload"]["status"] == "open"


@pytest.fixture
def scenario_cat(tmp_path, scenario_populated_root):
    """The frozen December 31 scenario (tests/scenario.py), in which the bowl UPCOMING is still to be played."""
    from .conftest import catalog_copy
    return catalog_copy(scenario_populated_root, tmp_path / "intake-scenario")   # each test its own copy


def test_missed_runs_catch_up_and_retries_are_idempotent(scenario_cat):
    import scenario
    cat = scenario_cat
    post = scenario.load("data/cfbd-2026-postseason.json")
    intake = Intake(cat)
    original = game(cat, UPCOMING)
    # Refreshes were missed; the next artifact carries everything that changed meanwhile (here, a moved kickoff).
    later = one_game(post, UPCOMING, ST(5), start_date="2026-12-12T18:00:00.000Z")
    first = intake.games(later, mechanism="cfbd_postseason")
    assert first["outcomes"] == {"kickoff_change": 1}
    current = game(cat, UPCOMING)
    assert current["version"] == original["version"] + 1 and current["payload"]["start_date"] == "2026-12-12T18:00:00.000Z"
    assert current["payload"]["label"] == original["payload"]["label"]  # fields intake does not own are preserved
    again = intake.games(later, mechanism="cfbd_postseason")  # the workflow retried the same artifact
    assert again["outcomes"] == {"unchanged": 1} and again["receipt"] == first["receipt"]
    assert game(cat, UPCOMING)["version"] == current["version"]


def test_results_and_future_claims(cat):
    base = artifact("data/cfbd-2026-games.json")
    future = Intake(cat).games(one_game(base, DONE, "2099-01-01T00:00:00+00:00", home_score=60))
    assert future["outcomes"] == {"held_for_review": 1}  # an observation dated in the future is not evidence
    receipt = cat.resolve(future["receipt"])["payload"]
    assert "future observation" in receipt["held"][0]["reason"]


def test_dependent_forecasts_are_marked_update_pending(scenario_populated_root, tmp_path):
    """Self-contained (the review found it depended on the missed-run test's kickoff change): its own copy, its own change."""
    import scenario
    from .conftest import catalog_copy
    cat = catalog_copy(scenario_populated_root, tmp_path / "own")
    post = scenario.load("data/cfbd-2026-postseason.json")
    moved = Intake(cat).games(one_game(post, UPCOMING, ST(5), start_date="2026-12-12T18:00:00.000Z"), mechanism="cfbd_postseason")
    assert moved["outcomes"] == {"kickoff_change": 1}
    pinned = [f for f in cat.current(["forecast"]) if f["stale_dependencies"]]
    assert any(d["record_id"] == game(cat, UPCOMING)["record_id"] for f in pinned for d in f["stale_dependencies"])


def test_an_interrupted_artifact_leaves_no_partial_state_and_a_rerun_completes(cat):
    base = artifact("data/cfbd-2026-games.json")
    ids = [g["game_id"] for g in base["games"] if g["completed"]][5:8]
    doc = copy.deepcopy(base)
    doc["retrieved_at"] = T(6)
    doc["games"] = [dict(g, home_score=g["home_score"] + 1) for g in base["games"] if g["game_id"] in ids]
    before = cat.fingerprint()
    with pytest.raises(Interrupted):
        Intake(cat, fail_after=2).games(doc)
    assert cat.fingerprint() == before and all(game(cat, i)["version"] == 1 for i in ids)
    assert Intake(cat).games(doc)["outcomes"] == {"correction": 3}


def test_season_transition_opens_the_next_season_without_touching_this_one(cat, tmp_path):
    base = artifact("data/cfbd-2026-games.json")
    nxt = {"season": 2027, "retrieved_at": T(7),
           "games": [{"game_id": 990000001, "season": 2027, "week": 1, "home": "Texas Tech", "away": "Utah", "completed": False,
                      "home_score": None, "away_score": None, "neutral_site": False, "start_date": "2027-09-04T23:00:00.000Z"}]}
    before = publish(cat, tmp_path / "a")
    out = Intake(cat).games(nxt)
    assert out["outcomes"] == {"new": 1}
    assert cat.resolve(cfa_id("season", "football/2027"))["available"]
    assert game(cat, 990000001)["payload"]["season"] == 2027
    after = publish(cat, tmp_path / "b")
    facts_a = json.loads((tmp_path / "a" / "facts.json").read_bytes())
    facts_b = json.loads((tmp_path / "b" / "facts.json").read_bytes())
    assert facts_a["games"] == facts_b["games"]  # the 2026 essential publication is unchanged by 2027 filings
    assert before["verified_readback"] and after["verified_readback"]
    assert len(base["games"]) > 0


def test_ranking_revision_and_unknown_names(cat):
    snap = artifact("data/poll-2026-snapshot.json")
    revised = copy.deepcopy(snap)
    revised["retrieved_at"] = revised["ap_retrieved_at"] = T(8)
    revised["ap_top25"][0]["team"], revised["ap_top25"][1]["team"] = snap["ap_top25"][1]["team"], snap["ap_top25"][0]["team"]
    assert Intake(cat).polls(revised)["outcomes"]["revised"] == 1
    unknown = copy.deepcopy(revised)
    unknown["retrieved_at"] = unknown["ap_retrieved_at"] = T(9)
    unknown["ap_top25"][3]["team"] = "Not A Real School"
    out = Intake(cat).polls(unknown)["outcomes"]
    assert out["identity_case"] == 1  # never guessed; the whole release waits for review


def test_a_lagging_snapshot_never_withdraws_a_confirmed_final(scenario_cat):
    import scenario   # needs a postseason game still to play: the frozen December 31 scenario always has one
    cat = scenario_cat
    post = scenario.load("data/cfbd-2026-postseason.json")
    gid = next(g["game_id"] for g in post["games"] if not g.get("completed") and g["game_id"] != UPCOMING
               and game(cat, g["game_id"])["available"])
    confirmed = {"generated_at": ST(10), "revision": 1, "events": [{"game_id": gid, "home_score": 27, "away_score": 24,
                                                                    "observed_at": ST(10), "status": "confirmed"}]}
    assert Intake(cat).fast_results(confirmed)["outcomes"] == {"result": 1}
    lagging = Intake(cat).games(one_game(post, gid, ST(11)), mechanism="cfbd_postseason")  # CFBD has not reported it yet
    assert lagging["outcomes"] == {"held_for_review": 1}
    current = game(cat, gid)["payload"]
    assert current["completed"] and (current["home_score"], current["away_score"]) == (27, 24)
    assert "not withdrawn" in cat.resolve(lagging["receipt"])["payload"]["held"][0]["reason"]


def test_production_ledger_and_harness_timings_are_reported_separately():
    from cfa_knowledge.reliability import production_ledger_summary
    r = production_ledger_summary()
    assert r["local_processing_harness"]["events"] >= 20
    prod = r["production_actual_events"]
    assert prod["events"] >= 1 and prod["source_available_to_public"]["events"] <= prod["events"]
    if prod["source_available_to_public"]["events"] < 20:
        assert r["objective_95_percent_within_5_minutes"] == "unknown in production"
