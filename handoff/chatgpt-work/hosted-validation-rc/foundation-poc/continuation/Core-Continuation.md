# Reusable Core Continuation — Nonproduction Engineering

## Outcome

**The bounded local core and regression scenarios passed. Architecture B remains a supported hypothesis, not an approved production stack or a demonstrated five-minute service.**

The new reusable module isolates canonical identity and fact acceptance, terminal/idempotent jobs, independent current facts publication, and dependency-pinned analytical generations. It extends the demonstrated boundary from P1 without editing any P1 or pass-B implementation/evidence. It imports the unchanged upstream rapid_results.transition and v5_fast_updates validators from snapshot 439da36db801434d832fc915dbe69f8a7468cbe2.

Both supplied handoff files were read in full: MAINTENANCE-MODE-TRANSITION-2026-12-07.md and SELECTION-SUNDAY-PRODUCTION-VERIFICATION-2026-12-07.md. Their reported failures informed controlled regression cases; no attempt was made to repair or inspect live production here.

## Concrete Changes And Why They Matter

| Failure or requirement | Implemented behavior and tested boundary |
|---|---|
| Dropped daily baseline outside a game window | Due baseline job is enqueued by a watchdog call even with game_window=False; a second catch-up call cannot execute the same daily job twice. An actual unattended scheduler and source handler are not included. |
| Same stale rapid batch dispatched four times | Batch ID binds exact bytes; per-observation terminal states and terminal job outcome retain superseded inputs. Four deliveries executed the stale handler once; later calls returned the retained result. |
| Concurrent poll writers | SQLite BEGIN IMMEDIATE serializes writers; whole-release validation prevents partial Top 25. Concurrent different editions converge on the higher valid edition. No Git write/rebase is involved. |
| Derived models built before base report | Standard/Momentum registration refuses work without Official for the exact facts revision; an Official result from an older revision cannot satisfy it. |
| Standard/Momentum field diverges from Official | Canonical accepted official field is pinned into every model job and generation; numbers may differ, participants cannot. Fixture numeric values are illustrative and no model method was changed. |
| Green workflow mistaken for publication | Public contracts name immutable content hashes; a separate reader must retrieve and validate real bytes. Root independently exercised the actual exported bundles through ordinary loopback HTTP: 8 checks passed over 19 requests. That reader evidence is separate from this producer's own checks. |
| Interrupted generation / corrupt object | Incomplete or mixed analytical generations do not advance the active pointer. Injected interruption preserves the previous complete generation. Corrupt source object prevents export and preserves every prior exported byte/hash. |
| Facts blocked by slow or failed research | Job handlers run outside publication database transactions. Facts remain accessible while a controlled research job waits and then fails. Retries become dead-letter after three attempts. |
| Season reuse and unknown priors | Explicit football-season membership/configuration; January postseason belongs to the prior football season. 2027 facts publish with no prior version; analytical registration is refused. All eight phase boundaries are configuration-driven. |
| Team/game identity drift | Retained NCAA-based canonical school IDs, unique aliases, explicit membership and registered schedule IDs. Ambiguous aliases, unknown teams and changed game identities are rejected. |
| Observation order and unsafe fields | Reused timezone-aware parser, source and observation chronology, exact supported domain fields, explicit official-selection source role, whole release sizes and registered identities. |

## Results And Resources

| Measurement | Actual local result |
|---|---:|
| Named meaningful assertions | 62 passed |
| Stale batch deliveries / handler executions | 4 / 1 |
| Complete analytical generations | 2 |
| Wall time | 0.711905 seconds |
| Main-process CPU | 0.221204 seconds |
| Main-process peak RSS | 26,140,672 bytes |
| Provider/source requests | 0 |
| Additional service fees | $0 |
| Production writes, branches, deployments or model changes | 0 |

Python 3.12.16, SQLite 3.53.1; metrics are on this existing local host and are not a service latency guarantee. Workloads were bounded and complete. No packages, accounts or inference services were needed.

