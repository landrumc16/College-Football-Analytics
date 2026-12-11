"""Library Administration: filing standards, intake inspection, the correction lifecycle, quarantine and the
deliberate-error suite (synthetic fixtures only; the authoritative Records Room is never seeded with errors)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from cfa_knowledge import library, library_audit, library_fixtures
from cfa_knowledge.library_fixtures import Fixture, rid

ROOT = Path(__file__).resolve().parents[2]


def test_filing_standards_cover_every_cabinet_drawer_and_type():
    std = library_audit.load_standards()
    assert len(std["cabinets"]) == 15
    assert sum(len(d) for d in std["drawers"].values()) == 45 and set(std["drawers"]) == set(std["cabinets"])
    registered = [k for k, v in std["types"].items() if v["registered"]]
    assert len(registered) == 162
    assert {v["status"] for v in std["types"].values()} <= {"implemented", "planned"}
    for kind, spec in std["types"].items():
        for field in ("cabinet", "drawer", "authoritative_classification", "inspection_tier", "status"):
            assert field in spec, (kind, field)
    for host in ("www.espn.com", "www.cbssports.com", "www.sports-reference.com"):
        assert host in std["restricted_hosts"]


def test_capability_matrix_names_the_five_functions():
    m = library.capability_matrix()
    titles = {f["title"] for f in m["functions"].values()}
    assert len(titles) == 5 and "Independent Library Auditor" in titles
    assert {f for row in m["capabilities"] for f in row["functions"]} <= titles
    allowed = {"implemented", "partial", "deferred", "unverified", "planned", "absent"}
    assert {row["status_now"] for row in m["capabilities"]} <= allowed


def test_every_audit_check_is_assigned_and_classified():
    for check, (function, deterministic, cadence) in library.CHECKS.items():
        assert function in library.FUNCTIONS, check
        assert isinstance(deterministic, bool) and cadence, check


@pytest.fixture()
def fx(tmp_path):
    f = Fixture(tmp_path)
    f.build()
    return f


def _candidate(fx, kind, key, payload, **kw):
    spec = fx.std["types"][kind]
    full = {f: library_fixtures._default(f) for f in fx.std["required_fields"].get(kind, [])}
    full.update(payload)
    return {"record_id": rid(kind, key), "kind": kind, "cabinet": spec["cabinet"], "payload": full,
            "source_ids": ["fixture-official"], **kw}


def test_rapid_results_are_accepted_without_research_delay(fx):
    out = library.inspect(_candidate(fx, "ranking_release", "new-poll", {}), fx.cat, fx.std)
    assert out["tier"] == "rapid" and out["decision"] == "accept" and out["seconds"] < 1


def test_restricted_hosts_and_person_level_fields_are_rejected(fx):
    c = _candidate(fx, "concept", "bad-1", {"title": "zone read", "summary": "see https://www.espn.com/x"})
    out = library.inspect(c, fx.cat, fx.std)
    assert out["decision"] == "reject" and any("espn.com" in f for f in out["failures"])
    key = fx.std["person_level_keys"][0]
    out = library.inspect(_candidate(fx, "concept", "bad-2", {"title": "zone read", key: "x"}), fx.cat, fx.std)
    assert out["decision"] == "reject"


def test_uncertain_knowledge_is_never_auto_promoted(fx):
    out = library.inspect(_candidate(fx, "concept", "uncited", {"title": "a new idea", "summary": "no source"}),
                          fx.cat, fx.std)
    assert out["tier"] == "deep" and out["decision"] in ("review", "accept_provisional")
    assert out["decision"] != "accept" and out["queue"] == "research"


def _finding(**kw):
    f = {"category": "catalog", "check": "wrong_cabinet", "summary": "1 record misfiled", "records": ["urn:cfa:x"],
         "count": 1, "severity": "high", "function": "catalog", "deterministic": True}
    f.update(kw)
    return library.open_findings({"findings": [f]})[0]


def test_lifecycle_order_and_independent_verification_are_enforced():
    f = _finding()
    with pytest.raises(ValueError):
        library.advance(f, "correct", "Catalog Librarian", action="move")
    library.advance(f, "investigate", "Catalog Librarian", note="seen")
    library.advance(f, "classify", "Catalog Librarian", root_cause="direct write")
    with pytest.raises(ValueError):
        library.advance(f, "correct", "x", action="move", automatic=True, reversible=False, authorized=True)
    with pytest.raises(ValueError):
        library.advance(f, "correct", "x", action="rewrite", overwrites_history=True)
    library.advance(f, "correct", "Catalog Librarian", action="file a corrected version", automatic=True,
                    reversible=True, authorized=True)
    with pytest.raises(ValueError):
        library.advance(f, "verify", "Independent Library Auditor", method="library_audit.rerun", passed=True)
    with pytest.raises(ValueError):
        library.advance(f, "close", "Chief Librarian")
    method = next(m for m in library.VERIFY_METHODS if m != "library_audit.rerun")
    library.advance(f, "verify", "Independent Library Auditor", method=method, passed=True)
    library.advance(f, "close", "Chief Librarian")
    library.advance(f, "learn", "Chief Librarian", prevention="intake check")
    assert [h["stage"] for h in f["history"]] == list(library.STAGES)


def test_semantic_corrections_need_a_named_review():
    f = _finding(category="knowledge", check="football_concept_rules", deterministic=False, severity="medium",
                 function="research")
    for stage, data in (("investigate", {"note": "n"}), ("classify", {"root_cause": "r"})):
        library.advance(f, stage, "Research Librarian", **data)
    with pytest.raises(ValueError):
        library.advance(f, "correct", "Research Librarian", action="new version", automatic=True,
                        reversible=True, authorized=True)
    with pytest.raises(ValueError):
        library.advance(f, "correct", "Research Librarian", action="new version")
    library.advance(f, "correct", "Research Librarian", action="new version", reviewed_by="external reviewer")


def test_quarantine_hides_without_destroying_history_and_is_reversible(fx, tmp_path):
    record = rid("concept", "zone-read")
    if not fx.cat.resolve(record)["available"]:
        record = next(r for r in fx.v if fx.cat.resolve(r)["available"])
    rows = "SELECT version, sha256 FROM versions WHERE record_id=? ORDER BY version"
    with fx.cat.connect() as c:
        before = c.execute(rows, (record,)).fetchall()
    decisions = {"records": [{"record_id": record, "status": "quarantined", "finding": "LAF-test", "reason": "t"},
                             {"record_id": "urn:cfa:none:gone", "status": "quarantined", "finding": "LAF-t", "reason": "t"}]}
    path = tmp_path / "q.json"
    path.write_text(json.dumps(decisions))
    assert library.apply_quarantine(fx.cat, path) == {"applied": 1, "missing": ["urn:cfa:none:gone"]}
    assert fx.cat.resolve(record)["available"] is False
    with fx.cat.connect() as c:
        assert c.execute(rows, (record,)).fetchall() == before and before
    result = library_audit.audit(fx.dir)
    assert result["summary"]["by_severity"].get("critical", 0) == 0
    library.release(fx.cat, record, {"id": "LAF-test"}, "cleared")
    assert fx.cat.resolve(record)["available"] is True


def test_committed_quarantine_register_is_well_formed():
    q = json.loads((ROOT / "data/knowledge/library/quarantine.json").read_text())
    assert q["records"] and all(r["status"] in ("quarantined", "released") for r in q["records"])
    assert all(r["finding"] and r["reason"] and r["record_id"].startswith("urn:cfa:") for r in q["records"])


def test_deliberate_error_suite_detects_every_critical_case_without_false_alerts(tmp_path):
    out = library_fixtures.run(tmp_path / "w")
    m = out["measures"]
    assert m["critical_detected"] == m["critical_cases"] > 0
    assert m["cases"] >= 26 and m["detected"] == m["cases"], m["missed"]
    assert m["false_alerts_clean_fixture"] == 0 and m["false_alerts_near_misses"] == 0
    assert m["reaudit_remaining"] == 0 and m["corrections_verified"] > 0


# ---------------------------------------------------------------------------- shared-title exemption (owner, 2026-12-11)
def _dup_audit(tmp_path, build):
    fx = Fixture(tmp_path).build()
    build(fx)
    result = library_audit.Audit(fx.dir).run()
    return [f for f in result["findings"] if f["check"] == "duplicate_identity"], result["shared_title_reviews"]


def test_the_shared_title_exemption_is_recorded_in_the_authoritative_filing_standards():
    rule = library_audit.load_standards()["shared_title_exemptions"]
    assert set(rule) == {"concept"} and rule["concept"] == library.SHARED_TITLE_EXEMPTIONS["concept"]
    assert len(rule["concept"]["conditions"]) == 6
    # Duplicate-title detection itself stays on: the concept natural key is still the title.
    assert library_audit.load_standards()["natural_keys"]["concept"] == ["title"]


def test_a_linked_concept_and_profile_sharing_a_title_are_exempt(tmp_path):
    found, reviews = _dup_audit(tmp_path, lambda fx: library_fixtures._concept_pair(fx, "ok", "A distinct deep explanation."))
    assert found == [] and [r["exempt"] for r in reviews] == [True]


@pytest.mark.parametrize("variant,reason", [
    (dict(link=False), "relationship"),
    (dict(link=False, deepens=False), "parent concepts"),
    (dict(definition="A short library definition of the fixture concept."), "duplicate content"),
])
def test_shared_titles_that_fail_any_condition_are_still_reported(tmp_path, variant, reason):
    definition = variant.pop("definition", "A distinct deep explanation.")
    found, reviews = _dup_audit(tmp_path, lambda fx: library_fixtures._concept_pair(fx, "bad", definition, **variant))
    assert len(found) == 1 and [r["exempt"] for r in reviews] == [False] and reason in reviews[0]["reason"]


def test_a_profile_pointing_at_the_wrong_parent_or_missing_its_classification_is_reported(tmp_path):
    def build(fx):
        library_fixtures._concept_pair(fx, "p", "A distinct deep explanation.")
        fx.put("p-profile", "concept", "Fixture p concept", {"id": "dept/p", "title": "Fixture p concept",
               "deepens": "concept/other", "department": "fixture department",
               "definition": "A distinct deep explanation.", "evidence_status": "general_definition"},
               links=[("documents", fx.ev), ("qualifies", rid("concept", "p-concept"))], verification="provisional")
        fx.put("q-x", "concept", "Fixture q", {"id": "concept/q", "title": "Fixture q",
               "definition": "No category here.", "evidence_status": "general_definition"},
               links=[("documents", fx.ev)], verification="provisional")
        library_fixtures._concept_pair(fx, "q2", "Another distinct deep explanation.")
        fx.put("q2-concept", "concept", "Fixture q2 concept", {"id": "concept/q2", "title": "Fixture q2 concept",
               "definition": "A short library definition of the fixture concept.",
               "evidence_status": "general_definition"}, links=[("documents", fx.ev)], verification="provisional")
    found, reviews = _dup_audit(tmp_path, build)
    reasons = sorted(r["reason"] for r in reviews if not r["exempt"])
    assert len(reasons) == 2 and any("does not name the parent" in r for r in reasons) and \
        any("no classification" in r for r in reasons)


def test_a_third_record_reusing_the_title_is_still_a_duplicate(tmp_path):
    def build(fx):
        library_fixtures._concept_pair(fx, "three", "A distinct deep explanation.")
        fx.put("three-again", "concept", "Fixture three concept", {"id": "concept/three-again",
               "title": "Fixture three concept", "category": "fixture concept", "definition": "Something else.",
               "evidence_status": "general_definition"}, links=[("documents", fx.ev)], verification="provisional")
    found, reviews = _dup_audit(tmp_path, build)
    assert len(found) == 1 and "parent concepts" in reviews[0]["reason"]
