# Historical walk-forward replay of the incumbent, 2016–2025

> **RETROSPECTIVE REPLAY, not a pregame forecast: computed in December 2026 from archived results with the incumbent's rating and prediction functions, using only games played before each week.**

## Question
How accurate is the incumbent's rating and prediction method across past seasons? This covers winners, margins and probabilities, how accuracy changes across the season and across eras, and what the large errors have in common. The owner directive of 2026-12-23 asks for expanded retrospective testing "accounting for information availability, selection bias and changing football conditions".

## Method
- **Walk-forward:** for each week of each regular season, the incumbent's own functions rate the FBS teams from games played before that week. Those functions are `ratings.calculate_ratings` and `predictions.predict`, with default settings.
- **Scoring:** that week's games are predicted and then scored. Nothing is fitted or tuned.
- **Reproduce:** `PYTHONPATH=src python scripts/historical_walkforward_replay.py`. Input and engine hashes are in the JSON file.

### Information availability
The 2026 preseason priors combine last season's rating with talent, returning production and coaching change. Point-in-time values of those inputs are not archived for 2016–2025, so the 2026 method can't be reproduced exactly. Two variants were declared before scoring:
- **Results only:** every prior is 0, so ratings learn only from the season's own results. This is a lower bound: week 1 is effectively "home team wins".
- **Carry-over:** prior = 0.9847 + 0.4569 × last season's final replay rating, which is the workbook's prior formula without the inputs that aren't archived.
  - The two coefficients were fitted by the workbook on 2016–2025, so this variant is partly in-sample and somewhat optimistic.
  - 2016 is its burn-in season and is not scored.

### Samples and selection
- **Included:** regular season only; no bowl or CFP game is read. 2025 stops after week 5, because weeks 6–14 are the reserved R-2025-W6-14 sample.
- **Headline figures:** FBS-vs-FBS games only. Games against FCS schools, which the incumbent rates at a fixed −26, are in the JSON file.
- **Ties:** excluded.
- **Ledger:** use of these samples is recorded in `research/v10/SAMPLE-LEDGER.md`.

## Results

### Overall
| Sample | FBS vs FBS games | Correct winner | Brier | Brier skill | Margin error (pts) | Margin bias |
|---|---|---|---|---|---|---|
| Results only, 2016–2025 | 6,644 | 70.9% | 0.192 | 0.21 | 14.0 | -0.4 |
| Results only, 2017–2025 (same games as carry-over) | 5,925 | 71.0% | 0.191 | 0.21 | 13.9 | -0.3 |
| Carry-over, 2017–2025 | 5,925 | 72.8% | 0.180 | 0.26 | 13.2 | +0.0 |

Brier skill is measured against always predicting the observed home-win rate.

### By phase of the season (FBS vs FBS)
| Sample | FBS vs FBS games | Correct winner | Brier | Brier skill | Margin error (pts) | Margin bias |
|---|---|---|---|---|---|---|
| Results only, weeks 1–3 | 1,334 | 69.5% | 0.202 | 0.14 | 16.7 | -3.7 |
| Results only, weeks 4–8 | 2,436 | 70.0% | 0.197 | 0.19 | 13.4 | +0.5 |
| Results only, weeks 9+ | 2,874 | 72.3% | 0.182 | 0.26 | 13.2 | +0.4 |
| Carry-over, weeks 1–3 | 1,192 | 74.0% | 0.172 | 0.27 | 14.7 | -2.2 |
| Carry-over, weeks 4–8 | 2,164 | 71.7% | 0.187 | 0.23 | 12.9 | +0.7 |
| Carry-over, weeks 9+ | 2,569 | 73.1% | 0.177 | 0.28 | 12.7 | +0.5 |

### By season

