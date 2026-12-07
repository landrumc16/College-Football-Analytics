# College Football Analytics — Master Knowledge Architecture

Owner-approved knowledge-first direction. December 7, 2026. Comprehensive design and bounded local proof; production and new hosted resources untouched.

See README.md in the package for the complete deliverable index, implementation and reproduction commands.


---

# Master Knowledge Architecture — Executive Decision Brief

Prepared December 7, 2026. Hosted-resource creation remains paused. This package implements and tests a local concept; it does not migrate production or change a prediction method.

## Recommended Foundation

Use **15 logical filing cabinets connected by one master catalog**. Begin with one SQLite catalog and immutable, checksum-addressed records. Keep JSON publication compatible with the existing application. Add Parquet partitions for large structured history only where the earlier measurements justify them. These are storage formats and adapters, not fifteen databases, servers or subscriptions.

The catalog answers: **What is this record? Which version? What does it concern? What evidence supports it? May we use it? Where is it stored?** The application and research request those records through one retrieval boundary. Physical storage can move without changing the page contract.

The cabinets are: identities/organizations; seasons/competitions; games/events; statistics/performance; rankings/honors; player careers/rosters; recruiting/transfers; coaches/staff; professional outcomes; football history; schemes/tactics; film/media/education; models/forecasts/accountability; research/findings; and sources/evidence/rights/operations. The full directory defines 45 drawers and 162 uniquely owned record types. That is a long-term inventory, not a recommendation to build 162 tables or populate every cabinet immediately.

## What The Principles Mean In Practice

Collect each authorized observation once, use an idempotent filing key, validate it through the shared process, and store one authoritative version. Classify that same record under many subjects, schools, people, games, seasons, disciplines and sources. A drawer location is a browsing aid; the permanent record ID is its identity.

“Validate once” does not mean accept a claim forever. Corrections create new versions. Competing evidence remains visible. Expired rights can restrict current access. Pages reuse accepted records instead of repeating football interpretation. The catalog is authoritative about provenance and version ownership; it does not turn every filed hypothesis into established truth.

Keep established facts, derived measures, analytical conclusions, predictions, hypotheses, contradictions and unresolved questions distinct. Preserve the exact evidence and inputs behind a forecast. Later results support accountability; they must never rewrite what was predicted earlier.

## Concrete Demonstration Completed

The local proof files **187 records and 188 versions**, using **50 retained games** plus seven explicitly synthetic scenario flows. It imports the retained ranking snapshot, original source qualifiers and an existing research finding without claiming new independent football verification.

- The same record is discoverable through multiple catalog paths without creating additional authoritative versions.
- Home, Rankings, Teams, Playoffs and Research use predetermined shared bundles.
- A newly announced game and its later result share one ID; the old version and issued forecast remain intact.
- A record moved between filesystem and SQLite blob storage retains the same ID, version, hash and HTTP response.
- Rights restrictions exclude retained-source payloads from the prototype's public query path. A link-only film reference does not authorize media storage.
- Historical event dates do not falsely backdate institutional knowledge. Revocation cannot be bypassed by an old version or earlier as-of request.
- Contradictory research survives alongside the original hypothesis. A failed research filing does not block accepted facts.

There are **28 passing local contract tests**, including 12 independently authored checks, plus **18 separate-process HTTP assertions**. Initial failures were retained and corrected, including unresolved/person identities entering facts and unsafe next-game selection. This is real local software evidence; it is not hosted uptime, installed-PWA verification or proof of the five-minute actual-event objective.

An interactive private preview shows the cabinets, catalog filters, five destination manifests, seven scenarios and versioned record details. It is a frozen review copy referencing one exported record index, not a rebuilt production application.

## Existing Value Preserved

The current read-only repository audit pins commit c517803eea0242124cb61c89e1e2370f026bed99, verifies all 1,971 files against GitHub hashes, and inventories 54,406,988 tracked bytes. The migration register maps each file to its preservation role and candidate cabinet. Observations, accepted facts, derived reports and disposable UI copies are not counted as independent sources.

All 104 requirements retain their original fields, values and order; four new columns map cabinet ownership, retrieval contracts, acceptance tests and current status. No requirement is declared completed merely because the architecture accommodates it.

The protected Python 3.11.18 runtime, Official/Standard/Momentum methods, seed/draw settings, forecast archives, historical information, existing research, identity work, season/storage/recovery experiments and publication prototypes remain preserved. Prior exact analytical parity applies to its tested revisions; this newer source audit is not represented as a new model run.

## Scope, Cost And Missing Evidence

The architecture is practical for structured football knowledge. The actual cabinets are unevenly populated. Existing team statistics and forecasts are substantial; complete person careers, documented transfer motivations, coaching responsibilities, NFL outcomes, historical tactics and permitted film processing are not established datasets. Empty space in the directory is not permission or evidence.

The bounded local proof incurred **$0 additional recurring service cost**. Existing structured-history measurements support SQLite/JSON and optional Parquet reuse. Whole-institution growth estimates are materially larger than the existing statistical archive: they describe different scope, not conflicting measurements. The full future institution cannot be promised inside a small free hosted database. Raw video, broad proprietary scouting, unlimited inference and always-on autonomous science are not assumed.

Keep the complete internal evidence catalog separate from bounded public factual/derived publication. Source-specific restrictions can prohibit raw dataset mirrors even when normal application display and private analysis are permitted.

## Recommended Next Work

Continue the knowledge kernel, one retained-domain import at a time, while preserving original bytes and exact model input/output contracts. Integrate the shared retrieval boundary into the existing five destinations after tests establish equivalent behavior. Expand source coverage only after identity, rights and sample-quality gates pass.

Preserve the Architecture B isolation principle—essential facts independent of slower research/analytics—but defer its physical provider choice. The knowledge contracts are portable across the earlier alternatives. No Cloudflare account, new public repository, new schedule or key-custody decision is needed to complete this knowledge-architecture stage.

Before any production migration, still require actual publication timing, full reader/PWA acceptance, exact parity for the migrated revision and a genuinely independent restored backup. The owner-approved permanent vision remains intact; this package establishes its information foundation rather than announcing a completed institution.


---

# Cabinet Inventory

Proposed master knowledge architecture. This is an information inventory, not an approved implementation or a promise that every data category can be acquired. No hosted resource, new acquisition, model change or always-on process is created by this specification.

The fifteen cabinets are logical responsibility boundaries over shared infrastructure. One relational registry can hold identities, typed records, provenance, relationships and revision manifests. Large permitted historical statistics may use columnar storage. Reports and allowed evidence objects can use versioned files. Do not build fifteen databases or repeat a player record in every department.

| Code | Cabinet | Authoritative responsibility | Principal exclusions |
|---|---|---|---|
| ID | Identities & Organizations | Resolve stable people, teams, schools, conferences, leagues, venues and source identifiers. | Season memberships (SE), player participation (PL), coaching appointments (CO), and assertions of motive. |
| SE | Seasons, Competitions & Rules | Keep time-dependent competition structure, season phases, conference membership, eligibility frameworks and historical rules. | Individual games (GE), season statistics (ST), current membership overwritten across history. |
| GE | Games & Events | Authoritative contest identity, schedule, status, essential scores, official release events and observation/publication timing. | Statistical aggregates (ST), rankings (RA), predictions (AN), speculative outcomes. |
| ST | Statistics & Performance | Own observed team, player, unit and play performance facts with denominators and coverage. | Model-derived ratings (AN), recruiting grades (RE), qualitative scouting (SC/RS), unlicensed proprietary grades. |
| RA | Rankings & Honors | Store complete official ranking releases, historical polls, honors and awards as dated source facts. | Proprietary team ratings (AN), incomplete mixed ranking releases, inferred awards. |
| PL | Player Careers, Rosters & Development | Maintain college participation, roster and position histories, eligibility evidence, retention and development measures. | Person master (ID), recruiting/transfer transactions (RE), pro facts (PR), unsupported reasons for leaving. |
| RE | Recruiting & Transfer Transactions | Own permitted recruiting evaluations, commitments, college-entry and transfer transactions with event/as-of dates. | Canonical person identities (ID), inferred transfer motivations, private portal or paid scouting databases. |
| CO | Coaches & Staff | Own staff appointments, responsibilities, coaching relationships and evidence-backed development associations. | Person identities (ID), tactical concept definitions (SC), unsupported development credit or private employment information. |
| PR | Professional Outcomes | Follow college participants into draft, undrafted entry and professional careers, including incomplete and non-NFL outcomes. | Person master (ID), college development causal attribution, presumed failure for players not matched to NFL. |
| HI | Football History & Evolution | Preserve sourced historical narratives, innovations, coaching influences, era context and contradictions. | Canonical rule versions (SE), tactical definitions (SC), factual ranking releases (RA), unlicensed full historical books. |
| SC | Schemes, Tactics & Technique | Define football concepts, personnel roles and evidence-backed observed scheme applications. | Proven automated scouting, personality/motive inference, copyrighted playbooks, statistical facts copied from ST. |
| ME | Film, Media & Coaching Education | Catalog official footage, authorized links and coaching educational references with permissions and provenance. | Restricted footage downloads, redistribution, full-game automatic evaluation, speculative licensing. |
| AN | Models, Forecasts & Accountability | Own exact versioned analytical engines, inputs, immutable forecasts, simulations and outcome accountability. | Official methodology changes via research, overwritten forecasts, future-leaking data, model promotion by test success alone. |
| RS | Research & Findings | Coordinate seven research functions using registered studies, shared evidence and independently assessed findings. | Seven always-on AI agents, automatic scientific validity, promoted Official changes, duplicate authoritative facts. |
| EV | Sources, Evidence, Rights & Operations | Own source register, permission decisions, evidence lineage, validation and operational/recovery governance. | Football fact masters, credentials in records, blanket public-web permissions, claims that backups are proven without restoration. |

## One authoritative home

A person receives one opaque person_id in ID, even when that person is a recruit, college player, transfer, undrafted professional, assistant coach and later head coach. PL, RE, PR and CO hold dated roles/events referencing this identity. Names, jerseys, teams, positions and provider IDs are attributes or mappings, never permanent identity keys. Identity confidence is not evidence that a football claim is true.

A team organization keeps its ID across conference changes. SE owns dated conference memberships, competition formats, season phases and rule versions. GE owns each contest and essential accepted result; ST owns its statistical facts. RA owns official polls and award facts, while AN owns analytical ratings and archived forecasts. Research departments organize work through RS and consume these shared records; they do not maintain seven competing copies of football truth.

Program-health and adaptive team pages are dated materialized views, not another source of authority. They reference recruiting snapshots, roster cohorts, coaching intervals, performance facts, tactical observations and research findings by revision. Every view carries its as-of time, missingness, uncertainty and conflicting evidence. Rebuilding a view must not alter the preserved inputs.

For example, a transfer transaction lives in RE, the roster exit/entry and college participation intervals live in PL, identity matching lives in ID, and a directly documented reason is an evidence-backed claim in EV referenced by those records. A destination or snap change never proves dissatisfaction, NIL incentives or a personal motivation. A development finding lives in RS; player statistics remain ST and staff appointments remain CO.

## Required record envelope

- **record_id:** Opaque immutable globally unique identifier; recommended typed UUID, never name/school/season composite. Cabinet location changes do not change identity.
- **record_type:** Versioned registered type from cabinet directory.
- **revision_id:** Immutable revision identifier and content hash; supersedes_revision_id nullable.
- **valid_from/valid_to:** When fact applies; nullable date precision explicit.
- **recorded_at:** UTC transaction timestamp; distinct from event, source availability and observation time.
- **source_ids/evidence_ids:** At least one provenance reference or explicit synthetic fixture marker for every factual assertion.
- **verification_state:** provisional | verified | disputed | rejected | unknown; separate from permission_status.
- **permission_status/rights_record_id:** allowed | restricted | unknown | expired; allowed_actions separately list acquire, retain, transform, publish, link.
- **provenance_kind:** observed | official_reported | derived | human_interpreted | synthetic; never silently relabel.
- **owner_type/owner_record_id:** One authoritative typed record; navigation folders and derived views reference it.
- **method_version/input_revision_ids:** Required for derived records; nullable with stated not_applicable for reported facts.
- **visibility/retention:** Public/private/restricted classification, retention/deletion policy and permitted release projection.
- **quality_flags:** Missingness, coverage, conflicts, uncertainty, validation checks, identity-resolution status.
- **status_history:** Append transitions; historical record retrieval remains reproducible subject to source deletion duties.

## Acquisition and permission gates

An available category is a place for knowledge, not permission to populate it. Each proposed source has its own EV register entry recording fields, historical/current coverage, completeness, acquisition method, permitted actions, retention, redistribution, quotas, costs and review date. Unknown permissions block acquisition/use for the relevant action. No catalog path licenses downloading film, scraping recruiting sites or keeping a restricted raw document. An authorized link can be retained without permission to process the linked film.

Raw source observations, accepted facts, derived metrics and research interpretations stay distinct. Every sourced assertion references provenance. Every derived output references exact input revisions and a method version. Missing data remains missing: zero, unknown, unranked, not applicable, not matched and outside coverage are separate states. Snap counts, injuries, depth charts, historical eligibility and transfer reasons are particularly incomplete.

Essential GE/RA publication receives resource priority and uses validated release projections. Research ingestion, film discovery and expensive queries must not acquire a lock or quota reservation that delays accepted essential facts. Publication of a complete ranking release is atomic; partial rankings remain unpublished/provisional. Permanent knowledge does not require permanent verbose operational logs or unlimited raw-response retention.

## Growth and physical storage

The following are planning ranges, not measurements. They describe incremental structured/metadata accumulation over one, five and ten additional years across FBS, excluding existing imported history, backups, replicas, unrestricted raw files and video. They cannot be used to claim that a Cloudflare Free hot database or an ordinary Git repository can hold the institution. Actual source density, play-by-play detail, revision cadence and evidence rights must be measured.

| Code | 1 / 5 / 10 additional-year estimate | Storage characteristic |
|---|---|---|
| ID | 0.05–0.3 GB / 0.2–1 GB / 0.5–2 GB | Indexed relational master and crosswalk; normalized aliases, unique source namespaces. |
| SE | 0.01–0.05 GB / 0.03–0.15 GB / 0.05–0.3 GB | Small relational configuration plus immutable versioned manifests. |
| GE | 0.05–0.3 GB / 0.2–1.5 GB / 0.4–3 GB | Hot indexed facts; cold observations columnar; immutable publication bundles separate from research. |
| ST | 0.2–2 GB / 1–10 GB / 2–25 GB | Relational hot summaries; Parquet cold play-level facts; query indexes by season/game/entity. |
| RA | 0.01–0.1 GB / 0.05–0.4 GB / 0.1–0.8 GB | Small relational releases plus atomic immutable snapshot bundles. |
| PL | 0.05–0.5 GB / 0.3–2 GB / 0.7–5 GB | Temporal relational career graph; versioned cohort tables; evidence-linked claims. |
| RE | 0.05–0.4 GB / 0.2–1.5 GB / 0.5–4 GB | Temporal transactions and snapshots; source-specific rating scales retained. |
| CO | 0.01–0.1 GB / 0.05–0.4 GB / 0.1–1 GB | Small relational temporal relationship graph with claim references. |
| PR | 0.05–0.4 GB / 0.2–1.5 GB / 0.4–4 GB | Temporal relational careers and columnar season statistics; censored endpoint tables. |
| HI | 0.02–0.2 GB / 0.1–0.8 GB / 0.2–2 GB | Versioned narrative documents plus relational evidence/concept links. |
| SC | 0.02–0.2 GB / 0.1–0.8 GB / 0.2–2 GB | Small concept graph and structured labels; no tracking video assumed. |
| ME | 0.01–0.1 GB / 0.05–0.4 GB / 0.1–1 GB metadata; authorized video excluded | Relational metadata and locators; optional authorized blob storage separately budgeted, not assumed. |
| AN | 0.05–0.5 GB / 0.3–3 GB / 0.7–8 GB; simulation trace detail excluded unless budgeted | Immutable forecast objects + indexed evaluation facts; parameter/code manifests; large traces optional. |
| RS | 0.02–0.3 GB / 0.1–1.5 GB / 0.3–4 GB excluding separately budgeted raw data | Shared relational registry/claim graph plus versioned reports; bounded queue and content hashes. |
| EV | 0.05–0.5 GB / 0.3–2.5 GB / 0.7–6 GB with bounded operational retention; raw evidence size separately inventoried | Shared governance tables and content-addressed permitted objects; immutable manifests; short-lived verbose logs not permanent knowledge. |

Summing the independent broad structured-data ranges gives roughly **0.65–5.95 GB at one year, 3.18–27.45 GB at five years and 6.95–68.1 GB at ten years**. These are uncertainty envelopes, not a capacity forecast or measured compression result; categories must be deduplicated and benchmarked before commitment. Revision counts and retained raw evidence can dominate them. Authorized video would require a separate capacity and permission decision and is deliberately absent.

Operational hot storage should contain only current permitted facts, indexes, queue state and recent readback/recovery metadata within an approved hard cap. Historical facts, frozen cohorts, forecast archives and research outputs require coherent cold exports with checksums and schema versions. Git stores code, small manifests and reviewed publications; do not assume it is a ten-year database or unrestricted blob archive. A backup replicates permitted data and therefore increases physical storage beyond the inventory ranges.

## Coverage and unresolved work

The recovered 104-requirement ledger was read without modification; its source hash and row count are in cabinet-specs.json. This inventory supplies homes for requirements, not 104 acceptance decisions. Parent-level traceability must map each requirement to records, existing evidence and outstanding gates. No category becomes operationally Verified from this directory alone.

Coverage includes all seven research responsibilities, statistical and scheme knowledge, special teams, position groups, coaching and history, recruiting/portal movement, eligible starter and reserve retention, production-weighted turnover, player development, undrafted entry, non-NFL/unknown outcomes, professional awards/longevity and football-relevant postcareer roles. Athlete motives, private medical/personal details and unsupported coaching causation remain excluded.

Before physical implementation, resolve source rights and field coverage, assign data-steward duties, approve retention and public projections, benchmark real source volumes and confirm where durable archives and independently tested backups can reside at zero additional recurring cost. Human-assigned stewardship does not imply new subscriptions, employees or autonomous agents.


---

# Detailed Folder and Record Directory

Companion to CabinetInventory.md and cabinet-specs.json. These paths are logical navigation/export templates. Each canonical record is stored once in shared infrastructure; related cabinets carry IDs and view links. A drawer is a stable subject grouping, not a new application or database.

Every record type inherits the required envelope in the inventory: immutable identity, immutable revision/hash, valid and recorded times, source/evidence references, verification and permission states, provenance kind, ownership, derived method/input versions where applicable, visibility/retention and quality flags. Required fields below are additional type-specific fields; a composite list is refined into a schema before development. Unknown values are explicit with a reason rather than invented.

The standard subfolders are `revisions/{revision_id}/`, `references/` (IDs only) and `validation/` (decision references). Revisions hold snapshots or locators, not automatic copies of every source artifact. Delete/takedown obligations supersede unrestricted payload retention; retain only lawful audit metadata.

## ID — Identities & Organizations

**Purpose:** Resolve stable people, teams, schools, conferences, leagues, venues and source identifiers.

**Exclusions:** Season memberships (SE), player participation (PL), coaching appointments (CO), and assertions of motive.

**Authority:** ID owns only its registered record types; other cabinets link canonical record/revision IDs, never copied masters. Domain steward role assigned by owner; no new staffing implied.

### people

Folder: `ID/people/{record_type}/{record_id}/`

Record types: `person`, `person_alias`, `identity_link`, `identity_review`.

Additional required fields: person_id, display_name, entity_type; alias_text, language, valid_interval; source_namespace, source_key, match_method, confidence, review_status.

