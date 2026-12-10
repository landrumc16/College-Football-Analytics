# Foundational construction: consolidated acceptance across passes 1–10

Foundational closure, 2026-12-10. This document reuses the evidence each pass already recorded. Nothing here was re-asserted without a source.

**What the classes mean:**
- **Demonstrated:** shown by tests or CI actually run, or verified in production.
- **Partial:** built and tested, but it covers only part of the requirement, or it was shown only on synthetic or replayed events.
- **Unverified:** not yet shown at all.

Ledger status `implemented` means the code is in place in a nonproduction RC. It does **not** mean the capability is operating in production. Requirements A-12 and ENG-01 are examples: they are `implemented` yet unverified operationally.

**State of the foundation:**
- The foundation reached `main` dormant: #175 at the seventh pass and #179 at the ninth.
- The eighth pass (#180), ninth pass (#182) and tenth pass are not yet merged.
- `RECORDS_ROOM_STAGE` defaults to `dormant`. The production site does not read the Records Room except through fallbacks that reproduce the existing behaviour.

## Acceptance by area

| Area | Class | Evidence (pass, artifact) | Gap |
|---|---|---|---|
| Architecture | Demonstrated | Pass 1: SQLite catalog with immutable versions, opaque IDs, hash-verified generations (`src/cfa_knowledge/`, `test_kernel.py`); passes 3–4: partitioned, hash-verified retrieval (337 partitions; `index-scale.json`) | Scale beyond about 1M records would need another static host (`STORAGE-EFFICIENCY.md`) |
| Catalog and cabinets | Demonstrated | 6,897 records (pass 1) → 50,629 (2) → 50,970 (4) → 64,663 (7) → 65,135 records and 111,387 edges at the tenth-pass rebuild, verified with no problems; 15 cabinets, 45 drawers, 162 types (`CABINET-COVERAGE.md`) | Not every cabinet or type is populated; person-level drawers stay empty by decision (F-05) |
| Identities and relationships | Demonstrated | Audited identities and version-pinned links (pass 1); 111,387 edges; validator rejects unknown links and cycles in the concept library (pass 4: 195 acyclic relations) | — |
| Sources and permissions | Demonstrated (process), Partial (coverage) | Source and grant records on every fact; `PERMISSION-REGISTER.md`; DR-11 host records with per-host use (closure: 7 hosts, `discovery-sources.json`); person-level paths refused (`test_public_discovery.py`) | Terms for the Vox and X&O Labs hosts are unverified; full-page reading is unavailable from the development environment; CFBD questions unsent (DR-2) |
| Migration | Demonstrated | Pass 2: seasons 2016–2025, 8,635 games, records reconciled 1,310/1,310, polls 174/177 with 3 conflicts filed as open cases (`historical-migration.json`) | No production migration; it is not approved |
| Versioning and corrections | Demonstrated | Corrections filed as new versions with supersedes links; prior versions readable (`reconciliation`, `test_seventh_pass.py`); reliability harness covers correction, stale, conflict, retry, interruption, missed run and season transition (`operational-reliability.json`) | Exercised on retained and synthetic events only; not yet on production refreshes |
| Intake and publication | Partial | Universal intake files every acquisition artifact (`intake.py`); CI file-and-back-up job green (passes 3–10, latest tenth-pass run 48642264286) | Production workflows do not file (Stage 2 is not activated) |
| Independent publication and recovery | Demonstrated in CI; Unverified in production | Readback by hash; restore-and-roll-back on a fresh runner green from pass 3 to the tenth pass; essential-before-analytics ordering (`lifecycle-demonstration.json`) | No production generation exists; the 5-minute objective is unknown, with 0 complete production chains (`TRANSITION-PLAN.md`) |
| Expertise and program intelligence | Demonstrated (content), Partial (requirements D, E) | 313-entry concept library (pass 4); 201 expertise entries in 6 departments (pass 9); 35 in-depth profiles (pass 10); 138 program files, each with an evidence panel (pass 10); first full learning cycle filed (closure) | Scheme and tactical claims for specific programs are refused without approved evidence; coaching trees, personnel and footage are blocked or partial |
| Research and challengers | Demonstrated | Studies grew from 8 (pass 4) to 15 (pass 5), 34 in the research cycle (pass 8), and 11 concept studies on the Research page (pass 10); null and contradictory results kept; preseason challenger not supported and not promoted (pass 10) | Confirmatory replication (DR-12) is pre-registered but needs the 2026 inputs (`DR-12-CONFIRMATORY-PROTOCOL.md`) |
| Discovery and learning | Partial | Gap agenda (`discovery.cycle`); eight WebSearch discovery cycles (pass 8); dormant DR-11 workflow (pass 10); one bounded learning cycle from gap to further learning, validated and filed (closure, `learning-cycles/2026-12-10-two-high-coverage.json`) | The cycle studied search extracts, not full pages; no recurring discovery, by decision |
| User-facing intelligence | Demonstrated | Records Room browser (passes 1–4); Teams program file (5–10); Research Start Here and In Depth (10); `program-file.mjs` at 5 widths; preview artifact (version 6) | Shown only in previews and in fallback form until the foundation's generation is published |
| Preservation of methodology | Demonstrated | 345/345 engine inputs and 9/9 outputs byte-identical from catalog-rebuilt inputs (passes 2–7; CI parity job authoritative); `model.py`, `pipeline.py` and `predictions.py` unchanged; protected-change guard on every head | Local parity at the tenth pass is 334/345 because of the sandbox's gzip byte differences (decompressed content identical); the CI parity job passed |
| Mobile | Demonstrated (emulated) | Mobile smoke and Android Chrome-emulated PWA install, update, offline and recovery at 375, 390, 430, 768 and 1536 px on every pass; `table-usability.mjs` 0 issues | Physical Android PWA acceptance not recorded (`ANDROID-PWA-ACCEPTANCE.md`; it is an activation-gate item) |
| Backup, restore and rollback | Demonstrated | Backup → restore → verify, with a tampered object rejected (pass 1); fresh-runner restore in CI (passes 3–10); rollback is `RECORDS_ROOM_STAGE=dormant` or reverting the merge, with no data migration to undo | — |
| Production reliability (outside the foundation) | Partial | #184 merged as e23df42a; dashboard build green | Not yet verified on a production refresh run (see the closure report) |

## Reconciling 138 and 139 program files

Both published manifests (ninth and tenth passes) list **139** `programs-*` entries. Of these, **138** are program files and **1** is `programs-index.json`.

The ninth-pass report's "139 program files" and "137 of 139 with lenses" counted the index as a program file. The correct figures are:
- 138 program files;
- 137 of 138 with lenses at the ninth pass;
- 138 of 138 with evidence panels at the tenth pass.

`web/tests/program-file.mjs` now excludes `index.json`, so the browser test counts 138.

## What remains unverified

- Any production operation of the Records Room: filing, publication or readback.
- The 5-minute objective for essential results. It cannot be shown before the 2027 season.
- Physical Android PWA acceptance.
- Full-page study of external sources.
- Terms for www.footballstudyhall.com and www.xandolabs.com.
- #184 on a production refresh run.