| Season | Results only: correct winner | Brier | Carry-over: correct winner | Brier |
|---|---|---|---|---|
| 2016 | 69.4% | 0.196 | burn-in | — |
| 2017 | 73.6% | 0.184 | 74.9% | 0.173 |
| 2018 | 70.8% | 0.185 | 73.7% | 0.171 |
| 2019 | 73.8% | 0.183 | 74.8% | 0.171 |
| 2020 | 69.3% | 0.199 | 73.4% | 0.185 |
| 2021 | 68.6% | 0.196 | 70.8% | 0.185 |
| 2022 | 70.2% | 0.200 | 70.4% | 0.191 |
| 2023 | 72.3% | 0.189 | 74.4% | 0.176 |
| 2024 | 68.6% | 0.196 | 70.2% | 0.189 |
| 2025 | 72.8% | 0.189 | 72.4% | 0.169 |

### Changing conditions (carry-over)
| Sample | FBS vs FBS games | Correct winner | Brier | Brier skill | Margin error (pts) | Margin bias |
|---|---|---|---|---|---|---|
| 2017–2019 | 2,203 | 74.4% | 0.172 | 0.29 | 13.3 | -0.2 |
| 2020 (limited crowds, irregular schedules) | 508 | 73.4% | 0.185 | 0.25 | 13.5 | +1.8 |
| 2021–2023 | 2,216 | 71.9% | 0.184 | 0.24 | 13.1 | +0.3 |
| 2024–2025 (weeks 1–5 only in 2025) | 998 | 70.7% | 0.184 | 0.23 | 12.9 | -0.9 |

### Probability calibration (FBS vs FBS)

| Favourite's predicted probability | Results only: games | Favourite won | Carry-over: games | Favourite won |
|---|---|---|---|---|
| 0.5-0.6 | 2,136 | 59.0% | 1,406 | 56.7% |
| 0.6-0.7 | 1,588 | 64.9% | 1,394 | 64.0% |
| 0.7-0.8 | 1,342 | 75.6% | 1,276 | 76.1% |
| 0.8-0.9 | 1,107 | 86.2% | 1,144 | 85.6% |
| 0.9-1.0 | 471 | 95.5% | 705 | 95.5% |

## Large errors
A large error is a predicted margin at least 28 points from the result, a threshold fixed before scoring. They make up 9.6% of carry-over games and 12.1% of results-only games.

What they have in common (carry-over; results only in brackets):

| Feature | Large errors | All games |
|---|---|---|
| Turnover margin of 3 or more | 23.5% (20.4%) | 11.4% |
| Turnovers favoured the side that beat the prediction | 88.1% (88.4%) | 71.7% |
| A team had played fewer than 3 games | 33.3% (36.0%) | 24.8% |
| 2020 season | 8.5% | 8.6% |
| Neutral site | 2.8% | 3.0% |

**Turnovers.**
- Large misses are about twice as likely to involve a turnover margin of three or more.
- In about 88% of them, the turnovers favoured the side that beat the prediction.
- Turnovers are observed after kickoff, so this explains errors but can't be used before a game.

**Early season.** Early-season games carry more large misses, because ratings rest on fewer games. Better outside information (the full preseason prior) narrows this gap. Carry-over is clearly better than results only in weeks 1–3.

**2020 and neutral sites.** Neither is over-represented among the large errors.

## Conclusions
- **Calibration:** across 2016–2025, predicted probabilities are close to the observed win rates in every band, and margin bias is near zero.
- **Value of outside information:** the method gains about 1.7 points of winner accuracy and 0.011 Brier from last season's rating alone. Most of the gain comes in the first three weeks.
- **2026 comparison:** the 2026 weeks 1–4 replay (78.1%, Brier 0.145) used the full 2026 priors and a smaller sample of 215 games. It is not directly comparable, and its higher accuracy is not evidence that 2026 was easier or the priors better.
- **Error sources:** large errors are dominated by in-game variance, mainly turnovers, and by early-season uncertainty. No era shows a structural break that would call for a different method.
- **No promotion:** none of this is a validated improvement and none of it changes production. Any candidate method change (for example, a prior built from archived inputs) needs a preregistered, chronological, independent validation on unused samples.

## Limitations
- The carry-over coefficients are in-sample.
- Talent, returning production and coaching inputs are not reproduced.
- 2025 covers weeks 1–5 only.
- Results are archived finals as later corrected by the provider.
- The large-error features are descriptive and are not causal.
