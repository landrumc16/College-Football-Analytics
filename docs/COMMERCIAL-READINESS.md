# Commercial readiness: domain and AdSense (2026-12-28; blockers reassessed 2026-12-29)

**Commercial domain:** https://collegefbanalytics.com. The owner registered it (authorized at $11.17 a year) and
attached it to the `cfb-analytics` Cloudflare Worker.

**Addresses.** All three serve the same deployment, verified byte-for-byte on every publication
(`docs/CLOUDFLARE-PARALLEL-HOSTING.md`):

| Address | Role |
|---|---|
| https://landrumc16.github.io/College-Football-Analytics/ | Production |
| https://cfb-analytics.landrumc16.workers.dev | Mirror |
| https://collegefbanalytics.com | Commercial address |

**Status:**
- No advertising is active.
- No advertising script is installed.
- AdSense review has not been requested.

## Done

**AdSense ownership verification.**
- `<meta name="google-adsense-account" content="ca-pub-2940814737914585"/>` is in the `<head>` of `web/index.html`,
  so it is part of every build and every deployment on all three addresses.
- `tests/test_cloudflare_mirror.py` pins it, and also forbids any ad script or ad markup (`adsbygoogle`,
  `pagead2.googlesyndication.com`, `data-ad-client`, `data-ad-slot`) anywhere in the shell or the application.
- After every publication, the mirror checks the served page head on both Cloudflare addresses (`--require-meta`). It
  fails if the tag is missing.

**Domain stays connected.**
- The domain was attached in the Cloudflare dashboard.
- `wrangler deploy` reads or changes routes and custom domains only when the config declares them (wrangler 4.177
  source: `triggersDeploy` and `fetchRemoteTriggers`).
- `cloudflare/wrangler.jsonc` declares none, and a test keeps it that way. So automatic deployments never detach the
  domain, and the API token needs no zone permissions.

**Domain verified on every publication.** (Status 2026-12-28:
- Verified 2026-12-28 (run 52305518218): all 333 files match on both Cloudflare addresses, no injected script, AdSense tag present, journeys passed. (B5 closed.)
- The AdSense tag is present.
- The live journeys pass on the commercial domain (mirror run 52226515936).)

**What the mirror checks:**
- The mirror verifies `collegefbanalytics.com` exactly as it verifies workers.dev: every file's SHA-256 hash, no
  redirects, the root serving the app, `no-cache` on data, and the same deployment identity as GitHub Pages.
- When the application changes, it runs the live journeys on the commercial domain:
  - five widths;
  - predictions, research and My Teams;
  - Android PWA install, update, offline and recovery;
  - Season Recap;
  - table usability.

