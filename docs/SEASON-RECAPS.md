# School season recaps

Owner requirement, 2026-12-24. Every supported FBS school has a compact Season Recap on its Teams page (Overview), with
a season selector (2017 to the current season).

## What is compared

| Perspective | Expectation | Source |
|---|---|---|
| Preseason | Expected regular-season wins and margin from the model's preseason ratings | Current season: the published season priors. 2017–2024: retrospective carry-over prior (0.9847 + 0.4569 × previous final rating) |
| In season | Projected regular-season wins after every week | Recalculated from the results available at each point; plus the archived pregame forecasts (results versus forecast) and, from 2026-12-24, the dated ledger of published projections |
| Program history | The school's regular-season win rate over its previous five seasons (2020 excluded, at least three seasons) | Archived regular-season results |
| Actual | Regular-season record, average margin, relative quality (rank by model rating) and schedule difficulty | Published report and archived results |

The postseason (bowls and CFP) is reported separately and never changes the regular-season verdicts.

All model numbers come from the incumbent's own `ratings.calculate_ratings` and `predictions.predict` with default
settings. The 2026 rebuild reproduces the published final ratings to rounding (a test enforces it). Nothing is fitted,
weighted or changed. Recalculated expectations are labelled as such; only archived forecasts are called archived.

## Verdicts

A perspective says **better than**, **worse than** or **in line with** its expectation from its own probability:
better when a record at least that good had at most a 16% chance (about one standard deviation), worse when a record
at least that poor had at most a 16% chance. The preseason uses the exact distribution of wins implied by the game
probabilities; program history uses a binomial at the past win rate. The headline is a fixed rule over the available
verdicts, with no weights: successful (some better, none worse), disappointing (some worse, none better), mixed, or as
expected. A season still in progress has no verdict.

## Context, not causes

Head-coach continuity, in-season head-coach changes, roster retention, returning production (PPA share) and transfer
counts come from the verified team-level personnel records. They are shown as context with an explicit statement
that no study attributes the result to them. Injuries and availability are not recorded and stay unknown. A missing
value is shown as missing.

## Reserved sample

2025 weeks 6–14 (R-2025-W6-14) are a reserved validation sample. The 2025 recap shows results and program history; model
expectations are withheld, and a test confirms that no 2025 rating or prediction is calculated.

## Operations

- `python -m cfb_analytics.season_recap --season <season>` runs in every data refresh. It writes
  `web/public/season-recaps/<season>.json` only when the content changed, appends one line per day to
  `data/season-recaps/ledger-<season>.jsonl` (earlier lines are never rewritten), and updates `index.json`.
- When the national championship is final, the season is written once with `archived_at` and never rebuilt.
- `--history` built the archived 2017–2025 seasons from `research/v8/team-games` (no provider calls).
- Tests: `tests/test_season_recap.py`; browser acceptance `web/tests/season-recap.mjs` (Android, 390, 1536).


## Verified regular-season input (issue #251)

The current-season recap reuses the season report's official-results readiness gate and retained
schedule. Verified official finals from the existing rapid inbox can complete pending games without
a CFBD request. Conflicts, overdue results, or an untrustworthy schedule retain the prior recap
without advancing its timestamp; the recap index exposes incomplete input status. The recap records
the retained snapshot date and the applied official finals with confirmation tier and publishers.
This is the regular-season input integration only: season-specific roster/prior ingestion, postseason
completeness, archive corrections, and dated personnel/expectation refinements remain separate work.
