# College Football Analytics — Foundational Reconstruction Investigation

**Decision package · December 6, 2026 · Read-only investigation**

## 1. Executive Decision Brief

**Recommendation: adopt Architecture B, incremental reconstruction around an independently operated essential-facts service, with a small parallel foundation used to prove each replacement before migration.** Preserve the football institution vision in full. Preserve the existing application, analytical engines, historical evidence and prediction ledger. Replace the operational boundaries that let an unrelated failure withhold validated football facts.

This is a conditional architecture recommendation, not a declaration that the five-minute objective is achievable with the current sources and zero additional recurring spending. At present that objective is **not demonstrated**, and available evidence does not justify promising it. The architecture can remove avoidable internal delays; it cannot create source permission, provider timeliness, compute capacity or service guarantees.

The strongest evidence is concrete:

- The audited main commit is `439da36db801434d832fc915dbe69f8a7468cbe2`. It contains 1,908 tracked files, 53,991,379 working-tree bytes, 35 workflows, and 34 publication-contract entries. Counts include retained evidence and compressed files, not historical git object storage.
- The public deployment marker independently returned `1508bb1b36c9b397898d46c8e9d2f1c9ecc4fdf3`, run `47588149695`, with deployment time `2026-12-06T00:31:01.430437+00:00` (December 5, 6:31 p.m. Central). Both a direct HTTP retrieval and browser observation agreed.
- Main's report has UTSA 39–38 North Texas, Indiana 31–21 UCLA, and Georgia 34–17 Texas. The public season report still has all three pending. These are repository-versus-public observations, not an independent verification of the underlying scores against the leagues.
- Run `47657976411` failed at `web/tests/mobile-smoke.mjs:253`, “Prediction autocomplete failed.” Artifact upload and deployment were skipped. The same run's `fast` job succeeded while every deploy-related step in that job was skipped. A green job name is not a publication receipt.
- Run `47661658339` took the rapid path and failed with `ValueError: Refusing stale observation`; commit and deployment dispatch were skipped. This is a different failure from the browser assertion.
- A season rollover cannot presently occur through configuration alone: `report.py` explicitly rejects seasons other than 2026, expects 138 frozen roster entries, and the workflow repeats the rejection.

**What to approve next:** a bounded, nonproduction proof phase with eight experiments in §14. First test source/latency feasibility, essential-path failure isolation, and exact analytical portability. Do not approve wholesale migration, purchases, new source activation or methodology changes on this report alone. Existing emergency recovery is a separate operational decision; this assignment did not authorize applying PR #154 or other fixes.

The permanent institution is architecturally supportable. A useful deterministic research institution does not require seven continuously running agents. Complete player evaluation, causal coaching attribution and full-game computer vision remain limited by evidence and resources, independently of the foundation selected.

## 2. Scope, Evidence Levels And Investigation Boundaries

The owner-approved vision and all scope categories A–I are retained. The attached Grok reports were read in full and assessed as hypotheses. GitHub is authoritative for implementation and operational history. The source snapshot remained pinned even though API evidence includes later runs and development activity.

Evidence labels used throughout:

| Label | Meaning |
|---|---|
| Code | Independently read implementation or configuration at the pinned SHA |
| History | Independently inspected commit diff, API record or workflow log |
| Public | Actual publicly served content observed during this investigation |
| Prior evidence | A retained report/test claim, not rerun here |
| Documentation | Current first-party service documentation retrieved December 6 |
| Design | Proposed engineering behavior, not implemented or demonstrated |
| Unknown | Access, rights, scale or observed performance not established |

No repository source was edited, no workflow dispatched or rerun, no service account created, no subscription purchased, no new data source enabled, and no migration performed. Local clones, static measurements and report files were created. No proposed proof of concept was executed. No full test suite or simulation workload was run; existing CI logs and source were inspected instead. The read-only publication catalogue check was run locally with bytecode writes disabled: **34 contracts, 0 problems**. That check verifies the existing shallow catalogue, not operational reliability. The checkout was clean after inspection.

The audit is comprehensive at subsystem and critical-path level; it is not a claim to have manually reviewed every line of all 1,908 files. The accompanying manifest inventories every tracked file and its hash. Private raw stores, account billing, actual cloud account quotas, secret configuration, complete provider usage history, and unpublished permission correspondence were not inspected. Therefore “zero current expenses” is the documented operating arrangement, not an audited financial statement. The first 100 latest workflow records were retrieved; they are a bounded sample, not lifetime reliability statistics. That sample contains **32 dashboard runs: 30 failed, 2 succeeded**; these are workflow conclusions, not 32 independent event observations. The representative failed full-build job ran from 13:57:45 to 14:01:10 UTC (3 minutes 25 seconds) before deployment was skipped. This measures a failed build, not deployment latency.

## 3. Repository Audit And Existing Capability Inventory