## Implementation And Evidence

- continuation/core/foundation_core.py — reusable domain/store/job/publication module.
- continuation/core/run_core.py — actual regression harness.
- continuation/core/README.md — contracts and reproducible command.
- continuation/core/results/receipt.json — assertion results, runtime, exact input/source hashes and costs.
- continuation/core/results/public — complete generation fixture bundle.
- continuation/core/results/public-stale — newer current facts with older completed analytics and update_pending.
- continuation/core/results/public-unapproved — next-season facts without approved forecasts.
- continuation/core/results/fixture-provenance.json — explicit synthetic versus retained input distinction.

Run from the package root:

    python continuation/core/run_core.py

Implementation content revision: **sha256:b613b782ec34df781d024cb1fc1cc8300e91ad4db15fbcd1d303568db94427f8**. Inputs include hashed retained identity/schedule records and the full supplied maintenance/verification handoff texts. The receipt's source_hashes cover the Python producer and harness. The final package manifest should additionally cover documentation and the separate independent reader.

The two schemas serve different purposes. foundation-facts/1 makes essentials available immediately after acceptance; foundation-public/1 advances only when all analytical dependencies name the identical fact revision/hash and official participants. Readers can show newer facts and label older analytics Update Pending instead of presenting a partial generation as current. Export verifies immutable object bytes before atomically replacing each manifest file. There is no cross-file atomic promise between independently advancing facts and analytics pointers; each pointer is self-contained and versioned.

## Independent Review Correction

Root review identified an omitted retry-budget path: handlers that stop after committing a running lease could previously be reclaimed indefinitely because only ordinary caught exceptions applied the three-attempt limit. The core now checks the persisted attempt budget before reclaiming an expired lease, records a terminal dead-letter result and revokes the old claim token. A regression test interrupts three claimed handlers with controlled SystemExit events, advances the supplied clock beyond each lease and proves the fourth call executes no handler. A second assertion verifies three attempts and a revoked claim token. This is a controlled handler/lease interruption test, not a claim to have killed three operating-system processes in this continuation run.

The entire updated 62-assertion harness passed. No budgets were increased and no failing case was excluded. Earlier P1's distinct actual subprocess-termination evidence remains preserved.

## Limitations And Next Engineering Boundaries

All official-field selections, scores and model-number examples are **synthetic fixtures**. They demonstrate contracts, not actual CFP selections or predictive quality. Preserved canonical school IDs and schedule identity do not establish a nationwide player identity graph. No statistical or simulation methodology changed.

The job claim token fences completion commits in this SQLite job table. It does not fence arbitrary external handler side effects: a paused handler can continue after its lease expires. Any real adapter must use idempotent input-bound effects or resource-specific fencing before distributed execution; this kernel does not claim general exactly-once side effects. The four-delivery stale-batch case is narrower: an already terminal batch is not reexecuted.

The baseline mechanism is a reusable due-job/watchdog function, not an always-on scheduler. Its handler was controlled; there is no new source acquisition, unattended automation or hosted availability claim. SQLite is the local reference implementation; remote D1/Worker/Postgres semantics, credentials, rate limits and public internet serving remain unproved.

The current schema deliberately refuses implicit identity or schedule rewrites. A reviewed revision/merge procedure is still needed for legitimate kickoff/identity corrections. Season phase materialization uses caller-supplied at; a production adapter must supply a trusted clock and enforce intended current-versus-historical routing. Existing report.py and production workflows remain untouched and are not thereby multi-season.

Public export contains no raw provider feed. The manifest's method version is a fixture-preservation label, not a new validated engine promotion. A real analytical runner must consume the pinned immutable input envelope and preserve the original model configurations/seeds, as demonstrated separately by P4.

These results advance reusable nonproduction engineering while preserving the full 104-requirement vision. They do not mark all 104 requirements implemented or authorize reconstruction/migration. Production remains in essential maintenance under its existing ownership.
