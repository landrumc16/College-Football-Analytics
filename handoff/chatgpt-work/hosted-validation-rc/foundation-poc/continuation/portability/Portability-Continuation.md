# P4 — Portability Continuation

**Outcome: Passed for the frozen protected snapshots using CPython 3.11.18. No methodology or tolerance changed.**

The previous block was an interpreter-compatibility issue. Exact production-version replay now matches both retained goldens, and a separate numerical probe demonstrates the native summation divergence introduced by Python 3.12. This does not certify the latest production revision or a new cloud runtime.

## What Was Executed

Reused the unchanged P4 worker and orchestrator at source commit 439da36db801434d832fc915dbe69f8a7468cbe2. Each of two retained snapshots ran in two separate copied roots/processes with the same data/configuration, PYTHONHASHSEED=0, CPython 3.11.18, seed 2026 and 10,000 simulation draws. Socket/urllib denial was positively tested; domain execution attempted zero network calls.

| Snapshot | Reference / Portable Wall | Peak RSS | Official Predictions | Dual Games | Accountability Games | Golden Differences |
|---|---|---:|---:|---:|---:|---:|
| current | 9.015s / 8.442s | 43,237,376 bytes | 15 | 1 | 268 | 0 |
| prechamp | 10.407s / 9.641s | 43,307,008 bytes | 48 | 11 | 259 | 0 |

All protected report fields match retained values exactly: ratings/rankings, Official predictions and expected margins/win probabilities, conference standings/projections/strength, CFP simulation and bracket. Complete Standard/Momentum, accountability, accuracy and performance payloads match between roots. Whole retained CFP simulation replay is exact. Each execution hashes293 forecast files/966 ledger keys before/after; bytes are unchanged and attempted first-observation replacement is ignored. Storage-level tamperproofing is not claimed.

Only the two originally declared display timestamps—dual.generated_at and accountability.generated_at—are excluded; raw values remain in receipts. No numerical fields are rounded or excluded by the experimental comparator.

## Demonstrated Cause

The diagnostic runs unchanged calculate_ratings with a module-global observation wrapper that materializes the sum arguments and delegates to each interpreter's native builtin without changing arithmetic. It is separate from accepted golden runs. Of 314 sum calls, 231 traces differ; 44 have identical ordered inputs but different native results. The first difference is call 4: the same 16 binary64 inputs return 0x1.ca2397a751123p+5 in 3.11 and 0x1.ca2397a751124p+5 in 3.12. Sixty adaptive ratings differ in the diagnostic. Subsequent inputs can differ because initial rounding differences propagate.

Python documents the change to Neumaier summation for builtin sum in 3.12: https://docs.python.org/3.12/whatsnew/3.12.html#other-language-changes . Combined with identical native input traces and exact 3.11 golden replay, this resolves the earlier numerical-environment hypothesis without patching the model. The earlier 3.12 failure remains a valid cross-version portability warning.

## Trusted Runtime And Environment Lock

Production job 146108787639 independently records actions/setup-python@v5 (a26af69be951a213d495a4c3e4e4022e16d87065), Ubuntu 24.04 and CPython 3.11.18. Its workflow uses 3.11. The trusted actions/python-versions manifest/release supplies python-3.11.18-linux-24.04-x64.tar.gz (release 3.11.18-40260280589), 92,610,561 bytes; downloaded SHA256 exactly equals 099ef30fc27f0d7067a67be5a5fb7fd66154cfa1e4186c88f71c3a3070c81abc. Runtime preparation was explicitly authorized in this continuation; no account or paid service was used.

Interpreter reports 3.11.18, October 26 2026 build, GCC 13.3.0. Local interpreter executable SHA256 is f85c83d76e58e52cc231fe99afe152ff8030a0c92aa0899af995fce839e2e044. Numerical-Environment-Lock.json records libpython hash, compiler/configure flags, ABI, binary64 parameters/rounding mode, linked libraries, installed distributions, CPU and limited relevant environment. The engine has no mandatory third-party numerical runtime dependencies; optional pytest/PyArrow/AI packages are not used.

The historical runner binary digest is not in its log, so matching the version/distribution release is not claimed as a cryptographic attestation of that historical binary. Localhost is Debian 13 / glibc 2.41, whereas the log reports Ubuntu 24.04. Exact observed goldens establish the bounded result despite that host difference.

## Current Main Boundary

Read-only tree comparison at 793f150bb2c9998db44df019641c97a1fe3e42bc shows model.py,ratings.py,pipeline.py,dual_projection.py,model_accountability.py and forecast archive functions have unchanged blob identities relative to the frozen source. cfp.py and dual_publish.py differ. Therefore this receipt does not claim latest-deployment numerical acceptance. Matching new code to an old golden would mix revisions; a separate correctly paired latest snapshot would be required.

## Cost, Failures And Next Gate

Four final worker runs consumed 37.452 CPU seconds and peak 43,307,008 bytes RSS. Runtime download/extraction took 16.224 seconds in its acquisition receipt. Actual recurring service/account/provider consumption is $0 / 0 / 0; owner time and hardware economics are not audited.

The previous automatic-review rejection was not bypassed: a later explicit owner authorization changed the acquisition scope. One environment-fingerprint helper initially used the compiled-in library prefix and failed after relocation; it was corrected to inspect the actual relocated library. This did not affect the completed analytical replays or change an engine.

Recommended numerical boundary: pin the interpreter distribution/build and source/config/input hashes alongside model version. Validate any Python upgrade against exact goldens as a deliberate compatibility change. Do not “fix” 3.12 drift by silently rounding values, emulating 3.11 sum in production or increasing tolerance. No production migration is authorized by this result.

Reproduction: see Reproduce-Portability.sh, Runtime-Acquisition-Lock.json, bootstrap_runtime.py and P4-Continuation-Receipt.json. The trusted runtime can be reobtained in a separately authorized preparation step; computation then runs network-denied. Binary runtime/working-copy roots need not be included in the evidence delivery; release URI/digests and unchanged source reference permit reconstruction.
