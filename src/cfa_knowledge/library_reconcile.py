"""Reconcile independent library reviews with the records, the internal auditor and the librarian's adjudication.

Imports external review responses through the existing validator (library.validate_review), measures each response's
quality with deterministic checks, reports per-dimension agreement, and joins everything with the librarian's
record-by-record adjudication. Reviewer verdicts are evidence to weigh, never accepted automatically: the adjudication
file states which findings were confirmed, rejected or routed to research, and why.

    python -m cfa_knowledge.library_reconcile <review-package.json> <adjudication.json> \
        <blind-package.json> <response.json> [<blind-package.json> <response.json> ...]
"""
import hashlib, json, sys
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse

from cfa_knowledge import library

POSITIVE = {"factual": "correct", "classification": "correct", "evidence_quality": "adequate",
            "relationships": "meaningful", "uncertainty_stated": "appropriate", "qualification": "appropriate"}
# The adjudication's categories (owner directive 2026-12-11). Each record carries one or more.
CATEGORIES = ("confirmed_defect", "suspected_defect", "reviewer_disagreement", "missing_evidence",
              "legitimate_uncertainty", "filing_standard_defect", "research_requiring_reproduction", "reviewer_error",
              "no_defect")
DECISIONS = ("corrected", "corrected_before_review", "qualified", "quarantine_rejected", "routed_to_research",
             "no_change")
# Response-quality thresholds. They are deterministic flags for a person to read, not a score of the reviewer.
QUALITY_LIMITS = {"duplicate_note_share": 0.2, "homepage_source_share": 0.1, "unsupported_positive_share": 0.2,
                  "inconsistent_action_share": 0.05}


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _is_homepage(url):
    p = urlparse(url)
    return p.scheme in ("http", "https") and p.path in ("", "/") and not p.query


def quality(response, package):
    """Deterministic response-quality measures. Judgment about whether a reviewer was right stays in the adjudication."""
    items = {i["record_id"]: i for i in package["items"]}
    verdicts = response.get("verdicts", [])
    n = len(verdicts) or 1
    notes = Counter((v.get("notes") or "").strip().lower() for v in verdicts)
    duplicated = sum(c for text, c in notes.items() if text and c > 1)
    sources = [u for v in verdicts for u in v.get("sources", [])]
    homepage = [u for u in sources if _is_homepage(u)]
    # 'adequate' evidence on a record that, as packaged, shows no cited source and the reviewer cites none either
    unsupported_positive = [v["record_id"] for v in verdicts if v.get("evidence_quality") == "adequate"
                            and not items.get(v["record_id"], {}).get("cited_sources") and not v.get("sources")]
    negative = lambda v: v.get("factual") in ("incorrect", "partly_correct")  # noqa: E731
    inconsistent = [v["record_id"] for v in verdicts
                    if (negative(v) and v.get("proposed_action") == "none")
                    or (v.get("proposed_action") in ("correct", "qualify", "reclassify") and not (v.get("proposed_text") or "").strip())]
    m = {"verdicts": len(verdicts),
         "distinct_notes": len([t for t in notes if t]),
         "duplicate_note_share": round(duplicated / n, 3),
         "sources_cited": len(sources), "verdicts_with_sources": sum(1 for v in verdicts if v.get("sources")),
         "homepage_sources": sorted(set(homepage)),
         "homepage_source_share": round(len(homepage) / (len(sources) or 1), 3),
         "unsupported_positive_evidence": unsupported_positive,
         "unsupported_positive_share": round(len(unsupported_positive) / n, 3),
         "inconsistent_actions": inconsistent,
         "inconsistent_action_share": round(len(inconsistent) / n, 3),
         "distribution": {d: dict(Counter(v.get(d) for v in verdicts)) for d in POSITIVE},
         "actions": dict(Counter(v.get("proposed_action") for v in verdicts))}
    m["flags"] = [k for k, limit in QUALITY_LIMITS.items() if m[k] > limit]
    return m


def dimension_agreement(responses):
    """Per-dimension agreement between reviewers on items where each gave a decided (non-uncertain) verdict."""
    out = {}
    by = [{v["record_id"]: v for v in r["verdicts"]} for r in responses]
    for d in POSITIVE:
        both = [rid for rid in by[0] if all(rid in b and b[rid].get(d) != "uncertain" for b in by)]
        same = sum(1 for rid in both if len({b[rid].get(d) for b in by}) == 1)
        out[d] = {"decided_by_all": len(both), "agree": same,
                  "rate": None if not both else round(same / len(both), 3)}
    return out


