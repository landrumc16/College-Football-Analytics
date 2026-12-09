# Pass B — Long-Term Sustainability Demonstrations

Date: December 6, 2026. Nonproduction local experiments only. No production writes, provider acquisition, accounts, deployments, recurring schedules or purchases.

## Outcomes

| Experiment | Outcome | Evidence Boundary |
|---|---|---|
| P3 Structured historical storage | **Passed — bounded local historical sample** | Exact nested-row/key/aggregate/export preservation across four formats on actual 1/5/10 retained seasons. This is not future full-institution capacity certification. |
| P6 Permanent season management | **Partially demonstrated** | Configuration-driven routing and rejection of missing priors work across two synthetic transition manifests. Existing 2026-only production analytics remain unchanged; complete application rollover is not demonstrated. |
| P7 Backup/disaster recovery | **Partially demonstrated** | Local loss/corruption recovery and immutable archive verification work; independent device/account recovery is blocked pending a destination. Original acceptance checker correctly rejects independent_destination=False. |

## Review of Requirements and Acceptance

The full 104-row ledger is preserved unchanged in inputs/Product-Requirements.csv. This pass exercises B-01/B-05 (retained team statistics/history), C-09/C-10 (forecast byte preservation), ENG-04 (season management), ENG-06 (recovery), ENG-08 (portable exports), and the relevant canonical identity/methodology/knowledge boundaries. It does not validate complete player histories, rights for new acquisition, the existing React UI, future forecasting priors, or hosted operational reliability.

The original P3/P6/P7 thresholds were not weakened. Inspection identified three important limits to the original criteria: a fast aggregate over a small ten-season table does not prove future institutional queries; a generic phase router does not prove the old application can initialize a new season; and a second directory on the same filesystem is not an independent backup destination. Reported outcomes retain these distinctions even when some evaluator fields pass.

## Frozen Implementation and Reproduction

Upstream retained snapshot: 439da36db801434d832fc915dbe69f8a7468cbe2. Exact experimental harness revision: sha256:ef3e44f2313e51bd78dedb5bef35f04605d86483f4123fc13fe7ad21d8fb54e6. The experimental revision is a source SHA-256, not a Git commit. Inputs and output hashes are recorded in P3/P6/P7 receipt JSON. The source checkout is read-only; all writes are inside the experimental results directory.

Run from foundation-poc:

    python -m venv experiments/pass_b/venv
    experiments/pass_b/venv/bin/pip install -r experiments/pass_b/requirements.lock
    experiments/pass_b/venv/bin/python experiments/pass_b/harness.py all

Pinned installed packages: DuckDB 2.0.1 and PyArrow 26.0.1; Python 3.12.16 and SQLite 3.53.1. The host exposes 9 logical CPUs. Every storage worker uses one DuckDB thread; workers run sequentially. RAM figures include the common imported Arrow/DuckDB toolchain baseline. Output logs: results/pass_b-run-final.log; receipts include its SHA-256. Execution is local with no football network access. Dependency installation fetched software wheels only; no data service or credentials were used.

The first execution exposed a harness loader error when loading the restored methodology file without a .py extension. The loader was corrected and the complete pass rerun under the final harness hash. The initial failure log is retained. No methodology, acceptance criterion or numerical tolerance changed.

## P3 — Structured Historical Storage

**Original question:** Can structured history preserve existing authorized data exactly while improving queryability and remaining portable?

**Tested hypothesis:** For representative retained team-game statistics, JSON, SQLite, DuckDB and Parquet can all retain exact full records, keys and score aggregates within the original <1 GB RAM and <2-second representative query targets.

**Inputs:** research/v8/team-games/2016.json.gz; 2016–2020; 2016–2025. These are actual retained historical data, respectively 1,746, 8,174 and 17,266 team-game rows. They are not synthetic 5x/10x replications. Each input file hash is in the metrics and receipt. These historical rows are a bounded subset of future institutional data; they do not include the complete player/NFL/film workload.

**Method:** Preserve each full nested input row as canonical JSON payload plus typed season/game/team/scores. Composite keys are checked unique. SQLite and DuckDB use primary keys. Each format imports and independently re-exports the data; canonical export hashes must exactly match the input canonical hash. Queries group by season/team and calculate count, points for and points against. SQL results are compared with independent Python aggregation. Every query is measured 21 times with connection/file reopen included. OS cache is not flushed; these are reopen measurements, not certified cold-disk latency. Import and export wall times include serialization but not original gzip input loading.

