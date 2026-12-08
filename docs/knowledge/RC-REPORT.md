# Master Knowledge Architecture — foundational construction, fourth pass (release candidate)

**Status: a nonproduction release candidate on `foundation/knowledge-architecture`.**
- Nothing is merged, migrated or deployed. Production still publishes from the existing files.
- Merging, migrating or starting any transition stage needs your explicit approval at a tested SHA.
- Version 10 maintenance (PR #145) is kept separate and untouched.
- No source was acquired, no message was sent, and no paid service or storage was used.
- The frozen engine (model.py, pipeline.py, predictions.py) and the approved stylesheets are unchanged.

The third-pass report is preserved in the branch history (commit `0173b5c8` and earlier).

## What this pass delivered

| Directive | Delivered | Evidence |
|---|---|---|
| **P1** Model-projections failure | **Outdated expectation, not an app defect.** After the conference championships, Texas Tech has no remaining regular-season games but does have a bowl game. The app correctly says "No remaining regular-season games match this selection." The test now derives the expected text from the postseason data. The original requirement (an honest empty state) is preserved | `web/tests/model-projections.mjs` |
| **P1** Browser steps with the generation active | The controlled-stage tests now withhold the live generation, as they already withheld other live files. Every browser step passed locally with the generation staged (list below) | `web/tests/season-stage.mjs` |
| **P1** Parity at the final catalog | 345 engine inputs and 9 outputs byte-identical, rebuilt from 50,970 records | `analytical-parity.json` |
| **P1** Android and preview | Steps updated for compressed partitions. The preview was updated to this pass's generation and checked | `ANDROID-PWA-ACCEPTANCE.md`, preview below |
| **P2** Operational transition | Four stages: dormant (the default, failing closed), parallel, observation and active. Seven timestamps are measured per item, each tagged with its origin. An activation gate lists the blockers. A rehearsal was run on the production ledger's 10 actual games. **Nothing is executed in production** | `transition.py`, `TRANSITION-PLAN.md`, `transition-rehearsal.json` |
| **P3** Football knowledge | Library grown from 83 to **313 entries** across all twelve named areas, with 195 acyclic relations. 56 entries await a citation and 13 are hypotheses. No team-specific schemes, player evaluations or invented history | `football-concepts.json`, `FOOTBALL-EXPERTISE-FRAMEWORK.md` |
| **P4** Permissions | Complete CFBD request **for your review, not sent**: recipient verified in their terms §14, subject, seven questions. Also an NCAA.com usage review and a source-alternatives investigation. Facts, copyright, contract, trademark and likeness are assessed separately | `CFBD-PERMISSION-REQUEST-DRAFT.md`, `NCAA-COM-USAGE-REVIEW.md`, `SOURCE-ALTERNATIVES.md`, `PERMISSION-REGISTER.md` |
| **P5** Institutional research | Four new studies, eight in total. Each has controls, a 95% interval, alternative explanations and an independent replication on 2016–2020 vs 2021–2025. One new null result is preserved. No methodology change | `investigations.py`, table below |
| **P6** Storage | Size per generation cut from **187 MB to 29 MB**; two generations share storage and need 32 MB. Each filing uploads only the partitions it changed | `STORAGE-EFFICIENCY.md`, `index-scale.json` |
| **P7** Requirements | Updated against all 104 requirements, with a blocking dependency named for every one of the 48 not yet implemented | `requirements-traceability.csv`, `REQUIREMENT-DEPENDENCIES.md` |

## Storage (P6)

**Why the index was about 187 MB:** repetition. Each record's listing row was repeated under every word, school-decade and season it was filed under, and field names and identifiers repeated on every row. The text compressed 6.5×.

**What changed:**
- **Index schema 2.** Every partition is stored as deterministic gzip and verified twice: the stored bytes against `sha256`, and the decoded JSON against `raw_sha256`.
- **Shared, content-addressed parts** (`parts/<aa>/<sha256>.json.gz`). Retained generations share unchanged partitions, and partitions no generation names are pruned.
- **Download per question:** the bytes for one question fell by the same factor, and a question still opens 1–10 partitions.

| Dataset | Before | After |
|---|---:|---:|
| Real catalog, one generation | 186.8 MB | 28.9 MB |
| Two retained generations | 373.6 MB | 32.4 MB |
| 1,000,000 synthetic records | 1,823 MB | 111 MB |

**Considered but not done:**
- **Compact keys:** they would save only 5.7% after compression.
- **Row references:** they would cost an extra fetch per question.

## Transition rehearsal (P2), on actual events

| Segment | Items | Median | Clock |
|---|---:|---:|---|
| Kickoff → source available | 3 | 3 h 49 min | actual |
| Source available → detected | 3 | 126 s | production |
| Validated → filed | 10 | 0.008 s | local |
| Filed → published | 10 | 0.25 s | local |
| Published → independent readback | 10 | < 0.01 s | local |

- **Objective (95% within 5 minutes): unknown.** No production chain is complete.
- **The ledger's gap:** 3 of its 12 items record availability and 7 record publication, but none records both.
- **Comparison rule:** segments that mix a production time with a local time are excluded rather than compared.
- **Representative evidence** requires 100 games, 6 ranking releases, 6 game days, 3 Saturdays and a 40-game day. The rest of the 2026 season cannot supply that, so activation evidence realistically comes in the 2027 season.

## Institutional research (P5)

| Study | Controlled estimate (95% interval) | Replication (2016–2020 and 2021–2025) | Verdict |
|---|---|---|---|
| Pace and scoring | r = 0.162 (0.104 to 0.221) | 0.107 (n 630) and 0.134 (n 664) | Supported |
| Turnover margin persistence | Year-to-year r 0.195 vs yards per play 0.518; difference 0.323 (0.257 to 0.387) | Difference 0.333 (n 499) and 0.314 (n 640) | Supported: turnover margin is far less persistent |
| 2023 clock rule and plays per game | −2.72 plays, but a placebo period shows −2.59; beyond trend −0.13 (−2.42 to 2.36) | — | **Null result, preserved** |
| Explosive-play margin | r = 0.216 (0.195 to 0.237) | 0.244 (n 3,596) and 0.188 (n 3,943) | Supported |

Together with the four third-pass studies, eight investigations are filed in RS with inputs, digests and limitations. These are research evidence, not authorization to change the protected prediction methodology.

## Tests actually run (this pass)

| Check | Result |
|---|---|
| Full Python suite, local (`pytest -q`, guard unchanged) | 1,361 passed, 2 skipped in 283 s |
| `tests/knowledge` | 52 passed (after schema 2), then the new transition tests |
| Acceptance modules | history plus drill 16 passed (489 s); index 9 passed; transition 4 passed (29 s) |
| Full catalog rebuild | 50,970 records, verified; publish readback verified; coverage regenerated; parity all true |
| Browser with the generation staged, local | prediction-explanations, postseason, official-selections, favorite-next-game, team-next-game, editorial-home (controlled), market-calculator, market-analysis (controlled), stat-explanations, team-briefing, accessibility-pass-d, PWA assets and poll snapshot, model-projections, knowledge-propagation, knowledge-unit, mobile-smoke, records-index-unit |
| Preview, local browser (decoded parts) | Generation verified; "Texas Tech 2016" returned 49 results, opened 3 partitions, no page errors |
| CI | Reported with the final tested SHA in the delivered RC summary |

**A CI finding fixed in this pass.** At `0173b5c8` the CI fast suite took 315 s, over its unchanged 300 s guard, after the transition tests were added. The catalog-building transition tests were moved into `transition_acceptance.py`, which the Records Room workflow runs; the pure stage, report and gate tests stay in the fast suite. The guard was not changed.

## Preview

- **Link:** https://claude.ai/artifact/VZJ2d3KkTEMee7dU3w5Vic (private to you). It is updated to this pass's generation: 50,970 records, schema 2, shared parts.
- **One difference from a real deployment.** The preview host serves no binary archive type, so the preview carries the same parts decoded, as `.json`.
  - The app verifies them against `raw_sha256`, the same path it uses when a host decodes gzip in transit.
  - GitHub Pages serves the compressed files as the generation stores them.

## Recommendation

**Do not migrate yet. Approve stage 1 (dormant) when you are ready.** Stage 1 adds the code with nothing filed or published. Stage 2 (parallel filing) follows only with your separate approval. Activation must wait for:
- representative production evidence (realistically the 2027 season);
- a physical Android run;
- your approval at a tested SHA.

## Decisions for you

1. **Send the CFBD request?** It is complete and unsent. Before anything is sent, you choose the "From" address.
2. **Publishing person names:** yes or no. This decision, together with CFBD's reply, unblocks about 19 requirements.
3. **NCAA.com.** Choose option B (remove it from automated use, recommended), A or C, as a Version 10 maintenance item.
4. **The 2014–2015 CFBD backfill.** It uses terms the project already follows and stays within the free quota.
5. **A reviewer** for the concept library.
6. **Approve stage 1** of the transition, at a tested SHA.

## Remaining blockers

- **Production timing:** the source-to-public objective is unknown, with 0 complete production chains.
- **Android:** physical acceptance has not been run. The steps are prepared.
- **People and film:** person-level knowledge (F family) and film (G family) are blocked by permissions, not by engineering.
- **Citations:** 56 library entries await citations from hosts this environment cannot reach.
- **History:** the 2014–2015 seasons await the backfill go-ahead.
