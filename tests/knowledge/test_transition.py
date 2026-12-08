"""Staged operational transition: stages fail closed, segments are measured separately, unknowns stay unknown."""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

import pytest

from cfa_knowledge import Catalog
from cfa_knowledge.importers import populate
from cfa_knowledge.transition import (REPRESENTATIVE, STAGES, current_stage, cycle, gate, rehearse, report,
                                      validate_games)

from .test_intake import DONE, T, artifact, one_game


@pytest.fixture(scope="module")
def cat(tmp_path_factory):
    root = tmp_path_factory.mktemp("transition")
    catalog = Catalog(root / "catalog.sqlite", root / "objects", durable=False)
    populate(catalog, history=False)
    return catalog


def test_stage_defaults_to_dormant_and_fails_closed():
    assert current_stage({}) == "dormant"
    assert current_stage({"RECORDS_ROOM_STAGE": "Observation "}) == "observation"
    assert current_stage({"RECORDS_ROOM_STAGE": "publish-everything"}) == "dormant"
    assert [s for s, f in STAGES.items() if f["publishes_site"]] == ["active"]


def test_dormant_files_nothing(cat, tmp_path):
    before = cat.fingerprint()
    doc = one_game(artifact("data/cfbd-2026-games.json"), DONE, T(10), home_score=51)
    assert cycle(cat, doc, tmp_path / "gen", stage="dormant") == {"stage": "dormant", "filed": False, "items": []}
    assert cat.fingerprint() == before and not (tmp_path / "gen").exists()


def test_invalid_artifact_is_rejected_before_filing(cat, tmp_path):
    before = cat.fingerprint()
    doc = one_game(artifact("data/cfbd-2026-games.json"), DONE, T(11))
    del doc["games"][0]["completed"]
    assert validate_games(doc) == ["row 0: missing completed"]
    out = cycle(cat, doc, tmp_path / "gen", stage="observation")
    assert out["filed"] is False and out["rejected"] and cat.fingerprint() == before


def test_parallel_publishes_privately_and_observation_reads_back(cat, tmp_path):
    games = artifact("data/cfbd-2026-games.json")
    par = cycle(cat, one_game(games, DONE, T(20), home_score=52), tmp_path / "gen", stage="parallel")
    item = par["items"][0]["chain"]
    assert par["outcomes"] == {"correction": 1} and item["published"]["origin"] == "local"
    assert item["readback"] == {"at": None, "origin": None}  # stage 2 has no independent reader
    prod = {f"game:{DONE}": {"available_after": T(-100), "detected_at": T(-40)}}
    obs = cycle(cat, one_game(games, DONE, T(30), home_score=53), tmp_path / "gen", stage="observation", production=prod)
    chain = obs["items"][0]["chain"]
    assert chain["readback"]["origin"] == "local" and chain["source_available"]["origin"] == "production"
    assert chain["detected"] == {"at": T(-40), "origin": "production"}
    rep = report(obs["items"])
    assert rep["segments"]["source_available->detected"]["items"] == 1
    assert rep["segments"]["detected->validated"] == dict(rep["segments"]["detected->validated"], items=0, excluded_mixed_origin=1)
    assert rep["objective"]["status"] == "unknown" and rep["actual_event_chains_complete"] == 0


def _actual(key, start, delay):
    s = start + timedelta(hours=4)
    at = lambda x: {"at": (s + timedelta(seconds=x)).isoformat(), "origin": "production"}
    return {"key": key, "chain": {"event": {"at": start.isoformat(), "origin": "artifact"}, "source_available": at(0),
                                  "detected": at(30), "validated": at(31), "filed": at(32), "published": at(delay - 10),
                                  "readback": at(delay)}}


def _season(slow=0):
    first = datetime(2026, 9, 5, 16, tzinfo=timezone.utc)  # a Saturday
    days = [first + timedelta(days=d) for d in (0, 1, 7, 8, 14, 15)]
    items = [_actual(f"game:{i}", days[0] if i < 40 else days[1 + i % 5], 400 if i < slow else 120) for i in range(100)]
    return items + [_actual(f"poll:ap:{w}", days[w % 6], 90) for w in range(6)]


def test_objective_needs_representative_complete_actual_chains():
    met = report(_season())
    assert met["representative"] and met["coverage"]["busiest_day_games"] == 40 and met["coverage"]["saturdays"] == 3
    assert met["objective"]["status"] == "met" and met["objective"]["share_within"] == 1.0
    assert report(_season(slow=10))["objective"]["status"] == "not met"
    few = report(_season()[:60])
    assert not few["representative"] and few["objective"]["status"] == "unknown"
    assert gate(met, android_passed=True, owner_approved_sha="abc", stage="observation") == []
    blockers = gate(few, stage="parallel")
    assert len(blockers) == 5 and any("not representative" in b for b in blockers)
    assert set(REPRESENTATIVE) <= set(few["coverage"])


def test_rehearsal_replays_actual_ledger_events(tmp_path):
    ledger = {"items": {f"game:{DONE}": {"available_after": "2026-09-06T02:10:00+00:00", "detected_at": "2026-09-06T02:12:00+00:00"},
                        "poll:ap_top25:2": {"available_after": "2026-09-07T18:00:00+00:00"},
                        "game:1": {"available_after": "2026-09-06T02:10:00+00:00"}}}
    (tmp_path / "ledger.json").write_text(json.dumps(ledger))
    out = rehearse(tmp_path / "ledger.json", tmp_path / "reh")
    assert out["replayed"] == 1 and {s["key"] for s in out["skipped"]} == {"poll:ap_top25:2", "game:1"}
    seg = out["report"]["segments"]
    assert seg["source_available->detected"] == dict(seg["source_available->detected"], items=1, median_seconds=120.0)
    assert seg["validated->filed"]["items"] == 1 and seg["published->readback"]["items"] == 1
    assert out["report"]["objective"]["status"] == "unknown" and out["stage_default"] == "dormant"
    assert any("not representative" in b for b in out["gate"])
