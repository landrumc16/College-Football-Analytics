# Source discovery and permissions plan (empty cabinets)

Second development pass, P5. **Nothing in this plan has been acquired.** It ranks candidate sources for the cabinets
that are still empty, zero-cost first, and records exactly what has been verified about each one's permissions.
Every acquisition needs owner approval before it starts.

**Third-pass update (2026-12-08):** the CFBD person-level endpoints are now confirmed from the official `cfbd-python` client README (`/coaches`, `/coaches/tenures`, `/roster`, `/player/search`, `/player/portal`, `/recruiting/players`, `/draft/picks`); still not acquired. The current source-by-source status, including nflverse (CC BY 4.0) and NCAA.com (terms prohibit reproduction), is in `PERMISSION-REGISTER.md`, and the questions for CFBD are drafted, unsent, in `CFBD-PERMISSION-REQUEST-DRAFT.md`. Where this plan says "unconfirmed endpoint", read the register instead. Unknown terms stay unknown, and a source is never treated as
permitted because it is reachable.

## Evidence gathered on 2026-12-08

| Source | What was checked | Result |
|---|---|---|
| CollegeFootballData (CFBD) Terms of Use, effective Aug 12, 2026 | Full page read (https://collegefootballdata.com/terms) | Permits commercial use; "privately cache, store, normalize, and retain API responses"; derived outputs (analyses, models, rankings, visualizations); retention of a private historical corpus after access ends. Prohibits standalone datasets and bulk downloads, raw access for third parties, and presenting API Data as official NCAA, conference or school data. §8: grants no rights to "player names or likenesses", or to team or league trademarks; "You are responsible for obtaining any rights your Application requires." No statement of upstream origin (e.g. recruiting ratings). |
| CFBD API endpoint list | API home page and docs pages | Home page confirms "game, team, player, recruiting, ranking, and analytics data". The reference page renders in JavaScript and could not be read, so the individual endpoints are **unconfirmed**. Endpoints the repository already uses: `/games`, `/drives`, `/plays`, `/lines`, `/rankings`, `/recruiting/teams` (V3.4 refresh). |
| SportsDataverse cfbfastR-cfb-data (pinned commit) | `research/v6/sources.json` (already retained) | Package CC BY 4.0. Upstream families: ESPN rosters, 247Sports recruiting, CFBD coaching history. Retained under the recorded restriction: raw coach responses and enriched athlete biographies stay private, and only derived team-season summaries are committed. |
| Wikidata, Wikipedia, Sports Reference, YouTube, NFL terms | Attempted | **Not reachable** from this environment (DNS refused by the session network policy). Their terms are **unverified** and must be read before any use. |

## Plan by cabinet

Columns: *cost* (cash only); *permission* (verified / unverified / restricted); *gate* (what must happen before filing).

| Cabinet | Need | Candidate, in order | Cost | Permission | Gate |
|---|---|---|---|---|---|
| CO Coaches & staff | Named head coaches, tenures, records | 1. CFBD coaches data (CFBD-origin coaching history is already in the retained SportsDataverse foundation, private) | $0 (existing key, free tier) | CFBD terms verified for caching and derived output; **names: §8 grants no rights to likenesses**, so filing factual names needs owner review | Confirm the endpoint; owner decision on publishing coach names as facts (versus continuity measures only, which are filed today); person-identity review with no name-only merges |
| | Assistants, coordinators, coaching trees | 2. Official school staff directories (public pages) | $0 | Unverified per site | Per-site terms review; robots; no bulk mirroring |
| PL Players & rosters | Rosters, positions, eligibility | 1. CFBD roster/player data (unconfirmed endpoints) 2. ESPN rosters via the retained SportsDataverse package (private today) | $0 | CFBD verified with the §8 likeness caveat; ESPN upstream terms unverified | Owner decision on individual-level public display; identity accuracy test; minors and privacy review (recruits) |
| RE Recruiting & transfers | Recruits, classes, transfer portal | 1. CFBD `/recruiting/teams` (team level, already used) 2. CFBD player-level recruiting and portal data (unconfirmed) | $0 | Team-level derived use is in place. **Ratings originate upstream (247Sports per the retained package metadata); CFBD does not state it grants upstream rights** | Upstream-rights question to CFBD before any individual rating is published; team-level derived measures only until answered |
| PR Professional outcomes | Draft selection, NFL careers | 1. CFBD draft data (unconfirmed endpoint) 2. Wikidata (structured, believed CC0, **unverified**) | $0 | Unverified | Confirm the endpoint and terms; censoring rules (careers in progress); person identity across college and pro |
| HI History | Eras, program lineages, historical claims | 1. Retained verified archive 2016–2025 (filed) 2. Wikipedia/Wikidata for pre-2014 narrative and structure (licences unverified here; Wikipedia text is share-alike) 3. Sports Reference (**do not acquire**: automated-use terms unverified, historically restrictive) | $0 | Mixed | Read licences; share-alike text kept out of the catalog unless attribution and licence obligations are met; disputed claims filed as disputes |
| SC Schemes & tactics | Concept library, team tendencies | 1. First-party derived tendencies from existing play-by-play (`/plays`, already retained) labelled as derived proxies 2. Expert annotation (no source yet) | $0 / reviewer time | Derived output permitted by CFBD terms | No proxy labelled as an established scheme; inter-reviewer agreement for any annotation |
| ME Film, media & coaching education | Film references, clinics | 1. Metadata-only links to official team video channels (embed, never download) 2. Coaching-education publishers (paid memberships, **excluded at zero cost**) | $0 | Platform terms unverified | Per-action permission tests; metadata only; no footage processing or storage |

## Recommended order (zero cost, owner approval required for each)

1. **Confirm CFBD endpoints and quota** with one documented read of the API reference from a network that can render it (no data calls). This unblocks CO, PL, RE and PR planning at no cost.
2. **Ask CFBD two written questions:** do the terms cover upstream-originated recruiting ratings, and may factual names of coaches and players be displayed? (The §8 likeness clause is the only stated restriction.)
3. **Coaches (CO) first.** Head coaches by season are the highest-value gap (Team Profile shows continuity but no name). Filing them uses the existing appointment and person types; publication already prefers a named appointment over continuity-only context.
4. **Allow the reference hosts** (wikidata.org, wikipedia.org) in a scratch environment only to read their licences, then decide on HI and PR.
5. Players, recruiting individuals, film and coaching education wait for the owner's rights decisions.

## Guardrails (unchanged)

- No purchase, subscription or trial. No paid AI.
- No bypassing of publisher access restrictions, robots rules or authentication.
- Raw restricted corpora stay private; the public repository gets derived records only.
- A missing value stays unknown. No source is cited as permission for something it does not state.
