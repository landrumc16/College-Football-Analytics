# Hosted Validation Worker Package — Not Deployed

This is actual deployable Cloudflare Worker/D1 source, with workerd/Miniflare integration tests. It is **not evidence of hosted operation or Free-plan CPU suitability**. No Cloudflare account, resource, credential or deployment was created by this work.

Exactly three approved proof roles:

| Role | Code | Bindings / scheduling |
|---|---|---|
| cfa-proof-facts | worker.mjs, ROLE=publisher | One staging D1 binding STATE and an ephemeral INGEST_SECRET; no cron |
| cfa-proof-scheduler | worker.mjs, ROLE=scheduler | Same staging D1; the only one-minute cron; no ingestion key or provider credentials |
| cfa-proof-reader | reader-worker.mjs plus ../reader/public | Static assets ASSETS and PUBLIC_FACTS_ORIGIN/STOP_AT; no cron, database or secret |

There is no observer Worker and no second cron. Independence comes from a separate external reader/observer; another Worker is not an independent provider.

## Local Reproduction

From this directory:

    npm ci --ignore-scripts --no-audit --no-fund
    npm test

Node 24 was used. package-lock.json pins Miniflare 4.20260730.0 and workerd dependencies. npm package installation is a local software dependency, not a service subscription. The emulator is configured cf:false and binds loopback; it does not fetch Cloudflare metadata. Test football observations are synthetic and no source API is contacted.

The regression uses actual workerd execution for publisher fetch requests, real emulated D1 batch semantics, and an actual workerd scheduled-handler dispatch. Some narrow helpers/expiry checks are called directly with the emulated D1 binding; these are labeled by the test names. Local clock and wall time are not edge CPU time or a hosted scheduler measurement.

## Public API

- GET /v1/manifest?season=2026 -> schema hosted-facts-manifest/1, season, facts_revision, facts_sha256, artifact {path,sha256}, official_field, synthetic, phase, methodology_version, source_snapshot.
- GET /v1/facts?season=2026&revision=N -> immutable exact canonical JSON bytes matching artifact.sha256; no revision selects the current head. ETag carries the hash; Cache-Control is no-store.
- GET /v1/status?season=2026 -> proof role, last scheduled/actual tick, current revision, STOP_AT, disabled source state; it explicitly says cpu_free_tier_verified:false.
- POST /v1/ingest -> signed, bounded, fixture-only batch. It is available only on the publisher with ENABLE_FIXTURE_INGESTION=true.

Reader wrapper GET /config.json returns {facts_origin,stop_at,synthetic:true} without a secret. All other reader paths use env.ASSETS.fetch. Root owns the independent reader/PWA asset implementation.

CORS allows only the exact configured READER_ORIGIN. It is not a write credential and is not presented as authentication: the public facts endpoint is intentionally public. Ingestion has no browser-CORS allowance and requires a separate HMAC.

## Ingestion Contract And Signing

Body: {batch_id,season,expected_revision,observations}. Maximum 16,384 UTF-8 bytes, eight observations, and 65,536 bytes in a snapshot. Each observation has exact supported fields and explicit synthetic provenance. Allowed sources are fixed fixture sources; a real:disabled row remains disabled and REAL_SOURCES_ENABLED must equal the literal false string. No code path fetches any football source.

HMAC-SHA256 signs these newline-separated values:

    HTTP method
    path (no query string)
    X-Proof-Time (timezone timestamp)
    X-Proof-Nonce
    SHA-256 of exact request body bytes

Headers: X-Proof-Time, X-Proof-Nonce, X-Proof-Signature. MAC verification uses WebCrypto; the key must have at least 32 characters and is never printed. Timestamps must be within 90 seconds. Nonce uniqueness and durable daily admission are transactional. Replays are rejected, including a reuse of valid authorization. Fresh authorization can retrieve the terminal result of the same byte-bound batch; changed bytes under that ID conflict.

The local-test-only literal key in test.mjs is not a real credential and **must never be deployed**. Supply an ephemeral secret only after staging access and the no-charge plan are confirmed.

## D1 Correctness Boundary

D1 batch() provides the transaction; no unsupported BEGIN/SAVEPOINT SQL is issued through the Worker binding. Accepted snapshots and immutable revisions are conditionally written only if the expected head revision, unique batch token, authorized budget ticket and byte-budget reservation agree. All required changes commit together or roll back together.

- Team membership uses composite PRIMARY KEY(id,season); canonical IDs can recur in different football seasons. Game lookup is filtered by season.
- Game identities must match the registered participants/kickoff. Scores must be nonnegative safe integers with unequal finals.
- Observation and publication times are normalized, with valid calendar dates and explicit timezones. A newer retrieval cannot authorize older source content.
- Conflicting results from insufficient authority are quarantined. Authoritative fixture corrections retain a prior-observation link; older provisional revisions remain addressable.
- Polls require a complete 25-team field; official selections require exactly 12 fixture teams and an explicitly permitted selection authority. Whole snapshots, never partially updated ranks, are activated.
- Stale/duplicate-only batches become terminal superseded results. Four resends do not reprocess them.
- Concurrent whole poll requests with the same expected head have at most one different-payload winner. Changed bytes under a concurrently reused batch ID return 409 instead of claiming false publication.

This is a narrow proof schema, not a complete production sports database. The proof phase string, fixed 12/25 sizes and synthetic fixtures are deliberate experiment scope. The Python continuation's permanent-season and analytical dependency contracts remain intact; no new forecasts or model changes are introduced.

## Scheduler And Timing

The only scheduled role records slot, scheduled_at, started_at and lag_ms; duplicate slots are idempotent. It catches up a missed daily 11:23 UTC baseline by enqueuing one input-bound job regardless of game window. A queued job is not a completed acquisition. **Sources remain disabled and the scheduler never calls a football provider or publisher**.

