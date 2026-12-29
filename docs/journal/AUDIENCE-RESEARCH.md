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


---

# Second pass (2026-12-30): sustained versus temporary audience

**Question:** which audiences are lasting brands, and which arrived with one season? The first pass measured a single year, in which a national championship run (Indiana) or a transition season (James Madison) can look like a standing audience.

**Data:**
- **Pageviews.** Ten complete years of English Wikipedia pageviews, 2016–2025, plus 2026 to date. Data starts in July 2015.
- **Edits.** Monthly article edits by registered and anonymous editors, with bots excluded, 2016 to 2026, for all 138 programs.

**Collection:**
- **Source.** The same Wikimedia metrics API as the first pass: CC0, no account, no cost.
- **How it ran.** The existing dispatch-only `journal-audience.yml`, with its new `history` input, on run 52594374894. There was no new workflow and no schedule.
- **Coverage.** Every program returned both series.
- **Rate limit.** A first run, 52592243819, lost the edit series for about half the programs to rate limiting. Requests are now retried with backoff.

**Files:**
- `research/journal/audience/wikipedia-durability-2016-2026.json` holds the derived analysis. Its method is in the file.
- `cfb_journal.audience.durability` is the computation, and it is tested.

## Measures

| Measure | What it separates |
|---|---|
| **Yearly rank among FBS programs, 2016–2025** | Median, best and worst. A standing brand holds its rank through bad seasons. |
| **Best year's share of ten years' views** | Concentration. A share of 25% or more means one year carries the audience. |
| **2024–2026 mean rank against the 2016–2023 median** | The direction of travel: rising or fading. |
| **Median annual article edits** | Engagement. This counts the people who keep a program's record current. It is the only free, permitted proxy for fan-community activity found. |
| **Share of 2026 conference attention** | Competition for attention inside a program's own league. |

**Classes.** These are descriptive labels, not forecasts:
- **standing**: median rank 25 or better, and never outside the top 40;
- **rising** or **fading**: at least 15 places of movement;
- **event-driven**: one year holds 25% or more of the views;
- **steady**: none of these.

**Counts:**
- 21 standing;
- 19 rising;
- 17 fading;
- 2 event-driven;
- 78 steady;
- 1 with too little history (Sam Houston, which joined FBS in 2023).

## Standing brands

These 21 programs have audiences that held for a decade:

Alabama, Notre Dame, Ohio State, Michigan, Clemson, Georgia, Miami, LSU, Texas, Florida, Florida State, USC, Tennessee, Oklahoma, Auburn, Nebraska, Penn State, California, Ole Miss, Texas A&M, Oregon.

Ten-year medians run from Alabama (1st) to Oregon (24.5th). Concentration is low across the group: no program's best year holds more than 18% of its ten years' views. These are the Journal's safest national subjects.

| Program | Median rank 2016–25 | Best–worst | 2024–26 mean rank | Median annual views | Best year (share of ten years) | Median annual edits | 2026 share of conference attention |
|---|---|---|---|---|---|---|---|
| Alabama | 1 | 1–4 | 2.7 | 727,155 | 2018 (14%) | 342 | 13.0% of SEC |
| Notre Dame | 3 | 1–7 | 2.7 | 537,690 | 2018 (16%) | 297 | 84.5% of FBS Independents |
| Ohio State | 4 | 2–6 | 4.3 | 467,984 | 2025 (16%) | 378 | 9.8% of Big Ten |
| Michigan | 4.5 | 1–6 | 3.7 | 515,276 | 2024 (17%) | 312 | 9.6% of Big Ten |
| Clemson | 7 | 1–22 | 20 | 423,422 | 2019 (17%) | 234 | 8.5% of ACC |
| Georgia | 7.5 | 2–18 | 11.3 | 378,708 | 2018 (15%) | 102 | 7.5% of SEC |
| Miami | 9.5 | 3–13 | 6.3 | 389,340 | 2018 (12%) | 150 | 18.1% of ACC |
| LSU | 10 | 3–17 | 11.3 | 344,972 | 2020 (15%) | 188 | 8.0% of SEC |
| Texas | 10 | 4–18 | 6 | 331,690 | 2024 (15%) | 206 | 9.6% of SEC |

## Rising audiences: temporary or sustained?

