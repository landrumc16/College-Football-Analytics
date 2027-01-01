# Official conference box scores as a statistics source

Owner authorization, 2026-12-30: a bounded, zero-cost investigation and validation of official conference box-score
pages. Nothing is enabled for automated acquisition. Investigation samples were read with the declared crawler
(`cfb-analytics-results/1.0`), with robots.txt and its 5-second crawl delay honoured. The samples are kept outside the
repository.

## Access (2026-12-30)

| Conference | Host | robots.txt for `/boxscore.aspx` | Declared crawler | Result |
|---|---|---|---|---|
| Mountain West | themw.com | allowed, 5 s delay | box scores served (HTTP 200) | 5 regular-season box scores read |
| Sun Belt | sunbeltsports.org | allowed, 5 s delay | calendar page served; it lists no football box-score links | none found |
| MAC | getsomemaction.com | allowed, 5 s delay | calendar page and box-score path: HTTP 403 | stopped; not bypassed |
| American | theamerican.org | allowed | every page: HTTP 403 (its ICS calendar is served) | stopped; not bypassed |
| Big Ten | bigten.org | allowed | every page: HTTP 403 | stopped; not bypassed |

Box-score links are not guessable: each page carries an encrypted ID that is published only in the conference's
calendar page.

## Terms and eligibility

- All five sites are hosted by Sidearm Sports and link only to Sidearm's terms. sidearmsports.com does not resolve from
  this environment, so **the terms have not been read**. The site's silence is not treated as permission.
- Source register: `operations/source-rights.json`, entry "Official conference box scores", class `unresolved`,
  legal question Q5.
- **Institute research eligibility:** not established until the terms are read. robots.txt permission alone does not
  establish it.
- **Commercial publication eligibility:** not established. Box-score statistics would need the terms read, plus a
  decision on whether a compiled statistics table carries database rights.
- **Individual player statistics** are person-level information. They were seen in the samples, but none were
  extracted or stored. Using them needs an owner ruling under "do not acquire or publish restricted person-level
  information".

## What a box score contains (Mountain West sample)

| Requested | Available | Notes |
|---|---|---|
| Team statistics | yes | first downs by type, rushing, passing, total offense, punting, kickoffs, returns |
| Individual statistics | yes | passing, rushing, receiving, defense, kicking, returns: person-level, see above |
| Offensive and defensive performance | yes | each team's offense, plus the opponent's figures |
| Passing and rushing | yes | attempts, yards, touchdowns, completions-attempts-interceptions, yards gained and lost |
| Turnovers and penalties | yes | fumbles-lost, interceptions, penalties-yards |
| Scoring summary | yes | quarter, time, play, extra point, running score |
| Possession and efficiency | yes | possession time, 3rd and 4th down conversions, red-zone scores-chances, sacks |
| Play-by-play | yes | drive chart and play-by-play tabs on the same page |

## Comparison with CFBD (10 team-games, Nov 27–28, 2026)

Official box scores are compared with the Institute's CFBD-derived counts (`research/v8/team-games/2026.json.gz`,
derived from CFBD `/plays` and `/drives`).

| Field | Agreement | Definition difference |
|---|---|---|
| Points | 10 of 10 | none |
| Turnovers (interceptions + fumbles lost) | 10 of 10 | none |
| 3rd-down conversions | 10 of 10; attempts 8 of 10 (two off by 1) | attempt counting near penalties |
| Rushing attempts | 6 of 10 exact, 3 off by 1 | NCAA counts sacks as rushes; CFBD-derived `rush` excludes them, so compare `rush + sacks` |
| Sacks | consistent | the box score lists sacks *made* by a team's defense; CFBD-derived `sacks` are sacks *taken* by the offense |
| Total plays | 5 of 10 exact, 4 off by 1 | play classification (kneels, spikes, penalties) |
| Total yards | 2 of 10 exact; most within 5–23 | play-by-play yardage versus official scorer |
| Red zone | trips 9 of 10 | the box score counts scores (TD or FG) per chance; CFBD-derived counts touchdowns |
| **Air Force at New Mexico** | plays 74 vs 64, yards 398 vs 347, rushes 46 vs 41 | Not a proven CFBD gap. CFBD's own drive records count 76 Air Force plays, close to the official 74. The gap is in the Institute's derived count, which leaves out garbage time and plays without a down. The raw play-by-play check (`data_integrity.py`, run with the private store) settles it |

## Findings

- **Reliability:** the box score is the official scorer's record. It agrees with CFBD on every scoring and turnover
  fact checked.
- **Air Force at New Mexico (corrected 2026-12-30):** this was first read as missing CFBD play-by-play. CFBD's drive
  records (76 plays) agree with the official count (74). The difference comes from the derived count's definitions:
  garbage time is excluded, and New Mexico led by more than 22 from 1:58 of the fourth quarter. Plays without a down
  are excluded too. A raw play-by-play gap check now runs automatically with the private store (`data_integrity.py`).
- **Definitions:** an official box score cannot replace CFBD-derived counts one for one. Success rate, EPA and
  explosive-play counts need play-level data. Box-score totals are a validation and fallback source for team totals.
- **Coverage:** one of five conferences served box scores to the declared crawler. Even if enabled, coverage would
  be partial.

## Development (owner-approved, 2026-12-30)

`src/cfb_analytics/official_box_scores.py` parses a box score. It keeps the official labels and values as the
original evidence, adds normalized fields that each name their official definition, and keeps the scoring summary.
Individual rows are parsed only on request.

`eligibility(purpose)` answers separately for research and commercial use, and again for individual statistics,
from the source register. `acquire` refuses before any request unless eligible. It also requires a readable
robots.txt (fail closed) and never retries an HTTP 403. With the register as it stands, nothing is permitted.

The requests are drafted in `docs/commercial/PERMISSION-REQUESTS.md`, section 4 (statistics; the essential-facts requests are section 3).

## Before acquisition is enabled

1. The Sidearm terms must be read, from an environment that can reach sidearmsports.com, or the conferences asked.
2. An owner decision on research use, and separately on commercial use, of team box-score statistics.
3. An owner ruling on individual player statistics.

If approved, the existing infrastructure would carry it, with no new database:
- `official_feeds.py` for reading (robots.txt, crawl delays, one page per game after its final);
- the Master Knowledge Library for provenance;
- CFBD reconciliation for comparison.

Until then, CFBD remains the statistics supplier.
