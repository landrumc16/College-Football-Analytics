"""Permanent knowledge acquisition process, built on the existing catalog (no separate knowledge system).

Ten stages, each a small rule set whose outcome is filed through FilingService into the cabinet that already owns that
record type:

    1 discovery            research_queue (RS)    a candidate source or proposal enters the queue with where it came from
    2 credibility          verification (EV)      origin, authorship, date, edition and corroboration scored to a tier
    3 permission           rights_record (EV)     what may be done, decided only from checked evidence; open access is
                                                  never treated as copyright permission, and blocked access stays unverified
    4 examination          publication (RS)       bibliographic completeness: title, creator, edition, date, locator
    5 extraction           knowledge_claim (RS)   only with a precise passage (quote/page/section) and only if permitted
    6 validation           validation (RS)        graduated standards by claim type (definitions do not need a human
                                                  expert; technique, player and team-specific evaluations always do)
    7 duplicate detection  match_candidate (ID)   token overlap against the concept library and earlier claims
    8 authoritative filing the catalog itself     every stage's record is versioned and linked
    9 relationships        links + contradiction  supports / contradicts / related_to against library entries
   10 reevaluation         followup (RS)          a due date by record type (terms 180 days, blocked access 30 days ...)

Agreement between AI systems is not independent evidence: sources in the 'ai-generated' independence group never count
toward a corroboration requirement. Nothing here fetches anything; access checks are recorded by whoever performed them.
"""
from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path

from .identity import cfa_id

ROOT = Path(__file__).resolve().parents[2]
INVENTORY = ROOT / "data/knowledge/source-inventory.json"
REVIEW = ROOT / "data/knowledge/expertise-review.json"
LIBRARY = ROOT / "data/knowledge/football-concepts.json"

# ---------------------------------------------------------------- 2. credibility
ORIGIN_POINTS = {"primary_official": 3, "primary_contemporary": 3, "institutional_archive": 2, "scholarly_secondary": 2,
                 "data_provider": 2, "aggregator": 1, "ai_generated": 0, "unknown": 0}


def assess_credibility(item):
    """Score 0-8 from origin, identified creator, date, edition and independent corroboration; tier A-D."""
    score = ORIGIN_POINTS.get(item.get("origin", "unknown"), 0)
    reasons = [f"origin {item.get('origin', 'unknown')} (+{score})"]
    for field, label in (("creator", "creator identified"), ("date", "date identified"), ("edition", "edition identified")):
        if item.get(field) and "unknown" not in str(item[field]).lower() and "various" not in str(item[field]).lower():
            score += 1
            reasons.append(f"{label} (+1)")
    corroborating = [c for c in item.get("corroboration", []) if c.get("independence_group") not in (None, "ai-generated")]
    if corroborating:
        score += min(2, len(corroborating))
        reasons.append(f"{len(corroborating)} independent corroboration(s) (+{min(2, len(corroborating))})")
    if item.get("grouped"):
        score = min(score, 3)
        reasons.append("grouped entry: individual publications not identified (capped at 3)")
    tier = "A" if score >= 6 else "B" if score >= 4 else "C" if score >= 2 else "D"
    return {"score": score, "tier": tier, "reasons": reasons}


# ---------------------------------------------------------------- 3. permission
STATUSES = {
    "public_domain_verified": dict(may_extract_text=True, may_cite_facts=True, max_quote_words=None),
    "permitted_by_terms": dict(may_extract_text=True, may_cite_facts=True, max_quote_words=None),
    "citation_only": dict(may_extract_text=False, may_cite_facts=True, max_quote_words=50),
    "public_domain_claimed_unverified": dict(may_extract_text=False, may_cite_facts=False, max_quote_words=0),
    "open_access_terms_unverified": dict(may_extract_text=False, may_cite_facts=False, max_quote_words=0),
    "unverified_access_blocked": dict(may_extract_text=False, may_cite_facts=False, max_quote_words=0),
    "restricted_do_not_acquire": dict(may_extract_text=False, may_cite_facts=False, max_quote_words=0),
    "unidentified": dict(may_extract_text=False, may_cite_facts=False, max_quote_words=0),
}
PUBLIC_DOMAIN_CUTOFF = 1930  # US publications through 1930 are in the US public domain as of 2026


