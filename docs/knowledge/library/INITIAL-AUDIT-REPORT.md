# Initial library integrity audit

**Audit date: 2026-12-11.** Auditor: `cfa_knowledge.library_audit`. It runs read-only, rehashes every object itself and judges records against `filing-standards.json`.

Only findings actually observed are reported. "Structurally checked" and "factually examined" are kept apart throughout.

## What was audited

| Run | Catalog | Records | Versions | Relationships | Purpose |
|---|---|---|---|---|---|
| A0 | Practice-cycle catalog (2026-12-11 03:05 cycle) | 65,154 | 65,179 | 111,405 | First audit, before any correction |
| A1 | Rebuilt from the repository with the corrected importers, plus a published generation | 65,151 | 65,176 | 111,366 | Initial audit of the current generation |
| A2 | Rebuilt again after the relationship and accountability corrections, plus a published generation (144 files) | 65,151 | 65,176 | 113,060 | Post-correction audit |

A0 was the catalog from the 03:05 practice cycle. A1 and A2 differ from it only by data refreshed since then: three fewer records, a different number of current-week forecasts, and the 1,694 added `member_of` relationships.

## Coverage (A2)

- **Structurally checked:** all 65,151 records and all 65,176 versions (every object rehashed), across 13 populated cabinets and 32 populated drawers. 44 checks ran.
- **Checked by deterministic semantic rules:** 734 knowledge and research records.
- **Factually examined by an independent reviewer: 0.** The 60-item external review package has been prepared, but no review has come back yet. No factual accuracy percentage can be stated.
- **Time and resources:** 9.9 s wall clock, 9.9 s CPU, 477.3 MB peak memory. By category: catalog 1.04 s, collection 4.38 s, knowledge_and_research 0.53 s, operational 1.12 s, relationship 0.53 s, source 0.85 s.

## Findings and outcomes

| Finding | Severity | Records | Outcome | Verification |
|---|---|---|---|---|
| Active source records citing excluded hosts (CBS Sports 20, ESPN 7) or hosts with pending terms (Football Study Hall 3, X&O Labs 1) | critical (27), high (4) | 31 | Corrected and closed | resolve.audience: 31 of 31 hidden, history kept for all, 44 dependents |
| Archived forecasts labelled pregame although recorded after kickoff | critical | 34 | Corrected and closed | production's own rule on the same data: sets identical |
| Historical memberships (2014–2025) without a member_of relationship | medium | 1,704 | Corrected and closed | rebuild: 0 of 1842 memberships without member_of |
| Forecasts whose game's teams changed after the forecast was issued (provider re-paired Division II playoff fixtures) | high | 5 | Corrected and closed | production's own rule on the same data: sets identical |
| Concept titles held by two records | high | 26 | Classified; awaiting decision | — |
| Records marked verified whose own evidence status says citation needed | medium | 40 | In review queue | — |
| Program-specific tactical statements supported only by general references | medium | 12 | In review queue | — |
| Documented conflict cases held for review | info | 5 | Recorded condition | — |
| Quarantined records | info | 31 | Recorded condition | — |
| Documented open contradictions | info | 20 | Recorded condition | — |

### Corrections made (all reversible; no history overwritten; no prediction edited)

1. **Restricted hosts.** 31 source records were quarantined through the committed register `data/knowledge/library/quarantine.json`. They are withdrawn from retrieval with their history kept, and the register is re-applied on every rebuild. Their 44 relationships are kept, so releasing a record restores it intact.
2. **Forecast chronology.** The importer now applies production's published-before-kickoff rule. Forecasts recorded at or after kickoff are labelled "recorded after kickoff", and the Records Room accountability study no longer scores them as pregame.
   - The count was 34 in A0; in the current data it is 20.
   - Independent check: production's `_has_verified_pregame_provenance` excludes exactly the same 20 forecasts. The 14 current-week forecasts are eligible in both.
   - Production was never affected: it already applied this rule.
3. **Membership relationships.** Membership filing (`documents.py`, `backfill.py`) now writes `member_of` to the conference already named in each record. The rebuild has 0 memberships without it, and relationships rose from 111,366 to 113,060.
4. **Accountability team matching.** The Records Room accountability study now applies production's rule that a forecast's teams must match the game.
   - 7 archived forecasts are now counted as not scored rather than scored: 5 with re-paired opponents and 2 with home and away swapped. 2 of the 7 games have not been played yet.
   - Independent check: production skips exactly the same completed games.
   - Production was never affected. The study's archived total moved from 940 to 937 scored forecasts.

### Presented for review (not corrected)

- **13 concept-title pairs: decided 2026-12-11.** The owner approved a narrow exemption for a concept and its linked in-depth profile (`FILING-STANDARDS.md`). All 13 pairs meet every condition, checked independently; the finding is closed with no record changed. Genuine duplicates are still detected (fixtures V11 and V12).
- **40 records marked verified whose evidence status says citation needed** (for example, the 1906 legalization of the forward pass). Each needs a citation or a lower verification level.
- **12 program-specific tactical statements** supported only by general references. They need program-level evidence or rewording.
- **5 conflict cases and 20 contradictions remain documented as open.** By design these are recorded as contradictory evidence, not resolved by choosing one account.

### Auditor defects found and corrected during the audit

The auditor's own false alerts were investigated like any other finding. Each was corrected in the auditor, not by changing the data:

- **association_consistency**: membership member_of target compared with program_id; it is the conference → 138 false alerts in the first audit. Fix: compare with conference_id.
- **duplicate_identity**: null natural keys grouped as equal → venue false alert. Fix: skip records with a missing key.
- **forecast_chronology**: timestamps compared as strings → risk of wrong order across offsets. Fix: parse to aware UTC.
- **forecast_chronology**: the corrected label ('recorded after kickoff (not a pregame forecast...)') matched the word 'pregame' → 20 false criticals after the correction. Fix: a positive pregame claim is required; near-miss fixture N06 added.
- **outbox_delivery**: fresh pending changes reported as undelivered → near-miss false alert. Fix: medium only after 24 hours.
- **operational (outbox coverage)**: quadratic NOT EXISTS query → 182 s of a 191 s audit. Fix: index outbox(record_id, version) and set comparison.

## Not covered

- Factual correctness of football knowledge beyond the stated rules: that needs external or librarian review.
- Records outside this catalog. Production data files are covered by the existing production checks, not by this audit.
- History-seal continuity across independent rebuilds. A seal applies to the same catalog over time, and Stage 2 checks it when it restores a backup. Here it was verified on a backup restored from the A2 catalog: no historical version changed.

