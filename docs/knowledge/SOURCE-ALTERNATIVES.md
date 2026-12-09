# Source alternatives by knowledge area (fourth pass)

For each area the directive names: the candidate sources, what was **verified** about their terms on 2026-12-08 from
this environment, and what the project may do. "Unreachable" means the session's network policy refused the host, so
its terms are unverified and nothing is assumed. **Nothing in this table was acquired.** Facts, copyright, contracts,
trademarks and likeness are kept apart as in `PERMISSION-REGISTER.md`.

| Area | Candidate | Verified today | Facts / copyright / contract / likeness | May do now | Next step (owner approval) |
|---|---|---|---|---|---|
| **Historical records** | CFBD games, records and rankings for earlier seasons | Terms read in full (effective Aug 12, 2026): derived outputs permitted, no bulk or raw redistribution | Facts; contract permits derived use | Already used for 2016 onward. **The missing 2014–2015 seasons are available under the same, already-permitted terms** | Approve a bounded backfill run (API calls within the free quota) |
| | NCAA.org records books and rules history | Unreachable | Facts citable; book text copyrighted | Cite by title and page once read; never copy | Read from a network that allows ncaa.org to cite the 62 pending-citation entries |
| | College Poll Archive | Unreachable now; used earlier for verified history | Facts | Retained verified placements stay filed | — |
| | Wikipedia / Wikidata | Unreachable | Wikipedia text CC BY-SA (share-alike); Wikidata believed CC0, **unverified** | Nothing | Read both licence pages before any use |
| | Sports Reference | Unreachable; historically restrictive automated-use terms | Contract risk | **Do not acquire** | — |
| **Player and coach identities** | CFBD `/roster`, `/player/search`, `/coaches` | Endpoints confirmed (official client README); terms §8 grant no rights to player names or likenesses | Names are facts; contract silent on permission; likeness excluded | Nothing person-level | Send the CFBD request (Q1, Q2) and decide on publishing names |
| | Official school sites | Per site, unchecked | Photos and bios carry likeness and copyright | Nothing | Per-site review |
| **Coaching histories** | CFBD `/coaches` and tenures | As above | Facts; names pending Q1 | Team-level coaching-continuity measures without names (done) | CFBD Q1 and the name decision |
| | cfbfastR-data coaching table (retained, CFBD upstream) | Package CC BY 4.0; upstream rights not granted by the package | As CFBD | Private reference only | Same as CFBD |
| **Recruiting and transfers** | CFBD `/recruiting/players`, `/player/portal` | Endpoints confirmed; ratings originate with third-party publishers | Ratings are publishers' opinions (copyright and contract); commitments and transfers are facts | Team-level aggregates (done) | CFBD Q2, Q3; minors and privacy review for recruits |
| | Recruiting publishers (247Sports, On3, ESPN, Rivals) | Not checked: paid or terms-restricted | Copyrighted evaluations | Excluded (zero-cost rule) | — |
| **Draft and professional careers** | CFBD `/draft/picks` | Endpoint confirmed | Facts; names pending | Nothing | CFBD Q5 |
| | nflverse data | Repository licence CC BY 4.0. **README states the data is "powered/scraped via GitHub Actions"**, so upstream rights are not granted by the repository licence | Upstream contract risk | Nothing | Not a clean source unless a per-table upstream statement permits use |
| **Terminology and tactics** | First-party concept library | Own work | Own copyright | **Done: 319 entries** | Reviewer pass to move definitions to verified |
| | Rulebooks and coaching literature | Not read here | Text copyrighted | Cite only | Citations for pending entries |
| **Authorized film references** | School and conference channels on video platforms | Platform terms unreachable | Video is copyrighted; likeness | Nothing; the ME cabinet stays empty | A per-platform test of metadata-only links (title, channel, URL) under the platform's terms |
| | Coaching-clinic publishers | Paid | Copyrighted | Excluded | — |
| | College Football Playoff (official site) | Terms page renders client-side; text not readable here | Unknown | Official selections and rankings already filed (facts) | Read the terms in a browser before any other use |

## Conclusions

1. **Fastest permitted gain:** the 2014–2015 seasons from CFBD, under terms the project already follows. It needs only a
   bounded run within the free quota and your go-ahead. It is not a new source.
2. **Person-level knowledge** (players, coaches, recruits, careers) depends on one decision and one answer: your decision
   on publishing names, and CFBD's written reply. No free alternative was verified as cleaner.
3. **nflverse is not a clean shortcut.** Its README says the data is scraped, so its CC BY licence does not carry upstream
   rights.
4. **Film:** nothing is authorized, and the ME cabinet stays empty by design.
5. **Citations:** the 62 pending-citation entries need ncaa.org and similar sources, which are blocked from this
   environment.