Relationships and constraints: person_id → PL/CO/PR/RE; aliases → person_id.

### organizations

Folder: `ID/organizations/{record_type}/{record_id}/`

Record types: `organization`, `organization_alias`, `organization_relationship`, `venue`.

Additional required fields: organization_id, organization_type, display_name, valid_interval; parent_id, relationship_type; venue_id, location_precision.

Relationships and constraints: organization_id → SE/GE/PL/CO/RE/PR; venue_id → GE.

### resolution

Folder: `ID/resolution/{record_type}/{record_id}/`

Record types: `match_candidate`, `merge_decision`, `split_decision`.

Additional required fields: candidate_entity_ids, evidence_ids, decision, reviewer_id, decision_at, supersedes_decision_id.

Relationships and constraints: never merge on name alone; retired IDs retain redirects; erroneous merges reversible.

**Acquisition and validation cadence:** New entities at intake; aliases and changes on evidence arrival; unresolved identity queue reviewed before verified publication.

**History:** Slow-changing masters; append identity decisions and dated aliases, preserve old identifiers.

**Permissions:** Personal data limited to documented athletic/professional relevance; minors exclude contact, private school/living details and inferred sensitive traits.

**Storage:** Indexed relational master and crosswalk; normalized aliases, unique source namespaces.

**Growth estimate:** 0.05–0.3 GB / 0.2–1 GB / 0.5–2 GB. Planning estimate, not measured. Incremental metadata/structured facts for 1/5/10 additional years, all FBS programs; excluding existing imported history, replicated backups, unrestricted raw documents and video. Broad uncertainty; benchmark before capacity commitment.

**Consumers:** Every cabinet; public team/person pages; reconciliation.

## SE — Seasons, Competitions & Rules

**Purpose:** Keep time-dependent competition structure, season phases, conference membership, eligibility frameworks and historical rules.

**Exclusions:** Individual games (GE), season statistics (ST), current membership overwritten across history.

**Authority:** SE owns only its registered record types; other cabinets link canonical record/revision IDs, never copied masters. Domain steward role assigned by owner; no new staffing implied.

### season_manifests

Folder: `SE/season_manifests/{record_type}/{record_id}/`

Record types: `season`, `phase`, `competition`, `calendar_event`.

Additional required fields: season_id, label, sport, competition_id; phase_id, starts_at, ends_at, timezone; selection_effective_at.

Relationships and constraints: season_id → every season-scoped cabinet.

### membership_and_format

Folder: `SE/membership_and_format/{record_type}/{record_id}/`

Record types: `membership`, `format_version`, `postseason_slot`.

Additional required fields: organization_id, competition_id, effective_from, effective_to; format_id, rule_version_id; qualification_basis.

Relationships and constraints: ID organizations; GE fixtures; AN simulation rules.

### rules_and_eligibility

Folder: `SE/rules_and_eligibility/{record_type}/{record_id}/`

Record types: `rule_version`, `eligibility_policy`, `policy_application`.

Additional required fields: rule_version_id, authority_id, effective_interval, source_ids; policy_id; application_scope, decision_basis.

Relationships and constraints: HI rule-change narrative links versions; PL eligibility uses policy references.

**Acquisition and validation cadence:** Preseason approval plus event-triggered official changes; phase checks daily in active season.

**History:** Freeze effective dated versions; corrections append superseding versions, never reinterpret past seasons with current rules.

**Permissions:** Official documents may be linked and facts extracted within permission; retention of complete documents requires EV rights.

**Storage:** Small relational configuration plus immutable versioned manifests.

**Growth estimate:** 0.01–0.05 GB / 0.03–0.15 GB / 0.05–0.3 GB. Planning estimate, not measured. Incremental metadata/structured facts for 1/5/10 additional years, all FBS programs; excluding existing imported history, replicated backups, unrestricted raw documents and video. Broad uncertainty; benchmark before capacity commitment.

**Consumers:** Season management; schedules; all historical research; playoffs and forecasts.

## GE — Games & Events

**Purpose:** Authoritative contest identity, schedule, status, essential scores, official release events and observation/publication timing.

**Exclusions:** Statistical aggregates (ST), rankings (RA), predictions (AN), speculative outcomes.

**Authority:** GE owns only its registered record types; other cabinets link canonical record/revision IDs, never copied masters. Domain steward role assigned by owner; no new staffing implied.

### schedule_and_status

Folder: `GE/schedule_and_status/{record_type}/{record_id}/`

Record types: `game`, `schedule_revision`, `status_transition`.

Additional required fields: game_id, season_id, competition_id, home_team_id, away_team_id, scheduled_at, venue_id; state, observed_at.

Relationships and constraints: ID teams; SE seasons; ST/AN/ME reference game_id.

### results_and_reconciliation

Folder: `GE/results_and_reconciliation/{record_type}/{record_id}/`

Record types: `result_observation`, `accepted_result`, `conflict_case`.

Additional required fields: game_id, source_record_id, observed_at, source_available_at, actual_event_at nullable, score_home, score_away, status, verification_state, revision.

Relationships and constraints: EV evidence/rights; accepted revision has source observations, no silent conflict overwrite.

### release_and_publication_events

Folder: `GE/release_and_publication_events/{record_type}/{record_id}/`

Record types: `release_event`, `publication_receipt`, `reader_receipt`.

Additional required fields: event_id, event_type, actual_at nullable, uncertainty, source_available_at, detected_at, validated_at, published_at, publicly_verified_at, content_hash.

Relationships and constraints: RA releases refer event_id; EV operational logs refer receipt IDs.

**Acquisition and validation cadence:** Authorized active-window polling within source budgets; independent verification each accepted revision.

**History:** Event-sourced observations; immutable accepted revisions; provisional/verified/conflict states explicit.

**Permissions:** Authorized source allowlist mandatory; no experimental acquisition on production quota. Unknown actual event time remains null.

**Storage:** Hot indexed facts; cold observations columnar; immutable publication bundles separate from research.

**Growth estimate:** 0.05–0.3 GB / 0.2–1.5 GB / 0.4–3 GB. Planning estimate, not measured. Incremental metadata/structured facts for 1/5/10 additional years, all FBS programs; excluding existing imported history, replicated backups, unrestricted raw documents and video. Broad uncertainty; benchmark before capacity commitment.

**Consumers:** Home; schedules/results; latency accountability; ST/AN/RS.

## ST — Statistics & Performance

**Purpose:** Own observed team, player, unit and play performance facts with denominators and coverage.

**Exclusions:** Model-derived ratings (AN), recruiting grades (RE), qualitative scouting (SC/RS), unlicensed proprietary grades.

**Authority:** ST owns only its registered record types; other cabinets link canonical record/revision IDs, never copied masters. Domain steward role assigned by owner; no new staffing implied.

### games_and_plays

Folder: `ST/games_and_plays/{record_type}/{record_id}/`

Record types: `team_game_stat`, `player_game_stat`, `play`, `drive`.

Additional required fields: game_id, entity_id, stat_definition_id, value, unit, denominator, coverage; play_id, drive_id, sequence, clock, situation.

Relationships and constraints: ID entities; GE game_id; SE rule versions.

### season_and_units

Folder: `ST/season_and_units/{record_type}/{record_id}/`

Record types: `season_stat`, `position_group_stat`, `special_teams_stat`, `participation`.

Additional required fields: season_id, entity_id, metric_id, aggregation_method, sample_n; position_group_version, participation_basis, snaps nullable.

Relationships and constraints: PL roster/position intervals; snaps require source and coverage, not inferred from box scores.

### definitions_and_adjustments

Folder: `ST/definitions_and_adjustments/{record_type}/{record_id}/`

Record types: `stat_definition`, `correction`, `derived_metric`.

Additional required fields: definition_id, formula_version, units, opportunity_basis; original_record_id, correction_reason; input_revision_ids.

Relationships and constraints: AN owns predictive transforms; RS findings reference exact ST revisions.

**Acquisition and validation cadence:** After authorized provider releases; correction reconciliation weekly in season and season-close snapshot.

**History:** Retain raw permitted observations and versioned aggregates; distinguish missing, not applicable, zero and estimated.

**Permissions:** Field-level source entitlements; snap/tracking data unavailable until source permission established.

**Storage:** Relational hot summaries; Parquet cold play-level facts; query indexes by season/game/entity.

**Growth estimate:** 0.2–2 GB / 1–10 GB / 2–25 GB. Planning estimate, not measured. Incremental metadata/structured facts for 1/5/10 additional years, all FBS programs; excluding existing imported history, replicated backups, unrestricted raw documents and video. Broad uncertainty; benchmark before capacity commitment.

**Consumers:** Rankings; Teams; player research; all statistical and predictive studies.

## RA — Rankings & Honors

**Purpose:** Store complete official ranking releases, historical polls, honors and awards as dated source facts.

**Exclusions:** Proprietary team ratings (AN), incomplete mixed ranking releases, inferred awards.

**Authority:** RA owns only its registered record types; other cabinets link canonical record/revision IDs, never copied masters. Domain steward role assigned by owner; no new staffing implied.

### polls_and_releases

Folder: `RA/polls_and_releases/{record_type}/{record_id}/`

Record types: `poll`, `ranking_release`, `ranked_entry`, `ballot_if_permitted`.

Additional required fields: poll_id, authority_id; release_id, season_id, effective_at, completeness, expected_entry_count; rank, team_id, points nullable.

Relationships and constraints: GE release_event; ID team/person; SE season.

### awards_and_honors

Folder: `RA/awards_and_honors/{record_type}/{record_id}/`

Record types: `award_definition`, `award_result`, `selection`.

Additional required fields: award_id, awarding_body_id, criteria_version, level; recipient_id, season_id, selection_type, announced_at.

Relationships and constraints: PR professional awards link same RA master; no duplicate award ownership.

### historical_ranking_research

Folder: `RA/historical_ranking_research/{record_type}/{record_id}/`

Record types: `historical_ranking_snapshot`, `provenance_gap`.

Additional required fields: source_release_id, transcription_method, verification_status, gap_reason.

Relationships and constraints: RS owns interpretation; RA owns factual historical rank entries.

**Acquisition and validation cadence:** At official release with atomic whole-release validation; historical ingestion reviewed per batch.

**History:** Immutable complete release editions; corrections supersede; no partial ranking promotion.

**Permissions:** Poll facts and full ballots have distinct rights; no assumed right to reproduce proprietary narratives.

**Storage:** Small relational releases plus atomic immutable snapshot bundles.

**Growth estimate:** 0.01–0.1 GB / 0.05–0.4 GB / 0.1–0.8 GB. Planning estimate, not measured. Incremental metadata/structured facts for 1/5/10 additional years, all FBS programs; excluding existing imported history, replicated backups, unrestricted raw documents and video. Broad uncertainty; benchmark before capacity commitment.

**Consumers:** Rankings; Home; historical studies; honors and professional outcomes.

## PL — Player Careers, Rosters & Development

**Purpose:** Maintain college participation, roster and position histories, eligibility evidence, retention and development measures.

**Exclusions:** Person master (ID), recruiting/transfer transactions (RE), pro facts (PR), unsupported reasons for leaving.

**Authority:** PL owns only its registered record types; other cabinets link canonical record/revision IDs, never copied masters. Domain steward role assigned by owner; no new staffing implied.

### rosters_and_roles

Folder: `PL/rosters_and_roles/{record_type}/{record_id}/`

Record types: `roster_membership`, `position_assignment`, `position_group`, `depth_observation`.

Additional required fields: person_id, team_id, season_id, valid_interval, roster_status, source_ids; position_code, role_basis; depth_as_of.

Relationships and constraints: ID person_id remains constant through school/position changes; CO staff references same person master.

### eligibility_and_departures

Folder: `PL/eligibility_and_departures/{record_type}/{record_id}/`

Record types: `eligibility_observation`, `departure`, `retention_cohort`.

Additional required fields: policy_id, person_id, season_id, status, basis, confidence; departure_type, eligible_return_status, reason_claim_id nullable; cohort_definition_id.

Relationships and constraints: SE eligibility policies; RE transfer event; EV reason evidence; unknown motives remain unknown.

### development_and_continuity

Folder: `PL/development_and_continuity/{record_type}/{record_id}/`

Record types: `contribution_milestone`, `development_measure`, `continuity_measure`.

Additional required fields: person_id, input_stat_revisions, metric_definition, opportunity_denominator, baseline_date; cohort_ids, uncertainty, comparison_group.

Relationships and constraints: ST facts; RE initial expectations; RS validated interpretation; measures not causal coaching credit.

**Acquisition and validation cadence:** Preseason roster baseline, permitted update windows and postseason audit; derived cohorts recomputed only from versioned inputs.

**History:** Append dated roster/eligibility/position observations; preserve unresolved disappearance versus confirmed departure.

**Permissions:** No inferred NIL, dissatisfaction, personal or medical cause; evidence-scoped athletic information only.

**Storage:** Temporal relational career graph; versioned cohort tables; evidence-linked claims.

**Growth estimate:** 0.05–0.5 GB / 0.3–2 GB / 0.7–5 GB. Planning estimate, not measured. Incremental metadata/structured facts for 1/5/10 additional years, all FBS programs; excluding existing imported history, replicated backups, unrestricted raw documents and video. Broad uncertainty; benchmark before capacity commitment.

**Consumers:** Teams; position groups; retention/turnover; player evaluation; longitudinal RS/AN.

## RE — Recruiting & Transfer Transactions

**Purpose:** Own permitted recruiting evaluations, commitments, college-entry and transfer transactions with event/as-of dates.

**Exclusions:** Canonical person identities (ID), inferred transfer motivations, private portal or paid scouting databases.

**Authority:** RE owns only its registered record types; other cabinets link canonical record/revision IDs, never copied masters. Domain steward role assigned by owner; no new staffing implied.

### recruiting

Folder: `RE/recruiting/{record_type}/{record_id}/`

Record types: `recruit_evaluation`, `commitment`, `signing`, `class_membership`.

Additional required fields: person_id, recruiting_cycle, provider_id, provider_player_key, rating_scale_version, rating, rank_scope, as_of; committed_team_id, event_type.

Relationships and constraints: ID crosswalk; SE cycle/season mapping; PL eventual roster membership.

### transfers_and_movement

Folder: `RE/transfers_and_movement/{record_type}/{record_id}/`

Record types: `transfer_event`, `destination_event`, `transaction_reversal`.

Additional required fields: person_id, origin_team_id nullable, destination_team_id nullable, event_type, announced_at, effective_at nullable, evidence_ids.

Relationships and constraints: PL departure/arrival and PR professional entry link events; event corrections retain lineage.

### class_and_acquisition_measures

Folder: `RE/class_and_acquisition_measures/{record_type}/{record_id}/`

Record types: `recruiting_class_snapshot`, `acquisition_cohort`, `reason_claim_reference`.

Additional required fields: team_id, cycle, as_of, completeness, provider_methodology; input_event_ids, metric_definition; EV claim_id.

Relationships and constraints: RS recruiting effectiveness and scheme-fit studies use exact snapshots, never future ratings.

**Acquisition and validation cadence:** Permitted signing/portal-window checks; freeze dated baselines before outcomes; source correction audit.

**History:** Capture as-of ratings, commitments/decommitments and final enrollment separately; missing and unranked distinct.

**Permissions:** Public access is not acquisition permission; no restricted portal enablement. Documented reason claim never replaced by destination-based inference.

**Storage:** Temporal transactions and snapshots; source-specific rating scales retained.

**Growth estimate:** 0.05–0.4 GB / 0.2–1.5 GB / 0.5–4 GB. Planning estimate, not measured. Incremental metadata/structured facts for 1/5/10 additional years, all FBS programs; excluding existing imported history, replicated backups, unrestricted raw documents and video. Broad uncertainty; benchmark before capacity commitment.

**Consumers:** Recruiting; roster construction; transfer effectiveness; career/outcome studies; preseason research.

## CO — Coaches & Staff

**Purpose:** Own staff appointments, responsibilities, coaching relationships and evidence-backed development associations.

**Exclusions:** Person identities (ID), tactical concept definitions (SC), unsupported development credit or private employment information.

**Authority:** CO owns only its registered record types; other cabinets link canonical record/revision IDs, never copied masters. Domain steward role assigned by owner; no new staffing implied.

### appointments_and_responsibilities

Folder: `CO/appointments_and_responsibilities/{record_type}/{record_id}/`

Record types: `appointment`, `responsibility_interval`, `interim_assignment`.

Additional required fields: person_id, organization_id, title, start_at, end_at nullable, responsibility_type, evidence_ids.

Relationships and constraints: ID people/teams; SE effective season intervals; PL exposure linkage.

### relationships_and_trees

Folder: `CO/relationships_and_trees/{record_type}/{record_id}/`

Record types: `coaching_relationship`, `mentorship_claim`, `staff_overlap`.

Additional required fields: person_id, related_person_id, relation_type, interval, evidence_ids, assertion_status.

Relationships and constraints: HI histories and SC influences reference evidence; staff overlap alone is not proven mentorship.

### evaluation_context

Folder: `CO/evaluation_context/{record_type}/{record_id}/`

Record types: `staff_context`, `player_staff_exposure`, `coaching_measure`.

Additional required fields: appointment_ids, roster_interval_ids, contact_basis, overlap_duration; metric_version, controls, uncertainty.

Relationships and constraints: PL development, ST performance; RS owns causal interpretation; PR outcomes not sole credit.

**Acquisition and validation cadence:** Official hire/departure monitoring within authorized budgets; offseason full staff audit.

**History:** Temporal appointment ledger; duty uncertainty explicit; trees are sourced typed relationships.

**Permissions:** Source factual roles with provenance; no implied personal relationships or unverified reasons for departure.

**Storage:** Small relational temporal relationship graph with claim references.

**Growth estimate:** 0.01–0.1 GB / 0.05–0.4 GB / 0.1–1 GB. Planning estimate, not measured. Incremental metadata/structured facts for 1/5/10 additional years, all FBS programs; excluding existing imported history, replicated backups, unrestricted raw documents and video. Broad uncertainty; benchmark before capacity commitment.

**Consumers:** Team profiles; coaching intelligence; history; development attribution; RS/AN.

## PR — Professional Outcomes

**Purpose:** Follow college participants into draft, undrafted entry and professional careers, including incomplete and non-NFL outcomes.

**Exclusions:** Person master (ID), college development causal attribution, presumed failure for players not matched to NFL.

**Authority:** PR owns only its registered record types; other cabinets link canonical record/revision IDs, never copied masters. Domain steward role assigned by owner; no new staffing implied.

### entry_and_draft

Folder: `PR/entry_and_draft/{record_type}/{record_id}/`

Record types: `draft_selection`, `undrafted_entry`, `professional_identity_link`, `outcome_followup`.

Additional required fields: person_id, league_id, draft_year, round, overall_pick, team_id; entry_date, entry_type; followup_cutoff, match_status.

Relationships and constraints: ID shared person_id; PL all college spells; RE initial expectations.

### careers_and_opportunities

Folder: `PR/careers_and_opportunities/{record_type}/{record_id}/`

Record types: `professional_roster_spell`, `pro_stat`, `pro_start`, `pro_snap`, `injury_availability_if_permitted`.

Additional required fields: person_id, team_id, season_id, interval, roster_status; metric_id, value, opportunity_basis, coverage.

Relationships and constraints: RA honors master; ST metric definitions where shared; pro facts owned here not copied into PL.

### longitudinal_outcomes

Folder: `PR/longitudinal_outcomes/{record_type}/{record_id}/`

Record types: `career_window`, `survival_status`, `expected_outcome_residual`, `attribution_allocation`.

Additional required fields: person_id, entry_cohort, horizon_years, censor_date, exposure, endpoint_definition; allocation_method_version, college_spell_weights.

