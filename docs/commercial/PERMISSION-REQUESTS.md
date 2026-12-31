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

## 3. Sidearm Sports and the conferences: box-score statistics (owner-approved development, 2026-12-30)

Needed before any box-score acquisition (`src/cfb_analytics/official_box_scores.py`, which refuses until the source
register records the answer). Research use and commercial use are asked separately, and so are team and individual
statistics.

**Step 1, no message needed:** read Sidearm's terms at https://sidearmsports.com/terms-of-service in a browser.
sidearmsports.com does not resolve from this session's network. Record what they say about automated access,
reuse of statistics and commercial use in `operations/source-rights.json` (entry "Official conference box scores",
`terms`).

**Step 2, if the terms are silent or restrictive:** send one message per conference. Use the communications or
media-relations contact on each site: Mountain West (themw.com), Sun Belt (sunbeltsports.org), MAC
(getsomemaction.com), American (theamerican.org), Big Ten (bigten.org). Send from `contact@` once outgoing mail is set up.

> College Football Analytics (https://collegefbanalytics.com) is a free, independent college football research site.
> We would like to read the public box-score pages on your website to compile team game statistics: first downs,
> rushing, passing, turnovers, penalties, third and fourth downs, red zone and time of possession. We would read
> each game's box score once after the game, identify ourselves, and follow your robots.txt and crawl delay.
>
> 1. May we use these team statistics for non-commercial research (our internal analysis and validation)?
> 2. May we show team statistics derived from them on our advertising-supported website, with credit to the
>    conference as the source?
> 3. Individual player statistics: may we include them in our research? May we publish them? (We would show nothing
>    beyond what your box score publishes, and nothing about any player beyond game statistics.)
> 4. Some of your pages return HTTP 403 to our crawler. We have not tried to get around that. Is there an approved
>    way to read them, or do you prefer that we do not?

**On a reply:**
- Store the reply in the private evidence store.
- Record each answer separately in the source register:
  - `class` and `terms` for team statistics;
  - `individual_statistics.research` and `individual_statistics.commercial` for player statistics.
- A "no" or no reply leaves the gate closed.
