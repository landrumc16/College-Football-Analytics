# Analytical inputs, integrity and operational measurement

Owner decisions, 2026-12-30 ("Independent Data Acquisition — Development Authorization"). The rating model, its
methodology and `model.py`, `pipeline.py` and `predictions.py` are unchanged. These decisions govern which results
it reads and when.

## Conflicting final scores

CFBD does not decide the ratings score when it disagrees with an independently verified official final.

| Situation | Ratings read | Disclosure |
|---|---|---|
| CFBD agrees, or there is no independent verification | CFBD's score | — |
| CFBD disagrees with an undisputed two-official-source final, under review or not yet recorded | The independently verified score | "Provisional rating inputs" in the data-freshness panel, naming the game; forecasts issued meanwhile are marked `ratings_inputs_provisional` |
| The independent verification is itself disputed (a later official report differs) | CFBD's score | Listed as an unresolved conflict |
| Review closed: CFBD revised to the official score | The agreed score | — |
| Review closed: two official publishers revised to CFBD's score | CFBD's score | — |

- **Code:**
  - `analytical_inputs.apply_reviews` runs in the refresh just before the build, with no CFBD call.
  - Activation is in `operations/analytical-inputs.json`.
- **Automatic recalculation:** the rapid publication dispatches a CFBD-free refresh when a review opens or closes (`independent_results due`).
- **Validation:** `tests/test_analytical_inputs.py` runs the complete lifecycle. It includes two report rebuilds on production data:
  - with a disputed final, the ratings change and the game is disclosed;
  - resolved to CFBD's score, the published ratings are reproduced exactly.

## Incremental recalculation

An FBS game more than five hours past kickoff without a verified result no longer stops the official-results
recalculation.
- The game is left out, never invented, and named in `data_freshness.missing_games`.
- The outputs are marked provisional.
- The game is included automatically when its verified final arrives: the rapid publication dispatches the refresh.

Every other blocker still blocks: conflicting finals, a CFBD disagreement in the fallback path, an outdated schedule.

**Historical validation before activation** (`scripts/incremental_recalculation_validation.py`, output
`research/retrospective/incremental-recalculation-2017-2025.json`):
- **Sample:** 540 sampled omissions, 2017–2025 regular seasons, weeks 3–13 (2025 weeks 1–5 only; R-2025-W6-14 untouched).
- **Method:** the incumbent's own functions.
- **Pre-declared criteria:**

| Criterion | Result |
|---|---|
| Provisional ratings closer to full-information ratings than keeping the old ratings, in at least 90% of cases | 100% of cases. Mean next-week forecast difference from full: 0.05 points provisional, 1.43 points stale |
| Provisional accuracy no worse than keeping the old ratings | Next-week MAE: 12.80 provisional, 12.96 stale, 12.80 full |
| Adding the missing result reproduces the full ratings exactly | Yes |

For the teams in the missing game, the next-week difference from full is 1.07 points provisional against 1.55 stale.

## Score-driven and statistics-driven updates

- **Score-driven:** team records, standings, the bracket, ratings, rankings and projections need only final scores.
  They update from verified results: independent verification, CFBD-free recalculation, incremental recalculation.
- **Statistics-driven:** offense and defense statistics, success rate, EPA and drive metrics follow CFBD's statistics.
  They keep their own date in the data-freshness panel ("Detailed team statistics").
- Scores published since then never make detailed statistics look current.

## Historical data integrity

`python -m cfb_analytics.data_integrity` runs in the existing statistics refresh. It reads raw play-by-play from the
private store and writes `research/retrospective/data-integrity.json`. Neither source is assumed correct: each
finding is classified, and each check says whether it touches a ratings input.

| Check | Classification | Ratings input | 2016–2026 |
|---|---|---|---|
| Teams' rows disagree on the score | source inconsistency | yes | 0 |
| CFBD final differs from an independent official final | conflict | yes | 0 |
| Drive scoring totals exceed the final score | source inconsistency | no | 475 team-games |
| Both offenses' drive time under 45 minutes | source inconsistency | no | 320 games, 2019–2020 mostly |
| No play-by-play / no drives | source inconsistency | no | 50 / 50 team-games |
| Plays without EPA values | source inconsistency | no | 1,598 team-games |
| Raw play-by-play at least 5 plays short of CFBD's drive records | source inconsistency | no | checked when the private store is available |

**Effect:** no finding affects a ratings input, so prediction accuracy is not affected. The others affect research
metrics derived from drives (points per drive, red zone, tempo, possession) and EPA. The integrity report lists every
game, so those studies can exclude or flag them.

Definition differences, which are not errors, are listed in the report and in `docs/BOX-SCORE-SOURCES.md`.

### Study exposure (2026-12-31)

`python -m cfb_analytics.lab.runner quality` runs in the weekly research laboratory and checks every registered study
against these findings. For each study it records:
- the metrics the study relies on;
- the affected team-games and team-seasons in the seasons it reads;
- the definition differences that apply;
- any open score conflict.

Most findings are small: 1,280 of the 1,598 EPA findings are a single play without a value. So each count is given in
full and at *material size*, meaning at least 5% of a game's plays lack EPA, or drive points exceed the final by a
touchdown or more. A study is materially exposed when at least 1% of its team-games carry a material-size finding.
Output: `research/v10/data-quality-exposure.json`.

