# Library Administration Charter

**Adopted 2026-12-11** under the Stage 2 directive. Library Administration and Institutional Quality Assurance is the tenth permanent institutional responsibility.

Five librarian functions share it. They are responsibilities, not separate agents or services. Each one is carried out by code that already exists or was added here (`library.py`, `library_audit.py`, `library_fixtures.py`), and by reviewers where judgment is needed.

## Authority and limits

- The **Chief Librarian** owns `data/knowledge/library/filing-standards.json`, which is generated from the registry and the authoritative catalog by `python -m cfa_knowledge.library standards`.
- The standards are binding on every filing path. `library.inspect` applies them before filing, and `library_audit` applies them after.
- Every finding goes through one lifecycle (`CORRECTION-PROCEDURES.md`). No function may overwrite history, delete a record or change an original prediction.
- The **Independent Library Auditor** is a separate code path. `library_audit` opens the catalog read-only, rehashes the objects itself and judges records against the standards. It never uses `Catalog.verify` or the importers' own validation.
- Re-running the auditor does not verify the auditor's own finding. Verification needs a different method: a rebuild fingerprint, a catalog verify, a backup restore, an audience resolution, a named librarian review or an external review.
- Library Administration has no fan-facing destination. It produces internal reports only.
- Nothing here activates Stage 2, a recurring audit schedule, a paid service or a production publisher. Those still need owner approval.

## The five functions

### Chief Librarian

- overall institutional knowledge integrity
- filing standards and classifications
- cabinet and drawer organization
- library policies
- audit coordination
- correction oversight
- recurring systemic problems
- Audit checks owned (5): `unreviewed_relationship_pattern`, `outbox_delivery`, `outbox_coverage`, `operational_receipts`, `quarantine_register`

### Catalog Librarian

- universal record identities
- master catalog accuracy
- catalog-to-record reconciliation
- missing catalog entries
- incorrect catalog references
- duplicate identities
- search and retrieval accuracy
- classification consistency
- Audit checks owned (10): `unknown_record_type`, `malformed_identity`, `version_without_catalog_entry`, `location_mismatch`, `object_without_catalog_entry`, `information_type_facet`, `search_index`, `alias_target`, `content_classification`, `duplicate_identity`

### Collections Librarian

- correct placement of records
- cabinet and drawer integrity
- missing records
- unnecessary duplication
- record version history
- storage integrity
- preservation and recovery
- relationships between collections
- Audit checks owned (12): `wrong_cabinet`, `wrong_drawer`, `current_pointer_missing`, `payload_hash`, `version_sequence`, `required_fields`, `broken_relationship`, `incompatible_relationship`, `dependency_cycle`, `missing_required_relationship`, `association_consistency`, `sqlite_integrity`

### Research Librarian

- factual accuracy
- evidence quality
- source reliability
- source permissions
- outdated knowledge
- contradictions
- research reproducibility
- fact / observation / interpretation / hypothesis distinctions
- football terminology and concepts
- Audit checks owned (16): `person_level_public`, `source_registered`, `source_permission_expiry`, `restricted_host_citation`, `publication_permission`, `open_conflicts`, `football_concept_rules`, `superseded_statements`, `terminology_expansions`, `epistemic_consistency`, `contradiction_register`, `program_specific_claims`, `research_limitations`, `unsupported_causal_conclusion`, `research_epistemic_class`, `finding_lineage`

### Independent Library Auditor

- independent examination of the Records Room
- testing librarian findings
- errors missed by ordinary validation
- review of correction decisions
- audit coverage
- whether institutional knowledge can be trusted
- Audit checks owned (2): `history_seal`, `forecast_chronology`

## Responsibility and capability matrix

"Before" is the state found by the investigation (directive item 6) before this work. "Now" is the state on this branch.

| Capability | Before | Now | Implementation | Functions | Note |
|---|---|---|---|---|---|
| Master catalog | implemented | implemented | catalog.Catalog (records, versions, facets, edges, aliases, outbox, generations) | Catalog Librarian | authoritative directory; one owning cabinet and drawer per type |
| Universal intake | implemented | implemented | intake.Intake, importers.populate, learning_cycle.file_cycles, research_intake | Catalog Librarian, Collections Librarian | all acquisition paths file through Catalog.put |
| Record identities | implemented | implemented | identity.cfa_id, Catalog.put (urn:cfa: ids), aliases with conflict refusal | Catalog Librarian | duplicate natural keys were not detected before; now audited |
| Classification rules | partial | implemented | registry.json (162 types), Catalog.put cabinet check | Chief Librarian, Catalog Librarian | drawer and per-type field rules were implicit; now explicit in filing-standards.json |
| Validation | partial | implemented | Catalog._validate_payload (game, ranking, selection), learning_cycle.check, acquisition.validate | Collections Librarian, Research Librarian | plus risk-based library.inspect before filing |
| Relationship validation | partial | implemented | Catalog.put (version-pinned targets, no self-dependency) | Collections Librarian, Independent Library Auditor | type compatibility, required relationships, associations and cycles were not checked; now audited |
| Source permission registry | implemented | implemented | Catalog sources/grants, public_discovery host register, rights_record | Research Librarian | audit now checks restricted-host citations and publication grants |
| Version history | implemented | implemented | immutable versions (SQLite triggers), supersedes edges, forecast immutability | Collections Librarian | history seal added so silent modification is detectable |
| Correction mechanisms | partial | implemented | new versions with expected_version, correction records, withdraw/restore control events | Chief Librarian, Collections Librarian | finding lifecycle and quarantine now formalized |
| Research validation | partial | partial | learning_cycle.check, research_cycle registry, validation/null_result records | Research Librarian | deterministic rules and lineage are automated; factual and methodological judgment needs external review |
| Backup and restoration | implemented | implemented | recovery.backup/restore/export_jsonl, Stage 2 cache backup | Collections Librarian | bounded retention and fallback restore added |
| Operational receipts | implemented | implemented | run_receipt records, Stage 2 receipts, latency ledger | Chief Librarian, Independent Library Auditor |  |
| Protected-change safeguards | implemented | implemented | scripts/verify_protected_changes.py and release manifests | Chief Librarian |  |
| Independent audit | missing | implemented | none (Catalog.verify checks only bytes, pointers, edges and outbox) | Independent Library Auditor | library_audit: separate code path, read-only, standards-driven |
| Semantic review | missing | partial | none | Research Librarian, Independent Library Auditor | deterministic semantic rules automated; judgment-based review is a queue plus external review package |
| Finding and remediation ledger | missing | implemented | none | Chief Librarian | library.Finding lifecycle |

### What remains partial

- **Semantic review.** The deterministic semantic rules are automated: concept rules, superseded statements, terminology, causal language, epistemic consistency and contradiction links. Factual and methodological judgment is not. It goes to review queues and to the external review package (`INDEPENDENT-AUDIT-PACKAGE.md`). An AI agreeing with another AI is recorded as agreement, not proof.
- **Research validation.** Lineage, limitations, epistemic class and chronology are checked automatically. Whether a study's method supports its conclusion needs a reviewer.

Semantic auditing and autonomous learning are therefore **not** declared operational.

