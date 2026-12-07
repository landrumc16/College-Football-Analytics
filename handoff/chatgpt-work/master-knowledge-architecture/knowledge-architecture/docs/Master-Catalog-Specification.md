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
