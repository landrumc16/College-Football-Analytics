"""Records-room kernel: population, identity, publication, shared selection, recovery and lifecycles on real data."""
from __future__ import annotations

import json
import sqlite3

import pytest

from cfa_knowledge import Catalog
from cfa_knowledge.coverage import build as coverage
from cfa_knowledge.identity import REGISTRY_PATH, Identities, cfa_id, load_registry
from cfa_knowledge.importers import organization_registry, populate
from cfa_knowledge.lifecycle_demo import run_on_copy
from cfa_knowledge.publish import display_label, publish
from cfa_knowledge.recovery import backup, export_jsonl, restore


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    root = tmp_path_factory.mktemp("kb")
    catalog = Catalog(root / "catalog.sqlite", root / "objects")
    importer = populate(catalog, history=False)  # the 2016-2025 history is covered by test_history.py
    receipt = publish(catalog, root / "pub")
    return {"root": root, "catalog": catalog, "importer": importer, "receipt": receipt,
            "facts": json.loads((root / "pub" / "facts.json").read_bytes())}


@pytest.fixture(scope="module")
def scenario_built(tmp_path_factory, scenario_populated_root):
    """As `built`, from the frozen December 31 inputs (tests/scenario.py): Texas Tech's first-round game still ahead.
    A copy of the session's scenario catalog, published once."""
    from .conftest import catalog_copy
    root = tmp_path_factory.mktemp("kb-scenario")
    catalog = catalog_copy(scenario_populated_root, root / "catalog")
    receipt = publish(catalog, root / "pub")
    return {"root": root, "catalog": catalog, "receipt": receipt,
            "facts": json.loads((root / "pub" / "facts.json").read_bytes())}


@pytest.fixture(scope="module")
def ids():
    return Identities(load_registry())


def test_population_verifies_and_only_the_invalid_tie_is_held(built):
    report = built["catalog"].verify()
    assert report["ok"], report["problems"][:5]
    assert report["counts"]["records"] > 6500 and report["counts"]["edges"] > 10000
    gaps = built["importer"].gaps
    assert gaps == [{"record_id": cfa_id("game", "cfbd-game/401907138"), "kind": "game", "reason": "invalid completed scores"}]


def test_organization_registry_is_append_only_and_committed(ids):
    assert organization_registry(write=False) == json.loads(REGISTRY_PATH.read_text())
    assert ids.require("Miami") == ids.require("Miami (FL)")
    assert ids.require("Independent") == ids.require("FBS Independents")
    assert ids.require("Texas Tech") == cfa_id("organization", "cfbd-team-name/Texas Tech")
    assert ids.school("Not A School") is None


def test_versions_are_immutable(built):
    with sqlite3.connect(built["catalog"].path) as c, pytest.raises(sqlite3.DatabaseError, match="immutable"):
        c.execute("UPDATE versions SET title='x'")


def test_publication_reads_back_and_covers_the_outbox(built):
    pub = built["root"] / "pub"
    manifest = json.loads((pub / "manifest.json").read_bytes())
    assert manifest["generation"] == 1 and built["receipt"]["verified_readback"]
    assert not built["catalog"].pending_outbox()
    assert manifest["catalog_fingerprint"] == built["catalog"].fingerprint()
    second = publish(built["catalog"], pub)
    assert second["generation"] == 2 and second["outbox_entries_covered"] == 0


def test_shared_selector_and_structured_cfp_round(scenario_built, ids):
    f = scenario_built["facts"]
    games = {g["id"]: g for g in f["games"]}
    tt = f["by_school"][ids.require("Texas Tech")]
    game = games[tt["next_game"]]
    assert (game["home"], game["away"], game["home_seed"], game["away_seed"]) == ("Miami (FL)", "Texas Tech", 7, 10)
    assert game["display_label"] == "CFP First Round" and tt["seed"] == 10
    assert game["forecast"]["update_pending"] is False
    for school, entry in f["by_school"].items():
        if entry["next_game"]:
            g = games[entry["next_game"]]
            assert not g["completed"] and school in (g["home_id"], g["away_id"])
    # No. 2 Utah meets the winner of No. 7 Miami (FL) vs No. 10 Texas Tech: listed first as a conditional pairing, then as
    # the officially announced game once the schools' calendars name the opponent (Dec 21: Utah vs Miami (FL)).
    quarterfinal = next(g for g in f["games"] if "Utah" in (g["home"], g["away"]) and g["season_type"] == "postseason")
    assert ({g for g in (quarterfinal["home"], quarterfinal["away"])} - {"Utah"}) <= {"Texas Tech", "Miami (FL)"}
    assert quarterfinal["round"] == "quarterfinal" and quarterfinal["participation"] == "conditional"
    assert len(f["selection"]["seeds"]) == 12 and len(f["selection"]["slots"]) == 4