A materially exposed study gets a versioned sensitivity re-run in `research/v10/sensitivity/`. The re-run excludes
every game whose pregame features rest on such a finding. The registered result is never changed, and
`runner check` still reproduces it byte for byte. Each exposed study is also filed in the Knowledge Library.

| Study | Material-size team-games | Sensitivity re-run (1,575 of 5,815 games excluded) |
|---|---|---|
| R2 Opponent-adjusted measures | 388 of 19,068 (2.0%) | Still supported. Measures passing: success rate, explosiveness, rush success rate (originally also EPA and pass success rate). 2026 replication: none (originally EPA, success rate, explosiveness) |
| R3 Upset characteristics | 388 (2.0%) | Still supported. Excess-upset bands 60-90% unchanged; the 50-60% band drops out; "underdog forces more turnovers" joins "underdog more explosive" |
| R15 Combined measures (prospective) | 388 (2.0%) | Not run: awaiting 2027 data |
| R1, R4, R6 (EPA-based) | 118 (0.6%) | Below threshold |
| R5, R7–R14 (results-based) | 0 | Not exposed: no score finding |

**How to read the re-runs.** Excluding 27% of games lowers statistical power. A measure that loses support is
therefore *sensitive to the affected records*; that does not show the original is wrong. Any study that cites R2's
EPA or pass-success-rate result, or R3's 50-60% band, should state that dependence.

For a single metric, `data_integrity.limitations(metric, report)` lists the affected team-games to exclude or flag.

**Why these thresholds (2026-12-31).** They separate the dominant trivial case from records that can move a game's
figures. They are not tuned to a study's result.
- **EPA, 5% of a team-game's plays.** 1,280 of the 1,598 EPA findings are one play, out of roughly 50 to 70 per
  team-game. One missing value changes a game average by about 1/60 of one play's value, well inside ordinary
  game-to-game variation. At 5%, three or more plays are missing, and the gap is a pattern rather than an isolated
  record. 68 team-games meet that rule.
- **Drive points, a touchdown (7 points).** Smaller excesses are mostly a field goal or a try (1 to 3 points: 162 of
  475). A touchdown or more means a scoring drive is miscounted, which changes points per drive and red-zone figures
  for that game.
- **1% of a study's team-games.** About 190 team-games per study, well above the few games that random record errors
  could move.

**Robustness, checked at a looser rule (2% of plays, 3 points) and a stricter one (10%, 14 points):**
- R2, R3 and R15 are materially exposed under all three rules.
- R1, R4 and R6 become exposed only under the loosest rule (2.9%).
- At that loose rule, R1 and R6 were re-run without 2,185 games. Both keep their null results: R1's holdout change is
  -0.012 points RMSE against -0.015 originally; R6 is unchanged.
- R2 re-run at the loose rule stays supported. Which measures pass shifts between versions, but success rate and rush
  success rate pass in all three. So "some adjusted measures add value" is robust, and the exact list is not.
- The standard-rule versions are committed. The loose-rule checks are reproducible with `data_quality.sensitivity`
  after changing `SEVERE`.

The limitation is published wherever an exposed conclusion appears: in each study's limitations on Research
(`lab.runner.data_quality_notes`) and with the R3 evidence in national intelligence.

## Independent discovery

The collection order: discover independently, verify, supplement with CFBD, catalog permanently, distribute.

**Sources today:**
- free official school and conference calendars;
- the College Football Playoff;
- the Records Room's official archives.

**Independence rules** (`ai_research.family`):
- syndicated copies of one report count once (AP syndicators; ESPN mirrors; CFBD is ESPN-derived);
- attributed AP stories count as AP.

**Answered (2026-12-31):** a school calendar and its conference calendar share one entry. The conference republishes
the member's own schedule entry. Independence now counts original entries (`docs/SCORE-CONFIRMATION.md`, "Source
independence"), and the classes are in the source register.

**Other sources investigated:**
- **Bowl organizations' sites and established news organizations:** outside this session's network allowlist, or reachable only through paid search or LLM services. No expense is authorized, so they are not added.
- **NCAA.com:** research-only.
- **collegefootballplayoff.com:** already read for rankings and the bracket.

## Operational measurement

`python -m cfb_analytics.independent_results metrics` reads production records only. Each measure is labelled
`measured` or `not_yet_observed`.

Measured on December 30, 2026, over the 48 finals in the rapid-results feed:

| Measure | Value | Status |
|---|---|---|
| Finals first reported by official sources | 48 of 48 | measured |
| Independently verified by two official sources | 1 (Louisville at Auburn) | measured |
| Official and CFBD scores compared | 17 of 17 agree (0% disagreement) | measured |
| Final whistle to publication (14 days, 5-minute target) | 11 of 29 within 5 minutes, 7 late, 2 unbounded, 9 unmeasured | measured (latency ledger) |
| Independent lead over CFBD | — | not yet observed |
| Verified result to analytical update | — | not yet observed: the regular season ended before activation |
| CFBD quota saving | — | not yet observed: no watcher run since #296 |
| Historical completeness | see the integrity table | measured |
