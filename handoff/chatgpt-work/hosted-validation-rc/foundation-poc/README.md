# Foundational Reconstruction — Controlled Proof Package

December 6, 2026. Start with Foundation-Decision.md. No production migration is accepted.

## Contents

- reports/Pass-A.md, reports/Pass-B.md, reports/Pass-C.md: required pass reports.
- reports/P1.md, P2.md, P4.md, P5.md, P8.md: detailed findings and limitations.
- reports/Protocol-Review.md: pre-execution corrections to evidence handling, with original gates preserved.
- Updated-Product-Requirements.csv: all 104 original rows and new experimental evidence/status columns.
- experiments/: actual implementations, including adversarial/fault tests and independent reader/validator code.
- results/: measured receipts, failed attempts, differences, timings, source observations and compact evidence.
- inputs/: accepted original requirements/protocols and unchanged original receipt evaluator.
- Execution-Manifest.json and Package-Manifest.json: exact implementation/input/output hashes, environments and delivery integrity.

Source dependency: public repository landrumc16/College-Football-Analytics, immutable commit439da36db801434d832fc915dbe69f8a7468cbe2. Existing repository code is not republished wholesale in this standalone experiment archive. Source hashes, preserved inputs and complete recreation commands are included.

Generated virtual environments, source-root copies, benchmark full exports, transient HTTP object revisions and duplicate backup bytes are excluded. They are recreated by the implementations; compact metrics/manifests/final snapshots/differences and failure logs remain. The package manifest lists exactly what is delivered.

## Prepare for Reproduction

Use an already available clean checkout of the pinned commit, not the live production working copy. Creating a new read-only clone of the public repository is a separate network preparation step; no experiment dispatches or writes to GitHub.

    python prepare_source.py --source /absolute/path/to/pinned-clean-checkout

This only copies that checkout into the extracted experiment directory. It refuses an incorrect or dirty source and never switches its branch, resets it or edits it.

Python 3.12.16/SQLite3.53.1 were the actual main execution environment. Production-matching Python 3.11 remains an unresolved exact-equivalence gate. Do not infer that using an arbitrary3.11 build will prove equality; capture exact production runtime/build/configuration before comparison.

## Targeted Local Commands

From the extracted package root after source preparation:

    python experiments/p1/harness.py --out results/p1
    python experiments/p2.py
    python experiments/p4/run.py --source upstream --out results/p4/final-current
    python experiments/p4/run.py --source upstream --case pre-championship --out results/p4/final-prechamp
    python experiments/p5/run.py --upstream upstream --out results/p5
    python experiments/p8.py

P4 is expected to return exit1 on the observed golden mismatch; do not suppress it or relax equality. The experiments use their own result directories and can replace generated experimental files there. Copy the delivered results before a rerun if comparing performance or failures.

For P3/P6/P7:

    python -m venv experiments/pass_b/venv
    experiments/pass_b/venv/bin/pip install -r experiments/pass_b/requirements.lock
    experiments/pass_b/venv/bin/python experiments/pass_b/harness.py all

This optional dependency installation uses package access, no account or paid subscription; actual experimental data processing is local. DuckDB 2.0.1 and PyArrow 26.0.1 were tested. Run p3, p6 or p7 in place of all for a targeted check. Per-worker timeouts and workload bounds are implemented. No full application test suite, film model, or production workflow is needed.

## Optional Read-Only Observation

P2's default is entirely local. To repeat the separately logged source/public spot observations:

    python experiments/p2.py --live --label initial

Only existing authorized official-calendar paths and the public application are read. Robots/path/delay policy can defer acquisition. A follow-up is allowed only after the recorded crawl delay and while the cached robots decision is fresh:

    python experiments/p2.py --live --label followup

No event time is inferred from the response timestamp; no CFBD key is read. This is not a hosted timer or ongoing automation. No external staging account has been created or approved.

## Interpretation

Synthetic scheduling/events/rights/future-season/player-identity cases are labeled throughout. One passed storage benchmark or a successful local publication test cannot establish production reliability. All open gates, failed strict comparisons, corruption/search/loader findings and blocked external portions are preserved.

P5's separate raw-file validator checks sample counts/correlations; it is not a second scientific team or fresh holdout. P7's restore is a local storage-component test; independent device/account recovery is blocked. P8 contains references and unknown rights, not a licensed film corpus.

No automatic model promotion, forecast rewriting, production write, new account, paid service, recurring automation or restricted-footage operation is included.
