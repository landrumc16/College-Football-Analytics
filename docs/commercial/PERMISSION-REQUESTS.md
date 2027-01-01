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

## 3. Priority requests: essential football facts (owner directive 2027-01-01; drafts for owner review, NOT SENT)

**Owner-review package:** all six messages in full, with their verified routes, are in
`docs/commercial/owner-review/F-essential-facts-permissions.md`.

**What comes first.** The owner's priority is permission to publish the essential facts: **final scores, schedules,
matchups and postseason advancement** (who advances in a bracket, and whom they play next). These six messages ask
only that. Statistics are a separate request (section 4), sent separately, so a slower answer on statistics never
holds up the facts.

**Why they are needed.** Every athletics calendar the Institute reads (106 schools), and the five conference sites
below, run on Sidearm Sports. Sidearm's terms of service are the site terms. They say:
- 2.1: content is "intended for your personal, noncommercial use";
- 4.2: "The Services shall be used only in a noncommercial manner";
- content may not be reproduced, distributed or exploited.

Since #305, those calendars are `research_only` for commercial use (`operations/source-rights.json`). The commercial
copy therefore withholds an official-only result, and everything that result decides, until CFBD confirms it
(`docs/commercial/ADS-ACTIVATION.md`). The safeguard stays in force whatever the answers are, until a permission is
recorded by owner decision.

**Who can grant what.** This is the reading of the terms. It is not a legal opinion; legal question Q4 stays open.

| Permission | Who can grant it | Basis |
|---|---|---|
| Waive the terms' noncommercial-use clauses (2.1, 4.2) | **Sidearm Sports.** The terms are Sidearm's contract with the user. | "These Terms of Use … a contract between you and us"; 2.1 and 4.2 |
| Content Sidearm owns (platform software, layout, code) | **Sidearm Sports** | 2.4: "The Content of the Services is owned or licensed to us" |
| Content the institutions supply: schedules, results, box scores, releases | **The institution**, and Sidearm only as far as its client contract lets it sublicense | 2.4 says "owned *or licensed*". The client contracts are not public, so whether Sidearm can sublicense client content is **unknown**. Sidearm's privacy policy also says it does not govern how client institutions use or share what they collect. |
| A conference's composite schedules and results | **The conference office** for its own site; each school for its own | Each conference publishes its own calendar |

So the Sidearm message asks for the waiver and asks who holds the authority, and the five conference messages ask the
content owners directly. A Sidearm waiver alone would not cover client content if Sidearm answers "ask the
institution".

**Verified recipients (checked 2026-12-31).**
- **Sidearm Sports:** the contact page `https://sidearmsports.com/contact` (discovery phase 4, run 53046423339). The one
  address on it is not a role mailbox and was not kept.
- **American:** `info@theamerican.org`, a role mailbox in its staff directory.
- **Mountain West, Sun Belt, MAC and Big Ten:** each has an official staff directory (same run):
  - `https://themw.com/staff-directory`
  - `https://sunbeltsports.org/staff-directory`
  - `https://getsomemaction.com/staff-directory`
  - `https://bigten.org/staff-directory`

  None lists a role mailbox. The named staff addresses they list were seen but not kept.
- **The recipient is the owner's choice:** the communications or media-relations office, read in a browser at sending
  time. No personal address is stored in this repository.

**How to send.** From `contact@collegefbanalytics.com` once outgoing mail is set up (see "How to send" above). Send
the Sidearm message and the five conference messages together.

### 3a. Sidearm Sports

