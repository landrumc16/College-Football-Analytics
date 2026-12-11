# Deliberate error detection: test results

**Run on 2026-12-11; V11, V12 and N07 were added the same day for the shared-title decision.** Source: `python -m cfa_knowledge.library_fixtures` (also run in the Stage 2 acceptance job).

Every case runs against a synthetic fixture catalog in a temporary directory. A fresh fixture is used for each case, and the authoritative Records Room is never touched.

- The **development set** (D01–D16) was written while the auditor was built.
- The **variant set** (V01–V12) is held-out cases: different records, different damage and different routes to the same class of error. It was written after the development set passed and not tuned against.
- The **near-miss set** consists of correct records that resemble errors, so any finding they raise is a false alert.

## Measures

| Measure | Result | Denominator |
|---|---|---|
| Detected, all cases | 28 | 28 seeded cases |
| Development set | 100% | 16 cases |
| Variant (held-out) set | 100% | 12 cases |
| Critical structural and permission cases detected | 18 | 18 critical cases |
| Missed | 0 | |
| False alerts, clean fixture | 0 | 1 clean fixture |
| False alerts, near misses | 0 | 7 near-miss cases |
| Corrections closed with independent verification | 18 | 18 findings opened in the remediation demonstration |
| Findings remaining after re-audit | 0 | |
| Distinct checks exercised | 19 | 45 checks defined |
| Time / CPU / peak memory | 1.77 s / 1.48 s / 32.8 MB | whole suite |

## Cases

| Case | Error seeded | Critical | Detected by |
|---|---|---|---|
| D01 | record in the wrong cabinet | yes | wrong_cabinet |
| D02 | record in the wrong drawer | yes | wrong_drawer |
| D03 | incorrect catalog reference | yes | location_mismatch |
| D04 | missing catalog entry | yes | object_without_catalog_entry |
| D05 | duplicate identity | yes | duplicate_identity |
| D06 | missing record | yes | current_pointer_missing |
| D07 | broken relationship | yes | broken_relationship |
| D08 | technically valid but semantically incorrect relationship | no | association_consistency |
| D09 | incorrect school or season association | no | association_consistency |
| D10 | incorrect football explanation | no | football_concept_rules |
| D11 | unsupported research conclusion | no | research_limitations, unsupported_causal_conclusion |
| D12 | outdated factual statement | no | superseded_statements |
| D13 | contradictory source | no | contradiction_register |
| D14 | restricted record incorrectly marked public | yes | publication_permission |
| D15 | corrupted record | yes | payload_hash |
| D16 | unauthorized historical modification | yes | history_seal |
| V01 | organization moved to the history cabinet | yes | wrong_cabinet |
| V02 | duplicate game under a second identity | yes | duplicate_identity |
| V03 | relationship to a removed concept version | yes | broken_relationship |
| V04 | Cover 3 explained with two deep safeties | no | football_concept_rules |
| V05 | claim citing an excluded host | yes | restricted_host_citation |
| V06 | truncated concept payload | yes | payload_hash |
| V07 | provider alias resolving to the wrong type | yes | alias_target |
| V08 | membership linked to a conference other than the one it names | no | association_consistency |
| V09 | BCS described as current | no | superseded_statements |
| V10 | forecast recorded after kickoff labelled pregame | no | forecast_chronology |
| V11 | same-titled concept and profile with no relationship to each other | yes | duplicate_identity |
| V12 | linked profile that duplicates its parent's content | yes | duplicate_identity |

Near misses (none raised a finding):

- N01: Cover 2 compared with Cover 3
- N02: historical four-team playoff, qualified
- N03: association-only finding
- N04: second game between the same teams
- N05: claim agreeing with an existing claim
- N06: late forecast already labelled as recorded after kickoff
- N07: concept and its linked in-depth profile sharing a title (the owner-approved exemption)

## Remediation demonstration

The combined damaged fixture opened findings in two audit rounds. The second round caught a contradiction that the first round's structural damage had masked.

- **Structural findings:** repaired by restoring the verified backup and verified by a restore audit.
- **Other findings:** corrected by new versions, quarantine or a contradiction record. Each was verified by a method different from detection (`resolve.audience` or a librarian review).
- **Uncited correction:** one knowledge correction was first filed without a citation. `library.inspect` held it for review instead of accepting it, and it was re-filed with a citation.

## What these results do and do not show

- **Structural and permission checks are deterministic.** They are reliable for the error classes seeded: misfiling, identity, pointers, hashes, history, relationships, restricted hosts and publication grants. Every critical case was detected, in both the development and the held-out set.
- **Semantic checks are rules.** Concept contradictions, superseded statements, causal language and contradiction links each catch a stated rule. They do not catch a factual error that no rule describes. The detection rate on the semantic cases (D10–D13, V04, V09) is the rate for errors written to match those rules; it says nothing about factual accuracy in general.
- **No factual accuracy percentage is reported.** Factual review needs a person or an external reviewer (`INDEPENDENT-AUDIT-PACKAGE.md`).
- **Real-catalog false alerts are reported separately.** The suite measures false alerts on fixtures. On the real catalog, the first audits produced auditor false alerts, which are listed in `INITIAL-AUDIT-REPORT.md`. One of them led to near-miss N06, so that class of mistake is now part of the suite.


**V11, V12 and N07 came from the owner's shared-title decision, not from a detected miss.** V11 and V12 show that genuine duplicates are still reported under the exemption; N07 shows that the approved case raises no alert.
