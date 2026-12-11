"""Historical migration, reconciliation, lossless engine inputs and engine parity from catalog records.

Acceptance module, run explicitly (the full build takes several minutes, beyond the default suite's time budget):

    CFB_TEST_LIMIT_SECONDS=900 PYTHONPATH=src python -m pytest -q tests/knowledge/history_acceptance.py

Not named test_*.py, so the default `pytest` run (and its 5-minute budget) does not collect it.
"""
from __future__ import annotations

import gzip
import json

import pytest

from cfa_knowledge import Catalog
from cfa_knowledge.documents import DocumentFiler, apply_shape, rebuild, shape
from cfa_knowledge.engines import STEPS, engine_parity
from cfa_knowledge.identity import cfa_id
from cfa_knowledge.importers import ROOT, populate
from cfa_knowledge.reports import pinned_clock


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    root = tmp_path_factory.mktemp("history")
    catalog = Catalog(root / "catalog.sqlite", root / "objects", durable=False)
    importer = populate(catalog)
    return {"root": root, "catalog": catalog, "importer": importer, "report": importer.history_report}


def test_population_verifies_and_holds_only_the_invalid_tie(built):
    report = built["catalog"].verify()
    assert report["ok"], report["problems"][:5]
    assert report["counts"]["records"] > 50_000
    assert [g["reason"] for g in built["importer"].gaps] == ["invalid completed scores"]


def test_every_engine_input_is_filed_and_rebuilt_byte_for_byte(built):
    listed = json.loads((ROOT / "docs/knowledge/engine-inputs.json").read_bytes())["inputs"]
    engine = built["report"]["engine_inputs"]
    assert engine["documents"] == len(listed) == engine["rebuilt_byte_identical"]
    assert engine["rows_by_type"]["team_game_stat"] > 19_000 and engine["rows_by_type"]["membership"] > 1_400


def test_games_reproduce_the_independent_ncaa_review(built):
    games = built["report"]["games"]
    assert games["filed"] == 8635 and games["matches_documented_coverage"]
    assert games["score_conflicts"] == games["documented_conflicts_reproduced"] == ["401014983", "401021686", "401309645"]
    conflict = built["catalog"].resolve(cfa_id("conflict_case", "score/401014983"))
    assert conflict["verification"] == "unresolved" and conflict["payload"]["status"] == "open"
    game = built["catalog"].resolve(cfa_id("game", "cfbd-game/401014983"))
    assert game["verification"] == "unresolved"  # the disputed score is never presented as verified


def test_season_records_and_rankings_reconcile(built):
    records = built["report"]["season_records"]
    assert records["differs_from_filed_games"] == 0 and records["differs_from_accepted"] == 0
    assert records["not_in_accepted_cohort"] == records["season_conflicts_filed"] == 2
    polls = built["report"]["weekly_polls"]
    assert polls["difference_types"].get("contradiction", 0) == 0
    assert built["report"]["poll_history"]["difference_count"] == 0


def test_retrospective_rows_are_never_authentic_forecasts(built):
    record = built["catalog"].resolve(cfa_id("evaluation", "v6-paired-retrospective/2022"))
    assert record["kind"] == "evaluation" and "not authentic" in record["title"]
    assert {r["prediction_kind"] for r in record["payload"]["rows"]} == {"retrospective"}
    assert built["report"]["retrospective_predictions"]["outcomes_agree"] == built["report"]["retrospective_predictions"]["rows"]


def test_unknowns_stay_unknown(built):
    gap = built["report"]["gaps"][0]
    # The retained files lacked 2014-2015; the owner-approved acquisition filed them, and the gap is closed, not erased.
    assert gap["seasons"] == [2014, 2015] and gap["status"] == "closed" and "owner-approved" in gap["closed_by"]
    assert not built["catalog"].resolve(cfa_id("season", "football/2013"))["available"]
    assert built["report"]["foundation"]["named_coaches"] == 0
    venue = built["catalog"].current(["venue"])[0]["payload"]
    assert venue["normalized_name"] is None and venue["city"] is None


def test_shape_round_trip_restores_key_order():
    doc = {"b": 1, "a": [{"z": 1, "y": {"q": 2, "p": 3}}, {"a": 1}], "c": {"x": None}}
    assert json.dumps(apply_shape(json.loads(json.dumps(doc, sort_keys=True)), shape(doc))) == json.dumps(doc)
    assert shape({"a": 1, "b": [1, {"c": 2}]}) is None


