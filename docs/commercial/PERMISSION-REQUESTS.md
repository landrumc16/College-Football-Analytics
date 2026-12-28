# Commercial-use permission requests: drafts for owner approval (NOT SENT)

Both drafts are ready to send from `contact@collegefbanalytics.com` once Email Routing works and the owner approves.

**Rules:**
- Send nothing without the owner's approval.
- Never send the owner's personal address.
- A reply granting permission is saved in the private evidence store, and recorded in `docs/knowledge/PERMISSION-REGISTER.md`.
- The NCAA permission also takes effect in code: the owner sets `NCAA_COM_AUTHORIZED=true` as a repository variable, and the workflows pass it through. This is an owner security decision, deliberately not pre-wired.

## 1. NCAA.com: written permission for an advertising-supported site (required)

| Field | Value |
|---|---|
| To | The contact route named in the NCAA.com Terms of Service: http://www.ncaa.org/about/contact-ncaa. The form is on ncaa.org, which this session's network cannot open, so the owner submits it in a browser. Legal notices: `notice@wbd.com`, the operator's notice address in the same Terms |
| From | `contact@collegefbanalytics.com` |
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
- **No response, or a refusal, does not block launch.** Commercial mode (`operations/commercial-mode.json`) already stops every NCAA.com read once advertising is active. AP then comes from College Poll Archive with CFBD reconciliation; the CFP rankings from the committee's release and CFBD.
- **This season's record.** The 2026 CFP field in `data/cfp-selections-2026.json` names NCAA.com. It was used when the committee's site was behind a bot wall.
  - It stays as an immutable historical record.
  - Before activation its published provenance is re-attributed to the CFBD postseason reconciliation that confirmed it, with the original kept in the private archive. That change is planned in `NCAA-COM-MIGRATION-PLAN.md` and is not yet made.

## 2. CollegeFootballData: confirmation of scope (advisable)

CFBD's terms (effective August 12, 2026) expressly permit advertising-supported use, so this is confirmation, not permission.
- **Send as:** one email to `admin@collegefootballdata.com`.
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
- **Attribution.** "Data provided by CollegeFootballData.com" now appears on the contact page (PR #269). CFBD's terms recommend it.
