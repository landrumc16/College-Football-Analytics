"""Extend ChatGPT Work's 104-requirement continuation matrix with this foundation's status and evidence.

Input (preserved original): handoff/chatgpt-work/hosted-validation-rc/foundation-poc/continuation/Requirements-Continuation.csv
Output: docs/knowledge/requirements-traceability.csv (same rows and columns, plus Foundation Status / Evidence / Remaining).
Status is assigned per infrastructure family, the grouping the original matrix uses; nothing is marked accepted.
"""
import csv
import json
from collections import Counter
from pathlib import Path

SRC = Path("handoff/chatgpt-work/hosted-validation-rc/foundation-poc/continuation/Requirements-Continuation.csv")
OUT = Path("docs/knowledge/requirements-traceability.csv")

FAMILY = {
    "Authorized observations; canonical identities; facts reducer; independent publisher": (
        "Implemented (nonproduction RC)",
        "Universal intake connects every acquisition mechanism's artifact (CFBD games/postseason, polls, CFP selections, rapid results) to "
        "filing with run receipts (src/cfa_knowledge/intake.py, tests/knowledge/test_intake.py); `python -m cfa_knowledge intake` runs the filing step in the isolated CI workflow (.github/workflows/knowledge-acceptance.yml); reliability harness: acquisition, detection, "
        "filing, publication and independent readback for corrections, stale, conflict, retry, interruption, missed run and season transition "
        "(docs/knowledge/operational-reliability.json); 8 lifecycle demonstrations; one-record propagation browser test; staged transition (dormant default, "
        "parallel, observation, active) with per-segment timing by origin and an activation gate, rehearsed on the production ledger's 10 actual games "
        "(src/cfa_knowledge/transition.py, docs/knowledge/TRANSITION-PLAN.md, transition-rehearsal.json)",
        "Objective unknown: 0 complete production chains against 100 games and 6 releases required; no ledger item has both availability and "
        "publication times; production workflows do not yet file (stage 2 needs owner approval); production migration not approved"),
    "Unchanged incumbent engine; model registry; frozen snapshots; append-only issue ledger": (
        "Implemented (nonproduction RC)",
        "All 9 production steps rerun in a tree holding only code plus 345 catalog-rebuilt inputs: inputs and outputs byte-identical, no reads "
        "outside the tree (docs/knowledge/analytical-parity.json, engine-inputs.json); frozen engine hashes unchanged; immutable forecasts pinned "
        "to game versions",
        "Parity is at the recorded build fingerprint; re-run at the tested SHA before any migration; no promotion"),
    "Person identity bridge; recruiting/roster/transfer/staff episodes; authorized NFL data": (
        "Architecture only",
        "Record types registered (PL, RE, CO, PR); team-level recruiting, continuity and coaching measures 2016-2025 filed; source and "
        "permissions plan (docs/knowledge/SOURCE-EXPANSION-PLAN.md)",
        "No permitted person-level source approved; CFBD person endpoints confirmed to exist but not acquired; questions drafted, not sent "
        "(docs/knowledge/CFBD-PERMISSION-REQUEST-DRAFT.md, PERMISSION-REGISTER.md); nflverse (CC BY 4.0) needs per-table source statement"),
    "Shared registry; evidence/claim store; bounded compute queue; optional AI adapter": (
        "Partially implemented",
        "Research studies, findings, null results, retrospective evaluations (labelled not authentic pregame forecasts) and conference projections filed; "
        "twenty-six registered studies (15 earlier, 11 in the sixth pass) re-run as research cycle 2 after the 2014-2015 backfill, changed results versioned with "
        "'supersedes' links, failed runs filed, registry fields responsible/depends_on/registration (src/cfa_knowledge/research_cycle.py, sixth_studies.py); "
        "accountability evaluations filed as study runs linked to the 962 archived forecasts they score; learning workflow demonstrated end to end "
        "(src/cfa_knowledge/learning_workflow.py); originally fifteen reproducible cross-cabinet investigations with question, protocol (data, control, uncertainty, validation, leakage, causal statement), "
        "95% intervals, alternative explanations and independent 2016-2020/2021-2025 replication, filed as finding or null result; two questions filed "
        "as blocked with their data requirement; 20 proposed topics reviewed for data availability (src/cfa_knowledge/investigations.py, "
        "priority_studies.py); ten-stage knowledge acquisition process (src/cfa_knowledge/acquisition.py)",
        "No compute queue or AI adapter built; departmental science not claimed"),
    "Preserved React components/design; compatible read contracts; static search index": (
        "Implemented (nonproduction RC)",
        "All five destinations read one verified generation; five browser suites (poll-rankings, postseason, team-next-game, favorite-next-game, "
        "official-selections) run every assertion against existing files and against catalog-format fixtures filed by the real importers "
        "(web/tests/knowledge-fixture.mjs); stylesheets byte-identical",
        "Partitioned index: a question opens 1-10 verified partitions, gzip-stored and shared across generations (187 MB to 29 MB per generation; "
        "docs/knowledge/STORAGE-EFFICIENCY.md, index-scale.json to 1M labelled synthetic records); production PWA acceptance not run; physical Android steps prepared (ANDROID-PWA-ACCEPTANCE.md), not executed"),
    "Temporal evidence catalogue; tactical ontology; expert review; shared studies": (
        "Partially implemented", "Ten-stage acquisition process (discovery, credibility, permission, examination, extraction, validation, duplicates, filing, relationships, re-evaluation) filing into the existing cabinets; 28-item source inventory assessed individually; 23 proposed entries reviewed (3 inaccurate claims rejected with contradiction records); first-party concept library (319 entries in twelve domains: eras, offense, defense, special teams, positions, coaching philosophies, "
        "tactical evolution, interactions and countermeasures, player development, recruiting and roster, professional pathways, film and coaching "
        "education; 62 pending citation, 13 hypotheses with filed results where testable) filed with evidence status and relations (data/knowledge/football-concepts.json, docs/knowledge/FOOTBALL-EXPERTISE-FRAMEWORK.md)",
        "No team-specific tactical observations (needs a permitted charting/film source); no expert reviewer pass; dated events await citation"),
    "Frozen datasets; portable Python analytical jobs; versioned methods": (
        "Implemented (nonproduction RC)",
        "Per-game team statistics 2016-2026 (team_game_stat), derived metrics linked to games, historical records and polls filed losslessly; every "
        "engine input rebuilds byte-identical from records (src/cfa_knowledge/documents.py); 2014-2015 games, memberships, records and polls plus "
        "team season, advanced, special-teams, returning-production and portal-count records 2014-2026 from the owner-approved acquisition "
        "(src/cfa_knowledge/team_acquisition.py, backfill.py; run 48212823350, raw responses private)",
        "No player statistics; play-level special teams not aggregated (DR-3)"),
    "Domain contracts; permissions; temporal data; portability and recovery": (
        "Implemented (nonproduction RC)",
        "Source grants at publication; withdraw/revoke; as-of reads; backup/restore with tamper detection; JSONL export; atomic artifact filing "
        "(interruption leaves no partial state); season transition and recovery exercised in the reliability harness",
        "Hosted restore and rollback drill on a fresh CI runner from the retained backup artifact (src/cfa_knowledge/drill.py); production restore not exercised"),
    "Rights-aware link/evidence catalogue; optional isolated media jobs": (
        "Architecture only", "ME cabinet registered; evidence objects metadata-only; plan limits film to metadata-only links; rights records with check dates and re-evaluation schedule from the acquisition process",
        "No media references or grants"),
    "Canonical school/personnel timeline; change detector; investigation/study registry": (
        "Partially implemented",
        "Permanent school/conference registry with audited archive aliases; seasons 2016-2026, memberships, records reconciled 1310/1310 by identity; "
        "artifact change detection by digest in the reliability watcher; a verified program file for every 2026 FBS member (seasons, research ratings, "
        "interval-based trajectory, historical analogs, unit development, special teams, recruiting effectiveness, returning production, portal counts, "
        "strengths and weaknesses, coaching-change association, persistence implication with its range, unit ranks, recruiting, coaching continuity, "
        "AP history, 2014-2026) published per generation and shown in Teams "
        "(src/cfa_knowledge/program_intelligence.py, web/src/ProgramFile.tsx)",
        "Cross-cabinet investigations filed back into RS; personnel timelines not filed (names decision DR-1)"),
}

