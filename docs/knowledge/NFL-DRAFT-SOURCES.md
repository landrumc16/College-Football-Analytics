# NFL draft outcome sources: permissions and recommendation

**Operational transition, 2026-12-11.** This is an investigation only. Nothing was acquired or purchased, and no account was created.

**Purpose:** aggregate NFL draft outcomes by college program and season (picks, rounds, positions) for program-development research. No person-level profile is published.

| Source | Access | Retention | Analytical use | Recommendation |
|---|---|---|---|---|
| **CollegeFootballData `/draft/picks`** (filters: year, team, college, conference, position) | Existing CFBD API key, within the shared monthly quota | CFBD terms (effective 2026-08-12) do not limit retention of retrieved data | Terms permit use in websites, apps, research and client work. No draft-specific restriction was found | **Primary.** Bounded acquisition (one call per draft year, about 10–15 calls for 2014–2026), raw kept private, only per-program aggregates published, attribution to CFBD. Needs owner approval because it spends quota and adds an acquisition |
| Wikipedia annual "NFL draft" articles | Public pages; en.wikipedia.org is approved with automated fetch | CC BY-SA: retention allowed with attribution, and share-alike applies to derived tables | Permitted with attribution | **Corroboration** of CFBD counts, or a manual alternative if CFBD is not approved |
| NFL.com draft tracker | Public pages | Terms prohibit systematic retrieval to compile a database without written consent | Not permitted for automated compilation | **Not recommended** |
| nflverse `load_draft_picks` | Open package (MIT) | The data originates from Pro Football Reference, so Sports-Reference terms apply to the data | Sports-Reference is an excluded host | **Not recommended** |
| Licensed feeds (Sportradar, Stats Perform and others) | Paid contract | Per licence | Per licence | **Not recommended now**: it needs a purchase, which is not authorized |

## Decision needed

Approve one bounded acquisition of CFBD draft picks for 2014–2026, run through the existing acquisition workflow:
- raw data stays private;
- only aggregates are published;
- about 15 quota calls.

Without that approval, draft outcomes stay unknown in the catalog.

## Sources consulted

- collegefootballdata.com/terms
- the CFBD API reference for the `/draft/picks` endpoint (DraftApi)
- the nflreadr `load_draft_picks` documentation
- nfl.com/legal/terms
- sports-reference.com/data_use.html
