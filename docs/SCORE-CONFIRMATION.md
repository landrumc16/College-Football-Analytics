# Independent score confirmation without CFBD

Owner direction, 2026-12-30: when the CFBD quota runs out, essential results must not depend on CFBD alone.

## What exists

| Layer | Source | Effect |
|---|---|---|
| Rapid finals | Free official school and conference calendars (`operations/official-feeds.json`, `official_feeds.py`), graded by `ai_research.verify` | Published within minutes as **provisional** |
| Ratings input | `official_results.py` applies verified official finals to pending regular-season games when CFBD is unavailable | Ratings and forecasts can be recalculated without CFBD (since 2026-12-23) |
| Authoritative reconciliation | CFBD `/games` | Status becomes Verified Final; statistics and model ingestion follow |

## The gap, and the fix

The watcher stopped reading a game after the first official calendar reported its final. Most postseason finals
therefore carried one publisher, even when the opponent's school or conference calendar later stated the same score.
On Dec 30, 30 postseason finals were provisional, and 28 of them had a single publisher.

Now every provisional single-publisher final is re-read through the same calendars (`ai_research.corroboration_due`):
- every 3 hours for 7 days after kickoff, with at most 16 re-reads;
- inside existing watcher runs only: no new schedule, no CFBD call, the same per-round calendar cache, and robots.txt
  plus crawl delays honoured.

When a second **independent official** publisher states the **same** score, the final gains `score_confirmation`
(`two_official_sources`, with its publishers and time). It is labelled "Final — Score Confirmed by Two Official
Sources" and no longer counted as provisional.

## Score confirmation is not statistical reconciliation

| | Provisional | Score confirmed (two official sources) | Verified Final (CFBD) |
|---|---|---|---|
| Score shown as final | yes, labelled provisional | yes | yes |
| `status` field | `provisional` | `provisional` (feed contract unchanged) | `confirmed` / `corrected` |
| Detailed statistics | pending | pending ("Statistics await CFBD") | reconciled |
| Model ingestion (`model_ingestion_allowed`) | no | no | yes |

- A second report with a different score is a conflict. It never replaces the shown score, and the final stays provisional.
- News reports, aggregators and a single publisher never confirm a score.
- CFBD reconciliation removes the confirmation and takes over, as before.

## Evidence

- On the real Nov 28, 2026 slate (`scripts/rapid_acceptance.py`), 31 of 35 finals were stated by two official
  publishers, and all 35 matched CFBD exactly.
- On Dec 30, the ACC and American calendars alone independently matched 8 of the 30 single-publisher postseason
  finals, with no disagreement.

## Limits

- Statistics, advanced metrics and the comprehensive snapshot still need CFBD; no free official source supplies them
  in bulk.
- Teams whose official calendar is not verified are covered only by the opponent's or the conference's calendar.

Tests: `tests/test_score_corroboration.py`.
