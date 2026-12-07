# Pass B local experiment implementation

This directory is an isolated nonproduction harness. It never writes the source checkout or contacts football providers. It uses the read-only sibling upstream snapshot pinned at 439da36db801434d832fc915dbe69f8a7468cbe2.

Reproduce from the foundation-poc directory:

    python -m venv experiments/pass_b/venv
    experiments/pass_b/venv/bin/pip install -r experiments/pass_b/requirements.lock
    experiments/pass_b/venv/bin/python experiments/pass_b/harness.py all

The package installation requires network package access but no account or paid service. The experiments themselves are local. Use p3, p6 or p7 instead of all for a targeted rerun. Runtime cap is 480 seconds per storage worker, at most twelve workers, sequentially. Observed runs were far shorter. Output stays under results/pass_b.

P3 compares JSON, SQLite, DuckDB and Parquet against actual retained 2016, 2016–2020 and 2016–2025 source records. Every full nested row is retained as a canonical JSON payload, with typed columns for aggregation. This is intentionally a first portable projection, not evidence that a fully normalized institutional schema is complete. Query wall timings include reopening a connection but do not purge the OS cache. All workers load the same toolchain; peak RSS includes that import baseline. No timing result is a service SLA.

P6 is a configuration/router boundary demonstration. It does not modify or port the current season-limited analytics/report engine. Dates, changed membership and rule values are synthetic fixtures; no synthetic values enter production. Missing future priors reject a forecast request while facts still route.

P7 verifies actual local component deletion, corrupted-object rejection, completed-write atomic pointer survival and journal replay. The separate backup directory is on the same filesystem and therefore is not independent-device/account recovery. RPO uses explicitly synthetic fixture timestamps; it is not an observed recurring backup cadence. Real forecast bytes and team identities are backed up; the player identity record is explicitly synthetic. One uncheckpointed synthetic research update is deliberately lost and disclosed.

The venv is reproducible and must not be included in deliverable archives. Full benchmark DB files and exported JSON are optional generated evidence; compact metrics, receipts, source hashes and scripts are sufficient to repeat the measurements.
