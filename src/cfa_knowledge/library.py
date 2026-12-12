"""Office of Library Administration: the tenth permanent institutional responsibility.

Five functional responsibilities (not five services): Chief Librarian, Catalog Librarian, Collections Librarian,
Research Librarian and Independent Library Auditor. Each is a set of capabilities in existing modules plus the
additions here. This module provides:

- FUNCTIONS and capability_matrix(): who is responsible for what, and which capability implements it
  (implemented / partial / external review required);
- build_standards(): the authoritative, machine-readable filing standards for all 15 cabinets, 45 drawers and the
  162 registered record types (plus the 15 legacy proof kinds), written to data/knowledge/library/filing-standards.json;
- inspect(): risk-based inspection of an incoming or modified record before authoritative filing. Official results
  and rankings get rapid deterministic checks; football knowledge and research get deeper checks and are never
  converted into established knowledge automatically;
- the finding lifecycle (Detect -> Investigate -> Classify -> Correct -> Independently verify -> Close -> Learn),
  quarantine through the catalog's existing withdraw/restore control events, and the automatic-correction rule;
- review_package() / validate_review(): an external independent review package and its response validator;
- administration_report(): the compact internal administration report.

The independent audit itself lives in cfa_knowledge.library_audit and deliberately does not reuse this module's or
the filing code's checks. Nothing here publishes anything; production is unaffected.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

from . import library_audit

ROOT = Path(__file__).resolve().parents[2]
LIBRARY = ROOT / "data/knowledge/library"
STANDARDS = LIBRARY / "filing-standards.json"
LEDGER = LIBRARY / "findings.json"
REGISTRY = Path(__file__).with_name("registry.json")

FUNCTIONS = {
    "chief": {"title": "Chief Librarian", "responsibilities": [
        "overall institutional knowledge integrity", "filing standards and classifications",
        "cabinet and drawer organization", "library policies", "audit coordination", "correction oversight",
        "recurring systemic problems"]},
    "catalog": {"title": "Catalog Librarian", "responsibilities": [
        "universal record identities", "master catalog accuracy", "catalog-to-record reconciliation",
        "missing catalog entries", "incorrect catalog references", "duplicate identities",
        "search and retrieval accuracy", "classification consistency"]},
    "collections": {"title": "Collections Librarian", "responsibilities": [
        "correct placement of records", "cabinet and drawer integrity", "missing records", "unnecessary duplication",
        "record version history", "storage integrity", "preservation and recovery",
        "relationships between collections"]},
    "research": {"title": "Research Librarian", "responsibilities": [
        "factual accuracy", "evidence quality", "source reliability", "source permissions", "outdated knowledge",
        "contradictions", "research reproducibility", "fact / observation / interpretation / hypothesis distinctions",
        "football terminology and concepts"]},
    "auditor": {"title": "Independent Library Auditor", "responsibilities": [
        "independent examination of the Records Room", "testing librarian findings", "errors missed by ordinary validation",
        "review of correction decisions", "audit coverage", "whether institutional knowledge can be trusted"]},
}

# Existing capabilities found in the investigation (section 6 of the directive), and what this pass added.
CAPABILITIES = [
    # (capability, existing implementation, status before, status now, functions, note)
    ("Master catalog", "catalog.Catalog (records, versions, facets, edges, aliases, outbox, generations)",
     "implemented", "implemented", ["catalog"], "authoritative directory; one owning cabinet and drawer per type"),
    ("Universal intake", "intake.Intake, importers.populate, learning_cycle.file_cycles, research_intake",
     "implemented", "implemented", ["catalog", "collections"], "all acquisition paths file through Catalog.put"),
    ("Record identities", "identity.cfa_id, Catalog.put (urn:cfa: ids), aliases with conflict refusal",
     "implemented", "implemented", ["catalog"], "duplicate natural keys were not detected before; now audited"),
    ("Classification rules", "registry.json (162 types), Catalog.put cabinet check",
     "partial", "implemented", ["chief", "catalog"],
     "drawer and per-type field rules were implicit; now explicit in filing-standards.json"),
    ("Validation", "Catalog._validate_payload (game, ranking, selection), learning_cycle.check, acquisition.validate",
     "partial", "implemented", ["collections", "research"], "plus risk-based library.inspect before filing"),
    ("Relationship validation", "Catalog.put (version-pinned targets, no self-dependency)",
     "partial", "implemented", ["collections", "auditor"],
     "type compatibility, required relationships, associations and cycles were not checked; now audited"),
    ("Source permission registry", "Catalog sources/grants, public_discovery host register, rights_record",
     "implemented", "implemented", ["research"], "audit now checks restricted-host citations and publication grants"),
    ("Version history", "immutable versions (SQLite triggers), supersedes edges, forecast immutability",
     "implemented", "implemented", ["collections"], "history seal added so silent modification is detectable"),
    ("Correction mechanisms", "new versions with expected_version, correction records, withdraw/restore control events",
     "partial", "implemented", ["chief", "collections"], "finding lifecycle and quarantine now formalized"),
    ("Research validation", "learning_cycle.check, research_cycle registry, validation/null_result records",
     "partial", "partial", ["research"],
     "deterministic rules and lineage are automated; factual and methodological judgment needs external review"),
    ("Backup and restoration", "recovery.backup/restore/export_jsonl, Stage 2 cache backup",
     "implemented", "implemented", ["collections"], "bounded retention and fallback restore added"),
    ("Operational receipts", "run_receipt records, Stage 2 receipts, latency ledger",
     "implemented", "implemented", ["chief", "auditor"], ""),
    ("Protected-change safeguards", "scripts/verify_protected_changes.py and release manifests",
     "implemented", "implemented", ["chief"], ""),
    ("Independent audit", "none (Catalog.verify checks only bytes, pointers, edges and outbox)",
     "missing", "implemented", ["auditor"], "library_audit: separate code path, read-only, standards-driven"),
    ("Semantic review", "none", "missing", "partial", ["research", "auditor"],
     "deterministic semantic rules automated; judgment-based review is a queue plus external review package"),
    ("Finding and remediation ledger", "none", "missing", "implemented", ["chief"], "library.Finding lifecycle"),
]

STAGES = ("detect", "investigate", "classify", "correct", "verify", "close", "learn")
VERIFY_METHODS = {"catalog.verify", "recovery.restore", "resolve.audience", "rebuild.fingerprint", "external_review",
                  "librarian_review", "production.rule", "library_audit.rerun"}
# production.rule: the production pipeline's own function applied to the same repository data (a different code path).
# library_audit.rerun alone is never independent verification of a library_audit detection (same function).


def capability_matrix():
    rows = []
    for name, impl, before, now, functions, note in CAPABILITIES:
        rows.append({"capability": name, "implementation": impl, "status_before": before, "status_now": now,
                     "functions": [FUNCTIONS[f]["title"] for f in functions], "note": note})
    return {"functions": FUNCTIONS, "capabilities": rows}


# ---------------------------------------------------------------------------------------------------- standards
CHECKS = {
    # check: (function, deterministic correction allowed, cadence)
    # Added after the independent audit reconciliation of 2026-12-11 (see RECONCILIATION_RULES).
    "subtype_consistency": ("catalog", True, "intake"), "relation_direction": ("chief", False, "intake"),
    "gap_inventory": ("collections", False, "weekly"), "source_link_validity": ("research", False, "weekly"),
    "snapshot_periods": ("collections", True, "intake"), "research_conclusion_wording": ("research", False, "weekly"),
    "unknown_record_type": ("catalog", True, "intake"), "wrong_cabinet": ("collections", True, "intake"),
    "wrong_drawer": ("collections", True, "intake"), "malformed_identity": ("catalog", False, "intake"),
    "current_pointer_missing": ("collections", True, "daily"), "version_without_catalog_entry": ("catalog", True, "daily"),
    "location_mismatch": ("catalog", True, "daily"), "object_without_catalog_entry": ("catalog", False, "daily"),
    "information_type_facet": ("catalog", True, "daily"), "search_index": ("catalog", True, "daily"),
    "alias_target": ("catalog", False, "daily"), "payload_hash": ("collections", True, "daily"),
    "version_sequence": ("collections", True, "daily"), "history_seal": ("auditor", True, "daily"),
    "required_fields": ("collections", False, "intake"), "content_classification": ("catalog", False, "weekly"),
    "duplicate_identity": ("catalog", False, "weekly"), "person_level_public": ("research", False, "intake"),
    "broken_relationship": ("collections", True, "daily"), "incompatible_relationship": ("collections", False, "weekly"),
    "unreviewed_relationship_pattern": ("chief", False, "weekly"), "dependency_cycle": ("collections", False, "weekly"),
    "missing_required_relationship": ("collections", False, "weekly"),
    "association_consistency": ("collections", False, "weekly"), "source_registered": ("research", False, "intake"),
    "source_permission_expiry": ("research", False, "monthly"), "restricted_host_citation": ("research", False, "intake"),
    "publication_permission": ("research", True, "intake"), "outbox_delivery": ("chief", False, "daily"),
    "outbox_coverage": ("chief", False, "daily"), "operational_receipts": ("chief", False, "daily"),
    "open_conflicts": ("research", False, "weekly"), "sqlite_integrity": ("collections", True, "daily"),
    "football_concept_rules": ("research", False, "weekly"), "superseded_statements": ("research", False, "weekly"),
    "terminology_expansions": ("research", False, "weekly"), "epistemic_consistency": ("research", False, "weekly"),
    "contradiction_register": ("research", False, "weekly"), "program_specific_claims": ("research", False, "weekly"),
    "research_limitations": ("research", False, "monthly"), "unsupported_causal_conclusion": ("research", False, "monthly"),
    "research_epistemic_class": ("research", False, "monthly"), "forecast_chronology": ("auditor", False, "daily"),
    "finding_lineage": ("research", False, "monthly"), "quarantine_register": ("chief", False, "daily"),
}

PREDICATE_RULES = {
    "belongs_to_season": {"targets": ["season"]},
    "member_of": {"sources": ["membership"], "targets": ["organization"]},
    "forecasts": {"sources": ["forecast", "forecast_archive", "conference_projection", "cfp_simulation"],
                  "targets": ["game", "competition", "season", "organization"]},
    "uses_methodology": {"targets": ["model_version", "protocol", "stat_definition"]},
    "documents": {"targets": ["evidence_object", "source"]},
    "fills_slot": {"sources": ["game"], "targets": ["postseason_slot"]},
    "selected_in": {"sources": ["selection"], "targets": ["competition"]},
    "corrects": {"sources": ["correction"]},
    "supersedes": {"same_kind": True},
    "played_by": {"sources": ["game"], "targets": ["organization"]},
    "scheduled_for": {"sources": ["game"]},
    "employed_by": {"targets": ["organization"]},
    "transferred_from": {"targets": ["organization"]},
    "transferred_to": {"targets": ["organization"]},
    "evaluated_against": {"sources": ["study_run", "evaluation", "validation", "accountability_result"]},
    "contradicts": {"sources": ["contradiction", "knowledge_claim", "contested_origin", "finding"]},
}

REQUIRED_RELATIONSHIPS = {
    "game": ["belongs_to_season:season"],
    "forecast": ["forecasts:game", "uses_methodology:model_version"],
    "membership": ["member_of:organization"],
    "concept": ["documents:evidence_object"],
    "season_stat": ["documents:evidence_object"],
    "championship": ["related_to:game"],
}

NATURAL_KEYS = {
    "game": ["provider_game_id"], "organization": ["name", "entity_kind"], "season": ["season"],
    "team_game_stat": ["provider_game_id", "team_id"], "membership": ["team_id", "season"],
    "historical_record": ["team_id", "season"], "recruiting_class_snapshot": ["program_id", "season"],
    "coaching_measure": ["program_id", "season"], "continuity_measure": ["program_id", "season"],
    "development_measure": ["program_id", "season"], "forecast": ["game_id", "model", "issued_at"],
    "concept": ["title"], "championship": ["conference_id", "season"], "venue": ["normalized_name"],
}

# Owner decision 2026-12-11 (shared-title classification): a concept and its in-depth profile may share a title when
# identity is established by universal id, type, classification and relationships rather than by title. The exemption
# is narrow; every condition must hold or the pair is still reported as a duplicate identity.
SHARED_TITLE_EXEMPTIONS = {
    "concept": {
        "decision": "owner, 2026-12-11: linked concept and in-depth profile may share a title",
        "library_key": "id", "profile_field": "deepens", "parent_relationship": "qualifies",
        "parent_classification": "category", "profile_classification": "department", "content_field": "definition",
        "conditions": [
            "distinct authoritative record identities (universal ids) and distinct library keys",
            "exactly one parent concept; every other record names it in 'deepens' and has a 'qualifies' relationship to it",
            "the parent carries a category and each profile a department, all filed in the concept type's cabinet and drawer",
            "distinct informational purposes: the profile deepens the parent and their definitions differ",
            "unambiguous retrieval: no alias or library key resolves to more than one record",
            "genuine duplicate content (identical payload or identical definition) is never exempt"],
    },
}

CONTENT_SIGNATURES = {
    "a game result": {"keys": ["home_id", "away_id", "home_score", "away_score", "completed"], "kinds": ["game"]},
    "a ranking release": {"keys": ["ordered_teams", "expected_size"], "kinds": ["ranking_release"]},
    "a pregame forecast": {"keys": ["home_win_probability", "issued_at", "predicted_winner"], "kinds": ["forecast"]},
    "an official selection": {"keys": ["seeds", "announced_at"], "kinds": ["selection"]},
}

PERSON_LEVEL_KEYS = ["player", "player_name", "athlete", "athlete_id", "player_id", "first_name", "last_name",
                     "hometown", "birth_date", "date_of_birth", "high_school"]

KNOWLEDGE_KINDS = ["concept", "concept_variant", "concept_lineage", "contested_origin", "countermeasure",
                   "eligibility_policy", "era", "historical_event", "innovation_claim", "knowledge_claim",
                   "technique_rubric", "position_dependency", "personnel_package", "scheme_fit_hypothesis",
                   "terminology_alias", "historical_gap"]

# Permanent controls from the independent audit reconciliation (2026-12-11). Each rule is a published standard the
# auditor applies without the filing code; the gap probes describe what holding would contradict each knowledge gap.
RECONCILIATION_RULES = {
    "subtypes": {"technique_rubric": ["position_rubric"]},  # expertise.KINDS files position rubrics as technique rubrics
    "relation_subjects": {"uses": {"not_allowed": ["personnel_package", "terminology_alias", "historical_event", "era",
                                                   "historical_gap", "eligibility_policy"],
                                   "why": "'uses' means 'is built from the target concept': a scheme uses a grouping or "
                                          "term, never the reverse"}},
    "gap_probes": [
        {"gap": "gap/seasons-2014-2015", "absence": r"does not include the 2014 and 2015|are missing",
         "probe": {"type": "facet", "facet": "season", "values": ["2014", "2015"], "kinds": ["game"]},
         "holding": "games filed for 2014 or 2015"},
        {"gap": "gap/coaching-lineages", "absence": r"^no coaching trees|named origin stories wait",
         "probe": {"type": "kinds", "kinds": ["concept_lineage", "contested_origin", "innovation_claim"]},
         "holding": "named lineage, origin or innovation records"},
        {"gap": "gap/team-scheme-labels", "absence": r"files no statement that a named team",
         "probe": {"type": "program_claims"}, "holding": "knowledge statements naming a program and a scheme"},
        {"gap": "gap/film-references", "absence": r"coaching-clinic material is licensed|^no authorized film or coaching-education",
         "probe": {"type": "source_hosts", "hosts": ["afca.com", "usafootball.com"]},
         "holding": "coaching-education articles cited as public references"},
        {"gap": "gap/player-evaluations", "absence": r"no player is graded",
         "probe": {"type": "kinds", "kinds": ["player_evaluation", "player_grade"]}, "holding": "player-level grades"},
    ],
    "malformed_source_urls": [r"^https?://(www\.)?wikipedia\.org/wiki/"],
    "snapshot_fields": {"program_history": {"current": "measurement_periods", "windows": "scope"}},
    "conclusion_overreach": {"kinds": ["finding", "null_result"], "pattern": r"\b(deserves?|proves?|means that)\b",
                             "applies_when": "the study conclusion is not 'supported'"},
}


SEMANTIC_RULES = {
    "knowledge_kinds": KNOWLEDGE_KINDS,
    # Established definitions. A record whose subject matches and whose text asserts a forbidden statement contradicts
    # institutional knowledge. Text is the whole payload, so comparisons ("unlike Cover 3's three deep") can raise a
    # false alert; those are measured and reviewed, never auto-corrected.
    "concept_rules": [
        {"id": "cover-2", "subject": r"\bcover[ -]?(2|two)\b|two-high", "statement": "Cover 2 plays two deep safeties",
         "forbidden": [r"\bcover[ -]?2\b[^.]{0,80}\b(three|3|four|4) deep (defenders|zones|safeties|thirds)\b",
                       r"\bcover[ -]?2\b[^.]{0,60}\b(single[- ]high|one deep safety)\b"]},
        {"id": "cover-3", "subject": r"\bcover[ -]?(3|three)\b", "statement": "Cover 3 divides the deep field into thirds",
         "forbidden": [r"\bcover[ -]?3\b[^.]{0,80}\b(two|2) deep (defenders|zones|safeties|halves)\b",
                       r"\bcover[ -]?3\b[^.]{0,60}\btwo[- ]high\b"]},
        {"id": "cover-1", "subject": r"\bcover[ -]?(1|one)\b", "statement": "Cover 1 is man coverage with one deep safety",
         "forbidden": [r"\bcover[ -]?1\b[^.]{0,80}\b(two|2) deep safeties\b"]},
        {"id": "cover-0", "subject": r"\bcover[ -]?(0|zero)\b", "statement": "Cover 0 has no deep safety",
         "forbidden": [r"\bcover[ -]?0\b[^.]{0,80}\b(one|two|single) deep (safety|safeties|defender)\b"]},
        {"id": "nickel", "subject": r"\bnickel\b", "statement": "nickel uses five defensive backs",
         "forbidden": [r"\bnickel\b[^.]{0,60}\b(four|six|seven|4|6|7) defensive backs\b"]},
        {"id": "dime", "subject": r"\bdime\b", "statement": "dime uses six defensive backs",
         "forbidden": [r"\bdime\b[^.]{0,60}\b(four|five|seven|4|5|7) defensive backs\b"]},
        {"id": "personnel-11", "subject": r"\b11 personnel\b", "statement": "11 personnel is one back, one tight end",
         "forbidden": [r"\b11 personnel\b[^.]{0,60}\b(two|three) (tight ends|running backs)\b"]},
        {"id": "personnel-12", "subject": r"\b12 personnel\b", "statement": "12 personnel is one back, two tight ends",
         "forbidden": [r"\b12 personnel\b[^.]{0,60}\b(one|three) tight ends?\b"]},
        {"id": "front-43", "subject": r"\b4-3\b", "statement": "a 4-3 front has four down linemen",
         "forbidden": [r"\b4-3\b[^.]{0,60}\b(three|five) down linemen\b"]},
        {"id": "front-34", "subject": r"\b3-4\b", "statement": "a 3-4 front has three down linemen",
         "forbidden": [r"\b3-4\b[^.]{0,60}\b(four|two) down linemen\b"]},
        {"id": "field-goal", "subject": r"field goal", "statement": "a field goal is worth three points",
         "forbidden": [r"\bfield goal (is )?worth (one|two|four|six|1|2|4|6) points?\b"]},
        {"id": "two-point", "subject": r"two-point", "statement": "a two-point conversion is worth two points",
         "forbidden": [r"\btwo-point conversion (is )?worth (one|three|1|3) points?\b"]},
    ],
    "superseded": [
        {"id": "cfp-four-team", "statement": "the College Football Playoff has used a 12-team field since 2024",
         "pattern": r"\b(college football playoff|the cfp)\b[^.]{0,40}\b(is|has|uses|features) (a )?four[- ]team\b",
         "unless": r"\b(2014|2023|through|until|before|former|previous|original|expanded|was|were)\b"},
        {"id": "bcs-current", "statement": "the BCS ended after the 2013 season",
         "pattern": r"\bthe bcs (is|determines|selects|decides)\b", "unless": r"\b(19|200|2013|was|former)\b"},
        {"id": "clock-first-down", "statement": "since 2023 the clock stops after a first down only in the final two "
         "minutes of each half", "pattern": r"\bclock stops (after|on) (every|each|all) first downs?\b",
         "unless": r"\b(before 2023|prior to 2023|until 2023|final two minutes|last two minutes)\b"},
    ],
    "terminology": [
        {"acronym": r"\bEPA", "expansion": r"expected points added"},
        {"acronym": r"\bPPA", "expansion": r"predicted points added"},
        {"acronym": r"\bRPO", "expansion": r"run[- ]pass option"},
    ],
    "unverified_status": ["pending_citation", "hypothesis", "unverified"],
    "scheme_terms": r"\b(cover[ -]?[0-4]|air raid|wing-t|triple option|flexbone|pistol|3-3-5|4-2-5|tampa 2|quarters "
                    r"coverage|zone read|veer|run and shoot|wishbone)\b",
    "generic_sources": ["public-web-references", "cfa-editorial"],
    "causal_language": r"\b(causes?|caused|causally|leads? to|led to|results? in|drives?|because of)\b",
    "causal_designs": ["experiment", "randomized", "natural experiment", "causal", "instrument",
                       "difference-in-differences"],
}

RAPID_KINDS = ["game", "ranking_release", "selection", "championship", "membership", "accepted_result"]
VERSIONING = {
    "default": "append-only: every change is a new immutable version filed with expected_version; history is never "
               "overwritten",
    "forecast": "immutable after first filing: a changed forecast is a separately identified record; originals and "
                "accountability records are preserved",
}
CORRECTION = {
    "official": "file a new version from the official source (observed_at later than the current version); "
                "same-time conflicting claims are held for review",
    "knowledge": "file a corrected version plus a correction record that corrects the original; route through "
                 "Research Librarian review; never overwrite",
    "forecast": "never edited: file an accountability or correction record that refers to the original",
    "research": "file a superseding study run or finding (supersedes) with the reason; keep the original",
    "operational": "append a control event; quarantine with withdraw and release with restore",
}


def _correction_class(kind):
    if kind in ("forecast", "forecast_archive", "conference_projection", "cfp_simulation"):
        return "forecast"
    if kind in RAPID_KINDS or kind in ("organization", "season", "competition", "venue"):
        return "official"
    if kind in ("finding", "null_result", "study_run", "evaluation", "validation", "question", "protocol"):
        return "research"
    if kind in KNOWLEDGE_KINDS:
        return "knowledge"
    return "operational" if kind in ("run_receipt", "incident", "control", "access_decision") else "knowledge"


def build_standards(catalog_dir, out=STANDARDS):
    """Write the authoritative filing standards. Implemented types are those present in the given catalog."""
    import sqlite3
    registry = json.loads(REGISTRY.read_text())
    db = Path(catalog_dir) / "catalog.sqlite"
    c = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    kinds = Counter(r[0] for r in c.execute("SELECT kind FROM records"))
    meta = defaultdict(Counter)
    facets = defaultdict(set)
    namespaces = defaultdict(set)
    srcs = defaultdict(set)
    for kind, epi, ver, scope, sources, rid in c.execute(
            "SELECT r.kind, v.epistemic, v.verification, v.scope, v.sources, r.id FROM records r JOIN versions v "
            "ON v.record_id=r.id AND v.version=r.current_version"):
        meta[kind][(epi, ver, scope)] += 1
        srcs[kind].update(json.loads(sources))
        namespaces[kind].add(rid.split(":")[2])
    for kind, facet in c.execute("SELECT DISTINCT r.kind, f.facet FROM facets f JOIN records r ON r.id=f.record_id"):
        facets[kind].add(facet)
    grants = {r[0]: json.loads(r[1]) for r in c.execute("SELECT id, grants FROM sources")}
    triples = sorted({tuple(t) for t in c.execute(
        "SELECT DISTINCT r.kind, e.predicate, t.kind FROM edges e JOIN records r ON r.id=e.record_id "
        "JOIN records t ON t.id=e.target")})
    # Required fields: every key that every current record of an implemented type carries (frozen at this review).
    required = {}
    for kind in kinds:
        common = None
        for (sha,) in c.execute("SELECT v.sha256 FROM records r JOIN versions v ON v.record_id=r.id AND "
                                "v.version=r.current_version WHERE r.kind=?", (kind,)):
            try:
                keys = set(json.loads((Path(catalog_dir) / "objects" / f"{sha}.json").read_text()))
            except (OSError, ValueError, TypeError):
                continue
            common = keys if common is None else common & keys
        required[kind] = sorted(common or [])
    schools = sorted({json.loads((Path(catalog_dir) / "objects" / f"{sha}.json").read_text()).get("name", "")
                      for (sha,) in c.execute("SELECT v.sha256 FROM records r JOIN versions v ON v.record_id=r.id AND "
                                              "v.version=r.current_version WHERE r.kind='organization'")} - {""})
    fbs = []
    for (sha,) in c.execute("SELECT v.sha256 FROM records r JOIN versions v ON v.record_id=r.id AND "
                            "v.version=r.current_version WHERE r.kind='organization'"):
        p = json.loads((Path(catalog_dir) / "objects" / f"{sha}.json").read_text())
        if p.get("conference_2026") and p.get("name"):
            fbs.append(p["name"])
    c.close()
    permitted = []
    for t in triples:
        rule = PREDICATE_RULES.get(t[1], {})
        if ("targets" in rule and t[2] not in rule["targets"]) or ("sources" in rule and t[0] not in rule["sources"]) \
                or (rule.get("same_kind") and t[0] != t[2]):
            continue  # an incompatible pattern is reported by the audit, never permitted by the baseline
        permitted.append(list(t))
    hosts = {}
    register = ROOT / "data/knowledge/public/discovery-sources.json"
    if register.exists():
        for h in json.loads(register.read_text())["hosts"]:
            if h.get("status") == "excluded":
                hosts[h["host"].lower()] = "excluded"
            elif h.get("verification") == "pending":
                hosts[h["host"].lower()] = "pending terms verification"
    types = {}
    for kind, spec in sorted(registry["types"].items()):
        implemented = kind in kinds
        publishable = sorted(s for s in srcs.get(kind, ()) if "publish" in grants.get(s, {}).get("facts", []))
        epi = meta[kind].most_common(1)[0][0] if meta.get(kind) else None
        types[kind] = {
            "cabinet": spec["cabinet"], "cabinet_name": registry["cabinets"][spec["cabinet"]], "drawer": spec["drawer"],
            "status": "implemented" if implemented else "planned",
            "registered": "legacy_proof_kind" not in spec, "records": kinds.get(kind, 0),
            "required_fields": required.get(kind, []) if implemented else [],
            "identity": {"pattern": "urn:cfa:<namespace>:<stable key>",
                         "namespaces": sorted(namespaces.get(kind, ())) or [kind]},
            "authoritative_classification": f"{spec['cabinet']}/{spec['drawer']}",
            "secondary_classifications": sorted(facets.get(kind, ())) or ["subject", "source", "information_type"],
            "relationships": sorted({f"{p}->{t}" for s, p, t in permitted if s == kind}),
            "required_relationships": REQUIRED_RELATIONSHIPS.get(kind, []),
            "sources": {"observed": sorted(srcs.get(kind, ())), "rule": "at least one registered source with a store "
                        "grant; every cited URL host must be approved in the host register"},
            "information_class": {"observed": list(epi) if epi else None,
                                  "rule": "forecasts are predictions; findings are conclusions or hypotheses, never facts"
                                  if kind in ("forecast", "finding", "null_result") else "explicit class required"},
            "validation": ["registry cabinet and drawer", "required fields", "identity pattern", "relationship rules"]
            + (["deterministic payload rules (scores, whole releases, complete seeds)"] if kind in RAPID_KINDS else [])
            + (["semantic rules", "evidence quality", "contradiction check"] if kind in KNOWLEDGE_KINDS else []),
            "visibility": "public" if publishable else ("internal" if implemented else "per source grants"),
            "correction": CORRECTION[_correction_class(kind)],
            "versioning": VERSIONING["forecast" if _correction_class(kind) == "forecast" else "default"],
            "retention": "permanent in the catalog (immutable versions); raw restricted source material is kept only in "
                         "the private snapshot store",
            "inspection_tier": "rapid" if kind in RAPID_KINDS else "deep" if kind in KNOWLEDGE_KINDS + [
                "finding", "null_result", "study_run"] else "standard",
        }
    standards = {
        "schema": "cfa-filing-standards/1", "authority": "Chief Librarian (Library Administration)",
        "derived_from_catalog": {"records": sum(kinds.values()), "types_present": len(kinds)},
        "cabinets": registry["cabinets"], "drawers": registry["drawers"],
        "totals": {"cabinets": len(registry["cabinets"]), "drawers": sum(len(v) for v in registry["drawers"].values()),
                   "registered_types": sum(1 for t in types.values() if t["registered"]),
                   "legacy_proof_kinds": sum(1 for t in types.values() if not t["registered"]),
                   "implemented": sum(1 for t in types.values() if t["status"] == "implemented"),
                   "planned": sum(1 for t in types.values() if t["status"] == "planned")},
        "principles": [
            "the master catalog is the authoritative directory; every record has exactly one owning cabinet and drawer",
            "secondary classifications are facets: a record is discoverable many ways without a second authoritative copy",
            "uncertain information is never converted into established knowledge automatically",
            "history is never overwritten; corrections are new versions or correction records",
            "official results and rankings get rapid deterministic inspection; knowledge and research get deeper review"],
        "types": types,
        "checks": {k: {"function": f, "deterministic": d, "cadence": cad} for k, (f, d, cad) in CHECKS.items()},
        "required_fields": {k: v for k, v in required.items() if v},
        "natural_keys": NATURAL_KEYS, "shared_title_exemptions": SHARED_TITLE_EXEMPTIONS,
        "content_signatures": CONTENT_SIGNATURES, "person_level_keys": PERSON_LEVEL_KEYS,
        "predicate_rules": PREDICATE_RULES, "permitted_relationships": permitted,
        "required_relationships": REQUIRED_RELATIONSHIPS,
        "alias_kinds": {"cfbd-game": ["game"], "school-calendar": ["game"], "cfbd-team-name": ["organization"],
                        "cfbd-conference-name": ["organization"], "archive-alias": ["organization"],
                        "display-alias": ["organization"]},
        "restricted_hosts": hosts, "visibility_markers": {"field": "visibility", "public_values": ["public"]},
        "semantic_rules": SEMANTIC_RULES, "school_names": sorted(set(fbs)), "rapid_kinds": RAPID_KINDS,
        "reconciliation_rules": RECONCILIATION_RULES,
    }
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(json.dumps(standards, indent=1, sort_keys=True) + "\n")
    return standards


# ---------------------------------------------------------------------------------------------------- inspection
def inspect(candidate, catalog=None, standards=None):
    """Inspect one incoming or modified record before authoritative filing.

    Returns {"decision": accept | accept_provisional | review | reject, "tier", "checks", "queue", "seconds"}.
    Rapid tier (official results, rankings, selections, memberships): deterministic checks only, no research delay.
    Deep tier (football knowledge, research): structural checks plus semantic rules, evidence quality and
    contradiction checks; a passing record is accepted only as provisional and queued for librarian review.
    """
    t0 = time.perf_counter()
    std = standards or library_audit.load_standards()
    kind = candidate.get("kind")
    spec = std["types"].get(kind)
    tier = "rapid" if kind in std["rapid_kinds"] else "deep" if spec and spec["inspection_tier"] == "deep" else "standard"
    fails, questions = [], []
    rid = candidate.get("record_id", "")
    payload = candidate.get("payload") if isinstance(candidate.get("payload"), dict) else None
    if not spec:
        fails.append("unknown record type")
    else:
        if candidate.get("cabinet") != spec["cabinet"]:
            fails.append(f"classification: {kind} belongs in {spec['authoritative_classification']}")
        if spec["status"] == "planned":
            questions.append("planned record type with no filing history: Chief Librarian review")
    if not library_audit.ID_PATTERN.match(rid or ""):
        fails.append("identity: stable urn:cfa: identifier required")
    if payload is None:
        fails.append("payload must be an object")
    elif spec:
        missing = [f for f in std["required_fields"].get(kind, []) if f not in payload]
        if missing:
            fails.append(f"required fields missing: {missing}")
        person = set(std["person_level_keys"]) & set(library_audit._keys(payload))
        if person:
            fails.append(f"person-level fields are not permitted: {sorted(person)}")
    if not candidate.get("source_ids"):
        fails.append("at least one registered source required")
    text = library_audit._text(payload or {})
    for host in set(library_audit.URL.findall(text)):
        status = std["restricted_hosts"].get(host.lower()) or std["restricted_hosts"].get(host.lower().removeprefix("www."))
        if status:
            fails.append(f"source permission: {host} is {status}")
    observed = candidate.get("observed_at")
    if observed and str(observed).replace("Z", "+00:00") > datetime.now(timezone.utc).isoformat():
        fails.append("chronology: observation is in the future")
    if catalog is not None and not fails:
        fails += _inspect_against_catalog(candidate, catalog, std, questions)
    if tier == "deep" and payload is not None and not fails:
        sem = std["semantic_rules"]
        title = str(payload.get("title") or candidate.get("title") or "").lower()
        for rule in sem["concept_rules"]:
            if re.search(rule["subject"], title) and any(re.search(f, text) for f in rule["forbidden"]):
                questions.append(f"semantic: contradicts '{rule['statement']}'")
        for rule in sem["superseded"]:
            if re.search(rule["pattern"], text) and not re.search(rule["unless"], text):
                questions.append(f"outdated: {rule['statement']}")
        if kind in ("finding", "null_result"):
            if not payload.get("limitations"):
                questions.append("research: limitations required")
            if re.search(sem["causal_language"], library_audit._text(payload.get("conclusion", ""))) and \
                    not any(d in str(payload.get("evidence_level", "")).lower() for d in sem["causal_designs"]):
                questions.append("research: causal conclusion without a causal design")
        if not library_audit.URL.search(text) and not candidate.get("links"):
            questions.append("evidence: no citation or supporting record")
    if fails:
        decision = "reject"
    elif questions:
        decision = "review"
    elif tier == "deep":
        decision = "accept_provisional"
    else:
        decision = "accept"
    queue = None
    if decision in ("review", "accept_provisional"):
        queue = "research" if tier == "deep" else "catalog"
    elif decision == "reject":
        queue = "collections"
    return {"record_id": rid, "kind": kind, "tier": tier, "decision": decision, "failures": fails,
            "questions": questions, "queue": queue, "seconds": round(time.perf_counter() - t0, 6)}


def _inspect_against_catalog(candidate, catalog, std, questions):
    fails = []
    with catalog.connect() as c:
        for sid in candidate.get("source_ids", []):
            s = c.execute("SELECT grants, revoked FROM sources WHERE id=?", (sid,)).fetchone()
            if not s or s["revoked"]:
                fails.append(f"source permission: {sid} is not a registered, active source")
            elif "store" not in json.loads(s["grants"]).get(candidate.get("scope", "facts"), []):
                fails.append(f"source permission: {sid} has no store grant")
        for link in candidate.get("links", []):
            tgt = c.execute("SELECT r.kind FROM records r JOIN versions v ON v.record_id=r.id WHERE r.id=? AND v.version=?",
                            (link.get("target"), link.get("version"))).fetchone()
            if not tgt:
                fails.append(f"relationship: {link.get('target')} v{link.get('version')} does not exist")
                continue
            rule = std["predicate_rules"].get(link.get("predicate"), {})
            if ("targets" in rule and tgt[0] not in rule["targets"]) or \
                    ("sources" in rule and candidate["kind"] not in rule["sources"]):
                fails.append(f"relationship: {candidate['kind']} -{link.get('predicate')}-> {tgt[0]} is not permitted")
        old = c.execute("SELECT r.kind, v.sha256, v.observed_at FROM records r JOIN versions v ON v.record_id=r.id AND "
                        "v.version=r.current_version WHERE r.id=?", (candidate["record_id"],)).fetchone()
        if old:
            if old["observed_at"] and candidate.get("observed_at") and \
                    str(candidate["observed_at"]).replace("Z", "+00:00") < old["observed_at"]:
                fails.append("chronology: older than the current version")
            raw = (catalog.objects / f"{old['sha256']}.json").read_bytes()
            prior = json.loads(raw)
            if candidate["kind"] == "game" and prior.get("completed") and candidate["payload"].get("completed") and \
                    (prior.get("home_score"), prior.get("away_score")) != (candidate["payload"].get("home_score"),
                                                                          candidate["payload"].get("away_score")):
                questions.append("conflict: a different final score is already filed")
        keys = std["natural_keys"].get(candidate["kind"])
        if keys and all(k in candidate["payload"] for k in keys) and not old:
            for (sha, other) in c.execute("SELECT v.sha256, r.id FROM records r JOIN versions v ON v.record_id=r.id AND "
                                          "v.version=r.current_version WHERE r.kind=?", (candidate["kind"],)):
                p = json.loads((catalog.objects / f"{sha}.json").read_bytes())
                if all(library_audit._norm(p.get(k)) == library_audit._norm(candidate["payload"][k]) for k in keys):
                    questions.append(f"duplicate: natural key already held by {other}")
                    break
    return fails


# ---------------------------------------------------------------------------------------------------- findings
def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def finding_id(f):
    key = json.dumps([f["category"], f["check"], f["summary"].split(" ", 1)[-1], sorted(f["records"])], sort_keys=True)
    return "LAF-" + hashlib.sha256(key.encode()).hexdigest()[:10]


def open_findings(audit_result, method="library_audit", detected_at=None):
    """Turn audit observations into ledger findings at the Detect stage (info observations are recorded, not opened)."""
    out = []
    for f in audit_result["findings"]:
        entry = {"id": finding_id(f), "affected_records": f["records"], "affected_count": f["count"],
                 "category": f["category"], "check": f["check"], "detection_method": method,
                 "detected_at": detected_at or _now(), "severity": f["severity"], "summary": f["summary"],
                 "evidence": f.get("evidence", {}), "responsible_function": FUNCTIONS[f["function"]]["title"],
                 "root_cause": None, "proposed_correction": f.get("proposed_correction"),
                 "deterministic": f.get("deterministic", False), "correction_history": [], "verification": None,
                 "status": "detect" if f["severity"] != "info" else "close", "prevention": None,
                 "history": [{"stage": "detect", "at": detected_at or _now(), "by": "Independent Library Auditor"}]}
        if f["severity"] == "info":
            entry["history"].append({"stage": "close", "at": entry["detected_at"], "by": "Chief Librarian",
                                     "note": "recorded condition, no correction required"})
        out.append(entry)
    return out


def advance(finding, stage, by, **data):
    """Move a finding to the next lifecycle stage, enforcing the rules of the permanent correction lifecycle."""
    if stage not in STAGES:
        raise ValueError(f"unknown stage {stage}")
    order = STAGES.index
    if order(stage) != order(finding["status"]) + 1:
        raise ValueError(f"{finding['id']}: cannot move from {finding['status']} to {stage}")
    if stage == "investigate" and not data.get("note"):
        raise ValueError("investigation needs a note")
    if stage == "classify":
        if not data.get("root_cause"):
            raise ValueError("classification needs a root cause")
        finding["root_cause"] = data["root_cause"]
    if stage == "correct":
        action = data.get("action")
        if not action:
            raise ValueError("a correction action is required")
        if data.get("automatic"):
            if not (finding["deterministic"] and data.get("reversible") and data.get("authorized")):
                raise ValueError("automatic correction only when deterministic, authorized, reversible and verifiable")
        elif finding["category"] in ("knowledge", "research") and not data.get("reviewed_by"):
            raise ValueError("a factual, semantic or methodological correction needs a named review")
        if data.get("overwrites_history"):
            raise ValueError("history is never overwritten")
        finding["correction_history"].append({"at": _now(), "by": by, **data})
    if stage == "verify":
        method = data.get("method")
        if method not in VERIFY_METHODS:
            raise ValueError(f"unknown verification method {method}")
        if method == "library_audit.rerun" and finding["detection_method"] == "library_audit":
            raise ValueError("re-running the detecting audit is not independent verification")
        if data.get("passed") is not True:
            raise ValueError("verification did not pass; return to correction")
        correctors = {str(c.get(k) or "").strip().lower() for c in finding.get("correction_history", [])
                      for k in ("by", "reviewed_by")} - {""}
        if str(by).strip().lower() in correctors or any(str(by).strip().lower() in c for c in correctors):
            raise ValueError("the correcting librarian cannot verify its own correction")
        finding["verification"] = {"method": method, "at": _now(), "by": by, "evidence": data.get("evidence")}
    if stage == "close" and not finding.get("verification"):
        raise ValueError("a finding closes only after independent verification")
    if stage == "learn":
        if not data.get("prevention"):
            raise ValueError("learning needs a prevention recommendation")
        finding["prevention"] = data["prevention"]
    finding["status"] = stage
    finding["history"].append({"stage": stage, "at": _now(), "by": by, **{k: v for k, v in data.items()
                                                                           if k in ("note", "method", "action")}})
    return finding


def quarantine(catalog, record_id, finding):
    """Remove a questionable record from public retrieval without destroying its history (reversible)."""
    catalog.withdraw(record_id, f"quarantine: {finding['id']} {finding['check']}")
    return {"record_id": record_id, "quarantined": True}


QUARANTINE = LIBRARY / "quarantine.json"


def apply_quarantine(catalog, path=QUARANTINE):
    """Re-apply the persisted quarantine decisions to a (re)built catalog. Unknown records are reported, not invented."""
    if not Path(path).exists():
        return {"applied": 0, "missing": []}
    decisions = json.loads(Path(path).read_text())["records"]
    applied, missing = 0, []
    with catalog.connect() as c:
        present = {r[0] for r in c.execute("SELECT id FROM records")}
    for d in decisions:
        if d.get("status") != "quarantined":
            continue
        if d["record_id"] not in present:
            missing.append(d["record_id"])
            continue
        catalog.withdraw(d["record_id"], f"quarantine: {d['finding']}: {d['reason']}")
        applied += 1
    return {"applied": applied, "missing": missing}


def release(catalog, record_id, finding, reason):
    catalog.record_control(record_id, "restore", f"release from quarantine: {finding['id']}: {reason}")
    return {"record_id": record_id, "quarantined": False}


# ---------------------------------------------------------------------------------------------------- external review
def review_package(catalog_dir, audit_result, out_path, size=60, seed=20261211, standards=None):
    """A stratified, risk-weighted sample for external independent reviewers (ChatGPT Work, Grok, others).

    Only records whose sources carry a publish grant are included, so nothing restricted leaves the institution.
    Half the sample comes from records the audit flagged for semantic review, half stratified across populated drawers.
    """
    import sqlite3
    std = standards or library_audit.load_standards()
    rng = random.Random(seed)
    db = Path(catalog_dir) / "catalog.sqlite"
    c = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    grants = {r[0]: json.loads(r[1]) for r in c.execute("SELECT id, grants FROM sources")}
    rows = c.execute("SELECT r.id, r.kind, r.cabinet, r.drawer, v.title, v.sha256, v.sources, v.epistemic, "
                     "v.verification FROM records r JOIN versions v ON v.record_id=r.id AND v.version=r.current_version").fetchall()
    c.close()
    public = [r for r in rows if all("publish" in grants.get(s, {}).get("facts", []) for s in json.loads(r[6]))]
    flagged = {rid for f in audit_result["findings"] if f["category"] in ("knowledge", "research")
               and f["severity"] in ("high", "medium") for rid in f["records"]}
    risky = [r for r in public if r[0] in flagged]
    by_drawer = defaultdict(list)
    for r in public:
        if r[1] in KNOWLEDGE_KINDS + ["finding", "null_result", "program_history", "stat_definition", "historical_event"]:
            by_drawer[(r[2], r[3])].append(r)
    picks = rng.sample(risky, min(len(risky), size // 2))
    strata = sorted(by_drawer)
    while len(picks) < size and strata:
        for s in list(strata):
            pool = [r for r in by_drawer[s] if r not in picks]
            if not pool:
                strata.remove(s)
                continue
            picks.append(rng.choice(pool))
            if len(picks) >= size:
                break
    items = []
    for r in picks:
        payload = json.loads((Path(catalog_dir) / "objects" / f"{r[5]}.json").read_text())
        items.append({"record_id": r[0], "type": r[1], "classification": f"{r[2]}/{r[3]}", "title": r[4],
                      "information_class": r[7], "verification": r[8], "flagged_by_audit": r[0] in flagged,
                      "payload": payload})
    package = {
        "schema": "cfa-independent-review-package/1", "created_at": _now(), "seed": seed, "items": items,
        "instructions": [
            "Judge each record on its own evidence; do not consult another reviewer's verdict first.",
            "For each item answer: is the content factually correct; is it filed under the right classification; are "
            "its relationships meaningful; does its summary represent its evidence; is the terminology correct; are "
            "its conclusions qualified appropriately.",
            "Cite permitted public sources only (see docs/knowledge/RESEARCH-CONTRIBUTOR-INTAKE.md). Do not use "
            "excluded hosts or hosts whose terms are pending.",
            "Use 'uncertain' when you cannot verify; unknown information must remain unknown."],
        "response_template": {"reviewer": "<name of the AI system or person>", "package_seed": seed,
                              "independently_written": True, "verdicts": [
                                  {"record_id": "<id>", "factual": "correct | incorrect | uncertain",
                                   "classification": "correct | incorrect | uncertain",
                                   "relationships": "meaningful | questionable | uncertain",
                                   "qualification": "appropriate | overstated | uncertain",
                                   "notes": "<what is wrong and why>", "sources": ["https://..."]}]},
        "denominator_note": "agreement rates are computed only over items with a non-uncertain verdict"}
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    Path(out_path).write_text(json.dumps(package, indent=1, sort_keys=True) + "\n")
    return package


def validate_review(response, package, standards=None):
    """Check an external review response. Returns problems; an empty list means it may be filed for librarian review."""
    std = standards or library_audit.load_standards()
    problems = []
    if response.get("package_seed") != package.get("seed", package.get("package_seed")):
        problems.append("response does not answer this package")
    if package.get("package_id") and response.get("package_id") != package["package_id"]:
        problems.append("response names a different package_id")
    if response.get("independently_written") is not True:
        problems.append("the reviewer must state the review was written independently")
    if not response.get("reviewer"):
        problems.append("reviewer is required")
    ids = {i["record_id"] for i in package["items"]}
    allowed = {"factual": {"correct", "incorrect", "uncertain"}, "classification": {"correct", "incorrect", "uncertain"},
               "relationships": {"meaningful", "questionable", "uncertain"},
               "qualification": {"appropriate", "overstated", "uncertain"}}
    if package.get("dimensions"):  # a blinded package states its own six dimensions
        allowed = {k: set(v) for k, v in package["dimensions"].items()}
        missing = ids - {v.get("record_id") for v in response.get("verdicts", [])}
        if missing:
            problems.append(f"{len(missing)} record(s) have no verdict; answer every item (use uncertain when unverified)")
    positive = {"correct", "adequate", "meaningful", "appropriate", "uncertain"}
    for v in response.get("verdicts", []):
        if v.get("record_id") not in ids:
            problems.append(f"{v.get('record_id')}: not in the package")
        for field, values in allowed.items():
            if v.get(field) not in values:
                problems.append(f"{v.get('record_id')}: {field} must be one of {sorted(values)}")
        if any(v.get(f) not in positive for f in allowed) and not v.get("notes"):
            problems.append(f"{v.get('record_id')}: a negative verdict needs notes")
        for url in v.get("sources", []):
            host = (library_audit.URL.findall(url) or [""])[0].lower()
            if not url.startswith("https://"):
                problems.append(f"{v.get('record_id')}: sources must be https URLs")
            elif std["restricted_hosts"].get(host) or std["restricted_hosts"].get(host.removeprefix("www.")):
                problems.append(f"{v.get('record_id')}: {host} may not be cited")
    return problems


def agreement(responses, package):
    """Per-reviewer and cross-reviewer agreement over decided items only. Agreement is reported, never treated as proof."""
    decided = defaultdict(dict)
    for r in responses:
        for v in r["verdicts"]:
            if v["factual"] != "uncertain":
                decided[v["record_id"]][r["reviewer"]] = v["factual"]
    both = {rid: d for rid, d in decided.items() if len(d) > 1}
    agree = sum(1 for d in both.values() if len(set(d.values())) == 1)
    return {"items": len(package["items"]), "decided_by_any": len(decided), "decided_by_several": len(both),
            "cross_reviewer_agreement": None if not both else round(agree / len(both), 3),
            "note": "agreement between AI reviewers is not evidence of correctness; disagreements go to librarian review"}


# ---------------------------------------------------------------------------------------------------- reporting
def administration_report(audit_result, ledger, extras=None):
    """The compact internal administration report (not a fan-facing destination)."""
    open_ = [f for f in ledger if f["status"] not in ("close", "learn")]
    closed = [f for f in ledger if f["status"] in ("close", "learn")]
    by = lambda key, items: dict(Counter(f[key] for f in items))  # noqa: E731
    systemic = Counter(f["check"] for f in ledger if f["severity"] != "info")
    cov = audit_result["coverage"]
    rep = {
        "schema": "cfa-library-administration-report/1", "generated_at": _now(),
        "totals": {"records": audit_result["counts"]["records"], "versions": audit_result["counts"]["versions"],
                   "relationships": audit_result["counts"]["relationships"]},
        "inspected": {"records_structurally_checked": cov["records_structurally_checked"],
                      "payloads_rehashed": cov["payloads_rehashed"],
                      "records_semantically_checked_by_rules": cov["records_semantically_checked"],
                      "records_independently_examined_for_facts": (extras or {}).get("factually_examined", 0)},
        "coverage": {"cabinets": len(cov["by_cabinet"]), "drawers": len(cov["by_drawer"]), "checks_run": len(cov["checks"]),
                     "by_cabinet": cov["by_cabinet"]},
        "findings": {"total": len(ledger), "by_severity": by("severity", ledger), "by_category": by("category", ledger),
                     "unresolved": len(open_), "unresolved_by_severity": by("severity", open_)},
        "quarantined": (extras or {}).get("quarantined", []),
        "corrections_completed": sum(1 for f in ledger if f["correction_history"]),
        "independently_verified": sum(1 for f in closed if f.get("verification")),
        "source_permission_concerns": [f["id"] for f in ledger if f["category"] == "source" and f["severity"] != "info"],
        "recurring_systemic_problems": [k for k, n in systemic.items() if n > 1],
        "audit_seconds": cov.get("seconds"), "audit_timings": cov.get("timings"),
        "next_responsibilities": (extras or {}).get("next", []),
        "drill_down": [{"id": f["id"], "severity": f["severity"], "check": f["check"], "status": f["status"],
                        "summary": f["summary"]} for f in ledger],
        "accuracy_statement": "No factual or classification accuracy percentage is reported: structural checks cover "
                              "every record, but factual content was examined only for the sample stated above.",
    }
    return rep


def main(argv=None):
    ap = argparse.ArgumentParser(prog="cfa_knowledge.library")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("standards")
    s.add_argument("--catalog", required=True)
    a = sub.add_parser("audit")
    a.add_argument("--catalog", required=True)
    a.add_argument("--to", required=True)
    a.add_argument("--generation")
    a.add_argument("--seal-in")
    a.add_argument("--seal-out")
    a.add_argument("--structural-only", action="store_true")
    p = sub.add_parser("package")
    p.add_argument("--catalog", required=True)
    p.add_argument("--audit", required=True)
    p.add_argument("--to", required=True)
    v = sub.add_parser("validate-review")
    v.add_argument("--package", required=True)
    v.add_argument("--response", required=True, nargs="+")
    sub.add_parser("matrix")
    args = ap.parse_args(argv)
    if args.cmd == "standards":
        std = build_standards(args.catalog)
        print(json.dumps(std["totals"]))
    elif args.cmd == "audit":
        seal_in = json.loads(Path(args.seal_in).read_text()) if args.seal_in and Path(args.seal_in).exists() else None
        res = library_audit.audit(args.catalog, generation_dir=args.generation, history_seal=seal_in,
                                  semantic=not args.structural_only)
        Path(args.to).parent.mkdir(parents=True, exist_ok=True)
        Path(args.to).write_text(json.dumps(res, indent=1, sort_keys=True) + "\n")
        if args.seal_out:
            Path(args.seal_out).write_text(json.dumps(library_audit.seal(args.catalog)))
        print(json.dumps(res["summary"]))
        return 1 if res["summary"]["by_severity"].get("critical") else 0
    elif args.cmd == "package":
        pkg = review_package(args.catalog, json.loads(Path(args.audit).read_text()), args.to)
        print(json.dumps({"items": len(pkg["items"])}))
    elif args.cmd == "validate-review":
        package = json.loads(Path(args.package).read_text())
        responses = [json.loads(Path(r).read_text()) for r in args.response]
        problems = {r: validate_review(doc, package) for r, doc in zip(args.response, responses)}
        ok = [doc for doc, p in zip(responses, problems.values()) if not p]
        print(json.dumps({"problems": problems, "agreement": agreement(ok, package) if ok else None}, indent=1))
        return 1 if any(problems.values()) else 0
    elif args.cmd == "matrix":
        print(json.dumps(capability_matrix(), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
