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