def determine_permission(item):
    """Decide what may be done from the checks actually performed, never from the claim alone."""
    checks = item.get("checks", [])
    reached = [c for c in checks if c.get("outcome") == "read"]
    blocked = [c for c in checks if c.get("outcome") in ("blocked", "refused")]
    claim = (item.get("claimed_rights") or "").lower()
    if item.get("grouped") or not item.get("locator"):
        return dict(status="unidentified", basis="No individual publication and access location identified; nothing can be decided.",
                    **STATUSES["unidentified"])
    terms = [c for c in reached if c.get("grants")]
    if terms:
        return dict(status="permitted_by_terms", basis=f"Terms read {terms[0]['at']}: {terms[0]['grants']}",
                    scope_limits=terms[0].get("limits"), **STATUSES["permitted_by_terms"])
    verified_year = next((c["verified_year"] for c in reached if c.get("verified_year")), None)
    if verified_year and verified_year <= PUBLIC_DOMAIN_CUTOFF and item.get("us_publication"):
        return dict(status="public_domain_verified", basis=f"US publication year {verified_year} verified on the item page",
                    **STATUSES["public_domain_verified"])
    if any(c.get("lending_only") for c in reached):
        return dict(status="restricted_do_not_acquire", basis="Lending-library (borrow-only) copy", **STATUSES["restricted_do_not_acquire"])
    if "copyright" in claim and not any(k in claim for k in ("not_in_copyright", "public domain", "no known", "open access")):
        return dict(status="citation_only", basis="In copyright by the inventory's own statement; facts with a short cited "
                    "quotation only", **STATUSES["citation_only"])
    if blocked and not reached:
        return dict(status="unverified_access_blocked",
                    basis=f"Access check {blocked[0]['at']} {blocked[0]['outcome']}: {blocked[0].get('evidence', '')}".strip(),
                    **STATUSES["unverified_access_blocked"])
    if "open access" in claim or "no known" in claim:
        return dict(status="open_access_terms_unverified", basis="Open access is not copyright permission; terms not read",
                    **STATUSES["open_access_terms_unverified"])
    return dict(status="public_domain_claimed_unverified", basis="Rights claimed by the inventory, not verified here",
                **STATUSES["public_domain_claimed_unverified"])


# ---------------------------------------------------------------- 4. examination
BIBLIOGRAPHIC = ("title", "creator", "date", "edition", "locator")


def examine(item):
    missing = [f for f in BIBLIOGRAPHIC if not item.get(f) or "unknown" in str(item[f]).lower()]
    return {"complete": not missing, "missing": missing}


# ---------------------------------------------------------------- 5. extraction
def extract(claim, permission):
    """A claim is extractable only with a precise passage and only within what the permission allows."""
    passage = claim.get("passage") or {}
    if not (passage.get("page") or passage.get("section") or passage.get("quote")):
        return {"extracted": False, "reason": "no precise passage (page, section or quotation)"}
    if not permission["may_cite_facts"]:
        return {"extracted": False, "reason": f"permission status {permission['status']} does not allow extraction"}
    words = len((passage.get("quote") or "").split())
    if permission["max_quote_words"] is not None and words > permission["max_quote_words"]:
        return {"extracted": False, "reason": f"quotation of {words} words exceeds the {permission['max_quote_words']}-word limit"}
    return {"extracted": True, "reason": "passage located and permitted"}


