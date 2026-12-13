"""Independent audit reconciliation (2026-12-11): preserved responses, adjudication, response quality, the permanent
reconciliation controls, register corrections, snapshot labels and study determinism."""
import json
import random
import tempfile
from pathlib import Path

import pytest

from cfa_knowledge import history, investigations, library, library_audit, library_reconcile as rc, public_knowledge
from cfa_knowledge.library_fixtures import Fixture, rid

ROOT = Path(__file__).resolve().parents[2]
LIB = ROOT / "data/knowledge/library"
PACKAGE = json.loads((LIB / "review-package.json").read_text())
ADJ = json.loads((LIB / "reconciliation-20261211.json").read_text())
PAIRS = [(json.loads((LIB / f"blind-review/library-review-{s}.json").read_text()),
          json.loads((LIB / f"blind-review/responses/{s}-20261211.json").read_text())) for s in ("chatgpt-work", "grok")]


# ------------------------------------------------------------------------------------ preserved originals and import
def test_original_responses_are_preserved_byte_for_byte():
    for name, ref in ADJ["responses"].items():
        assert rc.sha256(ROOT / ref["path"]) == ref["sha256"], name
    assert ADJ["responses"]["ChatGPT Work"]["sha256"].startswith("a13022dd")
    assert ADJ["responses"]["Grok"]["sha256"].startswith("bc254dfd")


def test_both_responses_validate_against_their_own_blind_package():
    for blind, response in PAIRS:
        assert library.validate_review(response, blind) == []
        assert response["package_seed"] == PACKAGE["seed"] == 20261211


def test_adjudication_covers_every_record_and_follows_its_rules():
    assert rc.validate_adjudication(ADJ, PACKAGE) == []
    bad = json.loads(json.dumps(ADJ))
    bad["records"][0]["decision"] = "no_change"
    bad["records"][0]["categories"] = ["confirmed_defect"]
    bad["records"].pop()
    problems = rc.validate_adjudication(bad, PACKAGE)
    assert any("exactly once" in p for p in problems)
    assert any("confirmed defect needs" in p for p in problems)


def test_no_reviewer_is_accepted_automatically():
    out = rc.reconcile(PACKAGE, ADJ, PAIRS)
    quarantine = [r for r in out["records"] if r["reviewers"]["ChatGPT Work"]["action"] == "quarantine"]
    assert len(quarantine) == 1 and quarantine[0]["decision"] == "quarantine_rejected"
    assessments = {a for r in ADJ["records"] for a in r["reviewers"].values()}
    assert {"rejected", "missed", "partly_upheld"} <= assessments
    assert "not evidence of accuracy" in out["note"]


def test_response_quality_flags_are_deterministic():
    blind, grok = PAIRS[1]
    q = rc.quality(grok, blind)
    assert "duplicate_note_share" in q["flags"] and "https://www.history.com/" in q["homepage_sources"]
    blind, chatgpt = PAIRS[0]
    assert rc.quality(chatgpt, blind)["flags"] == []
    # an 'adequate' verdict on a record with no cited sources, and a negative verdict with no action, are both flagged
    item = dict(blind["items"][0], cited_sources=[])
    pkg = {**blind, "items": [item]}
    v = {"record_id": item["record_id"], "factual": "partly_correct", "evidence_quality": "adequate",
         "proposed_action": "none", "notes": "n", "sources": []}
    q = rc.quality({"verdicts": [v]}, pkg)
    assert q["unsupported_positive_evidence"] == [item["record_id"]] and q["inconsistent_actions"] == [item["record_id"]]


def test_per_dimension_agreement_is_reported():
    agreement = rc.dimension_agreement([r for _, r in PAIRS])
    assert set(agreement) == set(rc.POSITIVE)
    assert all(a["rate"] is None or 0 <= a["rate"] <= 1 for a in agreement.values())


def test_ledger_records_the_reconciliation_findings_without_claiming_verification():
    ledger = {f["id"]: f for f in json.loads(library.LEDGER.read_text())["findings"]}
    used = {f for r in ADJ["records"] for f in r["findings"]}
    assert used <= set(ledger)
    for fid in ("LAF-c4e3f62a49", "LAF-bcfe993070", "LAF-307f2ce6ea", "LAF-79c917aec5", "LAF-c85b686a39"):
        f = ledger[fid]
        assert f["root_cause"] and f["correction_history"]
        if f["status"] == "correct":
            assert f["verification"] is None
        else:  # verified since: only by an independent external review that cites its preserved response
            from cfa_knowledge import correction_verification as cv
            v = f["verification"]
            assert f["status"] in ("verify", "close", "learn") and v["method"] == "external_review" and not cv._is_corrector(v["by"])
            assert (Path(v["evidence"]["response"])).is_file() and len(v["evidence"]["sha256"]) == 64
            stages = [h["stage"] for h in f["history"]]
            if f["status"] != "verify":  # closed by the Chief Librarian only after verification; Learn names a prevention
                assert stages.index("verify") < stages.index("close")
                assert next(h for h in f["history"] if h["stage"] == "close")["by"] == "Chief Librarian"
                assert f["status"] == "close" or f["prevention"]
    register = json.loads((LIB / "librarian-review.json").read_text())
    for c in register["record_corrections"] + register["entry_corrections"]:
        assert not c.get("finding") or c["finding"] in ledger


