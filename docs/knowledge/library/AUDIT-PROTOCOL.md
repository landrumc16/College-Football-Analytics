# Library audit protocol

This protocol is how the library is audited. The source of truth is `cfa_knowledge.library.CHECKS`, which this table restates. The auditor is `cfa_knowledge.library_audit`.

## Principles

- **The auditor is independent of the writers.** It opens the catalog read-only, rehashes objects itself and never calls the importers whose output it judges.
- **Findings are evidence, not conclusions.** Each finding carries a severity, a complete count and up to 8 sample record ids. It goes through the correction lifecycle in `CORRECTION-PROCEDURES.md`.
- **Only deterministic checks may be corrected automatically.** 14 of 45 checks are marked deterministic. Everything else needs a reviewed correction with a named reviewer. Uncertain information is never promoted automatically.
- **Structural is not factual.** A clean audit means the records are well formed, consistently filed, linked and permitted. It does not mean they are true. Factual examination needs external or librarian review (see `INDEPENDENT-AUDIT-PACKAGE.md`).
- **Agreement between AI reviewers is not proof.** It raises or lowers confidence only.

## Categories and checks

45 checks fall into seven categories. Cadence counts: intake 9, daily 17, weekly 14, monthly 5.

| Check | Category | Severities raised | Owner | Automatic correction | Cadence |
|---|---|---|---|---|---|
| `malformed_identity` | catalog | medium | catalog | reviewed only | intake |
| `restricted_host_citation` | source | critical (excluded host), high (terms pending) | research | reviewed only | intake |
| `unknown_record_type` | catalog | high | catalog | yes | intake |
| `wrong_cabinet` | collection | high | collections | yes | intake |
| `wrong_drawer` | collection | high | collections | yes | intake |
| `alias_target` | catalog | high | catalog | reviewed only | daily |
| `current_pointer_missing` | catalog | critical | collections | yes | daily |
| `information_type_facet` | catalog | high | catalog | yes | daily |
| `location_mismatch` | catalog | critical | catalog | yes | daily |
| `object_without_catalog_entry` | catalog | high | catalog | reviewed only | daily |
| `search_index` | catalog | high | catalog | yes | daily |
| `version_without_catalog_entry` | catalog | critical | catalog | yes | daily |
| `content_classification` | collection | high | catalog | reviewed only | weekly |
| `duplicate_identity` | collection | high | catalog | reviewed only | weekly |
| `history_seal` | collection | critical | auditor | yes | daily |
| `payload_hash` | collection | critical, high | collections | yes | daily |
| `required_fields` | collection | high | collections | reviewed only | intake |
| `version_sequence` | collection | critical, high | collections | yes | daily |
| `contradiction_register` | knowledge | high, info | research | reviewed only | weekly |
| `epistemic_consistency` | knowledge | medium | research | reviewed only | weekly |
| `football_concept_rules` | knowledge | high | research | reviewed only | weekly |
| `program_specific_claims` | knowledge | medium | research | reviewed only | weekly |
| `superseded_statements` | knowledge | high | research | reviewed only | weekly |
| `terminology_expansions` | knowledge | high | research | reviewed only | weekly |
| `open_conflicts` | operational | info | research | reviewed only | weekly |
| `operational_receipts` | operational | medium | chief | reviewed only | daily |
| `outbox_coverage` | operational | high | chief | reviewed only | daily |
| `outbox_delivery` | operational | high, medium | chief | reviewed only | daily |
| `quarantine_register` | operational | info | chief | reviewed only | daily |
| `sqlite_integrity` | operational | critical | collections | yes | daily |
| `association_consistency` | relationship | high | collections | reviewed only | weekly |
| `broken_relationship` | relationship | critical | collections | yes | daily |
| `dependency_cycle` | relationship | high | collections | reviewed only | weekly |
| `incompatible_relationship` | relationship | high | collections | reviewed only | weekly |
| `missing_required_relationship` | relationship | medium | collections | reviewed only | weekly |
| `unreviewed_relationship_pattern` | relationship | medium | chief | reviewed only | weekly |
| `finding_lineage` | research | medium | research | reviewed only | monthly |
| `forecast_chronology` | research | critical | auditor | reviewed only | daily |
| `research_epistemic_class` | research | high | research | reviewed only | monthly |
| `research_limitations` | research | high | research | reviewed only | monthly |
| `unsupported_causal_conclusion` | research | medium | research | reviewed only | monthly |
| `person_level_public` | source | critical | research | reviewed only | intake |
| `publication_permission` | source | critical | research | yes | intake |
| `source_permission_expiry` | source | high | research | reviewed only | monthly |
| `source_registered` | source | critical | research | reviewed only | intake |

