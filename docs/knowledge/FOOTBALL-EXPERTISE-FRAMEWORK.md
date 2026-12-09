# Football expertise framework

How football knowledge is filed, related and labelled in the records room, and what evidence each kind of claim needs.
The first-party concept library (`data/knowledge/football-concepts.json`, **319 entries, 195 typed relations**, up from 83
in the third pass) is filed under this framework. It holds general knowledge only: **no team-specific tactical
evaluation, no player evaluation, no named people, no copied text.** Every dated statement is `pending_citation` with
the kind of source that would cite it (`citation_needed`); every hypothesis names the evidence that would test it and
whether the project holds that evidence (`evidence_required`, `evidence_held`); entries whose subject needs data the
project lacks carry an `evidence_gap`.

## Domains and where they are filed

| Domain | Entries | Content | Record types | Cabinet › drawer |
|---|---:|---|---|---|
| Offense | 82 | Systems (spread, Air Raid, power spread, option families, veer, pro-style, West Coast, I-formation, single wing, T); zone and gap blocking; inside/outside zone, split zone, duo, power, counter, trap, iso, toss, draw, jet; zone read, speed, midline, inverted veer, QB power; RPOs (pre/post-snap); 15 pass concepts; protections (slide, man, max, chips); formations (empty, trips, bunch, condensed, motion); situational (two-minute, four-minute, red zone, checks); positions | `concept`, `concept_variant`, `position_dependency`, `technique_rubric` | SC › concept library, evaluation and fit |
| Defense | 46 | Even/odd, over/under, tite, bear/46 fronts; nickel and dime; one- and two-gap, spill and box, force and alley, linebacker keys; Cover 0–6, Tampa 2, palms, robber, split-field, spot-drop vs pattern match, press/off, disguise; man blitz, zone and simulated pressure, stunts, A-gap mugs; prevent, bend-don't-break, multiple; tackling | same | SC |
| Special teams | 17 | Kickoff, squib/pooch, punt formations and rugby punt, return and block units, field goal, fair catch, field position, gunners, returners, holder, specialists, third-phase philosophy | `concept`, `position_dependency` | SC |
| Terminology and analytics | 27 | Down and distance, field/boundary, strong/weak, receiver numbering, leverage, conflict defender, hash marks, launch point, gap and technique numbers, personnel, box, shells; success rate, EPA, explosive plays, havoc, pressure rate, garbage time, points per drive, yards per play, turnover margin, pace (each with its convention stated) | `terminology_alias`, `personnel_package`, `concept` | SC |
| Player development | 21 | 12 technique rubrics (QB footwork and reads, OL pass sets and run blocks, receiver release, back vision, DL get-off, pass-rush moves, linebacker flow, DB footwork, ball skills, kicking); redshirt, eligibility clock, depth chart, scout team, practice calendar, strength and conditioning, position changes, snap share, availability | `technique_rubric`, `concept`, `eligibility_policy` | SC › evaluation and fit; SE › rules and eligibility |
| Recruiting and roster construction | 14 | Recruiting cycle, visits, commitment and signing, signing periods, ratings and composites, blue-chip ratio, walk-ons, grayshirt/blueshirt, junior college, transfer portal and windows, scholarship and roster limits, NIL and collectives, roster construction, continuity | `concept`, `eligibility_policy` | SC; SE |
| Professional pathways | 7 | Draft and eligibility, early entry, combine and pro days, all-star games, undrafted free agents, other leagues, outcome measures (blocked: no identity link) | `concept`, `eligibility_policy` | SC; SE |
| Coaching philosophy | 12 | Complementary football, possessions and tempo, fourth-down decisions, game management, situational football, scripted openers, self-scouting, identity, develop vs acquire, simple vs multiple, staff structure, play-call communication | `concept` | SC |
| Tactical evolution and history | 45 | 9 concept lineages (single wing → T → option; spread passing; shotgun → RPO; defensive responses to the spread; pattern matching; rugby punt; pistol; two-high shells); 9 eras; 22 dated events (1869 to 2025); 1 innovation claim and 3 contested origins filed as disputes | `concept_lineage`, `era`, `historical_event`, `innovation_claim`, `contested_origin` | HI |
| Interactions and countermeasures | 19 | 15 new described interactions (play-action vs run fits, screens and quick game vs pressure, motion vs disguise, empty vs mugs, tite vs inside runs, heavy vs nickel, tempo vs disguise, scrape exchange, smash vs Cover 2, four verticals vs Cover 3, mesh vs man, bunch vs press, pattern match vs combinations, rugby punt vs returns) | `countermeasure` | SC |
| Research hypotheses | 11 | Each names its test evidence and whether it is held (7 testable from retained data, 1 partly, 3 blocked on person-level data); seven carry their filed investigation result (pace: finding; turnover persistence: finding; explosive plays: finding; clock rule: null; returning roster: null; recruiting: association only; coach change: finding). A twelfth hypothesis sits under Offense | `scheme_fit_hypothesis` | SC › evaluation and fit |
| Film study and coaching education | 6 | Film angles, cut-ups, charting, scouting reports, inter-rater agreement, coaching education (copyright) | `concept` | SC |
| Missing evidence | 6 | No team scheme labels, no coaching trees, no film references, no player evaluations, citations pending, 2014–2015 missing | `historical_gap` | HI › historical sources and disputes |