def _flagged(v):
    return v.get("proposed_action") not in (None, "none") or any(v.get(d) not in (p, "uncertain")
                                                                for d, p in POSITIVE.items())


def validate_adjudication(adj, package):
    problems = []
    ids = {i["record_id"] for i in package["items"]}
    got = [a["record_id"] for a in adj["records"]]
    if set(got) != ids or len(got) != len(ids):
        problems.append("adjudication must cover every package item exactly once")
    for a in adj["records"]:
        bad = [c for c in a["categories"] if c not in CATEGORIES]
        if bad or not a["categories"]:
            problems.append(f"{a['record_id']}: categories {bad or 'missing'}")
        if a["decision"] not in DECISIONS:
            problems.append(f"{a['record_id']}: decision {a['decision']}")
        if not a.get("reason"):
            problems.append(f"{a['record_id']}: a reason is required")
        if "confirmed_defect" in a["categories"] and a["decision"] == "no_change":
            problems.append(f"{a['record_id']}: a confirmed defect needs a correction or a research route")
        if a["decision"] == "routed_to_research" and not a.get("research"):
            problems.append(f"{a['record_id']}: routed to research without an assignment")
        for r, verdict in a.get("reviewers", {}).items():
            if verdict not in ("upheld", "partly_upheld", "rejected", "missed", "not_applicable"):
                problems.append(f"{a['record_id']}: reviewer assessment {verdict}")
    return problems


def reconcile(package, adjudication, pairs):
    """The reconciliation summary: validation, response quality, agreement and the adjudicated outcome per record.

    `package` is the master review package (it carries the internal auditor's flags); `pairs` are
    (blinded package, response) for each reviewer, since each reviewer answered its own randomized package."""
    responses = [r for _, r in pairs]
    validation = {r["reviewer"]: library.validate_review(r, blind) for blind, r in pairs}
    problems = validate_adjudication(adjudication, package)
    by = {r["reviewer"]: {v["record_id"]: v for v in r["verdicts"]} for r in responses}
    adj = {a["record_id"]: a for a in adjudication["records"]}
    rows, tally = [], Counter()
    for item in package["items"]:
        rid, a = item["record_id"], adj.get(item["record_id"], {})
        defect = bool({"confirmed_defect", "filing_standard_defect"} & set(a.get("categories", [])))
        row = {"record_id": rid, "title": item["title"], "internal_audit_flagged": item.get("flagged_by_audit", False),
               "categories": a.get("categories", []), "decision": a.get("decision"),
               "reviewers": {}}
        for name, verdicts in by.items():
            v = verdicts.get(rid, {})
            row["reviewers"][name] = {"flagged": _flagged(v), "factual": v.get("factual"),
                                      "action": v.get("proposed_action"),
                                      "assessment": a.get("reviewers", {}).get(name)}
            if defect:
                tally[(name, "detected_confirmed_defect" if _flagged(v) else "missed_confirmed_defect")] += 1
        if defect:
            tally[("internal_audit", "detected_confirmed_defect" if row["internal_audit_flagged"]
                   else "missed_confirmed_defect")] += 1
        rows.append(row)
    detection = {}
    for (who, what), n in tally.items():
        detection.setdefault(who, {})[what] = n
    return {"schema": "cfa-library-reconciliation/1",
            "package_seed": package.get("seed"), "validation": validation, "adjudication_problems": problems,
            "quality": {r["reviewer"]: quality(r, blind) for blind, r in pairs},
            "dimension_agreement": dimension_agreement(responses) if len(responses) > 1 else None,
            "factual_agreement": library.agreement(responses, package),
            "categories": dict(Counter(c for a in adjudication["records"] for c in a["categories"])),
            "decisions": dict(Counter(a["decision"] for a in adjudication["records"])),
            "defect_detection": detection,
            "records": rows,
            "note": "Reviewer agreement is not evidence of accuracy. Confirmed and rejected findings rest on the "
                    "adjudication's own evidence; detection counts cover items adjudicated as confirmed defects."}


def main(argv=None):
    argv = argv if argv is not None else sys.argv[1:]
    if len(argv) < 4 or len(argv) % 2:
        print(__doc__)
        return 2
    package, adjudication = (json.loads(Path(p).read_text()) for p in argv[:2])
    docs = [json.loads(Path(p).read_text()) for p in argv[2:]]
    out = reconcile(package, adjudication, list(zip(docs[0::2], docs[1::2])))
    print(json.dumps(out, indent=1))
    return 1 if out["adjudication_problems"] or any(out["validation"].values()) else 0


if __name__ == "__main__":
    sys.exit(main())
