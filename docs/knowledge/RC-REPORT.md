# Master Knowledge Architecture — foundational construction, second pass (release candidate)

Status: **nonproduction release candidate on `foundation/knowledge-architecture`** (includes `main` through `b83632c6`).
Nothing is merged, migrated or deployed. Production still publishes from the existing files. Merging or migrating
needs explicit owner approval at a tested SHA. Version 10 maintenance (PR #145, CFP round labels) is kept separate and
untouched.

## What this pass delivered

| Directive | Delivered | Evidence |
|---|---|---|
| P1 Fill the cabinets | 50,629 records in 12 of 15 cabinets, 38 of 162 types. Seasons 2016–2025 (8,635 games), memberships, season records, weekly and final polls, per-game team statistics 2016–2026, derived metrics, coaching/continuity/recruiting measures, retrospective evaluations, conference projections, program context, venues. Reconciled with original sources: records 1,310/1,310 by identity; 3 documented score conflicts reproduced and filed as open cases; poll placements 174/177 agree, the rest classified; 2014–2015 recorded as an archive gap | `historical-migration.json`, `CABINET-COVERAGE.md`, `tests/knowledge/history_acceptance.py` |
| Determinism | An independent rebuild of the full catalog reproduces fingerprint `4cf59b833cde…` exactly (50,629 records) | `cabinet-coverage.json`, `analytical-parity.json` |
| P2 Analytical parity | All 9 production steps rerun in a tree holding only code plus the 345 inputs rebuilt from catalog records: inputs and outputs byte-identical, no reads outside the tree | `analytical-parity.json`, `engine-inputs.json` |
| P3 Universal filing | Each acquisition mechanism's artifact (CFBD games and postseason, polls, CFP selections, rapid results) files through one intake with run receipts. Corrections, stale snapshots, same-time conflicts, retries, interruptions, missed runs and season transition are handled | `src/cfa_knowledge/intake.py`, `tests/knowledge/test_intake.py` (9 tests) |
| P4 Application acceptance | The five named suites run every existing assertion twice: against existing files and against a Records Room generation filed by the real importers from catalog-format fixtures | `web/tests/knowledge-fixture.mjs`; suite results below |
| P5 Sources and permissions | Zero-cost-first plan per empty cabinet; CFBD terms verified; nothing acquired | `SOURCE-EXPANSION-PLAN.md` |
| P6 Reliability | $0 harness from artifact write to independent public readback: 24/24 events correct, all within 5 minutes (p95 2.8 s), final state intact | `operational-reliability.json`, `tests/knowledge/reliability_acceptance.py` |
| P7 Separation | No V10 maintenance change, no revert, no merge | — |

## Defects found and fixed in this pass (all branch-only)

1. **A lagging snapshot could withdraw a confirmed final** (found by the reliability harness). A CFBD postseason
   refresh that had not yet caught up with a rapid result filed the game as not completed. Intake now holds such a
   row for review and keeps the final; regression test added.
2. **Full-history publication crashed** (found by `knowledge-propagation`): historical membership rows carry no
   `program_id`. Publication reads only current-season memberships; a full-build publication test was added.
3. **The visitor's index grew with the archive** (found by `mobile-smoke`): full history made `catalog.json` 26 MB and
   the PWA reload timed out. The index now counts every record but lists only the current season and season-less
   records (12,228 of 50,629; 6.2 MB); research no longer embeds whole forecast-archive documents. The Records Room
   says so. Size bound added to the acceptance test.
4. **Empty postseason in the Records Room still showed the section**: fixed in `nextGame.ts`.
5. `historical-migration.json` now writes sorted keys so identical builds produce identical bytes.

## Tests actually run (working tree committed with this report)

| Check | Result |
|---|---|
| Full Python suite (`pytest -q`) | 1,351 passed, 2 skipped (198 s; guard unchanged) |
| `tests/knowledge` | passed (see final run below) |
| History acceptance (explicit, `CFB_TEST_LIMIT_SECONDS=900`) | 11 passed, including full-build publication |
| Reliability acceptance (explicit, `CFB_TEST_LIMIT_SECONDS=600`) | 4 passed |
| `npm run build` | passed; guarded `style.css` and `editorial-polish.css` byte-identical to main |

### Browser suites, local CI-equivalent staging (v5-acceptance staging steps reproduced)

Both builds were staged identically and the whole `web/tests` set run on each.

| Result | Suites |
|---|---|
| Pass on this branch, both modes where applicable | poll-rankings, postseason, team-next-game, favorite-next-game, official-selections, table-usability, knowledge-unit, knowledge-propagation, mobile-smoke (5 widths + Android Chrome PWA install/update/offline/recovery), school-search, offense-defense, market-analysis, market-calculator, prediction-explanations, stat-explanations, strength-scores, v6-scenarios, v6-browser, fast-results, historical-publication, all unit suites |
| Fail identically on `main` 792678af and this branch | accessibility-pass-d, team-briefing, team-outlook-freshness, device-profiles (need team-intelligence.json, which CI stages only for those steps); beta-analytics (consent dialog needs the CI analytics configuration); editorial-home and editorial-polish (staging-dependent sections; CI phase); model-projections; favorite-defaults; adversarial-reliability (`comparison-empty-same-and-repeated` on both) |
| Fails on main only | poll-rankings (this branch's updated suite passes) |

- Home two-screen height: with the Home briefing staged (production-like) both builds exceed the 1,688 px guide
  (main 1,731–1,733 px); the owner treats the height as a guideline. Not changed.
- Before CI staging was reproduced, Scenario Explorer suites failed on the branch only. The cause was a stale local
  `season-report.json` that did not match the committed scenario snapshot, not code.

## Limitations

- Not production: no migration, deployment or merge.
- Latency: the harness measures this repository's chain after an artifact exists. Provider availability, scheduler
  start delay and Pages deployment are not measured; the production 95%/5-minute figure stays unknown.
- Mechanisms still write their JSON artifacts; intake reads them. Calling filing directly from each workflow is a
  production-transition step.
- Coaches, players, recruits as individuals, professional outcomes, schemes and media remain empty: no approved source.
  CFBD endpoints for them are unconfirmed and its terms grant no rights to names or likenesses.
- 2014–2015 seasons are not in the retained archive.
- The browsable index lists the current season only; earlier seasons are counted and filed, not listed.
- Installed-PWA acceptance used Android Chrome emulation; no physical device.
- Evidence objects hash the repository files they document; a build taken while browser suites have rewritten tracked
  screenshots records those transient bytes. Builds for evidence must run on a clean tree (as this one did).

## Production-transition requirements

1. Owner review of this RC and the preview; approval of migration step 1 at a tested SHA.
2. CI run of every browser suite on that SHA with the generation on (local results above are not CI).
3. Parity re-run at that SHA (inputs and all 9 outputs byte-identical).
4. Workflows file through intake in production; the latency ledger records real events (source time, filing time,
   public readback) before any 95%/5-minute claim.
5. Owner decisions: Home height guideline; publishing coach and player names (CFBD §8); recruiting upstream rights.
6. Rollback: the app already falls back to the existing files when no verified generation is present.
