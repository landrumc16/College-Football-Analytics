# 2026 weeks 1–4: retrospective replay of the incumbent engine

> **RETROSPECTIVE REPLAY, not a pregame forecast: computed on 2026-12-23 with the unchanged incumbent engine using only results from earlier weeks; no forecast was published or retained for these weeks at the time.**

## Why this exists
The application kept no pregame forecasts before week 9 (`data/pregame-2026-history.json`). The owner authorized clearly labelled retrospective predictions for weeks 1–4 on 2026-12-23. They answer the research question on early-season accuracy (Q-025), and they must never be shown or cited as forecasts made before the games.

## Method
- For each week N, results before week N are kept, week N's games are treated as unplayed, and later weeks are left out.
- The unchanged incumbent (`pipeline.build_season_report`, with the frozen preseason roster priors) is then run. Week 1 uses priors only.
- Each week-N prediction is compared with the final score. Ties are excluded.
- Engine and snapshot hashes are in the JSON file.
- Reproduce with: `PYTHONPATH=src python scripts/retrospective_weeks_replay.py`

## Results

| Week | Results used through week | FBS vs FBS games | Correct winner | Brier | Margin error (pts) | All games | Correct winner (all) |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 51 | 78.4% | 0.137 | 16.0 | 450 | 65.6% |
| 2 | 1 | 49 | 79.6% | 0.148 | 11.5 | 300 | 64.7% |
| 3 | 2 | 57 | 84.2% | 0.117 | 10.1 | 310 | 66.1% |
| 4 | 3 | 58 | 70.7% | 0.178 | 12.6 | 282 | 55.7% |
| **1–4** | | **215** | **78.1%** | **0.145** | **12.5** | 1342 | 63.4% |

"All games" also counts every game with at least one school outside the FBS roster, which the incumbent rates only through a default prior. The FBS-vs-FBS rows are the meaningful comparison.

## Limitations
- This is not an original forecast. It was produced after the season with today's code and today's snapshot, and results the provider later corrected are used as corrected.
- The replay touches no reserved samples (R-2025-W6-14, R-2027, R-POST).
- The results are not shown in the application.
