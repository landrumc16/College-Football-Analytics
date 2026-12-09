# Records Room (Master Knowledge Architecture) — operator guide

Nonproduction release candidate. Production still publishes from the existing files; nothing here changes production
until the owner approves a migration.

## What it is

- **Catalog** (`src/cfa_knowledge/catalog.py`): one SQLite file plus content-addressed objects. Every record has a
  permanent opaque ID (`urn:cfa:<type>:<uuid>`), lives in one of 15 cabinets / 45 drawers / 162 registered record types
  (`registry.json`), and changes only by appending an immutable version. Links pin exact target versions; a derived
  record whose inputs moved on is reported as *Update Pending*. Sources carry grants (store/read/analyze/publish per
  scope); publication enforces them.
- **Identities** (`identity.py`, `data/knowledge/organizations.json`): the committed school/conference registry.
  Append-only; audited aliases (Miami → Miami (FL), App State, Sam Houston, UL Monroe, Independent → FBS Independents).
- **Filing** (`filing.py`): every acquisition path files through `FilingService`; typed lifecycle operations cover
  announced game, kickoff change, result, ranking release, playoff selection, coaching change, transfer, finding.
- **Importers** (`importers.py`): file the repository's existing knowledge. Invalid source rows are held in the run
  receipt for review, never filed as facts.
- **Publication** (`publish.py`): writes `facts.json`, `catalog.json`, `research.json` and `manifest.json` as one
  generation, reads them back, checks every hash, then records the generation. Essential facts never wait for
  analytics. The shared next-game selector and the structured CFP round are decided here, once.
- **App** (`web/src/knowledge.ts`): fetches one verified generation and adapts it into the shapes every destination
  already reads. If no generation is published (or a hash does not match), the app uses its existing files unchanged.
- **Recovery** (`recovery.py`): backup with manifest, verified restore (tamper detection), portable JSONL export.
- **Parity** (`parity.py`): rebuilds the frozen engine's input from the catalog and runs the unchanged report build.
- **Acquisition** (`acquisition.py`): the ten-stage process every new source or proposed knowledge entry goes through
  before anything is filed as knowledge (`KNOWLEDGE-ACQUISITION.md`). It files into the existing cabinets; it is not a
  second store.
- **Program intelligence** (`program_intelligence.py`): one file per FBS program built from filed records, published as
  `programs-<generation>/<id>.json` by `build --publish`/`intake` and shown in Teams › Team Profiles › Historical
  Intelligence (`web/src/ProgramFile.tsx`). It shows nothing unless the file is in a verified generation.
- **Studies** (`investigations.py`, `priority_studies.py`): registered research questions with full protocols, filed as
  findings, null results or blocked questions.

## Commands

```
export PYTHONPATH=src
python -m cfa_knowledge build --root build/knowledge --publish web/public/knowledge   # ~12 s; deterministic fingerprint
python -m cfa_knowledge verify --root build/knowledge
python -m cfa_knowledge coverage --root build/knowledge        # docs/knowledge/CABINET-COVERAGE.md
python -m cfa_knowledge backup --root build/knowledge --to <empty dir>
python -m cfa_knowledge restore --from <backup> --to <empty dir>
python -m cfa_knowledge export --root build/knowledge --to <file.jsonl>
python -m cfa_knowledge registry                               # extend the organization registry (append-only)
```

`build/knowledge/` and `web/public/knowledge/` are generated and ignored by Git.

## Tests

```
PYTHONPATH=src python -m pytest tests/knowledge -q            # kernel, lifecycles, recovery, ChatGPT Work proof contracts
node web/tests/knowledge-unit.mjs                              # needs web/public/knowledge (build above)
node web/tests/knowledge-propagation.mjs                       # needs web/dist (npm run build) and build/knowledge
node web/tests/program-file.mjs                                # same; five widths, four programs, fails closed
CFB_TEST_LIMIT_SECONDS=900 python -m pytest -q tests/knowledge/history_acceptance.py   # full build, studies, ~8 min
python scripts/knowledge_traceability.py                       # regenerates the matrix and REQUIREMENT-ASSESSMENTS.md
```

## Rules that keep it trustworthy

- Never edit a version, an alias decision or a generation; append a new version or a control event.
- Never mint a person from a name alone; never fill an empty drawer with estimates. Unknown stays unknown.
- Synthetic fixtures carry provenance `synthetic` and are labeled wherever they appear.
- Restricted source bytes are never published; evidence objects are metadata and hashes only.
- The incumbent engine (model.py, pipeline.py, predictions.py) is untouched and hash-guarded.
