# Universal Filing Standards

Status: proposed master knowledge architecture. These standards define the complete filing contract; the bounded local proof implements a documented subset. They authorize no acquisition, production migration, paid service or permanent automation.

Read with [Master Catalog Specification](Master-Catalog-Specification.md) and [Knowledge Relationship Map](Knowledge-Relationship-Map.md).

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
