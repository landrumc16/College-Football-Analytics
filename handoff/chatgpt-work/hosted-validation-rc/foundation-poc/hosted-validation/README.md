# Hosted Validation Preparation Release Candidate

Start with Hosted-Validation-Status.md. No hosted resources, observation clock or private backup upload have started. Account signup, the proposed separate public proof repository/access and proof-only managed recovery custody are the remaining consolidated setup decisions. Do not deploy the cron before actual automatic cleanup, account Free state and hosted resource fit are verified.

The delivery includes the prior accepted base/continuation plus this hosted-validation overlay. No runtime binaries, npm installation, copied source checkout, generated databases or disposable restore plaintext are included. Retained source inputs may be reconstructed from their immutable GitHub revisions using the included preparation scripts; no football-provider call is required.

## Local reproduction

From the extracted foundation-poc root:

    python hosted-validation/institution/test.py
    node hosted-validation/reader/test.mjs
    node hosted-validation/reader/worker-readback.mjs

Worker integration:

    cd hosted-validation/worker
    npm ci
    npm test

This uses pinned trusted-registry Miniflare/workerd, not remote D1. Reproduce latest exact analytics through hosted-validation/parity/Prepare-Pinned-Source.py, continuation/portability/bootstrap_runtime.py and hosted-validation/parity/Reproduce-Latest-Parity.sh. Preserve the pinned CPython3.11.18 distribution and zero numerical tolerance. Computation denies external network access; software/source preparation is separate.

For recovery, run `python hosted-validation/recovery/run_recovery.py --server-mode concurrent --timeout 10`. Sequential mode is an expected negative-control failure; concurrent mode is the corrected exact restore. Cryptography and Linux kernel support are required. Optional key tooling uses ephemeral self-tests and is not an instruction to generate/store permanent keys without custody approval.

Run hosted-validation/operations/test_operations.py from its operations directory. Provider cleanup APIs are mocked in that suite; do not pass --execute to deployment, evidence upload or cleanup tools without the approved account/resource configuration. The workflow template is outside .github/workflows and cannot run by being present in this package.

The actual browser suite is prepared but blocked here: missing Chromium binary and official-download403/400. A functioning approved Chromium host must run reader/browser-test.mjs, and actual Android installation needs its own observation. Node cache-policy tests do not satisfy that gate.

Evidence-Manifest.json hashes every included new file. Prior failed receipts remain preserved. Requirements-Hosted-Validation.csv preserves all104 previous rows/fields and appends current findings; no individual product is declared operationally accepted solely from an experiment pass.
