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
        "Universal filing + 8 lifecycle demonstrations (docs/knowledge/lifecycle-demonstration.json); essential publication "
        "independent of analytics with verified readback; one-record propagation browser test (web/tests/knowledge-propagation.mjs)",
        "Actual-event latency against the 95%/5-minute objective is unmeasured; no hosted observation; production migration not approved"),
    "Unchanged incumbent engine; model registry; frozen snapshots; append-only issue ledger": (
        "Implemented (nonproduction RC)",
        "Model versions with code hashes, immutable forecasts pinned to game versions (Update Pending on change); engine input "
        "rebuilt byte-identical from the catalog and unchanged report output identical (docs/knowledge/analytical-parity.json)",
        "Parity covers the season report build; dual/explanation publishers not yet re-run from catalog input; no promotion"),
    "Person identity bridge; recruiting/roster/transfer/staff episodes; authorized NFL data": (
        "Architecture only",
        "Record types registered (PL, RE, CO, PR cabinets); team-level recruiting cohorts and head-coach continuity filed; transfer and "
        "coaching lifecycles demonstrated with labeled synthetic fixtures",
        "No permitted person-level source; no player, coach or professional-outcome identities exist"),
    "Shared registry; evidence/claim store; bounded compute queue; optional AI adapter": (
        "Partially implemented",
        "Findings, null results, open questions, protocol and study run filed in RS; research finding lifecycle demonstrated; Records Room search",
        "No compute queue or AI adapter built; departmental science not claimed"),
    "Preserved React components/design; compatible read contracts; static search index": (
        "Implemented (nonproduction RC)",
        "All five destinations read one verified generation through compatible adapters (web/src/knowledge.ts); design and stylesheets "
        "unchanged; without a generation the app behaves as production; Records Room explorer in Research",
        "Full five-width/PWA acceptance on the knowledge path not yet executed; Home two-screen budget issue pre-exists on main"),
    "Temporal evidence catalogue; tactical ontology; expert review; shared studies": (
        "Architecture only", "SC cabinet registered (11 record types); temporal versioning available", "No tactical data or expert review"),
    "Frozen datasets; portable Python analytical jobs; versioned methods": (
        "Partially implemented", "2026 team season statistics and definition filed; deterministic catalog rebuild (identical fingerprint)",
        "No player/unit or game-level statistics; prior seasons not filed"),
    "Domain contracts; permissions; temporal data; portability and recovery": (
        "Implemented (nonproduction RC)",
        "Source grants enforced at publication; withdraw/revoke; as-of reads; backup/restore with tamper detection; portable JSONL export; "
        "deterministic rebuild (tests/knowledge/test_kernel.py)",
        "No hosted restore drill; season-transition fault injection not yet run"),
    "Rights-aware link/evidence catalogue; optional isolated media jobs": (
        "Architecture only", "ME cabinet registered; evidence objects metadata-only; restricted bytes never published", "No media references or grants"),
    "Canonical school/personnel timeline; change detector; investigation/study registry": (
        "Partially implemented", "Permanent school/conference registry (727 organizations, audited aliases); 2026 memberships; program histories",
        "Historical memberships and personnel timelines not filed; no change detector"),
}

rows = list(csv.DictReader(SRC.open()))
assert len(rows) == 104
for r in rows:
    status, evidence, remaining = FAMILY[r["Infrastructure And Dependencies"]]
    r.update({"Foundation Status": status, "Foundation Evidence": evidence, "Foundation Remaining Acceptance": remaining})
with OUT.open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print(Counter(r["Foundation Status"] for r in rows))
