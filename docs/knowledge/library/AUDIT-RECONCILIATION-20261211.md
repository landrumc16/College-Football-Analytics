# Independent library audit reconciliation (2026-12-11)

Two external reviewers, ChatGPT Work and Grok, each answered a blinded 60-record package (seed 20261211). This page
records how their responses were imported, judged and acted on, and which permanent controls followed. The machine-readable
record is `data/knowledge/library/reconciliation-20261211.json`; the original responses are preserved byte-for-byte in
`data/knowledge/library/blind-review/responses/` (their sha256 values are in the adjudication file).

## Method

- Both responses were validated with `library.validate_review` against their own blinded package: package id, seed, all
  60 record identities, allowed verdict values, notes on negative verdicts and permitted source hosts. Both passed.
- Neither reviewer was accepted automatically. Every reviewer finding was checked against the record, the internal
  auditor's flag, the catalog and permitted public sources. Reviewer wording was never adopted as authoritative.
- Program snapshots and studies were reproduced (below) before deciding on the one quarantine recommendation.
- `python -m cfa_knowledge.library_reconcile` regenerates the comparison: validation, deterministic response-quality
  measures, per-dimension agreement, and each record's adjudicated category, decision and reviewer assessment.

## Adjudication categories

| Category | Meaning |
|---|---|
| confirmed_defect | the record was wrong or overstated; corrected, qualified or routed with a named assignment |
| filing_standard_defect | the content was right but labels, scope or periods were missing or contradictory |
| suspected_defect | plausible problem that needs a primary source before any change |
| missing_evidence | statement is reasonable but a reference (practical, not academic) is still wanted |
| legitimate_uncertainty | the record already states the uncertainty correctly |
| research_requiring_reproduction | numbers that had to be recomputed before judging |
| reviewer_disagreement / reviewer_error | the reviewers disagreed, or a reviewer's claim was itself wrong |
| no_defect | no change; ordinary knowledge needs only a practical reference |

## Permanent controls

Deterministic checks (run by `library_audit`, published in `filing-standards.json` under `reconciliation_rules`):
subtype consistency, relation direction, malformed or defunct source links, snapshot measurement periods.
Judgment checks (routed to a librarian): knowledge-gap records contradicted by holdings, and research conclusions whose
practical wording claims more than the registered outcome. Response quality (duplicate notes, homepage-only sources,
'adequate' evidence with nothing cited, negative verdicts with no action) is measured deterministically; whether a
reviewer was right stays a judgment recorded in the adjudication.

Effective dates and superseding rules are handled by the register's dated entry corrections (each keeps the previous
statement). Research reproducibility is enforced by `investigations.canonical`: every resampled input has a fixed order,
so the same data gives the same intervals in any process.

## Limits

- The adjudication is an AI librarian's judgment, not independent verification. The corrected records await a second
  independent review; the ledger findings stay at `correct` until then.
- Program-context aggregates come from a private roster cache and are not independently reproduced.
- The 5-in-5/age-based eligibility change (June 2026) is reported by secondary sources only; it is filed as reported.