def test_a_corrected_row_gets_a_new_version_and_old_snapshots_still_rebuild(built, tmp_path, monkeypatch):
    rel = "research/v8/fbs-membership.json"
    catalog = built["catalog"]
    snap = catalog.resolve(cfa_id("input_snapshot", "engine-input/" + rel))
    original = (ROOT / rel).read_bytes()
    changed = json.loads(original)
    changed["2016"]["Air Force"] = "Mountain West (corrected)"
    fake_root = tmp_path / "repo"
    (fake_root / rel).parent.mkdir(parents=True)
    (fake_root / rel).write_text(json.dumps(changed, indent=1) + "\n")
    import cfa_knowledge.documents as documents
    import cfa_knowledge.importers as importers
    monkeypatch.setattr(documents, "ROOT", fake_root)
    monkeypatch.setattr(importers, "ROOT", fake_root)
    DocumentFiler(built["importer"]).file(rel)
    row = catalog.resolve(cfa_id("membership", "fbs-membership/2016/Air Force"))
    assert row["version"] == 2 and row["payload"]["conference"] == "Mountain West (corrected)"
    assert rebuild(catalog, rel) == (fake_root / rel).read_bytes()
    assert rebuild(catalog, rel, snap["version"]) == original  # the version the engines read is still exact


def test_gzip_inputs_rebuild_exact_bytes(built):
    rel = "research/v8/team-games/2016.json.gz"
    raw = rebuild(built["catalog"], rel)
    assert raw == (ROOT / rel).read_bytes() and gzip.decompress(raw)


def test_engine_parity_from_catalog_inputs(built, tmp_path):
    """The unchanged advanced-statistics engine, run on code plus catalog-rebuilt inputs only, writes identical bytes."""
    steps = [s for s in STEPS if s[0] == "advanced_statistics"]
    result = engine_parity(built["catalog"], pinned_clock(), tmp_path, rebuild, steps=steps)
    assert result["all_parity"], result["steps"]
    assert result["inputs_byte_identical"] == result["external_inputs"] >= 2


def test_the_full_build_publishes_a_verified_generation(built, tmp_path):
    from cfa_knowledge.publish import publish
    receipt = publish(built["catalog"], tmp_path / "pub")
    assert receipt["verified_readback"]
    facts = json.loads((tmp_path / "pub" / "facts.json").read_bytes())
    tech = next(s for s in facts["schools"] if s["name"] == "Texas Tech")
    assert tech["conference"] == "Big 12"  # current memberships survive the historical membership rows
    index = json.loads((tmp_path / "pub" / "catalog.json").read_bytes())
    assert index["listing"]["counted"] == sum(c["records"] for c in index["cabinets"]) > 50_000  # every record counted
    sizes = {name: meta["bytes"] for name, meta in receipt["files"].items()}
    assert max(sizes.values()) < 8_000_000, sizes  # the visitor's files do not grow with the archive


def test_cross_cabinet_investigations_are_filed_with_their_inputs(built):
    everything = {f["key"]: f for f in built["importer"].investigations}
    blocked = {k: f for k, f in everything.items() if f["kind"] == "blocked"}
    filed = {k: f for k, f in everything.items() if f["kind"] != "blocked"}
    assert len(filed) == 15 and set(blocked) == {"returning-production-vs-improvement", "special-teams-contribution"}
    assert sum(1 for f in filed.values() if len(f["inputs"]) >= 2) >= 3  # read from more than one cabinet
    catalog = built["catalog"]
    for key, f in filed.items():
        result = catalog.resolve(cfa_id(f["kind"], "investigations/" + key))
        assert result["available"] and result["payload"]["limitations"] and result["payload"]["predictive_implication"]
        run = catalog.resolve(cfa_id("study_run", "investigations/" + key))
        assert run["payload"]["inputs"]["input_digest"] == result["payload"]["inputs"]["input_digest"]
        assert len(result["payload"]["result"]["interval_95"]) == 2
    kinds = {f["kind"] for f in filed.values()}
    assert kinds <= {"finding", "null_result"}
    assert "null_result" in kinds  # null results are filed, not dropped
    # The game-statistics studies carry an independent replication on both halves of the archive.
    for key in ("pace-vs-total-scoring", "turnover-margin-persistence", "explosive-margin-vs-score-margin"):
        halves = filed[key]["result"]["replication"]
        assert set(halves) == {"2016-2020", "2021-2025"} and all(h["n"] > 100 for h in halves.values())
    # Fifth-pass priority studies: a complete protocol, a stated relation to earlier work, and two-part replication.
    for key in ("home-field-opponent-adjusted", "early-season-vs-prior-season-signal", "conference-strength-persistence",
                "explosive-rate-persistence", "recruiting-talent-vs-future-wins", "turnover-margin-within-season",
                "red-zone-td-rate-persistence"):
        run = catalog.resolve(cfa_id("study_run", "investigations/" + key))["payload"]
        assert {"data", "control", "uncertainty", "validation", "leakage", "causal_statement"} <= set(run["protocol"])
        assert run["relation"] and len(filed[key]["result"]["replication"]) == 2
    adjusted = filed["home-field-opponent-adjusted"]["result"]
    assert 0 < adjusted["adjusted_home_points"] < adjusted["raw_mean_home_margin"]  # scheduling inflates the raw margin
    for key, f in blocked.items():
        # Cycle 1 filed the question as blocked (version 1); the research cycle later answers it in a new version.
        q = catalog.resolve(cfa_id("question", "investigations/" + key), version=1)["payload"]
        assert q["status"].startswith("blocked") and q["data_requirement"] and q["next_action"]
    # Every proposed topic carries a measured availability check that agrees with its status.
    topics = built["importer"].topic_review
    assert len(topics) == 20 and all(t["consistent"] for t in topics)
    assert {t["number"] for t in topics if t["status"] == "blocked"} >= {1, 8, 10}
    # The clock-rule verdict rests on the change beyond the placebo trend, not the raw before/after difference.
    clock = filed["clock-rule-plays-per-game"]["result"]
    assert len(clock["difference_beyond_trend_interval_95"]) == 2 and "placebo_difference" in clock


