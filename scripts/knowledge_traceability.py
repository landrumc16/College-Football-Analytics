"""Extend ChatGPT Work's 104-requirement continuation matrix with this foundation's status and evidence.

Input (preserved original): handoff/chatgpt-work/hosted-validation-rc/foundation-poc/continuation/Requirements-Continuation.csv
Output: docs/knowledge/requirements-traceability.csv (same rows and columns, plus Foundation Status / Evidence / Remaining).
Status is assigned per infrastructure family, the grouping the original matrix uses; nothing is marked accepted.
"""
import csv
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
        "eight reproducible cross-cabinet investigations (coaching continuity, roster retention, recruiting strength, home field, pace, turnover "
        "persistence, 2023 clock rule, explosive margin) filed with question, controls, 95% intervals, alternative explanations, independent "
        "2016-2020/2021-2025 replication, finding or null result (src/cfa_knowledge/investigations.py)",
        "No compute queue or AI adapter built; departmental science not claimed"),
    "Preserved React components/design; compatible read contracts; static search index": (
        "Implemented (nonproduction RC)",
        "All five destinations read one verified generation; five browser suites (poll-rankings, postseason, team-next-game, favorite-next-game, "
        "official-selections) run every assertion against existing files and against catalog-format fixtures filed by the real importers "
        "(web/tests/knowledge-fixture.mjs); stylesheets byte-identical",
        "Partitioned index: a question opens 1-10 verified partitions, gzip-stored and shared across generations (187 MB to 29 MB per generation; "
        "docs/knowledge/STORAGE-EFFICIENCY.md, index-scale.json to 1M labelled synthetic records); production PWA acceptance not run; physical Android steps prepared (ANDROID-PWA-ACCEPTANCE.md), not executed"),
    "Temporal evidence catalogue; tactical ontology; expert review; shared studies": (
        "Partially implemented", "First-party concept library (313 entries in twelve domains: eras, offense, defense, special teams, positions, coaching philosophies, "
        "tactical evolution, interactions and countermeasures, player development, recruiting and roster, professional pathways, film and coaching "
        "education; 56 pending citation, 13 hypotheses with filed results where testable) filed with evidence status and relations (data/knowledge/football-concepts.json, docs/knowledge/FOOTBALL-EXPERTISE-FRAMEWORK.md)",
        "No team-specific tactical observations (needs a permitted charting/film source); no expert reviewer pass; dated events await citation"),
    "Frozen datasets; portable Python analytical jobs; versioned methods": (
        "Implemented (nonproduction RC)",
        "Per-game team statistics 2016-2026 (team_game_stat), derived metrics linked to games, historical records and polls filed losslessly; every "
        "engine input rebuilds byte-identical from records (src/cfa_knowledge/documents.py)",
        "No player/unit statistics; 2014-2015 not in the retained archive"),
    "Domain contracts; permissions; temporal data; portability and recovery": (
        "Implemented (nonproduction RC)",
        "Source grants at publication; withdraw/revoke; as-of reads; backup/restore with tamper detection; JSONL export; atomic artifact filing "
        "(interruption leaves no partial state); season transition and recovery exercised in the reliability harness",
        "Hosted restore and rollback drill on a fresh CI runner from the retained backup artifact (src/cfa_knowledge/drill.py); production restore not exercised"),
    "Rights-aware link/evidence catalogue; optional isolated media jobs": (
        "Architecture only", "ME cabinet registered; evidence objects metadata-only; plan limits film to metadata-only links",
        "No media references or grants"),
    "Canonical school/personnel timeline; change detector; investigation/study registry": (
        "Partially implemented",
        "Permanent school/conference registry with audited archive aliases; seasons 2016-2026, memberships, records reconciled 1310/1310 by identity; "
        "artifact change detection by digest in the reliability watcher",
        "Cross-cabinet investigations filed back into RS; personnel timelines not filed; 2014-2015 gap recorded"),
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
        "Owner go-ahead for the bounded CFBD 2014-2015 backfill; person-level statistics wait on the person family",
    "Domain contracts; permissions; temporal data; portability and recovery": "Owner: production restore drill approval",
    "Rights-aware link/evidence catalogue; optional isolated media jobs":
        "Per-platform terms review (hosts unreachable here) and owner decision on metadata-only links",
    "Canonical school/personnel timeline; change detector; investigation/study registry":
        "Personnel timelines wait on the person family; 2014-2015 wait on the backfill go-ahead",
}

rows = list(csv.DictReader(SRC.open()))
assert len(rows) == 104
for r in rows:
    family = r["Infrastructure And Dependencies"]
    status, evidence, remaining = FAMILY[family]
    r.update({"Foundation Status": status, "Foundation Evidence": evidence, "Foundation Remaining Acceptance": remaining,
              "Foundation Blocking Dependency": BLOCKING[family]})
with OUT.open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print(Counter(r["Foundation Status"] for r in rows))
