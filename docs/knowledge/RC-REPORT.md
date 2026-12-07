# Master Knowledge Architecture — foundation release candidate

Status: **nonproduction release candidate on `foundation/knowledge-architecture`**, built on `main` at `792678af`.
Nothing here is merged or deployed. Production still publishes from the existing files. Merging or migrating needs
explicit owner approval at a tested SHA.

## What was built

| Handoff part | Delivered | Evidence |
|---|---|---|
| A. Records room | SQLite catalog with immutable versions, opaque IDs, 15 cabinets / 45 drawers / 162 types, audited identities, links pinned to versions, sources and grants, retrieval, hash-verified generations, backup/restore/export | `src/cfa_knowledge/`, `tests/knowledge/` (39 tests) |
| B. Existing knowledge | 6,897 current records in 11 of 15 cabinets, 28 of 162 types; deterministic rebuild (fingerprint `e68b343f2362…`) | `CABINET-COVERAGE.md`, `cabinet-coverage.json` |
| C. Lifecycles | 8 events (announced game, kickoff change, result, ranking, playoff selection, coaching change, transfer, finding), each 1.0–1.5 s from filing to verified publication, no analytics run | `lifecycle-demonstration.json` |
| D. Five destinations | Home, Rankings, Teams, Playoffs and Research read one verified generation; one filing reaches every destination that shows it | `web/src/knowledge.ts`, `web/tests/knowledge-propagation.mjs` |
| E. Expansion | 12 ordered steps; 1–7 need engineering time only, 8–12 wait for owner-approved sources | `EXPANSION-ROADMAP.md` |
| F. Operations | Keep GitHub Actions + Pages at $0; no hosted service; 95%/5-minute unproven | `INFRASTRUCTURE-RECOMMENDATION.md`, `operational-failure-register.json` |

Interactive preview (private artifact): the built app reading the catalog generation. The catalog browser is under
Research › Data Sources › Records Room.

## Analytical parity

`analytical-parity.json` (catalog fingerprint `e68b343f2362…`):

- **Input:** `data/cfbd-2026-games.json` rebuilt from catalog records is byte-identical to the committed file
  (SHA-256 `b50efa49…`, 1,094,419 bytes), including the one row held for review (invalid 16–16 tie, game 401907138).
- **Engine:** the unchanged `python -m cfb_analytics.report --season 2026`, run on the committed input and on the
  catalog-rebuilt input in scratch copies, writes identical outputs except the build's wall-clock `generated_at`.
- The frozen engine (`model.py`, `pipeline.py`, `predictions.py`) is unchanged and hash-guarded. Model outputs are not
  overridden by the catalog; only essential facts (postseason schedule, official field, polls) are.

## Migration and integrity

- `verify`: no problems; rebuilding from the repository gives the same fingerprint every time.
- Backup → restore into an empty directory → verify passes; a tampered object is rejected (`test_kernel.py`).
- Publication writes four files, reads them back and checks every SHA-256 before recording the generation. The app
  checks the same hashes with `crypto.subtle` and falls back to the existing files on any mismatch (knowledge-unit
  tamper test).
- Synthetic demonstration records carry provenance `synthetic` and are labelled wherever they appear.

## Tests actually run (on the working tree committed with this report)

| Check | Result |
|---|---|
| `pytest tests/knowledge` | 39 passed |
| Full Python suite (`pytest -q`) | 1,342 passed, 2 skipped |
| `npm run build` (tsc + vite) | passed; guarded `style.css` and `editorial-polish.css` byte-identical to main |
| `knowledge-unit.mjs` | passed: tamper rejection, official field and poll parity, Texas Tech next game, every school's next game equals the shared selector (82 schools) |
| `next-game-unit.mjs` | passed (legacy path) |
| `knowledge-propagation.mjs` | passed: kickoff change → Home card, Game Predictions, Teams card, Records Room (game version 2, dependent forecast *Update Pending*); AP release → Poll Rankings, Teams AP tile, Records Room; CFP release → Playoffs official comparison, Records Room |
| Preview in the artifact viewer | renders; Records Room shows generation 1 verified |

### Existing browser suites (same staging for all three runs)

| Suite | main `792678af` | Foundation, no generation (fallback) | Foundation, generation on |
|---|---|---|---|
| mobile-smoke | FAIL (backtest region not staged locally) | FAIL (same) | FAIL (same) |
| editorial-home | FAIL (Home 1,731px > 1,688px budget) | FAIL (same) | FAIL (1,763px) |
| official-selections | FAIL (Home 1,733px > budget) | FAIL (same) | FAIL (fixture conflict) |
| poll-rankings | PASS | PASS | FAIL (fixture conflict) |
| postseason | PASS | PASS | FAIL (fixture conflict) |
| team-next-game | PASS | PASS | FAIL (fixture conflict) |
| favorite-next-game | PASS | PASS | FAIL (fixture conflict) |
| table-usability | PASS | PASS | PASS (after the Records Room fix below) |
| editorial-polish | FAIL (needs the CI before/after phase) | FAIL (same) | FAIL (same) |
| team-briefing | PASS | PASS | PASS |
| school-search | PASS | PASS | PASS |

Reading the table:

- **Fallback equals main on all 11 suites.** With no generation published, the foundation behaves exactly like main.
- **Fixture conflicts (5):** these suites inject test data by intercepting the legacy files (`poll-snapshot.json`,
  `postseason-2026.json`, `season-report.json`, `dual-projections.json`). With a generation published, the app reads
  the catalog instead, so the injected fixture is ignored. They pass on the same build without a generation. Before a
  production migration they need catalog-format fixtures. They were not changed or weakened.
- **Genuine finding fixed:** the Records Room cabinet table had a button in each row, which made the shared table
  standard assume 58px rows and show 15 rows instead of 12. The cabinet filter is now a dropdown and the table passes.
- **Home height with the generation on:** 1,763px vs 1,731px on main at 375px. The catalog supplies the official seeds,
  so the next-game card reads "No. 10 Texas Tech at No. 7 Miami (FL)" where main shows poll ranks ("#8 … #5"); the seed
  label wraps to two lines at phone width. Main already exceeds the 1,688px budget; the owner's Home budget decision
  is still open.
- The failures shared with main come from local staging (backtest file, CI phase argument) or the Home budget.

## Known limitations

- Not production: no migration, no production deployment, no merge.
- Five existing browser suites need catalog-format fixtures before the knowledge path can be the production default.
- The 95%-within-5-minutes objective is unmeasured; catalog publication takes about 1 s, the rest is GitHub's.
- Installed-PWA acceptance of the knowledge path and five-width live acceptance have not been run.
- Coaches are not named (the source records only continuing/new/unknown); players, professional outcomes, schemes and
  media cabinets are empty because no permitted source exists. Unknown stays unknown.
- Texas Tech–Utah (Dec 31) is filed as a conditional quarterfinal from the official bracket; production's pair-only
  matcher excludes it. This is an intentional, documented difference.
- Dual projections show "Projection unavailable" for the first-round games with the staged data on both main and the
  foundation; not caused by this work.
- JavaScript grows by about 2.9 KB gzip; main is already over the historical budget in `beta-analytics.yml`.

## Acceptance required before any migration

1. Owner review of this RC and the preview; approval of roadmap step 1 at a tested SHA.
2. Catalog-format fixtures for the five suites above, then all browser suites green in CI with the generation on.
3. Five-width live acceptance and installed-PWA update/offline checks on the knowledge path.
4. Parity re-run at the tested SHA (input byte identity, engine outputs).
5. Owner decision on the Home two-screen budget.