| Retained Years | Format | Rows | Stored Bytes | Import Seconds | Export Seconds | Query p95 Seconds | Peak RSS MB |
|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | json | 1,746 | 1,126,042 | 0.0195 | 0.0554 | 0.0200 | 106.8 |
| 1 | sqlite | 1,746 | 1,400,832 | 0.0139 | 0.0706 | 0.0033 | 111.1 |
| 1 | duckdb | 1,746 | 1,060,864 | 1.9545 | 0.0819 | 0.0527 | 150.6 |
| 1 | parquet | 1,746 | 153,690 | 0.0107 | 0.1237 | 0.0299 | 197.9 |
| 5 | json | 8,174 | 5,305,834 | 0.0787 | 0.2221 | 0.0851 | 159.8 |
| 5 | sqlite | 8,174 | 6,574,080 | 0.0357 | 0.3839 | 0.0088 | 171.2 |
| 5 | duckdb | 8,174 | 3,420,160 | 7.4686 | 0.3126 | 0.0430 | 213.7 |
| 5 | parquet | 8,174 | 695,849 | 0.0364 | 0.4060 | 0.0402 | 276.8 |
| 10 | json | 17,266 | 11,225,669 | 0.1360 | 0.4261 | 0.1669 | 298.4 |
| 10 | sqlite | 17,266 | 13,881,344 | 0.0486 | 0.5068 | 0.0139 | 255.8 |
| 10 | duckdb | 17,266 | 6,303,744 | 16.4880 | 0.6845 | 0.0748 | 303.1 |
| 10 | parquet | 17,266 | 1,466,956 | 0.0715 | 0.8352 | 0.0351 | 401.0 |

All twelve full nested-row roundtrips and aggregate comparisons passed. Maximum measured peak RSS was 401.0 MB; maximum ten-year query p95 was 0.1669 seconds. Original receipt evaluator: P3 technical_acceptance=true. No raw/private data was published; no public endpoint was created.

**Scalability interpretation:** The actual ten-year sample is approximately 11.23 MB as canonical JSON, 13.88 MB in indexed SQLite, 6.30 MB DuckDB and 1.47 MB Parquet. Parquet reduced this sample's bytes substantially; SQLite gave the fastest reopen aggregate. DuckDB's row-at-a-time import is comparatively slow and could be improved through bulk Arrow ingestion, but that optimization was not needed to meet the bounded test. It is not evidence against DuckDB's broader analytical use.

A linear extension of this exact sample density is an estimate, not a benchmark: 100 times the ten-year rows would place JSON near 1.12 GB and Parquet near 147 MB before new fields, snapshots, indexes and backups. No synthetic larger-than-history workload was executed. Full prospective 1/5/10-year institutional sizes therefore remain conditional on event/revision volume and coverage.

| Format | Portability / Maintenance Tradeoff |
|---|---|
| JSON | No new dependency and easy human inspection; full-file scans/rewrites, schema constraints and concurrent updates require explicit application safeguards. |
| SQLite | Built-in Python runtime, indexed primary keys and transactional file; backups must use supported snapshot/backup operations when WAL/live writers exist. Local export verified; hosted D1 behavior not established. |
| DuckDB | Effective analytical SQL and direct Parquet interoperability; adds a pinned package/runtime and requires single-process ownership of mutable analytical files. This simple import path is row-at-a-time, not optimized bulk ingestion. |
| Parquet | Compact immutable columnar files with portable schema; safe evolution, partition manifests and query engine still require maintenance. It is not a replacement for hot-fact transactions. |

**Architectural implication:** Portable SQLite transaction/hot-fact interfaces plus immutable Parquet historical projections are a workable local foundation. Keep JSON publication contracts. Do not mandate DuckDB/Parquet for every tiny file, or assume D1/R2 quotas/CPU semantics from local results. Hosted configuration, concurrent managed writes, private archive permissions and retention are outside this test.

## P6 — Permanent Season Management

**Original question:** Can seasons and phases be selected from configuration without widespread annual code edits?

**Tested hypothesis:** A data-driven boundary can route preseason, regular season, championships, selection, bowls, CFP postseason, offseason and new-season initialization while retaining historical access and refusing unapproved forecasts.