# What blocks each family from the next status, and who can unblock it (docs/knowledge/REQUIREMENT-DEPENDENCIES.md).
BLOCKING = {
    "Authorized observations; canonical identities; facts reducer; independent publisher":
        "Owner: approve stage 2 parallel filing; then actual events (representative evidence is not available before the 2027 season)",
    "Unchanged incumbent engine; model registry; frozen snapshots; append-only issue ledger": "Owner: migration approval at a tested SHA",
    "Person identity bridge; recruiting/roster/transfer/staff episodes; authorized NFL data":
        "Owner decision on publishing names; CFBD written reply (request drafted, not sent)",
    "Shared registry; evidence/claim store; bounded compute queue; optional AI adapter":
        "Owner decision: no paid AI; a compute queue is buildable without AI but has no approved use yet; independent reviewer",
    "Preserved React components/design; compatible read contracts; static search index":
        "Physical Android device run by a person; owner migration approval",
    "Temporal evidence catalogue; tactical ontology; expert review; shared studies":
        "Permitted charting or film source (none verified); human expert reviewer; citation sources blocked from this environment",
    "Frozen datasets; portable Python analytical jobs; versioned methods":
        "Done: 2014-2015 backfill approved and filed; person-level statistics wait on the person family (DR-1, DR-2)",
    "Domain contracts; permissions; temporal data; portability and recovery": "Owner: production restore drill approval",
    "Rights-aware link/evidence catalogue; optional isolated media jobs":
        "Per-platform terms review (hosts unreachable here) and owner decision on metadata-only links",
    "Canonical school/personnel timeline; change detector; investigation/study registry":
        "Personnel timelines wait on the person family (DR-1, DR-2); public display waits on migration approval (DR-4)",
}

