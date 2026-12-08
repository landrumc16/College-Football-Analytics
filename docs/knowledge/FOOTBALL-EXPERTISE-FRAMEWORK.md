# Football expertise framework

How football knowledge is filed, related and labelled in the records room, and what evidence each kind of claim needs.
The first-party concept library (`data/knowledge/football-concepts.json`, 83 entries) is the first content filed under
this framework. It holds general definitions only: **no team-specific tactical evaluation, no named people, no copied
text.**

## Domains and where they are filed

| Domain | Record types | Cabinet › drawer |
|---|---|---|
| Offensive schemes and concepts (spread, Air Raid, option, pro-style, West Coast, run and shoot, Wing-T; zone, power, counter, RPO, play-action, screens, pass concepts) | `concept`, `concept_variant` | SC › concept library |
| Defensive fronts, coverages and pressure (4-3, 3-4, 4-2-5, 3-3-5; Cover 0/1/2/3/4/6, Tampa 2; zone and simulated pressure; run fits) | `concept`, `concept_variant` | SC › concept library |
| Special teams (punt formations, rugby punt, onside kick, fakes, directional punting) | `concept` | SC › concept library |
| Terminology (gap letters, technique numbers, personnel groupings, box, shells) | `terminology_alias`, `personnel_package` | SC › concept library, team and play observations |
| Position responsibilities | `position_dependency` | SC › evaluation and fit |
| Tactical interactions | `countermeasure`, `tactical_adjustment` | SC › concept library |
| Coaching philosophies and lineages | `coaching_lineage_narrative`, `concept_lineage`, `coaching_relationship` | HI, CO (empty: needs named people; see the permission register) |
| Historical evolution (rules, formats, eras) | `historical_event`, `era`, `innovation_claim`, `contested_origin` | HI › eras and timelines, historical sources and disputes |
| Team tendencies | `scheme_observation`, `tactical_adjustment` | SC › team and play observations (empty: needs a permitted charting or film source) |
| Hypotheses | `scheme_fit_hypothesis` | SC › evaluation and fit |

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
