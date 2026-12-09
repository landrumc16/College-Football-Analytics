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
