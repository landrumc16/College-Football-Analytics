# Contextual factors and prediction errors, 2017–2025

_RETROSPECTIVE RESEARCH on replayed predictions, not pregame forecasts; factors use only pre-kickoff information; no model change._

Baseline: the historical walk-forward replay (carry-over priors), 6,877 games (regular season; 2025 weeks 6–14 reserved and excluded). Factors, directions and the replication rule were fixed before computing results (see the script). Discovery 2017–2021, confirmation 2022–2025. Signed error = actual minus predicted margin from the named side; intervals are 95%.

| Factor | Expected | Discovery mean (95% interval), games | Confirmation mean (95% interval), games | Verdict |
|---|---|---|---|---|
| Rest edge (13+ days vs 8 or fewer), rested side | >0 | -0.09 (-1.39 to +1.21), 612 | +0.86 (-0.75 to +2.47), 388 | not supported |
| Conference game, favourite | <0 | +2.07 (+1.44 to +2.70), 2,550 | +1.17 (+0.42 to +1.92), 1,689 | not supported; opposite direction replicated |
| Predicted margin 21+, favourite | <0 | +1.43 (+0.04 to +2.81), 621 | +2.80 (+1.35 to +4.24), 544 | not supported; opposite direction replicated |
| Neutral site, listed home team | 0 | +1.05 (-2.30 to +4.40), 101 | +0.89 (-2.60 to +4.38), 89 | replicated |
| After beating its prediction by 17+, that team | <0 | +1.57 (+0.59 to +2.54), 1,104 | +1.32 (+0.15 to +2.50), 750 | not supported; opposite direction replicated |
| Early season (3 or fewer games played) (discovery) | early MAE higher | early 14.36 (1,572) vs later 13.01 (2,346) | difference +1.35 (+0.68 to +2.03) |  |
| Early season (3 or fewer games played) (confirmation) | early MAE higher | early 14.07 (1,326) vs later 12.40 (1,633) | difference +1.68 (+0.94 to +2.42) | replicated |

## Reading

- **Rest edge (13+ days vs 8 or fewer), rested side:** not supported.
- **Conference game, favourite:** not supported; opposite direction replicated.
- **Predicted margin 21+, favourite:** not supported; opposite direction replicated.
- **Neutral site, listed home team:** replicated.
- **After beating its prediction by 17+, that team:** not supported; opposite direction replicated.
- **Early season (3 or fewer games played):** replicated.
- Rest and byes were already examined in the V10 context study (C1–C6) on overlapping seasons, so F1 is not an independent test of that question (research/v10/SAMPLE-LEDGER.md).

## Descriptive context (not preregistered)

- The favourite's signed error over all games: discovery +2.29 (+1.76 to +2.82, 3,917 games), confirmation +1.68 (+1.08 to +2.28, 2,959 games).
- Read together, the reversed F3, F4 and F6 results are consistent with replayed margins that are too small: favourites, especially large ones, and teams that just beat their prediction keep doing better than predicted. This is a hypothesis for a preregistered test (margin scale or rating responsiveness) on data not used here, not a finding about the published model's 2026 forecasts. Those used the workbook's own preseason priors, not this replay's carry-over prior.

Nothing here changes the incumbent model. A replicated factor is only a candidate for a preregistered validation (DR-9) on data not used here, including the reserved 2025 weeks 6–14 and the 2027 season.
