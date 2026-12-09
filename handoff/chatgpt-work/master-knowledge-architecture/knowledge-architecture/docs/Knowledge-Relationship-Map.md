# Knowledge Relationship Map

Status: target logical relationship contract. The local proof implements a smaller typed dependency graph; diagrammed domain relationships are not all implemented or populated. No new data is acquired for this design.

Read with [Master Catalog Specification](Master-Catalog-Specification.md) and [Universal Filing Standards](Universal-Filing-Standards.md).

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