Each accepted fixture retains actual_event_at/evidence (null unless explicitly documented as a fixture), source publication/availability, observation, server receipt and validation. Ingestion responses bracket the D1 publication call with commit-start and commit-return timestamps. These bracket a local operation, not the independent public availability instant. public_verified_at remains null until an independent observer provides its own receipt. No detection-to-public timing is relabeled actual-event-to-public.

## Expiry And Resource Guards

START_AT and STOP_AT are mandatory and must span at most fourteen days. The code checks expiry at entry, refreshes its clock after request-body streaming before authorization/ingest, and checks again immediately before quota/publication/cron mutation batches. The actual workerd delayed-body regression crosses STOP_AT by 250 ms and verifies 410 with unchanged nonce/batch/ticket/head counts. After expiry it refuses reads/writes and scheduled work. In-flight operations admitted before the boundary can complete afterward; instantaneous control-plane cancellation is not claimed.

**STOP_AT does not remove a Cloudflare cron trigger.** An expired scheduled handler can still be invoked and refused. Therefore do not deploy the scheduler trigger until a finite external termination mechanism has actually been verified; the owner must not become the manual shutdown process. An external temporary deployment token needs separately verified exact permissions and secure handling. It must never be put into a Worker. Templates deliberately contain invalid placeholders and a prominent scheduler deployment hold.

Enforced application limits:

- At most 128 admitted signed ingestion attempts/day, including terminal redeliveries.
- At most 1,500 unique scheduler ticks/day; one cron over fourteen days is normally 20,160 minute slots.
- At most 8 MiB total retained canonical revision payload bytes and 8 MiB total new observation payload bytes. JavaScript reserves actual UTF-8 byte lengths in the same atomic CAS batch, rather than SQLite character counts. Exhaustion rejects publication without altering the head.
- If D1 reports size_after at or above 40 MiB, a durable physical-stop flag rejects future ingest and scheduler mutations. Miniflare metadata behavior does not establish an exact hosted 50 MiB maximum. SQL metadata, indexes and administrative writes are not part of the canonical-payload counters.
- Privileged schema/seed administration is outside the API gates. Seed only a newly approved proof database, never an existing application database.

Public traffic still consumes the provider's own allowances. App-level quotas do not guarantee an account-wide invoice ceiling, prevent every unauthenticated Worker invocation, or override account plan configuration. Actual free-plan status, binding counts, D1 size/rows, Worker CPU and automatic teardown must be independently verified before deployment and throughout the observation.

## Deployment Preparation — Approval/Access Gated

Do not execute these commands merely because they appear here. They describe the next staging-only procedure after root verifies access, free-only configuration, no payment commitment, exact resource IDs, dates and automatic teardown.

1. Verify the account is on the intended free plan and contains no ambiguous production binding; identify a **new** cfa-proof-state D1 database only. Do not create a paid account or upgrade a plan.
2. Prepare the schema/seed locally:

       node make-seed-sql.mjs /absolute/private/path/proof-seed.sql

   This writes a local SQL file only. It contains synthetic fixtures and retained canonical school IDs, not source-fetched finals or actual CFP selections.
3. After approval of the exact new staging D1 ID, execute that SQL **once** against the proof database through the approved deployment route. The script creates tables; it is not a production migration and should fail on an already initialized database.
4. Copy the three .toml.example files to private deployment configurations; replace database ID and exact cfa-proof facts/reader staging origins. Set explicit UTC START_AT/STOP_AT with at most fourteen days. Do not reuse any production routes or secrets.
5. Add an ephemeral random INGEST_SECRET to the facts Worker only; never store it in source, TOML variables, browser config or logs. Deploy facts and static reader only after staging access/free-only confirmation.
6. Verify genesis manifest plus immutable raw bytes from an independently configured reader. Then send a reviewed synthetic fixture using the helper's explicit --send flag:

       node upload-fixture.mjs https://cfa-proof-facts.<approved-stage>.workers.dev reviewed-batch.json --send

   The helper otherwise performs a dry run and makes no requests. It reads an already supplied ephemeral INGEST_SECRET and rejects non-proof origins/non-synthetic rows. It does not create an account, discover credentials or query football providers.
7. Deploy the single scheduler trigger only after the external automatic teardown mechanism has been tested and its exact target/permissions verified. No second cron or observer Worker is needed.
8. Record independent endpoint verification, source-disabled state, scheduler due/start/miss/recovery data, CPU/row/storage metrics and all failures over the approved finite observation period. Real five-minute football coverage remains untested because live sources are disabled.
9. At stop, verify deletion/disablement of the cron control-plane trigger and revoke the temporary token/ingestion key through the approved automatic mechanism. Preserve receipts and confirm no recurring invocations remain. STOP_AT alone does not satisfy this closure test.

## Evidence And Known Limitations

results/receipt.json lists actual assertion results, runtime, source hashes, caps, D1 emulation metadata and host metrics. results/reader-fixture.manifest.json and reader-fixture.facts.json are actual exported Worker responses for independent reader integration. execution.stdout/stderr preserve the latest run. review-key-collision-failure.stderr retains a failed race assertion that exposed an incorrect 400-versus-409 response; the code was corrected and the complete suite rerun.

No external accounts/deployments, live-source requests, paid services or production writes occurred. CPU and RAM measurements in the receipt cover the Node harness only and exclude child workerd; Free Worker CPU fit and hosted scheduler reliability remain unproved.

Primary API references checked: https://developers.cloudflare.com/d1/worker-api/d1-database/ and https://developers.cloudflare.com/workers/testing/miniflare/storage/d1/ . Same local-emulation success is not production acceptance.
