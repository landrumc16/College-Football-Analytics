# Commercial-use permission requests: drafts for owner approval (NOT SENT)

> **Off the critical launch path (owner direction, 2026-12-29).** Neither request below is required for the AdSense
> review or for advertising. Under the Institute-first architecture
> (`INSTITUTE-COMMERCIAL-ARCHITECTURE.md`), NCAA.com is simply not used commercially. The CFP results are credited to
> the College Football Playoff, the AP ranks to CFBD, and the commercial gateway withholds anything ineligible.
> CFBD's published terms already permit ad-supported use with attribution. The drafts are kept as optional
> improvements: written NCAA permission would let NCAA.com corroborate commercially, and a CFBD reply would confirm
> scope. Sending either is the owner's choice.

## How to send: status 2026-12-28

**Incoming mail works.** The owner configured Cloudflare Email Routing for `contact@collegefbanalytics.com`, verified the destination, and received an external test message. Replies to `contact@` reach the owner.

**Outgoing mail is not configured.** Nothing can yet be sent *from* `contact@`. So:

| Request | Channel | Can it be sent now with only the official address shown? |
|---|---|---|
| NCAA.com | The NCAA's web contact form (http://www.ncaa.org/about/contact-ncaa) | **Yes.** Enter `contact@collegefbanalytics.com` as the email address on the form. The reply arrives through Email Routing, and no outgoing mail is needed |
| CollegeFootballData | Email to `admin@collegefootballdata.com` | **Not yet.** Sending from the private mailbox would show the private address to CFBD. Either set up free "send mail as" first (below), or accept that CFBD sees the private address. CFBD's community Discord is the other channel its terms name |

**Free outgoing option (no cost, owner action):** if the destination mailbox is Gmail:
1. Settings → Accounts → **Send mail as** → add `contact@collegefbanalytics.com`.
2. Use Gmail's SMTP server (`smtp.gmail.com`, port 587) with a Google app password.
3. Confirm with the code Gmail sends, which arrives through Email Routing.
4. Extend the domain's SPF record to `v=spf1 include:_spf.mx.cloudflare.net include:_spf.google.com ~all`.

Other free mailboxes have similar alias features. Details: `EMAIL-ROUTING.md`.

**Rules:**
- Send nothing without the owner's approval.
- Never put the owner's personal address in a public page or file.
- Save a reply granting permission in the private evidence store, and record it in `docs/knowledge/PERMISSION-REGISTER.md`.
- The NCAA permission takes effect in code only when the owner sets `NCAA_COM_AUTHORIZED=true` (a repository variable passed to the workflows). This is an owner security decision, deliberately not pre-wired.

## 1. NCAA.com: written permission for an advertising-supported site (optional; not required for launch)

| Field | Value |
|---|---|
| To | The contact route named in the NCAA.com Terms of Service: http://www.ncaa.org/about/contact-ncaa. The form is on ncaa.org, which this session's network cannot open, so the owner submits it in a browser. Legal notices: `notice@wbd.com`, the operator's notice address in the same Terms |
| Reply address on the form | `contact@collegefbanalytics.com` (receiving works) |
| Basis | NCAA.com Terms of Service, last updated February 21, 2023. They prohibit "use for commercial purposes" of NCAA Content, and bar Commercial Sites from linking without written permission |

