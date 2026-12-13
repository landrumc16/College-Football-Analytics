"""Second independent review of the ten corrected findings: the package is complete, the correcting librarian cannot
certify its own corrections, and a verified response moves a finding to Verify without closing it."""
from __future__ import annotations

import copy
import hashlib
import json
import shutil

import pytest

from cfa_knowledge import correction_verification as cv
from cfa_knowledge import library

ROOT = cv.LIBRARY.parents[2]

PACKAGE = json.loads(cv.PACKAGE.read_bytes())


def response(name="ChatGPT Work", verdict="verified"):
    return {"schema": cv.RESPONSE_SCHEMA, "package": str(cv.PACKAGE),
            "reviewer": {"name": name, "kind": "ai_assistant", "delivered_at": "2026-12-13",
                         "independence": "I did not make, direct or review these corrections."},
            "findings": [{"finding_id": f["finding_id"], "verdict": verdict,
                          "evidence": "Compared each sampled original and corrected record against its cited source.",
                          "records": [{"record_id": s["record_id"], "verdict": "correction_sound", "note": ""}
                                      for s in f["sample"]]} for f in PACKAGE["findings"]]}


def test_package_covers_the_ten_findings_with_originals_corrections_and_reproduction():
    assert [f["finding_id"] for f in PACKAGE["findings"]] == list(cv.FINDING_IDS)
    assert PACKAGE["reviewers"][0]["reviewer"] == "ChatGPT Work" and PACKAGE["reviewers"][1]["reviewer"] == "Grok"
    for f in PACKAGE["findings"]:
        assert f["status"] == "correct" and f["root_cause"] and f["correction_history"] and f["safeguards"]
        assert f["affected"]["count"] == len(f["affected"]["records"]) >= len(f["sample"]) > 0
        for s in f["sample"]:
            assert s["original"] and s["corrected"] and s["selected_by"] in ("risk", "random")
    assert all(cmd.count("PYTHONPATH") == 1 for cmd in PACKAGE["reproduce"])
    for review in PACKAGE["prior_reviews"]:  # Grok's and ChatGPT Work's original responses stay on file unchanged
        assert cv._sha(review["path"]) == review["sha256"]


def test_the_correcting_librarian_cannot_verify_its_own_corrections():
    for name in ("Research Librarian", "Claude (Research Librarian)", "Chief Librarian"):
        assert "the correcting librarian cannot verify its own corrections" in cv.validate(response(name), PACKAGE)
    ledger = json.loads(cv.FINDINGS.read_bytes())
    finding = copy.deepcopy(next(f for f in ledger["findings"] if f["id"] == "LAF-307f2ce6ea"))
    with pytest.raises(ValueError, match="cannot verify its own correction"):
        library.advance(finding, "verify", "Collections Librarian", method="external_review", passed=True)


def test_a_response_needs_every_finding_evidence_and_consistent_record_verdicts():
    assert cv.validate(response(), PACKAGE) == []
    partial = response()
    partial["findings"] = partial["findings"][:9]
    assert any("no verdict for 1 finding" in p for p in cv.validate(partial, PACKAGE))
    thin = response()
    thin["findings"][0]["evidence"] = "ok"
    assert any("needs its own evidence" in p for p in cv.validate(thin, PACKAGE))
    contradictory = response()
    contradictory["findings"][0]["records"][0]["verdict"] = "correction_introduced_error"
    assert any("marked insufficient or erroneous" in p for p in cv.validate(contradictory, PACKAGE))
    outside = response()
    outside["findings"][0]["records"].append({"record_id": "urn:cfa:x:1", "verdict": "correction_sound"})
    assert any("not in this finding's sample" in p for p in cv.validate(outside, PACKAGE))


