"""Regression safeguards for the two integrity defects demonstrated by the independent correction verification (2026-12-12).

1. Source eligibility (LAF-8004adbe1c): excluded, terms-pending and defunct references must not count as supporting
   evidence on any filing or coverage path; the source records and the relationship stay as historical references.
2. Audit package consistency (LAF-e72f786c89): a review package's record bodies, labels, relationships and sources come
   from one identified catalog generation.
"""
import copy
import json
import sqlite3
import tempfile
from pathlib import Path

import pytest

from cfa_knowledge import discovery, expertise, learning_cycle, library_review, public_knowledge as pk
from cfa_knowledge.catalog import Catalog
from cfa_knowledge.identity import Identities, cfa_id, load_registry
from cfa_knowledge.importers import Importer
from cfa_knowledge.library_fixtures import Fixture

ROOT = Path(__file__).resolve().parents[2]


# ------------------------------------------------------------------------------------------- source eligibility
def test_one_policy_names_every_ineligible_host():
    hosts = pk.ineligible_hosts()
    assert hosts["fivethirtyeight.com"] == "defunct"
    assert {"excluded", "terms pending", "defunct"} <= set(hosts.values())
    assert pk.source_eligibility("https://www.fivethirtyeight.com/x", hosts) == "defunct"
    assert pk.source_eligibility("https://en.wikipedia.org/wiki/X", hosts) == "eligible"


def test_expertise_coverage_counts_only_eligible_support():
    eligible = expertise.source_eligibility()
    assert eligible["n9-538-puntreturn"] == "defunct" and eligible["n9-csu-airraid"] == "defunct"
    entry = {e["id"]: e for _, e in expertise.entries()}["st/field-position-value"]
    assert entry["sources"] == ["n9-538-puntreturn"] and expertise.supporting_sources(entry, eligible) == []
    cov = expertise.coverage()["departments"]
    assert cov["special_teams"]["with_only_ineligible_sources"] >= 1
    assert all(v["with_public_sources"] + v["with_only_ineligible_sources"] <= v["entries"] for v in cov.values())


@pytest.fixture(scope="module")
def filed():
    with tempfile.TemporaryDirectory() as tmp:
        catalog = Catalog(Path(tmp) / "c.sqlite", Path(tmp) / "objects")
        imp = Importer(catalog, Identities(load_registry()))
        imp.sources()
        imp.expertise()
        assert imp.report["rejected"] == 0
        con = sqlite3.connect(Path(tmp) / "c.sqlite")

        def edges(rid):
            return {(p, t) for p, t in con.execute(
                "SELECT e.predicate, e.target FROM edges e JOIN records r ON r.id=e.record_id AND r.current_version=e.version "
                "WHERE e.record_id=?", (rid,))}
        yield catalog, edges
        con.close()


def test_expertise_entry_learned_only_from_a_defunct_source_is_not_supported(filed):
    catalog, edges = filed
    rid = expertise.record_id({"id": "st/field-position-value", "kind": "concept"})
    rec = catalog.resolve(rid)
    src = cfa_id("source", "public-web/n9-538-puntreturn")
    assert rec["verification"] == "unresolved" and "no eligible supporting source" in rec["payload"]["source_eligibility"]
    assert ("derived_from", src) not in edges(rid) and ("related_to", src) in edges(rid)  # kept, not support
    assert catalog.resolve(src)["payload"]["eligibility"] == "defunct"  # source record preserved and labelled


def test_mixed_entry_keeps_support_from_eligible_sources_only(filed):
    catalog, edges = filed
    rid = expertise.record_id({"id": "off/philosophy-air-raid", "kind": "concept"})
    e = edges(rid)
    assert ("related_to", cfa_id("source", "public-web/n9-csu-airraid")) in e
    assert ("derived_from", cfa_id("source", "public-web/n9-wiki-airraid")) in e
    assert catalog.resolve(rid)["verification"] != "unresolved"


def test_public_knowledge_claims_cite_ineligible_references_without_support(filed):
    _, edges = filed
    data = pk.apply_review(discovery.load_all(), json.loads((ROOT / pk.REVIEW).read_bytes()))
    hosts = pk.ineligible_hosts()
    sources = {s["id"]: s for s in data["sources"]}
    checked = 0
    for e in data["entries"]:
        bad = [s for s in e["sources"] if pk.source_eligibility(sources[s]["url"], hosts) != "eligible"]
        if not bad:
            continue
        got = edges(cfa_id("knowledge_claim", "public-knowledge/" + e["id"]))
        for s in bad:
            sid = cfa_id("source", "public-web/" + s)
            assert ("derived_from", sid) not in got and ("related_to", sid) in got
        checked += 1
    assert checked >= 4