Still empty by design: team tendencies (`scheme_observation`, `tactical_adjustment`: need permitted charting or film),
coaching trees and lineages tied to people (`coaching_lineage_narrative`, `coaching_relationship`: need the name decision
and a permitting source), film and coaching-education references (ME cabinet: nothing licensed), and player-level
development, recruiting and professional records (PL, RE person records, PR: await CFBD's answers and the name decision).

## Relationships

Each relation is stored in the record's payload (type, meaning, target) and as a navigable `related_to` link, so the
Records Room shows it under *Related records* and *Referenced by*.

| Relation | Meaning |
|---|---|
| `variant_of` | a narrower form of the target (Tampa 2 → Cover 2) |
| `evolved_from` | historically developed from the target (pending citation) |
| `counters` | commonly described as a response to the target (an interaction, unverified) |
| `requires` | depends on a position, skill or structure (zone read → quarterback) |
| `uses` | built from the target concept (Cover 6 → Cover 4 and Cover 2) |
| `contrasts_with` | a frequently compared alternative |

Relations must not form cycles; the importer refuses one.

## Evidence ladder

Every entry carries an `evidence_status`. The catalog's information type and verification follow from it, so a claim
can never be shown as stronger than its evidence.

| Status | Catalog class | What it means | What raises it |
|---|---|---|---|
| `general_definition` | fact · provisional | Standard terminology or structure; claims nothing about a team or a result | Reviewer agreement (two football reviewers) → verified |
| `pending_citation` | fact · unresolved | A dated or historical statement believed accurate | A citation to an authoritative record (rulebook, official record book, official playoff history) → verified |
| `commonly_described_interaction` | hypothesis · unresolved | A tactical interaction widely described in coaching literature | Charted or film evidence from a permitted source, with inter-rater agreement, for a stated team and season |
| `hypothesis` | hypothesis · registered | A testable statement | A registered study in RS whose result is filed as a finding or a null result |
| (inferred tendency) | derived statistic | A measured proxy from retained data (e.g. plays per game) | Never becomes a scheme label by itself; it can support or contradict a hypothesis |

## Rules

1. **No fabricated team evaluations.** A statement that a named team runs, prefers or is vulnerable to a scheme needs a
   `scheme_observation` backed by a permitted charting or film source. None is filed today.
2. **Proxies stay proxies.** Statistics from play-by-play or box scores are filed as derived statistics and labelled as
   such. A high pass rate is not "Air Raid".
3. **People wait for the name decision.** Origin stories, coaching trees and philosophies tied to named coaches are not
   filed until the owner decides on publishing names and the source permits it (CFBD §8 grants no rights to names or
   likenesses; see `PERMISSION-REGISTER.md`).
4. **Disputes are filed as disputes.** Competing origin claims go to `contested_origin` with each claim's source, not
   resolved by choosing one.
5. **Unknown stays unknown.** A missing citation leaves the status at `pending_citation`; it is never upgraded by
   repetition or by the absence of contrary evidence.
6. **Tests come from data the project may use.** Hypotheses name the evidence that would test them and whether that
   evidence is retained (for example, scoring trends are testable from retained results; substitution patterns are not).

## How the investigations connect

The cross-cabinet investigations (`src/cfa_knowledge/investigations.py`) are the research side of this framework: each
reads records from several cabinets, files its question, its run (method, inputs by cabinet, input digest, seed) and
its result as a finding or a null result, with contradictions, limitations and a possible predictive implication that
never changes the protected engine. See `RC-REPORT.md` for the four results.

## Next steps (each needs owner approval; none is started)

- Reviewer pass to move `general_definition` entries to verified.
- Citations for the ten `pending_citation` events from the NCAA rules history and official playoff history (reading
  those pages is allowed; copying text is not).
- A charting protocol and inter-rater test before any `scheme_observation` is filed.
