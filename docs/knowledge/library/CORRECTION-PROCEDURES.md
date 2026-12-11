# Correction and remediation procedures

Every problem found in the Records Room follows one lifecycle:

**Detect → Investigate → Classify → Correct → Independently Verify → Close → Learn**

`library.advance` enforces the order and the rules below. A step that breaks a rule raises an error instead of being recorded.

## Finding record (`library.open_findings`)

| Field | Meaning |
|---|---|
| `id` | `LAF-` + 10 hex characters. Stable for the same category, check, summary and records, so a recurring problem keeps its id across audits |
| `affected_records`, `affected_count` | The records concerned: up to 8 sample ids, plus the complete count |
| `category`, `check` | One of the seven audit categories, and the check that fired |
| `detection_method`, `detected_at` | Who or what detected it (`library_audit`, `library.inspect`, a reviewer) and when |
| `severity` | `critical`, `high`, `medium` or `info`. Info observations are recorded and closed automatically; they are conditions, not defects |
| `evidence` | Examples and counts from the check |
| `responsible_function` | One of the five librarian functions |
| `root_cause` | Required to classify |
| `proposed_correction`, `deterministic` | The proposed correction, and whether the check that found the problem is deterministic |
| `correction_history` | Every correction action, with who took it and when |
| `verification` | The independent method, who applied it, when, and the evidence |
| `status`, `history` | The current stage and every stage transition |
| `prevention` | Required to complete Learn |

## Rules

1. **Never silently overwrite.** A correction is a new immutable version filed with `expected_version`, together with a correction record (`corrects`) or a superseding record (`supersedes`). `overwrites_history=True` is refused.
2. **Predictions are never edited.** A wrong or ineligible forecast receives an accountability or correction record that refers to it; the original stays as filed. The 34 forecasts recorded after kickoff were relabelled at import, from the same repository data the catalog is built from. Their original numbers, timestamps and history are unchanged.
3. **Automatic correction** is allowed only when all four conditions hold:
   - the detecting check is deterministic;
   - the action is authorized by these procedures or by the owner;
   - the action is reversible;
   - the result can be verified by a different method.

   Examples: restoring a verified backup after structural damage, and re-applying the committed quarantine register after a rebuild.
4. **Factual, semantic and methodological corrections** need a named review: `reviewed_by` = a librarian, the owner, or an external reviewer through the review package.
5. **Quarantine without destruction.**
   - Mechanism: `library.quarantine` appends a `withdraw` control event, so the record leaves public retrieval and its versions and history stay intact. `library.release` appends `restore`.
   - The committed register is `data/knowledge/library/quarantine.json`. It is re-applied on every rebuild (`importers.populate` calls `apply_quarantine`), so a quarantine survives a full rebuild.
   - The register currently holds 31 source records: 27 on excluded hosts (CBS Sports 20, ESPN 7) and 4 on hosts whose terms are pending (Football Study Hall 3, X&O Labs 1). No catalog dependency edge requires them. **Correction (2026-12-11, LAF-52eefc4533):** the statement above covered dependency edges, not evidential support. Nine public-knowledge entries had been established or partially supported only on these sources. A rebuild rule now treats such entries as unsupported until a citable reference is located (`public_knowledge.apply_review`).
6. **Independent verification.** The method must differ from detection. The allowed methods are listed below. `library_audit.rerun` is refused as verification of a finding that `library_audit` detected.
7. **Close only after verification. Learn needs a prevention recommendation**, for example an intake check, a daily structural audit or a date-qualified claim.

### Allowed verification methods

| Method | What it shows |
|---|---|
| `catalog.verify` | The kernel's own byte, pointer, edge and outbox verification |
| `rebuild.fingerprint` | A rebuild from the repository reproduces the corrected state |
| `recovery.restore` | A verified backup restores and re-audits clean |
| `resolve.audience` | Public retrieval no longer serves the record |
| `librarian_review` | A named librarian examined the evidence |
| `production.rule` | The production pipeline's own function, applied to the same repository data. A different code path from both the importer and the auditor |
| `external_review` | An outside reviewer (ChatGPT Work, Grok or a person) examined it through the review package. Agreement between two AI systems is recorded as agreement, not proof |
| `library_audit.rerun` | Allowed only for findings `library_audit` did not detect |

## Who does what

| Stage | Function |
|---|---|
| Detect | Independent Library Auditor (audits), Catalog/Collections Librarian (intake) |
| Investigate, Classify | Function responsible for the check (see the charter) |
| Correct | Responsible function; Chief Librarian approves anything not covered by rule 3 |
| Verify | Independent Library Auditor, or an external reviewer for judgment-based findings |
| Close, Learn | Chief Librarian |

## Demonstration

`library_fixtures.remediation_demo` runs the whole lifecycle on a synthetic fixture catalog, never the authoritative Records Room:

1. Structural damage is repaired by restoring the verified backup. This is automatic only for deterministic checks.
2. Every non-structural problem is corrected by a new version, a quarantine or a contradiction record. Each corrected version passes `library.inspect` before filing.
3. Each correction is verified by a method different from detection.
4. A second audit round catches problems that the first round's errors had masked.

`ERROR-DETECTION-RESULTS.md` has the measured results.
