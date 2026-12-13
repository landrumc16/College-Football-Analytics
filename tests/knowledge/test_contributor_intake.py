"""Contributor intake 2026-12-13: originals preserved, contributor reports kept distinct, corrections keep their history."""
import hashlib
import json
from pathlib import Path

from cfa_knowledge import public_knowledge

ROOT = Path(__file__).resolve().parents[2]
LIB = ROOT / "data/knowledge/library"
INTAKE = json.loads((LIB / "contributions/2026-12-13/intake-20261213.json").read_text())


def test_all_eight_originals_are_preserved_byte_identical():
    assert sorted(o["assignment"] for o in INTAKE["originals"]) == ["RA-01", "RA-02", "RA-03", "RA-04", "RA-05", "RA-06",
                                                                    "RA-07", "RA-12"]
    for o in INTAKE["originals"]:
        raw = (ROOT / o["file"]).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == o["sha256"] and len(raw) == o["bytes"]
        assert json.loads(raw)["schema"] == "cfa-research-contribution/1"


def test_every_claim_has_a_librarian_decision_and_unopened_sources_stay_contributor_reported():
    for a in INTAKE["adjudications"]:
        assert a["claims"] and all(c["decision"] for c in a["claims"])
        for s in a["sources"]:
            assert s["link_check"]
            assert ("librarian_reading" in s) <= s["link_check"].startswith("opened")
    review = json.loads((LIB / "librarian-review.json").read_text())
    contributed = {s["id"] for a in INTAKE["adjudications"] for s in a["sources"]}
    filed = [s for c in review["entry_corrections"] if c.get("reviewed_at") == "2026-12-13"
             for s in c.get("add_sources", []) if not s.get("existing") and s["id"] in contributed]
    assert filed
    for s in filed:
        if s["review"].startswith("opened by the librarian"):
            continue
        assert "not opened by the librarian" in s["review"]
    # a claim filed without sources is recorded as a null result, never as support
    nulls = [c for a in INTAKE["adjudications"] for c in a["claims"] if not c["sources"]]
    assert nulls and all(c["decision"] == "recorded_as_bounded_null" for c in nulls)


def test_superseded_corrections_keep_their_earlier_versions_and_references():
    review = json.loads((LIB / "librarian-review.json").read_text())
    by = {c["entry"]: c for c in review["entry_corrections"]}
    for entry in ("pk/2013-targeting", "pk/redshirt", "pk/commitment", "pk/1906-forward-pass", "pk/five-year-clock"):
        c = by[entry]
        assert c["reviewed_at"] == "2026-12-13" and c["earlier"]
        kept = {s["id"] for s in c.get("add_sources", [])}
        assert {s["id"] for s in c["earlier"][-1].get("add_sources", []) if not s.get("existing")} <= kept
    data = public_knowledge.apply_review(public_knowledge.load(), review)
    problems = public_knowledge.validate(data, json.loads((ROOT / "data/knowledge/football-concepts.json").read_text()))
    assert not [p for p in problems if "pk/spread-passing" not in p]  # pk/spread-passing is RA-11's open item


def test_closed_assignments_match_the_intake_and_the_misrouted_question_is_reassigned():
    reg = {a["id"]: a for a in json.loads((LIB / "research-assignments.json").read_text())["assignments"]}
    assert {k for k, a in reg.items() if a["status"] == "closed"} == {"RA-02", "RA-03", "RA-04", "RA-05", "RA-06", "RA-07"}
    for a in INTAKE["adjudications"]:
        assert a["assignment_outcome"] == reg[a["assignment"]].get("closure", {}).get("outcome", "open (progress filed)")
    assert reg["RA-03"]["question_correction"]["earlier"] == reg["RA-03"]["question"]
    assert reg["RA-13"]["status"] == "open" and "Air Raid" in reg["RA-13"]["question"]