def test_display_label_comes_from_structured_round():
    assert display_label({"round": "first_round", "label": "College Football Playoff First Round Game"}) == "CFP First Round"
    assert display_label({"round": "quarterfinal", "label": "Fiesta Bowl - CFP Quarterfinal"}) == "Fiesta Bowl · CFP Quarterfinal"
    assert display_label({"round": None, "label": "Gator Bowl"}) == "Gator Bowl"


def test_coaches_are_never_named_from_a_continuity_source(built):
    for school in built["facts"]["schools"]:
        coach = school.get("head_coach")
        if coach:
            assert coach["name"] is None and coach["continuity"] in {"continuing", "new", "unknown"}


def test_rebuild_is_deterministic(built, tmp_path):
    again = Catalog(tmp_path / "catalog.sqlite", tmp_path / "objects")
    populate(again, history=False)
    assert again.fingerprint() == built["catalog"].fingerprint()


def test_backup_restore_export_and_tamper_detection(built, tmp_path):
    manifest = backup(built["catalog"], tmp_path / "backup")
    restored = restore(tmp_path / "backup", tmp_path / "restored")
    assert restored["ok"] and restored["fingerprint"] == manifest["fingerprint"]
    exported = export_jsonl(built["catalog"], tmp_path / "export.jsonl")
    assert exported["versions"] == built["catalog"].verify()["counts"]["versions"]
    victim = next(p for p in (tmp_path / "backup" / "objects").rglob("*") if p.is_file())
    victim.write_bytes(victim.read_bytes() + b" ")
    with pytest.raises(ValueError, match="does not match"):
        restore(tmp_path / "backup", tmp_path / "restored-2")


def test_eight_lifecycles_publish_without_analytics(scenario_built, tmp_path):
    backup(scenario_built["catalog"], tmp_path / "b")
    result = run_on_copy(tmp_path / "b")
    assert result["verify"]
    events = {r["event"]: r for r in result["receipts"]}
    assert set(events) == {"baseline", "new_game_announced", "kickoff_changed", "game_completed", "ranking_released",
                           "playoff_selection", "coaching_change", "player_transfer", "research_finding"}
    for event, r in events.items():
        if event == "baseline":
            continue
        assert r["analytics_run"] is False and r["filing_to_verified_publication_seconds"] < 300
        observed = r["observed"]
        if event == "game_completed":
            # The demonstration records a Texas Tech loss, so Texas Tech has no next game once the quarterfinal pairing
            # names the winner; a conditional quarterfinal still listing Texas Tech is the only other valid answer.
            nxt = observed.pop("texas_tech_next_game")
            facts = json.loads((scenario_built["root"] / "pub" / "facts.json").read_bytes())
            assert nxt is None or any(g["id"] == nxt and g.get("participation") == "conditional" for g in facts["games"]), nxt
        assert all(v not in (False, None) for v in observed.values()), (event, observed)
    assert events["kickoff_changed"]["observed"]["official_forecast_flagged_update_pending"] is True
    assert events["game_completed"]["observed"]["forecast_withdrawn_from_live_card"] is True
    assert events["research_finding"]["observed"]["essential_facts_unchanged_by_research"] is True


def test_coverage_inventory_matches_catalog(built):
    data = coverage(built["catalog"])
    assert len(data["cabinets"]) == 15
    assert data["totals"]["records"] == built["catalog"].verify()["counts"]["records"]
    empty = {c["code"] for c in data["cabinets"] if not c["records"]}
    assert empty == {"PL", "PR", "ME"}  # SC holds the first-party concept library


def test_acquisition_process_files_every_stage_in_its_owning_cabinet(built):
    report = built["importer"].acquisition_report
    catalog = built["catalog"]
    for row in report["inventory"]:
        key = "acquisition/" + row["key"]
        for kind, cabinet in (("research_queue", "RS"), ("source", "EV"), ("verification", "EV"), ("rights_record", "EV"),
                              ("publication", "RS"), ("followup", "RS")):
            r = catalog.resolve(cfa_id(kind, key))
            assert r["available"] and r["cabinet"] == cabinet, (kind, key)
        assert catalog.resolve(cfa_id("rights_record", key))["payload"]["open_access_is_not_permission"]
    review = {r["title"]: r for r in report["review"]}
    assert review["T formation"]["validation"] == "rejected"
    assert catalog.resolve(cfa_id("contradiction", "expertise-review/t-formation"))["available"]
    assert catalog.resolve(cfa_id("match_candidate", "expertise-review/two-point-1958"))["available"]
