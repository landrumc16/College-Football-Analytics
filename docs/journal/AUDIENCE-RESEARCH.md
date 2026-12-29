# College Football Journal — audience research

**Question:** which FBS programs have the largest online audiences, so that Journal coverage starts where readers already are.

**Data:** English Wikipedia pageviews of each program's football article (user agents only, all access methods), for all 138 programs in the 2026 FBS membership.
- **Source:** the Wikimedia REST API. The data is public and CC0; it costs nothing and requires no account.
- **Window:** December 2025 to November 2026.
- **Collection:** `journal-audience.yml` (dispatch-only, read-only permissions), run 52574694242 on 2026-12-29. All 138 programs returned data.
- **Files:** `research/journal/audience/wikipedia-pageviews-ranking-2026.json`. Article titles are in `wikipedia-titles.json`; a test asserts that they match the membership list.

## Why Wikipedia pageviews

This was the only real, free, permitted audience measurement available to the Institute.

| Alternative | Why it was not used |
|---|---|
| Kalshi market activity | Blocked by its Developer Agreement |
| The Institute's own analytics | Hold no audience-wide evidence |
| CFBD attendance | CFBD data has no attendance |
| Search-trend services | Require hosts outside the Institute's approved sources |

Wikimedia's API cannot be reached from development sessions, so collection runs in GitHub Actions. That is the Institute's established acquisition pattern.

## What pageviews measure, and what they do not

**They measure attention.** Pageviews count people looking a program up. That signal tracks national interest, news events and postseason runs.

**They do not measure fan bases.** Pageviews are not a census of fans, ticket buyers or local readership. Three effects distort them:
- **Events inflate them.** The window includes the 2025 College Football Playoff. Indiana, which beat Miami on January 20, 2026 in the last game of the 2025 postseason according to the Library's game records, ranks first by total views but 17th in season.
- **Some articles draw readers who are not football fans.** California ranks 12th by total views. Its title is the correct football article, and the Library gives no explanation for the figure, so it is reported as measured.
- **Coverage varies by school.** It is English Wikipedia only.

**The composite rank.** To dampen single events, the composite averages three ranks:
- the twelve-month total;
- September–November 2026, the regular season;
- the mean monthly views for February–June 2026, the offseason, which comes closest to a standing brand audience.

## Composite ranking, top 30

Each cell gives the views, followed by the rank on that measure.

| Composite | Program | 12-month total | Sep–Nov 2026 | Feb–Jun monthly mean |
|---|---|---|---|---|
| 1 | Alabama | 568,604 (3) | 215,223 (1) | 19,229 (3) |
| 2 | Notre Dame | 526,892 (4) | 213,834 (2) | 21,465 (1) |
| 3 | Michigan | 454,918 (7) | 163,558 (5) | 20,542 (2) |
| 4 | Ohio State | 462,958 (6) | 171,808 (4) | 18,475 (5) |
| 5 | Miami | 574,473 (2) | 133,269 (11) | 15,745 (6) |
| 6 | Texas | 393,500 (9) | 193,813 (3) | 14,719 (8) |
| 7 | Indiana | 860,923 (1) | 109,987 (17) | 18,636 (4) |
| 8 | LSU | 352,737 (10) | 146,707 (6) | 12,411 (12) |
| 9 | Ole Miss | 433,381 (8) | 136,582 (8) | 10,693 (16) |
| 10 | Florida | 321,323 (13) | 131,187 (12) | 14,729 (7) |
| 11 | Georgia | 327,797 (11) | 119,980 (13) | 12,539 (11) |
| 12 | USC | 295,611 (14) | 112,062 (15) | 13,297 (9) |
| 13 | Auburn | 289,240 (16) | 138,101 (7) | 10,385 (18) |
| 14 | Clemson | 275,120 (17) | 135,808 (9) | 10,264 (19) |
| 15 | California | 325,147 (12) | 98,924 (22) | 11,649 (13) |
| 16 | Tennessee | 256,960 (19) | 114,606 (14) | 10,549 (17) |
| 17 | North Dakota State | 246,017 (21) | 94,106 (24) | 13,295 (10) |
| 18 | Penn State | 263,789 (18) | 93,372 (26) | 11,063 (14) |
| 19 | Oklahoma | 253,412 (20) | 102,334 (21) | 9,889 (20) |
| 20 | Oregon | 292,384 (15) | 93,092 (27) | 9,008 (22) |
| 21 | James Madison | 481,150 (5) | 103,087 (20) | 6,041 (41) |
| 22 | Florida State | 224,478 (24) | 103,731 (19) | 8,544 (25) |
| 23 | North Carolina | 238,456 (22) | 75,716 (34) | 10,804 (15) |
| 24 | Nebraska | 220,050 (26) | 93,822 (25) | 9,798 (21) |
| 25 | Texas A&M | 236,623 (23) | 92,622 (28) | 8,942 (24) |
| 26 | SMU | 216,064 (27) | 109,672 (18) | 6,955 (33) |
| 27 | Northwestern | 221,773 (25) | 133,650 (10) | 5,564 (49) |
| 28 | Colorado | 203,090 (31) | 84,594 (32) | 8,997 (23) |
| 29 | Washington | 205,859 (30) | 90,510 (29) | 7,663 (29) |
| 30 | UCLA | 189,166 (33) | 95,929 (23) | 6,738 (34) |

All 138 programs are in the data file. Programs from the first proof set:

| Program | Composite rank |
|---|---|
| Texas Tech | 32 |
| Utah | 40 |
| Wake Forest | 43 |

## How the Journal uses it

**Rollout order.** The first expansion of coverage goes to the top 25 composite programs, one article per brand per week. Daily coverage, when quality and cost allow it, starts with the top 10. See `EDITORIAL-STANDARDS.md` §9.

**Audience never decides what is true or worth writing.** Every article still needs a subject the Library can support. Lower-ranked programs are covered whenever they produce the stronger story, as Wake Forest did in the first set.

**Refreshing the data.** Re-run the workflow each offseason and compare years before acting on movements of a few places.

## Limitation of this record

The ranking was transcribed from the run's log. The run's raw-response artifact holds each title's response sha256. This session could not download it, because the artifact storage host is outside the session's network allowlist. The artifact stays attached to run 52574694242 for its retention period. A future collection can commit the raw file directly.
