# Public knowledge (practical standard)

Owner direction, 2026-12-09: established football knowledge is learned from reliable public websites and written up independently. Each item records the source title, link, date accessed and restrictions. No academic citation, original publication, page number or individual expert approval is required. Disputed claims record every account. Player evaluations, team-specific tactics and original statistical findings keep their stronger standards (`src/cfa_knowledge/acquisition.py`). The external citation-research assignment is suspended.

- Ledger: `data/knowledge/public-knowledge.json`. Code: `src/cfa_knowledge/public_knowledge.py`.
- Filed on every catalog build: each reference as a `source`, each entry as a `knowledge_claim` linked to its library concept, disputes as `contradiction`, refinements as `correction`, data checks as `evaluation`, and gaps as `research_queue` items.
- Validate, list gaps and regenerate this page: `PYTHONPATH=src python -m cfa_knowledge.public_knowledge --write-doc`.

## Current ledger (discovery run 2026-12-09)

75 public references and 83 entries; 15 are new knowledge beyond the library. Status: established 61, partially supported 9, unsupported 8, disputed 5. 6 first-party definitions are now corroborated by a public reference.

| The 62 dated claims pending citation | Count |
|---|---|
| established | 40 |
| disputed | 5 |
| partially supported | 9 |
| unsupported | 8 |

Covered concepts are filed by status: established as verified working knowledge, partially supported as provisional, disputed as contradictory evidence. Unsupported concepts stay unresolved.

## Disputes and corrections

- **Origin of the NCAA** (established): The library's 1906 is the constitution date; formation began in late 1905. Sources: [NCAA](https://www.ncaa.org/sports/2021/5/4/history.aspx).
- **Inbounds lines (hash marks)** (unsupported): unresolved; the library date stays pending until a college rule history is located. Sources: [Wikipedia](https://en.wikipedia.org/wiki/Hash_mark_(sports)), [Pro Football Hall of Fame](https://www.profootballhof.com/football-history/football-history/1869-1939/1933).
- **Passing from anywhere behind the line** (unsupported): unresolved; the college date stays pending. Sources: [Pro Football Hall of Fame](https://www.profootballhof.com/football-history/football-history/1869-1939/1933).
- **Substitution history** (disputed): the mid-1960s return is established; the exact season is disputed and stays open. Sources: [Wikipedia](https://en.wikipedia.org/wiki/Two-platoon_system), [Wikipedia](https://en.wikipedia.org/wiki/One-platoon_system).
- **First use of the forward pass** (disputed): public accounts differ; all are recorded. Sources: [Wikipedia](https://en.wikipedia.org/wiki/1906_college_football_season), [History.com](https://www.history.com/articles/forward-pass-football-invented-origins).
- **Origin of the RPO** (disputed): public accounts differ; all are recorded. Sources: [Wikipedia](https://en.wikipedia.org/wiki/Run-pass_option), [The Ringer](https://www.theringer.com/2018/08/14/nfl/run-pass-option-evolution-chiefs-eagles-college-offense).
- **Origin of the zone blitz** (disputed): public accounts differ; all are recorded. Sources: [Wikipedia](https://en.wikipedia.org/wiki/Zone_blitz), [Wikipedia](https://en.wikipedia.org/wiki/Blitz_(gridiron_football)).
- **The pistol** (established): Nevada 2005 is recorded as the popularization; origin stays attributed with that caveat. Sources: [Wikipedia](https://en.wikipedia.org/wiki/Pistol_offense).
- **Two-platoon era** (disputed): public accounts differ; all are recorded. Sources: [Wikipedia](https://en.wikipedia.org/wiki/Two-platoon_system), [Wikipedia](https://en.wikipedia.org/wiki/One-platoon_system).
- **Saban coaching tree** (established): membership is established; the count is not fixed. Sources: [CBS Sports](https://www.cbssports.com/college-football/news/nick-saban-coaching-tree-kirby-smart-lane-kiffin-jimbo-fisher-among-many-who-worked-under-legend), [Sports Illustrated](https://www.si.com/college-football/cfp-semifinal-feature-four-former-nick-saban-assistants-head-coach).

## Public claims tested against the project's own record

These checks use aggregates from the permitted private play and game snapshot (counts and means only). Each check is filed beside its public claim and never changes the claim's status.

- **the 2023 first-down clock rule removes seven or eight plays per game**: not reproduced. Scrimmage plays per FBS game fell 2.5 (SE 0.7) from 2022 to 2023, against a projected 7-8; plays were already falling 1.1 a season, so about 1.7 of the drop is beyond the prior trend. The projection overstated the full-season effect in this record. Caveats: Play-row definitions differ from the committee's count; the 2022 all-rows mean is 177.95 against a published 179.3. Other 2023 changes are not separated.
- **the 2018 fair-catch-inside-the-25 rule increases touchbacks**: consistent. The touchback share rose 5.4 points (SE 0.7) in 2018, 2.0 points beyond the 2016-2017 trend; consistent with the rule, with only two pre-rule seasons to set the trend. Caveats: Touchbacks are read from play text; a fair catch described without the word is not counted, so the rule's effect may be understated. The share keeps rising after 2018, so other causes also act.
- **home advantage is declining at the highest collegiate levels**: not shown. Across 2016-2025 FBS home games the mean home margin trends +0.07 points a season (SE 0.05), around a typical 4.5 points: no decline in this window. The 2020 season, with limited crowds, was the low point at 2.132 points. Caveats: Raw margins are not adjusted for the strength of home and away teams. The survey's decline may sit outside this ten-season window.

## Gaps for the next discovery run

37 research-queue items: unsupported items first, then disputes and open questions, then thin domains.

- [1] Locate a reliable public reference for: Inbounds lines (hash marks).
- [1] Locate a reliable public reference for: Passing from anywhere behind the line.
- [1] Locate a reliable public reference for: Commitment versus signing.
- [1] Locate a reliable public reference for: Spread era.
- [1] Locate a reliable public reference for: Grayshirt and blueshirt.
- [1] Locate a reliable public reference for: Origin of the spread offense.
- [1] Locate a reliable public reference for: Two-high safety era.
- [1] Locate a reliable public reference for: Official and unofficial visits.
- [2] Resolve the conflicting public accounts of: Two-platoon era.
- [2] Resolve the conflicting public accounts of: First use of the forward pass.
- [2] Resolve the conflicting public accounts of: Origin of the RPO.
- [2] Resolve the conflicting public accounts of: Substitution history.
- [2] Resolve the conflicting public accounts of: Origin of the zone blitz.
- [2] The exact season (1882) was not confirmed by a second public source.
- [2] The exact season (1880) was not confirmed by a second public source.

## Continuous learning loop

1. **Gaps:** `gaps()` lists unsupported items, disputes, open questions and owner domains with fewer than three established entries.
2. **Discovery:** public web search over those gaps. Each useful page is recorded with its title, link, date accessed and restrictions.
3. **Learning:** findings are written independently into the ledger. A conflict becomes a dispute, with every position kept. Where public sources refine a library wording, a correction is recorded.
4. **Validation:** claims the project's own record can test are checked by `data_validations()` and filed as evaluations.
5. **Filing:** the next catalog build files everything. The remaining gaps become the next run's queue.
