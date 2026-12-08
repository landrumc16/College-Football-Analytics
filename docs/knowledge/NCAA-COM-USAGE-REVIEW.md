# NCAA.com usage review (for the owner; no production change made)

**Status:** a compliance review of how the existing production code uses NCAA.com.
- This branch changes nothing in production.
- Any change belongs to Version 10 maintenance, with your approval at a tested SHA.
- Terms read on 2026-12-08: NCAA.com Terms of Service, "last updated on: February 21, 2023", and `www.ncaa.com/robots.txt`.

## What the production code does with NCAA.com

| Code | What it fetches | Role | What reaches the public app |
|---|---|---|---|
| `src/cfb_analytics/poll_sources.py` `NCAA_AP` | NCAA.com AP Top 25 page | **Authoritative** AP source; College Poll Archive and CFBD confirm or resolve disputes | Rank and team for 25 teams. Points and records are parsed and checked; the poll snapshot carries the ranks |
| `poll_sources.py` `NCAA_CFP` | NCAA.com CFP rankings page | Secondary (the CFP's own site is authoritative) | Only when it agrees with the authoritative source |
| `src/cfb_analytics/cfp_selections.py` `NCAA_BRACKET` | NCAA.com 2026 bracket page | Secondary corroboration of the official selections | Seeds and teams, corroborated against collegefootballplayoff.com |
| `src/cfb_analytics/cfp.py` `GROUP_BID_SOURCE` | Nothing at run time | A citation URL to an NCAA.com explainer article (read Dec 3) | The interpretation is described in our own words, with the link |

All requests identify themselves as `cfb-analytics-polls/1.0` with the repository URL.

## What the terms and robots.txt say (verified)

- **Contract.** "You may not modify, reproduce, publish, transmit, … create derivative works, use for commercial purposes, or in any way exploit, any of the NCAA Content, in whole or in part except as provided in these Terms of Service."
- **Copyright.** The operator claims "a copyright in the selection, coordination, arrangement, and enhancement of such content" as a collective work.
- **Scope.** The right to use the services is "personal to you".
- **Automated access.** No clause about robots, spiders or scraping was found in the text read.
- **robots.txt.** The general rule (`User-agent: *`) does not disallow `/rankings/` or `/brackets/`. Named AI and data-collection crawlers are disallowed from the whole site. Our client is not one of them, but robots.txt is a crawling convention, not a licence.

## Analysis, by kind of right

| Kind | Assessment |
|---|---|
| **Facts** | A team's rank in a poll and a seed in the bracket are facts that originate with the AP and the CFP committee, not with NCAA.com. Facts as such are generally not protected by copyright. |
| **Copyright** | NCAA.com's selection and arrangement (page layout, tables) and its articles are protected. We do not copy layout or text; we publish our own presentation of 25 ranks. Points and records also originate with the AP. |
| **Contract** | This is the real issue. The terms bind users of the site regardless of copyright, and they prohibit publishing or deriving from "NCAA Content … in part". Automated reading to republish ranks is hard to reconcile with that wording. |
| **Trademarks** | Team and poll names are used only to identify the facts. That is ordinary referential use and needs no change. |
| **Likeness** | None involved. |

**Consistency with the project's own precedent.** On Nov 30 the project reviewed CBS Sports' terms, which have similar wording. It kept the CBS adapters **inactive** unless written permission is recorded (`CBS_POLLS_AUTHORIZED`). NCAA.com has comparably restrictive terms but is active, and is the *authoritative* AP source. The two decisions are inconsistent.

## Options for the owner

| Option | Effect | Trade-off |
|---|---|---|
| A. Make NCAA.com verification-only | AP ranks are published from a permitted source; NCAA.com is read only to corroborate | Still "use" of the site under its terms, but nothing derived from it is published |
| B. **Remove NCAA.com from automated use** (recommended) | AP ranks from CFBD's rankings endpoint (derived outputs permitted by its terms) and College Poll Archive confirmation (already used). CFP ranks and selections from collegefootballplayoff.com (already authoritative; its terms page renders client-side and was not readable here, so read it before relying further) | AP ranks may publish later on poll day: CFBD's lag was the reason NCAA.com became authoritative. Measure the delay in the latency ledger before deciding |
| C. Ask NCAA.com for permission | Written permission would settle it | Their "Contact Us" page is the stated channel; nothing is drafted or sent |

**Recommendation:** decide B or C as a Version 10 maintenance item, with your approval at a tested SHA, separate from this branch. Until then:
- the Records Room files no content from NCAA.com;
- the explainer article stays a citation only (link plus our own words).

Nothing here is legal advice. It applies the terms as written, and a lawyer can confirm the contract question.
