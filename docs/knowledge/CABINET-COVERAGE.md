# Records Room coverage inventory

Generated from the catalog (fingerprint `4cf59b833cdee5fd…`). 50,629 current records in 12 of 15 cabinets; 38 of 162 registered record types hold data.

| Cabinet | Records | Types filled | What it holds | Next permitted step |
|---|---:|---:|---|---|
| ID Identities & Organizations | 768 | 2/11 | Programs and conferences only (138 FBS programs, 578 non-FBS opponents, 11 conferences). No player, coach or venue identities: the repository holds no named people. | Venue identities from the existing CFBD game feed; people only from a source that names them. |
| SE Seasons, Competitions & Rules | 1,614 | 5/10 | 2026 season, CFP 2026 competition and format version, 138 conference memberships, the four first-round slots. Prior seasons' memberships and rule versions are not filed. | File historical memberships from the existing 2014-2025 research data. |
| GE Games & Events | 12,484 | 2/9 | All 2026 regular-season and postseason games in the CFBD feed plus announced bowls. One completed game (Washburn 16, Colorado School of Mines 16, game 401907138) is rejected as an invalid tie and held for review. No drives or plays are filed (the raw per-game storage was excluded from the repository). | File prior-season games from the research archive; drives/plays only in a private store. |
| ST Statistics & Performance | 25,022 | 4/11 | 2026 team season statistics (138) and their definition. No player or game-level box scores. | File per-game team statistics from the existing v8 pipeline outputs. |
| RA Rankings & Honors | 575 | 3/9 | CFP rankings weeks 11-15, AP and Coaches weeks 14-15, the 2026 official CFP selection and 10 conference championships. Earlier poll weeks and historical honors are not in the repository. | Earlier 2026 poll weeks from the permitted poll sources already used in production. |
| PL Player Careers, Rosters & Development | 1,449 | 1/10 | Empty. The repository contains no player rosters or careers. | Needs a permitted roster source; not acquired (no restricted-source acquisition). |
| RE Recruiting & Transfer Transactions | 1,582 | 2/10 | 133 recruiting acquisition cohorts (team-level). No individual recruits or transfer transactions. | Transfer events only from a permitted source; the lifecycle demonstration is labeled synthetic. |
| CO Coaches & Staff | 1,588 | 2/9 | Head-coach continuity (continuing/new/unknown) for 138 programs. The source does not name coaches, so no person identities or appointments are filed; names stay unknown. | Named appointments need a source that names coaches; the lifecycle demonstration is labeled synthetic. |
| PR Professional Outcomes | 0 | 0/13 | Empty. No professional-outcome data in the repository. | Not scheduled; requires a permitted source. |
| HI Football History & Evolution | 1,723 | 1/9 | 136 program history summaries from the existing research data. | Season-by-season records from the research archive. |
| SC Schemes, Tactics & Technique | 0 | 0/11 | Empty. No scheme or tactical data in the repository. | Not scheduled. |
| ME Film, Media & Coaching Education | 0 | 0/9 | Empty. No film or media references in the repository. | Not scheduled; media stays metadata-only when added. |
| AN Models, Forecasts & Accountability | 3,199 | 7/12 | Three model versions (Official/Standard/Momentum) with code hashes, 1,041 forecasts including the archived pregame history and the Official postseason forecasts pinned to the game version they were computed for, three forecast archives, the CFP simulation and two accountability results. | Conference projections and per-week simulation history from existing outputs. |
| RS Research & Findings | 44 | 5/14 | Research Lab study run, protocol, 8 findings, 6 null results and 22 open questions. | Contradictions and replication records as studies produce them. |
| EV Sources, Evidence, Rights & Operations | 581 | 4/15 | 9 registered sources with grants, 504 repository evidence objects (metadata; restricted bytes never published) and 12 operational incidents. | Rights review records per source; source-health observations. |

Empty record types per cabinet are listed in `cabinet-coverage.json` (`empty_types`). Missing information stays missing: no drawer is filled with estimates or synthetic records outside the labeled lifecycle demonstrations.