**Genuine visitor measurement: live (2026-12-28, PR #261, deployed as `d05f9915`).**
- **Counted as genuine:** consented visitors on `collegefbanalytics.com`, `www.collegefbanalytics.com` and the GitHub
  Pages project site.
- **Still `test`:** the workers.dev mirror, look-alike hosts, previews, local builds, `?analytics_test=1` and
  automated checks.
- **Bundle-size check corrected:**
  - pull requests now compare analytics against their own production base, instead of a fixed Nov 26 build;
  - a new absolute check rebuilds the app with a no-op analytics module, so analytics' total footprint can never pass
    10,240 gzip bytes. The limit is unchanged. Measured: 2,707 bytes in total; this change added 29.
- **Independent review:** approved with required changes, then approved after they were applied. Recorded on PR #261.

## Assessment

### 1. Commercial data permissions

Showing ads makes the site a commercial use of every published source. Based on `docs/knowledge/PERMISSION-REGISTER.md`
and the published files:

| Source | What is published | Commercial use | Status |
|---|---|---|---|
| CollegeFootballData (Terms of Use, Aug 12, 2026) | Games, ratings inputs, polls, lines comparison, team stats | Expressly permitted, including free or paid websites; attribution shipped | **Permitted**, with conditions below |
| NCAA.com (Terms of Service, Feb 21, 2023) | Named as the AP poll publisher and the CFP rankings source in `poll-snapshot.json`; bracket corroboration cited in `season-report.json` | "You may not … use for commercial purposes … any of the NCAA Content" | **Blocker B1** |
| Official school athletics feeds (ICS/RSS) | Final-score confirmations (CFBD reconciles) | Per-site terms unverified | Review item R1 |
| collegefootballplayoff.com | Official rankings, selections, format facts | Terms unread (rendered client-side) | Review item R2 |
| Kalshi, CBS Sports, ESPN, Sports Reference | None published (Kalshi display unavailable; CBS adapters inactive; ESPN and Sports Reference excluded) | n/a | Clear |
| SportsDataverse / nflverse | Derived team-season measures only; raw person-level data private | CC BY 4.0 with attribution, for what the packages own | Clear for derived measures |
| First-party editorial and models | All analysis, ratings and research | Own work | Clear |

**CFBD conditions to keep:**
- No standalone datasets or bulk downloads.
- No raw access for third parties.
- Not presented as official NCAA, conference or school data.
- The API tier must cover public traffic (L2 in `docs/PUBLIC-LAUNCH-2027.md`).
- Review item R3: the app's own JSON files are publicly fetchable. They are derived app data, not an offered download,
  but this should be confirmed against the "no standalone datasets" clause before ads are activated.

**Trademarks.** Team, conference, bowl and poll names are referential use. The site shows no third-party logos; its
only image is its own icon.

### 2. Privacy policy and consent

- **Today:** the About & Privacy and Privacy Details panels cover favorites storage, consent-gated analytics, GPC/DNT
  and hosting logs. There is no standalone privacy policy page.
- **Blocker B2.** AdSense requires a privacy policy that discloses:
  - that Google and third-party vendors use cookies (and similar technologies) to serve ads based on prior visits;
  - Google's use of advertising cookies;
  - how visitors opt out (Google Ads Settings; aboutads.info / youronlinechoices).

  It needs a stable public URL, linked from every page, and must be written and owner-approved before review.
- **Blocker B3.** Serving ads to users in the EEA, the UK or Switzerland requires a Google-certified consent management
  platform (IAB TCF). AdSense's own **Privacy & messaging** consent tool is free and meets this. It must be configured
  before any ads are served.
- **US state privacy laws:** offer an opt-out of "sale/sharing" for personalized ads (AdSense's US state regulations
  message), and keep honouring Global Privacy Control. Alternatively, serve only non-personalized ads.
- **Children:** the content isn't child-directed; don't tag it as child-directed.

### 3. Genuine visitor traffic measurement

- **Done:** consented visitors on the commercial domain count as genuine traffic (blocker B4, closed).
- **Limitation:** PostHog counts only visitors who consent. That is a lower bound on real traffic. Cloudflare's
  built-in zone analytics for `collegefbanalytics.com` (requests and unique visitors, collected at the edge from
  server logs, no script) is free in the owner's dashboard and gives the unconsented total.
- **Do not use the Web Analytics beacon:** it is a client-side script that Cloudflare injects into pages. It is
  was turned off by the owner on 2026-12-28 (blocker B5, closed) and must stay off. Use the two together: Cloudflare for volume,
  PostHog for consented behaviour.
- **What the AdSense review needs:** real, organic visitors to the commercial domain. Do not drive traffic with paid,
  incentivized or automated visits; automated checks run declined-consent and as test traffic.

### 4. Nonintrusive ad placement (recommendations, for when ads are approved)

Constraints from the permanent standards: the table design standard (`web/src/sticky-tables.css`), the 1,688 px Home
height limit, the 3,000 ms 4x-CPU budget, byte-identical `style.css` and `editorial-polish.css`, and the five
destinations.

**Placement**
- Put manually placed units in reserved, fixed-height slots between major sections:
  - Home: below the lead stories, never above the week's games;
  - Rankings and Research: between sections;
  - Team Profile: after the Overview summary.
- Never inside or between table rows, in sticky headers, in the pinned team column, in navigation, the My Teams
  picker, the consent dialog, the PWA install, update or offline screens, or the scenario tool.

**Format**
- Leave Auto ads off at first: they inject unpredictably and would break the Home height and table standards.
- No interstitials, anchor or sticky ads, or ads that shift content after load.
- Reserve each slot's height to avoid layout shift.

**Loading**
- Load the ad script only after the page is interactive, and only where the consent tool allows.
- Keep it out of the service worker's cache.
- Measure the CPU budget with ads on before release.

**Labelling and odds content**
- Label units "Advertisement".
- Keep ads away from prediction and market comparisons, so they are never mistaken for picks.
- Expect limited ad demand on the betting-market comparison pages (Google's gambling-content restrictions). Consider
  excluding those pages from ads.

### 5. AdSense content and site requirements

| Requirement | Status |
|---|---|
| Owned domain at the root, reachable over HTTPS | Met (`collegefbanalytics.com`) |
| Ownership verification | Met: meta tag in the head (verified on every publication) |
| Original, substantial content | Met: first-party models, rankings, forecasts, research, Season Recaps |
| Clear navigation | Met: five destinations; tested at five widths |
| Privacy policy | **Not met (B2)** |
| About / contact information | Partial: About & Privacy panel; feedback only through GitHub issues. Add a contact page with a monitored address the owner chooses |
| No policy-violating content | No known violations; betting-market comparisons are restricted (limited demand), not prohibited |
| Crawlable content | The site renders client-side; Google's crawler renders JavaScript. No `robots.txt` (crawling allowed) and no sitemap; add a sitemap and a meta description to help review |
| `ads.txt` | Not present. Add `google.com, pub-2940814737914585, DIRECT, f08c47fec0942fa0` at the domain root when ads are activated |
| Data rights for the commercial use | **Not met (B1)**; review items R1–R3 |

## Outstanding blockers before an AdSense review or ads

**Blockers**

| ID | Blocker | Remedy | Owner decision? |
|---|---|---|---|
| B1 | NCAA.com named as a source in published poll and CFP data; its terms prohibit commercial use | **Resolved for commercial publication (2026-12-29).** The Institute-first gateway (`docs/commercial/INSTITUTE-COMMERCIAL-ARCHITECTURE.md`) credits the AP ranks to CFBD, whose reconciliation supplied them. CFP was re-attributed after verification (PR #279). Commercial mode stops NCAA.com reads. NCAA permission is optional | Yes: approve and send the NCAA request; approve re-attributing this season's CFP field |
| B2 | No AdSense-compliant privacy policy page | **Contact channel done:** Email Routing for `contact@` was configured and verified by the owner on 2026-12-28. The contact page is PR #273. **Policy:** `privacy.html` is PR #269, revised and held for approval of the final wording | Yes: approve the policy wording. Optional: free "send as" for replies from `contact@` |
| B3 | No certified consent tool for EEA, UK and Switzerland visitors | Configure AdSense Privacy & messaging (free) at activation: `docs/commercial/ADS-ACTIVATION.md`. Controls that reopen the consent and US opt-out messages are prepared (PR #274) | Yes: AdSense account setting |
| B6 | About 9 MB of normalized CFBD responses committed to the public repository (81 files in `data/knowledge/acquired/` plus `data/cfbd-2026-{games,postseason}.json`); CFBD terms bar public bulk copies | **Not an AdSense blocker** (it concerns the Institute's repository, not the commercial site), but a genuine CFBD redistribution issue. Owner decision: move the files to the private store. **Done for the 81 files (2026-12-29):**
- Migration run 52454803276 copied the files to the private store and verified them from a fresh clone.
- Its parallel catalog build from the restored copy matched the repository copy (fingerprint `75c09b0d…`); the build without the files differed.
- The working-tree copy is removed and ignored; history is not rewritten. The catalog's evidence records still name the repository path, and the bytes remain in Git history.
- CI restores the files by hash before using them. Pull requests from forks and Dependabot have no access to the store, so their test jobs fail closed: the Institute accepts none of those.
- Normalized CFBD acquisition is paused: both workflows stop before acquiring. The store folder is shared and verified strictly against main's manifest, so a new acquisition needs a versioned store first (commit-pinned or content-addressed). That is a follow-up before the next normalized acquisition.
- The catalog's custody text still reads "public Git repository" and is a tracked follow-up. Correcting it re-versions every evidence record.
- `data/cfbd-2026-{games,postseason}.json` remain. | Yes: data-permission decision; any history rewrite |
| B7 | Terms unreadable from automation: Sidearm (school and conference feeds), collegefootballplayoff.com, stats.ncaa.org, College Poll Archive, AP and AFCA | Classified in `operations/source-rights.json`. College Poll Archive is `unresolved`: its links are dropped where another source corroborates. CFP and the Sidearm feeds are `unrestricted_fact` with precautionary questions Q3 and Q4. Q1 (AP and Coaches Poll rights) is escalated. None blocks AdSense | Yes: read and record the terms |

**Prepared, not active:** the advertising loader, placements, `ads.txt` and activation order (PR #270, `docs/commercial/ADS-ACTIVATION.md`). The sitemap, robots.txt, meta description, canonical URL and Open Graph tags are live (PR #266).

## Closed blockers
| ID | Blocker | Closed | Evidence |
|---|---|---|---|
| B5 | Cloudflare Web Analytics beacon (`static.cloudflareinsights.com/beacon.min.js`) injected into the commercial domain's HTML, outside the site's consent and GPC rules | 2026-12-28: the owner disabled Real User Monitoring for `collegefbanalytics.com` | Mirror run 52305518218: 333 of 333 files match on both addresses, no beacon in the receipt, AdSense tag present, all live journeys passed |
| B4 | Commercial-domain visitors not counted as genuine traffic | 2026-12-28: PR #261 merged after independent review; deployed as `d05f9915` | The deployed entry script classifies `collegefbanalytics.com` and `www.` as genuine. `privacy-and-browser` passed both bundle checks (per-PR increase and total analytics footprint, each at most 10,240 bytes) |

**Review items**

| ID | Item | Action |
|---|---|---|
| R1 | Per-site terms of school athletics feeds, and of stats.ncaa.org data used through sportsdataverse (`v5_ncaa_schedule_acquire`) | Review before ads |
| R2 | collegefootballplayoff.com terms (unread) | Read before ads |
| R3 | Publicly fetchable JSON vs CFBD's "no standalone datasets" clause | Confirm before ads |
| R4 | No contact page, sitemap or meta description | Add before review |

Nothing here is activated. Ads, ad scripts, `ads.txt` and the review request all wait for the owner.