**Demonstration:** Two manifests, 2026 and synthetic 2027, are generated with explicit football-season IDs and half-open phase intervals. Retained NCAA team identity entries supply 2026 membership; a clearly fictional transition team tests 2027-only membership. Changed synthetic playoff-size/rule version tests rule isolation; no values claim official future rules. Sixteen phase-boundary cases pass. A January 2027 CFP date routes to football season 2026. Simultaneous 2026 historical and 2027 active queries retain distinct rule versions. The synthetic team is rejected from 2026. Future facts route even without priors; a 2027 forecast request raises a missing-approved-priors error. Source code and real forecast bytes remain unchanged.

Original receipt evaluator: P6 technical_acceptance=true for tested interface invariants. **Outcome remains Partially demonstrated** because the actual report.py/pipeline's hard-coded season constraints have not been ported. This is the smallest useful interface demonstration, not a claim of complete multi-season analytical product operation. Required next acceptance is use of this contract by preserved engines, reader, schedules and official season rules once separately approved and available.

**Architectural implication:** A season manifest can separate football season from calendar year and permit essential facts before future prediction priors exist. Preserve season-specific methods/membership rather than globally replacing 2026 literals. It supports Architecture B's boundary; it does not by itself distinguish B from a suitably modular A/C.

## P7 — Backup and Disaster Recovery

**Original question:** Can institutional facts, history, identities, predictions, knowledge, methods and publication state survive storage loss without changing historical predictions?

**Tested hypothesis:** A checksummed object manifest plus independently copied local journal permits exact recovery of a bounded sample after deliberate primary-component deletion, while disclosing missing evidence.

**Representative objects:** Retained season report (football facts), compressed 2025 team statistics, retained NCAA team IDs, real immutable pregame forecast archive, retained R9 study, original model.py methodology, publication contracts, and a generated atomic revision pointer. Player identity episodes are an explicitly synthetic fixture: this test establishes their recoverable representation, not real athlete matching. Every object checksum is retained in backup-manifest.json.

**Faults executed:**

- Write an incomplete temporary active pointer; assert the completed active pointer is unchanged.
- Corrupt the primary statistics object; checksum validation detects it.
- Corrupt the copied research backup object; checksum validation rejects it. It is repaired during preparation while a legitimate source still exists, before component loss.
- Add one uncheckpointed synthetic research finding and deliberately delete the complete primary directory.
- Restore only from the separate backup directory and replay one journaled fact; require every backed-up object hash to match.
- Load the restored methodology and separately verify margin/probability from restored ratings using the same frozen constants; verify real forecast archive bytes are unchanged.
- Independently recompute restored team-statistics score/count aggregates through SQLite and compare against the Python aggregate captured before primary loss.

Measured local recovery time: 0.031705 seconds. The controlled fixture's simulated failure at 12:01:00 follows the latest fact journal at 12:00:30 and institution checkpoint at 12:00:00: simulated RPO 30 seconds for facts and 60 seconds for institutional updates. No journaled fact is lost. **One uncheckpointed synthetic research update is intentionally lost and explicitly disclosed.** RPO is a scripted timing scenario, not proof of a real one-minute backup service.

Original receipt evaluator correctly returns technical_acceptance=false solely because independent_destination=false. The copy is on the same filesystem and cannot survive host, disk, account or credential loss. No alternate private destination or encryption/key-recovery procedure is verified. Outcome: Partially demonstrated locally; external disaster recovery is Blocked pending actual destination/credential authorization.

**Architectural implication:** Content-addressed exports, atomic pointers and separate journals support recovery and portable storage. They do not replace independent protected copies and restore rehearsals. No architecture can claim durable institutional recovery merely from same-account version history.

## Resources, Costs and Remaining Limits

Observed aggregate child-worker CPU: 29.930 seconds; summed worker wall time: 43.243 seconds. Total benchmark files plus exports are reproducible local artifacts, not proposed permanent replication. All original thresholds were retained. All service purchases, new accounts, production/API calls and recurring automation costs were zero. Existing workspace compute, electricity and software-download bandwidth were not independently billed or priced; zero new service fees does not mean zero physical resource use.

The local environment is not a managed staging account and does not establish scheduler reliability, CDN/cache behavior, multi-account recovery, D1 transactions, R2 billing safety or long-term maintenance burden. P3 and the proven P6/P7 portions support continued bounded Architecture B experimentation; they do not authorize migration or eliminate A/C alternatives.

To finish these remaining portions: approve an actual independent private backup destination and key owner; verify host/database loss recovery there; integrate season manifests with exact preserved engine outputs and readers; and benchmark representative expanded institutional workload once real retained coverage exists. No routine local experiment requires further owner approval.