def test_verified_findings_move_to_verify_and_none_closes(tmp_path):
    ledger_path = tmp_path / "findings.json"
    shutil.copy(cv.FINDINGS, ledger_path)
    resp = response()
    resp["findings"][1]["verdict"] = "partly_verified"
    resp_path = tmp_path / "resp.json"
    resp_path.write_text(json.dumps(resp))
    out = cv.apply(resp, resp_path, ledger_path, PACKAGE)
    assert out[cv.FINDING_IDS[0]] == "verified" and out[cv.FINDING_IDS[1]].startswith("remains at correct")
    after = {f["id"]: f for f in json.loads(ledger_path.read_bytes())["findings"]}
    assert after[cv.FINDING_IDS[0]]["status"] == "verify"
    assert after[cv.FINDING_IDS[0]]["verification"]["method"] == "external_review"
    assert after[cv.FINDING_IDS[1]]["status"] == "correct" and after[cv.FINDING_IDS[1]]["verification_reviews"]
    assert not any(f["status"] == "close" and f["id"] in cv.FINDING_IDS for f in after.values())
    with pytest.raises(ValueError):
        cv.apply(response("Research Librarian"), resp_path, ledger_path, PACKAGE)


def test_research_assignments_are_registered_open_with_packages_and_kept_uncertainty():
    reg = json.loads((cv.LIBRARY / "research-assignments.json").read_bytes())
    recon = json.loads((cv.LIBRARY / "reconciliation-20261211.json").read_bytes())
    items = {a["id"]: a for a in reg["assignments"]}
    assert sorted(recon["research_assignments"]) == [f"RA-{n:02d}" for n in range(1, 13)]
    assert set(recon["research_assignments"]) <= set(items)
    for ra, a in items.items():
        assert "null result" in a["null_result"] and "nothing is upgraded" in a["uncertainty_kept"]
        assert a["status"] in ("open", "closed")
        if a["status"] == "closed":  # closed only on a filed, uncertified answer or null result, with its evidence preserved
            c = a["closure"]
            assert c["outcome"] in ("answered", "unresolved - null result") and c["certified"] is False
            assert a["progress"] and a["progress"][-1]["at"] == c["at"]
        for p in a.get("progress", []):
            if p.get("kind") == "contribution":  # the original submission is kept byte-identical
                assert hashlib.sha256((ROOT / p["contribution"]).read_bytes()).hexdigest() == p["sha256"]
        if ra not in recon["research_assignments"]:  # opened later, from a filed origin
            assert (ROOT / a["origin"]).is_file() and a["status"] == "open"
            continue
        assert a["question"] == recon["research_assignments"][ra]
        routed = {r["record_id"] for r in recon["records"] if ra in r.get("research", [])}
        assert {r["record_id"] for r in a["records"]} == routed
        if a["contributor_eligible"]:
            pkg = a["package"]
            assert pkg["schema"] == "cfa-research-contribution/1" and pkg["gap"]["entries"] == [r["record_id"] for r in a["records"]]
            assert any("person-level" in rule for rule in pkg["rules"])
        else:
            assert a["package"] is None and a["internal_owner"]


def test_audit_quality_register_separates_inspection_kinds_and_matches_the_reconciliation():
    qc = json.loads((cv.LIBRARY / "audit-quality-control.json").read_bytes())
    recon = json.loads((cv.LIBRARY / "reconciliation-20261211.json").read_bytes())
    assert set(qc["inspection_types"]) == {"structural_inspection", "factual_verification", "evidence_assessment",
                                           "research_reproduction", "independent_correction_verification"}
    base = qc["baseline_2026_12_11"]
    assert base["records_reviewed"] == len(recon["records"])
    assert base["confirmed_defects"] == sum("confirmed_defect" in r["categories"] for r in recon["records"])
    assert base["reviewers"]["Grok"]["missed"] == sum(r["reviewers"].get("Grok") == "missed" for r in recon["records"])
    assert qc["correction_effectiveness"]["independently_verified"] == 0  # nothing self-certified
    assert sum(qc["recurring_root_causes"].values()) == len(cv.FINDING_IDS)
