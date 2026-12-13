# Preregistration: coaching and program persistence beyond statistical expectation

Committed before the analysis script (`coaching_intelligence.py`) exists. Date: 2026-12-13.

## Question

Do some programs (and so, plausibly, their coaching) systematically beat or miss the expectation that season-to-date
performance implies? Or are their deviations noise?

- A persistent deviation would be evidence of something ratings miss: preparation, game management or in-game adjustment.
  It would *not* show which of those.
- Coach identities are not in our data. CFBD `/coaches` waits for the 2027 quota reset. So the confirmatory tests here
  are at **program-season** level, and individual coaches are described only for the twelve CFP programs.

## Measures

- **Margin residual:** actual margin minus the matchup-dynamics expectation (1.47 + 1.37·d + 1.77·[home], fitted on
  2016–2020 non-rematch games), from each team's perspective.
- **Program-season residual:** the mean over a team's FBS games in a season. Requires at least 6 such games.
- **Finishing:** a team's close fourth-quarter success rate minus its overall success rate, over the season. Requires at
  least 20 close-late plays.

## Tests

| Test | Prediction | Development pairs | Validation pairs | Practical threshold |
|---|---|---|---|---|
| **C1. Residual persistence** | Season-t program residual predicts season t+1: OLS slope > 0 | t = 2016–2019 | t = 2021–2024 | 0.2 |
| **C2. Finishing persistence** | Season-t finishing predicts season t+1: slope > 0 | Same | Same | 0.2 |

- The 2020 → 2021 pair is excluded because of the shortened 2020 season.
- 2025 → 2026 is descriptive only.
- BH at q = 0.05 across C1 and C2 on validation; 95% bootstrap intervals, seed 20261213.
- **Interpretation:** a slope near 0 means deviations from expectation are mostly noise at program level. Inconclusive
  does not mean no effect.

## Descriptive only: the twelve CFP head coaches

Head-coach tenures come from the public record, labelled [P]. During each tenure, the profile describes:
- mean residual;
- residual in the game after a loss and after a win;
- residual as a clear underdog (expected margin ≤ −7) and as a clear favourite (≥ +7);
- residual after 13 or more days' rest;
- finishing;
- same-season rematch results.

No ranking of coaches is claimed, and no number is changed.
