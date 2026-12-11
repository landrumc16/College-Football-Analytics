"""Ninth pass: expertise departments, concept-statistic indicators, multi-department lenses, ninth-pass studies and the
reconciled requirements ledger."""
from __future__ import annotations

import json
import random
from pathlib import Path
from types import SimpleNamespace

from cfa_knowledge import demonstrations, discovery, expertise, ninth_studies as ns, requirements_ledger

from .test_seventh_pass import _league, _record

ROOT = Path(__file__).resolve().parents[2]


def test_expertise_departments_validate_and_cover_every_department():
    assert expertise.validate() == []
    cov = expertise.coverage()
    counts = {d: c["entries"] for d, c in cov["departments"].items()}
    assert set(counts) == set(expertise.DEPARTMENTS) and sum(counts.values()) >= 200
    assert min(counts.values()) >= 15
    rubrics = [e for _, e in expertise.entries() if e["kind"] == "position_rubric"]
    assert len(rubrics) >= 20 and all(all(e.get(f) for f in expertise.RUBRIC_FIELDS) for e in rubrics)
    # Identifiers are unique; most entries deepen an existing library concept (validate checks each named concept exists).
    ids = [e["id"] for _, e in expertise.entries()]
    assert len(ids) == len(set(ids)) and sum(1 for _, e in expertise.entries() if e.get("deepens")) >= 150


def test_public_record_entries_cite_sources_and_general_definitions_claim_no_team_observation():
    srcs = {s["id"] for s in expertise.load()["sources"]["sources"]}
    for _, e in expertise.entries():
        assert set(e.get("sources", [])) <= srcs
        if e["evidence_status"] == "public_record":
            assert e.get("sources")
    assert "not" in expertise.INDICATOR_NOTE.lower()


def _ctx():
    ctx = _league(teams=40, seasons=range(2018, 2026))
    ctx.tables["membership"] = {(t, s): 1 for s in ctx.ratings for t in ctx.ratings[s]}
    ctx.tables.setdefault("development_measure", {})
    ctx.tables.setdefault("retention_cohort", {})
    ctx.games_played = {}
    rng = random.Random(5)
    talent = {(t, s): rng.gauss(0, 1) for s in ctx.ratings for t in ctx.ratings[s]}
    ctx.talent = lambda t, s: (talent.get((t, s)), [])
    ctx.rating = lambda t, s: ctx.ratings.get(s, {}).get(t)
    return ctx


def test_indicators_compute_from_catalog_payloads_with_oriented_percentiles():
    ctx = _ctx()
    teams = {t for t in ctx.ratings[2024]}
    vals = expertise.season_values(ctx, "off_success_rate", 2024, teams)
    assert len(vals) == 40
    best = max(vals, key=vals.get)
    assert expertise.percentile(vals, best, True) == 100 and expertise.percentile(vals, best, False) == 0
    assert expertise.percentile(dict(list(vals.items())[:10]), best, True) is None  # fewer than 20 teams: no percentile
    prof = expertise.profile(ctx, best, 2024, ["off_success_rate", "returning_production"], teams)
    assert prof["off_success_rate"]["percentile"] == 100 and prof["returning_production"]["value"] is None


def test_lenses_combine_departments_and_never_claim_a_verified_observation(monkeypatch):
    assert demonstrations.validate() == []
    ctx = _ctx()
    monkeypatch.setattr(demonstrations, "_study_value", lambda catalog, key, field: {"study": key, "statement": None, "value": None})
    teams = set(ctx.ratings[2024])
    out = demonstrations.explain(None, ctx, "t0", 2024, teams)
    assert [l["id"] for l in out] == [l["id"] for l in demonstrations.LENSES]
    for lens in out:
        fr = lens["football_reading"]
        assert fr["verified_for_program"] is False and len(fr["departments"]) >= 2 and "not an observation" in fr["caution"]
        assert lens["statistical_indicators"]["kind"] == "derived_statistic" and lens["unknown"].endswith("are filed.")


def test_persistence_study_flags_mechanical_talent_persistence_and_keeps_it_out_of_stable_traits(monkeypatch):
    ctx = _ctx()
    monkeypatch.setattr(ns, "context", lambda catalog: ctx)
    monkeypatch.setattr(ns, "_inputs", lambda catalog, ctx, used: SimpleNamespace(summary=lambda: {"records": len(used)}))
    r = ns.indicator_persistence(None)
    rows = {x["indicator"]: x for x in r["result"]["indicators"]}
    assert "caution" in rows["four_class_talent"] and "four_class_talent" not in r["result"]["stable_traits"]
    assert rows["off_success_rate"]["pairs"] >= 60 and "year_to_year_r" in rows["off_success_rate"]
    assert ns.TACTICAL_LIMIT in r["limitations"] and r["protocol"]["registration"]["type"] == "exploratory"


def test_blue_chip_ratio_and_four_class_measure_are_compared_on_the_same_team_seasons(monkeypatch):
    ctx = _ctx()
    rng = random.Random(9)
    talent = {}
    for (t, s), rec in ctx.tables["recruiting_class_snapshot"].items():
        b = rng.random()
        rec["payload"]["recruiting"]["blue_chip_share"] = b
        talent[(t, s)] = b + rng.gauss(0, 0.05)
    ctx.talent = lambda t, s: (sum(talent[(t, y)] for y in range(s - 3, s + 1)) / 4 if all((t, y) in talent for y in range(s - 3, s + 1)) else None, [])
    monkeypatch.setattr(ns, "context", lambda catalog: ctx)
    monkeypatch.setattr(ns, "_inputs", lambda catalog, ctx, used: SimpleNamespace(summary=lambda: {"records": len(used)}))
    r = ns.blue_chip_vs_four_class(None)
    res = r["result"]
    assert res["team_seasons"] == 40 * 5 and res["spearman"] > 0.9 and r["supported"]
    assert set(res["same_season_rating_r2"]) == {"blue_chip_ratio", "four_class_talent", "both"}


def test_requirements_ledger_reconciles_every_row_into_one_status():
    ledger = requirements_ledger.build()
    rows = ledger["requirements"]
    assert len(rows) == 104 and {r["status"] for r in rows} <= {"implemented", "partial", "blocked", "not_started"}
    assert ledger["total"] == sum(ledger["counts"].values()) == 104
    committed = json.loads((ROOT / "data/knowledge/requirements-ledger.json").read_text())
    assert committed["counts"] == ledger["counts"]  # the committed ledger is current
    assert all(r["blocked_by"] for r in rows if r["status"] == "blocked")


def test_ninth_pass_discovery_batch_extends_the_public_ledger():
    # Every committed batch is validated against the ledger and earlier batches in test_eighth_pass.
    assert (ROOT / "data/knowledge/public/batches/2026-12-10-c4.json").exists()
    assert len(discovery.load_all()["entries"]) >= 130
