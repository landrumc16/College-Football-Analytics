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
