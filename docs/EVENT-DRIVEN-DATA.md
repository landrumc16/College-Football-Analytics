# Event-driven game-day data

**Principle:** the calendar tells us when to look, the event tells us when to act, and the authoritative source tells
us when to verify. No prediction formula, weight or methodology changes.

## Independent data acquisition: operating model (owner direction, Dec 1, 2026)

The application researches publicly available facts, verifies them, records them in its own data files, publishes
them promptly and reconciles with CFBD afterwards. CFBD remains the comprehensive statistics source, not a
prerequisite for publishing independently verified facts. Publisher licensing requests are paused.

| Step | Existing component (no parallel implementation) |
|---|---|
| 1. Detect when information is expected | `event_calendar`, `event_watcher` (game windows, Sunday poll releases, CFP release days, 30-second official CFP page reads), `watch_keeper` restarts |
| 2. Research public facts | `official_feeds` (106 school and 9 conference calendars), `poll_sources` registry (AP, Coaches, CFP), `cfp_selections` (official bracket) |
| 3. Validate | Complete and consistent releases, known teams, records matching published results, two independent publishers or the authoritative publisher, disputes publish nothing (`rapid_results`, `poll_sources`, `cfp_selections`) |
| 4. Record in our own data | `web/public/fast-results.json`, `data/poll-2026-snapshot.json`, `data/cfp-selections-2026.json`, with evidence under `docs/evidence` and `research/archive/rapid-confirmed` |
| 5. Publish promptly | One atomic commit and one deployment (commit to site about 3 minutes) |
| 6. Update affected analytics | Report Cards / Hype Index, ranking depth and weekly archive in the same commit; update-pending marker if recalculation fails |
| 7. Reconcile with CFBD | `refresh-data` and the poll workflow's CFBD path confirm or correct provisional results and pending polls |
| 8. Archive permanently | Weekly poll archive, rapid-confirmed archive, CFP publication and selection evidence, archived projections |

| Data | Sources (automated) | Verification | Publishes without CFBD | Limitation |
|---|---|---|---|---|
| Final scores, team records, conference championship results | School and conference calendars (official) | Official publisher; CFBD reconciles | Yes (provisional, then verified) | Teams without an official calendar wait for CFBD |
| AP Top 25 | NCAA.com, College Poll Archive | Authoritative first, second publisher confirms; records check | Yes | None measured |
| Coaches Poll | None permitted (see the Dec 1 investigation below) | CFBD | **No** | Publishes when CFBD has the release (the watcher retries every 30 minutes) |
| CFP rankings | Committee's official release, NCAA.com | Official release; NCAA.com confirms | Yes | None measured |
| Playoff field, automatic qualifiers, seeds, first round | Official bracket page, NCAA.com bracket | Official 2026-27 rules once all champions are known | Yes | Bracket page layout unseen before Selection Sunday (fails closed, retries) |
| Bowl assignments, postseason schedule | School and conference calendars (official; `postseason_feeds`), then CFBD | Two independent official publishers list the same pairing within 36 hours; one listing stays pending | Yes (verified games are added until CFBD lists them) | Schools without an official calendar rely on their opponent plus conference calendar, or CFBD |

**AI research.** An interactive AI conversation (such as this one, or ChatGPT) can research and cite public facts,
but it does not run unattended in production, and a subscription does not include free API access. The automated AI
research adapter (`ai_research.py`) uses a paid API key and stays disabled. Production automation therefore uses the
deterministic adapters above, GitHub Actions (free for this public repository) and CFBD's free allowance: no recurring
cost.

**Access rules.** Only facts are recorded: scores, records, ranks, points, release dates and official selections,
each with its source link and verification evidence. Articles, commentary, photographs, logos, graphics and page
layouts are never copied. Paywalls, robots.txt and explicit terms that limit automated or personal use are respected:
those adapters stay off (USA TODAY, AFCA, CBS Sports, ESPN, Wikipedia). Publicly reported facts are not assumed to
need individual publisher permission.

**Remaining gaps: Dec 1 investigation (one pass, existing infrastructure).**
- *Bowl and postseason assignments: solved.* Official school calendars add a postseason game when it is announced. On
  Dec 1 the live calendars already listed all 11 FBS games after Dec 4 on CFBD's schedule (10 conference championship
  games and Army-Navy), each with opponent, kickoff and venue (115 requests, none unreadable). 9 of 11 had two or three
  independent official publishers; Indiana-UCLA and North Texas-UTSA were listed by one calendar each and stay pending
  (not published). Every pairing, date and home/neutral designation matched CFBD. `postseason_feeds` reads those
  calendars from Dec 6 to Jan 31 in the poll workflow, and `postseason.merge_announced` adds verified games the site
  does not list yet. The CFP's own bracket remains authoritative for the playoff (`cfp_selections`).