# ------------------------------------------------------------------------------------ register corrections
def test_apply_review_repairs_sources_marks_defunct_hosts_and_keeps_history():
    data = {"sources": [{"id": "s1", "url": "https://wikipedia.org/wiki/X"}, {"id": "s2", "url": "https://fivethirtyeight.com/a"}],
            "entries": [{"id": "e1", "status": "established", "knowledge": "old", "sources": ["s2"]},
                        {"id": "e2", "status": "established", "knowledge": "old", "sources": ["s1"]}]}
    review = {"reviewed_by": "R", "reviewed_at": "2026-12-11", "defunct_hosts": {"fivethirtyeight.com": "closed"},
              "source_corrections": [{"id": "s1", "url": "https://en.wikipedia.org/wiki/X", "reason": "malformed host"}],
              "entry_corrections": [{"entry": "e2", "decision": "corrected", "reason": "r", "knowledge": "new",
                                     "status": "partially_supported", "finding": "LAF-x"}]}
    out = public_knowledge.apply_review(data, review, restricted={})
    s1 = next(s for s in out["sources"] if s["id"] == "s1")
    assert s1["url"] == "https://en.wikipedia.org/wiki/X" and s1["corrected_from"] == "https://wikipedia.org/wiki/X"
    e1, e2 = out["entries"]
    assert e1["status"] == "unsupported" and "defunct" in e1["librarian_review"]["reason"]
    assert e2["knowledge"] == "new" and e2["librarian_review"]["previous_knowledge"] == "old"
    assert e2["librarian_review"]["finding"] == "LAF-x" and e2["status"] == "partially_supported"
    assert data["entries"][1]["knowledge"] == "old"  # input untouched


def test_record_corrections_set_fields_remove_relations_and_keep_previous_values():
    entries = [{"id": "term/personnel-10", "definition": "d", "relations": [{"type": "uses", "target": "offense/air-raid"},
                                                                           {"type": "related_to", "target": "offense/air-raid"}]},
               {"id": "other", "definition": "x"}]
    review = {"reviewed_by": "R", "reviewed_at": "2026-12-11", "record_corrections": [
        {"id": "term/personnel-10", "decision": "corrected", "reason": "reversed", "finding": "LAF-c4e3f62a49",
         "set": {"definition": "d2"}, "remove_relations": [{"type": "uses", "target": "offense/air-raid"}]}]}
    a, b = public_knowledge.apply_record_corrections(entries, review)
    assert a["definition"] == "d2" and a["relations"] == [{"type": "related_to", "target": "offense/air-raid"}]
    assert a["librarian_review"]["previous"]["definition"] == "d" and len(a["librarian_review"]["previous"]["relations"]) == 2
    assert b is entries[1] and entries[0]["definition"] == "d"


def test_committed_register_corrects_the_reversed_relation_and_the_contradicted_gaps():
    register = json.loads((LIB / "librarian-review.json").read_text())
    by = {c["id"]: c for c in register["record_corrections"]}
    assert {"type": "uses", "target": "offense/air-raid"} in by["term/personnel-10"]["remove_relations"]
    assert {"gap/coaching-lineages", "gap/team-scheme-labels", "gap/film-references", "gap/seasons-2014-2015"} <= set(by)
    assert "fivethirtyeight.com" in register["defunct_hosts"]


# ------------------------------------------------------------------------------------ permanent controls (fixtures)
@pytest.fixture(scope="module")
def planted():
    fx = Fixture(Path(tempfile.mkdtemp())).build()
    fx.put("pkg", "personnel_package", "10 personnel", {"id": "term/fx-10", "kind": "personnel_package",
                                                        "relations": [{"type": "uses", "target": "offense/fx"}]})
    fx.put("pkg-ok", "personnel_package", "11 personnel", {"id": "term/fx-11", "kind": "personnel_package",
                                                           "relations": [{"type": "related_to", "target": "offense/fx"}]})
    fx.put("rubric-pos", "technique_rubric", "Position rubric", {"id": "pos/fx", "kind": "position_rubric"})
    fx.put("rubric-bad", "technique_rubric", "Mis-typed rubric", {"id": "tech/fx", "kind": "concept"})
    fx.put("gap", "historical_gap", "No coaching trees", {"id": "gap/coaching-lineages", "title": "No coaching trees",
                                                          "definition": "No coaching trees or named lineages are filed."})
    fx.put("lineage", "concept_lineage", "Fixture lineage", {"id": "lineage/fx", "title": "Fixture lineage"})
    fx.put("src-bad", "source", "Bad link", {"url": "https://wikipedia.org/wiki/Air_raid"})
    fx.put("src-dead", "source", "Dead host", {"url": "https://fivethirtyeight.com/features/x"})
    fx.put("prog", "program_history", "Fixture: Report Card", {"program_id": fx.o["a"], "current": {"grade": "C"}})
    fx.put("prog-ok", "program_history", "Fixture B: Report Card", {"program_id": fx.o["b"], "current": {"grade": "C"},
                                                                    "measurement_periods": {"current": {"season": 2026}}})
    fx.put("null", "null_result", "Null result: fixture", {"question": "q", "limitations": "l", "conclusion": "not_supported",
                                                          "result": {"practical_importance": "2020 ratings deserve less weight."}},
           epistemic="analytical_conclusion", verification="registered")
    result = library_audit.Audit(fx.dir).run()
    return fx, {f["check"] + ":" + f["severity"]: f for f in result["findings"]}


