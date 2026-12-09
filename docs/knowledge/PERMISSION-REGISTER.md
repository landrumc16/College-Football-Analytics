# Source and permission register

Third development pass, P3–P4; updated in the fourth pass (see `SOURCE-ALTERNATIVES.md`, `NCAA-COM-USAGE-REVIEW.md` and the completed `CFBD-PERMISSION-REQUEST-DRAFT.md`). For each source: what it offers, what its terms were **verified** to say (with the date
checked), what stays unknown, and what the records room may do with it today. Owner approval is never treated as
source permission. Nothing listed as "not acquired" has been acquired.

Checked on 2026-12-08 from this environment. "Unreachable" means the session's network policy refused the host; its
terms are unverified, not assumed.

## Kinds of rights involved

Kept apart throughout, because a source can permit one and not another:

| Kind | What it covers | Example here |
|---|---|---|
| **Factual data** | Scores, dates, results, poll placements, who coached where | Game results, head coach of a program in a season |
| **Factual names** | A person's name used to identify the fact | "X was head coach of Y in 2024" |
| **Likeness and publicity** | Images, video, signatures, endorsement-style use of a person | Player photos, "X recommends…" |
| **Trademarks** | Team names and logos as brands, conference and bowl marks | Logos, stylised wordmarks |
| **Copyrighted expression** | Articles, write-ups, rating narratives, film, the selection and arrangement of a database | Scouting reports, broadcasts, a publisher's ranking list as a work |
| **Contractual limits** | Terms of a site or API that bind its users regardless of copyright | CFBD Terms of Use, NCAA.com Terms of Service |

## Register

| Source | Offers | Terms verified | Permits (verified) | Restricts / unknown | Use today |
|---|---|---|---|---|---|
| **CollegeFootballData (CFBD)** | Games, team stats, rankings, recruiting, coaches, players, rosters, transfer portal, draft | Terms of Use effective Aug 12, 2026 (read in full) | Caching, storage, normalisation and retention of responses; derived outputs (analyses, models, rankings, visualisations); commercial use | No standalone datasets or bulk downloads; no raw access for third parties; not presented as official NCAA/conference/school data. §8 grants **no rights to player names or likenesses**, team or league trademarks; "You are responsible for obtaining any rights your Application requires." Upstream origin of recruiting ratings not stated | In use for games, team stats, polls, team-level recruiting (derived). Coaches, players, recruits, portal and draft endpoints **confirmed to exist** (official `cfbd-python` client README: `/coaches`, `/coaches/tenures`, `/coaches/profile`, `/roster`, `/player/search`, `/player/portal`, `/recruiting/players`, `/draft/picks`) but **not acquired**; complete request drafted for owner review, **not sent**. Contact verified in Terms §14: admin@collegefootballdata.com or the community Discord |
| **SportsDataverse cfbfastR-data** (pinned commit, retained) | Schedules, rosters (ESPN), recruiting (247Sports), coaching history (CFBD) | Package CC BY 4.0 (recorded in `research/v6/sources.json`) | Package redistribution with attribution | Package licence does not grant upstream rights (ESPN, 247Sports, CFBD) | Derived team-season measures only; raw coach and athlete data stay private |
| **nflverse data** (GitHub releases) | NFL draft picks with college, rosters, careers | Repository `LICENSE.md`: Creative Commons Attribution 4.0 (read 2026-12-08); `nflreadr` code: MIT | Redistribution with attribution, for what the repository itself owns | Upstream origin of individual tables (e.g. draft history) not stated in what was readable; release pages and documentation site unreachable | **Not a clean source**: its README says the data is "powered/scraped via GitHub Actions", so upstream rights are not granted by CC BY. **Not acquired** |
| **NCAA.com** | Scores, polls, championship information | Terms of Service, last updated Feb 21, 2023 (read 2026-12-08) | Personal viewing | "You may not modify, reproduce, publish, transmit… create derivative works, use for commercial purposes… any of the NCAA Content… except as provided" | Not a source for the records room. Production uses it as the authoritative AP poll source and as secondary CFP and bracket corroboration; reviewed in `NCAA-COM-USAGE-REVIEW.md` (recommendation: remove from automated use or obtain permission, as a V10 maintenance decision) |
| **NCAA.org** (rules history, records books) | Rule changes, historical records | Unreachable | — | Unverified | Needed to cite the ten `pending_citation` events; read-only citation, no copying |
| **College Football Playoff** (collegefootballplayoff.com) | Official rankings, selections, format | Reachable; terms page renders client-side and its text could not be read here | Official selections already filed from the published release | Terms unread | Format and selection facts continue; read terms before any other use |
| **College Poll Archive** | Weekly AP/Coaches history | Unreachable now (used earlier for verified history) | — | Unverified now | Already-retained verified placements remain filed |
| **Wikipedia / Wikidata** | Pre-2014 history, coaching tenures, person identifiers | Unreachable | — | Unverified (Wikipedia text is share-alike; Wikidata believed CC0, **unverified**) | Not used. Read licences before any HI/PR/CO use |
| **Sports Reference** | Historical records, draft | Unreachable | — | Automated-use terms unverified, historically restrictive | **Do not acquire** |
| **Official school athletics sites** | Staff directories, rosters, bios | Per site | — | Per-site terms unverified; likeness risk in photos and bios | Not used; per-site review needed |
| **Film and coaching-education** (team video channels, clinic publishers) | Film references, coaching education | Not checked | — | Platform terms unverified; publishers paid (excluded at zero cost) | Metadata-only links at most, after a per-platform permission test |
| **First-party editorial** (this project) | Concept library, definitions | Own work | Publication | Dated claims await citation | Filed (319 records across SC, HI and SE) |

## What can be filed now, at zero cost, without new permission

- First-party definitions and relationships (done: the concept library).
- Derived, team-level measures from CFBD responses already permitted (done: coaching continuity, recruiting and roster
  measures, without names).
- Cross-cabinet research on those records (done: four investigations).

## What waits, and on what

| Gap | Waits on |
|---|---|
| Named head coaches by season, coaching trees | CFBD answer on factual names (Q1) **and** owner decision on publishing names |
| Player identities, careers, rosters | CFBD answers (Q1, Q2), owner decision, minors/privacy review for recruits |
| Individual recruiting ratings | CFBD answer on upstream rights (Q3) |
| Transfer events by person | CFBD answers (Q1, Q2) |
| Professional outcomes | CFBD answer (Q5) or the nflverse per-table source statement; identity-linking test |
| Pre-2016 history | Readable licences for Wikipedia/Wikidata or NCAA records books |
| Film and media | Per-platform permission tests; metadata only |