# ---------------------------------------------------------------- 6. graduated validation
STANDARDS = {
    # Owner direction 2026-12-09: established football knowledge (rules, history, eligibility, widely described schemes)
    # needs one reliable public website reference, written up independently; no academic citation, original publication,
    # page number or individual expert approval. Disputed items record every position (public_knowledge.validate).
    "established_public_knowledge": {"min_sources": 1, "independent_groups": 1, "human_expert": False, "public_reference": True,
                                     "rule": "One reliable public website reference (title, link, date accessed, restrictions)."},
    "basic_definition": {"min_sources": 0, "independent_groups": 0, "human_expert": False,
                         "rule": "First-party definition accepted on reviewer agreement; no team or result is claimed."},
    "established_concept": {"min_sources": 1, "independent_groups": 1, "human_expert": False,
                            "rule": "One authoritative published description (coaching literature, rulebook)."},
    "historical_fact": {"min_sources": 1, "independent_groups": 1, "human_expert": False, "primary_or_two": True,
                        "rule": "One primary source (rulebook, official guide, official record) or two independent secondary sources."},
    "tactical_relationship": {"min_sources": 1, "independent_groups": 1, "human_expert": True,
                              "rule": "Coaching literature plus a statistical proxy; verified status needs expert review."},
    "statistical_tendency": {"registered_study": True, "human_expert": False,
                             "rule": "A registered study with method, interval and replication."},
    "team_specific_observation": {"human_expert": True, "charting": True,
                                  "rule": "Permitted charting or film with inter-rater agreement and expert review."},
    "technique_evaluation": {"human_expert": True, "rule": "Expert coach review against a published rubric."},
    "player_evaluation": {"human_expert": True, "identity_decision": True,
                          "rule": "Permitted source, the owner's name decision and expert review."},
    "predictive_finding": {"registered_study": True, "human_expert": False,
                           "rule": "Registered study with replication; any engine change needs separate owner approval."},
}


def validate(claim):
    """Return verified / candidate / insufficient with the reason, under the claim type's standard."""
    std = STANDARDS[claim["claim_type"]]
    if std.get("public_reference"):
        refs = [s for s in claim.get("sources", []) if s.get("independence_group") != "ai-generated"
                and all(s.get(f) for f in ("title", "url", "accessed", "restrictions"))]
        if claim.get("disputed"):
            return {"status": "candidate", "reason": "disputed: every conflicting public account is recorded; none is chosen"}
        return {"status": "verified" if refs else "insufficient", "reason": std["rule"]}
    sources = [s for s in claim.get("sources", []) if s.get("independence_group") != "ai-generated" and s.get("passage_located")]
    groups = {s["independence_group"] for s in sources}
    if std.get("human_expert") and not claim.get("expert_review"):
        return {"status": "candidate", "reason": "requires expert review: " + std["rule"]}
    if std.get("registered_study"):
        ok = bool(claim.get("study_record"))
        return {"status": "verified" if ok else "insufficient", "reason": std["rule"]}
    if std.get("primary_or_two"):
        primary = any(s.get("primary") for s in sources)
        ok = primary or len(groups) >= 2
        return {"status": "verified" if ok else "candidate" if claim.get("evidence_required") else "insufficient",
                "reason": std["rule"] + ("" if ok else f" Located: {len(sources)} source(s), {len(groups)} group(s).")}
    ok = len(sources) >= std["min_sources"] and len(groups) >= std["independent_groups"]
    return {"status": "verified" if ok else "candidate", "reason": std["rule"]}


# ---------------------------------------------------------------- 7. duplicate detection
STOP = set("a an and the of to in on for by with from as at is are was were be been or that this it its into than then "
           "which who under after before their there these those not no".split())


def tokens(text):
    words = re.findall(r"[a-z0-9]+", text.lower().replace("-", " "))
    return {w.rstrip("s") if len(w) > 3 else w for w in words if w not in STOP}


def duplicates(text, corpus, year=None, threshold=0.4, limit=3):
    """Library entries that already cover the text. Score: the larger of token overlap (Jaccard) and 0.7 x the share of
    the proposal's tokens found in the entry (a short proposal inside a longer definition); a matching year adds 0.25,
    a different stated year subtracts 0.25 (same subject, different event)."""
    t = tokens(text)
    out = []
    for e in corpus:
        other = tokens(e["title"] + " " + e.get("definition", ""))
        if not t or not other:
            continue
        common = len(t & other)
        j = max(common / len(t | other), 0.7 * common / len(t))
        if year and e.get("year"):
            j += 0.25 if e["year"] == year else -0.25
        if j >= threshold:
            out.append({"id": e["id"], "score": round(j, 3)})
    return sorted(out, key=lambda x: -x["score"])[:limit]


# ---------------------------------------------------------------- 10. reevaluation
INTERVALS = {"rights_record": 180, "unverified_access_blocked": 30, "eligibility_policy": 365, "historical_event": 5 * 365,
             "concept": 3 * 365, "finding": 365, "null_result": 365, "source": 365}


