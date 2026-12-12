"""Second independent review: a focused correction-verification package for findings at the Correct stage.

The Research Librarian corrected the ten findings confirmed by the reconciliation of 2026-12-11; it may not certify its own
corrections. This module prepares what an independent reviewer needs to verify them, checks a reviewer's response, and only
then moves a verified finding to Verify (cfa_knowledge.library.advance, method external_review). Nothing is closed here.

  original records   the catalog built at the commit the first reviewers saw (librarian review, 7f63389a)
  corrected records  the catalog built at the reconciliation commit (0b4b7a4c)
Both are rebuilt from the repository (python -m cfa_knowledge.importers); the commands are in the package.

  python -m cfa_knowledge.correction_verification build ORIGINAL_CATALOG_DIR CORRECTED_CATALOG_DIR
  python -m cfa_knowledge.correction_verification check RESPONSE.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
from pathlib import Path

from . import library

SCHEMA = "cfa-correction-verification/1"
RESPONSE_SCHEMA = "cfa-correction-verification-response/1"
LIBRARY = Path("data/knowledge/library")
PACKAGE = LIBRARY / "correction-verification-20261212.json"
FINDINGS = LIBRARY / "findings.json"
FINDING_IDS = ("LAF-79c917aec5", "LAF-307f2ce6ea", "LAF-bcfe993070", "LAF-c4e3f62a49", "LAF-949703e1d5", "LAF-8004adbe1c",
               "LAF-354ebca8db", "LAF-c85b686a39", "LAF-e72f786c89", "LAF-55f801e561")
ORIGINAL_COMMIT, CORRECTED_COMMIT = "7f63389a", "0b4b7a4c76644085f45b4e3c9b65ccf3ba9143fe"
VERDICTS = ("verified", "partly_verified", "not_verified", "cannot_assess")
RECORD_VERDICTS = ("correction_sound", "correction_insufficient", "correction_introduced_error", "cannot_assess")
SAMPLE = 6  # full original/corrected records per finding: the highest-risk first, then a seeded random draw
# The correcting librarian (an AI acting in the Research, Collections and Chief Librarian roles) cannot certify its own work.
CORRECTORS = ("claude", "research librarian", "collections librarian", "chief librarian", "records room")
PRIORITY = [{"reviewer": "ChatGPT Work", "priority": 1, "note": "prioritized by the owner (2026-12-12)"},
            {"reviewer": "Grok", "priority": 2, "note": "its 2026-12-11 audit stays on file; a revised response is "
                                                         "evaluated with the same validator when it arrives"}]


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _record(cat, rid):
    r = cat.resolve(rid)
    if not r["available"]:
        return None
    return {"title": r["title"], "kind": r["kind"], "verification": r["verification"], "epistemic": r["epistemic"],
            "sha256": r["sha256"], "payload": r["payload"]}


def _changed(a, b):
    if a is None or b is None:
        return ["(record missing in one catalog)"]
    keys = sorted(set(a["payload"]) | set(b["payload"]))
    out = [k for k in keys if a["payload"].get(k) != b["payload"].get(k)]
    return out + [k for k in ("title", "verification", "epistemic") if a[k] != b[k]]


SAFEGUARD_TESTS = {  # tests that guard a correction without naming its check
    "external_review_claims": ["tests/knowledge/test_library_reconcile.py::test_apply_review_repairs_sources_marks_defunct_hosts_and_keeps_history",
                               "tests/knowledge/test_library_reconcile.py::test_record_corrections_set_fields_remove_relations_and_keep_previous_values"],
    "research_reproducibility": ["tests/knowledge/test_library_reconcile.py::test_bootstrap_inputs_have_a_canonical_order"],
}


def _safeguards(check, tests_dir=Path("tests")):
    """Tests that guard against recurrence: those that name the check, and the known ones that do not."""
    hits = list(SAFEGUARD_TESTS.get(check, []))
    for p in sorted(tests_dir.rglob("*.py")):
        if check in p.read_text(errors="replace"):
            hits.append(str(p))
    return hits


def build(original_dir, corrected_dir, findings_path=FINDINGS, out=PACKAGE, seed=20261212):
    from .catalog import Catalog
    orig = Catalog(Path(original_dir) / "catalog.sqlite", Path(original_dir) / "objects")
    corr = Catalog(Path(corrected_dir) / "catalog.sqlite", Path(corrected_dir) / "objects")
    ledger = json.loads(Path(findings_path).read_bytes())
    by_id = {f["id"]: f for f in ledger["findings"]}
    standards = json.loads((LIBRARY / "filing-standards.json").read_bytes())
    reviews = sorted(str(p) for p in (LIBRARY / "blind-review/responses").glob("*.json"))
    rng = random.Random(seed)
    findings = []
    for fid in FINDING_IDS:
        f = by_id[fid]
        rows = []
        for rid in f["affected_records"]:
            a, b = _record(orig, rid), _record(corr, rid)
            rows.append({"record_id": rid, "title": (b or a or {}).get("title"), "kind": (b or a or {}).get("kind"),
                         "changed": _changed(a, b), "a": a, "b": b})
        changed = [r for r in rows if r["changed"]]
        risk = sorted(changed, key=lambda r: (-len(r["changed"]), r["record_id"]))[: SAMPLE // 2]
        rest = [r for r in rows if r not in risk]
        draw = sorted(rng.sample(rest, min(len(rest), SAMPLE - len(risk))), key=lambda r: r["record_id"])
        sample = [{"record_id": r["record_id"], "selected_by": "risk" if r in risk else "random",
                   "changed_fields": r["changed"], "original": r["a"], "corrected": r["b"]} for r in risk + draw]
        kinds = sorted({r["kind"] for r in rows if r["kind"]})
        findings.append({
            "finding_id": fid, "summary": f["summary"], "check": f["check"], "severity": f["severity"],
            "category": f["category"], "detection_method": f["detection_method"], "detected_at": f["detected_at"],
            "root_cause": f.get("root_cause"), "proposed_correction": f.get("proposed_correction"),
            "correction_history": f["correction_history"], "lifecycle": f["history"], "status": f["status"],
            "evidence": f.get("evidence") or {},
            "filing_standard": {"check": standards["checks"].get(f["check"]),
                                "required_fields": {k: standards["required_fields"].get(k) for k in kinds}},
            "safeguards": _safeguards(f["check"]) or ["none yet: no regression test guards this correction (recorded in "
                                                      "the audit register as an open safeguard)"],
            "affected": {"count": len(rows), "changed": len(changed), "unchanged": len(rows) - len(changed),
                         "records": [{k: r[k] for k in ("record_id", "title", "kind", "changed")} for r in rows]},
            "sample": sample,
            "what_to_verify": _what_to_verify(f, len(changed), len(rows)),
        })
    package = {
        "schema": SCHEMA, "prepared_at": "2026-12-12", "prepared_by": "Research Librarian (AI); it may not verify",
        "purpose": "Independent verification of corrections made by the Research Librarian to ten findings confirmed "
                   "by the reconciliation of the ChatGPT Work and Grok audits (2026-12-11).",
        "reviewers": PRIORITY,
        "independence": {"rule": "A reviewer who made, directed or reviewed any of these corrections cannot verify them. "
                                 "Agreement between AI reviewers is evidence, not truth: each verdict needs its own "
                                 "evidence.", "excluded": list(CORRECTORS)},
        "states": {"original": {"commit": ORIGINAL_COMMIT, "meaning": "the state the first reviewers saw"},
                   "corrected": {"commit": CORRECTED_COMMIT, "meaning": "the reconciled state now proposed for main"}},
        "reproduce": [
            f"git checkout {ORIGINAL_COMMIT} && PYTHONPATH=src:. python -m cfa_knowledge build --root build/orig",
            f"git checkout {CORRECTED_COMMIT} && PYTHONPATH=src:. python -m cfa_knowledge build --root build/corr",
            "PYTHONPATH=src:. python -m cfa_knowledge.correction_verification build build/orig build/corr",
            "PYTHONPATH=src:. python -m cfa_knowledge.library audit --catalog build/corr --to build/audit.json",
        ],
        "prior_reviews": [{"path": p, "sha256": _sha(p)} for p in reviews],
        "adjudication": {"path": str(LIBRARY / "reconciliation-20261211.json"),
                         "sha256": _sha(LIBRARY / "reconciliation-20261211.json")},
        "known_issues": [
            "Ledger chronology: detected_at (22:40 UTC) is later than the investigate/correct entries (21:54 UTC) for "
            "findings opened from the independent reviews, because the ledger entry was written after the corrections "
            "were filed. The order of work was review, correction, ledger entry; no timestamp was altered.",
            "LAF-8004adbe1c changes no record text: the six FiveThirtyEight sources now do not count as support.",
            "LAF-e72f786c89 corrected the review packager, not the records: unchanged records are expected there.",
        ],
        "findings": findings,
        "response_template": response_template(),
    }
    Path(out).write_text(json.dumps(package, indent=1, sort_keys=True) + "\n")
    return package


def _what_to_verify(f, changed, total):
    base = {"external_review_claims": "each corrected claim is supported by its cited permitted source and no longer "
                                      "overgeneralises, dates or attributes beyond it",
            "snapshot_periods": "every program snapshot states its measurement period and scope, and the values are unchanged",
            "gap_inventory": "no gap record asserts an absence the library contradicts",
            "relation_direction": "the relation now points the documented way ('uses' = built from the target)",
            "source_link_validity": "links resolve to the stated publisher's page, and defunct-host sources are not counted as support",
            "research_conclusion_wording": "the practical conclusion is no stronger than the study's outcome",
            "research_reproducibility": "the bootstrap intervals reproduce identically under different hash seeds",
            "review_package_relationships": "packaged records now show their incoming supporting sources",
            "subtype_consistency": "each technique rubric has a payload of its own subtype or a published reason"}
    return f"{base.get(f['check'], f['summary'])} ({changed} of {total} affected records changed)"


def response_template():
    return {"schema": RESPONSE_SCHEMA, "package": str(PACKAGE),
            "reviewer": {"name": "", "kind": "ai_assistant | person | organization", "delivered_at": "YYYY-MM-DD",
                         "independence": "I did not make, direct or review these corrections."},
            "findings": [{"finding_id": fid, "verdict": "|".join(VERDICTS), "evidence": "what you checked and how",
                          "records": [{"record_id": "", "verdict": "|".join(RECORD_VERDICTS), "note": ""}],
                          "new_issues": []} for fid in FINDING_IDS]}


def _is_corrector(name):
    n = (name or "").lower()
    return any(c in n for c in CORRECTORS)


def validate(response, package=None):
    """Problems with a reviewer's response; an empty list means it may be applied."""
    problems = []
    if response.get("schema") != RESPONSE_SCHEMA:
        problems.append(f"schema must be {RESPONSE_SCHEMA}")
    who = response.get("reviewer") or {}
    if not who.get("name") or not who.get("delivered_at"):
        problems.append("reviewer needs a name and delivered_at")
    if _is_corrector(who.get("name")):
        problems.append("the correcting librarian cannot verify its own corrections")
    if "did not" not in (who.get("independence") or ""):
        problems.append("reviewer must state independence from the corrections")
    known = set(FINDING_IDS)
    seen = set()
    sample_ids = {f["finding_id"]: {s["record_id"] for s in f["sample"]} for f in (package or {}).get("findings", [])}
    for item in response.get("findings", []):
        fid = item.get("finding_id")
        if fid not in known:
            problems.append(f"unknown finding {fid}")
            continue
        seen.add(fid)
        if item.get("verdict") not in VERDICTS:
            problems.append(f"{fid}: verdict must be one of {', '.join(VERDICTS)}")
        if item.get("verdict") in ("verified", "partly_verified") and len((item.get("evidence") or "").strip()) < 20:
            problems.append(f"{fid}: a verified verdict needs its own evidence")
        for rec in item.get("records", []):
            if rec.get("verdict") not in RECORD_VERDICTS:
                problems.append(f"{fid}: record verdict must be one of {', '.join(RECORD_VERDICTS)}")
            if sample_ids and rec.get("record_id") and rec["record_id"] not in sample_ids.get(fid, set()):
                problems.append(f"{fid}: {rec['record_id']} is not in this finding's sample")
        if item.get("verdict") == "verified" and any(r.get("verdict") in ("correction_insufficient", "correction_introduced_error")
                                                     for r in item.get("records", [])):
            problems.append(f"{fid}: verified, but a sampled record is marked insufficient or erroneous")
    missing = known - seen
    if missing:
        problems.append(f"no verdict for {len(missing)} finding(s): {', '.join(sorted(missing))}")
    return problems