def test_the_concept_library_is_filed_with_evidence_status(built):
    filed = built["catalog"].current(["concept", "countermeasure", "historical_event", "scheme_fit_hypothesis"])
    # Ninth-pass expertise entries are concepts too; they follow their own department contract (checked below).
    expertise = [r for r in filed if "expertise" in r["facets"].get("subject", [])]
    concepts = [r for r in filed if r not in expertise]
    assert len(concepts) >= 50
    from cfa_knowledge import expertise as departments
    assert len(expertise) == sum(1 for _, e in departments.entries() if e["kind"] == "concept")
    for r in expertise:
        assert (r["epistemic"], r["verification"]) == departments.STATUS[r["payload"]["evidence_status"]]
        assert "school" not in r["facets"]  # general football knowledge, never a team-specific evaluation
    from cfa_knowledge.discovery import load_all
    from cfa_knowledge.importers import source
    from cfa_knowledge.public_knowledge import LEDGER, reevaluate
    public = load_all(source(LEDGER))  # the base ledger plus accepted discovery batches, as filed
    for r in concepts:
        status = r["payload"]["evidence_status"]
        expected = {
            "general_definition": ("fact", "provisional"), "pending_citation": ("fact", "unresolved"),
            "commonly_described_interaction": ("hypothesis", "unresolved"), "hypothesis": ("hypothesis", "registered")}[status]
        # Only a reviewed public entry re-evaluates a library concept, exactly as the practical standard states.
        revised = reevaluate(r["payload"], public)
        assert (r["epistemic"], r["verification"]) == (revised[:2] if revised else expected)
        assert ("public_knowledge" in r["payload"]) == bool(revised)  # every re-evaluation names its public entry
        assert "school" not in r["facets"]  # no team-specific tactical evaluation


# ------------------------------------------------------------------------------------------------ sixth pass
def test_the_approved_backfill_reconciles_with_the_provider(built):
    acquired = built["importer"].acquired
    assert acquired["status"] == "filed" and acquired["calls"] == {"ok": 54, "failed": 0, "failed_items": []}
    for year in ("2014", "2015"):
        season = acquired[year]
        assert season["fbs_members"] == 128 and season["records_differ"] == 0
        assert season["records_agree_with_provider"] == season["fbs_members"]  # every derived record equals the provider's
        assert season["games_filed"] > 1_400 and season["poll_snapshots"] > 30
    for kind in ("season-stats", "special-teams", "advanced-stats", "returning-production", "portal-counts"):
        assert acquired[kind] > 1_500
    catalog = built["catalog"]
    portal = catalog.current(["retention_cohort"])
    counts = [r for r in portal if "portal_counts" in r["payload"]]
    assert counts and all(set(r["payload"]["portal_counts"]) == {"transfers_in", "transfers_out", "net"} for r in counts)  # no identities