def reevaluation_due(kind, checked_at, status=None):
    days = INTERVALS.get(status, INTERVALS.get(kind, 365))
    return (dt.date.fromisoformat(checked_at[:10]) + dt.timedelta(days=days)).isoformat()


# ---------------------------------------------------------------- the process, filed into the catalog
def _facets(*subjects):
    return {"subject": ["knowledge acquisition", *subjects], "discipline": ["Institutional Research"]}


def process_inventory(imp, inventory):
    """Stages 1-4 and 10 for every inventory item; returns one row per item."""
    rows = []
    for item in inventory["items"]:
        key = "acquisition/" + item["key"]
        cred, perm, exam = assess_credibility(item), determine_permission(item), examine(item)
        last = max((c["at"] for c in item.get("checks", [])), default=inventory["reviewed_at"])
        due = reevaluation_due("rights_record", last, perm["status"])
        q = cfa_id("research_queue", key)
        imp.file({"record_id": q, "kind": "research_queue", "title": f"Source candidate: {item['title']}"[:140],
                  "source_ids": ["cfa-research"], "facets": _facets("source discovery"), "epistemic": "unresolved_question",
                  "verification": "registered", "provenance": "derived", "scope": "metadata",
                  "payload": {"stage": "discovery", "inventory_number": item["number"], "discovered_via": inventory["origin"],
                              "category": item["category"], "target_cabinets": item.get("cabinets", []),
                              "claimed": {k: item.get(k) for k in ("creator", "date", "edition", "locator", "claimed_rights")}}})
        src = cfa_id("source", key)
        imp.file({"record_id": src, "kind": "source", "title": item["title"][:140], "source_ids": ["cfa-research"],
                  "facets": _facets("source register"), "verification": "unresolved" if perm["status"] not in
                  ("public_domain_verified", "permitted_by_terms") else "verified", "provenance": "derived", "scope": "metadata",
                  "payload": {"status": "candidate" if not perm["may_cite_facts"] else "usable", "title": item["title"],
                              "creator": item.get("creator"), "date": item.get("date"), "locator": item.get("locator"),
                              "category": item["category"], "registered_grants": "none (not a registered catalog source)"},
                  "links": [imp.link("derived_from", q)]})
        imp.file({"record_id": cfa_id("verification", key), "kind": "verification", "title": f"Credibility: {item['title']}"[:140],
                  "source_ids": ["cfa-research"], "facets": _facets("credibility"), "epistemic": "analytical_conclusion",
                  "verification": "registered", "provenance": "derived", "scope": "metadata",
                  "payload": {"stage": "credibility", **cred}, "links": [imp.link("qualifies", src)]})
        imp.file({"record_id": cfa_id("rights_record", key), "kind": "rights_record", "title": f"Permission: {item['title']}"[:140],
                  "source_ids": ["cfa-research"], "facets": _facets("permission"), "epistemic": "analytical_conclusion",
                  "verification": "verified" if perm["status"] in ("permitted_by_terms", "public_domain_verified") else "unresolved",
                  "provenance": "derived", "scope": "metadata",
                  "payload": {"stage": "permission", **perm, "claimed_rights": item.get("claimed_rights"),
                              "checks": item.get("checks", []), "open_access_is_not_permission": True},
                  "links": [imp.link("qualifies", src)]})
        imp.file({"record_id": cfa_id("publication", key), "kind": "publication", "title": f"Examination: {item['title']}"[:140],
                  "source_ids": ["cfa-research"], "facets": _facets("publication examination"), "epistemic": "analytical_conclusion",
                  "verification": "registered", "provenance": "derived", "scope": "metadata",
                  "payload": {"stage": "examination", **exam, "issues": item.get("issues", [])}, "links": [imp.link("documents", src)]})
        imp.file({"record_id": cfa_id("followup", key), "kind": "followup", "title": f"Reevaluate: {item['title']}"[:140],
                  "source_ids": ["cfa-research"], "facets": _facets("reevaluation"), "epistemic": "unresolved_question",
                  "verification": "registered", "provenance": "derived", "scope": "metadata",
                  "payload": {"stage": "reevaluation", "due": due, "last_checked": last, "reason": perm["status"],
                              "next_action": item.get("next_action")}, "links": [imp.link("qualifies", src)]})
        rows.append({"key": item["key"], "number": item["number"], "title": item["title"], "credibility": cred["tier"],
                     "permission": perm["status"], "may_extract": perm["may_extract_text"], "complete": exam["complete"],
                     "missing": exam["missing"], "issues": item.get("issues", []), "reevaluate": due})
    return rows