## How a run works

```
PYTHONPATH=src python -m cfa_knowledge.library audit --catalog <dir> [--seal-in history-seal.json] --out library-audit.json
```

1. **Structure.** SQLite integrity, current pointers, version rows against objects, locations, facets and the search index.
2. **Collections.** Every object is rehashed and version sequences are checked. When a seal from an earlier run of the same catalog is supplied, every sealed historical version must be unchanged.
3. **Relationships.** Endpoints, compatibility against the registered predicate rules, required relationships, cycles, and forecast-to-game team agreement.
4. **Sources.** Registration, permission expiry, excluded and pending hosts, and publication permission of every published file. Person-level keys must not appear in public output.
5. **Knowledge and research.** Deterministic rules (football concept rules, superseded statements, terminology, epistemic consistency, program-specific support, limitations, causal language, chronology of pregame forecasts).
6. **Operations.** Outbox delivery and coverage, run receipts, and the quarantine and conflict registers.

**The history seal is valid only within one catalog's lineage.** Two independent rebuilds stamp new known-at times, so sealing one and checking the other reports every version. Stage 2 therefore seals the backup it writes and checks that seal against the next restored backup.

## Cadence (designed; not scheduled)

| Cadence | When it runs | Scope |
|---|---|---|
| intake | Before a candidate is filed (`library.inspect`) | Type, cabinet, drawer, identity, required fields, source, host and person-level screening |
| daily | Inside every Stage 2 cycle after the backup (`--audit structural`) | Structure, collections, seal, outbox, chronology, quarantine |
| weekly | `audit` dispatch mode, `--audit full` | Adds classification, duplicates, relationship patterns, knowledge rules, conflicts |
| monthly | Same, plus a manual permission review | Adds source permission expiry and research-standard checks |

**No recurring schedule is active.** The daily audit runs only when a Stage 2 cycle runs, and Stage 2 is dormant. The weekly and monthly audits are manual dispatches of the `audit` mode. The directive says not to activate recurring audit schedules before Stage 2 authorization.

## Resources (measured 2026-12-11 on the 65,151-record catalog)

- **Full audit:** 9.9 s wall clock, 9.9 s CPU, 477.3 MB peak memory.
- **Within a Stage 2 cycle:** see the `library` block of each cycle receipt (seconds, depth, whether the seal was checked).
- **Earlier cost:** the first version of `catalog.verify` took 195 s on this catalog. A missing `outbox(record_id, version)` index made one query quadratic; with the index added, verify takes 3.6 s and the audit 9.3 s.

## Escalation

| Severity | Response |
|---|---|
| critical | Stage 2 publication is refused (the receipt records `critical` > 0). The Chief Librarian investigates before the next cycle. |
| high | Opened in the findings ledger and corrected or classified within a week. |
| medium | Opened in the ledger and placed in the review queue. |
| info | Recorded condition; reported, not corrected. |

## Validating the auditor itself

`python -m cfa_knowledge.library_fixtures` plants deliberate errors in a disposable copy of a fixture catalog (never the Records Room), checks that every one is detected, checks 6 near misses for false alerts, and demonstrates remediation. Results are in `ERROR-DETECTION-RESULTS.md`. It runs in the Stage 2 acceptance workflow.

