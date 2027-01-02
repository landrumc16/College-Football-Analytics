"""Issue #230: the library receives verified scores without CFBD and releases essential facts independently of analytics.

Covers the fallbacks the owner listed: CFBD quota 0 (no provider call at all), stale and conflicting observations,
corrections, phantom games, a failed calculation or test, and a release that would replace newer published facts.
Every test files into its own catalog, so real games finishing during the season never change these results.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from cfa_knowledge.identity import cfa_id
from cfa_knowledge.importers import ROOT
from cfa_knowledge.intake import Intake
from cfa_knowledge.publish import publish
from cfa_knowledge.site_release import integrity, regressions, release

import scenario

# Scenario tests run on the frozen December 31 inputs, so their clock starts just after the newest observation in
# them. It is fixed: the live data moving on never makes these observations stale.
BASE = datetime.fromisoformat(scenario.latest_observation()) + timedelta(minutes=1)


def T(minutes):
    return (BASE + timedelta(minutes=minutes)).isoformat()


@pytest.fixture(autouse=True)
def zero_cfbd_quota(monkeypatch):
    """CFBD remaining calls = 0: any network request fails the test."""
    import urllib.request

    def refuse(*a, **k):
        raise AssertionError("network request made while CFBD quota is zero")
    monkeypatch.setattr(urllib.request, "urlopen", refuse)


@pytest.fixture
def cat(scenario_populated_root, tmp_path):
    """A copy of the catalog built from the frozen December 31 scenario, which still has postseason games to play."""
    from .conftest import catalog_copy
    return catalog_copy(scenario_populated_root, tmp_path / "catalog")


@pytest.fixture(scope="module")
def published_facts(populated_root, tmp_path_factory):
    """One generation of the unchanged catalog, shared by the read-only integrity and regression tests."""
    from .conftest import catalog_copy
    root = tmp_path_factory.mktemp("facts")
    publish(catalog_copy(populated_root, root / "catalog"), root / "gen", season=2026)
    return json.loads((root / "gen" / "facts.json").read_bytes())


def scheduled(cat, n=1):
    """Postseason games the catalog lists as unplayed (whatever the real calendar has reached)."""
    out = [r for r in cat.current(["game"]) if r["payload"].get("season_type") == "postseason"
           and r["payload"].get("provider_game_id") and not r["payload"]["completed"]]
    assert len(out) >= n
    return [r["payload"] for r in sorted(out, key=lambda r: r["payload"]["provider_game_id"])[:n]]


def event(g, home, away, at, status="provisional", source="https://example-school.edu/calendar.ashx/calendar.ics?sport_id=3"):
    return {"game_id": g["provider_game_id"], "home": g["home"], "away": g["away"], "home_score": home, "away_score": away,
            "observed_at": at, "status": status, "source": source}


def feed(*events, at=None):
    return {"generated_at": at or max(e["observed_at"] for e in events), "revision": 1, "events": list(events)}


def game(cat, g):
    return cat.resolve(cfa_id("game", f"cfbd-game/{g['provider_game_id']}"))


def test_official_source_final_is_filed_without_cfbd(cat):
    g, = scheduled(cat)
    out = Intake(cat).fast_results(feed(event(g, 31, 21, T(0))))
    assert out["outcomes"] == {"result": 1}
    rec = game(cat, g)
    p = rec["payload"]
    assert p["completed"] and (p["home_score"], p["away_score"]) == (31, 21)
    assert p["result_status"] == "provisional" and p["result_source"].startswith("https://example-school.edu")
    assert rec["verification"] == "provisional"


def test_older_observation_never_replaces_a_newer_verified_record(cat):
    g, = scheduled(cat)
    Intake(cat).fast_results(feed(event(g, 31, 21, T(10))))
    version = game(cat, g)["version"]
    stale = Intake(cat).fast_results(feed(event(g, 28, 21, T(5))))
    assert stale["outcomes"] == {"stale_refused": 1}
    rec = game(cat, g)
    assert rec["version"] == version and (rec["payload"]["home_score"], rec["payload"]["away_score"]) == (31, 21)


def test_confirmation_correction_and_no_downgrade(cat):
    g, = scheduled(cat)
    cfbd = "https://api.collegefootballdata.com/games"
    Intake(cat).fast_results(feed(event(g, 31, 21, T(0))))
    confirmed = Intake(cat).fast_results(feed(event(g, 31, 21, T(30), status="confirmed", source=cfbd)))
    assert confirmed["outcomes"] == {"confirmation": 1} and game(cat, g)["payload"]["result_status"] == "confirmed"
    assert game(cat, g)["verification"] == "verified"
    # A later provisional observation of the same score does not downgrade a confirmed final.
    again = Intake(cat).fast_results(feed(event(g, 31, 21, T(40))))
    assert again["outcomes"] == {"unchanged": 1} and game(cat, g)["payload"]["result_status"] == "confirmed"
    before = game(cat, g)
    # A bare "corrected" label is not authority (independent re-review): a conflict, the confirmed final stands.
    bare = Intake(cat).fast_results(feed(event(g, 31, 24, T(50), status="corrected", source=cfbd)))
    assert bare["outcomes"] == {"corrected_without_evidence": 1, "conflict": 1} and game(cat, g)["version"] == before["version"]
    # The rapid review's correction evidence (CFBD and two official publishers agree) is.
    evidence = {"reconciliation": {"status": "official_sources_agree_with_cfbd"},
                "competing_evidence": [{"source": "cfbd", "url": cfbd, "home_score": 31, "away_score": 24},
                                       {"source": "official", "home_score": 31, "away_score": 24, "publishers": ["a.edu", "b.edu"]}]}
    corrected = Intake(cat).fast_results(feed(dict(event(g, 31, 24, T(60), status="corrected", source=cfbd), **evidence)))
    assert corrected["outcomes"] == {"correction": 1}
    after = game(cat, g)
    assert after["version"] == before["version"] + 1 and after["payload"]["away_score"] == 24
    assert cat.resolve(after["record_id"], version=before["version"])["payload"]["away_score"] == 21  # prior version kept


def test_disputed_unknown_and_mismatched_results_are_never_filed(cat):
    g, h = scheduled(cat, 2)
    phantom = dict(event(g, 30, 20, T(0)), game_id=999999999)
    swapped = dict(event(h, 30, 20, T(0)), home=h["away"], away=h["home"])
    out = Intake(cat).fast_results(feed(event(g, 30, 20, T(0), status="disputed"), phantom, swapped))
    assert out["outcomes"] == {"not_filed_disputed": 1, "unknown_game_held": 1, "identity_mismatch_held": 1}
    assert not game(cat, g)["payload"]["completed"] and not game(cat, h)["payload"]["completed"]
    assert not cat.resolve(cfa_id("game", "cfbd-game/999999999"))["available"]  # no phantom game created


def test_a_lagging_cfbd_snapshot_does_not_withdraw_an_official_final(cat):
    g, = scheduled(cat)
    Intake(cat).fast_results(feed(event(g, 31, 21, T(0))))
    post = scenario.load("data/cfbd-2026-postseason.json")
    row = next(r for r in post["games"] if r["game_id"] == g["provider_game_id"])
    lagging = Intake(cat).games({**post, "retrieved_at": T(20), "games": [dict(row, completed=False, home_score=None, away_score=None)]},
                                mechanism="cfbd_postseason")
    assert lagging["outcomes"] == {"held_for_review": 1} and game(cat, g)["payload"]["completed"]


def test_a_verified_final_is_filed_though_an_incomplete_snapshot_was_retrieved_later(cat):
    """Owner decision 2027-01-01: retrieval time alone is not superior evidence. An incomplete snapshot retrieved after
    an official final was observed (the January 1 rebuild refused 35 such finals) does not make the final unfileable."""
    g, = scheduled(cat)
    post = scenario.load("data/cfbd-2026-postseason.json")
    row = next(r for r in post["games"] if r["game_id"] == g["provider_game_id"])
    later = Intake(cat).games({**post, "retrieved_at": T(30), "games": [dict(row, completed=False, home_score=None,
                                                                              away_score=None, start_date=row["start_date"][:11] + "23:59:00.000Z")]},
                              mechanism="cfbd_postseason")
    assert later["outcomes"] == {"kickoff_change": 1}   # a newer version, still unplayed
    filed = Intake(cat).fast_results(feed(event(g, 24, 17, T(10), status="confirmed"), at=T(31)))
    assert filed["outcomes"] == {"result": 1}
    payload = game(cat, g)["payload"]
    assert payload["completed"] and (payload["home_score"], payload["away_score"]) == (24, 17)
    assert any(e["action"] == "older_observation_reports_absent_state" for e in cat.control_events())


def test_the_incomplete_snapshot_exception_never_lets_an_older_final_replace_a_newer_final(cat):
    g, = scheduled(cat)
    Intake(cat).fast_results(feed(event(g, 31, 21, T(20), status="confirmed")))
    older = Intake(cat).fast_results(feed(event(g, 30, 21, T(10), status="confirmed"), at=T(21)))
    assert older["outcomes"] == {"stale_refused": 1}
    assert (game(cat, g)["payload"]["home_score"], game(cat, g)["payload"]["away_score"]) == (31, 21)
    assert not any(e["action"] == "older_observation_reports_absent_state" for e in cat.control_events())


def _generation(cat, tmp_path, name):
    out = tmp_path / name
    publish(cat, out, season=2026)
    return out


def test_release_publishes_essential_facts_and_reads_them_back(cat, tmp_path):
    g, = scheduled(cat)
    Intake(cat).fast_results(feed(event(g, 31, 21, T(0))))
    site = tmp_path / "site"
    r = release(_generation(cat, tmp_path, "gen1"), site, "a" * 40)
    assert r["released"] and r["provisional_finals"] >= 1
    manifest = json.loads((site / "manifest.json").read_bytes())
    assert set(manifest["files"]) == {"facts.json"} and manifest["source_commit"] == "a" * 40
    facts = json.loads((site / "facts.json").read_bytes())
    item = next(x for x in facts["games"] if x["provider_game_id"] == g["provider_game_id"])
    assert item["completed"] and item["result_status"] == "provisional" and "forecast" not in item
    # Nothing new from the same commit, and an unchanged catalog is not re-released.
    gen2 = _generation(cat, tmp_path, "gen2")
    assert release(gen2, site, "a" * 40)["outcome"] == "already published from this commit"
    assert release(gen2, site, "b" * 40, published_is_ancestor=True)["outcome"] == "unchanged facts"


def test_release_never_replaces_newer_published_facts(cat, tmp_path):
    site = tmp_path / "site"
    assert release(_generation(cat, tmp_path, "gen1"), site, "b" * 40)["released"]
    published = (site / "facts.json").read_bytes()
    g, = scheduled(cat)
    Intake(cat).fast_results(feed(event(g, 31, 21, T(0))))
    older = release(_generation(cat, tmp_path, "gen2"), site, "a" * 40, published_is_ancestor=False)
    assert older.get("stale") and not older["released"] and (site / "facts.json").read_bytes() == published


def test_release_refuses_tampered_or_invalid_facts_and_keeps_the_site(cat, tmp_path):
    site = tmp_path / "site"
    gen = _generation(cat, tmp_path, "gen")
    assert release(gen, site, "a" * 40)["released"]
    kept = (site / "facts.json").read_bytes()
    raw = bytearray((gen / "facts.json").read_bytes())
    raw[len(raw) // 2] ^= 1
    (gen / "facts.json").write_bytes(bytes(raw))
    assert release(gen, site, "b" * 40, True)["refused"] == ["facts.json does not match its generation manifest"]
    assert (site / "facts.json").read_bytes() == kept


def test_integrity_checks(published_facts):
    facts = published_facts
    assert integrity(facts, 2026) == []
    final = next(g for g in facts["games"] if g["completed"])
    upcoming = next(g for g in facts["games"] if not g["completed"])
    bad = json.loads(json.dumps(facts))
    tie = next(g for g in bad["games"] if g["id"] == final["id"])
    tie["away_score"] = tie["home_score"]
    nxt = next(g for g in bad["games"] if g["id"] == upcoming["id"])
    nxt["home_score"] = 7
    bad["games"].append(dict(final, id="cfa:game:duplicate"))
    problems = integrity(bad, 2026)
    assert any("tied" in p for p in problems) and any("unplayed game carries a score" in p for p in problems)
    assert any("duplicate provider game" in p for p in problems)
    synthetic = json.loads(json.dumps(facts))
    synthetic["games"][0]["synthetic"] = True
    assert any("synthetic" in p for p in integrity(synthetic, 2026))


def test_regressions_against_published_facts(published_facts):
    old = published_facts
    new = json.loads(json.dumps(old))
    final = next(g for g in new["games"] if g["completed"])
    final.update(completed=False, home_score=None, away_score=None)
    assert any("withdrawn" in p for p in regressions(new, old))
    new = json.loads(json.dumps(old))
    final = next(g for g in new["games"] if g["completed"])
    final["home_score"] += 1
    assert any("without a newer filed version" in p for p in regressions(new, old))
    final["ref"] = final["ref"].rsplit("@", 1)[0] + "@" + str(int(final["ref"].rsplit("@", 1)[1]) + 1)
    assert regressions(new, old) == []  # a filed correction is a newer version
    new = json.loads(json.dumps(old))
    poll = next(iter(new["rankings"]["latest"].values()))
    poll["week"] -= 1
    assert any("would replace published week" in p for p in regressions(new, old))


def test_scores_publish_before_any_calculation_or_test():
    """A failing bracket calculation or test cannot hold a verified score back (refresh-data.yml rapid_publication)."""
    text = (ROOT / ".github/workflows/refresh-data.yml").read_text()
    job = text.split("\n  rapid_publication:\n", 1)[1]
    steps = re.split(r"\n(?=      - (?:name|uses):)", job)
    names = [re.search(r"name: (.*)", s).group(1) for s in steps if "name:" in s]
    order = {n: i for i, n in enumerate(names)}
    validate = "Validate licensed rapid observations without provider requests"
    scores = "Publish the verified scores first (issue #230)"
    bracket = "Apply the verified finals to the postseason bracket (calculation; tested before it is published)"
    assert order[validate] < order[scores] < order["Deploy the verified scores"] < order["File the verified scores in the Records Room"] < order[bracket]
    body = {re.search(r"name: (.*)", s).group(1): s for s in steps if "name:" in s}
    assert "pytest" not in body[validate] and "--apply-rapid" not in body[validate]
    assert "rapid_results_cli" in body[validate] and "pytest" in body[bracket]
    assert "web/public/postseason-2026.json" not in body[scores]


def test_library_cycle_follows_a_refresh_whose_later_step_failed():
    text = (ROOT / ".github/workflows/records-room-stage2.yml").read_text()
    assert """contains(fromJSON('["success","failure"]'), github.event.workflow_run.conclusion)""" in text
