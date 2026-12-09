# Finite Hosted Proof Operations — No Owner PC or On-Call Duty

**Prepared, not deployed.** The local observer/control tests passed; the fourteen-day hosted measurement has not started. This operational revision supersedes the earlier proposal's assumption that the owner would keep a PC running, keep separate offline keys or personally remove the cron. It creates no account, repository, secret or schedule by itself.

## Selected Host Arrangement

Use the proposed **new dedicated PUBLIC repository** landrumc16/College-Football-Analytics-Foundation-Proof for one manually started GitHub Actions workflow. Creation and resource/secret access require the owner's consolidated approval. Do not put the observer in the production repository or use private-repository paid compute. Do not buy a service or create another GitHub identity.

The inert finite-observation.template.yml is stored outside .github/workflows. After the approved repository exists, a reviewed copy can become .github/workflows/finite-observation.yml. It has:

- One workflow_dispatch trigger, no cron, workflow_run recursion or API dispatch chain. Every job requires github.run_number == 1 and github.run_attempt == 1; repeat dispatches and reruns cannot observe or clean up. Before the first dispatch, the setup operator verifies this newly created repository has no previous workflow runs, no existing evidence directory and no other enabled workflows. Do not rename the workflow, delete evidence or create replacement workflows to bypass this single-execution gate.
- At most sixty explicitly dependent segments; only one can run at a time. Each runs at most 5 hours 45 minutes with a six-hour job ceiling; every public read checks the absolute signed STOP_AT.
- A single final cleanup job with always(), which attempts to remove only cfa-proof-scheduler's cron and preserves success/failure evidence.
- No third-party Actions dependency: jobs obtain the public repository, check out the dispatch's exact code SHA and execute standard-library Python.
- Own-repository contents:write only to retain bounded public observation bundles. It cannot target the production repository. No Actions cache, artifact service, private compute or Pages deployment is requested.

Sixty short-of-six-hour segments leave setup/preservation margin. Fifty-six six-hour jobs leave no such margin; fifty-six 5h50 segments only provide 326h40 of potential observing time, less than fourteen days. The absolute deadline, not job-count arithmetic, ends the test. A segment exports go_next only after normal bounded completion. Any missing output, observer failure, production queue or visibility uncertainty stops all later dependent jobs before runner allocation, then the final cleanup attempts to end the proof. This avoids a matrix of sixty immediate retries.

GitHub's [limits](https://docs.github.com/en/actions/reference/limits) specify six hours per hosted job and thirty-five days per workflow run. Standard public runners are [free](https://docs.github.com/en/billing/concepts/product-billing/github-actions); private/internal usage and storage are distinct. [Public Linux runners](https://docs.github.com/en/actions/how-tos/write-workflows/choose-where-workflows-run/choose-the-runner-for-a-job) are finite shared resources, not reserved capacity. No fourteen-day queue, uptime or dispatch guarantee is claimed.

**Shared-concurrency limitation:** a separate repository under the same owner still shares the account's concurrency allowance (documented Free example: twenty jobs). This proof consumes at most one observer job at a time, plus its final cleanup. It must not be described as having guaranteed zero effect on production Actions queues. Before dispatch, check that the owner approves this bounded single-slot use and the current account has headroom. If production is queued or capacity cannot be established, defer the hosted observer and leave its acceptance unproved; never change production settings to make room. guarded_segment.py performs a public read-only production-queue check before observation and every sixty seconds, covering queued, pending and waiting runs. Any matching work or permission/API uncertainty writes a pause receipt, stops the observer and marks go_next=false; all later segments skip and final cleanup runs early. No production workflow is canceled. This cannot grant priority before the first proof runner is allocated, or guarantee instantaneous response to an arrival between checks; dispatch remains blocked without initial headroom/permission evidence.

## Minimal Owner Decisions, Managed Execution