def process_review(imp, review, library):
    """Stages 5-9 for each proposed knowledge entry: duplicate check, accuracy assessment, validation, filing, relations."""
    rid = {e["id"]: cfa_id(e["kind"], "football-concepts/" + e["id"]) for e in library}
    rows = []
    for p in review["proposals"]:
        key = "expertise-review/" + p["key"]
        matches = duplicates(p["title"] + " " + p["text"], library, p.get("year"))
        v = validate({"claim_type": p["claim_type"], "sources": p.get("sources", []), "evidence_required": True})
        if p["assessment"] in ("inaccurate", "unsupported"):
            v = {"status": "rejected", "reason": p["note"]}
        claim = cfa_id("knowledge_claim", key)
        links = [imp.link("related_to", rid[m["id"]]) for m in matches if m["id"] in rid]
        imp.file({"record_id": claim, "kind": "knowledge_claim", "title": f"Proposed entry {p['number']}: {p['title']}"[:140],
                  "source_ids": ["cfa-research"], "facets": _facets("expertise review"),
                  "epistemic": "contradictory_evidence" if p["assessment"] == "inaccurate" else "unresolved_question",
                  "verification": "unresolved", "provenance": "derived",
                  "payload": {"stage": "extraction", "proposal": p["text"], "proposed_by": review["origin"],
                              "claim_type": p["claim_type"], "assessment": p["assessment"], "note": p["note"],
                              "action": p["action"], "duplicates": matches},
                  "links": links})
        imp.file({"record_id": cfa_id("validation", key), "kind": "validation", "title": f"Validation: {p['title']}"[:140],
                  "source_ids": ["cfa-research"], "facets": _facets("validation"), "epistemic": "analytical_conclusion",
                  "verification": "registered", "provenance": "derived",
                  "payload": {"stage": "validation", "standard": STANDARDS[p["claim_type"]]["rule"], **v},
                  "links": [imp.link("qualifies", claim)]})
        if matches and matches[0]["score"] >= 0.4:
            imp.file({"record_id": cfa_id("match_candidate", key), "kind": "match_candidate",
                      "title": f"Possible duplicate: {p['title']}"[:140], "source_ids": ["cfa-research"],
                      "facets": _facets("duplicate detection"), "epistemic": "analytical_conclusion",
                      "verification": "registered", "provenance": "derived",
                      "payload": {"stage": "duplicate detection", "candidate": claim, "matches": matches, "decision": p["action"]},
                      "links": [imp.link("related_to", claim)]})
        if p["assessment"] == "inaccurate":
            target = p.get("contradicts")
            imp.file({"record_id": cfa_id("contradiction", key), "kind": "contradiction", "title": f"Contradiction: {p['title']}"[:140],
                      "source_ids": ["cfa-research"], "facets": _facets("relationships"), "epistemic": "contradictory_evidence",
                      "verification": "registered", "provenance": "derived",
                      "payload": {"stage": "relationships", "claim": p["text"], "conflicts_with": target, "reason": p["note"]},
                      "links": [imp.link("contradicts", claim)] + ([imp.link("related_to", rid[target])] if target in rid else [])})
        rows.append({"number": p["number"], "title": p["title"], "assessment": p["assessment"], "validation": v["status"],
                     "duplicate_of": matches[0]["id"] if matches and matches[0]["score"] >= 0.4 else None, "action": p["action"]})
    return rows


def run(imp):
    """Build step: process the committed inventory and review through every stage."""
    inventory = json.loads(INVENTORY.read_text())
    review = json.loads(REVIEW.read_text())
    library = json.loads(LIBRARY.read_text())["entries"]
    return {"inventory": process_inventory(imp, inventory), "review": process_review(imp, review, library)}