> **Subject:** Request for written permission: factual rankings information on an independent, ad-supported college football site
>
> Hello,
>
> I operate College Football Analytics (https://collegefbanalytics.com), a free, independent college football ratings
> and research website, unaffiliated with the NCAA. We intend to support the site with advertising, which we understand
> may make it a "Commercial Site" under the NCAA.com Terms of Service (last updated February 21, 2023). Before
> advertising begins, we are asking for written permission for the limited use below, or confirmation that you do not
> permit it.
>
> **What we would like to do**
> 1. Read three NCAA.com pages with an identified automated client: the Associated Press Top 25 page
>    (/rankings/football/fbs/associated-press), the College Football Playoff rankings page, and the FBS bracket page.
>    The client is `cfb-analytics-polls/1.0`, with a link to our public source code. It reads a few times on release days
>    and during the bowl season, honours robots.txt and caches each page.
> 2. Use only the factual information on those pages (team names, ranks, records and playoff seeds) to confirm and
>    display the rankings in our own presentation.
> 3. Name "NCAA.com" as a source, with at most a plain word link to the NCAA.com home page, kept apart from any
>    advertising.
>
> **What we would not do**
> We would copy no articles, text, layouts, photographs, video, logos or other marks. We would not suggest that the
> NCAA endorses or is affiliated with the site, and would offer no feed, download or API of the information.
>
> If permission is possible, a short written reply confirming the scope above is all we need. If it is not, please tell
> us; we will stop all automated use of NCAA.com and remove its name and links from the site before advertising begins.
> We already have alternative sources for the same factual rankings.
>
> Thank you for your time.
>
> [Owner's name]
> College Football Analytics, https://collegefbanalytics.com
> contact@collegefbanalytics.com

**Owner notes:**
- **No response, or a refusal, does not block launch.** Commercial mode (`operations/commercial-mode.json`, PR #268) stops every NCAA.com read once advertising is active. AP then comes from College Poll Archive with CFBD reconciliation; the CFP rankings from the committee's release and CFBD.
- **This season's record: resolved (PR #279).** The 2026 CFP Rankings and the official field were acquired from NCAA.com while the committee's site was unreadable.
  - On 2026-12-29 both were checked against collegefootballplayoff.com: 25 of 25 positions and 12 of 12 seeds match.
  - The published attribution is now the College Football Playoff. The original NCAA.com provenance is preserved in `operations/commercial-alternatives/cfp-2026-final.json`.
  - Research records that only cite NCAA.com articles are registered citations (`operations/commercial-citations.json`).
  - The only remaining restricted entry is the AP Top 25 publisher. It depends on this request, the CFBD confirmation (§2) or the College Poll Archive terms.

## 2. CollegeFootballData: confirmation of scope (optional; the published terms already permit ad-supported use)

CFBD's terms (effective August 12, 2026) expressly permit advertising-supported use, so this is confirmation, not permission.
- **Send as:** one email to `admin@collegefootballdata.com`, from `contact@` once outgoing mail is set up (see above).
- **Contents:** the existing seven-question draft in `docs/knowledge/CFBD-PERMISSION-REQUEST-DRAFT.md`, plus the two questions below.

> 8. Our site will carry advertising at https://collegefbanalytics.com. Does the written authorization you gave for
>    per-team betting-line files (closing spread and total, one provider, team and game pages only) continue to apply
>    to an advertising-supported site?
> 9. Our public source repository contains normalized copies of CFBD responses (about 9 MB: 81 files under
>    `data/knowledge/acquired/`, plus the 2026 games and postseason files), committed by our acquisition runs. Do you
>    consider this within "reasonable display", or would you like us to move these files to our private store and keep
>    only derived results and receipts in public? We are glad to do the latter.

**Owner decision (data permissions):**
- **Moving the files.** Whatever CFBD answers, the lowest-risk course is to move those 81 files and the two season files to the private store (`cfb-analytics-private-data`). Public copies would keep only receipts, hashes and derived outputs.
  - The code reading them must switch to the private store first, with parallel testing.
- **History.** Past commits would still hold the files. Rewriting public history needs a force-push, which the rules forbid without the owner.
- **Attribution.** "Data provided by CollegeFootballData.com" appears on the live contact page (PR #273). CFBD's terms recommend it.

## 3. Sidearm Sports and the conferences: box-score statistics (owner-approved development, 2026-12-30; drafts for owner review 2026-12-31, NOT SENT)

Needed before any box-score acquisition (`src/cfb_analytics/official_box_scores.py` refuses until the source register
records the answer). Research and commercial use are asked separately, and so are team and individual statistics.

**Which terms apply.**
- The Mountain West, Sun Belt and Pac-12 sites link their "Terms of Service" to `http://sidearmsports.com/terms-of-service`. So Sidearm's terms are the site terms; each conference owns its content.
- Sidearm's privacy policy says it does not govern how client institutions use or share what they collect.
- **Terms read 2026-12-31** by the discovery collector (run 52997950161). There is no clause on automated access. The terms say content is for "personal, noncommercial use" (2.1), the "Services shall be used only in a noncommercial manner" (4.2), and content may not be reproduced or distributed. These requests are therefore needed for any commercial use. See `operations/source-rights.json` and `docs/SOURCE-COVERAGE.md`.

**What the sites publish (checked 2026-12-31).**
- Box-score pages, plus an HTML print version (`/document.aspx?…&type=boxscore`). No PDF, XML or CSV download was found.
- robots.txt allows box-score pages (it disallows `/services/` and `print=true`).
- The Big 12, Conference USA and American sites returned HTTP 403 to this check. That was not bypassed. From GitHub Actions on 2026-12-31, all three answered normally.

**Verified recipients (2026-12-31).**
- **American:** `info@theamerican.org`, a role mailbox in its staff directory.
- **Mountain West, Sun Belt, MAC and Big Ten:** each has an official staff directory (discovery phase 4, run 53046423339):
  - `https://themw.com/staff-directory`
  - `https://sunbeltsports.org/staff-directory`
  - `https://getsomemaction.com/staff-directory`
  - `https://bigten.org/staff-directory`

  None lists a role mailbox. The named staff addresses they list were seen but not kept (phase 3 found no contact link
  on the home pages).
- **The recipient is the owner's choice:** the office of communications or media relations listed in each directory,
  read in a browser at sending time. No personal address is stored in this repository.

These requests are now needed for any commercial use of these conferences' results. Until permission is recorded, the
commercial copy shows such results only once CFBD confirms them.

**How to send.** One message per conference, to the communications or media-relations contact in each site's staff
directory, from `contact@` once outgoing mail is set up. The five drafts differ only in the salutation and the site.

**On a reply:**
- Store the reply in the private evidence store.
- Record each answer separately: `class` and `terms` for team statistics, and `individual_statistics.research` and `individual_statistics.commercial` for player statistics.
- A "no", or no reply, leaves the gate closed.

### 3a. Mountain West Conference (themw.com)

> Subject: Permission to use football box-score statistics from themw.com
>
> Hello,
>
> College Football Analytics (https://collegefbanalytics.com) is a free, independent college football research site.
> We would like to read the football box scores published on themw.com, once after each game, to compile team game
> statistics: first downs, rushing, passing, turnovers, penalties, third and fourth downs, red zone and time of
> possession. Our crawler identifies itself and follows your robots.txt and crawl delay.
>
> We also read your public football calendar (ICS) for schedules, matchups and final scores.
>
> 1. May we use these team statistics for non-commercial research (internal analysis and validation)?
> 2. May we show team statistics derived from them on our advertising-supported website, credited to the Mountain West?
> 2a. May we show the final scores, schedules and matchups from your calendar on that website, credited to the
>     Mountain West? We copy no text, logos or photos: only the facts.
> 3. Individual player statistics: may we include them in our research, and may we publish them? We would show
>    nothing beyond the game statistics your box score publishes.
> 4. Your site's terms link to Sidearm Sports' terms of service. Is the Mountain West the right party to grant this,
>    or should we also ask Sidearm?
>
> Thank you,
> College Football Analytics — contact@collegefbanalytics.com

### 3b. Sun Belt Conference (sunbeltsports.org)

The same message, with "sunbeltsports.org" and "the Sun Belt Conference". Box scores were not found on this site's
football pages during the investigation. Add: "If football box scores are published elsewhere on your site, could
you point us to them?"

### 3c. Mid-American Conference (getsomemaction.com)

The same message, with "getsomemaction.com" and "the MAC". Its calendar page returned HTTP 403 during the
investigation. Add question 5: "Some of your pages return HTTP 403 to our crawler. We have not tried to get around
that. Is there an approved way to read them, or would you prefer we do not?"

### 3d. American Athletic Conference (theamerican.org)

The same message as 3c (with the HTTP 403 question), with "theamerican.org" and "The American".

### 3e. Big Ten Conference (bigten.org)

The same message as 3c (with the HTTP 403 question), with "bigten.org" and "the Big Ten". The Big Ten's calendar is
also unreadable to our results feed, so add: "Your football calendar returns HTTP 403 as well. Would you allow our
crawler to read it for final scores?"

## 4. Sidearm Sports: factual data, research and commercial publication (owner directive 2026-12-31; draft for owner review, NOT SENT)

**Why Sidearm.** All 106 school calendars the Institute reads, and the conference sites, run on Sidearm Sports.
Sidearm's terms of service are the site terms. They say:
- 2.1: content is "intended for your personal, noncommercial use";
- 4.2: "The Services shall be used only in a noncommercial manner";
- content may not be reproduced, distributed or exploited.

One written permission from Sidearm would therefore lift the contractual restriction for every Sidearm site at once.
Until a permission is recorded, these sources stay `research_only` for commercial use (`operations/source-rights.json`).

**Who can grant what.** This is the reading of the terms. It is not a legal opinion; legal question Q4 stays open.

| Permission | Who can grant it | Basis |
|---|---|---|
| Waive the terms' noncommercial-use clauses (2.1, 4.2) for the Institute | **Sidearm Sports.** The terms are Sidearm's contract with the user. | "These Terms of Use … a contract between you and us"; 2.1 and 4.2 |
| Use of content Sidearm owns (platform software, its own layout and code) | **Sidearm Sports** | 2.4: "The Content of the Services is owned or licensed to us" |
| Use of content the institutions supply: schedules, results, box scores, statistics and releases | **The institution**, and Sidearm only as far as its client contract lets it sublicense | 2.4 says "owned *or licensed*". The client contracts are not public, so whether Sidearm can sublicense client content is **unknown**. Sidearm's privacy policy also says it does not govern how client institutions use or share what they collect. |
| Conference-wide schedules and results | **The conference office** for its own site; each school for its own | Each conference publishes its own composite calendar |
| Person-level player statistics | The institution or conference that publishes them, **and the owner's data-permission decision** | Even with outside permission, the Institute's rule "Do not acquire or publish restricted person-level information" stays in force. Player statistics are acquired only by a separate owner decision. |

**So the request asks Sidearm two things:**
1. Will Sidearm waive its terms' noncommercial-use restriction for the factual uses below?
2. For client content, can Sidearm grant permission, or must each institution grant it?

The five conference requests (section 3) go out alongside it. They ask the same factual questions of the content
owners. A "yes" from Sidearm on question 1 alone would not cover client content if Sidearm answers question 2 with
"ask the institution".

**Recipient.** Sidearm's contact page, `https://sidearmsports.com/contact` (read 2026-12-31, discovery phase 4, run
53046423339). The one address on it is not a role mailbox and was not kept. Send through the address or form on that
page, read in a browser at sending time, from `contact@` once outgoing mail is set up.

> Subject: Permission request: factual football data from Sidearm-hosted athletics sites
>
> Hello,
>
> College Football Analytics (https://collegefbanalytics.com) is a free, independent college football research site.
> Our automated reader identifies itself honestly, follows each site's robots.txt and crawl delay, and reads only
> public pages and calendar feeds.
>
> We read the public football calendars (ICS) and box scores on athletics websites hosted on the Sidearm platform. Your
> terms of service say the content is for personal, noncommercial use (sections 2.1 and 4.2). We are asking for
> permission for the uses below, each separately. We use only facts. We copy no articles, photos, logos or video, and
> no site design.
>
> 1. **Final scores, schedules and matchups.** May we use them for research, and show them on our
>    advertising-supported website with credit to the school or conference?
> 2. **Team game statistics** from box scores (first downs, rushing, passing, turnovers, penalties, third and fourth
>    downs, red zone, time of possession). May we use them for research, and show them on that website?
> 3. **Individual player statistics** as published in box scores. May we use them for research, and may we publish
>    them? We would show nothing beyond what the box score publishes.
> 4. **Institutional research.** May we keep these facts in our research archive and use them in published analysis?
> 5. **Authority.** Your terms say the content is "owned or licensed to" Sidearm. For content your client schools and
>    conferences supply, can Sidearm grant these permissions, or should we ask each institution? If only some, which?
>
> Any conditions you set (credit wording, rate limits, a preferred feed or endpoint, exclusions) we will follow. We are
> not asking for paid data or for access beyond what the public sites offer.
>
> Thank you,
> College Football Analytics — contact@collegefbanalytics.com

**On a reply:**
- Store it in the private evidence store and record it in `docs/knowledge/PERMISSION-REGISTER.md`.
- **Score, schedule and matchup permission:** changes the class of "Official athletics calendars" to
  `commercially_authorized`, with the permission as its basis. The change is an owner decision in a reviewed PR. The
  commercial gateway then shows those results without waiting for CFBD.
- **Statistics permission:** recorded separately per question (team, individual, research, commercial).
  `official_box_scores.py` still refuses until the register records it, and player statistics also need the owner's
  data-permission decision.
- **An answer to question 5 that says "ask each institution":** the conference requests (section 3) cover the
  conference sites. Individual schools are asked only if the owner decides to.
- **A "no", or no reply:** leaves everything as it is.

**Cost:** none. No paid data, license or legal service is requested. Any offer that carries a cost goes to the owner
and is not accepted.
