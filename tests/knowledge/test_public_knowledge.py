"""Public knowledge under the practical standard: the committed ledger, its validation, re-evaluation, gaps and filing."""
from __future__ import annotations

import copy
import json
import tempfile
from pathlib import Path

from cfa_knowledge import discovery, public_knowledge as pk
from cfa_knowledge.acquisition import STANDARDS, validate as validate_claim
from cfa_knowledge.catalog import Catalog
from cfa_knowledge.identity import Identities, cfa_id, load_registry
from cfa_knowledge.importers import Importer

ROOT = Path(__file__).resolve().parents[2]
CONCEPTS = json.loads((ROOT / "data/knowledge/football-concepts.json").read_bytes())
LEDGER = pk.load()


def test_committed_ledger_is_valid_and_reviews_every_pending_claim():
    assert pk.validate(LEDGER, CONCEPTS) == []
    pending = {c["id"] for c in CONCEPTS["entries"] if c["evidence_status"] == "pending_citation"}
    assert pending <= set(pk.resolutions(LEDGER)), "every dated claim pending citation is re-evaluated"
    for s in LEDGER["sources"]:
        assert s["accessed"] == "2026-12-09" and s["url"].startswith("https://") and s["restrictions"]
    summary = pk.summary(LEDGER, CONCEPTS)
    assert summary["pending_citation_reevaluated"]["total"] == len(pending)
    assert summary["new_knowledge"] >= 10
    assert pk.duplicates_of_library(LEDGER, CONCEPTS) == {}, "new knowledge must not duplicate the library"


def test_validation_rejects_incomplete_or_unbalanced_entries():
    bad = copy.deepcopy(LEDGER)
    bad["sources"][0]["restrictions"] = ""
    entry = next(e for e in bad["entries"] if e["status"] == "disputed")
    entry["sources"] = entry["sources"][:1]
    entry.pop("contradiction", None)
    bad["entries"].append({**bad["entries"][0], "id": "pk/copy"})
    bad["entries"].append({"id": "pk/x", "concept": None, "domain": "rules", "title": "x", "knowledge": "x",
                           "status": "established", "sources": ["no-such-source"]})
    problems = " | ".join(pk.validate(bad, CONCEPTS))
    assert "missing restrictions" in problems
    assert "disputed needs the conflicting positions recorded" in problems
    assert "duplicates" in problems and "unknown sources" in problems


def test_reevaluation_follows_the_public_status_and_never_touches_other_evidence():
    by_id = {c["id"]: c for c in CONCEPTS["entries"]}
    assert pk.reevaluate(by_id["event/1869-first-game"], LEDGER)[:2] == ("fact", "verified")
    assert pk.reevaluate(by_id["event/1965-free-substitution"], LEDGER)[:2] == ("contradictory_evidence", "unresolved")
    assert pk.reevaluate(by_id["event/1933-inbounds-lines"], LEDGER)[:2] == ("fact", "unresolved")
    hypothesis = next(c for c in CONCEPTS["entries"] if c["evidence_status"] == "hypothesis")
    assert pk.reevaluate(hypothesis, LEDGER) is None
    # A provisional first-party definition is upgraded by an established public reference, never downgraded.
    assert pk.reevaluate(by_id["metric/success-rate"], LEDGER)[:2] == ("fact", "verified")
    weak = copy.deepcopy(LEDGER)
    next(e for e in weak["entries"] if e["concept"] == "metric/success-rate")["status"] = "unsupported"
    assert pk.reevaluate(by_id["metric/success-rate"], weak) is None
    assert pk.reevaluate(by_id["concept/inside-zone"], LEDGER) is None


