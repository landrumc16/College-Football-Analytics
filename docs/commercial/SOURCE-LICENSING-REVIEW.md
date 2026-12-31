> **Status, 2026-12-28.** Follow-up work is in PRs #268 (commercial mode, guard and the parallel commercial-only path) and #271 (feeds honour `Crawl-delay`). The permission requests are in `PERMISSION-REQUESTS.md`; none has been sent.

# Source licensing review for an ad-supported College Football Analytics

**Read on:** 2026-12-28 (UTC), from the session's restricted network.
**Scope:** every external data source the repository acquires from or publishes, judged against **advertising-supported (commercial) use** at https://collegefbanalytics.com and the two mirror addresses.
**Method:**
- Inventory: code in `src/cfb_analytics/`, `scripts/`, `.github/workflows/`, `operations/official-feeds.json`; docs in `docs/knowledge/` and `docs/`; provenance fields in the published `web/public/*.json` and `web/dist/` (323 files in the local build).
- Terms: fetched with `curl` through the proxy and converted to text. Quotes below are verbatim.
- What was not done: no CFBD API endpoint was called, and espn.com, cbssports.com and sports-reference.com were not fetched. Nothing in the repository was edited, committed or posted. Pages behind bot protection were recorded as unreadable and not worked around.

> **This is not legal advice.** It applies the terms as written to the project's observed behaviour. A lawyer should confirm anything marked as a blocker before ads are activated.

---

## 1. Summary table