| Item | Owner Role | Authorized Operator / System Role |
|---|---|---|
| Cloudflare account | Complete initial owner sign-in/account agreement and 2FA when needed | Verify Free-only/no-card/no-paid-product state before resources; stop on billing requirement |
| New PUBLIC proof repository | Approve creation and bounded one-slot public test | Create only the named repository; no production branch/workflow edits |
| Narrow credentials | Approve which system may hold them | Generate/store managed GitHub secrets through secure setup; do not expose values in chat or reports |
| Fourteen-day observation | Approve finite scope once | Start one dispatch; GitHub runs it without the owner's PC |
| Shutdown | No routine on-call task | Absolute expiry gates real work; finite workflow attempts control-plane cron removal and records result |
| Recovery evidence | Approve existing eligible private destination as needed | Follow companion recovery design; no manual owner vault assumption |

No local Windows scheduled task, always-on home computer, password-manager workflow, daily manual supervision or new monitoring subscription is required by this selected plan. Optional Windows/local launch commands remain useful only for bounded checks, not the principal host.

## Credential and Data Custody

The observer's public GET requests need no Cloudflare credential. The following managed secrets are different and must not be confused:

- PROOF_CONFIG_HMAC_HEX: a generated 32-byte random HMAC key represented as 64 hex characters, stored as a GitHub repository secret. The run configuration is public but authenticated; ephemeral key materialization stays in the runner temp directory and is removed in an always step. No owner needs to write it down. Its loss does not erase public observation bytes, but would prevent authentication of later continuations unless a new explicitly versioned run is created.
- CF_PROOF_ACCOUNT_ID: the dedicated Cloudflare proof account ID, managed with the cleanup job. It is not proof of a Free plan by itself.
- CF_PROOF_CLEANUP_TOKEN: custom-expiring Workers Script Edit scope for the separate proof account only. No billing, DNS, membership, production account or D1 write scope is needed for schedule removal. The provider scope may cover all three proof Workers rather than one script; do not falsely describe it as a per-cron capability. It is available only to the final cleanup job, never to the browser or observation script, and should expire by day sixteen.
- GITHUB_TOKEN: platform-provided per-job token limited to the new proof repository. contents:write permits that repository's evidence commits; there is no production write permission in this workflow.

Public repository data is limited to synthetic tests, permitted public fact-readback metadata, timing, hashes, code and sanitized errors. No source keys, private raw responses, copyrighted full text, player-private information or recovery decryption keys belong there. publish_evidence.py only bundles the observation log, anchors and optional cleanup receipt, with an 8 MB uncompressed/1,000,000-byte compressed cap per segment. Sixty observation segments plus one cleanup bundle imply at most 61,000,000 compressed bytes; the ordinary repository target including code and metadata remains below 100 MB. actual normal bundles should be much smaller. HMAC authenticates configuration/logs against accidental or unauthorized edits, but a privileged administrator with the key can rewrite local history; independently retained Git commits/anchors are needed for stronger tamper evidence.

## Prospective Configuration and Observation

Use observer.py configure once before deployment to create run-config.json and the temporary HMAC key. Example only; replace host/date identifiers prospectively, never paste secrets into a command:

    python observer.py configure --config run-config.json --key temporary-config.key --start 2026-12-10T00:00:00Z --stop 2026-12-24T00:00:00Z --run-id CFA-proof-example --observer-id github-public-runner --host-owner Andy --clock-source runner-UTC-status-and-response-Date --manifest-url https://cfa-proof-facts.ACCOUNT.workers.dev/v1/manifest

Those dates/hostnames are **not a scheduled or approved start**. The helper refuses unbounded durations and unauthenticated edits. The actual start, stop, approved source windows, endpoint, code revision and configuration hash must be frozen prospectively. Store the generated key securely as PROOF_CONFIG_HMAC_HEX via the approved setup path, then remove the local temporary key. The public config never contains the key. If key custody through managed secrets is not authorized or available, this portion is blocked rather than reverting to owner chores.

Observation uses sixty-second ordinary public GETs and thirty-second slots only within the predeclared event windows. Each probe fetches /v1/manifest, verifies schema hosted-facts-manifest/1, facts_revision and facts_sha256, resolves artifact.path on the same origin, fetches its immutable bytes and verifies hash, revision and season. Redirects and cross-origin artifacts are refused. No cache-busting header or credential cookie is used. Unknown actual event timestamps remain null; provider detection/publication cannot silently become an independent final whistle clock.

