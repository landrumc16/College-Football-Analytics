# Independent final-score authority

Owner direction, 2026-12-30, with that day's correction: CFBD must not be a mandatory dependency for independently
verified final scores. Verified results come from authorized online sources; CFBD supplies comprehensive statistics
later and reconciles. The goal is independence from any single data provider.

## The lifecycle

| Step | What happens | Where |
|---|---|---|
| 1. Monitor | The event watcher reads the authorized free school, conference and NCAA calendars (robots.txt and crawl delays honoured, one fetch per calendar per round). | `official_feeds.py`, `ai_research.ResearchStep` |
| 2. Verify | The game identity must match the retained schedule: game ID, home, away, observed after kickoff. `ai_research.verify` grades the score across publishers. A single-publisher final is re-read every 3 hours for up to 7 days (at most 16 re-reads) until a second independent official publisher agrees. | `ai_research.verify`, `corroboration_due` |
| 3. Publish | Two independent official publishers stating the same final, with no conflict, make it **authoritative**: status `confirmed`, `verified_by: two_official_sources`, `verified_at`, publishers kept in `score_confirmation`. Labelled "Verified Final — Two Official Sources". A final with one official publisher stays `provisional`. | `rapid_results.transition` |
| 4. Update | Team records, standings and the postseason bracket move at once. For a regular-season final, the rapid publication dispatches a refresh with `independent_results=true`. That refresh makes **no CFBD request**: it applies the verified official finals to the retained snapshot and recalculates ratings and forecasts with the unchanged methodology, but only when every FBS game due a result has one. | `independent_results due`, `refresh.py` (`CFBD_WITHHOLD`), `official_results.py` |
| 5. Statistics | CFBD's comprehensive statistics come with the daily baseline refresh, not per game. The watcher spends no CFBD calls detecting an independently verified final. | `Watcher.adopt_independent_finals` |
| 6. Reconcile | CFBD's score is compared with the independent one. Agreement is recorded (`reconciliation.status: cfbd_agreed`). A difference is **not assumed correct**: the final becomes `disputed` (`cfbd_disagrees_under_review`, "Final Under Review — Sources Disagree"). The independently verified score stays shown, and every report is kept in `competing_evidence`. The official calendars are re-read on the same bounded schedule. The review closes only when the sources agree: CFBD reports the independent score (`cfbd_revised_to_independent`), or two official publishers report CFBD's score (`official_sources_agree_with_cfbd`, shown as corrected). Independent verifications, reconciliations and review evidence are archived permanently in `research/archive/rapid-confirmed`. | `rapid_results.review`, `export_confirmed` |

`python -m cfb_analytics.independent_results status` counts the published finals at each stage.

## Score verification is not statistical completeness

| | Provisional | Independently verified | CFBD reconciled |
|---|---|---|---|
| Score | Final, labelled provisional | **Authoritative** | Authoritative (CFBD's if it differed) |
| Sources | One official publisher | Two independent official publishers | Independent publishers + CFBD |
| `status` | `provisional` | `confirmed` | `confirmed` / `corrected` |
| Team records | Updated | Updated | Updated |
| Regular-season ratings and forecasts | Not recalculated | Recalculated without CFBD | Recalculated |
| Game statistics (`statistics_pending`) | Pending | **Pending** | From CFBD |

## Validation that is unchanged

- Only authorized sources are read; an URL alone never authorizes acquisition.
- News reports, aggregators or a single publisher never verify a final.
- A disagreement between publishers is a conflict and publishes nothing. A later different report against a verified
  final marks it disputed and never replaces it.
- A score that differs from one already shown is not verified in the same step; corroboration re-reads it.
- Ratings recalculate from official finals only under the existing `official_results.py` rules, and
  `model.py`, `pipeline.py` and `predictions.py` are unchanged.
- CFBD is never assumed correct against an independent verification; a disagreement is reviewed (step 6).
- A result never changes a pregame forecast (`postseason.preserve_forecasts`, the V9/V10 forecast archives).

## Evidence

- On the real Nov 28, 2026 slate (`scripts/rapid_acceptance.py`), 31 of 35 finals were stated by two official
  publishers. All 35 matched CFBD exactly, so under this lifecycle 31 would have been authoritative before CFBD.
- On Dec 30, the ACC and American calendars alone independently matched 8 of the 30 single-publisher postseason
  finals, with no disagreement.
- In a watcher simulation, a game due a result costs 10 CFBD detection calls over 20 minutes. Once it is independently
  verified, it costs none (`tests/test_independent_results.py`).

## Ratings during a dispute and with a missing result

Both are owner-approved as of 2026-12-30, and activated after validation. See `docs/ANALYTICAL-INPUTS.md`:
- while CFBD disagrees with an undisputed independent verification, the ratings read the verified score, disclosed as provisional;
- an unreported game no longer blocks recalculation: it is named and left out until it arrives.

## Detailed statistics

See `docs/BOX-SCORE-SOURCES.md`, the owner-authorized investigation of official conference box scores. Until the
owner approves a box-score source, CFBD remains the only source of comprehensive statistics. It is no longer a
dependency for final scores, team records or the ratings that use them.

Tests: `tests/test_independent_results.py`, `tests/test_score_corroboration.py`, `tests/test_rapid_acceptance.py`,
`tests/test_rapid_production_replay.py`.