- *Coaches Poll: not available at zero cost under the access rules.* Checked on GitHub Actions on Dec 1: USA TODAY
  (official publisher) returns 402 Payment Required; AFCA's robots.txt disallows automated access; NCAA.com has no
  Coaches page (404); College Poll Archive lists no Coaches Poll; CBS Sports' terms limit use to personal purposes.
  The remaining public copies are news articles republishing USA TODAY's poll, and university posts are occasional,
  not a weekly complete release. Neither is an authorized complete source, so CFBD stays the Coaches fallback.

**NCAA.com determination (PR #105 closed, Dec 1).** No paywall or login; robots.txt allows the pages read; the terms
restrict copying, publishing or exploiting NCAA Content and downloaded material, and no clause on automated access to
public pages was found. Only facts are recorded (rank, school, record, points, release date), attributed and linked,
with page SHA-256 evidence; no articles, video, images, layout or marks. The adapter stays active and is switched off
if a paywall, robots.txt change, automated-access term or objection appears. Owner approval alone does not establish
source permission; this is the record of the access and terms review.

## Research bot: modes, announcement discovery and fast publication (Dec 1, 2026)

The event watcher is the research bot. It decides **when** to be active, **what** to research, **when** to publish,
**when** to verify and **when** to stop, reusing the existing acquisition, validation, reconciliation and archives.

| Mode | When | What runs |
|---|---|---|
| Rapid acquisition | Game windows, poll releases, CFP release days, Selection Sunday + 3 days | Official calendars (`official_feeds`), rankings engine (`poll_sources`), official CFP page every 30 s, CFP selections, calendar-verified bowl games (`postseason_feeds`), **official news feeds every 2 minutes** (`announcements`) |
| Verification and enrichment | After publication; CFBD quota reset; daily baseline | CFBD reconciliation, statistics refresh, analytics recalculation or "update pending", permanent archives |
| Standby | Nothing due | Feeds read every 30 minutes while a run is alive; idle runs exit; the queued successor and keeper wake it for the next window |

**Announcement discovery (`announcements`).** Every FBS school with an official site (106) and all 9 conference
offices publish a football RSS feed; the verified URL form is `rss` in `operations/official-feeds.json` (checked on
GitHub Actions, Dec 1: 115 of 115 feeds returned football items). Conference feeds are read every 2 minutes in event
windows and school feeds every 15 minutes (robots.txt-checked, identified, one request per feed). All feed reads run on one background thread and discovery runs after the game, poll and CFP checks in each loop, so a full scan (about 86 s for 115 feeds) or a slow site never delays the 30-second CFP page reads, results or poll monitoring. Headlines are
recognised as a ranking, result, championship, playoff selection or bowl announcement, and the FBS teams named are
resolved with the audited aliases. An announcement never publishes anything: it wakes the existing path for that fact
at once (authoritative poll page; official-calendar results research; CFP selections and calendar-verified bowl games),
which validates and publishes as before. Each item is processed once (seen GUIDs; items older than 12 hours are
history), and facts already on the live site (a final in `fast-results.json`, a pairing in `postseason-2026.json`)
are not processed again. Every announcement and the action taken are in the watcher's event ledger.

**Fast publication (`fast_publish`, `dashboard.yml` job `fast`).** When every commit since the one the live site was
built from was made by a publishing workflow after its own validation passed (the poll workflow, the rapid results
publication or data refresh, the research inbox; checked by author and commit message, so a person's commit or a merge
is never fast) and every changed file is a data file that workflow validated (provisional results, poll and CFP snapshot,
postseason games, the derived poll analytics committed with them, and their unserved records and evidence), the
workflow takes the exact artifact of that validated deployment, replaces only those files after checking that each
parses and has its required fields, and deploys it. Official CFP selections also take this lane (Pass E): the committed
official field is applied to the deployed report exactly as the full build applies it (`cfp_selections.apply`; the
projected bracket is kept as `archived_projected_bracket`), the scenario packet is re-paired with the new report bytes,
and the playoff paths are rebuilt from the official field. All are validated against their contracts before anything is
written; an incomplete field, an unknown team or any failure raises, and the full build publishes instead. Code, the
season report itself and anything else take the full build with the complete test suite and browser smoke; a failed
fast publication falls back to the full build in the same run. A rollback also re-pairs the scenario packet with the
rolled-forward report. Every deployment writes `deploy-version.json` (commit, run, artifact,
lane); a deployment whose commit is older than the live one is skipped, so a re-run or out-of-order start never
replaces newer information. The fast lane reads every replaced file back from the live site, records commit-to-live
seconds in a receipt artifact, and the same live desktop, mobile and PWA journey verification runs afterwards. An automated re-run on the commit already live (the poll workflow's second dispatch, a poll check that found nothing new) only refreshes the Data status footer through this lane; manual runs still rebuild.

**Missed scheduled refreshes.** GitHub sometimes never starts a scheduled run (Dec 1: the 11:23 daily data refresh and the 10:41 statistics refresh). The keeper, which runs after every deployment, poll refresh and watcher run, starts a `refresh-data` or `v8-stats-refresh` run once when its scheduled run is more than 60 minutes overdue and nothing has run since, so the CFBD snapshot never ages past the 72-hour rule because of a dropped schedule The poll refresh is recovered the same way (Dec 3: the 22:41 slot never started, issue #126); the restarted run uses default inputs, so it never spends the protected CFBD publication floor, and exits without a request when nothing is due.

**AI research.** Deterministic validation controls publication; AI could only discover and extract. The existing
adapter interface (`ai_research.ResearchStep`, researcher `(games, now) -> cited claims`) accepts another backend
without changes to validation. See `docs/RESEARCH-BOT.md` for the Gemini free-tier assessment; no AI backend is
enabled and no account or key is required.

## November 29 reliability corrections

- **Poll recovery on any day.** An AP or Coaches poll is due from the Sunday after its week's last kickoff (11:00 Central). Until it is acquired, every scheduled poll run tries again on any day: every 2 hours, and every 15 minutes from 00:07 to 02:52 UTC on the 1st, when the CFBD quota resets.
  - A due poll that can't be acquired is recorded once per week as `pending_polls` in `data/poll-2026-snapshot.json`, with the week, the time it was first seen and the reason. The published rows stay the last verified ones.
  - The record clears once that week is published.
  - Runs with nothing due make no request.
- **Adaptive poll monitoring (watcher).**
  - **Release window:** from the Sunday release until the site's AP poll is current, the watcher reads the authoritative NCAA.com AP page every 2 minutes. That is one robots-checked request, with no CFBD call and no workflow run. It dispatches the poll refresh as soon as a newer complete release appears.
  - **Background:** after publication, confirmation by College Poll Archive and Coaches Poll recovery through CFBD run every 30 minutes.
  - **Completed:** with nothing due or awaiting confirmation, monitoring stops. Only the site's own snapshot is read, hourly.
  - **CFP releases** keep the official-page check every 30 seconds in their window.
  - **Publication:** the verified poll, the weekly poll archive, the Report Cards / Hype Index and ranking depth go out in one commit and one deployment. The derived files are included only after their tests pass.
  - **If the recalculation fails:** the verified poll still publishes. `derived_freshness.py` marks the older analytics `update_pending`, both in the served snapshot and on the page.
    - The Report Card period label says "Update pending" and names the poll weeks used and the newer ones published. Ranking-depth lines say they use older polls.
    - The watcher re-dispatches the poll refresh every 30 minutes, and each run retries until the analytics catch up and the marker clears.
    - The freshness monitor raises a warning after 90 minutes.
    - The deployment's offline replay accepts lagging current-season analytics only with matching page and snapshot markers. Completed-season history must still replay exactly.
  - **Request spacing:** robots.txt crawl delays (College Poll Archive: 10 seconds) apply between requests to the same site. A run doesn't sleep after its last request or between different sites.
  - **Measured stages (Nov 29–30 production runs):**

    | Stage | Time |
    |---|---|
    | Detection | Up to 2 minutes |
    | Poll run, start to commit | About 40 seconds |
    | Deployment, dispatch to live (`deploy-pages` done) | About 3 minutes, including the 34-second full test suite and the mobile browser gate |
    | Live verification after the site is updated | About 2½ more minutes; doesn't delay what users see |

    A deployment already in progress (a game-day result) delays a poll deployment until it finishes, by up to about 5½ minutes; the two never cancel each other.
- **Execution-time safeguards.**
  - Pull-request checks fail any test over 60 seconds, or a full suite over 5 minutes. The suite normally takes under a minute; the Nov 30 regression took about 20.
  - Publishing workflows only warn (`CFB_TIME_BUDGET=warn`), so slowness never blocks a publication.
  - The freshness monitor warns when a site deployment takes over 12 minutes; one normally takes about 6.
  - `tests/conftest.py` blocks live requests to poll publishers in every test.
- **Universal independent ranking acquisition (AP, Coaches, CFP; Nov 30, 2026).** One registry (`poll_sources.SOURCES`) and one engine (`poll_sources.acquire`) serve all three systems; CFBD is an optional reconciliation source, never required to publish.

  | System | Authoritative | Permitted alternatives | Not used |
  |---|---|---|---|
  | AP Top 25 | NCAA.com | College Poll Archive, CBS Sports | Wikipedia (robots.txt disallows) |
  | Coaches Poll | (USA TODAY paywalled; AFCA robots.txt disallows) | CBS Sports republication | ESPN, NCAA.com (no data) |
  | CFP Rankings | Committee's dated official release | NCAA.com | — |
  | CFP selections (Selection Sunday) | Official bracket page | NCAA.com bracket | — |

  - **Validation for every release:** complete ranks 1–25, known and distinct teams, point totals consistent with ranks, games through within 8 days, and every printed win-loss record matching the site's published results as of the release (identity and date check).
  - **Publication:** the newest valid release is published at once from the most authoritative publisher that has it; an outdated authoritative page never blocks a newer release. A second publisher listing it identically makes it two-publisher verified; listing it differently publishes nothing (disputed). Pending releases are retried every 30 minutes; CFBD later reconciles pending or disputed releases, even when its weeks equal the published ones.
  - **CFP:** the watcher reads the official page every 30 seconds in the release window and dispatches publication as soon as it validates (no CFBD call). If the official page is down, NCAA.com's matching release is published pending confirmation.
  - **Selection Sunday:** after the official final rankings, the official field (12 seeds, byes, first-round matchups by the official format) is published only if it is complete and seeded in final-ranking order (at most five automatic qualifiers outside the Top 25). It replaces the model's projected bracket in the report; the last projection is archived permanently (`research/archive/cfp-projections/`) and the official first-round games join the postseason page with model picks.
  - **Official field rules (2026-27):** ACC, Big Ten, Big 12 and SEC champions; one bid for the American, Conference USA, MAC, Mountain West, Pac-12 and Sun Belt; Notre Dame if ranked in the Top 12; the remaining places at-large; all seeded strictly by final ranking. Once every champion is in the published results the official field must match these rules exactly and each seed is marked automatic or at-large; until then only the structural checks apply.
  - **Group bid interpretation (recorded Dec 3, 2026):** the simulation uses "the highest-ranked team from the American, Conference USA, MAC, Mountain West, Pac-12 or Sun Belt — regardless of whether its a conference champion or not" (NCAA.com, "How the College Football Playoff works", 2026-27 season, updated Aug 27, 2026). The CFP's own protocol page is behind bot protection and could not be read; an earlier Nov 30 note paraphrased it as the highest-ranked *champion*, but no quotation was preserved. The CFP report therefore publishes `selection_rule_sensitivity`: the same simulated seasons under the champion reading, with the largest difference in any team's playoff chance (0.6 points on Dec 3). Official selection validation accepts either reading and records which one the committee's field matched.
  - **CFBD unavailable:** the deployment's 72-hour rule applies to the model report only. A report built from an older CFBD snapshot is published unchanged and marked `cfbd_snapshot_stale` (never rebuilt, never current; the site shows scores and records as "update delayed"), so independently validated rankings, results and selections keep publishing.
  - **Source permissions (reviewed Nov 30, 2026; terms of use, not only robots.txt).** Only factual data is taken: ranks, team names, records, points, release dates, scores and official selections. Articles, commentary, photographs, logos, graphics and page layouts are never copied, stored or published.

    | Source | Acquisition | Publication on the site | Retention | Status |
    |---|---|---|---|---|
    | CFBD | API with key | Permitted (written display permission, Nov 16; betting lines only on team and game pages) | Snapshots in the repository | Authoritative reconciliation |
    | CFP official site | robots.txt allows (30 s crawl delay) | Official committee rankings and selections, attributed and linked; terms text could not be extracted | Factual rows, URL, page SHA-256, retrieval time (`docs/evidence`) | Active |
    | NCAA.com | robots.txt allows | Terms restrict reproducing NCAA content except as they or copyright law permit; factual rankings only, attributed | Factual rows, URL, SHA-256, retrieval time | Active: public factual rankings, attributed; no paywall, robots.txt allows, terms' reproduction limits concern NCAA content, which is never copied |
    | College Poll Archive | robots.txt allows (10 s crawl delay) | No terms page published; factual rankings only, attributed | Same | Active |
    | CBS Sports | robots.txt allows | Terms limit use to noncommercial personal purposes and prohibit republishing without written consent | Factual test extract only (rank, team, record, points) | **Inactive** unless `CBS_POLLS_AUTHORIZED=true` records written permission |
    | USA TODAY (official Coaches publisher) | Paywalled | — | — | Not used (paywall never bypassed) |
    | AFCA | robots.txt disallows | — | — | Not used |
    | ESPN | Requests refused | — | — | Not used (`ESPN_FINAL_SIGNALS_AUTHORIZED` unset) |
    | Wikipedia | robots.txt disallows this agent | — | — | Not used |

    Publisher licensing requests are paused (owner direction, Dec 1). Adapters stay off only where a paywall, robots.txt or explicit terms restrict automated or personal use; publicly reported facts from permitted sources are recorded with attribution and evidence. The Coaches Poll has no permitted automated source, so it publishes through CFBD.
  - **Limitations:** the official bracket page layout cannot be seen before Selection Sunday (the parser fails closed if it differs); bowl assignments come from official school and conference calendars (two publishers) and CFBD.
- **Recovery does not rely on GitHub's scheduler.** It dropped every scheduled poll run from November 25 to 29, so while the site's AP or Coaches poll is behind the newest released week, the always-running watcher dispatches the poll refresh every 30 minutes. It never stacks runs and makes no CFBD call itself.
- **AP Top 25, authoritative first.** NCAA.com's AP page is the authoritative publisher. A complete, internally consistent new release is published at once, shown as "College Poll Archive confirmation pending". It counts as consistent when ranks run 1–25, the teams are known and distinct, and point totals never rise with rank.
  - When College Poll Archive posts the same release, the poll becomes two-publisher verified, or is corrected to the rows both list.
  - If the two disagree, the poll is marked disputed until CFBD, the reconciliation source, decides.
  - Pending and disputed releases keep being checked (`poll_sources.py`, `poll_refresh.py`). The Coaches Poll has no second permitted same-day publisher, so it recovers through CFBD.
- **Watcher chain.** A chained watcher re-checks its queued successor every 30 minutes and re-queues it if it has disappeared, under the existing crash-loop rate limit. A cancelled queued run therefore can't end monitoring.
- **No provisional label over a confirmed final.** A secondary result for a game the retained CFBD schedule already shows as final is published as verified, marked `confirmed_by: retained CFBD schedule`. A different score is rejected. Older reports are refused, and a newer secondary report never displaces a verified final.
- **ESPN** stays inactive: `ESPN_FINAL_SIGNALS_AUTHORIZED` is unset, and a test checks that no workflow sets it. The adapter is kept for use once written authorization exists. Official calendars and CFBD run independently of it.

## November 26 Game-Final Correction (PR #73; Pending Owner Merge Approval)

Production score recovery used the existing current-main workflow and is complete. The
following reliability code is proposed, not yet deployed; see
[the incident and acceptance record](INCIDENT-2026-11-26-GAME-FRESHNESS.md).

- Quota-pressure detection reads free ESPN final status every two minutes during completion
  windows on any weekday. Exact event id/kickoff, completed status and valid scores are required.
  ESPN only wakes authoritative CFBD confirmation; its scores never enter model inputs.
- Tomorrow's games cannot delay today's timed fallback. Late-starting sessions recover overdue games.
- Confirmed finals share the priority allowance above the unchanged eight-call floor. Healthy
  publication costs five calls; at most three signal confirmations plus two refresh attempts
  may be funded (11 calls). Failed calls count. Insufficient funds stop retries and alert.
- Known waiting finals force an immediate critical monitoring pass; time-only overdue checks
  explicitly say completion was not verified. Provider/API availability remains a real constraint.
- Refresh reruns check out current main. The tested publication script refuses any staged path
  changed upstream, retains non-overlapping fixes, aborts rebase conflicts and never force-pushes.
  Recover with a fresh current-main refresh rather than rerunning an old historical SHA.
- Historical pacing estimates below describe earlier states, not a present quota guarantee.
  Scheduled/large play-by-play refreshes must not be mistaken for result-source freshness.

## Reliability after the November 24 CFP incident

**What failed (verified from run logs):** the November 24 CFP rankings reached the site only after the owner reported
them, about 1 hour 40 minutes after the usual release time.
- **GitHub scheduling:** none of the poll workflow's 11 scheduled starts in the release window ran. Scheduled runs were
  also starting about 10 hours late (the 11:23 UTC daily refresh ran at 21:20 UTC).
- **Quota:** the watcher had 0 discretionary CFBD calls (40 left against a 42-call reserve), and it detected CFP releases
  only through CFBD, so it could not detect the release at all.
- **Site status:** the footer treated a release as due only 30 hours after its date, so it showed "all current" for six
  hours after the release aired.

**Corrections:**

| Problem | Correction |
| --- | --- |
| CFP detection depended on CFBD quota | The watcher reads the dated official page every 30 s from the announcement time (no CFBD call). Only a complete parse (ranks 1–25, known programs, date stated) spends one CFBD call to confirm every position, retried at 2, 4 and 8 minutes if CFBD lags; `cfp_publish` re-checks both before publishing |
| Releases competed with game monitoring for quota | Releases have a priority allowance that may spend down to an 8-call floor (`RELEASE_FLOOR`): up to 8 calls per CFP release, 10 per AP/Coaches release. When the discretionary budget is empty, one end-of-day publication wave for the day's games is also funded from it |
| AP/Coaches detection | Still CFBD (no reliable machine-readable official source), but paid from the priority allowance and paced over the release window. Scheduled poll runs no longer call CFBD on days when no poll can change (about 24 calls saved per CFP night) |
| Watcher starts depended on GitHub's scheduler | Each watcher run queues its successor when it starts and stays alive until its deadline while the season has games to watch. The concurrency group allows one running and one queued run, so runs never overlap; more than 4 starts in an hour (a crash loop) stops the chain and alerts. The hourly schedule remains a backup |
| A stopped chain went unnoticed | `watch_keeper` runs after the data refresh, the poll refresh, every deployment and every watcher job: it restarts a stopped chain (never a second watcher) and runs a monitor pass |
| Nobody was told | `freshness_monitor` checks missed scheduled runs, a stopped chain, unpublished official releases, finished games not yet published, exhausted CFBD budgets and failed deployments. Alerts go to one GitHub issue ("Data freshness alert"), which is opened, updated only on change, and closed when resolved |
| Footer said "all current" | A CFP release counts as overdue 15 minutes after its scheduled time. Each deployment writes `monitor-status.json` (watcher state + open alerts), and a change in alerts redeploys it; critical alerts and interrupted monitoring replace "all current". The site contacts no third party |
| Duplicate test run in the deploy | The build checkout now has the parent commit (`fetch-depth: 2`), so the validated-refresh skip works (about 20–30 s saved) |

**Publication latency (CFP), by stage:**

| Stage | Before | Now |
| --- | --- | --- |
| Detection | Next CFBD check or poll cron (hours on 24 November) | At most 30 s after the official page appears |
| Verification | — | One CFBD call (about 1 s); more only if CFBD lags |
| Poll workflow | About 15 s plus queueing | Unchanged |
| Build to live | About 2 min 35 s (measured 25 November: commit 01:37:59, Pages 01:40:27) | Unchanged for poll commits, which still run the full suite. Game refreshes save about 20–30 s from the fixed test skip |
| **Total** | 1 h 40 min on 24 November | **About 3.5 minutes at most** (estimated from the measured stages; first real measurement at the 1 December release) |

Each watcher event records `available_after` (the last check that did not see it), `detected_at`, `confirmed_at`,
`dispatched_at` and `published_at`, and the run summary shows detection, verification, publication and total
latency separately.

**External scheduler (not adopted):** the self-sustaining chain plus keepers removes the dependency on GitHub's cron for
normal operation. A free external scheduler (for example cron-job.org) calling `workflow_dispatch` would add a second
restart path, but it needs a fine-grained personal access token with Actions write permission stored at a third party.
That is an owner decision; nothing was purchased or created.

## Audit: what was wrong (measured, November 7–22, 2026)

| Finding | Evidence | Effect |
| --- | --- | --- |
| GitHub honors the 15-minute crons only every 3–4 hours | 6–10 "Refresh college football data" runs per game day on November 7, 14 and 21, none cancelled. **Zero** poll-refresh runs between 16:00 and 20:00 UTC on Sunday, November 22 | Finals and polls appear hours late even when every workflow is healthy |
| Poll and statistics commits never deployed | `dashboard.yml` ran only after the game refresh. Bot pushes made with `GITHUB_TOKEN` do not trigger workflows | A new AP or Coaches poll waited for the next game refresh to go live |
| Nothing verified the live site | Deploys could fail or be cancelled (PR #49's deploy was cancelled mid-flight) and nothing noticed | Stale data could be served while a workflow reported success |
| On November 22 the week-13 AP and Coaches polls and the week-12 CFP rankings were in CFBD | `event_watcher --dry-run` on GitHub Actions (run 45066715851) found AP 13, Coaches 13 and CFP 12; the live site showed weeks 12, 12 and the November 10 CFP release | This is the user-visible symptom of both findings above |

The pipeline itself is fast once started: a refresh takes about 1 minute and a build plus deploy about 4.9 minutes
(median of the last 15 deploys).

## Sources

| Source | Provides | Speed | Role |
| --- | --- | --- | --- |
| CFBD `/games` | Scores, completion, kickoff changes | Finals detected by the existing gate within one check of CFBD marking them complete | **Both fast and authoritative.** The refresh already uses it, so detection and publication agree. No second provider was added |
| CFBD `/rankings` | AP, Coaches and CFP polls by week | Present on Sunday afternoon (seen during the November 22 window) | Detection for AP and Coaches; `poll_refresh` validates and publishes them. For the CFP it is the independent confirmation of the official page |
| Official CFP release | Dated, sourced CFP rankings | Tuesday evenings | Authoritative, and read directly by the watcher every 30 s during a release (no CFBD call). Published automatically only when CFBD confirms every position |
| Live site (`season-report.json`, `poll-snapshot.json`) | What fans actually see | — | Publication verification |

**Considered and not adopted:** ESPN's undocumented scoreboard API. It is unofficial with unclear terms, and CFBD
already detects finals.

**Provider limits (CFBD verified on 2026-11-22 with `GET /info`):**
- **CFBD account:**

  | Field | Value |
  | --- | --- |
  | Tier | Free (patron level 0) |
  | Monthly limit | 1,000 calls |
  | Reset | First of the month |
  | Used by November 22 | 917 |
  | Remaining on November 22 | 83 (74 after the integration runs) |
  | Cost of `/info` itself | None |

- **Where November's calls went:**
  - 19 runs of the V7 historical backfill (`v7-market-backfill.yml`), about 22 calls each. It is triggered by pushes to
    `v7-development` that touch V7 files, and one was triggered by this branch's first sync.
  - The one-off V8 source acquisition.
  - About 15 calls a day of routine refreshes. The removed 15-minute gate crons spent one call per run.
- **Pacing:** the watcher reads `/info` at the start of each session (`quota_plan`).
  - **Reserve:** it keeps 6 calls a day until the reset for the scheduled workflows (daily baseline, polls, statistics).
  - **Today's share:** it gives today a share of the rest proportional to today's games, always covering the releases
    due today.
  - **Spreading:** it spreads check-and-refresh cycles over today's completion windows.
  - **Pausing:** below the reserve it makes no calls and alerts; the daily baseline still reconciles.

  | Situation | Check interval |
  | --- | --- |
  | Free tier, healthy mid-month Saturday | About 10 minutes |
  | Early month | About 2–3 minutes |
  | November 28, 2026, with the current remaining quota | About every 2 hours (six publication waves) |

- **Do not re-run the V7 backfill or V8 source acquisition in-season.** Each costs tens to hundreds of calls.
- **GitHub Actions:** the repository is public, so standard runner minutes are free. An idle hourly start exits in under
  a minute and makes no CFBD call.

## Postseason and CFP (added after review)

- **`postseason.py`:**
  - **Sources:** CFBD `seasonType=postseason` (conference championships if CFBD files them there, bowls and CFP games).
  - **Outputs:** `data/cfbd-2026-postseason.json` (the watcher's calendar) and `web/public/postseason-2026.json` (the
    site).
  - **Predictions:** the existing official formula applied to the published ratings. Postseason results are not fed
    into the ratings.
  - **Quota:** the CFBD call is skipped before December. Conference championships filed as regular-season games are
    already covered by the main refresh.
  - **Display:** a "Bowls and College Football Playoff" section on Game Predictions, hidden until games exist.
- **`cfp_publish.py`** (run by `refresh-polls.yml`) publishes a CFP release only if every check passes:
  1. the official dated page exists and states its release date;
  2. it parses to ranks 1–25 of known FBS programs;
  3. CFBD's committee poll for its newest week matches at every position;
  4. it is newer than the published release.

  It writes an evidence file like the reviewed November 10 one. Anything else changes nothing and warns.
- **Live check, run 45079999028:** the real November 17 official page and CFBD agreed at all 25 positions ("published
  the 2026-11-17 release (week 12)" in dry run).

## Architecture (reuses the existing pipeline)

1. **`src/cfb_analytics/event_calendar.py`** (pure functions):
   - **Game completion windows:** from kickoff + 2h15 (early finish) to kickoff + 4h45 (overtime). After that a game is
     "overdue" for 36 hours (delays, suspensions), then the daily baseline refresh reconciles it.
   - **Poll window:** Sunday 11:00–16:00 Central for the correct poll week (the poll released after week N is week
     N + 1). A late poll stays overdue through Monday.
   - **CFP windows:** the published release dates.
   - It never assumes an event happened.
2. **`src/cfb_analytics/event_watcher.py`:** each check runs the calendar plan, then:
   - checks CFBD `/games` (parsed with the pipeline's own ingestion) and, in a release window, `/rankings`;
   - detects finals, **corrections to already-final scores** (watched for 3 hours after each final), rescheduled
     kickoffs, and new poll weeks;
   - dispatches the existing `refresh-data.yml` or `refresh-polls.yml` (`workflow_dispatch` is allowed from
     `GITHUB_TOKEN`). Simultaneous finals produce one dispatch;
   - verifies that the change is visible on the live site and records detection-to-publication latency. A change still
     not visible after 20 minutes is re-dispatched once, then alerted;
   - handles failures safely:
     - stale responses (a final game reported as not final, an older poll week) are ignored and logged;
     - duplicates are keyed by game and score;
     - each source backs off on its own, so a rankings outage does not stop game monitoring.
3. **`.github/workflows/event-watcher.yml`:**
   - **Starts:** each run queues its successor (watcher chain); the hourly schedule and `watch_keeper` restart a
     stopped chain. A run watches for up to about 6 hours; one concurrency group keeps runs from overlapping.
   - **Ledger:** each run's ledger (`event-ledger.json`) and summary table are kept.
   - **Integration check:** a push to `v7-development` runs the provider dry run.
4. **`dashboard.yml`:** also publishes after "Refresh official college football polls" and "Refresh V8 offense and
   defense statistics".
5. **Footer:** freshness per area (scores and records, model rankings, AP Poll, Coaches Poll, CFP). Each area shows
   current, delayed (no check for more than 26 hours), awaiting verification (a CFP release is due but not verified) or
   unavailable. This replaces reliance on one global timestamp.

**Not changed:**
- the existing refresh, gate and daily baseline workflows (they remain the backup reconciliation);
- the CFP manual verification rule;
- every model.

## Service levels

Latency once an event is detected was measured from production runs: refresh about 1 minute plus build and deploy
about 4.9 minutes, so about 6 minutes. With checks every 5 minutes:

| Measure | Value |
| --- | --- |
| Expected detection-to-publication | About 6 minutes |
| End-to-end, from availability in CFBD | Median about 8.5 minutes, worst about 11 minutes |
| Previously | Hours (one cron start every 3–4 hours) |

**Publication pipeline (optimized; no validation removed):**
- The data refresh now runs the full Python suite **after** building the new data and **before** committing it, so a bad
  refresh is never committed. Previously it ran before fetching.
- The dashboard skips its duplicate run only for that exact validated bot commit.
- Measured on production runs: refresh about 55 s, then build about 2 min 45 s (including about 36 s of tests, now
  skipped for validated refresh commits), then the site is live about 15 s into the deploy job.
- **Estimated dispatch-to-live:** about 3.5 minutes. The deploy job's 2 minutes of live verification run after
  publication.

**The 5-minute objective, end to end:**
- **Free tier:** met only when the month's quota allows checks about every 2 minutes (early month). A healthy mid-month
  Saturday checks about every 10 minutes, so about 9 minutes on average.
- **Paid CFBD tier:** sustained 2-minute checks would meet it on every Saturday. That is an owner decision; no paid tier
  was assumed.

The watcher's ledger reports the real latency of every event once it runs on `main`.

## Tests

**Lifecycle tests** (`tests/test_event_driven.py`, 13 scenarios): each runs the real watcher loop against a simulated
clock and providers, and a site that deploys 6 minutes after a dispatch. They cover:
- simultaneous finals (one dispatch, published within 8 minutes);
- an early finish, an overtime game that becomes overdue, and a weather delay with a rescheduled kickoff;
- duplicate detections, and an authoritative correction 2 hours later;
- a stale source (no regression), a 15-minute CFBD outage, and a rankings outage while games continue;
- a failed dispatch then retry, and a deploy that never shows the change (one re-dispatch, then an alert);
- recovery after overnight downtime;
- Coaches earlier than AP, a late AP poll, and a CFP release (alert only);
- the CFBD call budget.

**Freshness unit tests:** `web/tests/data-freshness-unit.mjs`.

**Integration:** `event_watcher --dry-run` on GitHub Actions against real CFBD `/games` (3,758 games, 0.6 s) and
`/rankings` (0.6 s), the GitHub workflows API, and the live site — all passed in run 45066715851.

## Rollout (after owner approval)

1. Merge into `main`. The hourly watcher, the dashboard triggers and the footer go live together, and the existing
   workflows keep running unchanged.
2. Confirm the first sessions in the event-watcher run summaries (plan, CFBD calls, events, latency).
3. Tune `WATCH_ACTIVE_SECONDS` to the CFBD tier.
4. Optionally build a slimmer publish path to reach the 5-minute objective.
5. Remove `.github/release-manifests/v7-event-driven-protected-changes.json` and restore the strict guard test, as in
   earlier closeouts.

## Remaining gaps

- **5-minute objective:** not met; see Service levels.
- **CFP:** publication requires the dated official release and CFBD agreement; if CFBD never agrees, an alert is raised
  and nothing is published.
- **AP/Coaches:** detection still depends on CFBD and the priority allowance; with little quota left, checks are about
  every 30–50 minutes in the release window.
- **Postseason:** bowl and playoff games use CFBD `seasonType=postseason`, which neither the refresh nor the watcher
  reads yet.
- **Provisional statistics:** none are published. CFBD `/games` already delivers final results, so no second, faster
  provider was justified.
