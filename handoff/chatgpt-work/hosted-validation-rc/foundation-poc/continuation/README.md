# Controlled Validation Continuation

Start with Continuation-Decision.md. Hosting and independent backup proposals require owner approval before external resources/writes. Reconstruction-Roadmap.md is a gated recommendation, not production authorization.

## Reproduction

The delivery archive includes the previously accepted base package and this continuation. Supply the unchanged pinned upstream checkout439da36db801434d832fc915dbe69f8a7468cbe2 using the base prepare_source.py instructions. Retained data is existing authorized evidence; do not fetch new source data to reproduce tests.

From foundation-poc:

    python continuation/core/run_core.py
    node continuation/reader/test.mjs
    node continuation/reader/http-readback.mjs
    python continuation/recovery/run_recovery.py
    python continuation/recovery/schema_migration.py

The recovery script requires the installed cryptography package identified in its receipt and Linux security support; unsupported kernel enforcement must be reported. P4 uses the separately pinned trusted CPython3.11.18 distribution, not the default Python command: see continuation/portability/Reproduce-Portability.sh. The trusted runtime archive is intentionally omitted; acquisition lock records exact URL/digest and bootstrap instructions. Computation itself denies networking. Do not use a new interpreter or silently weaken strict comparisons.

No cloud command is required to run the local continuation. hosting/wrangler.inert.template.json is intentionally not a deployable configuration. Do not create accounts or activate observation sources from these files without approval.

The package includes code, raw bounded receipts and content hashes. Reconstructible binary runtimes, virtual environments, copied work roots, generated database files and disposable restore directories are excluded. Earlier failed experiments remain preserved in the accepted base package. This continuation does not replace their historical evidence.