| Program | Median rank 2016–25 | Best–worst | 2024–26 mean rank | Median annual views | Best year (share of ten years) | Median annual edits | 2026 share of conference attention |
|---|---|---|---|---|---|---|---|
| Indiana | 80.5 | 14–97 | 13.7 | 93,474 | 2025 (27%) | 98 | 18.5% of Big Ten |
| James Madison | 71.5 | 13–105 | 23.3 | 94,458 | 2025 (29%) | 96 | 26.7% of Sun Belt |
| Colorado | 34 | 2–62 | 15.7 | 174,442 | 2023 (25%) | 63 | 9.6% of Big 12 |
| North Carolina | 54.5 | 18–71 | 24.3 | 116,194 | 2025 (22%) | 94 | 7.4% of ACC |
| Vanderbilt | 67 | 26–81 | 36.7 | 103,754 | 2025 (19%) | 69 | 2.9% of SEC |
| Cincinnati | 46 | 16–78 | 42 | 152,354 | 2021 (16%) | 90 | 6.0% of Big 12 |
| Tulane | 77 | 32–105 | 57 | 94,782 | 2025 (19%) | 34 | 8.3% of American Athletic |

**Indiana and James Madison are the clearest cases of new attention.**
- **Indiana:** a median rank of 80.5 over ten years, against 1st in 2026.
- **James Madison:** 71.5 against 13th.

Their best years hold about 27–29% of ten years' views, the concentration of a surge. This is the attention that the first pass's twelve-month window rewarded. Three seasons is too short to call it a standing brand. Re-measure each year.

**Colorado is different.** Its peak year (2023, 2nd) holds about a quarter of its views, but it has stayed in the top 30 since. That is a surge that has partly held.

**Some "rising" programs moved up a division.** Programs that joined FBS recently (Kennesaw State, Sacramento State, Delaware, Jacksonville State) rise partly because they now have FBS seasons to read about.

## Fading audiences

| Program | Median rank 2016–25 | Best–worst | 2024–26 mean rank | Median annual views | Best year (share of ten years) | Median annual edits | 2026 share of conference attention |
|---|---|---|---|---|---|---|---|
| Wisconsin | 35 | 19–49 | 50 | 160,882 | 2019 (15%) | 124 | 3.0% of Big Ten |
| Baylor | 64.5 | 41–91 | 81.7 | 109,302 | 2019 (12%) | 76 | 5.0% of Big 12 |
| Kansas | 66.5 | 35–94 | 85.3 | 103,952 | 2022 (14%) | 121 | 4.3% of Big 12 |
| NC State | 70.5 | 35–84 | 78.3 | 100,730 | 2018 (20%) | 98 | 3.3% of ACC |
| Kansas State | 75.5 | 55–95 | 90.3 | 102,226 | 2018 (16%) | 89 | 3.5% of Big 12 |
| App State | 68 | 30–95 | 94.7 | 101,198 | 2022 (16%) | 86 | 6.5% of Sun Belt |

## Texas Tech, Utah and Wake Forest

| Program | Median rank 2016–25 | Best–worst | 2024–26 mean rank | Median annual views | Best year (share of ten years) | Median annual edits | 2026 share of conference attention |
|---|---|---|---|---|---|---|---|
| Texas Tech | 40 | 28–73 | 35.3 | 147,274 | 2025 (15%) | 52 | 8.2% of Big 12 |
| Utah | 60.5 | 35–76 | 54 | 138,221 | 2022 (12%) | 94 | 7.3% of Big 12 |
| Wake Forest | 91 | 60–111 | 83 | 79,458 | 2018 (14%) | 42 | 4.9% of ACC |
| Miami | 9.5 | 3–13 | 6.3 | 389,340 | 2018 (12%) | 150 | 18.1% of ACC |

**Texas Tech** is a steady, mid-table brand:
- a ten-year median of 40th, improving to about 35th in 2024–2026;
- a best year (2025, 28th) holding only 15% of its views;
- 8.2% of Big 12 attention in 2026, the league's third-largest share;
- comparatively little article editing (a median of 52 edits a year, 92nd).

As a founding audience, it is loyal and consistent rather than large. The low edit count means its online record is maintained by few people, which is an opening for the Journal.

## What could not be measured, and why

| Asked for | Investigated | Result |
|---|---|---|
| **Search demand** | Google Trends has no official API, and its terms forbid automated access. Paid keyword tools cost money. | **Not measured.** Pageviews are the nearest permitted proxy, because much Wikipedia traffic arrives from search engines. |
| **Social media following** | X, Instagram, TikTok and Facebook: the APIs are paid or require approved developer access, and the terms forbid scraping. Wikidata records follower counts (property P8687, CC0) for some accounts, but sporadically and with dates. wikidata.org is not in the source register. | **Not measured.** A Wikidata collection is proposed for owner review. It would measure the accounts Wikidata happens to record, not every program's. |
| **Engagement and fan community** | Reddit's Data API requires registration and is governed by terms for commercial use. Fan message boards forbid scraping. | **Measured by proxy:** article edits (above). |
| **Media competition** | No permitted source of media-volume data. Professional-team competition in a market would need location data the Library does not hold. | **Measured by proxy:** share of conference attention (above). Market competition is not measured. |
| **Long-term brand strength** | | **Measured:** ten-year rank, its range and concentration (above). |
| **Attendance** | CFBD data in the Library has no attendance. The acquisition workflows fail closed. | **Not measured.** |