def test_relation_direction_flags_a_grouping_that_uses_a_scheme(planted):
    fx, found = planted
    assert found["relation_direction:high"]["records"] == [rid("personnel_package", "pkg")]


def test_subtype_consistency_accepts_published_subtypes_only(planted):
    fx, found = planted
    flagged = set(found["subtype_consistency:medium"]["records"])  # fixture defaults also fill a placeholder 'kind'
    assert rid("technique_rubric", "rubric-bad") in flagged
    assert not {rid("technique_rubric", "rubric-pos"), rid("personnel_package", "pkg-ok")} & flagged


def test_gap_inventory_flags_an_absence_the_library_contradicts(planted):
    fx, found = planted
    f = found["gap_inventory:high"]
    assert f["records"] == [rid("historical_gap", "gap")] and f["evidence"]["gap/coaching-lineages"]["count"] >= 1


def test_source_links_flag_malformed_and_defunct_hosts(planted):
    fx, found = planted
    assert found["source_link_validity:high"]["records"] == [rid("source", "src-bad")]
    assert found["source_link_validity:medium"]["records"] == [rid("source", "src-dead")]


def test_snapshot_periods_require_a_measurement_period(planted):
    fx, found = planted
    assert found["snapshot_periods:high"]["records"] == [rid("program_history", "prog")]


def test_conclusion_wording_flags_overreach_on_unsupported_results(planted):
    fx, found = planted
    assert found["research_conclusion_wording:medium"]["records"] == [rid("null_result", "null")]


def test_reconciliation_checks_are_published_with_their_cadence():
    std = library_audit.load_standards()
    assert std["reconciliation_rules"]["subtypes"] == {"technique_rubric": ["position_rubric"]}
    for check in ("subtype_consistency", "relation_direction", "gap_inventory", "source_link_validity", "snapshot_periods",
                  "research_conclusion_wording"):
        assert check in library.CHECKS


# ------------------------------------------------------------------------------------ snapshots and research
def test_report_card_snapshot_names_both_periods():
    data = {"historical_period": [2016, 2025], "current_season": {"season": 2026, "status": "in progress",
                                                                  "records_as_of": "2026-12-07",
                                                                  "labels": {"completed": "Completed seasons 2016-2025",
                                                                             "current": "Including 2026 to date"}}}
    m = history.snapshot_periods("report-card", data)["measurement_periods"]
    assert m["top_level"]["seasons"] == [2016, 2025] and m["current"]["season"] == 2026
    assert "not a statistical test" in m["note"]
    ctx = history.snapshot_periods("program-context", {"knowledge_as_of": "2026-12-01"})["measurement_periods"]
    assert ctx["snapshot"]["as_of"] == "2026-12-01" and "not independently reproduced" in ctx["snapshot"]["note"]


def test_bootstrap_inputs_have_a_canonical_order():
    rows = [{"team": t, "x": i} for i, t in enumerate(["Ohio State", "Iowa", "Texas Tech", "Duke", "Air Force"])]
    shuffled = rows[:]
    random.Random(7).shuffle(shuffled)
    assert investigations.canonical(rows) == investigations.canonical(shuffled)
    assert investigations._ci(rows, lambda s: sum(r["x"] for r in s) / len(s)) == \
        investigations._ci(shuffled, lambda s: sum(r["x"] for r in s) / len(s))


def test_covid_conclusion_no_longer_claims_a_weighting_result():
    text = (ROOT / "src/cfa_knowledge/sixth_studies.py").read_text()
    assert "no weighting change has been tested" in text and "interval_95_note" in text
    assert not __import__("re").search(library.RECONCILIATION_RULES["conclusion_overreach"]["pattern"],
                                       "If lower 2020 persistence were confirmed it would argue for less historical weight "
                                       "on 2020 ratings; this study does not establish that, and no weighting change has been tested.")