Relationships and constraints: 1/3/5/10-year censor-aware comparisons; zero NFL match is unknown until coverage-qualified followup; RS owns conclusions.

**Acquisition and validation cadence:** After authorized weekly/season provider releases; annual horizon/censoring refresh.

**History:** Preserve draft and UDFA separately; retired/active/unknown status with as-of date; outcomes survive school changes.

**Permissions:** nflverse code/data licenses separately recorded in EV; official/proprietary awards and injury fields reviewed individually. Postcareer data limited to documented football-relevant roles.

**Storage:** Temporal relational careers and columnar season statistics; censored endpoint tables.

**Growth estimate:** 0.05–0.4 GB / 0.2–1.5 GB / 0.4–4 GB. Planning estimate, not measured. Incremental metadata/structured facts for 1/5/10 additional years, all FBS programs; excluding existing imported history, replicated backups, unrestricted raw documents and video. Broad uncertainty; benchmark before capacity commitment.

**Consumers:** NFL success; recruiting/development research; program outlook; coaching attribution sensitivity.

## HI — Football History & Evolution

**Purpose:** Preserve sourced historical narratives, innovations, coaching influences, era context and contradictions.

**Exclusions:** Canonical rule versions (SE), tactical definitions (SC), factual ranking releases (RA), unlicensed full historical books.

**Authority:** HI owns only its registered record types; other cabinets link canonical record/revision IDs, never copied masters. Domain steward role assigned by owner; no new staffing implied.

### eras_and_timelines

Folder: `HI/eras_and_timelines/{record_type}/{record_id}/`

Record types: `historical_event`, `era`, `innovation_claim`.

Additional required fields: event_id, event_date_or_range, date_precision, organizations, people, claim_ids, confidence.

Relationships and constraints: ID entities; SE rules; SC concepts; GE historic games.

### histories_and_lineages

Folder: `HI/histories_and_lineages/{record_type}/{record_id}/`

Record types: `program_history`, `coaching_lineage_narrative`, `concept_lineage`.

Additional required fields: subject_id, period, evidence_ids, competing_claim_ids, publication_revision.

Relationships and constraints: CO typed relationship master; SC concept master; no duplicate lineage facts.

### historical_sources_and_disputes

Folder: `HI/historical_sources_and_disputes/{record_type}/{record_id}/`

Record types: `transcription`, `historical_gap`, `contested_origin`.

Additional required fields: source_id, permitted_excerpt, transcription_method, reviewer_id; uncertainty, competing_evidence.

Relationships and constraints: EV sources/rights; RS findings; RA historical ranking facts linked.

**Acquisition and validation cadence:** Human-directed research intake; periodic evidence/citation audit, no fabricated cadence requirement.

**History:** Version interpretations; preserve contradictory origin claims and date uncertainty.

**Permissions:** Link/quote within rights and word limits; no automatic full-book/article retention.

**Storage:** Versioned narrative documents plus relational evidence/concept links.

**Growth estimate:** 0.02–0.2 GB / 0.1–0.8 GB / 0.2–2 GB. Planning estimate, not measured. Incremental metadata/structured facts for 1/5/10 additional years, all FBS programs; excluding existing imported history, replicated backups, unrestricted raw documents and video. Broad uncertainty; benchmark before capacity commitment.

**Consumers:** Research repository; scheme knowledge; historical team profiles; education references.

## SC — Schemes, Tactics & Technique

**Purpose:** Define football concepts, personnel roles and evidence-backed observed scheme applications.

**Exclusions:** Proven automated scouting, personality/motive inference, copyrighted playbooks, statistical facts copied from ST.

**Authority:** SC owns only its registered record types; other cabinets link canonical record/revision IDs, never copied masters. Domain steward role assigned by owner; no new staffing implied.

### concept_library

Folder: `SC/concept_library/{record_type}/{record_id}/`

Record types: `concept`, `concept_variant`, `prerequisite`, `countermeasure`, `terminology_alias`.

Additional required fields: concept_id, domain offense/defense/special_teams, definition_version, personnel_roles, evidence_ids, ambiguity.

Relationships and constraints: ID people/org; HI evolution; ME authorized observation references.

### team_and_play_observations

Folder: `SC/team_and_play_observations/{record_type}/{record_id}/`

Record types: `scheme_observation`, `tactical_adjustment`, `personnel_package`.

Additional required fields: team_id, game_id, play_id nullable, concept_id, interval, observer_id, evidence_locator, confidence, independent_labels.

Relationships and constraints: GE/ST play IDs; PL roles; observation scope prevents treating highlights as full-game evidence.

### evaluation_and_fit

Folder: `SC/evaluation_and_fit/{record_type}/{record_id}/`

Record types: `technique_rubric`, `scheme_fit_hypothesis`, `position_dependency`.

Additional required fields: rubric_id, label_definition, opportunities, visibility_limitations, reviewer; person_id, concept_id, basis.

Relationships and constraints: RS validation owns findings; AN integration only through governed model versions.

**Acquisition and validation cadence:** Authorized human/assisted observations at study intake; independent label review before validated claims.

**History:** Version definitions/rubrics and disagreements; uncertain classification explicit.

**Permissions:** Film observation only within ME/EV permission; no unauthorized download or automated full-game evaluation.

**Storage:** Small concept graph and structured labels; no tracking video assumed.

**Growth estimate:** 0.02–0.2 GB / 0.1–0.8 GB / 0.2–2 GB. Planning estimate, not measured. Incremental metadata/structured facts for 1/5/10 additional years, all FBS programs; excluding existing imported history, replicated backups, unrestricted raw documents and video. Broad uncertainty; benchmark before capacity commitment.

**Consumers:** Scheme research; player fit; coaching/history; team profiles; experimental forecasts.

## ME — Film, Media & Coaching Education

**Purpose:** Catalog official footage, authorized links and coaching educational references with permissions and provenance.

**Exclusions:** Restricted footage downloads, redistribution, full-game automatic evaluation, speculative licensing.

**Authority:** ME owns only its registered record types; other cabinets link canonical record/revision IDs, never copied masters. Domain steward role assigned by owner; no new staffing implied.

### catalog

Folder: `ME/catalog/{record_type}/{record_id}/`

Record types: `media_reference`, `coaching_presentation`, `channel_reference`.

Additional required fields: media_id, source_id, URL, publisher_id, published_at, team_ids, opponent_ids, game_id nullable, footage_type, completeness.

Relationships and constraints: EV rights master; GE game; ID teams/speakers; SC concepts.

### rights_and_access_views

Folder: `ME/rights_and_access_views/{record_type}/{record_id}/`

Record types: `permission_reference`, `access_check`, `availability_event`.

Additional required fields: media_id, rights_record_id, allowed_actions, expires_at, access_checked_at, availability_state.

Relationships and constraints: EV authoritative legal/permission record; ME view references not copied policy.

### annotations_and_research_links

Folder: `ME/annotations_and_research_links/{record_type}/{record_id}/`

Record types: `media_locator`, `observation_session`, `research_attachment`.

Additional required fields: media_id, start_timecode, end_timecode, label_scope, study_id, observer_id, evidence_id.

Relationships and constraints: SC observations; RS studies; restricted media retains catalog metadata only if permitted.

**Acquisition and validation cadence:** Bounded approved source discovery; link/permission refresh before use; no automatic right expansion.

**History:** Retain URL metadata and access history; takedowns disable use without erasing legitimate audit lineage.

**Permissions:** Default link-only/unknown; download/process/redistribute separately authorized. High-school records only appropriate documented athletic information.

**Storage:** Relational metadata and locators; optional authorized blob storage separately budgeted, not assumed.

**Growth estimate:** 0.01–0.1 GB / 0.05–0.4 GB / 0.1–1 GB metadata; authorized video excluded. Planning estimate, not measured. Incremental metadata/structured facts for 1/5/10 additional years, all FBS programs; excluding existing imported history, replicated backups, unrestricted raw documents and video. Broad uncertainty; benchmark before capacity commitment.

**Consumers:** Film discovery; tactical/statistical research crosslinks; coaching presentations.

## AN — Models, Forecasts & Accountability

**Purpose:** Own exact versioned analytical engines, inputs, immutable forecasts, simulations and outcome accountability.

**Exclusions:** Official methodology changes via research, overwritten forecasts, future-leaking data, model promotion by test success alone.

**Authority:** AN owns only its registered record types; other cabinets link canonical record/revision IDs, never copied masters. Domain steward role assigned by owner; no new staffing implied.

### methods_and_models

Folder: `AN/methods_and_models/{record_type}/{record_id}/`

Record types: `methodology_version`, `model_version`, `configuration`, `input_snapshot`.

Additional required fields: model_id, role official/challenger, code_revision, method_hash, config_hash, seeds, simulation_parameters, training_cutoff.

Relationships and constraints: ST/GE/PL/SE/RE revision references; EV execution environment.

### forecasts_and_simulations

Folder: `AN/forecasts_and_simulations/{record_type}/{record_id}/`

Record types: `forecast`, `conference_projection`, `cfp_simulation`, `forecast_archive`.

Additional required fields: forecast_id, issued_at, target_game_or_season_id, input_snapshot_id, expected_margin, win_probability, mode standard/momentum, immutable_hash.

Relationships and constraints: GE targets; SE historical format; preserve exact incumbent outputs.

### evaluation_and_promotion

Folder: `AN/evaluation_and_promotion/{record_type}/{record_id}/`

Record types: `accountability_result`, `calibration`, `comparison_population`, `promotion_decision`.

Additional required fields: forecast_ids, outcome_revision_ids, scoring_rule, chronology, population_hash, confidence_interval, evaluator_id; approval_id nullable.

Relationships and constraints: RS predictive study; independent reproduction; protected Official promotion explicit owner-governed.

**Acquisition and validation cadence:** Existing production cadence retained; challengers bounded separate runs; accountable scoring when verified outcomes arrive.

**History:** Forecasts immutable before events; correction or invalidation append only; archive exact historical inputs/rules.

**Permissions:** Authorized data features only; no holdout peeking; rights travel into derived outputs and reproducibility artifacts.

**Storage:** Immutable forecast objects + indexed evaluation facts; parameter/code manifests; large traces optional.

**Growth estimate:** 0.05–0.5 GB / 0.3–3 GB / 0.7–8 GB; simulation trace detail excluded unless budgeted. Planning estimate, not measured. Incremental metadata/structured facts for 1/5/10 additional years, all FBS programs; excluding existing imported history, replicated backups, unrestricted raw documents and video. Broad uncertainty; benchmark before capacity commitment.

**Consumers:** Predictions; Playoffs; accountability; independent equivalence; RS challengers.

## RS — Research & Findings

**Purpose:** Coordinate seven research functions using registered studies, shared evidence and independently assessed findings.

**Exclusions:** Seven always-on AI agents, automatic scientific validity, promoted Official changes, duplicate authoritative facts.

**Authority:** RS owns only its registered record types; other cabinets link canonical record/revision IDs, never copied masters. Domain steward role assigned by owner; no new staffing implied.

### study_registry

Folder: `RS/study_registry/{record_type}/{record_id}/`

Record types: `question`, `hypothesis`, `protocol`, `study_run`.

Additional required fields: study_id, department_responsibilities, question, competing_explanations, method_version, input_revision_ids, registration_at, planned_tests, budget.

Relationships and constraints: All cabinets through immutable references; EV rights/execution constraints.

### results_and_validation

Folder: `RS/results_and_validation/{record_type}/{record_id}/`

Record types: `finding`, `null_result`, `contradiction`, `validation`, `reproduction`.

Additional required fields: finding_id, study_run_id, result_type, effect_size nullable, uncertainty, limitations, claim_status; validator_id, independence_basis, execution_hash.

Relationships and constraints: EV evidence; AN predictive implications; no method same-run repeat labeled independent validation.

### knowledge_and_coordination

Folder: `RS/knowledge_and_coordination/{record_type}/{record_id}/`

Record types: `knowledge_claim`, `followup`, `research_queue`, `resource_reservation`, `publication`.

Additional required fields: claim_id, evidence_ids, competing_claim_ids, status, supersedes; priority, compute_budget, retry_limit; publication_revision, integration_status.

Relationships and constraints: Seven responsibilities are labels and queues sharing tools; essential facts cannot wait on research.

**Acquisition and validation cadence:** Bounded scheduled/conditional jobs only when authorized; human-directed protocol registration and publication review.

**History:** Retain failed, negative, contradicted and unresolved findings searchable; permanent versioned knowledge with provenance.

**Permissions:** Source-specific retention and derivative/publication rights enforced; permission failure blocks affected study only.

**Storage:** Shared relational registry/claim graph plus versioned reports; bounded queue and content hashes.

**Growth estimate:** 0.02–0.3 GB / 0.1–1.5 GB / 0.3–4 GB excluding separately budgeted raw data. Planning estimate, not measured. Incremental metadata/structured facts for 1/5/10 additional years, all FBS programs; excluding existing imported history, replicated backups, unrestricted raw documents and video. Broad uncertainty; benchmark before capacity commitment.

**Consumers:** Research Center; departments; team synthesis; AN candidate studies.

## EV — Sources, Evidence, Rights & Operations

**Purpose:** Own source register, permission decisions, evidence lineage, validation and operational/recovery governance.

**Exclusions:** Football fact masters, credentials in records, blanket public-web permissions, claims that backups are proven without restoration.

**Authority:** EV owns only its registered record types; other cabinets link canonical record/revision IDs, never copied masters. Domain steward role assigned by owner; no new staffing implied.

### sources_and_permissions

Folder: `EV/sources_and_permissions/{record_type}/{record_id}/`

Record types: `source`, `rights_record`, `authorization`, `quota_policy`.

Additional required fields: source_id, canonical_URL, provider, access_method, fields, coverage, update_pattern, license_version, permission_status, acquisition/retention/republishing_rules, quota, checked_at.

Relationships and constraints: All other records reference source_id/rights_record_id; credentials only external secret references.

### evidence_and_quality

Folder: `EV/evidence_and_quality/{record_type}/{record_id}/`

Record types: `evidence_object`, `provenance_edge`, `verification`, `conflict`, `publication_policy`.

Additional required fields: evidence_id, source_record_key, fetched_at, content_hash, storage_locator_if_permitted, retention_deadline, validator; subject_revision_id, decision.

Relationships and constraints: Evidence facts distinct from interpretation; rights and quality statuses separate.

### operations_and_recovery

Folder: `EV/operations_and_recovery/{record_type}/{record_id}/`

Record types: `run_receipt`, `budget_reservation`, `backup_manifest`, `restore_test`, `incident`, `access_decision`.

Additional required fields: run_id, code_revision, environment, commands, duration, cpu, peak_memory, cost, exit_status; checksums, recovery_point, restore_duration, permissions.

Relationships and constraints: GE essential priority; RS resource isolation; all cabinets export through coherent snapshot manifests.

**Acquisition and validation cadence:** Permission check before acquisition/use; quota checks every job; rights review on change/expiry; bounded backup/restore drills only as approved.

**History:** Append audit decisions with bitemporal effective/recorded times; secret-free logs; tombstone restricted payloads while preserving lawful audit hashes.

**Permissions:** Unknown permissions fail closed for acquisition/retention/publication; legal approval not inferred from metadata or robots alone.

**Storage:** Shared governance tables and content-addressed permitted objects; immutable manifests; short-lived verbose logs not permanent knowledge.

**Growth estimate:** 0.05–0.5 GB / 0.3–2.5 GB / 0.7–6 GB with bounded operational retention; raw evidence size separately inventoried. Planning estimate, not measured. Incremental metadata/structured facts for 1/5/10 additional years, all FBS programs; excluding existing imported history, replicated backups, unrestricted raw documents and video. Broad uncertainty; benchmark before capacity commitment.

**Consumers:** All cabinets; intake validators; publication; quotas; backup; independent audit.

## Lifecycle examples and acceptance checks

A new source record enters EV with acquisition permission established before intake. Its subject is resolved to ID; ambiguous identity stays in a match-review queue. The reported fact is stored under its owning record type with an immutable observation. Validation may accept a new fact revision, preserve a provisional result or open a conflict. A published view selects only permitted revisions meeting its verification policy. New observations never silently rewrite archived forecasts or historical source availability.

A recruiting-to-NFL study starts with RE as-of evaluations and PL enrollment/participation spells, joins through ID to draft and undrafted records in PR, and uses CO overlap only as documented exposure. The RS protocol defines comparison groups, windows, right-censoring, unmatched identities and attribution sensitivity. RS preserves null or contradictory findings. AN may archive a challenger forecast using approved inputs; research success does not promote it to Official.

A tactical observation starts from a ME source whose EV permission allows the intended use. SC records a concept label, evidence locator, camera/visibility limits and independent labeling disagreement. ST facts may provide statistical context. No media catalog entry by itself authorizes download, CV processing or a claim of automated scouting. Historical innovation claims link SC concepts, HI competing histories, CO sourced relationships and SE dated rules rather than inventing one definitive origin.

A restore exports a coherent manifest of canonical records, crosswalks, revision edges, source rights, method/rule versions, forecast hashes and publication state. The test checks foreign keys, uniqueness, orphaned references, content hashes, redacted/deleted-payload policy, as-of queries and expected analytical outputs. A file copying successfully is not a recovery pass.

Directory-level acceptance requires exactly fifteen unique codes; each record type has one owning cabinet; all references resolve or are explicitly unresolved; person roles share one ID; season/rule/appointment intervals are preserved; permissions precede action; derived records specify input revisions; conflicting, negative and unknown findings remain queryable; and production facts remain independent of optional research. These are proposed acceptance criteria, not completed operational demonstrations.


---

# Master Knowledge Catalog Specification

Status: nonproduction architecture and filing contract. This specification preserves the complete college-football institution vision and the existing 104 requirements. It is not evidence that every target schema, source, identity link, or research capability has been implemented. The accompanying local Catalog proof must identify its implemented subset separately.

## 1. What the Catalog Is

The catalog is the institution's authoritative directory of record identities, immutable versions, relationships, evidence, permitted actions and current publication pointers. A record is filed once under one primary logical cabinet/drawer; every other route is an indexed reference or a generated view.

The proposed fifteen cabinets are **logical organizing responsibilities, not fifteen databases, services, autonomous agents or public pages**. A small transactional catalog plus content-addressed objects is the starting storage arrangement. Existing JSON/Parquet, study results, forecasts and media references can be registered without copying them into new silos.

A cabinet controls neither trust nor access. A public statistic and a restricted raw statistic can share a subject while having different allowed actions. A finding in the Research cabinet is not scientifically confirmed because it was filed successfully. One authoritative directory does not mean one unquestionable truth about a disputed football claim.

## 2. Fifteen Logical Cabinets and Drawers

Drawer identifiers below are controlled logical vocabulary. They are not filesystem paths and do not imply new application navigation.

