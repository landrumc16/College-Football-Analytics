"""Research requests for the pending citations, for an external researcher (for example ChatGPT or Grok, run by the owner).

The library hosts that hold the candidate works are outside this environment's network policy, and adding them was
declined, so each pending entry becomes a precise request: the claim, the publication and edition to check, and the
evidence that must come back. Candidate publications are places to look, never citations: an entry stays
pending_citation until a returned passage is checked against the scan or record by the acquisition process.

    PYTHONPATH=src python -m cfa_knowledge.citation_requests --out docs/knowledge/CITATION-RESEARCH-REQUESTS.md
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONCEPTS = ROOT / "data/knowledge/football-concepts.json"
INVENTORY = ROOT / "data/knowledge/source-inventory.json"

EVIDENCE = ("Return for each source: full title, author or issuing body, publisher, printed year and edition, the URL of the "
            "scan or catalogue record, the page or section, a quotation of at most 50 words (or a close paraphrase), and the "
            "item's rights statement as shown. Say whether the source states the claim directly or only implies it. If no source "
            "is found, answer 'not found' and do not substitute a different claim, year or source. Report any source that "
            "gives a different year or wording.")


def _inventory():
    items = json.loads(INVENTORY.read_text())["items"]
    return {i["key"]: i for i in items}


def candidates(entry, inv):
    """Publications to check for one entry. Inventory items are named with their locator; others by series only."""
    year, cat, kind = entry.get("year"), entry.get("category"), entry["kind"]
    out = []
    green = inv.get("green-1955-chronology")
    if kind == "historical_event" and cat in ("rules", "equipment rules") and year and year <= 1954 and green:
        out.append(f"{green['title']} ({green['creator']}, {green['edition']}, {green['date']}); record: {green['locator']}")
    if kind == "historical_event" and cat in ("rules", "equipment rules") and year and year <= 1940:
        out.append(f"An annual rules guide for the {year} or {year + 1} season, if one was published (Spalding's Official Foot Ball "
                   "Guide is one such series; whether an edition exists for this year is not verified here)")
        for key in ("spalding-guide-1899", "spalding-guide-1915"):
            g = inv.get(key)
            if g and str(year) in (g["date"], str(int(g["date"]) - 1)):
                out.append(f"{g['title']}; record: {g['locator']}")
    if kind == "historical_event" and cat in ("rules", "equipment rules") and year and year >= 1955:
        out.append(f"NCAA Football Rules and Interpretations for the {year} season (NCAA), and the NCAA rules committee's announcement "
                   "of the change")
    if cat == "postseason format" or entry["id"] in ("event/1998-bcs", "event/2014-cfp", "event/2024-twelve-team-cfp", "era/bcs",
                                                     "era/four-team-cfp", "era/playoff", "event/1992-bowl-coalition"):
        out.append("Official College Football Playoff or BCS announcements and format documents for the stated season")
    if cat in ("recruiting and roster", "development", "professional pathway", "player movement") or entry["id"] in (
            "event/2018-transfer-portal", "event/2021-nil", "event/2025-roster-limits", "era/portal-nil-twelve"):
        out.append("NCAA Division I Manual (the bylaw in force for the stated year) and the NCAA's dated announcement of the change")
    if entry["id"] in ("event/1936-ap-poll", "event/1950-coaches-poll"):
        out.append("The Associated Press or the coaches' poll publisher's own history of the poll, or a contemporaneous newspaper")
    if entry["id"] in ("event/1869-first-game", "event/1906-governing-body", "event/1978-division-split", "event/2006-fbs-fcs-names"):
        rb = inv.get("ia-ncaa-record-book-1960")
        out.append("NCAA history or record book for the stated year" + (f"; one identified item: {rb['title']}, record: {rb['locator']}" if rb else ""))
    if kind in ("concept_lineage", "era", "contested_origin", "innovation_claim") and not out:
        out.append("A named secondary history (book or peer-reviewed article) with page references; coaching books of the period "
                   "for first-hand descriptions. The inventory identifies none for this entry. Unsourced web summaries are not acceptable")
        if entry["id"] in ("lineage/single-wing-to-t", "era/early-modern"):
            w = inv.get("warner-course-in-football")
            if w:
                out.append(f"First-hand: {w['title']} ({w['creator']}, {w['date']}); record: {w['locator']} (an original printing, not a "
                           "borrow-only reprint)")
    return out or ["No publication identified; the researcher should name one with the evidence above"]


def _priority(e):
    if e["kind"] == "historical_event":
        return 1 if e.get("year") else 2
    if e["kind"] in ("eligibility_policy",):
        return 2
    return 3


def requests():
    inv = _inventory()
    entries = [e for e in json.loads(CONCEPTS.read_text())["entries"] if e.get("evidence_status") == "pending_citation"]
    rows = []
    for e in sorted(entries, key=lambda e: (_priority(e), e.get("year") or 9999, e["id"])):
        rows.append({"id": e["id"], "priority": _priority(e), "title": e["title"], "year": e.get("year"),
                     "claim": e.get("definition") or e.get("summary") or e["title"],
                     "publications_to_check": candidates(e, inv),
                     "evidence_already_required": e.get("evidence_required") or None,
                     "required_evidence": EVIDENCE})
    return rows


def markdown(rows):
    lines = ["# Citation research requests (pending citations)", "",
             "**Status: suspended (owner direction, 2026-12-09).** The external academic-citation research assignment is suspended. "
             "These items were re-evaluated under the practical public-knowledge standard in `data/knowledge/public-knowledge.json` "
             "(see `docs/knowledge/PUBLIC-KNOWLEDGE.md`); that ledger, not this list, now records each item's status. The list is "
             "kept as a record of the earlier approach.", "",
             "Why this exists: the library and archive hosts that hold these works are outside this environment's network "
             "policy, and the request to allow one was declined. Each request below names the claim, the publication and edition "
             "to check, and the evidence that must come back. The publications are places to look, not citations. Each entry "
             "stays `pending_citation` until a returned passage is checked against the scan or record. Returned answers are "
             "evidence to verify, never facts on arrival.", "",
             "**Instructions to paste with any batch:** " + EVIDENCE, "",
             f"{len(rows)} requests. Priority 1: dated rules and milestones; 2: undated events and eligibility policy; "
             "3: eras, lineages and contested origins (hardest; expect 'not found' answers).", ""]
    for i, r in enumerate(rows, 1):
        lines += [f"## {i}. {r['title']} (`{r['id']}`, priority {r['priority']})", "",
                  f"- **Claim to verify:** {r['claim']}"]
        if r["evidence_already_required"]:
            lines.append(f"- **Library requirement:** {r['evidence_already_required']}")
        lines.append("- **Publications to check:**")
        lines += [f"  - {p}" for p in r["publications_to_check"]]
        lines.append("")
    return "\n".join(lines) + "\n"


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="docs/knowledge/CITATION-RESEARCH-REQUESTS.md")
    ap.add_argument("--json", default="data/knowledge/citation-research-requests.json")
    a = ap.parse_args(argv)
    rows = requests()
    (ROOT / a.out).write_text(markdown(rows))
    (ROOT / a.json).write_text(json.dumps({"schema": "cfa-citation-requests/1", "count": len(rows), "evidence": EVIDENCE,
                                           "requests": rows}, indent=1) + "\n")
    print(json.dumps({"requests": len(rows), "by_priority": {p: sum(1 for r in rows if r["priority"] == p) for p in (1, 2, 3)}}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
