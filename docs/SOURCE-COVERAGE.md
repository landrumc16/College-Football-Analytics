# Source coverage, discovery and remaining dependencies (2026-12-31)

**Directory:** `operations/source-coverage.json`, rebuilt weekly by the research laboratory from committed files only
(`python -m cfb_analytics.source_coverage`). It lists, for every FBS program:
- its own official entry, if any;
- its RSS feed;
- why an entry is missing, with technical, permission and network limitations recorded separately.

The reasons live in the source register (`operations/source-rights.json` → `coverage`, `discovery`,
`independence.upstream`). The gap itself is a Knowledge Library finding (`LAF-coverage-own-entries`).

## Coverage

An *entry* is a school's own record of its game. A game can be independently verified only when both schools have one
(`docs/SCORE-CONFIRMATION.md`, "Source independence").

| | Programs |
|---|---|
| School calendar (verified) | 106 |
| Conference copy, observed in production | 15 |
| Conference copy configured, not observed | 8: Iowa, Nebraska, Northwestern, Penn State, Purdue, UCLA (Big Ten); New Mexico, San José State (Mountain West) |
| No own entry | 9: Arkansas, Auburn, Kentucky, LSU, Missouri, South Carolina, Texas A&M, Vanderbilt (SEC); Notre Dame |

FBS-vs-FBS games on the 2026 schedule:

| Games | Lower bound | If the unobserved copies work |
|---|---|---|
| Two independent entries | 606 | 691 |
| One entry (CFBD needed to confirm) | 145 | 68 |
| No official entry (CFBD only) | 24 | 16 |

"Not observed" means no claims in the current production state, which holds recent games only. That is not proof
the calendar is unreadable, so the cause stays open.

**Why each group is missing**

**Big Ten**
- Technical: the calendar never produced the second entry games needed (Iowa at Tennessee, Virginia at Northwestern, Arizona State at Washington).
- Network: it refused this session (HTTP 403).
- Whether GitHub Actions is refused too is not established.

**Mountain West**
- Technical: the calendar is readable. No recent game needed it.

**SEC**
- Technical: no feed. secsports.com is not a Sidearm site; it has an HTML all-teams schedule page and no ICS was found.
- Permission: robots.txt allows general crawlers but disallows anthropic-ai, ChatGPT-User, CCBot and other AI agents. This session read no SEC content beyond robots.txt (one home-page request preceded reading the rule and was discarded).
- Whether the institution's identified crawler may read the schedule page is an **owner decision**.

**The nine schools without an own entry**
- Technical: discovery (2026-11-28, GitHub Actions) tried only the Sidearm calendar path. These sites run other platforms.
- Network: their sites are not on this session's allowlist.
- Next step: one robots.txt-checked discovery run on GitHub Actions for non-Sidearm calendar paths, using the existing discovery script.

## Discovery beyond calendars

| Source | Status | Independent of the school calendar? | Limitation |
|---|---|---|---|
| School RSS, official recaps, athletic-department announcements | In use (`announcements`) | No: same office, same entry | Post timing against the calendar result not yet measured |
| Conference press releases | Read through RSS | No: a copy of the member (for championship games, still the host's stat file) | Narrative text |
| Bowl organizations | Not added | Unknown | One site per bowl; terms unreviewed; not on this session's allowlist |
| College Football Playoff | In use for selections | Authoritative for its bracket | HTTP 403 to this session; read on GitHub Actions |
| NCAA.com and NCAA statistics | Research use only (PR #105) | Separate family; statistics likely from the same stat files | robots.txt disallows Anthropic and other AI agents, so this session reads none of it |
| Online search | Research leads only | Never a verification source | No free automated search API |

## Common upstream records

**Final scores**
- Each school enters its own result in its own calendar, from its own side.
- So two schools' entries are separate entries, even though both reflect the same scoreboard.

**Statistics**
- Box scores, play-by-play and live statistics most likely share one upstream: the host school's official stat-crew file.
- Evidence: conference pages link StatBroadcast live statistics, and Sidearm team records carry a `statcrew_team_id` field.
- So two official box scores of one game count as **one** source.

**CFBD and ESPN**
- Whether ESPN's data derive from the same stat files is not established, and stays unknown.
- They remain one family, counted separately from the schools for final scores only.

## What still depends on CFBD

| Information | Independent path | Status |
|---|---|---|
| Final scores | School calendars, conference copies, opponent's entry | 606 to 691 games independently verifiable; 24 at most CFBD-only |
| Bowl and postseason pairings | `postseason_feeds`, two original entries | Independent |
| CFP rankings and bracket | `cfp_selections` | Independent |
| AP poll | Official poll sources (`poll_sources`) | Independent |
| Coaches Poll | None permitted | **CFBD only.** USA TODAY returns 402 Payment Required, AFCA's robots.txt disallows automated access, and news copies republish USA TODAY (Dec 1 investigation, `docs/EVENT-DRIVEN-DATA.md`). Rechecking would not change the finding without a permission from USA TODAY or AFCA. Only the final 2026 poll remains this season |
| Detailed team and player statistics | Official box scores (`official_box_scores`) | **Built, disabled.** Five permission requests await owner review (`docs/commercial/PERMISSION-REQUESTS.md`); Sidearm's terms are unread. With one stat file upstream, one official box score per game is enough once permitted |
| Play-by-play, drives, EPA | None | CFBD only. No official play-by-play feed was found; HTML play-by-play pages would fall under the same permission requests |

**During the CFBD outage** (quota exhausted, 0 calls remaining, through 2026-12-31), the daily refresh kept the
retained snapshot and published. The independent verifications came from official entries alone.

## Bounded discovery run (2026-12-31)

The owner authorized a single run, and it was made: GitHub Actions run 52987147150 on branch
`discovery/uncovered-programs-2026-12-31`, which holds the code, the request and its tests.
- 70 requests were made, against a budget of 180.
- robots.txt was read first on every site, and every request used one honest identity (`cfb-analytics-discovery/1.0`).
- Nothing was retried or worked around.

**Conference sites: none was read past robots.txt.** All nine conference sites returned a robots.txt group that
disallows at least one named AI agent from the whole site: the ACC, American, Big 12, Big Ten, C-USA, MAC, Mountain
West, Pac-12 and Sun Belt sites, and sidearmsports.com. The run therefore skipped, pending an owner decision:
- the Big Ten and Mountain West calendars (the 8 unobserved conference copies stay unvalidated);
- the nine football RSS feeds (no Coaches Poll check was made);
- the Sidearm terms page;
- the staff directories for permission-request recipients.

The run did not record which agents are named. Read from this session, the same address returns a bot-challenge page,
not the file.

**School sites.** All 17 uncovered schools allowed the run past robots.txt. No calendar feed or football RSS feed was
found within the six-request limit per site. Request-level detail (HTTP status, sizes) is in the run's artifact
`source-discovery`, retained until 2027-01-07; this session's network cannot download it. Demonstrated coverage is
unchanged: 106 school calendars, 15 observed conference copies, 26 without one. The potential coverage figures above
still depend on the unobserved copies.

**Owner decision.** Production already reads the conference calendars named above, with its own identity
(`cfb-analytics-results/1.0`) under robots.txt's general rule. Whether a robots.txt that names AI agents governs an
automated reader that AI agents operate is a source-permission question. It is not settled here:
- production collection is unchanged;
- no discovery request will go to those sites until the owner decides.