| Code | Cabinet | Initial Drawers / Record Kinds | Canonical Filing Boundary |
|---|---|---|---|
| ID | Identities and Organizations | organizations, canonical_people, provider_identities, aliases, identity_cases, relationship_resolution | One canonical school/person/organization identity; preserve dated provider keys and reversible manual decisions. Coaching roles, roster membership and careers link here. |
| SE | Seasons and Competitions | football_seasons, conference_membership, competition_rules, calendars, method_configuration, approved_priors | Football season differs from calendar year. Historical membership/rules/configuration remain versioned, including overlapping active/historical seasons. |
| GE | Games and Events | game_identity, schedule_revisions, event_observations, accepted_result_revisions, standings_inputs | Stable game/event identities and sourced observations. Finals, postponements and kickoff/site changes are independent facts rather than regenerated forecasts. |
| ST | Statistics and Performance | team_game, player_game, team_season, player_season, positional_measures, adjusted_measures, data_quality | Measurement definitions, units, populations, missingness and methods accompany values. Player stats belong here; a career profile links to them instead of duplicating them. |
| RA | Rankings and Honors | poll_releases, official_selections, ranking_history, honors_awards, release_corrections | Whole AP/Coaches/CFP releases and official fields, dated by actual release where known. A model's forecasted field belongs in AN, never RA. |
| PL | Player Careers and Rosters | enrollment_episodes, roster_episodes, eligibility_assertions, role_utilization, career_timelines, departure_assertions | Chronological player/school/role episodes. Recruiting/transfer transactions remain in RE; NFL outcome records remain in PR; a PL timeline indexes both. |
| RE | Recruiting and Transfer Transactions | prospect_evaluations, commitments, signings, enrollment_reconciliation, portal_entries, withdrawals, transfer_destinations | Ratings retain provider/vintage; commitments are not enrollment. Portal movement and documented departure reasons must not be inferred from destination or playing time. |
| CO | Coaches and Staff | staff_assignments, employment_history, coaching_relationships, philosophies, staff_continuity, attribution_assertions | Canonical person in ID; dated role/school/staff evidence here. Shared employment does not automatically prove mentorship or development credit. |
| PR | Professional Outcomes | draft_events, undrafted_entry, roster_participation, position_outcomes, starts_snaps, honors_longevity, observation_cutoffs | Professional evidence supports college-program evaluation. Include undrafted and no-observed-NFL categories without turning the app into a general NFL service. |
| HI | Football History and Evolution | rule_chronology, innovations, system_evolution, historical_program_context, historical_bibliography | Original cited historical synthesis and dated events. Historical records do not become valid contemporary forecasts merely through import. |
| SC | Schemes, Tactics and Technique | concept_definitions, formations, personnel_roles, tactical_interactions, position_technique, scheme_assertions | A cited football concept differs from a claim that a team currently runs it. Statistical style proxies and expert/film-supported observations keep distinct evidence levels. |
| ME | Film, Media and Education Resources | footage_references, coaching_presentations, clinics, resource_metadata, authorized_annotations, availability_checks | Link/metadata/annotation catalog first. A publicly watchable clip does not authorize download, transcript storage, processing, training or redistribution. |
| AN | Models, Forecasts and Accountability | model_versions, frozen_inputs, prediction_issues, scenarios, simulation_runs, calibration_evaluations, paired_comparisons, promotion_decisions | Authentic forecasts and their exact inputs/seeds/configuration remain immutable. Official, Standard and Momentum share accepted official participants while their numbers may differ. |
| RS | Research and Findings | research_questions, protocols, registrations, dataset_manifests, executions, findings, null_results, contradictions, independent_reviews, follow_ups | All seven departments share this registry and evidence infrastructure. Failed/inconclusive findings are retained, not hidden by positive-only publication. |
| EV | Sources, Evidence, Rights and Governance | source_directory, evidence_receipts, rights_policies, validation_receipts, control_events, methodology_governance, operational_records, retention_deletions | Source families, permitted actions, reviewer/authority, schema changes and operational evidence. Scheduled/start/source/public clocks, job outcomes and backup/deletion receipts live in operational_records. |

Cabinet additions or drawer renames are schema/governance changes, not reasons to rekey every record. A record can have department/topic tags and many subject relationships while retaining one primary filing location. This eliminates duplicate player files under recruiting, scheme, school and NFL pages.

## 3. Identity, Version and Location Contract

| Concept | Contract |
|---|---|
| record_id | Stable logical identifier, for example cfa:person:<opaque-id> or cfa:record:<opaque-id>. It is never a filename, team name, mutable title, cabinet code, rank or current URL. |
| version_id | Immutable identifier for one recorded assertion/payload/metadata version. A later correction creates a new version; existing references can still resolve the old version subject to rights. |
| content_sha256 | Integrity identifier over exact stored bytes, plus byte length and media type. It is not a player identity, a source-independence decision, or a permission grant. |
| primary_cabinet / drawer | A controlled browse location and filing owner. Moving these references changes index metadata, not the stable entity ID or old citations. |
| current pointer | An explicit, transactional choice of a version for a named purpose: latest accepted result, public current view, latest protocol, or archived issued forecast. There is no universal latest pointer that can silently resolve every disagreement. |
| logical locator | Opaque storage reference such as object://derived-public/sha256/<hash>. It resolves through configured adapters and rights checks. Consumers never embed local scratch paths, provider bucket names or public page filenames. |
| alias/provider mapping | A dated, evidenced connection between source namespace/key and an internal entity. Same spelling is not sufficient. One provider's numeric ID is not automatically another provider's namespace. |

A typed ID prefix may assist validation, but its type does not encode cabinet location. A cabinet index can change without invalidating a source citation, bookmarked record or historical dataset manifest.

Identity cases preserve candidate entities, evidence, collision reasons, reviewer, decision time, mapping revision and reversal history. An unresolved source row can be retained with an unresolved reference; it must not force creation of a false canonical person. A merge does not erase original IDs: it adds a reviewed redirect/mapping decision. A later split or reversal creates new mapping versions and invalidates only affected joins/materializations.

## 4. Universal Record Envelope — Target Contract

Not every record needs a game, player or model field. Every field below has a defined absence rule; missing values must not be replaced by guessed dates, zeroes, empty identities or fabricated permission.

| Field / Type | Required Meaning |
|---|---|
| record_id: string | Stable directory identity; immutable and never reused after deletion. |
| version_id: string | Exact version cited by dependent records. |
| record_kind: controlled string | Identity, observation, accepted fact, measurement, assertion, research finding, forecast issue, media reference, policy, operational receipt, etc. Kind is independent of cabinet. |
| schema_id / schema_version: strings | Exact payload contract and version. Unknown schema is quarantined from accepted/public views rather than optimistically interpreted. |
| primary_cabinet / drawer: controlled strings | One primary filing location. Additional topic/department indexes reference it. |
| title / summary: strings | Search/display descriptions, not canonical identity keys or authoritative payloads. Unlicensed copied text is not permitted by calling it a summary. |
| payload_locator / content_sha256 / byte_length / media_type | Exact stored bytes and adapter-neutral location. Link-only records can have no locally retained external payload and must say so. |
| entity_refs: typed reference list | Canonical schools, people, conferences and organizations; unresolved identities have explicit cases rather than false foreign keys. |
| season_refs / competition_refs | Football seasons/competitions independent of calendar date. Multiple seasons may apply to a historical study. |
| valid_time: interval / unknown | When the fact or relationship applies in football. Includes basis/precision; end is exclusive. |
| first_known_at: timestamp / bounded interval / unknown | When this institution first had supporting evidence, not when the historical event happened. Imported older receipts need actual custody evidence before first knowledge can predate import. |
| observed_at / retrieved_at | When a source observation was made or bytes obtained, with clock and evidence provenance. These may differ and do not establish actual final-whistle/release time. |
| recorded_at / commit_sequence | Server-assigned catalog commit clock and monotonic tie-breaker. Clients cannot backdate the transaction clock. |
| source_published_at / actual_event_time | Source publication and actual event/release time, each with evidence/precision or explicit unknown. Do not derive them from retrieval time or an expected schedule. |
| source_refs / evidence_refs | Exact source descriptor, evidence version, provenance family and custody. Two syndicated copies may share one upstream source family. |
| method_ref / model_ref / input_version_refs | Exact transformation/method/model and immutable dependency versions when produced analytically. No “latest” dependency in an authentic forecast or registered execution. |
| assertion_status / confidence | Observation, provisional, verified, corrected, disputed, descriptive, exploratory, independently confirmed, unknown, etc., defined by kind. Confidence is not an invented probability. |
| rights_policy_refs | Exact policies/grants governing link, access, cache, retention, transformation, display and redistribution. Unknown permission is not allow. |
| validation_receipt_refs | Reusable version-specific validation evidence and its dependency fingerprint. Does not create eternal scientific validity or a media license. |
| control_event_refs | Acceptance, current-pointer choice, supersession, dispute, quarantine, rights hold, retraction, tombstone, deletion or mapping reversal events. |
| created_by / review_refs | Responsible process/person, implementation revision, reviewer and evidence. “AI generated” is not source authority or independent confirmation. |
| tags / responsibility_refs | Controlled searchable topics and the seven department responsibilities. These are indexes, not duplicate data stores. |
| provenance_mode | Actual retained record, imported historical evidence, controlled fixture, retrospective replay, or prospective issued record. These categories must remain distinguishable. |

For numeric payloads use explicit units, definition versions, population/denominator, coverage and null reason. Missing snap counts are not zero snaps. “No NFL record observed by cutoff” is not a claim that a player never reached professional football.

## 5. Time Semantics and As-of Retrieval

There are two essential time axes: **valid time** in football and **knowledge/transaction time** in the institution. Additional clocks document the source-to-reader path. They are not interchangeable.

Example: a result applied to a December 5 game is first observed on December 6, imported into a new catalog on December 7, and corrected on December 8. Its event/valid date does not make either observation available to a December 5 pregame model. A correction can apply to the same game while becoming known later. The original issued forecast does not change.

A time-aware query must specify:

- valid_at or a football interval/season;
- known_as_of / knowledge cutoff;
- purpose (historical description, current accepted view, public display, pregame feature generation, authentic forecast evaluation);
- exact policy/model/identity-mapping version where reproducibility requires it.

The query admits only versions whose supported first knowledge is no later than the cutoff, whose valid interval applies, and whose policy permits the action. It must not choose a later correction because its valid date is earlier. Null/uncertain first knowledge cannot silently pass a strict pregame cutoff.

For imported authentic forecast archives, preserve original issue/source/kickoff timestamps and proof of first observation. recorded_at is the new import time. A documented original receipt can establish earlier institutional knowledge; an unsupported date in a newly downloaded table cannot. Retrospective reconstruction remains labeled replay.

Knowledge intervals can be indexed with known_from/known_until for efficient queries, but the underlying acceptance/supersession/control events are append-only. Closing an interval in a materialized index is not permission to rewrite the historical assertion. Equal timestamp ordering uses commit_sequence; it does not invent source chronology for conflicting simultaneous evidence.

Actual-event timing records retain: actual event/release time or interval; source first-availability interval; detection; validation; commit/publication attempt; independently observed public availability; clock sources and uncertainty. Unknown actual event time remains in coverage/missingness accounting. Detection-to-public is never relabeled actual-event-to-public or used to certify the permanent 95%/five-minute objective.

## 6. What “Validate Once” Actually Means

A successfully validated immutable version should not trigger the complete historical analysis, browser suite, identity review or source acquisition every time it is retrieved. Store the validation receipt and reuse it while its exact premises remain valid.

Validation receipt fingerprint:

    record version + content hash + schema version + validator revision
    + relevant rules/method version + identity mapping revision
    + rights-policy revision + intended action

Revalidation is targeted when a premise changes: corrected bytes/version, new schema, revised identity mapping, source dispute, policy expiry/withdrawal, a newly discovered validation defect or a changed analytical method. Reverse dependency indexes identify affected records. An unrelated research failure must not invalidate accepted scores.

Different checks have different lifetimes:

| Check | Reuse Boundary |
|---|---|
| Structural/semantic validation of immutable content | Cache by exact version and dependency fingerprint. |
| Download/read integrity | Verify returned bytes against the referenced hash; this is cheap integrity checking, not a full scientific rerun. |
| Rights/access decision | Evaluate for the present action/audience/time; reuse only until its stated expiry or invalidating policy event. |
| Currentness/freshness | Compare observation/event/public clocks and expected release behavior; an old valid record can be stale. |
| Research reproducibility | Preserve method/input/run hashes and reproduce on an explicit audit or changed dependency, not on every fan page read. |
| Scientific confirmation | Requires appropriate independent evidence/design; filing or identical rerunning is not independent confirmation. |

Thus “validate once” means **reuse a scoped, versioned receipt**, not “trust a claim forever” and not “revalidate every record forever.”

## 7. Master Indexes and Query Contract

Maintain indexed references to one authoritative record/version store:

| Index | Typical Retrieval |
|---|---|
| Identity/provider/alias | Resolve a school or person without name-only joins. |
| Cabinet/drawer/kind | Browse the institutional directory independent of public page layout. |
| Season/competition/game | Retrieve a January bowl under its football season; isolate historical rule versions. |
| Person/school/coach/position | Assemble one career or program view across RE/PL/ST/PR/CO. |
| Valid time and first-known time | Reconstruct what was known before kickoff and what later corrected it. |
| Source/family/rights/action | Find all dependencies affected by a source restriction or upstream correction. |
| Study/protocol/method/model/input snapshot | Reproduce a result and preserve the original forecast population. |
| Claim/edge/evidence/verdict | Retrieve support, refutation, contradiction, null result and supersession together. |
| Publication/outbox/status | Verify what is actually available, detect terminal stale work and retry only recoverable jobs. |
| Full text/topics | Search allowed titles/original summaries/metadata, without indexing restricted source corpora as public text. |

Catalog.query returns record/version references, evidence level, relevant time/rights scope, coverage and continuation cursor. A view for a school is an indexed result, not a second school database. Search indexes carry catalog revision and policy revision; stale restricted search snippets are invalidated on rights/tombstone events.

## 8. Atomic Filing and Publication

Catalog.put is idempotent by a caller-supplied operation key bound to exact bytes and metadata. A reused key with different content is a conflict, not an overwrite.

1. Stage a candidate blob in the appropriate private/public storage class; compute byte length/hash and complete its write before exposure.
2. Validate the envelope, typed references, source/action policy and payload schema. Quarantined material is retained only if retention is permitted.
3. In one catalog transaction insert the immutable version, provenance/relationship references, validation receipt, accepted/current-pointer decision and outbox event.
4. Publish immutable read objects and then advance the named public manifest with compare-and-swap. Every generation lists exact record versions and hashes; no partial ranking or mixed model-input generation is current.
5. Verify actual reader bytes independently. Outbox completion is distinct from “job exited successfully.” A stale/duplicate batch receives a terminal outcome so it is not dispatched repeatedly.

A crash before catalog commit can leave an unreferenced staged object; it must never make that object public. A crash after commit leaves a retryable outbox entry. Object-store existence and a database transaction are not one cross-system atomic operation; the protocol and fault tests must prove the chosen boundary. Garbage collection may remove only unreferenced permitted objects after the specified recovery window.

The authoritative catalog must never contain a pointer to incomplete bytes. A generation that depends on facts revision 14 must not silently mix model outputs based on revisions 13 and 14. Essentials can advance while analytics/research remain visibly Update Pending.

## 9. Rights, Currency, Deletion and Recovery

Rights are action-specific and bitemporal: who granted what, over which data/resource/version, for what audience/purpose, with retention/expiry/redistribution constraints, evidence and review date. A policy's decision is not inferred from a cabinet or an accessible URL.

Content deduplication saves bytes without merging sources, independence, identity or rights. Identical source bytes can have multiple distinct custody and permission records; the most permissive grant must not automatically apply to every copy or derivative. Private raw and public derived storage are separate access classes even when hashes happen to match.

Currency uses explicit states and timestamps: current, update pending, stale, unavailable, disputed, superseded, retracted, rights hold and tombstoned. A record can be historically valid but no longer current or displayable.

A tombstone is a durable catalog/control event preserving the logical ID and a policy-filtered explanation. It is not a broken link or a silent replacement. Mandatory payload deletion, retention expiry or privacy restriction may require removal of bytes and prohibited derivatives; permanent knowledge does not authorize permanent retention of everything. Retain only permitted minimal metadata. Even a content hash can be identifying in some contexts and is not automatically safe to retain.

Reverse dependency traversal identifies affected indexes, public bundles, derived outputs, caches and backup copies. Recompute or withhold affected views under their own policy; do not rewrite an authentic issued forecast's numbers to pretend it used different inputs. If law/rights require withholding an archive, preserve its truthful existence/status where permitted and disclose the limitation rather than fabricating immutability.

Backups restore both data and the latest rights/tombstone/control journal. Replaying an old snapshot must not resurrect deleted/restricted material. Recovered bytes remain private until current policy, references, checksums and outbox consistency pass. Cross-account/device recovery and key custody are separate operational acceptance requirements, not demonstrated by this catalog specification.

## 10. Logical Directory Record Example

This example is a controlled synthetic result assertion, not a real game result or a grant to acquire a source.

    {
      "record_id": "cfa:record:example-result",
      "version_id": "cfa:version:example-result-v2",
      "record_kind": "accepted_game_result",
      "schema_id": "cfa/game-result",
      "schema_version": "1",
      "primary_cabinet": "GE",
      "drawer": "accepted_result_revisions",
      "title": "Synthetic Result — Corrected",
      "summary": "Fixture-only authoritative correction with preserved lineage.",
      "entity_refs": ["cfa:school:example-a", "cfa:school:example-b"],
      "season_refs": ["cfa:season:example-2026"],
      "competition_refs": ["cfa:competition:example"],
      "valid_time": {"from": "2026-12-05T22:00:00Z", "until": null, "basis": "fixture_game"},
      "first_known_at": "2026-12-06T01:00:00Z",
      "observed_at": "2026-12-06T01:00:00Z",
      "recorded_at": "2026-12-07T12:00:00Z",
      "commit_sequence": 42,
      "retrieved_at": "2026-12-06T01:00:00Z",
      "source_published_at": {"at": null, "reason": "fixture_has_no_real_publication"},
      "actual_event_time": {"at": null, "reason": "not_independently_observed"},
      "payload_locator": "object://derived-public/sha256/<actual-computed-hash>",
      "content_sha256": "<actual-computed-hash>",
      "byte_length": null,
      "media_type": "application/json",
      "source_refs": ["cfa:source:synthetic-authority"],
      "evidence_refs": ["cfa:version:fixture-receipt-v1"],
      "rights_policy_refs": ["cfa:version:fixture-policy-v1"],
      "validation_receipt_refs": ["cfa:version:fixture-validation-v2"],
      "assertion_status": "corrected",
      "confidence": {"kind": "not_scored", "reason": "deterministic_fixture_validation"},
      "method_ref": null,
      "model_ref": null,
      "input_version_refs": [],
      "dependency_absence_reason": "source_assertion_not_analytical_output",
      "control_event_refs": ["cfa:version:fixture-correction-decision-v2"],
      "created_by": {"process": "fixture-generator", "implementation_revision": "example-only"},
      "review_refs": [],
      "tags": ["fixture", "essential-facts"],
      "responsibility_refs": [],
      "provenance_mode": "controlled_fixture"
    }

The placeholder hash and null byte_length illustrate a non-executable field contract; no byte_length claim is made without actual bytes. An executable stored-object record must supply its measured nonnegative byte count. Null method/model and empty input references are justified because this is a source assertion rather than an analytical output. The placeholder hash illustrates the field contract; only actual computed hashes belong in executable evidence. A separate corrected_from relationship links v2 to v1. The original v1 is not overwritten. Consumers resolve the logical ID through Catalog.resolve, specifying current accepted view or an exact historical version and action/purpose.

## 11. Resolver and Retrieval Contract

Catalog.resolve(record_id, version_id?, purpose, known_as_of?, valid_at?) returns a policy-filtered descriptor: exact version/hash/schema, status, permitted logical artifact, lineage/evidence links, and explicit unknown/unavailable reasons. It does not return an unrestricted server path or silently fetch a source.

Catalog.retrieve resolves all required dependencies into a bounded bundle and records the version/policy/catalog revision used. For a game preview, it may include accepted facts, canonical identities, exact available model outputs and stale analytics labels. For research, it additionally returns method/input/evidence/contradiction references allowed to that requester. For restricted film it can return an authorized link and a processing-denied reason without video bytes.

Resolvers isolate UI route changes, storage moves and provider replacement. Public app pages can move while logical citations remain stable. Page paths, local filenames, cloud bucket details and vendor IDs belong in adapters, never in the institution's canonical relationship keys.

## 12. Implementation and Acceptance Boundaries