Two public reads per probe add roughly 2,880 requests/day for one continuously running minute observer, plus 480 extra requests if four hours use thirty-second slots. This remains within the prior 20,000/day pilot design envelope, but the provider account total must include publisher/reader/source work. A second external geography is not assumed from one GitHub-hosted runner; report that limitation if no existing independent second vantage is available. Do not ask the owner to operate one manually as a hidden acceptance dependency.

Record actual handler/public-read times, latency and errors. Real observer starts after queued/setup gaps are not backfilled. Each hosted segment is a separate authenticated chain. A later aggregator unions actual due-slot IDs across all segment logs against the original full eligible schedule, counting missing slots and failed reads. Never add segment success percentages or use a fast local test as fourteen elapsed days.

The current observer catches resumed gaps, refuses writes/reads after STOP_AT, persists an HMAC chain and anchor, handles STOP markers/signals, and refuses config changes mid-run. An in-flight read started before expiry may finish within its remaining deadline-bound timeout; no new second fetch begins after expiry. Local key/log append-only behavior is not physical storage immutability.

## Shutdown Without Owner On-Call

Every Worker and observer must enforce the same absolute STOP_AT and stop source acquisition/new fact mutations at expiry regardless of GitHub availability. No cleanup credential is placed in the Worker to self-administer its account.

When the finite workflow ends—normally after the deadline, or early after a terminal experiment failure—the final job runs cleanup_cron.py with the approved proof-account credential. It uses the documented [Cloudflare schedules API](https://developers.cloudflare.com/api/resources/workers/subresources/scripts/subresources/schedules/methods/update/) PUT of an empty array, then GET to verify an empty schedule configuration, with at most three attempts. It records only non-sensitive result metadata. The script's default is dry-run; --execute is explicit. It never deletes a production Worker or account.

An empty control-plane schedule can take up to the provider's propagation window to become effective. A GitHub/Cloudflare outage or whole-workflow cancellation can prevent the final job or its confirmation. Consequently **automatic cleanup is an attempted finite operation, not a guaranteed external-control-plane success**. STOP_AT still prevents useful work; an inert trigger may remain until recovery. This is an explicit residual limitation, not an unannounced requirement for Andy to stay on call. If the owner requires guaranteed removal even during both providers' outages, the requirement cannot honestly be met by these free services and must remain blocked.

The local stop_observer.py writes an idempotent STOP marker for an active local invocation only; it does not claim to remove a hosted cron. No cron-based cleanup watcher or indefinite re-dispatch is added. Resource deletion/retention after evidence preservation remains an automated approved cleanup phase when control-plane access is available, with exact success/failure receipts.

## Local Verification Performed

Run from this directory:

    python test_operations.py

Twelve tests passed, including real separate-process loopback HTTP readback, raw hash/revision/season checks, STOP_AT no-fetch, signed-config tampering, chained-log tampering, prospective slot accounting, export secret exclusion mocked PUT-empty/GET-confirm cleanup, and read-only production-queue/unknown-visibility refusal. local-test-receipt.json records execution time, RSS and exact Python-file hashes; local-tests.log retains results. No cloud endpoint, actual cleanup, fourteen-day run, production workflow or source acquisition was exercised. The 60-segment YAML is an inert 138 KB template, below the documented 500 KB workflow-file limit; it is not reported as hosted CI acceptance. The initial guard test used Request.method instead of get_method() and errored; that test-only API misuse was corrected and the full local suite rerun. The failed attempt is retained in local-tests-initial-guard-test-error.log.

## Single Consolidated Approval Boundary

Proceed only after the owner authorizes the named new PUBLIC repository, finite standard-runner capacity, managed secret custody/scopes and one dispatch together with the already proposed Free Cloudflare resources. Account sign-in/plan evidence and available repository/tool permissions must actually exist. This package does not assume they do. No monthly bill, private runner use, new source right, production migration, method change, indefinite schedule or owner maintenance duty is included.

Final bounded-storage check: random incompressible 1.1 MB data is rejected by the 1,000,000-byte compressed cap, and an 8,000,001-byte input is rejected before compression. The initial new test omitted an import; its error log is retained, the import was corrected, and all twelve local tests pass. All sixty-one job conditions were checked for first-run/first-attempt gates; this is static/local validation, not hosted workflow acceptance.
