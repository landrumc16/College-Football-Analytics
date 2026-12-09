"""Staged operational transition acceptance: filing cycles on a real catalog and a rehearsal on actual ledger events.

Builds catalogs, so it runs in the Records Room acceptance workflow rather than the fast suite.
"""
from __future__ import annotations

import json

import pytest

from cfa_knowledge import Catalog
from cfa_knowledge.importers import populate
from cfa_knowledge.transition import cycle, rehearse, report, validate_games

from .test_intake import DONE, T, artifact, one_game


@pytest.fixture(scope="module")
def cat(tmp_path_factory):
    root = tmp_path_factory.mktemp("transition")
    catalog = Catalog(root / "catalog.sqlite", root / "objects", durable=False)
    populate(catalog, history=False)
    return catalog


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