| # | Source | What is acquired | Republished as | Files | Terms read | Verdict (ad-supported) | Minimal mitigation |
|---|---|---|---|---|---|---|---|
| 1 | **CollegeFootballData (CFBD)** | Games, scores, polls, team stats, play-by-play, drives, returning production, portal counts, coaches, recruiting (team-level), betting lines | Raw values (scores, schedule, poll ranks) and derived values (ratings, predictions, ATS, stats) | `season-report.json`, `knowledge/facts.json`, `poll-snapshot.json`, `v8-team-stats.json`, `v7-*`, `v10-personnel.json`, `season-recaps/*`, `fast-results.json`; also committed to the public repo under `data/` | Yes: Terms of Use, effective Aug 12, 2026 | **PERMITTED, with conditions.** Commercial use is expressly allowed. Two exposure points remain (see §2.1): the public repo's normalized CFBD corpus, and whole-season fact files | Stop committing normalized CFBD responses to the public repo (move `data/knowledge/acquired/*` and `data/cfbd-2026-*.json` to the private store). Keep app JSON in an app-shaped, derived form, with no download affordance and with attribution. Show "Data provided by CollegeFootballData.com" in the UI |
| 2 | **NCAA.com** (operated by Turner/WBD) | AP Top 25 page (authoritative AP adapter), CFP rankings page (secondary), 2026 bracket (corroboration), one explainer article (citation) | Poll ranks; `ap_publisher`/`cfp_publisher: "NCAA.com"`; bracket URL in `season-report.json` | `poll-snapshot.json`, `season-report.json`, `knowledge/facts.json` (rankings) | Yes: ToS, last updated Feb 21, 2023 | **NOT PERMITTED WITHOUT WRITTEN PERMISSION** | Make NCAA.com verification-only, or remove it from automated use (Option B in `NCAA-COM-USAGE-REVIEW.md`). Do not deep-link it from an ad-bearing page. Send the permission request only after owner approval |
| 3 | **Official school athletics sites** (106 hosts, 117 teams; Sidearm `calendar.ashx` ICS and RSS) | Final-score result lines; postseason game listings | Raw facts (score, teams, kickoff, venue, game name) with the calendar URL as citation; CFBD reconciles later | `fast-results.json`, `postseason-2026.json`, `season-report.json` (official finals) | **No.** Site footers link `sidearmsports.com/terms-of-service`, which is blocked here; school hosts are blocked | **UNVERIFIED** | Keep publishing facts only, never text, logos or photos. Read the Sidearm ToS from an open network before ads go live. Honour `Crawl-delay` and the `Visit-time` window. Gate behind a recorded review if the ToS is restrictive |
| 4 | **Conference offices** (ACC, American, Big 12, Big Ten, C-USA, MAC, MW, Pac-12, Sun Belt; SEC not used) | Composite football ICS and RSS | Same as row 3 | Same as row 3 | **No.** bigten.org, theacc.com and big12sports.com return 403 (bot wall). The other six load, but their ToS is on sidearmsports.com (blocked). SEC links `disneytermsofuse.com` (blocked) | **UNVERIFIED** | Same as row 3 |
| 5 | **stats.ncaa.org via SportsDataverse** (`ncaa-mfb-football-data` releases, `v5_ncaa_schedule_acquire.py`) | NCAA-origin 2013–2025 schedule, teams and linescore CSVs | **Derived only**: corroboration of historical W/L and scores. Raw bytes stay in the archive | `v5-historical-results.json` (derived W/L windows); raw in `research/archive/verified/ncaa` (repo) | Partly. SportsDataverse licence and DATA-USE read; stats.ncaa.org blocked | **PERMITTED FOR DERIVED/ATTRIBUTED USE ONLY**, as far as SportsDataverse is concerned. The upstream NCAA layer is **UNVERIFIED** | Add the credit "Data: SportsDataverse (sportsdataverse.org), CC BY 4.0". Publish derived W/L only. Do not re-host the bulk CSVs on the site, and review whether the raw archive belongs in the public repo |
| 6 | **SportsDataverse cfbfastR-cfb-data** (ESPN-origin rosters and schedules, 247Sports recruiting, CFBD coach seasons; pinned commit) | Parquet releases | Derived team-level aggregates only, e.g. roster retention and recruiting residuals | `v6-program-context.json`, `v34-recruiting-research.json`, `v5-historical-results.json`, `season-recaps/*` | Yes: CC BY 4.0 and DATA-USE.md | **PERMITTED FOR DERIVED/ATTRIBUTED USE ONLY.** Upstream ESPN and 247Sports terms are not cleared | Keep the existing credit (`ProgramContext.tsx` already credits CC BY 4.0). Use aggregates only: no names, ratings or star counts |
| 7 | **collegefootballplayoff.com** | Dated rankings release (`/news/YYYY/MM/DD/rankings`), `/bracket` (official selections) | Raw facts: CFP Top 25 ranks, seeds and selections | `poll-snapshot.json`, `season-report.json`, `knowledge/facts.json`, `data/cfp-selections-2026.json` | **No.** Every page returns 403 (Imperva/Incapsula bot challenge), including `/terms`; only `robots.txt` was readable | **UNVERIFIED** | Facts only: the committee's rankings and seeds, in our own presentation, with no logos. Read the terms in a normal browser before ads |
| 8 | **College Poll Archive** | AP history (secondary AP adapter) and historical verification | Corroboration only; citation URLs in `v5-program-report-cards.json` | `v5-program-report-cards.json` (URLs) | **No** (host blocked) | **UNVERIFIED** | Keep it corroboration and citation only. Read its terms before any further automated use |
| 9 | **AP / AFCA–USA TODAY** (poll owners; acquired via CFBD/NCAA.com/CPA, not directly) | Poll ranks (upstream) | Top 25 ranks for AP and Coaches | `poll-snapshot.json`, `knowledge/facts.json`, report cards | Not read (not in the allowlist) | **UNVERIFIED** for the poll owners' own claims. Ranks are facts, and CFBD §8 grants no third-party IP | Show ranks as facts with the poll's name and our own layout. Do not reproduce the poll's branding, or the points and voter detail beyond what is needed |
| 10 | **Kalshi** | None acquired now (V7 samples deleted) | None | — | Developer agreement page: HTTP 429 (Vercel checkpoint). Docs say API use binds you to it. The repo's verified V7 record quotes Developer Agreement v1.1 | **NOT PERMITTED WITHOUT WRITTEN PERMISSION** | Keep blocked. Its request draft stays unsent unless the owner approves |
| 11 | **The Odds API** | None (not in code; listed only as allowlisted/optional) | None | — | Yes: T&C, last updated Aug 31, 2026 | **PERMITTED, with conditions** (if it is ever used) | Display or derive only. Never as a raw feed or download. Gambling messaging only if bookmakers are promoted. A paid tier would breach the no-spend rule |
| 12 | **CFBD betting lines** (one provider's closing spread and total) | Via CFBD | Per-team files; derived ATS/OU | `v7-team-lines/*.json`, `v7-team-market-history.json`, `v7-market-metrics.json` | Written CFBD authorization (private evidence, `docs/V7-LICENSING.md`) | **PERMITTED, with conditions** (written scope) | Keep the per-team-only structure, the provider name and the attribution. Ask CFBD to confirm the authorization covers an ad-supported site (it predates the ads plan) |
| 13 | **ESPN site API** (`event_watcher.py`) | Final signals, **disabled** unless `ESPN_FINAL_SIGNALS_AUTHORIZED=true`; no workflow sets it | None | — | Not fetched (excluded) | **NOT PERMITTED WITHOUT WRITTEN PERMISSION** (treated as excluded) | Keep it disabled |
| 14 | **CBS Sports polls** (`poll_sources.py`) | Disabled unless `CBS_POLLS_AUTHORIZED`; no workflow sets it | None | — | Not fetched (excluded; earlier review found NCAA-like terms) | **NOT PERMITTED WITHOUT WRITTEN PERMISSION** | Keep it disabled |
| 15 | **fbschedules.com** | None automated (manual citation) | Citation URL only | `v5-program-report-cards.json` | Not read (not in the allowlist) | **UNVERIFIED** (citation-only risk is low) | Citation only, with no copied text |
| 16 | **NCAA.org, Wikipedia/Wikidata, Sports Reference, nflverse** | Not acquired | None | — | Blocked or not read | Unchanged from `PERMISSION-REGISTER.md` | Keep excluded |

Out of scope (vendors, not data sources): PostHog (consented analytics), Cloudflare and GitHub Pages (hosting), Google AdSense (not active). These belong in the privacy policy, not the licensing register.

---

## 2. Per-source findings

### 2.1 CollegeFootballData (CFBD)

**Terms:** https://collegefootballdata.com/terms (operator Rad Sports Analytics LLC), "Effective date: August 12, 2026". Read 2026-12-28.

**Operative clauses (verbatim):**
- **Commercial use:** "Commercial use is permitted. … You do not need separate written permission solely because an application is paid, subscription-based, **advertising-supported**, affiliate-supported, or used by a business."
- **Definitions:**
  - "**API Data or Raw Data** Factual data, fields, records, files, and responses delivered by an API, including stored or normalized copies that retain substantially the same informational content."
  - "**Derived Outputs** Independently created analyses, visualizations, models, … rankings, predictions, projections, summaries … produced by transforming, interpreting, or combining API Data, rather than reproducing a substantial portion of the Raw Data."
  - "**Redistribution** Providing API Data itself to a third party as a standalone dataset, bulk download, raw feed, database mirror, substitute API, or substantially equivalent data service. Reasonable display and ordinary exports permitted by Section 4 are not Redistribution."
- **§4, permitted:**
  - "use API Data in free or paid websites, applications …"
  - "privately cache, store, normalize, and retain API responses"
  - "display reasonable portions of factual API Data as part of a larger product"
  - "publish and commercialize independently created … Derived Outputs"
  - "export ordinary reports … that do not function as a bulk copy of API Data"
- **§4, automated access:** "Server-side caching and scheduled polling are encouraged … Scraping, excessive polling, or activity that degrades the Services is prohibited."
- **§5, prohibited:**
  - "sell, sublicense, publish, or provide API Data as a standalone dataset or bulk download"
  - "operate a raw feed, public database mirror, proxy, substitute API, or substantially equivalent data service"
  - "give customers direct or programmatic access to stored raw API responses"
  - "represent API Data as official data from the NCAA, a conference, a school …"
- **§2, keys:** do not "publish, or embed it in a public repository, browser bundle …"
- **§6, attribution:** "Attribution is appreciated but not required. When practical, we recommend 'Data provided by CollegeFootballData.com.'"
- **§8, third-party rights:** "Nothing in these Terms grants rights to team, conference … names as trademarks; logos; player names or likenesses … You are responsible for obtaining any rights your Application requires."
- **§12, survival:** "restrictions on Redistribution … and obligations governing retained API Data—remain in effect."

**What the project does:**
- CFBD is the authoritative reconciliation source for games, polls, team statistics, play-by-play-derived counts, returning production, portal counts and betting lines.
- The API key is used server-side in GitHub Actions only.

**Assessment of the "standalone dataset" question:**

1. **Published app JSON (`season-report.json`, `knowledge/facts.json`, `season-recaps/*.json`).**
   - What is in them:
     - `season-report.json` (448 KB) has a `schedule` array of 902 games: id, week, teams, neutral site, completed, scores.
     - `knowledge/facts.json` (822 KB) has 950 2026 games, plus poll release references, in one publicly fetchable file served with `Cache-Control: no-cache`.
     - The scores and schedule are API Data under the definition: "normalized copies that retain substantially the same informational content".
   - Why this is probably acceptable:
     - The files sit inside a larger product: ratings, predictions and explanations are bundled in the same file.
     - They are fetched by the app to render pages.
     - No download link, index or API is offered.
     - That fits "display reasonable portions of factual API Data as part of a larger product", which §1 says "[is] not Redistribution".
     - Individual game scores are also facts that schools, conferences and the NCAA publish themselves.
   - Where the residual risk lies:
     - A complete, machine-readable, continuously updated season of results at a stable URL can *function* as a "raw feed" or "substantially equivalent data service", whatever the intent.
     - `knowledge/facts.json` is self-described as "Essential verified facts only (results, schedules, rankings, selections)". It has its own manifest, generation counter and SHA-256. That makes it look most like a feed.
   - **Verdict:** permitted as app data, with moderate residual risk on `knowledge/facts.json`.

2. **The public GitHub repository is the larger exposure.**
   - `git ls-files` shows 7.8 MB of normalized CFBD responses committed to the public repository, all from approved CFBD acquisition runs (`receipt.json`):
     - `data/knowledge/acquired/` holds 81 files (including two receipts): `games-*`, `games_post-*`, `rankings-*`, `records-*`, `advanced_stats-*`, `season_stats-*`, `special_teams*`, `returning-*`, `portal-*` and `fbs_teams-*`.
     - `data/cfbd-2026-games.json` (3,803 games, 1.1 MB) and `data/cfbd-2026-postseason.json` are also committed.
   - These are "stored or normalized copies" offered to anyone as files. That is hard to distinguish from "publish … API Data as a standalone dataset or bulk download", "public database mirror" and "direct or programmatic access to stored raw API responses".
   - This applies whether or not ads run, because CFBD terms bind non-commercial use too. Ads raise the stakes.
   - It also conflicts with the repo's own `.gitignore` rule: "never commit raw provider corpora".
   - **Verdict:** this is the most significant CFBD issue found.

**Overall verdict:** **PERMITTED (with conditions).**

**Minimal mitigations, in priority order:**
1. **Public repository:** move `data/knowledge/acquired/*` and `data/cfbd-2026-{games,postseason}.json` to the existing private store (`cfb-analytics-private-data`). Commit only derived outputs and receipts (hashes, counts). Archives stay immutable in the private store, so history is preserved.
   - Removing the files from the current tree does not remove them from git history.
   - Whether to rewrite history is an owner decision, and conflicts with the no-force-push rule. Asking CFBD (rows 2 and 6 of the existing draft) is the low-cost alternative.
2. **Site JSON:** keep facts inside app-shaped bundles that carry derived content. Add no download links or documented endpoints. Consider splitting `knowledge/facts.json` per team or week, or trimming it to what the UI renders, the same structure CFBD already accepted for betting lines. Add `"attribution": "Data provided by CollegeFootballData.com"` to `season-report.json` and `knowledge/facts.json`, which lack it today.
3. **UI attribution:** a grep of `web/src` found the text "Data source: CFBD", but not the recommended credit line. Add "Data provided by CollegeFootballData.com" to the site footer and the About page.
4. **No "official" representation:** keep labels like "verified" separate from any claim that CFBD data is official NCAA, conference or school data.
5. **Send the existing CFBD draft** (`docs/knowledge/CFBD-PERMISSION-REQUEST-DRAFT.md`), after owner approval, with one added question. Do the public app JSON files and the public repository's normalized corpus fall within "reasonable display", now that the site is advertising-supported?

**Betting lines (row 12):** the written CFBD authorization allows "Browser-accessible JSON files that support team and game pages", and forbids "a standalone dataset, a bulk download or a substitute data feed". The per-team structure complies. The authorization was given before the advertising plan, so ask CFBD to confirm it carries over. The upstream sportsbook's rights are not covered (§8).

### 2.2 NCAA.com

**Terms:** https://www.ncaa.com/tos, "This Agreement was last updated on: February 21, 2023". Read 2026-12-28. Also read `https://www.ncaa.com/robots.txt`.

**Operative clauses (verbatim):**
- **Content and commercial use:** "The content and materials contained within the Services (including … statistics, updated scores, logos …) ('NCAA Content') are either owned by or licensed to the Operator. … You may not modify, reproduce, publish, transmit, … create derivative works, **use for commercial purposes**, or in any way exploit, any of the NCAA Content, in whole or in part except as provided in these Terms of Service."
- **Redistribution:** "no copying, redistribution, retransmission, publication, or commercial exploitation of downloaded material will be permitted without the express permission of Operator and the copyright owner."
- **Collective work:** "The Operator owns a copyright in the selection, coordination, arrangement, and enhancement of such content."
- **Scope:** "The right to use the Services is personal to you and is not transferable."
- **Linking (new finding, not in the earlier review):**
  - "(A) … sites … substantially associated with any entity that regularly promotes any product, brand or service (a 'Commercial Site') may not link to the Services without the written permission of the Operator."
  - "(B) … Permissible Sites … may link … if such link is: (i) a 'word' … link … and (ii) spatially separated from … any sponsorship advertising."
  - "(E) All links to NCAA.com from a Permissible Site must be to the NCAA.com home page — links to internal pages … are not permitted."
- **Automated access:** no robots, spider or scraping clause in the ToS text. `robots.txt` (`User-agent: *`) does not disallow `/rankings/` or `/brackets/`. It disallows named AI and data crawlers and `Scrapy` site-wide. The project's agent is not named, but robots.txt is not a licence.
- **Contact:** "Please contact us at http://www.ncaa.org/about/contact-ncaa". Legal notices go to `notice@wbd.com`.

**What the project does:**
- `poll_sources.py` `NCAA_AP` is the **authoritative** AP adapter.
- `NCAA_CFP` is the secondary CFP adapter.
- `cfp_selections.py` `NCAA_BRACKET` corroborates the bracket.
- `cfp.py` holds a citation URL to an NCAA.com article.
- The published `poll-snapshot.json` currently carries `ap_publisher: "NCAA.com"`, `cfp_publisher: "NCAA.com"` and `cfp_source: https://www.ncaa.com/rankings/...`. `season-report.json` carries the bracket URL.
- Today's AP ranks were reconciled by CFBD (`ap_source: "CFBD rankings endpoint (reconciled the free publishers)"`).
- Side note: the UI shows "Source: College Football Playoff" whenever `cfp_source` is set, even though the snapshot names NCAA.com as the CFP publisher. Align the label with the actual publisher.

**Verdict:** **NOT PERMITTED WITHOUT WRITTEN PERMISSION** for ad-supported use. Reading NCAA.com automatically to publish or derive ranks is "use for commercial purposes … in part". Deep links from an ad-supported site run into linkage clauses (A) and (E).

**Mitigation:**
1. Remove NCAA.com from automated publication, or reduce it to verification-only (Options A and B in the existing review). AP ranks come from CFBD and College Poll Archive; CFP ranks and selections come from collegefootballplayoff.com, once its terms are read.
2. Remove the NCAA.com URLs from published JSON and UI, or replace them with a plain-text citation ("NCAA.com") with no hyperlink to internal pages.
3. Replace `ap_publisher` and `cfp_publisher` values when the source changes.
4. Alternatively, send a permission request (draft in §5) after owner approval. Until a written grant exists, keep the B1 blocker open.

### 2.3 Official school athletics sites (Sidearm feeds)

**Inventory:**
- `operations/official-feeds.json` lists 117 teams on 106 hosts, e.g. `goairforcefalcons.com/calendar.ashx/calendar.ics?sport_id=4` and `/rss?path=football`.
- `official_feeds.py` and `postseason_feeds.py` read them. Both identify themselves (`cfb-analytics-results/1.0 (+repo URL)`) and check robots.txt with `urllib.robotparser`.
- Published:
  - `fast-results.json` (`source`/`statistics_source` calendar URLs, 30 hosts);
  - `postseason-2026.json` (teams, kickoff, venue, game name, with calendar URL);
  - official finals in `season-report.json`.
- Facts only. No recap text, logos or photos.

**Terms:**
- **Not readable here.** School hosts are blocked by the session's network policy, e.g. `www.texastech.com` returned "connect_rejected, HTTP 403".
- The Sidearm platform sites' footers link "Terms of Service" at `http://sidearmsports.com/terms-of-service`. That host is blocked too.
- **robots.txt** (Sidearm template; read via themw.com and collegefootballplayoff.com, which share it): `User-agent: *` … `Allow: /`, `Crawl-delay: 5`, `Visit-time: 0100-0645`. `/calendar.ashx` and `/rss` are not disallowed.
  - `urllib.robotparser` exposes `crawl_delay()` but ignores `Visit-time`, and `official_feeds.py` uses `can_fetch` only.
  - Check that the existing pause meets 5 s per host. `Visit-time` (01:00–06:45 UTC) is non-standard and conflicts with near-real-time result checks; record a decision.

**Verdict:** **UNVERIFIED.**
- Scores, kickoffs and venues are facts, which lowers copyright risk.
- Calendar subscriptions are offered publicly for consumption.
- Platform ToS commonly restrict commercial reuse of "content", so the contract question stays open until the ToS is read.

**Mitigation:**
1. Read `sidearmsports.com/terms-of-service`, and at least the Texas Tech site's own terms, from an unrestricted network before ads.
2. Keep facts only, with CFBD reconciliation as the publication authority, so school feeds act as speed and confirmation signals.
3. If the ToS prohibits commercial reuse, switch the feeds to verification-only. Publish from CFBD after reconciliation, and accept the latency.

**Update 2026-12-31: terms read; verdict RESTRICTED for commercial use. Mitigation 3 is applied in the commercial copy.**

Each source has three separate questions, answered differently:
- **Facts:** final scores, kickoffs, venues and pairings are facts. The Institute copies no expression from these
  sites: no recap text, logos or photos.
- **Protected content:** none is used.
- **Contract:** the Sidearm terms bind the user of the service, which is the Institute. They do not restrict automated
  access, but they say:
  - 2.1: content is "intended for your personal, noncommercial use";
  - 4.2: "The Services shall be used only in a noncommercial manner";
  - content may not be reproduced or distributed.

Passing a result through the Institute does not lift that restriction. So:
- `Official athletics calendars` is `research_only`, under the eligibility-basis rule that a reading which finds a
  restriction changes the class.
- The Institute keeps using the feeds for research, detection, verification and its own publication.
- The commercial copy follows the publication rule `official-result-confirmed-by-cfbd`:
  - a result CFBD confirmed is shown, credited to CFBD;
  - a result only official calendars state is withheld until CFBD confirms it;
  - so is a pairing they alone announce (the bracket's `calendar-` games and the announced-pairings record).
- Legal question Q4 stays open. Written permission (`docs/commercial/PERMISSION-REQUESTS.md` §3), or a legal reading
  that the clauses do not reach stated facts, would change the class, by owner decision.

### 2.4 Conference offices

- **Hosts:** ACC, American, Big 12, Big Ten, C-USA, MAC, MW, Pac-12 and Sun Belt composite ICS and RSS feeds (`operations/official-feeds.json` `conferences`). Use is identical to the school feeds.
- **Reachability:**
  - `bigten.org`, `theacc.com` and `big12sports.com` home pages returned **HTTP 403 bot challenges**. Not worked around.
  - `pac-12.com`, `themw.com`, `conferenceusa.com`, `sunbeltsports.org`, `getsomemaction.com` and `theamerican.org` loaded. Their footers carry only copyright notices (e.g. "© Copyright 2026 Pac-12 Conference.", "© 2026 Mountain West Conference") and link the same Sidearm "Terms of Service" (blocked).
  - `www.secsports.com` (not used for feeds) links "https://disneytermsofuse.com/" (blocked).
- **Verdict (2026-12-31):**
  - **Sidearm-hosted conference sites:** as §2.3, research use only, and commercial use through the gateway rule.
  - **`www.secsports.com`:** it links Disney's terms of use, read 2026-12-31 (discovery phase 3). These forbid
    accessing or extracting content "using a robot, spider, script, or other automated means … data mining or web
    scraping" and forbid "any commercial or business-related use". No automated acquisition from SEC/Disney sites, for
    any purpose.

### 2.5 stats.ncaa.org via SportsDataverse `ncaa-mfb-football-data`

**Sources read:**
- `https://raw.githubusercontent.com/sportsdataverse/ncaa-mfb-football-data/main/README.md` and `LICENSE` (CC BY 4.0 full text; same file as `sportsdataverse-data` and `cfbfastR-cfb-data`).
- `https://raw.githubusercontent.com/sportsdataverse/sportsdataverse-data/main/DATA-USE.md`.
- Read 2026-12-28. stats.ncaa.org was blocked ("connect_rejected, HTTP 403").

**Operative clauses (verbatim):**
- README: "NCAA Division I football tables from stats.ncaa.org … built from the stats.ncaa.org pages saved in `ncaa-mfb-football-raw`. This repository makes no requests to that site." … "It is an unofficial dataset."
- README licence: "You may share and adapt SportsDataverse's part of it for any purpose, including commercially, as long as you give credit. Suggested credit: 'Data: SportsDataverse (sportsdataverse.org), CC BY 4.0.' … It doesn't grant rights a source holds itself, such as league or team names and logos or a provider's own terms."
- DATA-USE §2: "SportsDataverse can't grant rights those providers hold, and the CC BY 4.0 grant doesn't override their terms."
- DATA-USE §3: "Publishing noncommercial work built on it (papers, teaching material, free sites) is fine on our side with the credit line above; the providers' terms still apply to the underlying data."
- DATA-USE §4: "**Commercial use is your call.** SportsDataverse can't clear commercial use of upstream data for you. If you plan a paid product, public display or trading, read the relevant providers' terms and decide for yourself."
- Practical notes: "Share what you derive (metrics, ratings, figures, models) with the credit line above. Link to the releases rather than re-hosting bulk copies of the files." … "not by scraping websites."

**What the project does:**
- `v5_ncaa_schedule_acquire.py` and the `v5-ncaa-source-acquisition.yml` workflow download release assets (schedule, teams, linescore 2013–2025), keep hashes, and use them to corroborate the ESPN-origin history.
- Only derived W/L windows are published (`v5-historical-results.json`).
- Raw NCAA-origin bytes are retained under `research/archive/verified/ncaa` in the public repository (24 tracked files, gzipped CSVs plus an inventory).

**Verdict:** **PERMITTED FOR DERIVED/ATTRIBUTED USE ONLY**, as far as SportsDataverse is concerned.
- The stats.ncaa.org layer is **UNVERIFIED**: terms not reachable.
- Its operator (the NCAA) uses restrictive terms elsewhere (cf. NCAA.com).
- The published output is a derived aggregate of facts (season win-loss totals), which is the lowest-risk form.

**Mitigation:**
1. Show the CC BY credit wherever historical results appear (`HistoricalResults.tsx` mentions "NCAA-origin records" but not the credit).
2. Do not re-host the CSV releases on the site.
3. Confirm whether the raw NCAA-origin files in the public repo are bulk copies. If so, keep hashes and URLs in public and move the bytes private, per DATA-USE "link to the releases rather than re-hosting bulk copies".
4. Read stats.ncaa.org terms from an open network.

### 2.6 SportsDataverse cfbfastR-cfb-data (ESPN, 247Sports and CFBD upstream)

- **Read:** `cfbfastR-cfb-data` README and LICENSE (CC BY 4.0), 2026-12-28. Its README says: "College football play-by-play … from ESPN game data … rebuilt after each scrape", and "`cfbfastR-cfb-raw` scrapes ESPN". DATA-USE (above) applies.
- **Use:**
  - Pinned-commit parquet files (`raw.githubusercontent.com/.../b32d3de…/cfb_recruits_*.parquet`, rosters, team talent) feed `v6-program-context.json` (source IDs and URLs listed), `v34-recruiting-research.json` (team residuals), roster retention in `v10-personnel.json` and `season-recaps/*`.
  - ESPN-origin historical games corroborate `v5-historical-results.json`.
  - No names, ratings or star counts are published. `ProgramContext.tsx` already says: "Saiem Gilani (CC BY 4.0); upstream ESPN rosters, 247Sports recruiting and CFBD coach seasons. Only derived aggregates are redistributed."
- **Verdict:** **PERMITTED FOR DERIVED/ATTRIBUTED USE ONLY** for SportsDataverse's layer.
  - The ESPN and 247Sports upstream layers are not cleared, and DATA-USE §4 says commercial use is "your call".
  - The published output is team-level aggregates and model residuals, which is the lowest-risk form.
- **Mitigation:**
  - Keep aggregates only.
  - Use the exact suggested credit "Data: SportsDataverse (sportsdataverse.org), CC BY 4.0" with a link.
  - Do not publish 247Sports ratings or ESPN-sourced individual records.

### 2.7 College Football Playoff (collegefootballplayoff.com)

- **Attempted 2026-12-28:** `/` returned 403 with "Request unsuccessful. Incapsula incident ID …" (bot challenge). `/terms` returned 302 to itself. `/terms-of-service` and `/sitemap.xml` returned 403. Not worked around.
- **robots.txt (readable):** `User-agent: *` disallows `/common/`, `/images/`, `/documents/`, `/admin/`, `/services/` … and allows `/`. The `/news/` and `/bracket` paths used by `cfp_publish.py` and `cfp_selections.py` are not disallowed.
- Production GitHub Actions runners may face the same bot wall. Check the latency ledger and acquisition receipts for 403s.
- **Use:** the authoritative CFP rankings and selections. The committee's ranks, seeds and selections are facts, published in our own table layout.
- **Verdict:** **UNVERIFIED.**
- **Mitigation:**
  - Facts only.
  - Never reproduce CFP logos, bracket graphics or release text.
  - Read the terms in a normal browser before ads (owner action).
  - If they restrict commercial reuse, publish CFP ranks from CFBD's rankings endpoint (CFBD terms permit this), and use the CFP site for verification only.

### 2.8 College Poll Archive

- **Attempted:** `https://www.collegepollarchive.com/` was blocked ("connect_rejected, HTTP 403").
- **Use:**
  - `poll_sources.py` `CPA_AP` is the secondary AP adapter.
  - Historical verification of 1,000 placements (`research/archive/verified/README.md`).
  - Citation URLs in `v5-program-report-cards.json`.
- **Verdict:** **UNVERIFIED.**
- **Mitigation:** keep it corroboration and citation only, and read its terms before any further automated use.

### 2.9 Poll owners (AP, AFCA / USA TODAY Coaches Poll)

- **Not read:** not in the allowlist.
- **Background from the repo:** `poll_sources.py` notes that "USA TODAY, paywalled; AFCA, robots.txt disallows". Coaches Poll ranks reach the site through CFBD.
- **Risk:** poll ranks are facts, but the poll owners may assert rights in the poll as a compilation, and CFBD §8 disclaims third-party rights.
- **Verdict:** **UNVERIFIED** (residual, low-to-moderate).
- **Mitigation:**
  - Publish ranks only, under the poll's name, in our own presentation.
  - Avoid points and first-place-vote detail unless needed.
  - Never use the poll owners' logos.

### 2.10 Kalshi

- **Attempted 2026-12-28:**
  - `https://kalshi.com/developer-agreement` and `/legal` returned HTTP 429 ("Vercel Security Checkpoint"). Not worked around.
  - `https://docs.kalshi.com/welcome` (readable) says: "By continuing to use or access Kalshi's API, you are agreeing to be bound to our Developer Agreement".
- **Previously verified in the repo** (`docs/V7-DATA-FEASIBILITY.md` §6, from the official PDFs):
  - Developer Agreement v1.1 §3: "Use of Kalshi APIs is expressly limited to facilitating a members own trading on the Exchange; all other usages are disallowed."
  - §3.1: "You may not share such data or content with third parties in any manner without prior written authorization from Kalshi."
  - Data Terms: "You may access content only for your personal use for non-commercial purposes."
- **Use:**
  - Nothing is retrieved, stored or published.
  - `ai_research.py` lists `kalshi.com` in `EXCLUDED` (never evidence).
- **Verdict:** **NOT PERMITTED WITHOUT WRITTEN PERMISSION.**
- **Mitigation:** keep it blocked, and keep its request draft (V7 appendix) unsent unless the owner approves.

### 2.11 The Odds API

- **Terms:** https://the-odds-api.com/terms-and-conditions.html, "Last updated: 31 August 2026". Read 2026-12-28.
- **Verbatim:**
  - "Do not resell, repackage, or redistribute our data as a standalone data product. This includes … offering our data through your own API, data feed, downloadable files, or any other format intended to serve as a source of raw data for others."
  - "We support and encourage the use of our data in websites, mobile apps, dashboards … including commercial use, provided our data is not the primary product being sold or redistributed."
  - "Displaying our data in a UI, website, or mobile app, including for commercial use"
  - "Calculating and displaying values you derive from our data"
  - "Attribution to The Odds API is not required, but is always appreciated."
  - "If the Service is used to promote bookmakers or gambling services, users are encouraged to display appropriate responsible gambling messaging."
- **Use:** none in code. It is only mentioned as allowlisted (`DISCOVERY-ACCESS.md`) and as "Paid intraday odds … Not needed" (`V7-DATA-FEASIBILITY.md`).
- **Verdict:** **PERMITTED (with conditions)**, if it is ever adopted.
- **Mitigation:**
  - Display or derive only, never a feed or download.
  - Paid tiers are barred by the no-spend rule.
  - Note AdSense's gambling-content policies if odds are shown near ads.

### 2.12 Excluded or disabled sources (ESPN site API, CBS Sports, Sports Reference, NCAA.org, Wikipedia, nflverse, fbschedules)

- **ESPN `site.api.espn.com`** (`event_watcher.py`): disabled unless `ESPN_FINAL_SIGNALS_AUTHORIZED=true`. No workflow sets it (`grep` of `.github/workflows` found none).
- **CBS Sports polls:** disabled unless `CBS_POLLS_AUTHORIZED`. No workflow sets it.
- **No change needed.** Keep both disabled, and keep the tests that pin them off.
- **fbschedules.com:** two citation URLs in `v5-program-report-cards.json`. Citation-only, no copied text. Terms not read.
- **NCAA.org, Wikipedia/Wikidata, Sports Reference, nflverse:** not acquired. Status unchanged from `PERMISSION-REGISTER.md`.

---

## 3. Limitations

- **Unreadable terms:**
  - Blocked by the session's network policy: `sidearmsports.com` (terms for most school and conference feeds), individual school sites, `stats.ncaa.org`, `www.ncaa.org`, `www.collegepollarchive.com`, `disneytermsofuse.com`.
  - Bot protection, not bypassed: `collegefootballplayoff.com` (Incapsula 403), `bigten.org`, `theacc.com` and `big12sports.com` (403), `kalshi.com` legal pages (429, Vercel checkpoint).
  - Their verdicts are UNVERIFIED, not assumed permissive.
- **Not fetched by instruction:** espn.com, cbssports.com, sports-reference.com. No CFBD API endpoint was called.
- **Local evidence only:**
  - The inventory reflects the local checkout and local `web/dist` build (323 files), not the 333 files live in production.
  - Exposure of `data/` and `research/` assumes the GitHub repository is public, as the task states. Its visibility was not re-queried.
- **Not legal analysis:** facts versus compilation copyright, and whether browser-fetched app JSON counts as "Redistribution", are legal questions. The verdicts apply the contract text as written.
- **Upstream rights:** CFBD's written betting-lines authorization (private evidence) was not re-read. Its scope is taken from `docs/V7-LICENSING.md`.

---

## 4. Sources needing written permission, or terms to be read, before ads

**Written permission required (or stop the use):**
1. **NCAA.com (Turner/WBD):** automated use and publication of AP/CFP ranks and bracket data, and deep links, on an ad-supported site. Channel: http://www.ncaa.org/about/contact-ncaa. The alternative is removal (Option B).
2. **Kalshi:** any display. It stays blocked.
3. **ESPN and CBS Sports:** any use. Both stay disabled.

**Written confirmation advisable (use is permitted, but a scope question remains):**
4. **CFBD** (`admin@collegefootballdata.com`):
   - whether the public app JSON and the normalized corpus in the public repository are within "reasonable display";
   - that the betting-lines authorization extends to an ad-supported site;
   - plus the existing seven-question draft.

**Terms to read from an open network before ads (verdicts currently UNVERIFIED):**
5. ~~Sidearm Sports ToS~~ read 2026-12-31: noncommercial-use clauses (§2.3 update). The schools' own sites that are not on Sidearm (the 17 uncovered programs) remain unread.
6. collegefootballplayoff.com terms.
7. stats.ncaa.org / NCAA.org terms (upstream of SportsDataverse NCAA data).
8. College Poll Archive terms.
9. AP and USA TODAY/AFCA poll-use terms (residual).

## 5. Draft permission request: NCAA.com (for owner approval; NOT SENT)

> **Subject:** Permission request: factual poll and bracket information on collegefbanalytics.com
>
> Hello,
>
> I operate College Football Analytics (https://collegefbanalytics.com), a free, independent college football ratings
> and research website. The site plans to carry advertising, so it may be a commercial use under the NCAA.com Terms of
> Service (last updated February 21, 2023).
>
> We would like permission to read the NCAA.com Associated Press Top 25 and College Football Playoff rankings pages,
> and the FBS bracket page, with an identified automated client (a few requests on release days, honouring
> robots.txt). We would use them to confirm and display the published ranks, teams and seeds, in our own presentation.
> We would copy no articles, layouts, photographs, video or logos, and would name NCAA.com as the source with a word
> link to the NCAA.com home page, kept apart from any advertising.
>
> If you cannot grant this, please tell us, and we will stop all automated use of NCAA.com and remove its links.
>
> Thank you,
> [owner's name, chosen sender]

---
*Prepared 2026-12-28 for owner review. Not legal advice.*