def test_research_cycle_reruns_versions_and_answers_blocked_questions(built):
    cycle = built["importer"].research_cycle
    rows = {r["key"]: r for r in cycle["studies"]}
    from cfa_knowledge.eighth_studies import STUDIES as EIGHTH
    from cfa_knowledge.seventh_studies import STUDIES as SEVENTH
    from cfa_knowledge.ninth_studies import STUDIES as NINTH
    from cfa_knowledge.tenth_studies import STUDIES as TENTH
    # 26 earlier studies, five seventh-pass, three eighth-pass, six ninth-pass and five tenth-pass
    assert len(rows) == 26 + len(SEVENTH) + len(EIGHTH) + len(NINTH) + len(TENTH) == 45
    assert not [r for r in rows.values() if r["kind"] == "failed"]
    assert sum(1 for r in rows.values() if r["kind"] == "null_result") >= 5  # null results are kept
    assert set(cycle["answered_blocked_questions"]) == {"returning-production-vs-improvement", "special-teams-contribution"}
    catalog = built["catalog"]
    changed = [r for r in rows.values() if r["outcome"] in ("new version", "verdict changed")]
    assert changed, "the 2014-2015 backfill changes at least one earlier study"
    for r in changed:
        rid = cfa_id(r["kind"], "investigations/" + r["key"])
        assert {"predicate": "supersedes", "target_version": r["previous_version"]} in [
            {k: d[k] for k in ("predicate", "target_version")} for d in catalog.dependents(rid) if d["record_id"] == rid]
    for key, r in rows.items():
        run = catalog.resolve(cfa_id("study_run", "investigations/" + key))["payload"]
        assert run["registry"]["responsible"] and run["registry"]["registration"] in ("confirmatory", "exploratory")
        assert run["cycle"] == 2 and run["registry"]["depends_on"]
    # Requirement studies: protocol, interval, replication, and a stated practical magnitude next to the significance.
    for key in ("national-proxy-trends", "coaching-change-matched", "recruiting-residual-persistence", "covid-2020-residual",
                "realignment-trajectories", "returning-production-vs-improvement", "special-teams-contribution",
                "transfer-portal-net-vs-change", "strength-persistence-2014-2025"):
        result = rows[key]["result"]
        intervals = [m["interval_95"] for m in result["measures"].values()] if key == "national-proxy-trends" else [result["interval_95"]]
        assert all(len(i) == 2 for i in intervals) and "practical_importance" in result and "not by itself" in result["note"]
    coach = rows["coaching-change-matched"]["result"]
    assert set(coach["replication"]) == {"2014-2020", "2021-2025"}


def test_accountability_evaluations_are_reproducible_study_records(built):
    acc = {a["key"]: a for a in built["importer"].research_cycle["accountability"]}
    archived = acc["accountability-official-archived"]
    assert archived["forecasts_linked"] == archived["result"]["forecasts_scored"] > 900
    assert "authentic archived pregame forecast" in archived["result"]["forecast_label"]
    assert archived["result"]["fbs_vs_fbs"]["forecasts_scored"] > 200
    run = built["catalog"].resolve(cfa_id("study_run", "accountability/accountability-official-archived"))
    assert run["payload"]["result"] == archived["result"]


def test_learning_workflow_runs_end_to_end_and_refuses_person_level_names(built):
    runs = {r["topic"]: r for r in built["importer"].learning}
    for topic in ("returning-production", "special-teams"):
        r = runs[topic]
        assert r["completed"] and [s["stage"] for s in r["stages"]] == ["question", "discovery", "permission", "extraction",
                                                                       "validation", "filing", "relationships", "application", "follow_up"]
        assert r["stages"][0]["evidence"]["blocked_version"]  # the question was filed as blocked before the data existed
    names = runs["coach-names"]
    assert not names["completed"] and names["stopped_at"] == "permission"
    assert [s["stage"] for s in names["stages"]] == ["question", "discovery", "permission"]  # nothing extracted


def test_program_files_cover_every_fbs_program_with_sixth_pass_sections(built):
    from cfa_knowledge.program_intelligence import build_all
    data = build_all(built["catalog"])
    assert data["population"] >= 134
    labels = {p["trajectory"]["direction"] for p in data["programs"]}
    assert labels <= {"rising", "falling", "steady", "inconclusive", None}
    for p in data["programs"]:
        t = p["trajectory"]
        if t["direction"] in ("rising", "falling"):
            assert t["distinguishable_from_flat"]  # a direction only when the interval excludes zero
        if t["direction"] == "steady":           # steady only when the whole interval sits inside the margin
            m = t["equivalence_margin_points_per_season"]
            assert -m <= t["slope_95_interval"][0] and t["slope_95_interval"][1] <= m
        if t["direction"] == "inconclusive":
            assert not t["distinguishable_from_flat"]
    tech = next(p for p in data["programs"] if p["team"] == "Texas Tech")
    assert tech["seasons"][0]["season"] == 2014 and len(tech["development"]["by_season"]) == 12
    assert tech["coaching_association"]["controls"] and tech["implications"][0]["next_season_rating_range"]
    assert any(s["measure"] == "Net starting field position" for s in tech["strengths"] + tech["weaknesses"]) or tech["special_teams"]["by_season"]
    assert all("names" not in g or "not named" in g for g in tech["evidence_gaps"])
