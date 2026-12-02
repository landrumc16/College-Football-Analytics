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
| 2026 weekly AP/Coaches archive | 2026 | Every published week | Verified publications | Facts only, attributed |
| CFP committee rankings | 2026 | 3 archived releases with evidence | Official, evidence-backed | 2014–2025 not archived |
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
| V10-6.1 | Weekly poll history is research-only; 2025 preseason excluded | Verify AP weeks against College Poll Archive (robots-checked, 10 s crawl delay); ingest authentic 2025 preseason polls | 0 CFBD; about 15 requests per season week, 2–3 days paced |
| V10-6.2 | CFP rankings 2014–2025 not archived | Official CFP release pages where permitted (30 s crawl delay); CFBD rankings as reconciliation | About 12 CFBD (one per season); about 80 pages |
| V10-6.6 | Season-level opponent-adjusted aggregates not materialized | Compute from retained V8 team-game counts 2016–2026 | 0 (offline) |
| V10-7.5 | No verified head-coach history | CFBD coaches data per season; official announcements going forward | About 11 CFBD |
| V10-7.3, 7.4 | Returning production and transfers are research inputs only | CFBD returning-production and transfer data per season; coverage tables | About 22 CFBD |
| V10-7.1, 7.2 | Starting quarterbacks and official availability not recorded | Official announcements only. A starter is recorded only where an official source names him; **passing attempts alone never establish a starting quarterback** | 0 CFBD |

Total planned background CFBD use: about 45 calls, well inside one month's background budget.