## Implications for coverage

1. **National subjects come from the 21 standing brands.** The second collection's subjects were Alabama, Notre Dame, Michigan, Ohio State and Texas, all of them standing brands. Each has a decade of steady attention, so history and tradition pieces about them should find readers in any season.
2. **Treat surges as news.** Indiana and James Madison warrant coverage now, but not a standing allocation until a fourth year confirms them.
3. **Treat Texas Tech as a loyal mid-table audience.** It is a fit for depth: traditions and program history, which its thinly maintained public record does not already supply.
4. **Rank stability is a better guide than a single season's total.** Indiana's twelve-month total ranks first; its ten-year median rank is 80.5.

## Third pass (2026-12-31): search demand, reader curiosity and the first twenty brands

**New measure.** Wikimedia's monthly clickstream (CC0) records how readers arrive at each program's Wikipedia article: from an external search engine, from another article, or directly. It also records which article they open next. It is collected by the existing dispatch-only `journal-audience.yml` (input `clickstream`): one public file per month, no schedule, no cost. Run 52615291502 read November 2026 (playoffs and coaching changes) and June 2026 (the offseason). The results are in `research/journal/audience/wikipedia-clickstream-2026.json`, transcribed from the job log, and are combined with the ten-year durability data in `research/journal/audience/brand-opportunity-2026.json`.

**Search arrivals are the free, permitted proxy for search demand.** About half of all arrivals at a program article come from search engines (median share 48% in November).

**Temporary versus sustained search interest.** November search arrivals were 27 times June's for Wake Forest, 16 times for Utah and 12 times for UCLA, all programs with coaching changes. Those are news spikes, not audiences. June, a month with no games, measures the standing level of curiosity. The opportunity rank therefore averages two measures:
- the ten-year median pageview rank;
- the June search-arrival rank.

**The first twenty brands for the Journal (opportunity rank):**
1. Alabama
2. Notre Dame
3. Ohio State
4. Michigan
5. Texas
6. Georgia
7. Florida
8. Miami
9. Oklahoma
10. LSU
11. Clemson
12. Auburn
13. Tennessee
14. Nebraska
15. Florida State
16. USC
17. Penn State
18. North Dakota State (see note)
19. Texas A&M
20. Oregon

Ole Miss is 21st and **Texas Tech 22nd**. North Dakota State's high June search rank and almost no interest in history pages suggest a news-driven audience. It is kept on the list but ranked below the standing brands for history coverage.

**Texas Tech.** Texas Tech has the 7th-highest June search arrivals of all 137 programs, well above its ten-year pageview rank (40th). Its November figure is only 1.5 times June's, the steadiest ratio of any top-25 program. That pattern points to a loyal audience that keeps searching in the offseason, rather than a spike. It supports keeping Texas Tech as the founding audience.

**Reader curiosity (what readers open next).** For LSU (54%), Nebraska (52%), Miami, Alabama, Michigan, Ohio State, Tennessee and Clemson, more than 40% of onward clicks go to past seasons, the stadium or rivalries. For Texas Tech in November, the five rivalry articles (TCU, Baylor, Texas, Texas A&M, Houston) together drew 1,191 onward clicks, nearly as many as the head coach's article (1,327). This is direct evidence of an underserved interest in history, rivalries and place, which the Journal's historical features are built for. All five new Daily Features (Clemson, Nebraska, Tennessee, LSU, Georgia) target programs in this group.

**Still not measured, and why:**

| Measure | Status |
|---|---|
| Social following and engagement | Wikidata's CC0 follower counts (property P8687) are the only free, permitted route found. The host is not in the source register, so it is left to the owner. Platform APIs need accounts and agreements. |
| Fan community activity | Forum and Reddit data need API agreements whose terms restrict commercial use. Not pursued. |
| Media competition | No permitted measure found. Wikipedia edit activity (pass 2) is the proxy for how well each program's history is already served. |
| Existing website readership | The beta's PostHog analytics are consent-based and owner-controlled. The Journal preview defines its events (see `docs/journal/PREVIEW.md`), but nothing is sent until publication is approved. |
