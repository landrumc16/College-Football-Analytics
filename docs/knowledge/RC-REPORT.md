# Master Knowledge Architecture — foundational construction, third pass (release candidate)

Status: **nonproduction release candidate on `foundation/knowledge-architecture`**. Nothing is merged, migrated or
deployed. Production still publishes from the existing files. Merging or migrating needs explicit owner approval at a
tested SHA. Version 10 maintenance (PR #145) is kept separate and untouched. No source was acquired and no paid
service was used.

## What this pass delivered

| Directive | Delivered | Evidence |
|---|---|---|
| P1 Foundational acceptance | A nonproduction CI workflow builds the full catalog, files through intake, checks parity, takes a backup, runs the acceptance modules, then on a **fresh runner** restores from the retained backup artifact, rolls back a labelled change and republishes; a third job runs the browser suites with the generation staged | `.github/workflows/knowledge-acceptance.yml`, `src/cfa_knowledge/drill.py`, CI results below |
| P1 Local vs actual reliability | Kept separate: the local harness measures the chain after an artifact exists; the production ledger is reported on its own, and source-to-public stays **unknown** because no production event carries both timestamps | `reliability-scope.json` |
| P1 Android | Physical-device steps prepared (install, update, offline, recovery, Records Room) for the owner or a tester; not executed | `ANDROID-PWA-ACCEPTANCE.md` |
| P2 Scalable retrieval | The app no longer downloads the records room. A generation holds a partitioned, hash-verified index (records, words, school × decade, cabinet × season pages); a question opens 1–10 partitions. Filters: cabinet, season and decade, school, free text, exact record id; related and referencing records open on demand | `src/cfa_knowledge/index.py`, `web/src/recordsIndex.ts`, `web/src/RecordsRoom.tsx`, `index-scale.json` |
| P3 Knowledge expansion | 50,728 records in 13 of 15 cabinets (46 of 162 types). New: first-party concept library (83 entries, SC and HI) and four cross-cabinet investigations (RS) | `CABINET-COVERAGE.md`, `cabinet-coverage.json` |
| P4 Permissions | Register of 12 sources separating facts, names, likeness, trademarks, copyright and contracts; CFBD person endpoints confirmed (not acquired); seven questions drafted for CFBD, **not sent** | `PERMISSION-REGISTER.md`, `CFBD-PERMISSION-REQUEST-DRAFT.md` |
| P5 Expertise framework | Domains, relations, evidence ladder and rules; no team-specific tactical evaluation, no named people | `FOOTBALL-EXPERTISE-FRAMEWORK.md`, `data/knowledge/football-concepts.json` |
| P6 Institutional research | Four reproducible investigations filed with question, run, inputs by cabinet, input digest, seed, result, contradictions, limitations and implication | `src/cfa_knowledge/investigations.py`, table below |
| P7 Simplicity | Plain Python and TypeScript; no new dependency or service | — |

## Scalable retrieval (P2)

| Dataset | Records | Partitions | Total | Largest question |
|---|---:|---:|---:|---:|
| real catalog, 50,728 public current records | 50,728 | 336 | 187 MB | 2.9 MB (1.55% of total) |
| synthetic, 250,000 records | 250,000 | 1,400 | 506 MB | 2.9 MB (0.57% of total) |
| synthetic, 1,000,000 records | 1,000,000 | 3,632 | 1,823 MB | 1.0 MB (0.06% of total) |

Bytes for one question stay flat as the archive grows; the larger datasets are synthetic, labelled in every payload
and never filed or published. Words that would post to more than 1,500 records are listed as "broad" rather than
posted, so the client asks for a narrower word or a filter instead of downloading a huge list. A browser test
asserts that finding and opening a record requests between 1 and 10 partitions.

**Size limit.** Each generation is about 190 MB of static files, and publication keeps two index generations. That fits
GitHub Pages' 1 GB site limit today, but an archive of roughly a million records (about 1.8 GB) would not; at that
size, partitions would need another static host or object storage. Gzip transfer is about one tenth of the raw bytes.

## Cross-cabinet investigations (P6)

All use only retained records; bootstrap intervals use 2,000 resamples with seed 2026; each run files its input digest.

| Question | Cabinets | Sample | Result | Filed as |
|---|---|---:|---|---|
| After a change of dominant head coach, does win percentage change differently from programs that kept their coach, once regression toward the mean is removed? | CO, HI | 1,092 season pairs | Residual difference −0.071 in win percentage (95% interval −0.098 to −0.042); unadjusted −0.036 | Finding |
| Is the share of last season's roster that returns associated with the change in win percentage? | PL, HI | 1,171 season pairs | r = 0.036 (−0.024 to 0.094) | Null result |
| Is mean recruiting grade associated with win percentage in the same season? | RE, HI | 1,310 team-seasons | r = 0.335 (0.283 to 0.384) | Finding (association, not cause) |
| How many points is home field worth between FBS teams, and was 2020 different? | GE | 6,961 games | Mean home margin +4.3 points; 2020 was 2.35 points lower (−4.14 to −0.45) | Finding |

Limitations are filed with each result: observational data; dominant-coach attribution per season; recruiting grades
from an upstream publisher and no schedule-strength control; the raw home margin is not adjusted for team strength
(home teams are often stronger); 2020 schedules were irregular. The possible predictive implications are recorded as
hypotheses only; **the protected prediction engine is unchanged**.

## Tests actually run

All local runs used this commit's working tree; CI results for the pushed commit are reported separately.

| Check | Result |
|---|---|
| Full Python suite (`pytest -q`, guard unchanged at 300 s) | 1,355 passed, 2 skipped in 237 s |
| `tests/knowledge` (kernel, intake, index, handoff contracts) | 52 passed |
| Acceptance modules (history 13, reliability 4, index 5, drill 3; explicit, raised per-test limit) | 25 passed in 596 s |
| Index scale (`python -m cfa_knowledge.scale`) | real catalog plus 250,000 and 1,000,000 synthetic records (table above) |
| Browser, local CI-equivalent staging, generation staged | `records-index-unit`, `knowledge-unit`, `knowledge-propagation` (1–10 partitions per question), poll-rankings, postseason, team-next-game, favorite-next-game, official-selections, mobile-smoke, table-usability passed |
| Preview smoke (published build, 390 px) | Records Room opened generation 1; "Texas Tech Miami" fetched 4 partitions; no page errors |
| CI Python model tests, `d9df58c7` (run 48086497958) | pytest 1,355 passed, 2 skipped in 250 s (guard unchanged); security and dashboard build passed. The first attempt failed in two Vite builds on npm's optional-dependency install bug (`@rollup/rollup-linux-x64-gnu`; no `web/` change since the last green run); a re-run of the failed jobs passed |
| CI Records Room acceptance, `d9df58c7` (run 48086497953) | **file-and-back-up passed** (full build, intake, parity, backup, 25 acceptance tests); **restore-and-roll-back passed** on a fresh runner from the retained backup artifact; **browser failed** at `model-projections` line 124, after the generation check, partitioned-index propagation, poll rankings, mobile/PWA journeys, editorial home, V6, market, strength, school search and Offense & Defense steps passed. The same assertion fails on current `main` (`d26498b4`) under identical local staging, so it is pre-existing and data-dependent (a "no remaining games" state after Selection Sunday), not caused by this branch. CI skipped the later steps; locally, postseason, official-selections, team/favorite next game and table-usability passed |

## Defects found and fixed in this pass (branch-only)

1. **Suite time budget.** Adding catalog-building tests pushed the CI Python suite to 343 s against the unchanged
   300 s guard. The catalog-building tests moved into explicit acceptance modules that the Records Room workflow
   runs; the fast suite now takes about 237 s. The guard was not changed.
2. A single school's index partition grew with history; it is now keyed by school and decade.
3. The browser propagation test read the detail panel before the on-demand fetch finished; it now waits for the
   chosen record.
4. An investigation's contradiction text was written before the data; it is now computed, and empty when signs agree.

## Production-transition recommendation

**Recommendation: do not migrate yet. Approve a staged transition after the blockers below are cleared.** The
foundation is ready for review as a nonproduction RC: the records room rebuilds deterministically, reproduces every
engine input and output byte-identically, restores from an independent backup, and serves the app in small verified
pieces. What it does not yet have is production evidence.

Suggested order, each step owner-approved at a tested SHA:

1. Merge the foundation code with the Records Room **off** in production (the app already falls back to existing
   files when no verified generation is present).
2. Let production workflows file through intake alongside today's files; record real source, filing and public
   timestamps in the latency ledger.
3. Publish the Records Room generation once two weeks of production ledger events meet the objective, and after a
   physical Android check.

## Remaining blockers

- `model-projections` browser suite fails on `main` and this branch alike (line 124, season-stage data); it needs a production-maintenance fix outside this pass before CI can run the later browser steps in one job.

- Production source-to-public latency: no production event has both timestamps; the 95%/5-minute objective is unknown.
- Physical Android PWA acceptance not run (instructions prepared).
- Person-level knowledge (coaches, players, recruits, professional outcomes) waits on CFBD's written answers and the
  owner's decision about publishing names. The draft questions need owner review before sending.
- **For owner review:** NCAA.com's Terms of Service prohibit reproducing or publishing its content. The existing poll
  pipeline lists NCAA.com among poll publishers; whether that use fits the terms should be reviewed.
- Dated historical events await citations from sources that could not be reached here.
- Hosting size at much larger archives (above).
- 2014–2015 seasons are not in the retained archive.
