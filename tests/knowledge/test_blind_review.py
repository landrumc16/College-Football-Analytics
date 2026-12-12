"""Blinded independent review packages for ChatGPT Work and Grok: auditor verdict withheld, complete, validated."""
import json
from pathlib import Path

from cfa_knowledge import library

ROOT = Path(__file__).resolve().parents[2]
BLIND = ROOT / "data/knowledge/library/blind-review"
SOURCE = json.loads((ROOT / "data/knowledge/library/review-package.json").read_text())
PACKAGES = {p.stem: json.loads(p.read_text()) for p in sorted(BLIND.glob("library-review-*.json"))}


def answer(pkg, **over):
    verdict = {"factual": "correct", "classification": "correct", "evidence_quality": "adequate", "relationships": "meaningful",
               "uncertainty_stated": "appropriate", "qualification": "appropriate", "sources": []}
    return {"reviewer": pkg["prepared_for"], "package_id": pkg["package_id"], "package_seed": pkg["package_seed"],
            "independently_written": True, "verdicts": [{"record_id": i["record_id"], **verdict, **over} for i in pkg["items"]]}


def test_one_package_per_reviewer_with_the_same_sixty_records_in_different_orders():
    assert set(PACKAGES) == {"library-review-chatgpt-work", "library-review-grok"}
    ids = [i["record_id"] for i in SOURCE["items"]]
    orders = [[i["record_id"] for i in p["items"]] for p in PACKAGES.values()]
    assert all(sorted(o) == sorted(ids) and len(o) == 60 for o in orders)
    assert orders[0] != orders[1] and orders[0] != ids


def test_the_auditor_verdict_is_withheld():
    for pkg in PACKAGES.values():
        assert "flagged_by_audit" not in json.dumps(pkg)
        assert "withheld" in pkg["blinding"]


def test_each_item_is_reviewable_on_its_own():
    for pkg in PACKAGES.values():
        assert set(pkg["dimensions"]) == {"factual", "classification", "evidence_quality", "relationships",
                                          "uncertainty_stated", "qualification"}
        for item in pkg["items"]:
            assert item["record"] and item["classification"] and item["type"] in pkg["filing_standards"]
            assert all(s["url"].startswith("https://") and s["host_status"] for s in item["cited_sources"])


def test_responses_are_validated_against_the_blind_package():
    pkg = PACKAGES["library-review-grok"]
    assert library.validate_review(answer(pkg), pkg) == []
    partly = answer(pkg, factual="partly_correct")
    assert any("negative verdict needs notes" in p for p in library.validate_review(partly, pkg))
    short = answer(pkg)
    short["verdicts"] = short["verdicts"][:59]
    assert any("have no verdict" in p for p in library.validate_review(short, pkg))
    wrong = answer(pkg)
    wrong["package_id"] = PACKAGES["library-review-chatgpt-work"]["package_id"]
    assert "response names a different package_id" in library.validate_review(wrong, pkg)
    excluded = answer(pkg, notes="x", sources=["https://www.espn.com/a"])
    assert any("may not be cited" in p for p in library.validate_review(excluded, pkg))


def test_agreement_is_reported_never_as_proof():
    pkg = PACKAGES["library-review-grok"]
    other = answer(pkg)
    other["reviewer"] = "ChatGPT Work"
    out = library.agreement([answer(pkg), other], pkg)
    assert out["cross_reviewer_agreement"] == 1.0 and "not evidence of correctness" in out["note"]


def test_blind_error_cases_are_sealed_validated_and_scored(tmp_path):
    from cfa_knowledge import library_blind
    template = ROOT / "docs/knowledge/library/blind-error-case-template.json"
    doc = json.loads(template.read_text())
    assert library_blind.validate(doc) == []
    assert len(library_blind.seal(template)) == 64
    out = library_blind.run(doc, tmp_path)
    m = out["measures"]
    assert m["planted"] == 1 and m["detected"] == 1 and m["missed"] == []
    assert m["near_misses"] == 1 and m["false_alerts"] == []
    bad = dict(doc, cases=[dict(doc["cases"][0], expect="maybe", links=[["documents", "nowhere"]])])
    problems = library_blind.validate(bad)
    assert any("expect must be" in p for p in problems) and any("links are" in p for p in problems)
