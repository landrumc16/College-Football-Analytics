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

As of 2026-12-31, after discovery phase 2:

| | Programs |
|---|---|
| School calendar (verified) | 106 |
| Conference copy, observed in production | 15 |
| No own entry | 17: Arkansas, Auburn, Kentucky, LSU, Missouri, South Carolina, Texas A&M, Vanderbilt (SEC); Notre Dame; Iowa, Nebraska, Northwestern, Penn State, Purdue, UCLA (Big Ten); New Mexico, San José State (Mountain West) |

FBS-vs-FBS games on the 2026 schedule: 606 have two independent entries, 145 have one (CFBD needed to confirm), and
24 have no official entry (CFBD only).

The Big Ten and Mountain West calendars were read on 2026-12-31 and carry no results; see "Discovery phase 2". The
earlier upper bound (691 / 68 / 16), which assumed those copies worked, is withdrawn.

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
| Final scores | School calendars, conference copies, opponent's entry | 606 games independently verifiable; 24 CFBD-only |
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

**Resolved by the owner (2026-12-31).** Conventional, deterministic football data collection is distinct from AI
training and AI search crawling. A collector is evaluated under its own honestly declared identity and purpose: the
robots.txt group naming it, otherwise the general `*` group, plus the site's terms and access controls. A group
naming an AI agent is recorded, not applied to a conventional collector. Production collection (`cfb-analytics-results`) was
unchanged throughout.

## Discovery phase 2 (2026-12-31, run 52997950161)

Run 2 used the code at `4cae71c3` on the discovery branch and made 108 requests. Both summaries are kept, metadata
only, in `research/discovery/`. Run 1's artifact was preserved by run 52997379643.

**Access**
- Every site read robots.txt first. All eleven conference sites and sidearmsports.com have a group that disallows
  named AI agents; none names this collector, and every general group allowed it.
- A bot-challenge page, HTTP 401, 403 or 429, or a 5xx error on robots.txt would have stopped a site. None
  occurred.
- Terms were read before any content. Each Sidearm conference site links to
  `sidearmsports.com/terms-of-service`. It has no clause on robots, crawling or automated access. It does say:
  - 2.1: content is "intended for your personal, noncommercial use";
  - 4.2: "The Services shall be used only in a noncommercial manner";
  - content may not be reproduced or distributed.
  These clauses bear on commercial use, not collection. They are recorded in `operations/source-rights.json` for
  the owner and legal decision (Q4); no eligibility rule was loosened, and box-score statistics stay ineligible for
  every purpose.
- The SEC site links to Disney's terms of use. The run reached only a summary page, so the SEC stays unresolved
  and none of its content was read.

**Conference copies: the 8 unvalidated programs have no official entry.**
- The Big Ten calendar lists 36 football events for its six members, and the Mountain West calendar 15. None
  carries a result.
- These programs now count as having no entry of their own, and the upper and lower coverage bounds are equal:
  606 FBS games with two entries, 145 with one and 24 with none.

**Schools: discovery failed; access was not the problem.**
- All 17 uncovered schools allowed access, and every schedule page returned HTTP 200.
- No calendar feed is linked or embedded. The Sidearm calendar endpoint returns 404 on every one of these sites,
  and the WordPress box-score feeds (Kentucky, South Carolina) return 404.
- So 17 programs have no official entry of their own: the 9 SEC and independent programs, plus the 8 with empty
  conference copies.
- Their games against the 121 covered programs still have one entry, the opponent's. The 24 games with none are
  between two such programs.
- **The remaining authorized alternative** is each school's own box-score page, which every one of them publishes.
  It shares the stat-crew upstream (one source with the conference copy, not two). Reading it would be new
  acquisition from sites whose terms are unread, so it is not enabled.

**Coaches Poll.** Run 2 did not count Coaches Poll mentions in the nine conference football feeds; that check was
left out of its code. Each feed holds only its latest 10 items, and a conference release names only its own
members' ranks, so the source could never be more than partial corroboration. CFBD remains the fallback.

**Permission-request recipients.**
- The staff directories were read for role mailboxes only; no personal address was kept. Only the American lists
  one, `info@theamerican.org`.
- The ACC, C-USA, MAC, Mountain West and Sun Belt directories list only individual staff addresses. The Big 12,
  Big Ten and Pac-12 directories list no addresses in their page source.
- The other drafts therefore need the owner to address them through each conference's general contact form or
  main office.

## Discovery phase 3 (2026-12-31, run 53030129336)

Run 3 made 31 requests under the phase 2 access rule. Its summary is
`research/discovery/operational-transition-2026-12-31-phase-3.json`.
- **Coaches Poll:** none of the 90 current items in the nine conference football feeds mentions the Coaches Poll.
  Even when releases appear, each covers only one conference's members. This route is closed, and CFBD remains the
  fallback.
- **General contact routes:** none of the five home pages (Mountain West, Sun Belt, MAC, American, Big Ten) carries a
  contact link in its raw HTML; the pages are rendered by script. The only verified general route is still the
  American's `info@theamerican.org`. For the other four, the owner confirms each office's contact page or main line in
  a browser before sending.
- **SEC terms:** the SEC site's Disney terms of use forbid automated access, data mining and web scraping, and any
  commercial use. The SEC is closed to automated acquisition, so its 8 programs keep no own entry unless their own
  (non-Disney) sites are authorized.