def test_learning_cycle_rejects_a_defunct_reference():
    cycle = copy.deepcopy(learning_cycle.load_all()[0])
    assert learning_cycle.validate(cycle) == []  # the committed cycle is valid as filed
    old = cycle["study"][0]["source"]
    cycle["study"][0]["source"] = "n9-538-puntreturn"
    cycle["discovery"]["selected"] = [("n9-538-puntreturn" if s == old else s) for s in cycle["discovery"]["selected"]]
    for c in cycle["validation"]["claims"]:
        c["sources"] = [("n9-538-puntreturn" if s == old else s) for s in c["sources"]]
    problems = learning_cycle.validate(cycle, citation_only=True)
    assert any("defunct" in p for p in problems)


# ------------------------------------------------------------------------------------- audit package consistency
def test_package_items_come_from_one_catalog_generation(tmp_path):
    root = tmp_path / "root"
    for rel in ("data/knowledge/library/filing-standards.json", "data/knowledge/public/discovery-sources.json",
                "data/knowledge/expertise/sources.json", "data/knowledge/public-knowledge.json"):
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_bytes((ROOT / rel).read_bytes())
    (root / "data/knowledge/public/batches").mkdir(parents=True, exist_ok=True)
    fx = Fixture(tmp_path / "fx").build()
    rid = fx.put("pkg-consistency", "concept", "Corrected title", {"id": "x", "knowledge": "corrected"},
                 verification="provisional")
    stale = {"record_id": rid, "title": "Old title", "type": "concept", "classification": "XX/old",
             "information_class": "fact", "verification": "verified", "payload": {"id": "x", "knowledge": "old"}}
    (root / "data/knowledge/library/review-package.json").write_text(json.dumps({"seed": 1, "items": [stale]}))
    out = library_review.build(fx.dir, tmp_path / "out", root=root)
    pkg = json.loads((out / "library-review-chatgpt-work.json").read_text())
    item = pkg["items"][0]
    assert item["record"]["knowledge"] == "corrected" and item["verification_status"] == "provisional"
    assert item["title"] == "Corrected title" and item["classification"] != "XX/old"
    assert pkg["catalog_state"]["records"] >= 1 and len(pkg["catalog_state"]["state_sha256"]) == 64
    assert library_review.consistent(out / "library-review-chatgpt-work.json", fx.dir) == []
    # a newer version of the same record makes the earlier package detectably inconsistent; nothing is rewritten
    fx.put("pkg-consistency", "concept", "Corrected title", {"id": "x", "knowledge": "newer"}, verification="unresolved")
    assert library_review.consistent(out / "library-review-chatgpt-work.json", fx.dir)


def test_a_record_missing_from_the_generation_is_refused(tmp_path):
    root = tmp_path / "root"
    for rel in ("data/knowledge/library/filing-standards.json", "data/knowledge/public/discovery-sources.json",
                "data/knowledge/expertise/sources.json", "data/knowledge/public-knowledge.json"):
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_bytes((ROOT / rel).read_bytes())
    (root / "data/knowledge/public/batches").mkdir(parents=True, exist_ok=True)
    fx = Fixture(tmp_path / "fx").build()
    (root / "data/knowledge/library/review-package.json").write_text(json.dumps(
        {"seed": 1, "items": [{"record_id": "urn:cfa:concept:absent", "payload": {}}]}))
    with pytest.raises(ValueError, match="not in the catalog generation"):
        library_review.build(fx.dir, tmp_path / "out", root=root)


def test_report_card_periods_state_each_category():
    from cfa_knowledge import history
    m = history.snapshot_periods("report-card", {"historical_period": [2016, 2025], "as_of": "2026-12-12",
                                                 "current_season": {"season": 2026}})["measurement_periods"]["top_level"]
    assert m["categories"]["strength"]["period"] == "current incumbent rating"
    assert m["categories"]["hype"]["seasons"] == [2016, 2025] and "interval" in m["season_range"]