def test_practical_standard_in_graduated_validation():
    std = STANDARDS["established_public_knowledge"]
    assert std["min_sources"] == 1 and not std["human_expert"]
    ref = {"title": "T", "url": "https://x", "accessed": "2026-12-09", "restrictions": "facts restated", "independence_group": "public-web:X"}
    assert validate_claim({"claim_type": "established_public_knowledge", "sources": [ref]})["status"] == "verified"
    assert validate_claim({"claim_type": "established_public_knowledge", "sources": [{**ref, "url": ""}]})["status"] == "insufficient"
    assert validate_claim({"claim_type": "established_public_knowledge", "sources": [ref], "disputed": True})["status"] == "candidate"
    # Stronger standards are unchanged.
    assert validate_claim({"claim_type": "player_evaluation", "sources": [ref]})["status"] == "candidate"
    assert STANDARDS["predictive_finding"]["registered_study"]


def test_gaps_drive_the_next_discovery_run():
    items = pk.gaps(LEDGER, CONCEPTS)
    ids = {i["id"] for i in items}
    for e in LEDGER["entries"]:
        if e["status"] == "unsupported":
            assert "unsupported/" + e["id"] in ids
    assert any(i["origin"] == "coverage" for i in items), "thin owner domains become discovery gaps"
    assert [i["priority"] for i in items] == sorted(i["priority"] for i in items)


def test_filing_links_claims_sources_and_concepts():
    with tempfile.TemporaryDirectory() as tmp:
        catalog = Catalog(Path(tmp) / "c.sqlite", Path(tmp) / "objects")
        imp = Importer(catalog, Identities(load_registry()))
        imp.sources()
        imp.expertise()
        report = imp.public_knowledge
        filed = len(discovery.load_all()["entries"])   # the base ledger plus every accepted discovery batch
        assert filed >= len(LEDGER["entries"])
        assert report["entries"] == filed and report["research_queue"] > 0 and imp.report["rejected"] == 0
        concept = catalog.resolve(cfa_id("historical_event", "football-concepts/event/1912-scoring-and-downs"))
        assert concept["verification"] == "verified" and concept["payload"]["public_knowledge"]["status"] == "established"
        claim = catalog.resolve(cfa_id("knowledge_claim", "public-knowledge/pk/1912-scoring"))
        assert claim["available"] and claim["payload"]["sources"] == ["pfhof-1912", "wiki-1912-season"]
        assert catalog.resolve(cfa_id("contradiction", "public-knowledge/pk/substitution"))["available"]
        assert catalog.resolve(cfa_id("correction", "public-knowledge/pk/ncaa-origin"))["available"]
        assert catalog.resolve(cfa_id("source", "public-web/rutgers-birthplace"))["payload"]["accessed"] == "2026-12-09"
        assert catalog.resolve(cfa_id("evaluation", "public-knowledge/clock-rule-2023"))["payload"]["verdict"] == "not reproduced"
        assert set(report["data_validations"]) == {"clock-rule-2023", "kickoff-fair-catch-2018", "home-advantage-trend"}


def test_public_claims_are_tested_against_the_record_without_changing_their_status():
    checks = {c["id"]: c for c in pk.data_validations()}
    clock = checks["clock-rule-2023"]
    assert clock["verdict"] == "not reproduced" and -clock["result"]["change"] < 7 and clock["caveats"]
    kick = checks["kickoff-fair-catch-2018"]
    assert kick["verdict"] == "consistent" and kick["result"]["change"] > 3 * kick["result"]["se"]
    home = checks["home-advantage-trend"]
    assert home["verdict"] == "not shown" and 2020 in home["result"]["excluded_from_trend"]
    assert home["result"]["home_margin_2020"] < home["result"]["typical_home_margin"]
    entries = {e["id"]: e for e in LEDGER["entries"]}
    assert entries["pk/2023-clock"]["status"] == "established", "a data check is filed beside the public claim, not over it"


def test_committed_doc_matches_the_ledger():
    assert (ROOT / "docs/knowledge/PUBLIC-KNOWLEDGE.md").read_text() == pk.markdown(LEDGER, CONCEPTS)


def test_rule_check_separates_trend_from_change():
    series = {y: (100 - (y - 2010), 0.5) for y in range(2010, 2020)}
    r = pk._rule_check(series, 2018, 5, "x")
    assert r["change"] == -1 and abs(r["change_beyond_trend"]) < 1e-9