Repository references below are relative to the pinned SHA. For an independently verifiable link use [the audited tree](https://github.com/landrumc16/College-Football-Analytics/tree/439da36db801434d832fc915dbe69f8a7468cbe2). The package includes a complete machine-readable file inventory.

### 3.1 Measured Footprint

| Area | Files | Bytes | Interpretation |
|---|---:|---:|---|
| `src/` | 137 | 1,104,398 | Python engine, acquisition, publication and research |
| `tests/` | 227 | 3,390,815 | Tests plus fixtures; not 227 test cases |
| `scripts/` | 50 | 267,936 | Packaging, validation, studies, capacity tools |
| `data/` | 8 | 2,090,055 | Current operational snapshots and ledger |
| `research/` | 387 | 8,120,660 | Historical inputs, studies, archives |
| `web/public/` | 303 | 11,983,970 | Served datasets and static resources |
| `docs/` | 566 | 25,351,061 | Decisions, release evidence, screenshots |
| `operations/` | 26 | 444,416 | Registries, state and policies |
| `.github/workflows/` | 35 | 207,358 | CI, ingestion, publication, research and acceptance |

Largest individual files include `research/v8/challenger-features.json.gz` (1,502,825 bytes), the compressed workbook snapshot (1,370,027), `web/public/v7-team-market-history.json` (1,360,596), and screenshot evidence. Current normalized CFBD games occupy 1,091,444 bytes. Main's season report is 446,499 bytes; the ledger has 966 game keys and is 530,959 bytes. A game key is not proof that every forecast is independently valid or eligible for scoring.

The current report covers 138 ranked FBS programs and 902 schedule entries. The broader acquired normalized games snapshot has 3,793 rows, 3,778 marked complete. Do not use this broader count as an FBS season total; the report applies a different population. Current size is tens of megabytes, not multiple gigabytes. Static scanning found **108 implementation/configuration files containing `2026`** across `src`, `scripts`, `web/src` and workflows, plus four exact duplicate file groups larger than 10 KB. These are audit leads, not 108 rollover defects or four unnecessary copies; historical labels and intentional publication copies are legitimate. The companion measurements file lists the paths and hashes. GitHub's repository metadata `size=72082` is a repository storage indicator, not directly comparable to working-tree bytes or a complete private-data inventory.

### 3.2 Functional And Component Disposition

| Subsystem And Concrete Paths | Implemented Capability | Disposition | Evidence And Remaining Gap |
|---|---|---|---|
| `model.py`, `ratings.py`, `pipeline.py`, `predictions.py`, `workbook_prediction.py` | Frozen incumbent ratings, margins, logistic win probability, priors and derived season report | **Preserve + Isolate** | Core numeric functions are ordinary Python; production orchestration depends on fixture-era season inputs |
| `cfp.py`, `qualification.py`, `playoff_paths.py`, `projections.py` | Monte Carlo, conditional paths, title-game and selection rules | **Preserve + Improve** | Preserve authorized amendments; calendar/rule registry must become season-specific |
| `dual_projection.py`, `dual_evaluation.py`, `v8_challenger.py` | Standard/Momentum previews and challenger validation | **Preserve + Isolate** | Competing models exist; no automatic promotion authorization |
| `forecast_ledger.py`, `forecast_sync.py`, `model_accountability.py`, `v5_forecast_evaluation.py` | First-observed pregame archives, synchronized models, scoring | **Preserve + Improve** | Preserve exact bytes and kickoff/source timestamps; add durable append-only enforcement and external integrity receipts |
| `refresh.py`, `ingestion.py`, `historical_adapter.py`, `quota_client.py` | CFBD normalized ingestion, identity aliases, quota reservations | **Improve + Isolate** | API and git ledger availability currently gate acquisition; acquisition failure must not prevent publishing facts already validated |
| `official_feeds.py`, `announcements.py`, `postseason_feeds.py`, `poll_sources.py` | Official calendar/news discovery and provisional evidence | **Preserve + Improve** | Registry has 117 team entries and 9 conference entries; this is configuration coverage, not verified rapid results coverage |
| `event_calendar.py`, `event_watcher.py`, `watch_keeper.py`, `rapid_monitor.py` | Calendar-aware watching, chained jobs, dispatch and recovery | **Replace Runtime Boundary; Reuse Policies** | Chained sleeping Actions jobs are fragile as the permanent live service; effective windows and verification logic have value |
| `rapid_results.py`, `rapid_results_cli.py`, `v5_fast_updates.py`, `floor_publication.py` | Provisional/confirmed/corrected state, checks, export and archive | **Preserve + Improve** | Actual stale-event rejection stops whole batch; need typed outcomes and bounded per-item isolation without admitting stale data |
| `fast_publish.py`, `dashboard.yml` | Overlay validated data on a prior Pages artifact, guard ordering, rollback and live confirmation | **Replace Publication Mechanism; Preserve Invariants** | Season-report and other changes force full build; relies on artifact availability and git ancestry |
| `contracts.py`, `operations/data-contracts.json`, `integrity_audit.py` | Shared publication catalogue and public integrity audit | **Improve** | Generic contract validation checks required top-level keys, not deep types, identity, numerical semantics or cross-file consistency; domain checks exist elsewhere |
| `latency_ledger.py`, `freshness_monitor.py`, `operations/latency-ledger.json` | Latency denominator, source bounds, alerting | **Improve** | Useful foundation; no actual-event timestamp field and schedule-derived due proxies can misclassify delayed/canceled events |
| `v34_*`, `v4_*`, `v5_*`, `v6_*`, `v7_*`, `v8_*` | Recruiting baseline, coaching, scheme coverage, program history, report cards, hype, polls, markets and unit statistics | **Consolidate Interfaces; Preserve Results** | Version prefixes are not evidence of uselessness. Map callers and reproduce outputs before retiring adapters |
| `lab/{agenda,data,runner,stats,studies}.py`, `operations/research-registry.json` | Registered studies, receipt hashes, exploratory execution, holdout ledger, null results | **Preserve + Generalize** | Already more capable than Grok's initial assessment suggests; execution and result status still depend on shared repo/workflows |
| `personnel.py`, `coaching.py`, `talent.py` | Partial coach/roster context; planned returning production and portal acquisition | **Improve** | Module states verified starters, availability and transfer data not retained in its original scope; complete lifecycle and NFL continuity not established |
| `web/src/` feature components, `Navigation.tsx`, favorite defaults, `sticky-tables.css` | Five destinations, premium collegiate design, fan explanations, comparison, filters, personalization | **Preserve** | Retained acceptance exists; this audit did not repeat five-width UX or claim fresh full production acceptance |
| `web/src/usePublished.ts`, `DataBoundary.tsx`, `usePublished` consumers | Client data retrieval and unavailable states | **Improve** | Shared hook fetches on file change/mount, not periodic live polling. Long-open app freshness requires an explicit refresh design |
| `web/public/sw.js` | Network-only live data and offline shell fallback | **Preserve + Improve** | Current policy avoids silently cached JSON; validate manifest consistency and foreground refresh in reconstructed app |
| `ai_research.py` | Optional cited AI extraction adapter | **Isolate; Keep Disabled** | Registry disables paid AI. “AI research” batch naming also used by deterministic feeds; names do not prove paid AI usage |
| Version acceptance workflows/manifests and `AGENTS.md` history | Historical guards and release evidence | **Consolidate Active Policy; Archive History** | 35 workflows are not all obsolete. Retire only after dependency/trigger audit and replacement acceptance |

### 3.3 Dependencies And Maintenance

Python has no mandatory third-party runtime dependency in `pyproject.toml`; optional development uses pytest, research uses PyArrow and optional AI uses Anthropic. The frontend runtime depends only on React/React DOM; Vite, TypeScript and type packages are build tools. A large dependency purge is not the main opportunity. Repeated package/browser installation, unpinned Python optional dependency ranges, duplicated historical validation and oversized orchestration are more material maintenance concerns. Logs warn about Node 20 action runtimes; treat this as planned toolchain maintenance, not the proven cause of the score outage.

Duplicated information includes public versus internal snapshots, report-derived projections, scenario packets and multiple versioned histories. Some duplication is intentional publication materialization. Consolidate producers and hash relationships rather than deleting copies indiscriminately. Preserve historical release guards as reproducibility evidence; make current active policies concise and domain-based.

Single points of failure include CFBD entitlement/quota for comprehensive verified detail, GitHub API access for the shared reservation ledger, main-branch write contention, the known-good Pages artifact, the full-build gate when fast routing fails, season priors embedded in fixtures, and incomplete independent backup evidence. The official feeds diversify evidence but share vendors and update behavior; two URLs do not necessarily provide independent provenance.

## 4. Root-Cause Architecture Assessment

### 4.1 The Incumbent 10,000-Draw Comparison

Original attempt 1 of run `47212399436` failed in `test_incumbent_default_matches_the_retained_10000_draw_production_report`. Its log shows a call to `simulate_cfp` with default arguments compared against a production report using explicit verified championship games and selection rules. The diff included methodology and simulation output differences. This was not merely a JSON description field or a numeric tolerance issue.

Correction commit `5502c95f10fb2cd473970ecb8b16156c5e6ba991`, merged through #123, supplies the report's title games and selection rules, its seed and draw count, verifies registry provenance, and compares the entire simulation object exactly after separating the pipeline-added provenance field. It adds a fresh production-report comparison. The inspected latest attempt of that same run succeeds. **Conclusion: the observed failure was an inconsistent test invocation of authorized production rules, not evidence establishing a regression in the incumbent rating calculation.** This investigation inspected the original log and correction diff; it did not rerun 10,000 draws or recalculate every historical output.

### 4.2 Normal Season Transitions

Commit `ff8dd769355c2673836c41479af9f3a8841fb406` moved pre-championship assumptions to frozen fixtures after live results invalidated them. Commit `7d52f7928e69857e49489fd330e0e72009f1347e` addressed further tests that required upcoming regular-season games. Both changes inspect as test/fixture corrections, not model changes. Their retained test totals are prior evidence, not tests run in this audit.

Foundational defect: a live batch is gated by a suite containing historical scenario assertions and product-phase expectations. Fixing fixtures is correct, but fixture isolation alone does not create a reliable publication boundary. Use three separate test classes: deterministic code regression; live data contract/identity/monotonicity checks; season-state acceptance across preseason, regular, championships, selection, bowls, offseason and overlapping seasons. A score batch should depend only on its relevant live validation and a previously accepted compatible reader.

### 4.3 Browser Failure Blocking Football Facts

`dashboard.yml` performs a predeployment full-build browser smoke at approximately lines 752–763. `mobile-smoke.mjs:253` asserts that all `.prediction-matchup` names contain the searched school. The current postseason card shares that class while being in a separate unfiltered section. Open PR #154 documents a scoped selector correction. The failed log independently confirms the assertion and skipped deployment. The selector/product distinction is supported by code and PR evidence; no modified browser suite was run here.

Root design defect: an existing accepted application's live facts require proving every unrelated interaction again. Retain browser tests for application releases and postpublication monitoring. Essential facts still require schema, identity, status, chronology, source permission and rendering-contract compatibility checks. “Independent” must never mean accepting invalid data.

### 4.4 Fast Path That Is Not Independent

`fast_publish.classify` allows a narrow path list. `data/season-2026-report.json` and its snapshot are outside the fast set. Routing compares every change since the live commit. Consequently a legitimate score/report refresh, unrelated code commit or accumulated research change can force the full build. Once full build deterministically fails, repeated rapid attempts inherit that failure until the underlying issue is fixed. Adding one more allowed filename would not solve cross-file consistency or independent publication.

A proper essential-facts revision is identified by domain revision and input hashes, not every main-branch change since a last Pages artifact. It must remain readable by an explicitly compatible frontend release.

### 4.5 Recovery And Stale Batches

The inspected rapid failure originated at `rapid_results.py:62`. Refusing older information is a correct safeguard. `rapid_results_cli` processes envelopes sequentially and aborts on an exception before its durable save/export/commit. An older inbox observation following newer confirmed state can therefore withhold export/dispatch even though retained current state remains valid.

Recommended outcomes: `accepted`, `duplicate`, `superseded`, `quarantined_conflict`, `invalid_identity`, `invalid_payload`, `retryable_infrastructure_failure`. Superseded rows must never overwrite current facts, and should receive a terminal receipt rather than a whole-batch retry. Invalid identity stays blocked. Where rows form one indivisible official ranking release, validate/publish that whole release atomically; do not publish half a poll. Independent games can be isolated by event. Preserve incident evidence and alert on poison batches; do not silently discard them.

Repeated attempts fail because the keeper can restart workflows but cannot repair deterministic assertions, incompatible contracts or stale poison batches. A retry budget and circuit breaker must distinguish transient from deterministic failures. Routine recovery should replay the same immutable event into a compatible publisher, retain current facts on unrelated failures, and verify public content before closing an incident.

### 4.6 Resource Coordination

The optimistic CAS quota ledger conservatively reserves before requests; uncertainty blocks acquisition. This protects the account and should be preserved. The shared GitHub branch/API is nevertheless another runtime dependency. Remove it from publication of already acquired facts. Separate budgets for detection, essential publication, enrichment and background work; all still draw from the one authorized provider pool. Replacing bookkeeping does not increase the provider allowance. Reserved capacity must remain available to essentials, and source-independent feeds must not require CFBD health to publish already approved provisional facts.

### 4.7 Measurement Defect

`latency_ledger` uses last-negative source observation and first detection, not actual game completion. Its denominator uses kickoff plus four hours to identify due games; overtime, postponement, cancellations and missing final data need explicit handling. It includes unbounded/missed items conservatively, which is valuable, but cannot establish event-to-public performance. A provider can publish ten minutes after a final and still look fast from the last provider-negative check. This is a scientific measurement limitation, not merely missing dashboard decoration.

## 5. Independent Verification Of Grok's Findings

| Grok Claim | Independent Finding | Consequence |
|---|---|---|
| Monorepo/Pages coupling with browser and seasonal tests | **Verified** by workflows, logs and commits | Change system boundaries, not only test selectors |
| 19 consecutive deployment failures | **Partially verified**: inspected repeated failed runs and exact representative log; #154 reports 19+ | Do not claim a lifetime count from a bounded latest-runs page |
| Scores and rankings have provisional/reconciliation infrastructure | **Verified implementation**; recent rapid failures show unreliable operation | Reuse the state model, repair isolation/idempotency |
| 966+ authentic forecasts | **966 ledger keys measured**; authenticity validation exists, not rerun for each entry here | Preserve ledger bytes; independently verify eligibility in migration |
| GitHub Pages is unlimited static hosting | **Incorrect**: 1 GB published site and soft 100 GB/month bandwidth [S2] | Explicit storage/traffic budgets |
| Public standard Actions minutes are free | **Verified**, subject to service/usage limits; storage/larger runners separate [S1, S3] | Keep batch compute; do not equate free with guaranteed capacity |
| Cloudflare Cron eliminates scheduling problem | **Not established**: cron exists; propagation can miss invocations; no five-minute event SLA established [S5] | Comparative soak test required |
| D1 free 5 GB is sufficient for multi-year database | **Misleading without per-database limit**: 500 MB per free DB, 5 GB account total [S6] | Keep hot facts small; do not pack all institutional data into one free D1 |
| SQLite/D1/Turso all single-writer | **Overgeneralized**: SQLite file locking is not a complete description of hosted services | Benchmark provider transaction/concurrency semantics |
| Full institution storage 1–5 GB immediately, 30–100+ GB later | **Not verified** by repository; current tracked footprint ~54 MB | Use workload-based projections in §8 |
| Autonomous research initiation impossible at zero cost | **Too broad**: `lab/agenda.py` already generates candidate questions and executes bounded deterministic explorations | Preserve and extend bounded autonomy; open-ended high-quality research still experimental |
| Film intelligence wholly not viable | **Overbroad first pass; second pass materially better** | Separate link discovery/catalogue, authorized evaluation and tracking |
| Seven departments weakly supportable | **Architecturally supportable as logical responsibilities**; not seven services or agents | Shared study registry and compute |
| Paid CFBD tier may help five-minute objective | **Capacity benefit verified**, timeliness/SLO unverified [S11] | Optional decision, not a guaranteed solution |
| Research must be deferred to fix reliability | **Prioritization justified; permanent scope reduction unnecessary** | Bound research resources and isolate publication while preserving expansion interfaces |

## 6. Complete Product Requirements And Traceability

The companion `Product-Requirements.csv` is the detailed requirement ledger. It maps the approved scope to data, dependencies, feasibility and acceptance. The following matrix is the architectural traceability index. **Support means the architecture provides a place for the capability; it does not imply available data, scientific validity or present implementation.**

Codes: **E** essential operational foundation; **P** existing functionality requiring preservation; **F** future intelligence capability; **X** experimental capability; **L** long-term accommodation. Architecture A can support future growth if storage/service boundaries are added; its limitations are latency, sustained compute and operational fragility, not an inability to represent research.

| Requirement Family | Class | Architecture A | Architecture B | Architecture C | Acceptance / Key Dependency |
|---|---|---|---|---|---|
| Rapid results, rankings, selections and records | E/P | Independent Actions facts lane; Pages timing remains | Independent Worker facts lane | Independent facts service from inception | Actual-event SLO and complete denominator |
| Schedules/standings, provisional states, reconciliation/corrections | E/P | Reuse reducers + revision files | Same reducer semantics + transactional state | Same imported reducers + event ledger | Conflicts, identity and out-of-order replay corpus |
| Permanent provenance, freshness and historical facts | E/P | Append-only archives + manifests | Hot relational facts + object history | Same with clean namespace | Restore and as-of replay |
| Team/player statistics, opponent adjustment, SOS, units and trends | P/F | Existing Python batch + structured exports | Same engines behind snapshot interfaces | Portable engine package | Coverage and numeric equivalence; expanded player coverage separately gated |
| Predictions/margins/matchups and explanations | P | Existing app and engine | Existing engine + reader adapter | Imported engine and preserved UI | Exact same-input numeric outputs |
| Conference/playoff/future season/program forecasts | P/F | Rule registry and additional batch studies | Season manifests + model registry | Same domain design | Historical/prospective backtests; no automatic methodology change |
| Competing models and immutable accountability | P/F | Git/archive with hashes | Insert-only ledger + independent backup | Same ledger contract | No postkickoff insertion masquerading as pregame |
| Schemes, tactics, positions and special teams expertise | F/L | Evidence tables and research pages | Evidence graph via relational edges | Same with dedicated modules | Cited evidence, ontology agreement, coverage limits |
| Coaching philosophies/trees/evolution/compatibility/adaptability | F/L | Batch studies; manual evidence initially | Shared temporal identity and claim store | Same | Attribution uncertainty and confounder analysis |
| Adaptive profiles for every FBS school | P/F | Snapshot profiles plus change events | Temporal profiles and investigations | Same | Detect→Investigate→Validate→Adapt→Forecast→Learn history |
| Recruiting/acquisition/development/utilization/retention | P/F | Historical import + study outputs | Player identity and episode tables | Same | Authorized longitudinal coverage, missingness and uncertainty |
| Portal and documented departure reasons | F | Evidence records, restricted fields | Temporal movement assertions | Same | No inferred motives; documented source/unknown |
| Draft, NFL performance and career longevity | F/L | Separate authorized import/adapters | Cross-league identity bridge | Same | Match precision, survivorship/censoring controls |
| Film discovery and authorized link catalogue | F/L | Metadata-only research exports | Rights-aware catalogue | Same | Rights per action; no unauthorized media acquisition |
| Authorized limited evaluation | X | Offline optional job | Isolated media job | Same | Consent/rights, expert-labelled accuracy corpus |
| Player tracking/full-game automated evaluation | X/L | External workload later | Pluggable compute/artifact store | Same | Licensing, compute budget and independent accuracy first |
| Seven research departments | F/L | Shared registry on Actions | Shared registry + bounded worker pools | Same | Every study has accountable domain and dependency graph |
| Hypothesis discovery, independent validation, contradictory/null findings | P/F/X | Existing lab generalized | Shared registry with reviewer separation | Same | Frozen protocol, audit trail, no holdout reuse labelled independent |
| Selective AI and institutional learning | F/X | Optional local/API adapter | Optional adapter outside essentials | Same | Budget/terms, cited extraction, deterministic validation |
| Five destinations, favorites, design, tables, explanations | P | Preserve current React | Preserve current React with adapters | Reuse approved components and styles | Feature parity, five widths, keyboard/accessibility/PWA |
| Searchable professional Research Center | P/F | Static full-text index + study exports | Same; server query only when scale needs it | Same | Search by team/person/topic/evidence/verdict/date; null results discoverable |
| Free accessibility, zero added recurring expense, portability | E/L | Strong initial cost fit; latency constraint | Conditional free-tier fit | Conditional free-tier fit + more migration effort | Usage guardrails and provider exit rehearsal |

Missing engineering requirements added to the ledger: idempotent ingestion, explicit season/year identity, temporal membership, source-rights actions, schema negotiation, public verification, open-session refresh, storage/compute budgets, security/least privilege, accessibility, cross-provider export, incident recovery, independent backup and correction propagation. These support the approved scope; they do not replace it.

## 7. Technology And Infrastructure Verification

These are public documented allowances as retrieved, not verified account entitlements or permanent promises. No account was created. Avoid a stack containing every provider below; alternatives are compared to select one transactional store and one archival approach.

| Technology | Current Cost / Allowances | Execution / Scheduling | Portability, Recovery, Security And Maintenance | Decision |
|---|---|---|---|---|
| GitHub Actions | Standard public-repo runners free; larger runners and storage governed separately [S1] | Cron minimum 5 minutes; starts can delay/drop [S3]; runtime/concurrency limits [S4] | Code portable; runner state ephemeral; artifacts expire; scoped workflow tokens and pinned actions required | Keep CI and batch Python; avoid sole live service dependency |
| GitHub Pages | Free public hosting; 1 GB site, soft 100 GB/month; custom Actions exempt from 10 builds/hour limit [S2] | Artifact deployments and propagation have no demonstrated minute SLO here | Static output highly portable; cannot independently mutate facts without deployment; no backend credentials | Keep production until accepted replacement; viable shell host |
| Cloudflare Pages | Free 500 builds/month, one concurrent build, 20-minute timeout; 20,000 files, 25 MiB/file [S7] | Build/deploy platform, not the essential-facts timer | Standard static assets portable; deploy retention finite; separate data updates from builds | Candidate shell host, not per-fact rebuild target |
| Workers | Free 100,000 requests/day, 10 ms CPU, 128 MB; paid starts $5/month [S5] | Cron supports minute schedules; propagation up to 15 minutes. Free cron also 10 ms CPU; network waiting excluded from CPU | Lightweight fetch/validate/publish must be profiled; credentials server-side; deployment version rollback; rewrite only thin runtime adapter | Candidate live runtime, conditional on CPU and source fanout experiment |
| D1 | Free 5 million rows read/day, 100,000 written/day, 5 GB account; 500 MB/free DB [S6] | Not a scheduler or Python engine; indexed transactional workload | SQLite-style schema/export; hosted APIs not identical to SQLite. 7-day free Time Travel; independent exports still necessary; Worker-only writes and primary/session consistency | Preferred provisional hot store if experiment passes |
| R2 Standard | 10 GB-month, 1M Class A and 10M Class B monthly free; thereafter $0.015/GB-month, $4.50/M A, $0.36/M B; egress free [S8] | Storage only; operations and billing not unlimited | S3-compatible subset; encrypted private raw bucket and public derived artifacts separate; content-addressed snapshots and independent copies | Candidate archive; verify billing activation/caps before account setup |
| Local SQLite | No service bill; uses existing disk/CPU | No hosted scheduling; one writer per file | Public-domain engine, portable file/export, Python built-in; online backup/VACUUM INTO; never copy a live WAL DB blindly [S9] | Excellent offline cache and migration harness; not an always-on service on ephemeral runners |
| DuckDB + Parquet | Local open-source engine/format; compute/storage still needed | Batch analytical scans; not transactional facts server | SQL reads/writes compressed columnar files, predicate/projection pushdown; portable partitions, checksums, schema migrations [S10] | Adopt analytical interface after benchmark, not because current data is large |
| PostgreSQL | Open-source software; hosting/admin/backups cost resources | Server execution, not free hardware | Strong transactions/multiple writers; standard dumps and WAL recovery; TLS, roles, patching required [S12] | Long-term exit/scale target; self-hosting not minimal-maintenance today |
| Supabase | Free 2 active projects, 500 MB DB, 1 GB file storage, 5 GB egress plus cached allowance; pauses after inactivity; Pro from $25/month [S13] | Separate edge execution quotas; DB alone does not solve live acquisition | Postgres portable; free users need own exports; RLS/service key separation; more features than current facts lane needs | Good future authenticated collaboration option; not preferred essential free backbone |
| Neon | Free 100 projects, 100 CU-hours/project/month, 1 GB/project; pricing lists paid compute $0.106/CU-hour and storage $0.35/GB-month [S14] | Scale-to-zero cold activation; do not shard to simulate unlimited capacity | Postgres export; finite provider restore window; verify egress, retention and account totals before commitment | Serious Postgres alternative if D1 semantics/size fail; no present need for second DB |
| Turso | Free 100 DBs, 5 GB, 500M monthly row reads, 10M writes, 3 GB sync, 1-day PITR [S15] | Hosted SQLite-family runtime, no independent acquisition scheduler | SQL/export portability with provider features; credentials, sync/replica consistency, PITR/export test required | Alternative to D1; extra vendor not justified without measured advantage |
| Existing local computer | No new subscription; electricity, storage and uptime not free in economic terms | Owner machine cannot be assumed always on | Useful optional studies/backups; hardware not inspected; do not turn Andy into daily operator | Optional compute; never essential publication dependency |
| Open-source AI (`llama.cpp`) | Runtime open source; model weights have separate licenses and RAM/storage requirements [S16] | CPU inference possible, throughput/hardware unknown | Isolated batch extraction/summarization, no automatic factual authority | Experiment only; existing devices not assumed capable |
| Workers AI | 10,000 neurons/day free; selected models require paid billing; over-free paid usage model-specific [S17] | Quota and availability limited; not arbitrary unlimited research | Model/terms/quality assessment and output citation tests required | Optional future free-tier test; not essential or enabled |

Security baseline for all candidates: private raw-source storage, public derived read models, no browser credentials, strict write authentication, narrow tokens, branch/environment isolation, secrets rotation, bounded payloads, SQL parameters, rate limits, dependency integrity, audit records and backups outside the primary account. AI consumes only approved evidence and has no direct production write privileges. Public source text can contain hostile instructions; treat it as data. User favorites can remain client-side; avoid unnecessary accounts and private player information.

Important service nuance: D1 pricing and limits pages disagree on the paid maximum database count at this retrieval (100,000 included versus a higher maximum). It is immaterial to one proposed facts database, but illustrates why limits are not inferred from marketing. Turso's page presents multiple billing periods; the displayed $4.99 paid tier is not used as a guaranteed month-to-month quote. Neon detailed egress/account-wide/storage/restore limits require a final exact plan check; no extrapolation from 100 projects to 100 GB available for this one dataset is made.

## 8. Data And Knowledge Architecture

### 8.1 Recommended Storage Roles

Use a hybrid by responsibility, not five databases:

1. **Transactional catalogue/hot facts:** canonical entities, source rights, event observations, accepted current facts, revision pointers, study registry and job/outbox state in one relational service. D1 candidate; SQLite offline reference implementation; PostgreSQL escape route.
2. **Immutable history:** content-addressed permitted source receipts, normalized historical datasets, issued forecasts, study inputs/results and evidence in object files. Private raw and public derived storage separated. SQL facts record hashes and paths, not giant JSON blobs.
3. **Analytical materializations:** partitioned Parquet by season/domain/provider, queried in batch through DuckDB or existing Python. Keep JSON where size/usage makes it simpler; convert for query benefits after measurement.
4. **Frontend contracts:** compact versioned JSON snapshots, consistent manifest, source/freshness/confidence labels. Public clients do not query raw provider stores or unrestricted SQL.
5. **Code, methods and policy:** GitHub remains authoritative for versioned implementation, methodology decisions, schema migrations, season rule packages and source policy review. Institutional knowledge also has durable exports, so losing a running service does not lose conclusions.

### 8.2 Canonical And Temporal Model

| Entity / Record | Required Fields And Invariants |
|---|---|
| `school`, `person`, `provider_identity`, `alias` | Internal stable ID; provider ID; names with valid dates; match evidence; unresolved links held separately. No name-only player joins |
| `season`, `membership`, `competition_rules` | Football season ID separate from calendar year; FBS/conference membership intervals; rules effective dates/hash; source receipt and approval |
| `game`, `game_observation`, `accepted_game_revision` | Stable internal game ID, external IDs, participants/site/kickoff revisions; raw observation receipt; accepted status; correction/supersession links |
| `ranking_release`, `selection_release` | Publisher, release identity, actual release timestamp or uncertainty interval, whole ordered field, authority, source and content hash |
| `roster_episode`, `coach_assignment`, `recruitment`, `transfer_event` | Person/school/role, valid/observed dates, confidence, provenance; interim/shared coaching and multiple transfers supported |
| `departure_reason_assertion` | Explicit attributed public statement, evidence scope and uncertainty; absence means unknown. No guessed motives |
| `player_game_stat`, `team_game_stat`, `career_outcome` | Definition/unit/method/provider/season, identity mapping, observed dates; missing distinct from zero; later NFL outcomes include observation cutoff and censoring |
| `prediction_issue`, `model_version`, `evaluation_run` | Immutable issue ID; game, model hash, inputs hash, source/as-of/issue/kickoff times, values; evaluation outcome revision separate from issued forecast |
| `study`, `protocol_version`, `research_run`, `finding_version` | Department responsibility, question, preregistration hash, training/test boundaries, compute receipt, findings/contradictions/nulls, reviewer and supersession |
| `evidence`, `claim_edge`, `rights_grant` | Source URI, retrieval/publication time, provenance family, permitted actions/retention/expiry; supports/refutes/qualifies relation; link versus retained text distinction |
| `publication_manifest`, `outbox`, `public_receipt` | Monotonic revision, per-file hashes, minimum reader schema, dependencies, atomic active pointer, public verification and retry state |

Use both **valid time** (when a fact applies in football) and **observed/recorded time** (when the institution knew it). Preserve original assertions and corrected versions. Reconstruct “known before kickoff” without accidentally including a later correction. Never change historical forecast inputs or values to match corrected outcomes. Evaluate against a named outcome revision and retain earlier scorecards when corrections change evaluation.

Identity merges need reviewable mapping history and reversal, especially recruiting names, duplicate players, transfers and changed school names. Unknown or ambiguous identities remain quarantined. Coaching and program-development research must distinguish selection effects, prior talent, staff overlap, injuries, schedule and survivorship; association does not establish individual coaching causation.

Research knowledge can begin with relational claims/evidence edges plus full-text search. A graph database or vector store is not required. Add embeddings only if measured retrieval quality improves and cost/rights permit; authoritative retrieval must show exact supporting records and contradictory findings. No free-text AI summary becomes an accepted fact by itself.

### 8.3 Retention, Storage And Computing Estimates

All projections below are scenarios, not measured compression benchmarks. Baseline is **0.054 GB current tracked content**, rounded. Excludes private stores, full git history, media bytes and provider data not retained. Use decimal GB consistently. Annual additions assume 1,000 FBS-involving games, 180 plays/game and 3 models; scale linearly for larger populations.

| Annual Increment | Lean Data Institution | Expanded Non-Film Institution | Explicit Assumption |
|---|---:|---:|---|
| Facts, identities, roster/recruiting/coach/NFL assertions | 0.02 GB | 0.10 GB | 50k–250k new/changed records at 400 bytes stored average |
| Team/player/game statistics | 0.02 GB | 0.10 GB | 100k–500k records at 200 bytes compressed average |
| Play-by-play | 0.018 GB | 0.072 GB | 180k plays × 100–400 bytes stored |
| Predictions and input manifests | 0.006 GB | 0.060 GB | 1,000×3×1–10 issues×2 KB; input blobs deduplicated |
| Research protocols/results/evidence metadata/text permitted | 0.020 GB | 0.200 GB | 1k–10k items/year ×20 KB average |
| Operational logs/revision history after compaction | 0.030 GB | 0.300 GB | 30–300 MB/year; avoid forever storing every full snapshot |
| Subtotal | 0.114 GB | 0.832 GB | No film, no large raw full-response copies |
| Allowance ×2 | **0.228 GB/year** | **1.664 GB/year** | Indexes, corrections, schema growth and retained materializations |

| Horizon From Current Baseline | Lean Primary | Expanded Primary | With One Full Independent Copy |
|---|---:|---:|---:|
| 1 year | 0.282 GB | 1.718 GB | 0.564–3.436 GB |
| 5 years | 1.194 GB | 8.374 GB | 2.388–16.748 GB |
| 10 years | 2.334 GB | 16.694 GB | 4.668–33.388 GB |

These are smaller than Grok's preliminary estimates under explicit compact-data assumptions. They can be exceeded dramatically. Retaining a 1 MB complete response every 2 minutes over 115 active hours/month adds 3.45 GB in that month before other data. At 5 Mbps, four hours of video is about 9 GB/game; 1,000 games is about 9 TB/year. Store changed normalized rows and deduplicated evidence rather than redundant full snapshots; retain source bytes only where permitted and necessary for reproducibility. Existing ten-season archives are already in the measured baseline; a new historical backfill adds its own acquisition/storage budget.

Hot relational facts should target <100 MB initially and remain below 250 MB before review on free D1; archive cold observations to files with queryable references. This is an engineering target, not a measured DB size. A 5 GB account allowance does not solve the 500 MB single-database limit. Do not shard by season solely to evade limits; use clear lifecycle partitions and restore/query tests.

Compute planning: 1000 games×10,000 simulation draws is not a valid runtime model of the existing CFP engine; it samples remaining season/bracket states. Preserve actual algorithm complexity and benchmark exact workloads. Initial allowances: daily/current analytics 1–5 runner minutes per batch as a planning hypothesis; 4 batches/hour over 115 hours gives 460–2300 runner minutes/month. Research 20 jobs/month×15 minutes gives 300 runner minutes/month. These are budgeting inputs only, not measured runtimes. Five- and ten-year research cannot be projected honestly by linear file size; annual partitions, cached features, bounded study selection and runtime budgets avoid rerunning all history on every fact update. Reassess with POC measured CPU/RAM/time and growth scenarios.

## 9. Research, Autonomy And Seven Departments

### 9.1 Shared Institutional Infrastructure

The seven departments are **responsibility tags and expertise standards**, not deployment units. One study can have a primary department and several contributing departments. All share identity/provenance, registry, dataset catalogues, compute scheduler, evidence store, review queue and public Research Center.

| Department | Initial Useful Work | Additional Dependencies |
|---|---|---|
| Statistical Data Research | Data quality, opponent adjustment, sustainability and historical comparisons | Coverage/definitions and reproducible transforms |
| Scheme Intelligence | Cited taxonomy, coaching statements, statistical style signatures | Expert-labelled tactical evidence; style proxy is not proven scheme |
| Player Evaluation | Position-specific metrics and utilization context | Playing time, role, competition, identity and uncertainty |
| Football History And Evolution | Rule/style/coaching evolution and historical chronology | Authorized archives and source triangulation |
| Team And Coaching Intelligence | Change detection, staff history, adaptability studies | Temporal staff/personnel data; causal caution |
| Predictive Research | Frozen baselines, challengers, calibration and prospective validation | Immutable predictions and fresh evaluation cohorts |
| Recruiting And Talent Development | Acquisition, retention, progression, transfer and NFL linkage | Longitudinal identities, coverage and right-censoring |

Proposed study lifecycle: proposed → designed → preregistered → queued → executed → validated/rejected/inconclusive → published → challenged/superseded. Preserve failed runs, null findings and contradictions. A result cannot be “independently confirmed” merely because a second script or model repeats the same reused holdout. Independent validation requires locked hypotheses and genuinely fresh evidence or a separately designed replication with declared dependence.

The current lab already has 15 registered study files, deterministic receipts, evidence-level labels, an agenda generator and five exploratory executor templates. Its agenda schedules only training-season exploration and limits work/attempts. This is a credible reusable institution core, not an empty aspiration.

### 9.2 Feasibility By Autonomy Level

| Level | Feasibility At Zero Added Recurring Cost | Limits |
|---|---|---|
| Scheduled deterministic processing | **Verified feasible as implementation and existing CI pattern** | Not proof of never-missed production schedules |
| Conditional jobs triggered by changes | **Verified implementation** | Need idempotency/resource isolation and observed reliability |
| Automated bounded hypothesis generation | **Verified implementation** in `lab/agenda.py` | Templates/data-limited, not unrestricted scientific creativity |
| Original statistical investigations | **Conditionally feasible** using existing data/compute | Data quality, multiple testing and reused holdouts |
| AI-assisted extraction/synthesis | **Conditionally feasible / experimental quality** | Local hardware unknown; free APIs capped; terms/model licenses; all claims validated |
| Autonomous open-ended research initiation | **Experimental** | Needs useful-question and evidence-quality evaluation; not ruled out merely by lack of paid AI |
| Adaptive institutional learning | **Conditionally feasible for accumulating versioned evidence; experimental for automatic generalization** | Detect drift, investigate, record learning; cannot silently change protected models |
| Automatic incumbent model promotion | **Not authorized** | Owner decision required even if evidence improves |

Resource scheduler prioritizes essential acquisition/publication, then corrections/enrichment, then research. It uses separate queues and explicit CPU/API/storage limits, retries and dead letters. Research may wait; essential publication must not await a research lock or completion. Deterministic study generation, SQL analysis, change-point candidates, falsification searches, null-result retention and document indexing do not inherently require LLM spending.

Minimal routine owner involvement is achievable as a target for routine retries/reconciliation/health reporting, not as a promise that software, source permissions and infrastructure require no ongoing stewardship. Source disputes, new methodology, paid commitments, security incidents and provider exits remain strategic exceptions.

## 10. Independent Publication And Reliability Architecture

### 10.1 Essential Contract And State Boundaries

Essential facts comprise verified identities, schedules, final/provisional results, records, standings, official polls and selections. Publish a **Facts Revision** independently of **Analytics Revision**, **Research Revision** and **Application Release**. Each derived dataset names its input facts revision; if stale, retain it with a visible timestamp/“Update Pending” rather than pairing it as current. A result can publish while predictions await recomputation. The incumbent remains unchanged.

Proposed flow:

```mermaid
flowchart TD
  Sources["Authorized Sources"] --> Inbox["Immutable Observation Inbox"]
  Inbox --> Validation["Identity, Rights And Fact Validation"]
  Validation --> Reconcile["Reconciliation And Current Facts"]
  Validation --> Quarantine["Conflict Or Invalid Evidence"]
  Reconcile --> Outbox["Transactional Publication Outbox"]
  Outbox --> Manifest["Versioned Public Manifest"]
  Manifest --> Reader["Accepted App Reader"]
  Reader --> Receipt["Public Content Verification"]
  Reconcile --> Derived["Independent Analytics And Research"]
  Derived --> Manifest
```

Avoid a distributed transaction across SQL and object storage. Write immutable snapshot objects first, verify their hashes and availability, then transactionally advance one active manifest pointer in the facts service, conditional on expected previous revision. On failure before pointer change, old content remains active. Retry outbox entries idempotently. The active manifest points only to complete objects. Event corrections advance semantic revisions; source time and authority decide reconciliation, not merely which HTTP request finishes last.

Per-object snapshots may be split by season/team; one manifest binds their versions. The app loads the manifest and exact immutable URLs, rejects hash/schema mismatch and keeps a coherent prior snapshot with a clear status. A newer publication superseding a verifier is not itself a failure: compare requested revision lineage and actual changed facts, not solely equality of a single deployment marker.

Do not use an eventually consistent KV pointer as an assumed globally atomic coordinator. Candidate D1 primary/session-backed pointer reads and object availability must be tested [S6]. If Cloudflare is unavailable, already delivered static content remains readable where possible. A cross-provider fallback must state its revision and staleness; it is not automatically equally fresh.

### 10.2 Safe Publication Gates

Required data-specific gates: known participant/game identities; authorized source/action; valid finite scores and legal status transitions; final evidence rather than estimated finish; correct poll population/order; no older overwrite; correction policy; no postkickoff forecast rewriting; whole-release atomic rankings; schema compatibility; cross-file input hashes; source/freshness/status metadata. Deep schemas should reject booleans-as-numbers, impossible times, duplicate identities and unsupported fields where appropriate.

Code and reader releases keep full numeric regression, browser/accessibility/PWA and design acceptance. Facts publishing uses the previously accepted reader contract and targeted validation. Essential reader compatibility can be checked offline and with a very small contract rendering check; the entire research/product interaction suite is not in its critical path.

### 10.3 Actual-Event SLO

Keep the objective unchanged: **at least 95% of completed FBS-involving games and official ranking releases publicly available within 300 seconds of the actual event**. Report games, AP, Coaches, CFP rankings and selections separately as well as combined, so a large game count cannot hide total poll failure.

Record `event_at` or `[event_earliest,event_latest]`, publisher release time, provider first-availability, detection, validation completion, durable acceptance, manifest activation, ordinary public HTTP observation and app reader observation. Every timestamp carries source, precision and clock provenance. Planned release time is not actual release time; kickoff plus four hours is an alerting proxy only. Unknown event times remain in coverage reporting and cannot count as proven successes. For uncertain event time, conservatively test `public_at - event_earliest <= 300`; otherwise label indeterminate or known late.

Latency = source delay + polling/detection + queueing + validation + publication + cache/reader observation. Example design budget (not measurement): 90+60+15+30+30+30=255 seconds, leaving 45 seconds contingency. A provider delay over 300 seconds cannot be repaired downstream. A five-minute polling interval has almost no publication margin for the slowest events. Poll on active windows at ≤60 seconds only when authorized capacity permits, batch games by date/season type, cache unchanged inputs, and use source push/webhooks only if genuinely available and permitted.

Measurement must probe ordinary cache paths, foreground mobile/PWA sessions and at least two external vantage points where available. Cache-busting alone can establish origin visibility while fans still see stale data. Add periodic manifest refresh and visibility/foreground refresh; avoid fetching every large file every minute.

Acceptance proposal: at least 100 completed games across ordinary Saturdays, Thursday/Friday, simultaneous finals, overtime, mixed postseason and ranking windows; at least six actual ranking releases including each publisher category and a selection event when available. Report the point estimate and confidence interval, unknown timestamp coverage, misses/outages and component latency. At n=100, a 95/100 result is only a 95% point estimate, not strong statistical proof that the underlying rate exceeds 95%. Insufficient calendar opportunity cannot be replaced by synthetic replay. Define a season-long rolling SLO and warn earlier on smaller windows; never exclude outages to inflate it.

### 10.4 Recovery, Rollback And Alerting

Use bounded exponential retry for transient network/storage errors, terminal handling for superseded observations, quarantine for conflicting/invalid facts, and a dead-letter queue for repeated deterministic failures. Replay accepted facts through an outbox without reacquisition. A compatibility incident can roll back the app independently while retaining current facts through the last mutually supported schema. Never roll back a score to an old result simply to restore a UI version. If unsafe data escaped, publish an explicit corrected revision and retain the faulty record privately for audit.

Monitor due-event backlog age, source lag, quota remaining, publication head age, failed outbox rows, confirmed correction lag, public hashes, open-session freshness and backup age. Health reporting must not redeploy facts merely because an alert changes. A public freshness status should show both data age and current monitoring observation, never present an old deployed heartbeat as current. Escalate actionable persistent exceptions, not every transient retry.

## 11. Three Candidate Foundations

### Architecture A — Modernized Existing Foundation

```mermaid
flowchart TD
  Source["Authorized Sources"] --> Watcher["Actions Watcher And Acquisition"]
  Watcher --> Facts["Facts-Only Validation And Commit"]
  Facts --> Publish["Dedicated Pages Data Publication"]
  Shell["Accepted React App Artifact"] --> Publish
  Publish --> Verify["Public Facts Verification"]
  Facts --> Batch["Independent Python Analytics"]
  Batch --> Archive["Structured History And Study Registry"]
  Code["Code CI And Browser Acceptance"] --> Shell
```

**Responsibilities/stack:** GitHub for code, Actions for watcher and compute, current React/Vite shell, independent facts publishing workflow with narrow validation, JSON manifest/SQLite exports, compressed historical files. Optional object archive later; no new service account required for its initial form.

**Isolation:** facts update uses accepted shell and its contract. Analytics/research failures retain old analytical datasets. A GitHub outage or queue still affects the whole runtime. An artifact-dependent publisher must retain an explicit known-good shell beyond ephemeral artifact expiration or rebuild from pinned dependencies outside the critical path.

**Security/recovery:** existing scoped workflow tokens, protected code release, validated data-only writer, immutable archive manifests; current-data-safe application rollback. Private raw storage remains separately required.

**Resources/cost:** $0 additional recurring under current public runner arrangement and allowances; do not call Pages unlimited. Long-lived watcher hours/queues and simultaneous CI remain bottlenecks. Maintenance estimate after stabilization 2–6 engineer hours/month plus incidents, a judgment estimate rather than a service commitment.

**Migration/portability:** lowest migration burden; preserve JSON readers and engines. Estimated 2–4 engineer weeks after proofs for meaningful boundary work, broad uncertainty. Static output and Python portable. Five-to-ten-year suitability acceptable for low-frequency institution research and modest audience if structured history is introduced; weakest candidate for strict event latency and minimal incident intervention.

**Major risks:** critical platform remains shared; fast path drifts back into full-build dependency; artifact expiry; state commits contention; source quota unchanged. Complete vision can be represented, but large film/AI/longitudinal workloads would need future external compute/storage.

### Architecture B — Incremental Reconstruction (Recommended)

```mermaid
flowchart TD
  Source["Authorized Source Adapters"] --> Live["Lightweight Worker Scheduler And Validator"]
  Live --> Hot["D1 Hot Facts And Outbox"]
  Hot --> Public["Versioned JSON Publication Service"]
  Public --> App["Preserved React App"]
  Hot --> Archive["Private And Public Object Archives"]
  Archive --> Jobs["GitHub Python Analytics And Research"]
  Jobs --> Results["Versioned Analytical Results"]
  Results --> Public
  Git["GitHub Code And Full Release CI"] --> App
```

**Responsibilities/stack:** preserve app on Pages initially; add a Worker facts endpoint and minute scheduler only after nonproduction CPU/source tests. D1 candidate for hot facts/outbox/pointer; R2 for permitted immutable history; Python engine/lab stay on standard Actions or optional local batch. DuckDB/Parquet serve historical queries. No separate Supabase/Neon/Turso unless D1 fails a documented requirement.

**Boundaries/data flow:** accepted source observations→fact reducer→transactional accepted revision/outbox→immutable JSON snapshots→active pointer→client. The analytics job consumes a frozen facts snapshot asynchronously and publishes a separate derived revision. Research gets only allowed data and an independent budget. Code CI does not run on every score update.

**Isolation:** live facts can continue while GitHub build/research is down, provided source authorization/credentials and facts service are available. Cloudflare is a new facts-service failure domain, so retain independent permitted exports and a stale-but-readable static fallback. Do not claim multi-cloud high availability from backups alone.

**Security/recovery:** public read-only endpoint; narrow acquisition/write secrets; private raw bucket; transactional outbox; application compatibility policy; cross-provider backup plus restore rehearsal. A compromised research job cannot directly promote a model or update essential facts.

**Resources/cost:** conditional $0 initial service consumption within free allowances, not perpetual $0 or proven CPU fit. Ten-millisecond Worker CPU could invalidate national feed parsing or require more tightly bounded adapters; 50 subrequests and six simultaneous outbound connections preclude blindly moving the whole existing official-feed scan to one invocation. Partition scheduled acquisition tasks, but account for calls/CPU and coordination. Optional Workers paid $5/month provides headroom; CFBD paid separately. Maintenance planning 3–8 engineer hours/month initially, target 2–4 after stabilization, plus incidents; estimates unvalidated.

**Migration:** incrementally switch one contract/domain at a time, shadow compare, then owner-approved cutover. ~4–8 engineer weeks after successful proofs for essential boundary, archives, compatibility, recovery and acceptance instrumentation; no calendar guarantee and excludes waiting for live releases/permissions. Portability strong if domain logic remains Python/portable SQL and provider code is thin. D1-specific transactions/sessions must be tested for Postgres export semantics rather than presumed identical.

**Five-to-ten-year suitability:** best balance of retained scientific value, independent essentials, durable history and gradual growth. More services than A but bounded to one live runtime, one hot database and one archive. Storage/compute evolve without replacing the institution's methods or UX.

### Architecture C — New Foundation Alongside Production

```mermaid
flowchart TD
  Existing["Existing Production Unchanged"] --> Compare["Independent Parity And Reliability Review"]
  Source["Authorized Sources Or Shared Immutable Inputs"] --> New["New Modular Facts Service"]
  New --> Store["Relational Catalogue And Object History"]
  Store --> Engines["Imported Incumbent Engines And Shared Research"]
  Store --> API["Versioned Public Read Models"]
  Engines --> API
  API --> Reused["Reused Approved React Components"]
  Reused --> Compare
  Compare --> Approval["Owner-Approved Cutover Or Retain Existing"]
```

**Responsibilities/stack:** clean namespaces/modules for facts, identity, model registry, studies/evidence, publication and app adapters. The concrete minimal hosting choice is the same conditional Workers/D1/R2 + Actions stack as B; PostgreSQL is an alternative hot store if transaction/size needs justify it. A new foundation does not require a new frontend framework or rewritten mathematical engine.

**Data flow/isolation/security:** new pipeline independently ingests approved shared immutable source snapshots and later live observations; primary facts writer remains singular after cutover. During shadowing, avoid doubling CFBD requests by sharing an approved acquisition inbox; independent consumers compare state. If true independent-source validation is needed, give it a separate explicit budget and provenance. Boundaries, credentials and rollback as B, with separate environments and domains for shadow operation.

**Resources/cost:** same eventual free-tier hypotheses as B, but parallel operation increases storage, requests, human maintenance and drift risk. ~$0 only while combined usage fits and account setup imposes no paid commitment; optional $5–$10/month scenarios below. Planning 8–16+ engineer weeks after proofs to reach actual parity/restore/SLO acceptance; 4–10 hours/month dual-system oversight during transition. These are estimates, not verified quotations or autonomous delivery promises.

**Migration/portability:** high risk of missed legacy behavior, timestamp drift and two competing truths; strongest opportunity to remove fixture dependencies and historical version policy clutter. Require automated parity catalogue and independent acceptance before public switch. Keep old production usable until transition approval. Long-term support can be excellent, but cleaner directories do not outperform B unless the same contracts, measurements and operational limits are satisfied.

### 11.4 Decision Comparison

| Criterion | A | B | C |
|---|---|---|---|
| Preserve validated methods/UX | Strong | Strong | Strong only with disciplined reuse |
| Remove research/browser gate from facts | Achievable | Achievable with runtime boundary | Achievable with runtime boundary |
| Independence from Actions availability for facts | Weak | Stronger, conditional | Stronger, conditional |
| Zero added recurring cost | Best initial fit | Conditional | Conditional; duplicate resource use |
| Multi-season institutional data | Requires explicit redesign | Native target boundary | Native target boundary |
| Operational complexity | Fewer vendors; complex workflow runtime | Moderate and bounded | Highest during transition |
| Historical migration risk | Low | Moderate | High |
| Five-minute actual-event objective | Unproven; platform limits | Unproven; best hypothesis to test | Same limits as B |
| Five-to-ten-year expandability | Possible with later extraction | Strong incremental path | Strong but greater upfront risk |

Recommendation favors **B because it isolates the proven failure mechanism while preserving working assets**, not because it is the smallest task or the newest stack. Use a small parallel C-style proving ground for B's replacement modules. If POC shows Cloudflare free CPU or source access cannot meet requirements, retain A temporarily and evaluate a thin alternate runtime/Postgres option rather than pretending that a rewrite solves the constraint.

## 12. Financial And Resource Sustainability

### 12.1 Peak Source Capacity

At one batched status request per minute over 115 active hours, detection alone consumes **6,900 calls/month**; at two minutes, **3,450**; at five minutes, **1,380**. This assumes one season-type batch and excludes publication, ranking checks, statistics, retries and offseason work. Therefore the current 1,000-call allowance cannot sustain these comprehensive CFBD-only scenarios. The existing `SUSTAINABLE-ACQUISITION.md` model budgets November at 5,735 calls for two-minute operation with broader work/contingency, or 4,136 at three minutes. Those are retained planning calculations, not actual measured consumption and not a new provider entitlement check.

Authorized official feeds can reduce CFBD detection demand but have incomplete known coverage and unmeasured release latency. A single game final announced late cannot meet five minutes merely by scanning more frequently. AP/Coaches/CFP acquisition permissions and actual availability must be evaluated separately. “Use ESPN” is not an authorized architecture; the current code/registry keeps restricted adapters disabled pending permission.

### 12.2 Illustrative Operating Envelopes

| Workload | Resource Envelope | Zero-Cost Outlook |
|---|---|---|
| Lightweight scheduler | 1 invocation/minute = 1,440/day | Within Workers request count, CPU/fanout remains untested |
| Audience | 2,000 visitors/day×5 data fetches = 10,000 requests/day; + scheduler = 11,440 | Within 100k/day; 20,000×5 exceeds it with scheduler. No measured traffic assumed |
| Hot database | 10,000 writes/peak day, indexed reads/materialized snapshots | Under D1 row allowances if indexes/extra writes/scans accounted for; 100k-write limit is rows, not requests |
| Historical archives | §8 lean 10-year primary ~2.3 GB; expanded ~16.7 GB | Lean can fit R2 free; expanded exceeds 10 GB even before copies |
| Statistical/simulation batches | Existing public standard Actions, pinned engine and snapshot | Plausible zero incremental cash; no timing SLA; profile before capacity commitment |
| Research | 20 bounded 15-minute jobs/month as initial planning allowance | Feasible if provider input reuse and standard runner policy permit; not continuous general AI |
| Film link catalogue | 10,000 metadata entries×2 KB ≈20 MB | Storage feasible; automated discovery rights remain source-specific |
| Authorized limited video | 10×4-hour games at 5 Mbps ≈90 GB | Beyond free archive and substantial processing; separate approval/resources |
| National full-game video | ~9 TB/year under example assumptions | Not currently viable at zero recurring cost |
| Backup | One independent full copy plus event journals | Must identify actual permitted private destination/quota; not established merely by R2 retention |

Static app asset requests can avoid Worker execution by delivery configuration. Request estimates count data calls conservatively rather than assuming CDN caching makes them free. Publish small manifests, load team-specific details on demand, and use content-addressed long-lived immutable assets. R2 operations and D1 queries can be driven by traffic unexpectedly; rate limits and usage alerts are required. A spending alert is not a hard spending cap, and a Workers cap does not automatically cap every storage product.

### 12.3 Optional Owner Decisions, None Authorized

| Option | Estimated Added Recurring Cost | Concrete Benefit | Does Not Resolve |
|---|---:|---|---|
| CFBD Tier 1 | $1/month; $12/year if continuous | 5,000 calls and live scoreboard entitlement [S11] | Two-minute retained peak budget exceeds allowance; no timeliness SLA |
| CFBD Tier 2 | $5/month; $60/year | 30,000 calls; room for assumed peak and live PBP entitlement [S11] | Publication architecture, source lag, identity, scientific validity |
| Workers Paid | Minimum $5/month; $60/year | More CPU/request headroom and included usage [S5] | Source rights/latency and correct implementation |
| Tier 2 + Workers Paid | Minimum ~$10/month; ~$120/year before overages/tax | Removes two capacity bottlenecks under tested workloads | No automatic 95% guarantee |
| R2 expanded archive | At ~17 GB primary, roughly $0.105/month storage above 10 GB before rounding, operations and backups | Retain compact ten-year expanded scenario | Independent backup, film costs; not an exact invoice |
| Managed Postgres paid | Supabase from $25/month, or Neon usage-based | Capacity/support/operational conveniences | Not needed merely because “permanent institution” sounds large |

Current requirement remains **zero added recurring expenses**. A no-expense pilot is reasonable. A binding zero-expense commitment for every approved future capability over ten years is unsupported. Preserve the vision and record which expansion triggers a resource decision. Do not solve free limits by unauthorized multiple accounts or hiding operating costs in Andy's daily time.

## 13. Film And Visual Intelligence

| Capability | Classification | Practical Boundary |
|---|---|---|
| Official footage discovery | Conditionally feasible | Approved feeds/pages/manual discovery with action-specific permission |
| Authorized link catalogue | Verified feasible as storage/design; source authorization conditional | URL/title/publisher/date/game/rights metadata; do not assume thumbnail/transcript retention permitted |
| Coaching presentation research | Conditionally feasible | Cited text, permitted presentation notes and expert review |
| Tactical/statistical integration | Conditionally feasible | Link evidence to games/plays/personnel; distinguish demonstrated scheme from proxy signature |
| Limited authorized film evaluation | Experimental | Explicit acquisition/processing rights and small labelled validation set |
| Automated player tracking | Experimental technique; not currently viable for national production under current constraints | Camera cuts, occlusion, jersey identity, field calibration, labels, compute and rights |
| Automated full-game evaluation | Not currently viable at zero added recurring expense with present evidence | No validated position-specific national evaluator or licensed corpus/compute established |

Catalogue rights separately for linking, embed, metadata cache, transcript, download, processing, retention, derivative publication and redistribution. An official upload does not grant all of these. YouTube API policy places distinct restrictions on audiovisual acquisition/caching; an approved API integration is not a download license [S18]. A link-only corpus should contain no video bytes or copied transcript unless specifically authorized. Coaching-tree and tactical text research can proceed without waiting for automated film processing.

## 14. Foundational Proofs Of Concept — Executable Designs

**Status: planned, not executed.** These experiments require a separate authorization before repository changes, new accounts, substantial workloads or production interaction. Commands describe a future isolated experiment workspace; `harness.py` is a specified implementation deliverable, not an existing tested program. The companion JSON protocols specify receipt requirements, and `experiments/evaluate_receipt.py` provides an executable acceptance specification for P1–P8: `python experiments/evaluate_receipt.py --receipt genuine-receipt.json`. It reads real measurements, fails closed on missing evidence and never runs services or experiments. Its syntax was parsed; no experiment receipt was evaluated and no experiment result is claimed. The operational harnesses still need implementation according to the designs below. No placeholder command is represented as already runnable against production.

Execute the invalidating experiments first: **P2 scheduling/source timing, P1 essential isolation, P4 exact engine portability**, then P3/P6/P7/P5/P8 as dependencies permit. Stop expansion if source rights, timing or safety invariants fail.

| ID | Question, Inputs And Technology | Method And Executable Contract | Acceptance / Failure | Resources, Time, Cost And Decision |
|---|---|---|---|---|
| P1 Independent Essential Facts | Can valid facts publish while research and full browser suites fail? Retained schedules, approved observation fixtures, current reader contract; local HTTP + SQLite reference, then isolated Worker/D1 endpoint | `python harness.py facts --cases fixtures/facts --inject browser_fail,research_fail,duplicate,stale,conflict,crash_after_object --out evidence/p1`; 1,000 reordered/duplicate events, whole-poll atomic cases, concurrent writers; public staging readback and open-tab test | Zero invalid/old overwrite; exact accepted facts; no partial poll; all accepted outbox rows recover; stage accepted-to-visible p95<60s; actual-event SLO separately measured. Any safety failure blocks design | Local <1 GB/RAM target, <15 min workload; 2–4 engineering days. Staging service usage <$1 planned/within free, no production. Chooses service boundary/CAS/outbox semantics |
| P2 Scheduling And Source Timing | Does alternate timer improve end-to-end budget? GitHub baseline, new staging timer, synthetic due markers, approved source observation rights | `python harness.py schedule-record --provider github|worker --scheduled-at ISO`; collect UTC due/start/end/miss for 14 days, active weekends and deployment propagation; independent observer records actual event/source times for permitted live sample | Proposed scheduler p95 lag≤30s, ≥99% observed minute slots, recovery after skipped slot≤120s; source availability budget compatible with §10. Safety/rights failure or sustained lag consuming 300s invalidates SLO hypothesis. No guarantee inferred from synthetic timer success | 20,160 ticks/provider/14d; tiny payload, bounded logs; 1–2 days setup +14 days observation. $0 target; account approval needed. Chooses runtime and attainable source mix |
| P3 Structured Historical Storage | Does hybrid improve integrity/query without unnecessary complexity? Current 902-game FBS report plus approved retained ten-season data; SQLite, DuckDB/Parquet | `python harness.py storage --input retained --formats sqlite,parquet,json --scale 1,5,10 --out evidence/p3`; compare identities/counts/aggregates and query plan; generated scale fixtures clearly labelled synthetic | Exact row/key/aggregate preservation; no raw data public; 10-year scenario representative query p95<2s local and RAM<1 GB target; measure bytes/index/cold loads. Data loss or inability to export rejects format | <1 hour runs, 1–2 engineering days; local $0 incremental target. No provider acquisition. Chooses partitioning/hot-versus-cold sizes |
| P4 Engine Portability | Can unchanged incumbent run outside current repo paths? Frozen data+priors+rules, exact model version; Python 3.11 and second isolated Linux runtime | `python harness.py engine --snapshot frozen --baseline frozen-report --seed 2026 --draws 10000 --network denied`; build identical input envelope in two roots and compare numerical fields and immutable forecast hashes | Exact equality of protected numeric outputs; only documented volatile timestamps ignored; no added tolerance; manifest hashes/seed/rules agree; future prior version must be explicit. Any unexplained numeric drift blocks extraction | Two representative 10k-draw runs plus phase cases, <30 min budget pending profiling; 2–3 engineering days; $0 standard compute target. Chooses preserve/extract boundaries |
| P5 Shared Research | Can seven departments share one registry without consuming essential resources? Existing R1–R15 protocols, deterministic small study, contradictory/null fixtures | `python harness.py research --registry frozen --fail study-2 --essential-budget protected`; queue responsibility tags; run one existing representative study offline, retain hashes/results/failure/contradiction and reviewer receipt | Reproducible output/input hashes; null/contradictory findings searchable; no automatic promotion; zero essential calls; bounded 3 jobs/run and failures isolated. Shared lock blocking facts or false independent label fails | ≤30 min batch, ≤2 GB RAM provisional; 2–3 engineering days; $0 target. Chooses registry/review/scheduling design |
| P6 Permanent Multi-Season | Can transitions work without source-code edits? Frozen 2026 plus synthetic 2027 manifest, changed membership/rules, Jan bowl and offseason cases | `python harness.py seasons --manifests fixtures/2026,fixtures/2027 --phases all --network denied`; advance clock through selection/bowls/offseason/new year and maintain prior-season access | Season selected by manifest; Jan games retain football season; unknown priors explicitly block forecasts but permit facts; historical outputs unchanged; no 2026 literal edit required. Silent prior reuse or identity mixing fails | <15 min fixture workload; 2–3 engineering days; $0. Chooses season/rules/identity architecture |
| P7 Backup And Disaster Recovery | Can institution survive primary-account/database loss? Exported facts, archives, prediction hashes, schemas, encryption key recovery procedure; fresh local DB and later approved alternate account | `python harness.py restore --backup verified-manifest --target empty --deny-primary`; corrupt one object/remove newest pointer, restore and replay journal; compare counts/hashes and render reader | No prediction mutation/loss; explicit missing evidence; exact accepted-facts restore; proposed RPO≤1h institutional updates and ≤5m facts journal, RTO≤60m staging; independent destination needed. Same-account-only recovery insufficient | <1 GB lean sample, <1h restore target; 2 days design + rehearsal; $0 conditional existing private destination. Chooses backup feasibility and portable schema |
| P8 Authorized Film Catalogue | Can discovery metadata support tactical evidence without acquisition? 20 owner-approved official links + permission records; local SQL/full-text index | `python harness.py film-catalogue --input approved-links.csv --network-policy metadata-only`; validate rights/action flags, duplicate links, expiry, unavailable item and evidence joins; no media download route | All entries have provenance/permission status; zero video/transcript bytes; blocked/unknown rights never enable processing; tactical claim links identifiable evidence with uncertainty. Any unauthorized acquisition fails | <10 MB output, <10 min processing; 1–2 engineering days plus rights waiting; $0. Chooses link catalogue and future media interface |

Before implementing harnesses freeze the exact fixture hashes, schema, performance host, clocks, permitted network allowlist, random seeds and acceptance thresholds. Include command exit codes, stdout/stderr, CPU/RAM/storage usage and public readback receipts. A local prototype passing is a controlled demonstration, not production reliability. The current investigation supplies designs and evidence, not fabricated experiment results.

## 15. Reconstruction And Migration Alternatives

### 15.1 Recommended Sequence

1. **Preservation and freeze:** record code/data/forecast hashes, accepted model amendments, feature catalogue, pending production incidents and permissions. Preserve current production. Separate any owner-approved urgent repair from reconstruction.
2. **Invalidation proofs:** source timing/scheduler, independent fact lane and unchanged engine. Reject the stack or revise bounded adapters when thresholds fail; do not increase numeric tolerances or substitute detection latency.
3. **Domain contracts:** canonical identities, temporal season manifests, facts reducer, rights catalogue and versioned public schema. Introduce compatibility adapters that keep existing React UI working.
4. **Historical migration:** import exact ledgers and evidence; preserve original bytes and IDs; store normalized views separately; audit orphan/missing/duplicate identities. Retain unavailable input references explicitly. No reconstructed pregame predictions labelled authentic.
5. **Shadow operation:** shared permitted immutable acquisition inputs to avoid duplicate quota; independently compare reducers/publication output and engine numerics. Never let shadow state write production.
6. **Feature parity and independent acceptance:** all five destinations, favorites, tables, compact explanations, Title Case, rankings/history/markets/statistics/scenarios/accountability/research/personnel/analyst features mapped and tested. Reuse existing acceptance evidence for unchanged components, rerun affected integration/reader behavior. Validate keyboard/accessibility, five widths and Android PWA lifecycle.
7. **Live observation:** actual-event denominator, ordinary cache and open-session readback, missed-source/delay cases, outage/recovery, backup restore. Some poll/selection events require calendar waiting; no synthetic substitute for live acceptance.
8. **Owner transition approval:** present tested code SHA, contract versions, numerical equivalence, migrated ledger hashes, proof results, live SLO evidence and rollback rehearsal. Only then migrate public reads and designate one production facts writer.
9. **Retirement:** retain reversible old reader/data exports for a defined rollback window; stop duplicate schedulers and obsolete workflows only after references are removed and evidence preserved. Document operational ownership and exit procedure.

### 15.2 Consistency And Rollback

Prefer one acquisition inbox and two read-only consumers during shadowing, then one authoritative writer. Dual independent writes to the same current-facts tables risk ordering disagreement and quota duplication. Reconciliation compares content and as-of cutoffs, not only filenames. On cutover, freeze a last common revision, drain/replay the outbox, verify current public manifest and avoid any interruption to prediction issue archival.

Rollback app endpoint/configuration to the prior compatible reader while continuing current facts where safe. A schema-incompatible rollback needs a tested current-facts projection to the previous schema, not restoration of yesterday's database. Domain/URL migrations preserve bookmarks, favorite storage and installation behavior; moving from `github.io` changes origin/local storage/PWA scope, so export/import or a deliberate favorite migration flow is required. This often-overlooked consequence is a material reason to retain the existing origin initially.

## 16. Major Risks And Unresolved Questions

| Risk / Unknown | Evidence | Resolution / Decision Trigger |
|---|---|---|
| Free source mix may not cover ≥95% actual events in five minutes | No source-first-availability SLA; incomplete timing/permission coverage | P2 plus publisher-specific observed coverage; optional authorized tier only if capacity is the problem |
| Worker 10 ms CPU too small for national feed scan | 117 team +9 conference entries and runtime limits | Profile bounded adapters; avoid national fanout in one invocation; reject free-only runtime if it fails |
| Hidden schema weakness | Generic validator checks top-level required fields | Deep domain schemas plus compatibility and cross-file invariant tests |
| Actual-event timing unavailable | Ledger lacks event timestamp | Independent approved event evidence; report unknowns honestly |
| Season priors/data rules remain frozen | Explicit 2026 rejection and roster count | P6; new season facts can work before forecasts, never silently borrow priors |
| Forecast immutability not truly tamper-proof | Git history and code-level append-only behavior | Insert-only permissions, independent hashes/backup, restore test; admin can still alter state so detect tampering |
| Source rights incomplete or change | Registry/documents do not constitute blanket permission | Action-specific grants and expiry review; keep restricted data private |
| Private raw store and independent backup not verified | No account/private-store audit | Identify actual destination, quotas, credentials and recovery ownership before migration |
| Research findings overstate independence | Holdouts 2022–25 reused | Preserve ledger and prospective 2027 registration; freeze methods and independent review |
| Player/coaching attribution misleading | Identity/playing-time/portal/role coverage gaps | Uncertainty, coverage reports and causal-design review |
| Multiple cloud free tiers increase maintenance | More runtimes/security/billing limits | One live runtime/DB/archive, portable exports; explicit expansion triggers |
| Full rewrite loses behavior | Large existing feature/acceptance history | Requirements ledger, golden outputs and staged parity |
| Traffic exceeds request or egress limits | Real audience/traffic not inspected | Load envelope, caching, metrics; optional expense decision before overage |
| Owner still becomes daily operator | Repeated deterministic incident recovery currently incomplete | Target bounded automatic recovery; prove restore and alert quality; retain strategic exception oversight |

## 17. Final Recommendation And Feasibility Classification

**Verified feasible:** preservation of the current engine/archives/frontend; deterministic research infrastructure and bounded question generation as implemented; portable local SQL/columnar tooling as documented; current source contracts/provisional-reconciliation mechanisms as implemented. These statements do not imply all live processes are reliable.

**Conditionally feasible:** Architecture B; a durable seven-department shared research institution; multi-season fact storage; professional searchable Research Center; adaptive evidence-backed profiles; expanded recruiting/player/NFL linkage; independent facts publication; selective AI assistance. Conditions are rights, coverage, validated identities, operational experiments and resource budgets.

**Experimental:** general autonomous research, scheme inference from statistics, causal development attribution, limited film evaluation and player tracking algorithms. Architectural accommodation is feasible now; broad reliable output is not established.

**Not currently viable:** nationally comprehensive automated full-game evaluation at zero added recurring expense with the currently established data/compute/permissions. This remains in the permanent architecture as a pluggable future workload, not deleted from the vision.

**Insufficient evidence:** achievement of ≥95% actual-event-to-public within five minutes; permanent zero-cost national rapid-source coverage; precise future compute/storage beyond explicit scenarios; actual free-tier account suitability; complete feature parity and disaster recovery in any proposed replacement.

Choose B's boundaries and staged migration strategy now as the technical direction to test. Hold provider commitment until P1/P2/P4 results. Preserve A as the operational bridge. Use C only as a parallel proving environment unless the module-by-module path shows demonstrable structural blockage. A new application framework, seven live AI agents, a graph database, and paid infrastructure are not prerequisites to the permanent vision.

## 18. Decisions Requiring Owner Approval

| Decision | Concrete Recommendation | What Approval Would Authorize |
|---|---|---|
| Nonproduction proof phase | Approve P1–P8 with P2/P1/P4 first | Isolated experiment branch/workspace and bounded workloads; no production switch |
| New service accounts | Conditional Cloudflare staging only after explicit plan/terms/billing review | Account setup and limited nonproduction resources; no paid upgrade or new source rights |
| Zero-expense constraint | Retain as current requirement | Pilot must stop/defer at resource caps; no expense assumed |
| Optional small expenses | Decide only after proof shows a material bottleneck | Separate CFBD/Workers approval; none included implicitly |
| Methodology | Preserve incumbent and approved amendments | Extraction/equivalence only; changes need a separate proposal |
| Data-source activation | Continue existing allowed sources; review any new source specifically | No blanket scraping/film acquisition authorization |
| Production transition | Defer until parity, live acceptance, backups and rollback demonstrated | Separate approval at exact tested release and data/contract revisions |

No additional clarification is needed to complete this read-only package. These decisions concern future execution and do not retroactively authorize experiments or migration.

## Sources And Repository Evidence Index

All service pages retrieved December 6, 2026. Prices are USD published values, excluding unknown taxes/overages. Summary statements are deliberately bounded; provider documentation remains authoritative.

- **S1** [GitHub Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions): public standard runner billing versus storage/larger runners.
- **S2** [GitHub Pages limits](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits): size, bandwidth, deployment and intended use.
- **S3** [GitHub scheduled workflow behavior](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule): minimum cadence and delayed/dropped runs.
- **S4** [Actions limits](https://docs.github.com/en/actions/reference/limits): execution, queueing and concurrency constraints.
- **S5** [Workers pricing](https://developers.cloudflare.com/workers/platform/pricing/), [limits](https://developers.cloudflare.com/workers/platform/limits/), [Cron Triggers](https://developers.cloudflare.com/workers/configuration/cron-triggers/): free CPU/request limits, paid minimum, cron propagation.
- **S6** [D1 pricing](https://developers.cloudflare.com/d1/platform/pricing/), [limits](https://developers.cloudflare.com/d1/platform/limits/), [Time Travel](https://developers.cloudflare.com/d1/reference/time-travel/), [read consistency](https://developers.cloudflare.com/d1/best-practices/read-replication/).
- **S7** [Cloudflare Pages limits](https://developers.cloudflare.com/pages/platform/limits/).
- **S8** [R2 pricing](https://developers.cloudflare.com/r2/pricing/), [S3 compatibility](https://developers.cloudflare.com/r2/api/s3/api/).
- **S9** [SQLite appropriate uses](https://www.sqlite.org/whentouse.html), [backup API](https://www.sqlite.org/backup.html).
- **S10** [DuckDB Parquet](https://duckdb.org/docs/2.0/data/parquet/overview), [Apache Parquet](https://parquet.apache.org/docs/overview/).
- **S11** [CFBD tiers](https://collegefootballdata.com/api-tiers), [terms](https://collegefootballdata.com/terms). Existing source-rights assessment also in `docs/SUSTAINABLE-ACQUISITION.md` and `docs/RAPID-SOURCE-ACCESS.md`; those historical findings are not fresh permission grants.
- **S12** [PostgreSQL backup/restore](https://www.postgresql.org/docs/current/backup.html).
- **S13** [Supabase pricing](https://supabase.com/pricing), [backups](https://supabase.com/docs/guides/platform/backups).
- **S14** [Neon pricing](https://neon.com/pricing), [scale to zero](https://neon.com/docs/introduction/scale-to-zero).
- **S15** [Turso pricing](https://turso.tech/pricing).
- **S16** [llama.cpp official repository](https://github.com/ggml-org/llama.cpp).
- **S17** [Workers AI pricing](https://developers.cloudflare.com/workers-ai/platform/pricing/).
- **S18** [YouTube API developer policies](https://developers.google.com/youtube/terms/developer-policies).

Repository evidence, all inspected at the pinned tree unless a historical commit/run is specified:

- **R1** `.github/workflows/{refresh-data,dashboard,event-watcher,v10-research}.yml`: critical paths, source/compute separation and permissions.
- **R2** `src/cfb_analytics/{fast_publish,rapid_results,rapid_results_cli,quota_client,latency_ledger,contracts,report,postseason,event_calendar}.py`: routing, validation, error propagation and season boundaries.
- **R3** `src/cfb_analytics/{model,forecast_ledger,forecast_sync,model_accountability}.py`; `tests/test_v6_scenarios.py`: protected numeric and pregame contracts.
- **R4** `src/cfb_analytics/lab/`; `operations/{research-registry,specialists,official-feeds,rapid-sources,data-contracts}.json`: current institution and source structures.
- **R5** `web/tests/mobile-smoke.mjs:253`; `web/src/usePublished.ts`, `web/src/ResearchLab.tsx`; `web/public/sw.js`: reader/test boundaries.
- **R6** [Original run](https://github.com/landrumc16/College-Football-Analytics/actions/runs/47212399436), attempt 1 job `144633041425`; latest attempt independently inspected.
- **R7** [Parity correction](https://github.com/landrumc16/College-Football-Analytics/commit/5502c95f10fb2cd473970ecb8b16156c5e6ba991), [phase correction](https://github.com/landrumc16/College-Football-Analytics/commit/ff8dd769355c2673836c41479af9f3a8841fb406), [end-of-season correction](https://github.com/landrumc16/College-Football-Analytics/commit/7d52f7928e69857e49489fd330e0e72009f1347e).
- **R8** [Failed publication](https://github.com/landrumc16/College-Football-Analytics/actions/runs/47657976411), job `146108787639`; [rapid failure](https://github.com/landrumc16/College-Football-Analytics/actions/runs/47661658339), job `146120339851`.
- **R9** [PR #154](https://github.com/landrumc16/College-Football-Analytics/pull/154), [PR #145](https://github.com/landrumc16/College-Football-Analytics/pull/145), [issue #153](https://github.com/landrumc16/College-Football-Analytics/issues/153), [issue #74](https://github.com/landrumc16/College-Football-Analytics/issues/74): current bounded operational evidence and pending decisions, not accepted replacements.
- **R10** [Public deployment marker](https://landrumc16.github.io/College-Football-Analytics/deploy-version.json), public season report and other retrieved JSON: preserved in `evidence/` with hashes in the package manifest.

Supporting Grok reports supplied by the owner were evaluated in §5; they are not primary evidence for provider limits or repository behavior.