> Subject: Permission request: final scores, schedules and matchups from Sidearm-hosted athletics sites
>
> Hello,
>
> College Football Analytics (https://collegefbanalytics.com) is a free, independent college football research site.
> Our automated reader identifies itself honestly, follows each site's robots.txt and crawl delay, and reads only the
> public football calendars (ICS) on athletics websites hosted on the Sidearm platform.
>
> Your terms of service say the content is for personal, noncommercial use (sections 2.1 and 4.2). We are asking
> permission to show four kinds of football facts on our advertising-supported website, credited to the school or
> conference: **final scores, schedules, matchups and postseason advancement** (which team advances and whom it plays
> next). We copy no articles, photos, logos or video, and no site design: only the facts.
>
> 1. Will Sidearm permit this use of these facts under its terms of service?
> 2. Your terms say content is "owned or licensed to" Sidearm. For the schedules and results your client schools and
>    conferences supply, can Sidearm grant this permission, or should we ask each institution?
>
> We will follow any conditions you set (credit wording, rate limits, a preferred feed). We are not asking for paid
> data or for access beyond what the public sites offer. A separate, later request will ask about statistics.
>
> Thank you,
> College Football Analytics — contact@collegefbanalytics.com

### 3b. Mountain West Conference (themw.com)

> Subject: Permission to show Mountain West football scores, schedules and matchups
>
> Hello,
>
> College Football Analytics (https://collegefbanalytics.com) is a free, independent college football research site.
> We read the public football calendar (ICS) on themw.com. Our reader identifies itself and follows your robots.txt
> and crawl delay.
>
> 1. May we show the **final scores, schedules, matchups and postseason advancement** (which team advances and whom it
>    plays next) from your calendar on our advertising-supported website, credited to the Mountain West? We copy no
>    text, logos or photos: only the facts.
> 2. Your site's terms link to Sidearm Sports' terms of service. Is the Mountain West the right party to grant this,
>    or should we also ask Sidearm?
>
> A separate, later request will ask about statistics.
>
> Thank you,
> College Football Analytics — contact@collegefbanalytics.com

### 3c. Sun Belt Conference (sunbeltsports.org)

The same message as 3b, with "sunbeltsports.org" and "the Sun Belt Conference".

### 3d. Mid-American Conference (getsomemaction.com)

The same message as 3b, with "getsomemaction.com" and "the MAC". Its calendar page returned HTTP 403 during the
investigation, so add question 3: "Some of your pages return HTTP 403 to our reader. We have not tried to get around
that. Is there an approved way to read your football calendar, or would you prefer we do not?"

### 3e. American Athletic Conference (theamerican.org)

The same message as 3d (with the HTTP 403 question), with "theamerican.org" and "The American". Recipient:
`info@theamerican.org`.

### 3f. Big Ten Conference (bigten.org)

The same message as 3d (with the HTTP 403 question), with "bigten.org" and "the Big Ten".

**On a reply:**
- Store it in the private evidence store and record it in `docs/knowledge/PERMISSION-REGISTER.md`.
- **A permission** is recorded in a reviewed PR, by owner decision, as the basis for `commercially_authorized`: for
  every Sidearm calendar if Sidearm can grant for its clients, otherwise for the conference that granted. The
  commercial gateway then shows those results, and the advancement they decide, without waiting for CFBD.
- **"Ask each institution":** the conference replies cover the conference sites. Individual schools are asked only if
  the owner decides to.
- **A "no", or no reply:** leaves everything as it is. Results appear commercially once CFBD confirms them.

**Cost:** none. No paid data, license or legal service is requested. Any offer that carries a cost goes to the owner
and is not accepted.

## 4. Separate requests: statistics (to send after, or apart from, section 3; drafts for owner review, NOT SENT)

This covers team statistics, individual player statistics and research use. It is needed before any box-score
acquisition: `src/cfb_analytics/official_box_scores.py` refuses until the source register records the answer. Research
and commercial use are asked separately, and so are team and individual statistics.

**What the sites publish (checked 2026-12-31).**
- Box-score pages, plus an HTML print version (`/document.aspx?…&type=boxscore`). No PDF, XML or CSV download was
  found.
- robots.txt allows box-score pages (it disallows `/services/` and `print=true`).
- The Big 12, Conference USA and American sites returned HTTP 403 to this check. That was not bypassed. From GitHub
  Actions on 2026-12-31, all three answered normally.

**Player statistics need two decisions.** The publishing institution's permission, **and** the owner's
data-permission decision. The Institute's rule "Do not acquire or publish restricted person-level information"
stays in force until the owner decides.

### 4a. To Sidearm Sports and each conference (one message each; same recipients as section 3)

> Subject: Permission to use football box-score statistics
>
> Hello,
>
> Following our earlier request about scores and schedules, College Football Analytics
> (https://collegefbanalytics.com) would like to read the football box scores published on [site], once after each
> game. Our reader identifies itself and follows your robots.txt and crawl delay. We would compile team game
> statistics: first downs, rushing, passing, turnovers, penalties, third and fourth downs, red zone and time of
> possession.
>
> 1. May we use these team statistics for non-commercial research (internal analysis and validation)?
> 2. May we show team statistics derived from them on our advertising-supported website, credited to [the conference
>    or school]?
> 3. Individual player statistics: may we include them in our research, and may we publish them? We would show
>    nothing beyond the game statistics your box score publishes.
> 4. May we keep these statistics in our research archive and use them in published analysis?
>
> Thank you,
> College Football Analytics — contact@collegefbanalytics.com

For the Sun Belt, add: "Box scores were not found on your football pages. If they are published elsewhere on your site,
could you point us to them?"

**On a reply:**
- Record each answer separately: `class` and `terms` for team statistics, and `individual_statistics.research` and
  `individual_statistics.commercial` for player statistics.
- `official_box_scores.py` still refuses until the register records the answer.
- A "no", or no reply, leaves the gate closed.