ASSESSMENTS = {a["id"]: a for a in json.load(open("data/knowledge/requirement-assessments.json"))["assessments"]}
INDIVIDUAL = {"Assessment Current Implementation": "current_implementation", "Assessment Dependency": "dependency",
              "Assessment Next Action": "next_action", "Assessment Information Required": "information_required",
              "Assessment Acceptance Criteria": "acceptance_criteria", "Assessment Feasibility": "feasibility"}

rows = list(csv.DictReader(SRC.open()))
assert len(rows) == 104
for r in rows:
    family = r["Infrastructure And Dependencies"]
    status, evidence, remaining = FAMILY[family]
    r.update({"Foundation Status": status, "Foundation Evidence": evidence, "Foundation Remaining Acceptance": remaining,
              "Foundation Blocking Dependency": BLOCKING[family]})
    a = ASSESSMENTS.get(r["ID"])
    assert (a is None) == (status == "Implemented (nonproduction RC)"), r["ID"]  # every partial/architecture row assessed individually
    r.update({col: (a[key] if a else "") for col, key in INDIVIDUAL.items()})
with OUT.open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print(Counter(r["Foundation Status"] for r in rows), Counter(r["Assessment Feasibility"] for r in rows if r["Assessment Feasibility"]))

# Individual assessments of every requirement that is not yet implemented, one block each (not grouped).
FEAS_LABEL = {"implemented": "Implemented (sixth pass)", "feasible_now": "Feasible now", "after_owner_decision": "After an owner decision",
              "after_external_permission": "After outside permission or a new source", "after_reviewer": "After a human reviewer",
              "experimental": "Experimental", "not_currently_viable": "Not currently viable"}
doc = json.load(open("data/knowledge/requirement-assessments.json"))
lines = ["# Individual requirement assessments", "",
         f"Each of the {len(ASSESSMENTS)} requirements that are partially implemented or architecture only, assessed on its own "
         f"({doc['assessed']}). Generated by `scripts/knowledge_traceability.py` from `data/knowledge/requirement-assessments.json`; "
         "the same text is in the `Assessment ...` columns of `requirements-traceability.csv`.", "",
         "| Feasibility | Meaning | Count |", "|---|---|---:|"]
counts = Counter(a["feasibility"] for a in ASSESSMENTS.values())
for key, meaning in doc["feasibility_scale"].items():
    lines.append(f"| {FEAS_LABEL[key]} | {meaning} | {counts.get(key, 0)} |")
names = {r["ID"]: (r["Requirement"], r["Foundation Status"], r["Feasibility"]) for r in rows}
for a in doc["assessments"]:
    name, status, original = names[a["id"]]
    lines += ["", f"## {a['id']} {name}", "",
              f"**Status:** {status}. **Assessed feasibility:** {FEAS_LABEL[a['feasibility']]}"
              + (f" ({a['feasibility_note']})" if a["feasibility_note"] else "") + f". Original matrix: {original}.", "",
              f"- **Current implementation:** {a['current_implementation']}",
              f"- **Dependency:** {a['dependency']}",
              f"- **Next action:** {a['next_action']}",
              f"- **Information required:** {a['information_required']}",
              f"- **Acceptance criteria:** {a['acceptance_criteria']}"]
Path("docs/knowledge/REQUIREMENT-ASSESSMENTS.md").write_text("\n".join(lines) + "\n")
