"""Knowledge acquisition process: the stage rules (fast, pure) and the committed inventory/review data."""
from __future__ import annotations

import json

from cfa_knowledge.acquisition import (INVENTORY, LIBRARY, REVIEW, STANDARDS, assess_credibility, determine_permission,
                                      duplicates, examine, extract, reevaluation_due, validate)
from cfa_knowledge.priority_studies import fit_ratings

BLOCKED = [{"at": "2026-12-08", "outcome": "blocked", "evidence": "host outside network policy"}]


def test_open_access_and_claims_are_never_permission():
    base = {"title": "T", "creator": "C", "date": "1955", "edition": "1", "locator": "https://x"}
    assert determine_permission({**base, "claimed_rights": "Open access, no known copyright restrictions"})["status"] == "open_access_terms_unverified"
    assert determine_permission({**base, "claimed_rights": "Public domain", "checks": BLOCKED})["status"] == "unverified_access_blocked"
    assert determine_permission({**base, "claimed_rights": "Public domain"})["status"] == "public_domain_claimed_unverified"
    for status in ("open_access_terms_unverified", "unverified_access_blocked", "public_domain_claimed_unverified"):
        perm = determine_permission({**base, "claimed_rights": {"open_access_terms_unverified": "open access",
                                                                 "unverified_access_blocked": "Public domain",
                                                                 "public_domain_claimed_unverified": "Public domain"}[status],
                                     "checks": BLOCKED if status == "unverified_access_blocked" else []})
        assert not perm["may_cite_facts"] and not perm["may_extract_text"]
    # Public domain only from a year read on the item itself, for a US publication through 1930.
    read = [{"at": "2026-12-08", "outcome": "read", "verified_year": 1912}]
    assert determine_permission({**base, "checks": read, "us_publication": True})["status"] == "public_domain_verified"
    assert determine_permission({**base, "checks": [{**read[0], "verified_year": 1955}], "us_publication": True})["status"] != "public_domain_verified"
    assert determine_permission({**base, "checks": [{"at": "x", "outcome": "read", "lending_only": True}]})["status"] == "restricted_do_not_acquire"
    assert determine_permission({**base, "locator": "", "claimed_rights": "Public domain"})["status"] == "unidentified"


def test_extraction_needs_a_passage_and_respects_quote_limits():
    cite = determine_permission({"title": "T", "creator": "C", "date": "1994", "edition": "1", "locator": "x",
                                 "claimed_rights": "Copyrighted; citation only"})
    assert cite["status"] == "citation_only"
    assert not extract({"passage": {}}, cite)["extracted"]
    assert extract({"passage": {"page": "12", "quote": "short factual quote"}}, cite)["extracted"]
    assert not extract({"passage": {"page": "12", "quote": "word " * 51}}, cite)["extracted"]


def test_graduated_validation():
    src = lambda g, **k: {"independence_group": g, "passage_located": True, **k}
    assert validate({"claim_type": "basic_definition"})["status"] == "verified"  # no expert needed
    assert validate({"claim_type": "historical_fact", "sources": [src("a", primary=True)]})["status"] == "verified"
    assert validate({"claim_type": "historical_fact", "sources": [src("a"), src("b")]})["status"] == "verified"
    assert validate({"claim_type": "historical_fact", "sources": [src("a")], "evidence_required": True})["status"] == "candidate"
    # Agreement between AI systems is not independent evidence.
    assert validate({"claim_type": "historical_fact", "sources": [src("ai-generated"), src("ai-generated", primary=True)],
                     "evidence_required": True})["status"] == "candidate"
    for kind in ("technique_evaluation", "player_evaluation", "team_specific_observation", "tactical_relationship"):
        assert STANDARDS[kind]["human_expert"] and validate({"claim_type": kind, "sources": [src("a", primary=True)]})["status"] == "candidate"
    assert validate({"claim_type": "statistical_tendency"})["status"] == "insufficient"
    assert validate({"claim_type": "statistical_tendency", "study_record": "urn:cfa:finding:x"})["status"] == "verified"


def test_credibility_examination_and_reevaluation():
    good = {"origin": "primary_official", "creator": "NCAA", "date": "1912", "edition": "1912",
            "corroboration": [{"independence_group": "a"}, {"independence_group": "ai-generated"}]}
    assert assess_credibility(good)["tier"] == "A"
    assert assess_credibility({**good, "grouped": True})["tier"] in ("C", "B") and assess_credibility({**good, "grouped": True})["score"] <= 3
    assert examine({"title": "x", "creator": "y", "date": "unknown", "edition": "e", "locator": ""})["missing"] == ["date", "locator"]
    assert reevaluation_due("rights_record", "2026-12-08", "unverified_access_blocked") == "2027-01-07"
    assert reevaluation_due("rights_record", "2026-12-08", "permitted_by_terms") == "2027-06-06"


def test_duplicates_find_library_entries_and_distinguish_years():
    library = json.loads(LIBRARY.read_text())["entries"]
    hit = duplicates("Two-point conversion (1958) The two-point conversion was added in 1958.", library, 1958)
    assert hit[0]["id"] == "event/1958-two-point-conversion"
    assert not duplicates("Facemasks (1951) Facemasks were introduced in 1951.", library, 1951)


def test_committed_inventory_and_review_are_individual_and_honest():
    inv, review = json.loads(INVENTORY.read_text()), json.loads(REVIEW.read_text())
    assert len(inv["items"]) == 28 and len({i["key"] for i in inv["items"]}) == 28
    perms = {i["key"]: determine_permission(i)["status"] for i in inv["items"]}
    assert perms["cfbd-api"] == "permitted_by_terms"
    assert sum(1 for s in perms.values() if s in ("public_domain_verified", "permitted_by_terms")) == 1  # nothing else verified
    assert perms["green-1955-chronology"] != "public_domain_verified"
    assert {p["assessment"] for p in review["proposals"] if p["number"] in ("2", "3", "17")} == {"inaccurate"}
    library = {e["id"] for e in json.loads(LIBRARY.read_text())["entries"]}
    for p in review["proposals"]:
        if p.get("contradicts"):
            assert p["contradicts"] in library


def test_research_ratings_recover_a_known_home_term():
    teams = [f"t{i}" for i in range(8)]
    strength = {t: 3 * i for i, t in enumerate(teams)}
    games = [{"home": a, "away": b, "neutral": False, "margin": strength[a] - strength[b] + 3}
             for a in teams for b in teams if a != b]
    ratings, h = fit_ratings(games)
    assert abs(h - 3) < 0.05
    assert sorted(teams, key=ratings.get) == teams
