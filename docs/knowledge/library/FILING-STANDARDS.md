# Universal filing standards

The machine-readable standard is `data/knowledge/library/filing-standards.json` (schema `cfa-filing-standards/1`). It is regenerated with `python -m cfa_knowledge.library standards --catalog <catalog dir>`.

Sources it is derived from:
- the type registry (`src/cfa_knowledge/registry.json`);
- the predicate and relationship rules in `library.py`;
- the authoritative catalog as filed: 65,154 records, 70 types present.

This page summarizes it. The JSON governs if the two ever differ.

**Totals:** 15 cabinets, 45 drawers and 162 registered record types.

- **Implemented (70):** at least one record of the type is filed today.
- **Planned (107):** registered, with no filing history.
- **Legacy proof kinds (15):** early proof types kept for compatibility; they are counted inside the implemented/planned split.

A planned type can be filed, but `library.inspect` sends its first record to Chief Librarian review.

## What every type specifies

Each entry under `types` has the following fields:

- `cabinet`, `drawer` and `authoritative_classification`: the one owning location.
- `identity`: the `urn:cfa:<namespace>:<stable key>` pattern.
- `required_fields`: frozen from the fields every current record of the type carries.
- `relationships` and `required_relationships`.
- `sources`: at least one registered source with a store grant. Every cited host must be approved in the host register.
- `information_class`: fact, observation, interpretation or hypothesis, with the observed classes.
- `validation`: the checks applied.
- `inspection_tier`: rapid, standard or deep.
- `versioning`: append-only, immutable versions.
- `retention`.
- `visibility`: per source grants.
- `correction`: how a correction is filed for this kind of record.
- `secondary_classifications`: facets.
- `status`: implemented or planned.

## Principles

- the master catalog is the authoritative directory; every record has exactly one owning cabinet and drawer
- secondary classifications are facets: a record is discoverable many ways without a second authoritative copy
- uncertain information is never converted into established knowledge automatically
- history is never overwritten; corrections are new versions or correction records
- official results and rankings get rapid deterministic inspection; knowledge and research get deeper review

## Corrections by kind of record

- **official**: file a new version from the official source (observed_at later than the current version); same-time conflicting claims are held for review
- **knowledge**: file a corrected version plus a correction record that corrects the original; route through Research Librarian review; never overwrite
- **forecast**: never edited: file an accountability or correction record that refers to the original
- **research**: file a superseding study run or finding (supersedes) with the reason; keep the original
- **operational**: append a control event; quarantine with withdraw and release with restore

## Cabinets and drawers

| Cabinet | Name | Drawers | Implemented types | Planned types |
|---|---|---|---|---|
| AN | Models, Forecasts & Accountability | methods and models, forecasts and simulations, evaluation and promotion | 7 | 5 |
| CO | Coaches & Staff | appointments and responsibilities, relationships and trees, evaluation context | 2 | 7 |
| EV | Sources, Evidence, Rights & Operations | sources and permissions, evidence and quality, operations and recovery | 6 | 9 |
| GE | Games & Events | schedule and status, results and reconciliation, release and publication events | 2 | 7 |
| HI | Football History & Evolution | eras and timelines, histories and lineages, historical sources and disputes | 7 | 2 |
| ID | Identities & Organizations | people, organizations, resolution | 3 | 8 |
| ME | Film, Media & Coaching Education | catalog, rights and access views, annotations and research links | 0 | 9 |
| PL | Player Careers, Rosters & Development | rosters and roles, eligibility and departures, development and continuity | 3 | 7 |
| PR | Professional Outcomes | entry and draft, careers and opportunities, longitudinal outcomes | 0 | 13 |
| RA | Rankings & Honors | polls and releases, awards and honors, historical ranking research | 3 | 6 |
| RE | Recruiting & Transfer Transactions | recruiting, transfers and movement, class and acquisition measures | 2 | 8 |
| RS | Research & Findings | study registry, results and validation, knowledge and coordination | 11 | 3 |
| SC | Schemes, Tactics & Technique | concept library, team and play observations, evaluation and fit | 8 | 3 |
| SE | Seasons, Competitions & Rules | season manifests, membership and format, rules and eligibility | 6 | 4 |
| ST | Statistics & Performance | games and plays, season and units, definitions and adjustments | 6 | 5 |

## Shared titles: concepts and their in-depth profiles (owner decision, 2026-12-11)

Concept identity is determined by universal identity, record type, classification and relationships, not by title alone.

A library concept and an in-depth profile may share a title **only when every condition holds**:

1. **Distinct identities.** The two records have distinct authoritative identities (universal ids) and distinct library keys.
2. **Linked to the parent.** There is exactly one parent concept. Each profile names it in `deepens` and has a `qualifies` relationship to it.
3. **Correct classification.** The parent carries a `category` and each profile a `department`, all filed in the concept type's cabinet and drawer.
4. **Distinct purposes.** The profile deepens the parent, and their definitions differ.
5. **Unambiguous retrieval.** No alias or library key resolves to more than one record.
6. **No duplicate content.** Identical payloads or identical definitions are never exempt.

**Duplicate-title detection stays on.** The concept natural key is still the title, so any group that fails a condition is reported as `duplicate_identity`. That includes an unlinked pair, a copy of the parent's content, or a third record reusing the title. The rule is `shared_title_exemptions` in `data/knowledge/library/filing-standards.json`.

**Review of the 13 pairs found in the initial audit:** all 13 meet every condition, checked independently with a direct scan of the catalog tables and objects (`data/knowledge/library/findings.json`, finding `duplicate_identity`). No record was changed.

**Regression coverage:**

- Tests in `tests/knowledge/test_library.py`.
- Fixture cases V11 and V12 (genuine duplicates, still detected) and N07 (the approved case, no alert).

## Intake inspection tiers

- **Rapid** (game, ranking_release, selection, championship, membership, accepted_result). Deterministic checks only: classification, identity, required fields, sources and permissions, chronology, relationships, score conflicts and natural-key duplicates. A pass is accepted immediately, so essential publication never waits on research review.
- **Standard.** The same checks, without the semantic rules.
- **Deep** (football knowledge and research). Structural checks, then the deterministic semantic rules, citation presence, research limitations and causal-language checks.
  - A passing record is only **provisionally accepted** and queued for Research Librarian review.
  - A record with any open question goes to review.
  - Uncertain information is never promoted to knowledge automatically.

## Permission and privacy rules

- Restricted hosts (excluded or pending terms) cannot be cited: www.cbssports.com (excluded), www.espn.com (excluded), www.footballstudyhall.com (pending terms verification), www.sports-reference.com (excluded), www.xandolabs.com (pending terms verification).
- These person-level fields are rejected at intake and flagged by the audit in public scope: `player`, `player_name`, `athlete`, `athlete_id`, `player_id`, `first_name`, `last_name`, `hometown`, `birth_date`, `date_of_birth`, `high_school`.
- Publication requires the source's publish grant for the scope. The audit checks every published file against those grants.

