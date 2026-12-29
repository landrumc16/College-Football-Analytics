# Institute and Commercial Division (owner-approved, 2026-12-29)

## Responsibilities
| | The Institute | The Commercial Division |
|---|---|---|
| Role | Collects, validates, researches and preserves football information | Publishes eligible Institute information on the advertising-supported commercial domain |
| Holds | The repository, the Master Knowledge Library, the rankings, predictions and methods, and the GitHub Pages publication (no advertising) | Nothing of its own: it receives the Institute's publication through the gateway |
| Independence | Methods, rankings and research are never shaped by commercial interests; advertisers have no influence | Advertising, future Football Staff AI, memberships and communities; ads load only on `collegefbanalytics.com` (`ads/adsLoader.ts`) |

The Commercial Division never collects anything itself and has no database of its own. The commercial domain is built
from the Institute's GitHub Pages deployment (`.github/workflows/cloudflare-mirror.yml`), passed through the
commercial gateway.

## Information classes
`operations/source-rights.json` assesses every acquisition publisher on six questions:
- publicly known facts;
- copyrighted expression;
- automated-acquisition restrictions;
- contractual obligations;
- database-redistribution restrictions;
- precautionary internal policy.

It assigns one class:

| Class | Commercial publication |
|---|---|
| `unrestricted_fact` | Yes: public facts in our own presentation, with nothing copied and no contract restricting how they were acquired |
| `commercially_authorized` | Yes: the terms or licence permit advertising-supported use (with attribution) |
| `research_only` | No: the Institute keeps and uses it; it is never published commercially on its own authority |
| `unresolved` | No, until the owner records a decision |

Original provenance, acquisition method, evidence and restrictions stay in the Institute records unchanged.

## Commercial publication gateway (`scripts/commercial_gateway.py`)
- **Scanning:** it reuses the commercial guard's provenance scanner and the registry. A provenance value naming a `research_only` or `unresolved` publisher is ineligible, unless that publisher's permission variable is `true`.
- **Rules:** each rule moves restricted material out of the commercial copy; none hides it.
  - `poll-reconciled-by-cfbd`: when a poll's verification is `cfbd_reconciled`, its ranks are exactly CFBD's (`poll_refresh.reconcile_with_cfbd`), so the commercial copy credits CollegeFootballData. Otherwise that poll alone is withheld: an empty list plus `{poll}_withheld`. The rest of the site is unaffected.
  - `corroborated-links`: a list of corroborating links drops ineligible links only while a link to an **eligible, registered** publisher still supports the fact. An unassessed host never becomes the commercial authority for a fact by elimination.
  - When a poll is withheld, the snapshot's overall `source` description is rebuilt from the commercial fields.
- **Fail-closed:** anything no rule handles is `unhandled`. Once advertising is active, that fails the mirror run before deployment.
- **Never changes Institute data.** It edits only the commercial package and updates its hashes, so the parity verification still compares exact bytes.
- **While advertising is off:** it writes `commercial-gateway-receipt.json` and changes nothing.
- **Commercial guard:** when advertising is active, `scripts/commercial_guard.py` judges the commercial copy of the published data (and the gateway's unhandled findings), not the Institute's own records. Research records stay covered by the citation register.
- **Parallel test (2026-12-29),** run on a fresh package of the live GitHub Pages site:
  - `poll-snapshot.json`: AP re-credited to CFBD.
  - **One item is unhandled, so the gateway fails closed:** `v5-program-report-cards.json` `current_season.preseason` cites the 2026 preseason AP and Coaches polls only to College Poll Archive (`unresolved`) and fbschedules.com (not assessed). The Institute holds no CFBD copy of the 2026 preseason polls.
  - Resolution, either of:
    - the owner assesses fbschedules.com (a cited news report) or College Poll Archive (Q2);
    - the Institute adds a commercially authorized corroboration of the 2026 preseason polls through its normal acquisition.
  - Until then, advertising activation would fail before deployment, by design.
  - Unregistered hosts reported: `fbschedules.com`, `github.com`, `raw.githubusercontent.com`.

## Verified eligibility and unread terms (2026-12-29)
Each publisher records `terms.status` (`read` or `unreadable`) and an `eligibility_basis`.

| Basis | Publishers |
|---|---|
| `verified_terms`: terms or licence read and permitting ad-supported use | CollegeFootballData, SportsDataverse |
| `public_fact_terms_unread`: a working classification only, by owner direction | College Football Playoff, Official athletics calendars |
| `research_only`: terms read and restrictive | NCAA.com, CBS Sports |
| `unresolved`: terms unread | College Poll Archive |

Inaccessible terms and publisher silence are **never** recorded as permission; a test enforces this.

Terms reading on 2026-12-29 failed for every site still to be assessed:
- DNS failure from this environment: fbschedules.com, collegepollarchive.com and sidearmsports.com.
- Automated fetching refused: usatoday.com, apnews.com and ap.org.
- No text returned: the CFP terms page, which is a scripted page.

The questions stay open for a reading in a browser.

The CFP Rankings also have a verified-eligible corroboration: `cfp_publish` publishes them only when they match CFBD's committee poll for the same week.

## Reassessment of the commercial blockers
| Blocker | Facts | Expression | Automated acquisition | Contract | Database | Precaution | Conclusion |
|---|---|---|---|---|---|---|---|
| B1 NCAA.com | Ranks and seeds are public facts, also supplied by their originators | None used | Allowed by robots.txt | **Terms prohibit commercial use of NCAA Content and linking by Commercial Sites** | n/a | Commercial mode stops reads | **Permission is not required for the facts.** It would be required only to keep acquiring from NCAA.com, so stop using NCAA.com commercially. CFP: re-attributed after verification (PR #279). AP: re-credited to CFBD by the gateway. **No longer blocks AdSense.** |
| AP Top 25 and Coaches Poll as products | Weekly ranks reported nationally as news | No text, ballots or marks | Through CFBD | CFBD permits ad-supported display | n/a | Name the poll | Published as facts acquired through CFBD. **Legal question Q1 escalated**; not a blocker by the owner's direction not to assume blanket permission for facts |
| B6 CFBD raw responses in the public repository | — | — | — | CFBD terms bar public bulk copies | **Genuine redistribution issue** | — | **Real, but in the Institute's repository, not the commercial site, so not an AdSense blocker.** Owner decision: move the files to the private store (parallel-tested, reversible) |
| B7 College Poll Archive | Facts | None | Terms unread | Unknown | Unknown | Withheld | `unresolved`: its links are dropped where another source corroborates. **Q2** |
| B7 College Football Playoff | Public announcements | None | No restriction found | No terms page found | n/a | Owner confirms the footer | `unrestricted_fact`. **Q3** (precautionary) |
| B7 Sidearm school and conference feeds | Final scores | None; we link to the school page | Public ICS feeds made for subscription; robots.txt checked | Terms unread | n/a | Provisional until CFBD confirms | `unrestricted_fact`. **Q4** (precautionary) |
| CBS Sports | Ranks | None | Adapters inactive | Terms are noncommercial | Prohibited | Inactive | `research_only`; cited only in research records |

The legal questions (Q1–Q4) are stated in `operations/source-rights.json` for appropriate review. The working
classification follows the owner's direction, and an owner decision can change any class without a code change.
