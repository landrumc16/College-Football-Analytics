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