def apply(response, response_path, findings_path=FINDINGS, package=None, write=True):
    """Move each finding the reviewer verified to Verify. Anything else stays at Correct with the reviewer's note.
    Never closes a finding: closing is a separate step after the owner sees the verification."""
    problems = validate(response, package)
    if problems:
        raise ValueError("; ".join(problems))
    ledger = json.loads(Path(findings_path).read_bytes())
    by_id = {f["id"]: f for f in ledger["findings"]}
    name = response["reviewer"]["name"]
    out = {}
    for item in response["findings"]:
        f = by_id[item["finding_id"]]
        if item["verdict"] == "verified" and f["status"] == "correct":
            library.advance(f, "verify", name, method="external_review", passed=True,
                            evidence={"response": str(response_path), "sha256": _sha(response_path),
                                      "summary": item["evidence"][:500]})
            out[item["finding_id"]] = "verified"
        else:
            f.setdefault("verification_reviews", []).append({"by": name, "verdict": item["verdict"],
                                                             "evidence": item.get("evidence"),
                                                             "response": str(response_path)})
            out[item["finding_id"]] = f"remains at {f['status']} ({item['verdict']})"
    if write:
        Path(findings_path).write_text(json.dumps(ledger, indent=1, sort_keys=True) + "\n")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(prog="cfa_knowledge.correction_verification")
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("original")
    b.add_argument("corrected")
    c = sub.add_parser("check")
    c.add_argument("response")
    a = ap.parse_args(argv)
    if a.cmd == "build":
        p = build(a.original, a.corrected)
        print(json.dumps({f["finding_id"]: f["affected"]["changed"] for f in p["findings"]}, indent=1))
        return 0
    package = json.loads(PACKAGE.read_bytes()) if PACKAGE.exists() else None
    problems = validate(json.loads(Path(a.response).read_bytes()), package)
    print(json.dumps({"valid": not problems, "problems": problems}, indent=1))
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
