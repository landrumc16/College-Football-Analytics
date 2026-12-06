# Version 10 data preparation (DP workstream)

Machine-readable inventory: `research/v10/data-inventory.json`, regenerated offline by
`PYTHONPATH=src python -m scripts.v10_data_inventory` (no network requests, no CFBD calls).

## Coverage today (December 2, 2026)

| Dataset | Seasons | Size | Status | Restrictions |
|---|---|---|---|---|
| Authentic first-observed pregame forecasts | 2026 | 966 games; 259 FBS-vs-FBS scored of 764 eligible | Authentic, immutable | Never mixed with retrospective replays |
| FBS team-season records | 2016–2025 | 1,310 team-seasons, 8,635 games | Retrospective descriptive results | Derived |
| AP/Coaches preseason and final ranks | 2016–2025 | 2,540 rows (710 ranked) | Accepted, verified archive | Preseason and final only |
| AP/Coaches poll snapshots by season | 2016–2024 (2025 excluded) | 9 seasons | Research-only, needs independent review | 2025 preseason mislabeled at source |
| Weekly AP/Coaches archive (`weekly-polls.json`, built Dec 1) | 2016–2026 | 310 two-source weeks, 42 preseason/final weeks | Two-publisher verified (College Poll Archive + SportsDataverse); 2025 preseason from the cross-checked archive | Disputed team-weeks unknown, never unranked |
| CFP committee rankings | 2026 | Official releases with evidence | Official, evidence-backed | Facts only, attributed |
| CFP committee rankings archive (`cfp-rankings-history.json`) | 2014–2025 | 72 releases (+1 duplicate label) | Single-source until CollegeFootballData reconciliation | Accepted only when two sources agree; not officially confirmed |
| Per team-game offense/defense counts (V8) | 2016–2026 | 19,048 team-games | Derived from CFBD, receipted | Raw data never redistributed |
| Closing spreads and totals (V7) | 2016–2026 | 9,537 games | Derived market archive | Lines only on team and game pages |
| Recruiting classes vs results (V3.4) | Research set | 1,309 joined team-seasons | Research-only | Derived |

Consequence for M5: most foundational studies (R1–R11, R13) can start from data already retained, using V8 counts for
opponent-adjusted measures. Only ranking-movement (R12) and personnel (R14) studies wait for backfill.

## Gaps and acquisition plan

Backfill runs only when `cfb_analytics.intelligence.allow` permits it: never during an event window, never below the
protected CFBD capacity (6 calls per day to the reset plus the 8-call release floor), and within the 150-call monthly
background budget. Production acquisition always takes priority. No backfill runs before Selection Sunday (Dec 6).

| Requirement | Gap | Plan | Cost |
|---|---|---|---|
| V10-6.1 | Residual gaps only: 14 disputed Coaches team-weeks (2018–2024) and the December 20, 2020 week (AP single-source, Coaches missing) | `cfb_analytics.ranking_history` lists what CollegeFootballData shows for each gap (`weekly-poll-reconciliation.json`); the verified archive is not altered | Shared with V10-6.2 |
| V10-6.2 | 2014–2025 releases are single-source (SportsDataverse) | CollegeFootballData rankings per season, compared release by release (`scripts/build_ranking_history.py`); accepted only when identical. The official committee site blocks automated clients (bot protection) and its historical release pages are not catalogued, so official confirmation is not attempted | 14 CFBD (12 regular seasons, 2014 and 2020 postseason); 12 public files |
| V10-6.6 | Season-level opponent-adjusted aggregates not materialized | Compute from retained V8 team-game counts 2016–2026 | 0 (offline) |
| V10-7.5 | No verified head-coach history | CFBD coaches data per season; official announcements going forward | About 11 CFBD |
| V10-7.3, 7.4 | Returning production and transfers are research inputs only | CFBD returning-production and transfer data per season; coverage tables | About 22 CFBD |
| V10-7.1, 7.2 | Starting quarterbacks and official availability not recorded | Official announcements only. A starter is recorded only where an official source names him; **passing attempts alone never establish a starting quarterback** | 0 CFBD |

Total planned background CFBD use: about 47 calls, well inside one month's background budget. Rankings acquisition runs in the
existing weekly research workflow (`research.ranking_history`, at most 14 calls a month); no new schedule is added.