The local Catalog proof may use a smaller envelope and SQLite plus content-hash objects/outbox. Its actual tests and receipts determine what was demonstrated. This specification is not a claim that all typed sports schemas, bitemporal queries, rights propagation, distributed commits, manual merges or deletion/backups are finished.

Before broader integration, demonstrate: ID/alias collision and reversal; strict as-of exclusion of future knowledge; atomic version/edge/outbox writes; duplicate operation-key behavior; source-policy expiry; tombstone propagation; hash integrity; unresolved references; logical relocation without changed citations; and no resurrection after restore. Preserve existing analytical methods, immutable forecasts and every current product capability. A catalog is a foundation for the institution, not proof of autonomous research or production readiness.


---

# Universal Filing Standards

Status: proposed master knowledge architecture. These standards define the complete filing contract; the bounded local proof implements a documented subset. They authorize no acquisition, production migration, paid service or permanent automation.

Read with [Master Catalog Specification](#master-knowledge-catalog-specification) and [Knowledge Relationship Map](#knowledge-relationship-map).

## 1. Filing Invariants

1. Assign one stable logical record ID and one primary cabinet/drawer. Use typed facets and relationships to expose it elsewhere. A player's recruiting, roster, professional and research records remain distinct records joined to the same canonical person; they are not duplicate player databases.
2. Record kind defines the contract. Cabinet defines browse ownership. Neither cabinet nor page route determines access rights, storage engine, validation status or scientific truth.
3. Preserve exact immutable versions, hashes and pinned dependencies. A mutable current pointer is an explicitly governed projection, not permission to overwrite a previously issued forecast, source observation or finding.
4. Preserve competing claims. Accepted facts are policy-selected, evidence-supported views; disputed and contrary assertions remain discoverable when retention and access rights permit.
5. File source evidence and its permissions before treating information as reusable institutional knowledge. Public visibility alone grants no automated acquisition, retention, analysis or republication rights.
6. Store missing values with a reason. Unknown score, identity, motive, snap count, timestamp or source permission is never a zero, fabricated value or implicit approval.
7. Resolve citations through logical IDs. Physical paths, application routes and provider-specific keys are replaceable adapter details.
8. Permanent knowledge means durable, governed continuity. It does not override retention limits, legitimate deletion duties, safety restrictions or revoked permissions.

## 2. Intake and Commit Procedure

| Step | Required operation | Rejection or quarantine condition |
|---|---|---|
| Register | Assign content-bound operation key, intake mode and responsible software/person | Same operation key with different content; unlabeled synthetic evidence |
| Classify | Select schema/kind, primary cabinet/drawer and typed facets | Unsupported schema; cabinet used as substitute for schema |
| Identify | Link namespace-qualified provider IDs to canonical entities, with season context where relevant | Ambiguous name-only match; unknown team treated as verified |
| Authorize | Evaluate evidence-backed grants for requested store/read/analyze/publish action, scope, audience and expiry | Missing grant, incompatible derivative use, expired/revoked permission |
| Capture | Preserve permitted source bytes or link-only metadata; exact provenance and acquisition method | Restricted footage copied; raw text retained beyond grant |
| Timestamp | Distinguish event, source-publication, availability, observation, institution-known and catalog-commit clocks | Unsupported backdating; future or malformed clock; omitted uncertainty |
| Validate | Run versioned structural and domain rules against exact payload and dependencies | Invalid score, unresolved identity, incomplete official ranking batch |
| Hash | Canonicalize according to named serialization, compute SHA-256 and byte count | Hash mismatch; ambiguous serialization; truncated object |
| Link | Pin evidence, identity decisions, season rules, methods and inputs to exact versions | Dangling required dependency; cyclic derivation; mutable “latest” input |
| Commit | Atomically write catalog version, facets, relationships, current-pointer decision and outbox work | Failed compare-and-swap; incomplete transaction; stale batch |
| Read back | Resolve and independently read committed bytes/manifest, verify hashes and policy | Workflow success without available content; mixed generation |
| Maintain | Record review deadlines, correction events, invalidations and retention outcomes | Silent overwrite; stale value presented as current certainty |

An invalid optional research item need not block an unrelated valid game result. Atomic units follow domain integrity: all entries in an official ranking release, or all artifacts in a declared prediction generation, must remain complete and consistent. Separate permitted units can commit independently. Publication must not depend on the success of film research, historical processing or unrelated browser tests.

## 3. Minimum Record Envelope

The authoritative field definitions are in the master specification. Each record must identify its logical ID, immutable version, schema/kind, primary filing location, exact payload or link-only reason, content hash/length where bytes are retained, entity/season references, provenance mode, evidence, applicable rights, validation receipt and exact dependencies. Institution-known/recorded times are assigned or supported by audited evidence, not accepted as arbitrary client assertions.

Typed payloads add units, definitions, coverage, population, comparison baseline and missingness. A probability requires its model/version and issue time; a roster entry requires season and enrollment/eligibility meaning; a departure assertion requires evidence and its stated uncertainty. A scheme hypothesis must not share the same status as a verified official result.

The current proof's smaller contract uses server-assigned `known_at`, `valid_from`, `event_at`, `observed_at`, typed versions, facets and pinned dependency edges. Richer valid-until intervals, full lifecycle states and all sports-domain payload schemas remain target requirements, not demonstrated features.

## 4. Storage and Naming

Illustrative physical layout, resolved from configuration:

```text
catalog.sqlite
objects/private/sha256/ab/<content-hash>
objects/public-derived/sha256/ab/<content-hash>
publication/<generation-id>/manifest.json
```

These are examples of adapter-owned locations, not canonical identifiers or required permanent paths. The same catalog contract may locate a SQLite blob instead of an object file. Migration must preserve record/version IDs, payload bytes or declared transformation, hashes, evidence, policy and dependency meaning. Callers request `cfa:record:<opaque-id>` or an exact version; they never construct filenames from team names or hardcode research page paths.

Use opaque immutable identifiers. Human labels, slugs, cabinet assignments, school names and conference membership may change without changing identity. Distinguish a provider's person ID from the institution's canonical person ID. Content-addressed storage deduplicates bytes only; it does not deduplicate claims, ownership, grants or independent sources.

Stage objects before exposing catalog pointers. A failed precommit can leave an inaccessible orphan for bounded garbage collection. After a catalog commit, an outbox retry can finish publication. Readers must never encounter a current pointer whose required bytes are unavailable. SQLite atomicity does not imply a distributed transaction with external storage.

## 5. Filing Examples

All examples below are illustrative record patterns, not new football observations.

| Record | Primary filing | Required links and safeguards |
|---|---|---|
| Corrected final score | GE / accepted results | Canonical game and teams; new immutable version; prior observation, correction authority, separate source and event clocks; conflict/stale checks |
| Official ranking release | RA / official releases | Season/competition, release identity, full ordered field, source version; atomic complete publication; never substitute predicted field |
| Player transfer | RE / transactions | Canonical person, source/destination organizations, observed transaction stages and evidence; roster state in PL remains separately reconciled |
| Unknown transfer reason | RE / departure assertions | Explicit unknown; destination/playing time must not manufacture motivation |
| Coaching assignment | CO / assignments | Canonical person/team, role, valid interval, source; employment overlap alone does not prove mentorship or development credit |
| Historical rule change | HI / rules evolution | Competition/season rules in SE, source, effective date and publication date distinguished |
| Scheme concept and team usage | SC / concepts; separate SC / usage claims | Definition distinct from dated, evidenced team application; clips/tendencies support a claim rather than establish certainty |
| Forecast issue | AN / immutable forecasts | Exact model, configuration, random seed, simulation parameters, facts snapshot and issue time; no later correction of its original inputs |
| Null or contradictory finding | RS / findings | Registered question, protocol, sample, code/input versions, limitations, contrary finding edge and reviewer outcome |
| Coaching presentation link | ME / education references | Source and provenance; metadata/link permission; download/process/redistribute grants remain separate and may be denied |
| Missed job or recovery event | EV / operational records | Execution ID, code revision, intended/actual schedule, clocks, failure and recovery evidence; not a football fact |

A generated team profile can draw from ID, GE, ST, PL, RE, CO, PR, SC and RS. It owns no second copy of those source records. It records its own generation manifest and exact cited versions when reproducibility requires a frozen profile.

## 6. Identity Review and Correction

Automated identity matching may propose candidates with reasons; it must not silently merge ambiguous people. Cases retain provider namespace/key, candidate identities, supporting and contradictory evidence, reviewer, decision time and confidence semantics. Unknown identities remain unresolved rather than becoming a fabricated canonical match.

A merge records a reversible resolution decision, surviving aliases and all affected references. A split can restore independent identity histories without destroying the original decision audit. Human approval requirements belong to the resolution policy and risk category; routine deterministic mappings need not require owner review. Do not expose personal information beyond appropriate publicly documented athletic information.

A source correction appends an observation/assertion version, then explicitly accepts, rejects or disputes its effect on a current view. Older source publication cannot overwrite newer authoritative information merely because it was observed later. Normalize time zones to instants and preserve original timestamp evidence. Later authoritative corrections require an explicit correction relationship and applicable policy.

## 7. Validation, Currency and Scientific Confidence

| Situation | Required action |
|---|---|
| Same immutable bytes and same schema/rules/identity/rights dependencies | Reuse matching validation receipt |
| Read or relocation | Verify integrity as appropriate; do not rerun an entire research study |
| Source correction or identity resolution changes | Invalidate affected downstream receipts/views through reverse dependencies |
| Rights expiry, revocation or changed audience | Reevaluate the present requested action, including derived outputs and cached snippets |
| Old but still valid historical fact | Preserve; age alone does not require reacquisition |
| Time-sensitive roster/current status exceeds review deadline | Mark stale/unknown and schedule authorized review; do not relabel old evidence as fresh |
| New methodology or validator defect | Revalidate affected scope under a new receipt; preserve old receipt and authentic issued artifacts |
| Research reproduction or independent challenge | Execute explicit study/audit with recorded inputs and independence, not automatic per-page recomputation |

“Validate once” means reuse evidence for the same exact validation question while its dependencies remain valid. It does not mean permanent acceptance of every scientific conclusion, bypass of current access policy, or omission of integrity checks. Independent validation cannot consist solely of the original process approving its own output.

## 8. Retention, Deletion and Recovery

Retain explicit control events for supersession, dispute, withdrawal, withholding and tombstone decisions. Where lawful and permitted, a tombstone preserves the logical citation and a non-sensitive reason while denying deleted bytes. Do not assume that content hashes or metadata are always exempt from deletion requirements.

A deletion or rights restriction walks reverse dependencies: raw objects, derivatives, indexes, snippets, publication bundles, caches, exports and recoverable backups. Deduplicated shared bytes can be removed only after assessing every applicable reference and grant; another grant does not automatically authorize a restricted copy's use. Backups must replay the latest deletion/policy journal before restored content becomes readable. Cryptographic erasure, external backup custody and physical deletion guarantees require separate implementation evidence.

Authentic forecasts remain authentic historical issues. Corrections can annotate evaluation or withhold restricted content; they must not alter original probabilities to create apparent predictive success. Preserve sufficient permitted methodology and lineage to explain what changed.

## 9. Acceptance and Scope Control

A filing implementation must demonstrate atomic catalog changes, exact readback, wrong-hash rejection, idempotent retry, stale conflict handling, policy-filtered retrieval, reverse-dependency denial, logical relocation and truthful knowledge-cutoff queries. Claims beyond exercised tests remain conditional. A successful local prototype is not production migration approval.

All 104 product requirements remain requirements. Cabinet classification neither removes capabilities nor approves their implementation. Existing working acquisition, validation, prediction and publication systems should be adapted through explicit contracts rather than rebuilt for naming consistency.


---

# Knowledge Relationship Map

Status: target logical relationship contract. The local proof implements a smaller typed dependency graph; diagrammed domain relationships are not all implemented or populated. No new data is acquired for this design.

Read with [Master Catalog Specification](#master-knowledge-catalog-specification) and [Universal Filing Standards](#universal-filing-standards).

## 1. One Directory, Multiple Evidence Claims

The catalog is the authority for record identity, version location, provenance, policy and relationship integrity. It is not a declaration that every filed assertion is true. An accepted game result and a disputed source observation can coexist. Their relationship and the selection policy make the distinction explicit.

```mermaid
flowchart TD
  S[Source version] --> E[Evidence record]
  E --> A[Assertion version]
  E --> B[Competing assertion]
  A --> V[Accepted view]
  B --> V
  P[Acceptance policy] --> V
  R[Rights policy] --> E
  R --> V
```

An accepted view pins the considered assertion versions, policy version and decision time. It preserves contradiction and uncertainty. Source independence is a separate assessment: two publishers repeating one report do not provide two independent confirmations.

## 2. Identity and Career Spine

Canonical people and organizations belong to ID. Domain episodes carry the time-bounded relationship to those identities. A person remains the same across name variants, positions, schools and career stages; an unresolved provider record remains unresolved until adequately matched.

```mermaid
flowchart TD
  P[Canonical person] --> R[Recruiting evaluation RE]
  P --> C[College roster episode PL]
  C --> T[Transfer transaction RE]
  T --> C2[Later roster episode PL]
  P --> N[Professional outcome PR]
  C --> S[Performance record ST]
  C2 --> S2[Later performance ST]
```

```mermaid
flowchart TD
  O[Canonical organization ID] --> M[Season membership SE]
  M --> G[Game participation GE]
  O --> A[Staff assignment CO]
  A --> P[Canonical person ID]
  G --> S[Measured performance ST]
  S --> R[Research finding RS]
```

Recruiting evaluation, commitment, signing, enrollment and actual participation are distinct events. Portal entry is not a completed transfer. An absent NFL record is “not observed in covered sources,” not proof of never reaching the league. Coaching overlap is not mentorship. A final college is not automatically entitled to all development credit.

## 3. Analytical and Research Dependencies

```mermaid
flowchart TD
  F[Frozen football facts] --> I[Input snapshot AN]
  M[Method version AN] --> I
  I --> P[Forecast issue AN]
  P --> E[Accountability evaluation AN]
  O[Later verified outcome GE] --> E
  E --> R[Research finding RS]
```

The Official, Standard and Momentum products may calculate differently, but comparisons must use the same declared canonical official field and compatible facts revision. They may not silently mix season priors, future ranking releases or updated results into an earlier forecast. A model's issued input snapshot remains frozen even if an underlying fact is later corrected.

```mermaid
flowchart TD
  Q[Registered question RS] --> X[Execution RS]
  D[Pinned evidence and inputs] --> X
  X --> F[Finding RS]
  F --> V[Independent validation RS]
  V --> K[Knowledge publication]
  C[Contrary finding RS] --> V
```

The graph supports all seven research responsibilities through common evidence and methods. A schedule or event-triggered deterministic study is not autonomous question discovery. An independent validator must have a recorded independent execution or review basis, not merely a different label on the originating output.

## 4. Typed Edge Contract

Every edge has an immutable identity/version or belongs to an immutable source-record version; it identifies source and target logical IDs and, for reproducible derivation, exact target versions. It records edge type, applicable valid interval, institution-known time, supporting evidence, applicable rights and qualifier/status. Stable-entity reference edges may intentionally identify an entity without pinning a display label; computation and evidence edges must pin exact versions.

| Edge family | Direction and constraints | Meaning and prohibited inference |
|---|---|---|
| `identifies`, `alias_for` | Provider identity/alias → canonical ID; dated namespace and resolution decision | Identity mapping, not name similarity or permission transfer |
| `member_of` | Organization → competition via season membership | Time-bounded membership; current conference cannot rewrite history |
| `participates_in` | Team/person episode → event | Participation definition required; roster listing alone is not a snap |
| `assigned_to`, `coached_at` | Person → organization/role episode | Role and valid interval; not proven development causation |
| `mentored_by` | Person → person with explicit evidence | Documented relationship, not inferred from shared employment |
| `recruited_by`, `committed_to` | Evaluation/transaction → person/organization | Distinct recruiting stage and source vintage |
| `transferred_from`, `transferred_to` | Transaction → roster episode/organization | Completed or provisional status explicit; destination does not explain motive |
| `drafted_by`, `professional_participation` | Draft/roster episode → person and professional organization | Draft selection distinct from employment, starts or career quality |
| `observes`, `asserts_about` | Evidence/assertion → entity/event/concept | Source claim with uncertainty; observation is not accepted truth |
| `supports`, `refutes`, `qualifies` | Evidence/finding → assertion/finding | Nature and scope of relationship stated; correlation is not causation |
| `supersedes`, `corrects` | New version/decision → older version | Explicit lineage; must not form cyclic version succession |
| `derived_from`, `used_input` | Derivative/execution → exact evidence/input versions | Reproducible dependency; no mutable “latest” target |
| `predicted_for`, `evaluated_against` | Forecast → game; evaluation → forecast/outcome versions | Preserve forecast issue cutoff and identical comparison populations |
| `reviewed_by`, `reproduced_by` | Finding → review/execution | Review identity, method and independence are separate evidence |
| `governed_by`, `permits_action` | Record/action → rights/retention policy version | Scope, purpose, audience and expiry; public link is not processing license |
| `withheld_by`, `tombstoned_by` | Record/version → control event | Policy-filtered denial with permitted reason; no silent disappearance |
| `filed_under`, `indexed_by` | Record → cabinet/drawer/facet | Browse/access path only; not duplication, authority or permission |

Cardinality is schema-specific. A game may involve two participating teams under its competition rules; a person may have many roster episodes; a transfer may have unknown destination; a finding may cite many conflicting sources. Do not impose one-to-one relationships merely to simplify the directory.

## 5. Cycles, Conflicts and Referential Integrity

Version succession and computational dependency graphs must be acyclic. Reject self-dependency and transitive derivation cycles. The complete knowledge graph may legitimately contain cycles of references or competing scholarly criticism; a finding refuting another is not itself a computational cycle.

Required dependencies must resolve at commit. Optional unresolved external references retain a reason and cannot satisfy a required fact. Tombstoned or withheld references resolve to policy-filtered status instead of silently becoming broken links. A restricted dependency prevents unauthorized retrieval of the dependent bundle even if its public-looking metadata was previously indexed.

Manual identity merges and splits create resolution events; they do not erase earlier citations. Preserve which identity mapping was used for an authentic research run, while current views can use the corrected mapping. Reverse indexes locate affected findings, aggregates and profiles for targeted review.

## 6. Change Propagation

| Change | Required affected scope | Must not happen automatically |
|---|---|---|
| Official source correction | Result view, downstream current stats, evaluations and dependent research review | Rewrite authentic forecast inputs or probabilities |
| Identity merge/split | Person episodes, joined cohorts, derived metrics and publication references | Silent relabeling without decision lineage |
| Rights expiry/revocation | Action authorization, derivatives, search snippets, bundles, caches and restoration policy | Continue public display because original validation passed |
| Method change | New analyses/versions and explicit comparison of old/new | Retroactively claim incumbent forecasts used the new method |
| Season rules/membership correction | Affected season queries/configurations and reproducible results | Apply current rules to all historical seasons |
| Source outage | Availability/currency status and authorized recovery work | Convert missing evidence into a fabricated fact |
| Unrelated research failure | Failed study/job and its dependent views only | Block essential validated game/ranking publication |

Controls propagate through declared dependencies, not a blanket “revalidate the entire institution” job. Bounded invalidation and outbox work require terminal failure states and independent readback. Concurrent updates use revision checks so a stale worker cannot publish an older generation over a newer one.

## 7. Retrieval Scenarios

| Request | Catalog traversal and returned evidence |
|---|---|
| Favorite-team current profile | Canonical organization → season membership → accepted events, statistics, roster/staff episodes and permitted findings; include currency and contradictory claims |
| Player career as known at a past date | Canonical identity → episodes/transactions/outcomes; filter by institution-known cutoff and relevant valid interval; disclose unresolved matches and coverage |
| Why a forecast differed | Exact issue → input snapshot, model/configuration/seed, canonical official field, issue clocks and later evaluation; never substitute current inputs |
| Recruiting development study | Registration → cohort/evaluation vintages → college participation and professional outcomes → confounders, censoring, findings and reproduction |
| Scheme research | Concept → dated usage claims → statistical evidence and authorized media annotations; distinguish tactical hypothesis from verified recognition |
| Film resource access | Catalog metadata → source provenance → current action grant; link-only metadata can return while download/analyze is denied |
| Five-minute publication review | Actual-event evidence → source-availability bound → detection → validation → committed publication → independent public-read receipt; unknown clocks remain unknown |
| Recovery audit | Backup manifest → exact versions/hashes → deletion/policy journal → restored resolver readback and analytical checks |

Each retrieval returns a bounded bundle of exact IDs/versions/hashes, evidence, allowed artifacts, status and unknown reasons. It does not trigger unapproved source acquisition. User interfaces remain Home, Rankings, Teams, Playoffs and Research; they are views over the graph, not new copies of the institution.

## 8. Local Proof Boundary

The root proof's `Catalog.put`, `resolve`, `query` and `retrieve` use SQLite version/facet/edge/current/outbox transactions, content-hash payloads, permission scopes for facts/metadata/media and action-specific store/read/analyze/publish checks. Live expiry/revocation and pinned dependency traversal are narrower concrete demonstrations, subject to their actual tests. File-object to SQLite-blob migration demonstrates one relocation path, not every future backend.

The full map additionally requires richer valid intervals, all domain schemas, adjudicated identity merges, lifecycle/tombstone workflows, downstream derivative revocation, complete retention/backups governance and operational integration. Those remain explicit requirements until independently exercised. None of these documents authorizes replacing production systems or reducing the permanent product vision.


---

# Application Retrieval Guide

## Purpose and Ownership

The application keeps **Home, Rankings, Teams, Playoffs and Research**. These pages are readers of a shared football knowledge system, not five independent research engines. They do not acquire provider data, reconcile identities, decide whether a claim is verified, infer transfer motives or create new prediction methods.

The prototype interface is a local Catalog: query(filters, text, audience, as_of), resolve(record_id, version, audience, as_of) and bundle(page, school, season, audience). A physical database/file path is not a record identity. A record can relocate between SQLite and an immutable content-addressed object without changing its identifier, version, links or retrieval meaning. JSON/Parquet are adapters or materializations, not additional owners of the fact.

A future HTTP adapter may expose the same contracts; no hosted endpoint is required or authorized merely by this design. Public application calls must explicitly use audience='public'. The prototype's internal default must never be accidentally forwarded into a public reader.

## Fifteen Logical Cabinets

One initial SQLite catalog plus immutable objects can implement these logical responsibilities. They are not fifteen services or fifteen databases.

| Code | Canonical Responsibility | Main References |
|---|---|---|
| ID | People, organizations, canonical/provider identities and aliases | All domain cabinets reference stable IDs; ambiguous matches remain unresolved |
| SE | Football seasons, competitions, membership, rules and phase manifests | GE, RA, ST and AN name the correct season/rule version |
| GE | Games/events, schedule/status/result revisions and actual-event clocks | ID participants, SE competition, EV source evidence |
| ST | Defined player/team performance observations and statistical materializations | GE/PL/SE identity and context; AN consumes but does not overwrite observations |
| RA | Official ranking/selection releases, honors and award definitions | Whole release identity, ID participants and EV authority |
| PL | Player career/roster episodes, eligibility/role assertions and continuity | ID person, SE season, RE movement and ST contribution |
| RE | Recruiting and transfer transactions, commitments and documented departure assertions | PL/ID entities; commitment is distinct from actual enrollment |
| CO | Staff assignments, coaching roles, philosophies and documented coaching relationships | ID person/organization, effective dates and EV evidence |
| PR | Professional career/draft outcomes relevant to college development | PL career links; ST metrics; RA awards; explicit observation cutoff |
| HI | Football history, chronology, rule/tactical evolution | SE/CO/SC and cited EV evidence; no duplicate ownership of game results |
| SC | Scheme/tactical concepts, role definitions and supported observations | ME observation links, ST style measures and CO context |
| ME | Film/media/resource metadata, references, permission states and authorized observations | GE event, SC concept, EV rights; link permission is not download permission |
| AN | Analytical/model definitions, forecasts, simulations, explanations and evaluation revisions | Frozen input versions from source cabinets; protected methodology; immutable issues |
| RS | Study registration, execution, findings, contradiction/review and research agenda | Cross-cabinet inputs and EV source/method receipts |
| EV | Sources, evidence provenance, rights, grants, clocks, audits and governance | Every accepted record's admission and retrieval controls |

A school profile is a query over these records, not another master copy. A study result belongs in RS; its supporting game/statistic stays in GE/ST. An analytical prediction belongs in AN; it is never stored as a factual GE score. Exact source bytes, when permitted, belong in immutable objects referenced by EV. No browser receives raw private-object paths or provider credentials.

## Predetermined Page Requests

The request meanings below are architectural contracts. The prototype's bundle function proves a bounded set of local selections; it does not establish every finished mobile page or every nationwide data domain.

| Page / Request | Supplied Context | Required Read Model and Main Cabinets | Missing/Stale Behavior |
|---|---|---|---|
| Home / bundle('Home',...) | Canonical primary favorite when available; explicit football season | Favorite briefing, supported current facts, official ranking, live/next known game and current analytical outlook: ID, SE, GE, RA, AN, EV; optional reviewed RS changes | A new result remains visible if analytics/research fail. Old analytics say Update Pending with their input revision; unknown domains remain unknown |
| Rankings / bundle('Rankings',...) | Publisher/model choice, season, release/as-of selection; favorite as highlight/default detail | Atomic official RA release plus separately labeled AN model rankings, historical movement and EV provenance | Do not blend incomplete/new release rows with an old release. Preserve accepted previous release with visible age or return unavailable |
| Teams / bundle('Teams',...) | Primary favorite or explicit school; distinct comparison school; season | One evolving evidence-backed profile joining ID/SE/GE/ST/RA/PL/RE/CO/PR/HI/SC/AN/RS/EV; ME references only when appropriate | Domain coverage is visible. No inferred starter, transfer motive or scheme. Facts, old analytics and unresolved claims remain distinguishable |
| Playoffs / bundle('Playoffs',...) | Season/rules version; favorite as selected team; explicit scenario choice | Official selections/seed facts RA/GE/SE, protected simulations and scenarios AN, source/rules evidence EV | Official result does not wait for simulation. Forecast assumptions and input revision stay attached. Unknown/new-season priors block forecasts, not facts |
| Research / bundle('Research',...) | Team/person/topic/department/verdict/season/date filters; favorite defaults team-oriented view while national studies remain discoverable | RS registry/findings/reviews, EV evidence/rights, relevant ST/HI/SC/ME/AN references | Null, contradictory, superseded and unresolved results remain searchable; private/revoked evidence is withheld; no unsupported synthesis |

Sorting, filtering, title formatting and layout are presentation work. Statistical adjustment, causal interpretation, factual reconciliation, source selection and prediction calculations are institutional work. Existing approved scenario engines may be retained behind the AN contract without changing their mathematics; the application must not improvise a second interpretation or prediction formula.

### Favorite and Matchup Selection

Use one shared precedence: explicit valid user selection, then the saved primary favorite, then an explicit supported fallback. Use canonical school IDs; verify aliases rather than silently merging names. Existing favorite storage, explicit choices and distinct comparison teams are preservation requirements.

The shared selection policy must:

1. Prefer a verified in-progress favorite game when the requested view is current/live.
2. Otherwise select the earliest verified known future kickoff from authorized schedule facts, respecting canceled/postponed/suspended statuses and game identity.
3. Permit a future football-season game when the current season has ended and the page's contract permits cross-season upcoming context. Return that game's actual season/rule ID; never silently reuse prior-season prediction priors.
4. Keep scheduled games with **unknown kickoff** as separate unscheduled candidates. Unknown is not midnight, an old game or an invented date. If such candidates could precede the selected timed game, label it **Next Known Game** rather than claiming the unqualified next game.
5. Return an explicit unavailable/unknown result when ordering cannot be established. Do not guess from week number, upload date, calendar year or provider array order. An explicitly authority-backed season schedule_order is a separate valid ordering basis; if it selects an undated game, label Time TBD and retain the ordering source. A generic observation/revision sequence is not a schedule ordinal.
6. Keep a comparison pair distinct after aliases resolve to the same canonical school.

January bowls/CFP games remain associated with the football season declared by SE/GE, not the browser's calendar year. Context selectors across all five pages use the same policy; individual components cannot invent their own favorite/next-game defaults.

### Snapshot Envelope and Freshness

A read model should identify its schema/version, context IDs, selected record versions, source/rights status, coverage and missingness. It must also expose facts revision, analytics revision, analytics input-facts revision, research revision, methodology references and known/generated/publication times where those values actually exist.

The consumer must never present an analytical result based on older facts as recomputed current analysis merely because a newer result or ranking arrived. It may display the newer facts and the previous analysis with **Update Pending**, its as-of/input revision and explicit limitation. A failed optional study cannot make valid scores disappear.

Record actual event time, source availability, detection, validation, publication and independent readback separately. Missing actual event time remains unknown; detection-to-publication duration cannot stand in for the permanent five-minute actual-event objective.

For an open tab, a future reader adapter polls a small consistent manifest and refreshes on foreground. It accepts compatible monotonic revisions, verifies referenced object hashes and swaps the displayed snapshot atomically. Cached older responses and out-of-order network arrivals cannot overwrite newer accepted facts. The existing PWA, offline shell and favorite persistence still require integration acceptance; a catalog test does not prove them.

### Retrieval, Rights and As-Of Semantics

- Source grants are scope/action specific. Query/resolve/bundle enforce the audience and current applicable rights before returning content; filtering after raw private data reaches the browser is inadequate.
- A historical as_of request must select only records the institution knew by that cutoff. A backdated observation/effective/event time must not create knowledge that did not exist then.
- A future-announced assignment can be known now while becoming effective later. Current-role summaries must distinguish announced from effective; a single generic timestamp is insufficient.
- Revocation/expiry is a live retrieval policy. An old pinned version or historical query must not bypass a current rights restriction. Permitted derived findings and immutable forecast bytes require their own display/retention policy, not blanket deletion or blanket publication.
- A linked evidence record is pinned by identifier/version. Revisions, contradictions and current policy remain visible; a relocation changes physical storage, not the claim or source authority.
- Unresolved source identity, ambiguous player names and unsafe media rights are quarantined/withheld rather than becoming zero-valued or verified records.

## Seven Required End-to-End Scenarios

These are acceptance recipes and data-flow demonstrations, not claims of live nationwide capability. A matching execution receipt is needed before a recipe is called demonstrated. Synthetic cases must remain labeled.

| Scenario | Admission and Canonical Records | Shared Consumers and Research Effect | Required Acceptance |
|---|---|---|---|
| S1 Newly Announced Game | EV records source, action grants and separate event/observed/known clocks; ID resolves both participants; SE supplies football season/competition; GE creates a schedule revision, preserving unknown kickoff and prior schedule history | Same Home/Teams schedule and favorite policy; Playoffs sees legitimate schedule change; AN can queue recalculation but cannot invent priors or block facts | Reject ambiguous identity/unauthorized source; unknown kickoff not silently sorted as a date; cross-season references correct; one current GE version and immutable earlier version |
| S2 Completed Game | EV source evidence plus independent event timestamp when available; GE provisional/verified/corrected revision; ID/SE preserved; approved record/statistical updates in ST | Home/Teams/Rankings factual context updates; AN accountability/recalculation consumes the new facts asynchronously; RS may queue a bounded anomaly study | Duplicate/stale/conflicting input handled explicitly; valid newer facts publish despite failed research/prediction; old analytical packet labeled stale; original issued forecast bytes unchanged |
| S3 Official Ranking Release | EV verifies authorized publisher/release authority and clocks; RA atomically stores the full ordered release; ID team mapping and SE season explicit | Same release on Home, Rankings, Teams and relevant Playoffs context; AN may separately refresh derived analysis; RS may study movement | Partial or mixed releases rejected; stale release cannot replace newer one; official ranking versus model rank clearly distinguished; publication timing does not fabricate release time |
| S4 Coaching Change | EV attributed announcement; ID coach/school; CO role assignment with known/effective interval; SE context; HI chronology links | Teams and Home briefing show documented change; RS coaching department can register a study; SC stays unchanged unless there is actual tactical evidence | Future appointment not presented as current role early; interim/shared roles supported; no automatic coaching-effect adjustment or assumed scheme; historical staff versions retrievable within rights |
| S5 Player Transfer | EV statement/source grants; ID resolves person or leaves ambiguity; RE distinguishes entry/withdrawal/commitment/enrollment; PL records a new episode only when justified; SE membership context | Teams roster/retention view; RS recruiting/development study; optional PR career linkage by verified IDs | No names-only merge; commitment not enrollment; motive remains unknown without attributed evidence; old-school episode preserved; no automatic model change |
| S6 Historical Study | RS frozen question/protocol/input hashes/method and cutoffs; authorized ST/RA/HI/GE/PL records; EV source rights and reproducibility receipts; AN comparison only if registered | Research publishes findings/limits/nulls; Teams can reference a reviewed result without overwriting facts; follow-up enters shared bounded queue | Same inputs reproduce; independent validation type disclosed; reused holdout never called fresh confirmation; negative/contradictory results retained; no automatic promotion |
| S7 Film Finding | EV checks linking/metadata/processing/retention separately; ME catalogs official source URL and permitted metadata; SC contains only supported tactical observation; GE/ST context links; RS finding/review | Research and Teams can show a permission-aware reference/observation; AN receives no unapproved feature | Unknown download/processing rights block acquisition; no transcript/video bytes merely from link permission; observed versus inferred tactic labeled; contradiction/uncertainty retained; statistics linked without invented causation |

The same seven flows test the institution/application boundary: changing a page cannot change the underlying accepted football knowledge. They introduce no new Official prediction methodology and do not authorize additional hosted resources.


---

# Shared Research Integration

## Institutional Research Reads and Writes Shared Knowledge

Seven departments are responsibility tags and expertise standards, not seven autonomous agents, subscriptions or databases. They share canonical identities, season rules, permitted evidence, study registration, immutable inputs/results, one bounded queue and reviewed publication contracts.

The initial implementation can use the same local SQLite catalog and immutable object directory. Findings remain canonical RS records; source/evidence and rights remain EV; empirical game/statistical observations remain GE/ST. A department does not create a private competing team identity, result history or interpretation of the Official model.

| Department | Main Cabinets | Representative Registered Responsibility | Boundary |
|---|---|---|---|
| Statistical Data Research | RS, ST, GE, AN, EV | Assess an explicitly defined performance relationship on a frozen historical cohort | Retain nulls, missingness, opponent/sample limits and multiple-testing decisions |
| Scheme and Tactical Intelligence | RS, SC, CO, ME, ST, EV | Compare a cited tactical observation with a defined statistical style signature | A statistical proxy is not proof of coverage, formation responsibility or a coach's intended play |
| Player Evaluation | RS, PL, ID, ST, RE, EV | Position/role-specific utilization or development study | Missing snaps and ambiguous identity remain missing; no universal scouting grade inferred |
| Football History and Evolution | RS, HI, SE, CO, SC, EV | Source-backed timeline or rule/style comparison | Record effective versus known dates; preserve uncertainty and competing historical interpretations |
| Team and Coaching Intelligence | RS, CO, PL, GE, ST, EV | Documented staff/roster change followed by a pre-registered comparison | Association is not causal coaching credit; announced changes are not necessarily effective changes |
| Predictive Research | RS, AN, GE, SE, EV | Compare a frozen challenger against identical-game, identical-cutoff baseline | Preserve chronological splits, fresh/reused labels and immutable shadow issues; no automatic promotion |
| Recruiting and Talent Development | RS, RE, PL, PR, CO, ST, EV | Track a mature entering cohort through contribution/transfer/pro outcomes | Recruitment, enrollment, NFL entry and no-observed-NFL are distinct; censor incomplete careers |

This organization preserves the complete vision while making data dependencies explicit. It does not guarantee that every department has enough current data for nationwide conclusions.

## Study and Finding Contracts

A study should retain:

- Stable study ID, department/contributors, question, hypothesis, scope and registration version.
- Cohort, inclusion/exclusion rules, units/definitions, minimum useful sample and missing-data policy.
- Input record IDs and versions, content hashes, schema and source-permission references.
- Code/method version, runtime/configuration/seed, command, resource ceiling and prohibited actions.
- Training/validation/test cutoffs, holdout-use history, outcome revision and practical/statistical decision rules.
- Actual execution receipt including failures, partial work, CPU/RAM/runtime and API usage.
- Result/claim versions, limits, alternate explanations, confidence and supporting/refuting/qualifying evidence links.
- Reviewer identity or unresolved reviewer need; validation kind, independence and known dependence.
- Publication/integration status and explicit owner authorization for any model promotion.

A minimal lifecycle is proposed → designed → registered → queued → executed → reviewed → published, with failed/blocked/inconclusive outcomes preserved. Challenge and supersession produce new versions/edges; they do not erase the prior record. A finding can remain unresolved or contradictory. The public Research page queries the same registry rather than generating a new unsourced explanation.

The catalog uses seven exact epistemic values: fact, derived_statistic, analytical_conclusion, prediction, hypothesis, contradictory_evidence and unresolved_question. These are information classes, not seven levels of certainty. “Verified” is an evidence/verification property, not a substitute for the record's epistemic type. A Prediction never becomes a Fact because it was computed successfully; a Hypothesis never becomes a verified finding because its prose sounds plausible.

## Registration and Independent Validation

Three different claims must not be conflated:

| Validation Kind | What It Establishes | What It Does Not Establish |
|---|---|---|
| Input/source confirmation | A permitted source actually supports the asserted observation and identity | A causal relationship or forecast improvement |
| Deterministic reproduction | Identical allowed inputs/configuration reproduce a result and its hashes | Freedom from the same implementation/design error |
| Independent calculation/review | Separate arithmetic/implementation or blinded expert review checks a defined claim | Fresh statistical confirmation if the same data/holdout were reused |
| Fresh confirmatory replication | Locked design succeeds on genuinely unexposed evidence with disclosed dependence | Universal validity, automatic promotion or complete absence of confounding |

No synthetic reviewer may be labeled a real independent expert. The proof can demonstrate storing review states and enforcing gates with controlled reviewer IDs, but actual human scientific review remains an acceptance task. Reviewers need football expertise for tactical/player judgments; code tests alone cannot supply it.

The existing registered study runner, holdout ledger, null findings, hash receipts and bounded agenda should be adapted, not rebuilt. Preserve the existing prospective designs and protected samples. A new retrieval/catalog architecture is not permission to redesign those studies, spend a fresh holdout or increase a tolerance.

## Contradictions and Knowledge Growth

RS finding records link to EV evidence through supports, contradicts and qualifies relations. Supersedes means a new reviewed version replaces a prior interpretation; it does not mean the earlier record never existed. A conflict can remain open without forcing a single “answer.”

Examples:

- One study supports a performance relationship; a later permitted sample does not replicate it. Preserve both, label reused/fresh evidence honestly and expose the disagreement in Research.
- An official coaching statement supports a scheme description, but observed footage supports a different description for one game. Keep the claim scopes and dates separate rather than declaring one source universally false.
- A player transfer source gives no reason. Retain unknown, even if a researcher proposes a playing-time hypothesis. A hypothesis may be registered but cannot be published as that athlete's motive.
- A source revokes/loses a needed grant. Live retrieval withholds affected source content and marks relevant dependents stale/unsupported. Immutable issued forecast bytes remain preserved under their own policy; historical retrieval must not bypass current rights.

Permanent learning means a durable, versioned evidence trail and better questions. It does not mean silently changing the Official model or overwriting old predictions.

## Scheduling, Coordination and Essential Isolation

A shared queue can select bounded jobs according to explicit priority, dependency availability, evidence rights and resource allowance. Essential facts/rankings are independent of optional study execution. Study errors, unavailable data or quota refusal produce a retry/defer/failed record; they cannot hold a shared publication lock that withholds accepted football facts.

The initial default is deterministic, retained-data work with zero experimental production acquisition calls. Reuse prior tested budgets and limit jobs/rounds. Only changes to the queue/catalog contract require targeted new checks; previously completed parity/storage experiments are evidence to reuse, not routine workloads to repeat.

Research publication depends on a committed result record and reviewed evidence level. Model integration is separate: proposed feature → registered evaluation → shadow forecasts → independent review → explicit owner promotion decision. None of these edges can invoke a production write implicitly.

## Deterministic, AI-Assisted and Autonomous Work

| Mode | Appropriate Architecture Claim |
|---|---|
| Deterministic research automation | Registered code and fixed methods can run or defer from explicit triggers; current tests can demonstrate this bounded behavior |
| AI-assisted work | An approved model may propose questions/extract or summarize permitted evidence under review; inference rights/cost and factual quality require separate evidence |
| Genuine autonomous research | Independent useful question discovery, method choice, valid evidence and replication without hidden human repairs remain experimental; a queue or department label does not prove this |

No new AI inference, account, source adapter or persistent schedule is required by this architecture. Optional technologies attach through the same identity/source/method/result contracts; they do not become factual authority merely by producing output.

## Meaningful Acceptance Recipes

- Multiple departments reference the same canonical game/person/source versions and receive consistent knowledge after a physical object relocation.
- A registered deterministic study reproduces from pinned inputs while a different study fails; accepted facts remain retrievable.
- A null finding and refuting evidence remain searchable after a positive claim is superseded.
- An attempted publication without source permission, required input version or declared validation state is rejected/withheld.
- A backdated observation cannot enter an as_of dataset before server-known time; current source revocation cannot be bypassed by an old pinned version.
- A supposed independent confirmation using the same reused holdout remains labeled dependent/reused.
- A film link with no download/processing grant cannot trigger acquisition or produce an accepted scouting conclusion.
- Model promotion is impossible through ordinary study execution or public retrieval.

These are architecture/proof acceptance criteria. They are not completion claims for recruiting, player scouting, causal development research, national film evaluation or autonomous science.


---

# Current-source preservation audit

Read-only snapshot: `c517803eea0242124cb61c89e1e2370f026bed99`. The GitHub archive contains 1,971 tracked blobs, 54,406,988 uncompressed bytes. Every file matches its pinned Git blob SHA; zero mismatches. `audit-evidence/source-acquisition.json`, `expected-tree.json`, `inventory-summary.json` and reproducible `build_inventory.py` establish acquisition and integrity. `migration.csv` inventories every tracked file, SHA256, byte count, initial cabinet candidate, role and JSON collection counts. Candidate cabinets are routing suggestions, not semantic approval: multi-domain files must be split into linked records while the original remains immutable.

No source-provider acquisition, production write, model rerun, deployment, branch or new automation occurred. The source checkout is an inspection copy, not a migration target. Public GitHub availability establishes inspectability, not permission to republish upstream raw datasets.

## What can be preserved

| Cabinet | Present assets and exact scope | Coverage / migration treatment |
|---|---|---|
| ID | `research/v6/identities.json`, `research/v8/fbs-membership.json` (2016–2026, 138 FBS in 2026), school aliases in source | Partial: retain source-specific IDs, season membership and verification flags; no global player crosswalk demonstrated. |
| SE | `operations/conference-championships.json` (10 games), season schedule/rules and CFP configuration | Partial: preserve season-specific competition/rules versions; not a universal historical competition registry. |
| GE | `data/cfbd-2026-games.json` (3,803 broad-provider games), postseason 41 games; official-calendar announcements 42; rapid observations and confirmed archives | Substantial current coverage; provider total includes non-FBS. Normalize event identities and observation times separately from verified facts. |
| ST | `research/v8/team-games/2016..2026.json.gz` (19,068 team-game rows); descriptive historical results | Team-level counts, not complete player or snap-level performance. Preserve season units and derivation receipts. |
| RA | Complete retained AP/Coaches/CFP top-25 snapshot; official 12-seed field; weekly historical polls | Partial: some historical poll manifests explicitly research-only/nonpublishable. Current official field retains `alternate_source_pending`. Never upgrade those labels during migration. |
| PL | `research/v6/foundation.json.gz` (1,452 derived team-seasons), `web/public/v10-personnel.json` | Partial team-level roster retention, not persistent individual career histories. Starting QB/availability unknowns must stay null. |
| RE | Foundation aggregate recruit stars/grades and `web/public/v34-recruiting-research.json` (1,309 joined team-seasons) | Partial aggregate recruiting; historical-as-of false. No comprehensive retained player-level transfer transaction or documented motivation history established. |
| CO | Foundation dominant season-coach continuity; personnel summary | Partial: not exact hire dates, staff responsibilities, coordinator history or complete coaching trees; private coach identity cache not recovered. |
| PR | No dedicated retained NFL draft, roster, starts, snap, award or career-outcome dataset found in current file inventory | Missing operational data foundation. Prediction files belong to AN, not PR. Do not invent player career links or infer absence of an NFL career. |
| HI | Historical methods, seasonal results, poll histories and research narrative | Partial historical statistical knowledge; no comprehensive historical football evolution corpus. Distinguish retrospective descriptions from point-in-time forecasts. |
| SC | Matchup/efficiency research (`research/v10/studies/R6.json`, V8 features) | Partial statistical proxies; no validated play concepts, coverage assignments or scheme-labeled film dataset. |
| ME | Official source URLs and educational references | Metadata starting point only. No authorized full-game film corpus or automated visual scouting established; UI screenshots are acceptance evidence, not football film. |
| AN | `src/cfb_analytics/`, frozen incumbent/amendment manifests, Standard/Momentum engines, report, CFP, accountability and immutable archives | Preserve code/configuration/inputs/runtime together. JSON readmodels are derived outputs, not replacement model inputs or recreated authentic archives. |
| RS | `operations/research-registry.json` (15 studies, 21 agenda entries); R1–R15 results, protocols, receipts, alternatives and reused-holdout qualifiers | Existing reusable institutional research; retain null and contradictory findings and explicit awaiting-data status. No claim of autonomous scientific discovery. |
| EV | Source receipts/licensing records, acquisition contracts, quotas, publication states and acceptance evidence | Preserve rights at source/action level. Existing permission for one endpoint/purpose does not extend to another. Audit attachments are evidence, not automatically public content. |

## Authority and duplication

Retained source observations (`data/cfbd-*`, polls, official selections, rapid inbox) retain provenance; they do not become unquestionable facts. Reconciliation state and confirmed-result archives retain acceptance decisions. `data/season-2026-report.json` is derived (902 schedule games, 138 rankings, 25 predictions); `web/public/*` are consumer readmodels. Never count these three representations as three independent sources. Source observations, validated canonical records and public materializations need separate identities and lineage. Forecast archives remain immutable publication evidence; do not regenerate their original bytes from current methods.

Originals must remain byte-preserved before any normalized import. New relational records should retain original source path/hash, source-specific ID, valid time, observed time, decision time, publication time, method revision, claim status and rights decision. Unknown and excluded records must remain queryable. The retained sample contains 50 games and 50 team summaries, complete current poll release and official field plus R9 finding with source hashes; it is sufficient for bounded lineage demonstrations, not complete migration.

## Frozen analytical preservation

Reuse prior exact-parity results, not a fresh claim about this newer snapshot. `prior/foundation-poc/continuation/portability/Portability-Continuation.md` establishes CPython 3.11.18 exact replay of two frozen retained snapshots. CPython 3.12 changed summation and produced genuine strict failures; no tolerance adjustment or methodology patch is permitted. Runtime archive SHA256: `099ef30fc27f0d7067a67be5a5fb7fd66154cfa1e4186c88f71c3a3070c81abc` from official actions/python-versions release `3.11.18-40260280589`. Preserve lock, compiler/libc/CPU/environment and all module/input hashes from those receipts.

`prior/foundation-poc/hosted-validation/parity/Latest-Production-Parity.md` verifies exact ratings, Official/Standard/Momentum predictions, margins/probabilities, conferences, CFP, accountability and immutable forecast bytes at **793f150bb2c9998db44df019641c97a1fe3e42bc** against retained and public artifacts. This newer c517 snapshot has not been re-executed; do not extend prior parity claims to it. Prior exact model protection remains the migration acceptance baseline, not permission to modify it.

## Maintenance evidence

Recovered owner-supplied `prior/continuation-inputs/MAINTENANCE-MODE-TRANSITION-2026-12-07.md` documents essential maintenance, immutable archives, frozen incumbent and no unapproved expenses/merges. No equivalent new maintenance handoff was found in this pinned repository tree. Its stale Standard-field finding was time-specific: later prior parity observed the corrected public artifact, so it is not reported as a current unresolved production defect. Keep its scheduler/ordering/concurrency/public-verification failure evidence as requirements. No production status was inferred merely from source presence.

## Remaining requirements

Actual private source caches, full institutional player identities, detailed transfer reasons, individual professional outcomes, snap data, historical point-in-time roster states, rights for film processing, and an independent durable backup destination are not supplied by this repository snapshot. Retained summary coverage cannot substitute for those. Obtain specific authorization/rights and measurable validation before extending acquisition. This audit supports preserving the working statistical foundation; it does not approve full reconstruction or claim operational completion of all 15 cabinets.


---

# Missing Information And Acquisition Gates

This is an admission backlog, not authorization to acquire new datasets. Existing retained observations were reused. Only public documentation was consulted; no provider API, credentials, new account or film acquisition was used. Every admitted dataset needs exact source URL/revision, fields/units, season/class convention, source IDs, completeness/missingness, action-level rights, observed/known clocks, quota/cost budget and a small validated sample before bulk import.

## Important current primary-source checks

[CFBD coverage documentation](https://api.collegefootballdata.com/data-availability), retrieved December 7, 2026, lists rosters/player statistics from2004, usage from2013, transfers from2021, high-school recruiting from2000 and NFL draft records from1967 with gaps in1988/1996. These are advertised coverage ranges, not completeness guarantees or this owner's entitlements. A recruiting class year differs from a played season; usage must not be relabeled as complete snap counts. [Usage/access guidance](https://api.collegefootballdata.com/usage-and-access) separates account access from coverage and points to current tiers. No account entitlement or spare production quota was probed.

[CFBD terms](https://collegefootballdata.com/terms), effective August12,2026 and retrieved December7, distinguish private retention/analysis and reasonable factual display from bulk raw redistribution or a substitute API. They also exclude third-party media/IP grants and promise no general timeliness SLA. Architectural consequence: **the complete internal catalog must not become an unrestricted public raw-data endpoint**. Public retrieval uses approved bounded factual/derived projections. Existing project-specific permissions and owner source restrictions remain additional gates; no restriction is enabled or silently relaxed here.

[nflverse's data license file](https://github.com/nflverse/nflverse-data/blob/main/LICENSE.md) is CC BY4.0; dataset-specific exceptions and upstream conditions must still be checked for each exact release/field. [The players project](https://github.com/nflverse/nflverse-players) describes one row per NFL player and cross-source identifiers. It is a candidate for PR/ID, not proof of a high-school-to-college-to-NFL crosswalk or permission to acquire all linked proprietary sources. No NFL data was downloaded. A code repository license is not a blanket scouting/film license.

## Admission backlog by domain

| Cabinet | Missing or incomplete institutional knowledge | Candidate / existing source path | Required gate before expansion |
|---|---|---|---|
| ID | Reviewed cross-source person identities, alias/merge reversal, historical institutional changes | Existing NCAA/CFBD school mappings; permitted college roster IDs; nflverse player-ID dictionaries | Labeled matching set, duplicate-name/position/transfer cases, false-merge budget; retain unmatched and ambiguous records rather than fabricate identity. |
| SE | Complete dated memberships, historical competition/rule formats and authoritative phase calendars | Existing season/rule manifests; official NCAA/conference publications; CFBD affiliation/calendar documentation | Exact season/rule edition; distinguish calendar year, recruiting cycle and football season; document retention/republication rights. |
| GE | Independently evidenced actual final-whistle/release times, complete revisions and timely secondary verification | Existing authorized CFBD/game observations and explicitly permitted official calendars | Event-clock provenance/uncertainty, adequate event sample and source timeliness; no detection-time substitution or production quota starvation. |
| ST | Individual position histories, complete snap/participation denominators and advanced measures with known units | Retained team-game partitions; entitled CFBD player/usage endpoints; official team statistical books | Per-position missingness, provider IDs, changes in metric definition, permitted access; proprietary grades are not assumed available. |
| RA | Complete dated poll editions, postseason official selections and historical honors | Retained poll/CFP records and their source/permission register; approved official releases | Preserve research-only and alternate-source-pending qualifiers; whole releases, historical field sizes, release clocks and publisher-specific rights. |
| PL | Full college enrollment/eligibility/participation/roster snapshots and complete non-NFL career endpoints | Permitted official rosters and statistics; existing returning-production aggregates | Point-in-time snapshots, known eligibility versus inferred graduation, year/position corrections, athletic-information minimization. |
| RE | Individual recruiting/commitment/entry/portal histories and evidenced reasons | Entitled CFBD recruiting/transfer families; official athletic announcements | Announced/committed/enrolled are separate states; unknown motives remain null; ratings source/time and transfer-year conventions retained. No proprietary recruiting database assumed. |
| CO | Dated assistant/coordinator responsibilities, coaching relationships and supported development credit | Permitted official staff announcements/bios/media guides; retained coach summaries | Same person ID, exact role intervals, source evidence; association is not causal development credit. No private employment details. |
| PR | Drafted/undrafted participation, starts, snaps, awards and right-censored careers | nflverse release/dictionary candidates; CFBD draft documentation; official professional statistical records | Release-specific rights/fields/coverage, college identity links, undrafted/nonmatched distinctions and missing-career censoring. Multi-school credit needs a documented method. |
| HI | Source-backed innovations, era narratives, negative/counter evidence | Public-domain/authorized documents, official historical records and academic references | Edition/page/quotation rights; historical event time distinct from first-known time; no full copyrighted book ingestion by default. |
| SC | Shared vocabulary, personnel roles, historical concept versions and validated game applications | Authorized coaching references and human-authored notes linked to statistics/ME | Definition versus observed application versus hypothesis; independent labeling/validation and no unsupported player-assignment inference. |
| ME | Rights-aware official footage and clinic catalog; actual processing rights | Existing P8 reference catalog and official publisher/channel links | Link/store metadata/download/process/redistribute permissions separately; no restricted film download, All-22 assumption or automated scouting promise. |
| AN | Complete point-in-time inputs, versioned run manifests and dependency adapters for the new catalog | Existing engines/runtime locks, forecast ledger, simulations and accountability | Exact pinned input/output parity for each migrated revision; authentic archive bytes preserved; no future leakage or model promotion by unit tests alone. |
| RS | Cross-cabinet study inputs, independent validation receipts and reusable contradictory findings | Existing15-study registry and R1–R15 results; accepted P5 shared infrastructure | Protocol registration, source/method versions, independent reproduction type, null/failed results and promotion decision distinct from publication. |
| EV | Complete rights scopes/expiry, physical-deletion obligations, policy versions and independent recovery | Existing licensing/permission/source/quota records and maintenance evidence | Exact action-specific permission, reviewer/date, revocation/deletion propagation to dependent outputs, credential separation and actual restored backup. |

## Minimal acquisition order

First normalize and catalog retained material without increasing API consumption. Next resolve source/action permissions and identity/sample validation for one missing domain at a time. Only then allocate a bounded acquisition budget that cannot compete with essential updates. Preserve original bytes privately where allowed and register checksums; avoid republishing those originals merely because a derived page is public. Catalog the absence and its reason when a source is unavailable, incomplete, expensive or unlicensed.

Do not buy subscriptions, scrape restricted publishers, activate dormant source adapters or claim nationwide player/film completeness to fill an attractive cabinet directory. The directory defines where evidence belongs when it is legitimately available.


---

# Storage And Infrastructure Decision

## Start With Logical Separation, Not Service Proliferation

The fifteen cabinets are ownership and browsing domains. They do not define deployment boundaries. One SQLite catalog can hold IDs, versions, facets, links, permission decisions, accepted small facts and transactional outbox state. Immutable content objects hold permitted original/normalized evidence by hash. Existing JSON remains a publication/export format. Parquet and an on-demand DuckDB process are optional for large historical tables, not additional always-on subscriptions.

A cabinet drawer/folder is a human classification. An application requests a stable record/version or typed page bundle; the resolver chooses its physical adapter. Do not encode operating-system paths, buckets, database names or a cabinet's technology into page components. Do not place every field in one undifferentiated JSON payload either: typed validators and indexed relational fields remain necessary for important domains.

The initial physical deployment is deliberately undecided. The local proof runs without a cloud account. Reuse the existing GitHub/Pages publication compatibility and the tested independent-publication prototypes as adapters when later authorized. Pause the three-Worker/D1 proposal, external observation repository and new key custody. A sound knowledge design neither requires those resources nor proves they are unsuitable.

## Keep These Boundaries

| Layer | Initial mechanism | Boundary / future change |
|---|---|---|
| Catalog/authority | One transactional SQLite schema, stable IDs/version pointers, scope-specific rights, indexed facets/text and pinned links | A future hosted SQL adapter must preserve transaction, policy and retrieval contracts. Cabinet count does not dictate database count. |
| Evidence/originals | Private immutable files where retention is permitted; hash/locator in catalog | May become a permitted object store later. Link-only records have no downloaded object. Location changes cannot change record identity. |
| Structured history | Existing JSON preserved; optional season/record-type Parquet exports | DuckDB/SQLite query tools can read partitions; retain schema/unit/rights/known-time metadata. Do not bulk-load every archive into the hot catalog. |
| Accepted-facts publication | Atomic small manifests/read models, directly after acceptance | Research, historical import and analytical failure cannot become release prerequisites. Exact public allowed fields are a separate projection policy. |
| Analytics/research | Bounded jobs consuming pinned catalog versions and unchanged engine/runtime | They append outputs/findings and dependency receipts. They do not change facts, rewrite issued forecasts or decide their own model promotion. |
| Public readers | Shared retrieval contracts and compatible JSON snapshots | Five destinations request facts/derived views; no provider credentials, raw internal mirror or page-specific reconciliation. |
| Recovery | Catalog checkpoint plus all referenced permitted objects, schema/method/input manifests and keys under separately approved custody | Verify complete restore and reader/model outputs. Same workspace/account copies are not independent disaster recovery. |

## Growth Figures Describe Different Scopes

`resources.md` reuses actual earlier retained-data benchmarks: ten years/17,266 team-game rows occupied about11.23MB JSON,13.88MB SQLite,6.30MB DuckDB and1.47MB Parquet. They are measurements of one representative historical dataset, not a universal database contest or a complete institution.

The current inspected source snapshot is54.41MB before Git history. Its illustrative existing-statistical-archive growth allowance reaches175.91MB after ten new seasons including today's baseline, or about1.27GB under a10x stress allowance. Those assumptions do not include a fully developed player-career/tactical/evidence institution.

The per-cabinet directory separately estimates an eventual broader structured institution:0.65–5.95GB in one year,3.18–27.45GB in five,6.95–68.1GB in ten. These are unmeasured planning ranges with stated domain assumptions, not additional confirmed data or guaranteed cheap capacity. Video/raw transcripts, replicas, indexes, Git history and backups can add substantially. Real usage must replace estimates before allocating storage.

Thus neither the small current repository nor the compact Parquet sample establishes that the permanent vision fits a free hosted database. Keep a bounded current catalog/read model hot, archive by schema/season where warranted, measure growth and obtain authorization before costs or new services. A film link catalog can remain small; storing/processing a film corpus is a different unapproved workload.

## Cost And Reliability Conclusions

The bounded proof uses the existing authorized execution workspace and standard-library SQLite/JSON. It has no additional recurring service charge. This does not establish a durable always-on owner computer, free permanent hardware, backup capacity, hosted account entitlement or API allowance. The owner's Windows computer is not assumed to stay on.

Knowledge organization solves authoritative ownership and retrieval consistency. It does not alone solve source latency, missed schedules, provider outages, installed-app cache freshness or the95%-within-five-minutes actual-event objective. Preserve those acceptance requirements and the prior ArchitectureB failure-isolation experiments; resume physical hosting evaluation only after the knowledge contracts and actual hot workload have been reviewed.

Recommended recurring operational work is rights/coverage monitoring, failed/quarantined record review, identity/schema changes, bounded source refresh, backup verification and seasonal rules/membership review. Earlier2–4hours/week is a planning allowance for a bounded structured foundation, not staffing for complete autonomous scouting and historical research. The permanent institution must grow by verified evidence and sustainable workloads, not by making every future cabinet active at once.


---

# Storage and resource assessment

Reuses measured P3 receipts; no database benchmark rerun. Measurements are actual retained 2016 (1 year), 2016–2020 (5 years), and 2016–2025 (10 years), not extrapolated invented seasons. Canonical row keys/aggregates and portable JSON exports matched for all formats. Query timings include cold open; these are small local workloads, not general database rankings.

| Years | Format | Rows | Stored bytes | Query p95 s | Import s | Export s | Peak RAM bytes |
|---|---|---|---|---|---|---|---|
| 1 | json | 1746 | 1126042 | 0.01999 | 0.01952 | 0.05538 | 106827776 |
| 1 | sqlite | 1746 | 1400832 | 0.00333 | 0.01392 | 0.07064 | 111079424 |
| 1 | duckdb | 1746 | 1060864 | 0.05272 | 1.95451 | 0.08191 | 150589440 |
| 1 | parquet | 1746 | 153690 | 0.02988 | 0.01069 | 0.12369 | 197877760 |
| 5 | json | 8174 | 5305834 | 0.08515 | 0.07869 | 0.22213 | 159846400 |
| 5 | sqlite | 8174 | 6574080 | 0.00877 | 0.03572 | 0.38390 | 171225088 |
| 5 | duckdb | 8174 | 3420160 | 0.04295 | 7.46855 | 0.31257 | 213712896 |
| 5 | parquet | 8174 | 695849 | 0.04023 | 0.03640 | 0.40596 | 276754432 |
| 10 | json | 17266 | 11225669 | 0.16695 | 0.13603 | 0.42608 | 298377216 |
| 10 | sqlite | 17266 | 13881344 | 0.01386 | 0.04861 | 0.50681 | 255774720 |
| 10 | duckdb | 17266 | 6303744 | 0.07476 | 16.48796 | 0.68453 | 303136768 |
| 10 | parquet | 17266 | 1466956 | 0.03506 | 0.07147 | 0.83525 | 400986112 |

Versions measured: DuckDB 2.0.1, PyArrow 26.0.1; see original `P3-receipt.json`, `P3-measurements.json` and input hashes. Preserve these receipts rather than treating current source shape as a new measurement. SQLite fits canonical bounded transactional state and portable local reads; JSON remains suitable for publication, originals and small configs. Parquet reduced measured team-game storage ~87% versus JSON over ten years; use it optionally for analytical partitions, retaining schema and export checks. DuckDB is an optional reader/query tool, not an additional permanent service. Do not migrate the entire repository into one database.

## Growth scenarios (estimates, not measurements)

Current tracked snapshot is 54,406,988 bytes; documentation/evidence is 25,412,715, frontend 13,053,298, research 8,210,314, data 2,138,520. Git history is excluded, so a clone or backup may be substantially larger. The archive download is 31,503,704 bytes. Actual current 11-season compressed team-game partitions total about 1.42 MB; source observations, forecast snapshots and evidence—not core tabular counts—drive future growth.

For an illustrative new-season allowance of 2 MB retained observations + 5 MB immutable forecasts + 5 MB evidence + 0.15 MB compressed team-game partition, linear additions are 12.15 MB/season: 12.15 MB at one year, 60.75 MB at five, 121.5 MB at ten. Adding today’s 54.41 MB baseline gives ~66.56/115.16/175.91 MB, before filesystem indexes, Git history and backup copies. These are planning allowances, not measured acquisition rates. A stress allowance of 10x produces ~175.91/661.91/1269.41 MB. Two independent full copies double capacity; immutable checkpoint frequency and Git history must be separately budgeted. No video bytes are included; no film downloads are authorized.

Zero incremental recurring service expense is plausible for this bounded structured foundation using existing disk, existing authorized execution and local SQLite/JSON/optional Parquet. It is not proof of free hardware, durable storage, electricity, unlimited Actions minutes or paid-provider access. No account-level Actions/artifact/billing allowance or owner backup device capacity was verified here. Do not adopt persistent local scheduling in an ephemeral workspace. Existing production quotas and deployment workflows remain untouched.

Keep original source bytes and manifests; use single-writer transactions, atomic publish generations, content-addressed retained evidence and tested exports. Avoid repeated dataset copies inside every publication. Keep raw licensed content out of public build outputs. Record no-retain/link-only sources as references. A local hash-verified backup on the same transient workspace is not disaster recovery. An owner-designated independent existing destination, retention schedule and recovery drill are still required before operational acceptance.

## Maintenance effort (planning estimates)

Initial import mapping/rights review 3–7 engineering days; immutable lineage and multi-cabinet schema 5–10; targeted normalization and export/recovery integration 5–10. These estimates exclude UI rebuild, new providers and full player careers. Routine maintenance allowance 2–4 hours/week plus seasonal identity/rule review and recovery drill; incidents/source changes can exceed it. Existing engines are reused, not rewritten. Effort is uncertain until the small retained sample proves stable IDs, lineage and round-trip equality.


---

# Preservation And Reuse Register

Workspace maintenance removed the earlier scratch checkout. The saved14,488,740-byte Hosted Validation RC package was recovered and SHA256-verified as3a385f818d135bda2b79d32cbaa314f2010b6d2ee1e8b60befc54b131361db58. Its401 archived entries were extracted read-only into prior/. No owner file deletion is inferred and no completed experiment was rerun to reconstruct history.

| Existing work | Reuse / authority treatment | Evidence boundary |
|---|---|---|
|104 product requirements | Every original cell/order preserved; append cabinet/retrieval/acceptance mapping | Requirements-Preservation.json; original source ledger retained in package |
| Current public repository | Inspect immutable c517803 snapshot and verify all1971 blobs; map originals/derived outputs/readmodels separately | sourceaudit.md; migration.csv; audit-evidence manifests/reproducer |
| Official/Standard/Momentum/CFP engines | Retain code, seeds, draws, configuration and interpreter locks; new catalog supplies compatible pinned inputs | Prior strict3.11.18 parity retained; no new parity claim for c517803 and no method changes |
| Forecast archives/accountability | Treat authentic issues as immutable AN records tied to original evidence; later outcomes append evaluations | Prior303files/976keys preservation receipt scope retained; no regenerated originals |
| Historical information/storage | Preserve raw inputs and measured P3 format/roundtrip evidence; import only50-game proof sample now | Actual1/5/10-year receipts reused; no complete format benchmark rerun |
| Existing research | Reuse15-study registry, R1–R15 protocols/findings, P5 shared infrastructure; pin original qualifiers | Retained R9 finding is cataloged, not a newly reproduced scientific discovery |
| Canonical identities | Reuse prior namespaces/mapping/ambiguity contracts; domain roles refer to one person identity | Proof registrations are limited demo mappings, not a validated nationwide crosswalk |
| Independent publication | Reuse canonical acceptance/outbox/version-manifest boundary; keep facts independent from optional jobs | Prior Python/Worker failure-isolation prototypes preserved, no hosted deployment |
| Season management | Keep historical season/rules/membership context; avoid calendar-year inference | Existing P6/season contracts retained; full annual application migration unaccepted |
| Recovery/validation | Preserve repaired HTTP recovery, prior failed controls, strict hashes and independent checks | Local restore mechanics do not establish provider/account disaster recovery |
| Source governance | Retain action-level permissions, resource coordination, quotas and research-only/private labels | No source activation, publisher permission enlargement or raw-data mirror authorized |
| Claude maintenance evidence | Preserve supplied maintenance/Selection Sunday reports and translate failures into retrieval/filing gates | No equivalent new handoff found in pinned repo; old transient defects are not asserted current |

The previous complete implementations remain in the recovered/saved prior package. This delivery includes selected preservation receipts and original requirements for traceability, not another authoritative copy of every football dataset or a second Git repository. Original provider data and forecasts remain authoritative at their existing pinned locations until a separately approved migration.


---

# Working Proof — Validation And Limits

## Reproduce

Use Python's standard library; no account, provider credentials, model inference or new paid dependency is required.

    python knowledge-architecture/proof/demo.py
    python knowledge-architecture/proof/build_preview.py
    python -m unittest discover -s knowledge-architecture/proof -p 'test_*.py' -v
    python knowledge-architecture/proof/verify_http.py

To run the read-only local API:

    python knowledge-architecture/proof/serve.py --db knowledge-architecture/results/runtime/catalog.sqlite --objects knowledge-architecture/results/runtime/objects --port 8765

It binds only to127.0.0.1, rejects unexpected Host headers and accepts no mutations. The /api paths are owner-review/internal; /api/public paths enforce the explicit public policy. This is not an authenticated production server or an authorized public release. The interactive HTML is a separate frozen review export; it does not quietly acquire data or call production.

## Actual Evidence

Proof-Receipt.json captures actual time, memory/storage, input commit, source provenance, code hashes and limitations. The final demonstration imports50 retained games and creates187 current records/188 versions with seven synthetic flows. Current payloads and historical versions are stored once per version; page manifests reference their IDs/versions. A physical move file→SQLite→file preserves the resolved record exactly. Authentic forecast fixture bytes remain unchanged.

Sixteen primary contract tests and12 independently authored tests pass. They challenge atomic interruption, idempotent re-delivery/collision, concurrent compare-and-swap, media rights, expiry/revocation, old-version/as-of leakage, historical text search, changed dependencies, duplicates names, invalid statuses/scores, unresolved/person team identities, incomplete rankings, contradictions, hash corruption, source withdrawal and local restore of the catalog plus content.

The independent HTTP process performs18 assertions through ordinary loopback requests. It validates hashes without using the catalog hashing helper, obtains all five page contracts, retrieves preserved history, checks public rights filtering and verifies that a physical backend move is invisible over HTTP. It is not a browser rendering test or internet/CDN availability measurement.

The initial independent test log and ranking-identity probe are preserved. Review found unsafe completed-string handling, unresolved identities entering a verified game, unknown/canceled next-game precedence and a person entering a ranking. The corrected implementation rejects invalid facts and uses a shared selector. The explicit-version/as-of path was also hardened against future-version leakage. Increasing tolerances or silently changing a prediction method was never involved.

## Target Versus Demonstration

The cabinet directory defines162 target record types. The code implements a smaller set of generic envelopes/validators and representative flows; do not equate directory entries with162 working acquisition pipelines. Coaching/transfer/film findings in the seven scenarios are synthetic, not newly discovered athletic facts. Retained source labels remain unverified/provisional where applicable. Demo identity registration is not a nationally validated player crosswalk.

All source permissions in the code are explicit proof policies. They demonstrate enforcement, not a new publisher license. Source retention and reasonable factual publication need a source-specific production review. Duplicate-content storage does not establish independent corroboration.

The prototype implements server-assigned known_at plus observed/event/valid_from fields; richer first-known institutional evidence, valid_until, effective-role intervals and jurisdiction-specific deletion/purge are target contracts. Current rights can withhold old content, but withdrawing a record does not physically erase every byte, old backup, browser copy or issued forecast. Orphan staged objects after an interrupted transaction need reviewed garbage collection. Administrative SQL/filesystem access is not a write-once storage guarantee.

The current shared selector is a bounded example, not complete live/in-progress/bye/cross-season application behavior. It excludes canceled/completed games and respects known kickoff or an explicit schedule_order; unqualified sequence numbers do not determine order. Full favorite defaults, five-page season transitions, installed-PWA freshness and mobile visual acceptance remain required migration tests.

No existing analytical engine is executed by this proof. Protected Python3.11.18 parity receipts are reused with their original source/input scope. Storage is local and transient until a permitted independent destination is chosen; local restoration is not account/provider disaster recovery. No real-event five-minute latency, hosted performance, million-record performance, autonomous discovery, film recognition or recurring acquisition has been demonstrated.


---

# Knowledge-First Reconstruction Roadmap Proposal

This proposal orders the permanent foundation work. It is not approval to reconstruct production, create hosted resources, alter methodology or reduce the full product vision. The104-row requirements ledger remains intact; current experimental limits remain visible.

## Governing Direction

Build shared football knowledge before rebuilding page-specific logic. Start with the simplest useful local implementation: one SQLite catalog, immutable content-addressed objects, clear cabinet ownership, canonical IDs, explicit season/time/rights rules and small retrieval adapters. Keep JSON for application publication; use Parquet/DuckDB where measured historical queries warrant them. Fifteen logical cabinets do not require fifteen services.

Reuse the demonstrated reconciliation, exact analytical engine portability, local storage/migration, research queue and recovery mechanics. Preserve original inputs, forecast bytes, methodology versions, prior failure evidence and known limitations. A local proof does not validate a selected cloud provider's execution, storage, billing or account recovery.

Architecture B remains a leading boundary hypothesis: independent essential facts plus asynchronous analytical/research consumers and a parallel proving environment. Knowledge contracts are portable across A/B/C. No provider stack should be committed solely because the logical model is sound.

## Substantial Passes and Definitions of Finished

| Pass | Complete Reviewable Deliverable | Definition of Finished / Gate |
|---|---|---|
| K0 Preserve and reconcile | Exact104-row ledger, canonical cabinet map, prior evidence index and one active requirements vocabulary | Every original field/value and row ID preserved; omissions/contradictions recorded; architecture support distinguished from feature acceptance |
| K1 Shared knowledge kernel | Versioned records, canonical identity references, seasons, evidence/rights, clocks, immutable object references and transactional links/outbox | Invalid identities/rights/time/version races rejected; immutable historical versions preserved; query/resolve work after relocation; no new source or model method |
| K2 Five-page retrieval boundary | Predetermined Home/Rankings/Teams/Playoffs/Research bundles and shared selectors | Same context yields same accepted knowledge; favorite/next-game policy consistent; unknown kickoff and cross-season cases explicit; public rights enforced; newer facts coexist safely with stale analytical packets |
| K3 Seven scenario vertical demonstrations | Newly announced game, final result, official ranking, coaching change, transfer, historical study and film finding | Admission→canonical versions→references→consumer response→research/invalidation status has reproducible receipts for each flow; synthetic evidence clearly labeled; contradictions/unknowns retained |
| K4 Shared institutional research | Department-tagged registry, pinned study inputs/methods, bounded queue, findings/review and contradiction records | Representative responsibilities share evidence and compute without blocking essential facts; deterministic reproduction, separate review types, null/failed results and no automatic promotion demonstrated |
| K5 Existing application integration in shadow | Compatibility adapters for preserved React features and existing analytical engines | Exact protected outputs/archives; all five destinations mapped; favorites/tables/Title Case/PWA preserved; relevant reader/UX tests pass; no user-facing production switch |
| K6 Operational proof and transition candidate | Authorized hosted/runtime observations, actual-event/source clocks, content readback, private/public retention, portability and recovery evidence | Honest real-event denominator, source permission/latency, provider resource/cost controls, rollback and independent restore; missing live calendar/account evidence remains a blocking gate |
| K7 Owner-approved staged reconstruction | One-domain-at-a-time migration with one authoritative facts writer | Review exact release/data/schema revisions and acceptance; explicitly approve transition; retain current-facts-safe rollback; retire old paths only after dependency and recovery evidence |
| Later capability expansion | Mature player careers/development/NFL research, deeper schemes, adaptive profiles and separately authorized film/AI experiments | Each capability meets its own data/identity/rights/resource/scientific gate; architectural plug points are not evidence of reliable nationwide output |

K0–K4 can be demonstrated locally without purchasing a graph database, vector service, agent platform, new subscription or persistent automation. K5 is integration work that requires its own authorization and acceptance; this roadmap is not that authorization. K6 requires actual source/provider observations and approved access, which local/synthetic tests cannot replace.

## Full Product Coverage and Hard Boundaries

- Operational facts, official rankings, schedules, records and freshness remain essential. The permanent ≥95% within five minutes of actual final/release is unchanged; no catalog success establishes it.
- Existing team statistics, historical comparisons, rankings/hype/report cards, forecasts, scenario engines, accountability and explanations remain preservation obligations. Reuse their methods; do not reinterpret them in a page or new catalog module.
- Recruiting, roster/transfer continuity, player careers and professional outcomes have explicit homes and relationships. Missing IDs, eligibility, snaps or motives remain missing; storing a schema does not supply those observations.
- Coaching/tactical history and schemes support cited knowledge and limited observations. Causal coach credit, hidden assignments and complete scouting require independent evidence, not stronger adjectives.
- All seven research departments use shared infrastructure. Original question discovery and adaptive AI methods remain experimental; current deterministic methods must not be renamed autonomous intelligence.
- Film discovery/link cataloging can proceed under rights-aware metadata contracts. Download, processing, model training and full-game scouting remain separately gated. Their future architectural support is retained without pretending current feasibility has been established.
- Free access, premium collegiate mobile design, favorite defaults, sticky tables, compact explanations and the five destinations remain acceptance requirements. They are not verified by a database schema or class name.

## Stop, Revise and Proceed Decisions

Stop or revise a proof when it requires guessed identity/motives, invented timestamps, unauthorized source retention, a weakened numerical comparison, a private-data leak or unbounded resource consumption. Retain the failed evidence. Investigate a justified alternative boundary rather than forcing Architecture B or a specific provider to pass.

Proceed with local contract work when it uses existing permitted data/controlled fixtures and stays within authorization. Do not repeat owner approval for minor reversible implementation choices already in scope. Escalate material changes to cost, source rights, protected methodology, data custody, production writer/transition or required ongoing owner work.

A provider-separated synthetic recovery copy is useful bounded evidence, not complete institutional disaster recovery. Real account loss, private-data retention/custody and provider billing controls require their own verified arrangements. Do not turn every future improvement into a new maintenance task for the owner without showing its consequence.

## Requirements Acceptance and Completion Record

Requirements-Knowledge-Traceability.csv appends cabinet mappings, retrieval contract, acceptance recipe and current architectural status to all original104rows. The prior feasibility/experimental/hosted fields remain verbatim so evidence history is not rewritten. CurrentStatus states what this architecture work establishes and what it does not.

A later delivery may advance only the specific requirement whose real acceptance criterion passed. A seven-scenario local demonstration does not close national source coverage, full multi-season production, live five-minute SLO, professional mobile UI, independent scientific validation or autonomous film evaluation.

The finished reconstruction candidate is a usable preserved application backed by one coherent institution, with demonstrated operational and recovery behavior and honest unknowns. A catalog prototype, attractive diagram, complete roadmap or green generic test suite is not that finished product.
