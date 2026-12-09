# Hosted Worker Implementation — Local Emulation Evidence

**Status: actual source and local D1/workerd demonstrations completed; no hosted deployment.**

The approved three-role structure is prepared: cfa-proof-facts (publisher), cfa-proof-scheduler (one cron only), and cfa-proof-reader (static/PWA assets plus config; no cron). There is no observer Worker. The root's external reader provides the independent observation layer.

## Actual Result

- 49 meaningful checks passed in the latest complete test run.
- Local full-suite wall time: 4287.510 ms.
- Node harness CPU: user 1598001 microseconds; system 619002 microseconds.
- Node peak resident memory: 224,309,248 bytes. Child workerd is excluded; these are not edge-worker memory or CPU figures.
- D1 emulation metadata reports size_after=143,360 bytes for the tested database; this is local emulation, not hosted physical usage.
- Runtime: Node v24.22.3, Miniflare 4.20260730.0.
- New service accounts, external deployments, football-provider requests and added service fees: zero.

The tests execute actual workerd publisher fetch requests and an actual workerd scheduled-handler dispatch with emulated D1. They cover HMAC authorization, nonce replay, stale signatures, body contracts, unknown identities, disabled real sources, invalid calendar dates, atomic complete polls, concurrent revision CAS, concurrent idempotency collision, provisional/verified correction history, same canonical teams across seasons, rejected cross-season games, transaction rollback, idempotent scheduled slots, source-disabled timing records, expiry before writes, daily caps including redelivery, atomic snapshot/observation byte budgets and physical-stop flags.

The current source SHA-256 of worker.mjs is **5aa5106df036115d245ba794201d0b57b0516f629cf806648bdacc5b5ed2b991**. Receipt source hashes, the locked dependency tree, full stdout/stderr, independent-reader fixture exports and an implementation manifest are retained in results/.

## Boundaries Preserved

The Worker contains no analytical model code and never downloads source data. All test observations are synthetic. It reuses the Python continuation's contracts conceptually, but does not replace or edit those prior modules/evidence. Canonical IDs come from retained NCAA identities; two-season membership is represented with a composite key rather than overwriting a global season.

Current immutable facts are served as canonical JSON with a matching versioned manifest/hash. A successful ingest is not called independent public verification: the response brackets commit call times, and public_verified_at remains null. Actual event timestamps remain null when unknown; no detection-to-public timing substitutes for final-whistle or official-release timing.

The scheduler records due/start/lag and enqueues a missed baseline without requiring a game window. It does not perform that baseline acquisition or fabricate a completed result. All provider adapters remain disabled.

## Review Corrections And Failures

A new concurrent-idempotency test exposed an HTTP classification defect: a changed payload under a reused key could return 400 on one timing path instead of the required 409. The rejected request did not overwrite facts. The handler was corrected, the failure stderr retained, and the full suite rerun.

Independent root review identified that a team ID primary key plus a single season column could not represent the same school in a later season. The schema now uses (id,season), with actual D1 tests for reused canonical IDs and cross-season isolation.

Root resource review also rejected optimistic storage extrapolation. The code now reserves actual UTF-8 bytes atomically, with 8 MiB total revision payload and 8 MiB observation payload ceilings. It rejects further content before head publication when either reservation fails. Returned D1 size_after at or above 40 MiB latches future writes off. That latch and its ingest/scheduler refusal paths are tested; an exact physical 50 MiB maximum is not claimed. SQL metadata/index/admin writes are outside canonical byte counters.

A final expiry review identified that the HTTP handler initially captured its clock before streaming a request body. It now refreshes and rechecks the clock immediately after the body completes and passes that fresh time to authorization/ingest. Expiry is also rechecked immediately before each new quota/publication/cron mutation batch. The actual workerd regression streams half a small body, delays the remainder by 250 ms across STOP_AT, verifies 410, and verifies unchanged D1 nonce/batch/ticket/head counts. The entire 49-check suite passed. Operations already admitted before a boundary can still finish later; instantaneous cancellation remains explicitly unproved.

## Deployment Hold And Next Evidence

The .toml.example files contain invalid placeholders and are preparation, not deployed resources. README.md gives precise seed, secret, config and fixture-upload steps. The SQL generator was executed locally and wrote results/proof-seed.sql without contacting a database or account. The upload helper is dry-run by default and only sends after an explicit --send to the exact proof origin pattern.

STOP_AT is validated as at most fourteen days and gates execution before D1. It does **not remove a Cloudflare cron trigger**; expired invocations can continue to arrive and be refused. The scheduler must not be deployed until external finite automatic control-plane teardown is actually verified. The owner must not be assigned manual shutdown, and no broad account token may be stored in the Worker. In-flight operations admitted before a deadline can complete afterward; instantaneous cancellation is not claimed.

Still unproved: Free-plan/account suitability, actual 10 ms CPU fit, edge scheduler delay/miss/recovery over fourteen days, source latency/permission, public internet/CDN behavior, robust automatic teardown, and the permanent 95%-within-five-minutes objective. Accounts and source acquisition remain separately gated. Local emulation success does not authorize production migration or full reconstruction.

No existing 104 product requirement was removed or marked fully implemented by this proof.
