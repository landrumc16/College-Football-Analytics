# Research bot

The event watcher is the research bot: it knows when to become active, what to research, when to publish, when to
verify and when to stop. Operating details, announcement discovery and fast publication are documented in
`docs/EVENT-DRIVEN-DATA.md` ("Research bot"). This file records the decisions behind them.

## What already existed and what was added (Dec 1, 2026)

| Capability | Existing | Added in this release |
|---|---|---|
| Knows when to be active | `event_calendar`, `event_watcher`, chain + keeper | Selection Sunday + 3 days counted as an announcement window |
| Knows what to research | Official calendars, rankings engine, CFP page and selections, calendar-verified bowl games | — |
| Discovers new announcements | — | `announcements`: 106 school and 9 conference official news feeds |
| Validates | Two publishers / authoritative publisher, records check, CFP rules, disputes publish nothing | — (unchanged; announcements never publish) |
| Publishes rapidly | About 3:10 from commit to live | `fast_publish`: data-only lane with newer-information guard and full-build fallback |
| Verifies and enriches later | CFBD reconciliation, statistics refresh, analytics recalculation / update pending | — |
| Archives | Rapid-confirmed archive, weekly polls, CFP and selection evidence | Announcement ledger in the watcher's event ledger |
| Standby | Calendar sleeps, idle runs exit | Feeds read every 30 minutes outside windows |
| Recurring cost | $0 | $0 (GitHub Actions on a public repository, public feeds) |

## Gemini free tier: assessment (no account created, no key requested)

Read on GitHub Actions on Dec 1, 2026 from Google's own pages: Gemini API Additional Terms (effective March 23, 2026),
pricing, rate limits and billing.

| Question | Finding |
|---|---|
| Automated production use | The terms allow API clients, but **users must be 18 or older and the API must not be used as part of a website or application "likely to be accessed by individuals under the age of 18"**. A public college football fan site is plausibly accessed by minors, so this needs the owner's judgement before any use. |
| Internet search (grounding) at zero cost | **Only on Gemini 2.5 Flash / Flash-Lite**: "Free of charge, up to 500 RPD (limit shared with Flash RPD)". For Gemini 3 and newer, grounding is **not available on the free tier** (paid tier: 5,000 free searches per month, then $14 per 1,000, which requires billing). Google Search grounding stores prompts and output for 30 days. |
| Request and daily limits | Not published as a table: "can be viewed in Google AI Studio", "not guaranteed and actual capacity may vary", applied per project, daily quotas reset at midnight Pacific. Third-party readings from October 2026 report as little as 20 requests per day for 2.5 Flash and Flash-Lite on a free project (unverified). |
| Expected peak consumption | Official calendars already cover 106 of 138 FBS teams. As a fallback only for games no official calendar confirms within about 10 minutes, a peak Saturday needs roughly 10–40 grounded requests (8 games per request); as a primary researcher, 100–300. Either may exceed the free daily limit. |
| Data privacy and retention | Free ("Unpaid Services") prompts and responses are used to improve Google products; human reviewers may read them after they are disconnected from the account; "do not submit sensitive, confidential, or personal information". Only public sports facts would be sent. |
| Can spending be prevented completely | **Yes.** The free tier needs no billing account ("billing tier cap: N/A"); charges are only possible after a billing account is linked. |
| Can the existing adapter be reused | **Yes.** `ai_research.ResearchStep` takes any researcher `(games, now) -> cited claims`; a Gemini researcher would be about 60 lines and feed the same two-family verification, publisher registry and exclusions. Not built. |

**Recommendation: do not enable Gemini now.** Spending can be fully prevented and the adapter can be reused, but
the terms' under-18 restriction conflicts with a public fan application, free grounding exists only on older models
with small, unguaranteed daily limits, and the deterministic official feeds and announcement discovery already cover
the need. AI stays limited to discovery and extraction if it is ever enabled; deterministic validation always
controls publication.
