# Hosted Proving Environment — Concrete Approval Proposal

Prepared from primary provider documentation retrieved December 7, 2026 UTC. **Proposal only: no account creation, credential inspection, deployment, external write, scheduled execution or source activation was performed.**

## Recommended Decision

Approve one **finite, nonproduction Cloudflare Workers Free + D1 Free proving environment**, subject to the setup gates below. Use it to test the local essential-publication design and actual timer behavior. Keep the production app, GitHub workflows, analytical models and acquisition quota unchanged.

Do not add R2, Workers AI, KV, Queues, Durable Objects, Pages, a domain, paid plan or a new data provider. A small D1 store and compact exported evidence suffice for this proof. This is an architectural test of B, not a production stack selection or migration approval.

**Zero additional recurring service cost is plausible only while the account is genuinely Free-only and all requested products remain free.** The proposal does not assume the owner's account state, available quotas or independent observer hardware. It stops if setup requires a card, paid upgrade, broader access, new source rights or a new expense.

## Exact Resources and Ownership Requested

| Resource | Proposed Name | Role / Boundary |
|---|---|---|
| Dedicated owner-controlled Cloudflare account | CFA Foundational Proof | Andy owns sign-in, recovery and billing. Free-only, no payment method or production workloads. An existing qualifying isolated Free account can be used only after its state is verified; none was probed. |
| Scheduler Worker | cfa-proof-scheduler | One minute cron; public HTTP disabled; emits synthetic due markers and observes only explicitly admitted sources during bounded windows. |
| Essential facts Worker | cfa-proof-facts | Validates small experimental observations, writes an atomic versioned snapshot/pointer, serves public GET/HEAD data. Internal ingest requires a per-Worker secret; public mutation requests without it fail. |
| Static experimental reader Worker | cfa-proof-reader | Separate-origin reader/PWA and manifest freshness test. No production UI changes or access to provider credentials. |
| One D1 database | cfa-proof-v1, binding PROOF_DB | Only experiment state, timing, permitted normalized facts and snapshots. Target ≤25 MB; stop at 50 MB. No raw CFBD corpus. |
| One finite cron configuration | * * * * * on scheduler only | Fourteen real elapsed days, plus a separately reported setup/propagation window. No other new persistent schedule. |
| Independent encrypted evidence copy | Existing owner-controlled private destination identified by companion recovery proposal | SQL export + normalized JSON + checksums; ≤100 MB encrypted pilot cap. No destination is assumed approved or writable here. |

Names become account-local resource names. The owner's available workers.dev subdomain determines final test URLs; no domain purchase, DNS change or production-origin move is requested. No resource IDs, tokens or keys have been invented.

Deployment permission should use a temporary account-scoped token limited to the needed Worker-script and D1 operations on this dedicated account, with custom expiry by day 16. No global API key, billing, DNS, account-membership or unrelated-account permissions. Exact available permission names and scope are reviewed during approved setup; stop if broader access is required. The deployment token never enters the runtime or browser. The runtime only receives D1/service bindings and a generated ingestion secret. The independent observer receives public read-only endpoints and hash manifests, not write credentials. Owner sign-in/2FA stays in the owner-controlled flow.

## Current Provider Limits and Their Implications

These are documented limits, not observed fit, entitlements or service guarantees. Sources: [Workers pricing](https://developers.cloudflare.com/workers/platform/pricing/), [Workers limits](https://developers.cloudflare.com/workers/platform/limits/), [D1 pricing](https://developers.cloudflare.com/d1/platform/pricing/), [D1 limits](https://developers.cloudflare.com/d1/platform/limits/), [Cron behavior](https://developers.cloudflare.com/workers/configuration/cron-triggers/).

| Item | Documented Free Limit | Pilot Treatment |
|---|---|---|
| Worker requests | 100,000/account/day | Planned total ≤20,000/day; free quota exhaustion is failure, not permission to pay. |
| CPU per HTTP / cron invocation | 10 ms / 10 ms | **Untested hosted fit.** No Python simulation, national feed scan, AI or large parsing in the Worker. Report exceededCpu/1102 failures. |
| Worker memory | 128 MB | Payload limits and streaming reads; no large retained buffers. |
| External subrequests / waiting connections | 50 per invocation / 6 simultaneously | Pilot max two source fetches per tick and bounded D1 work; redirects also consume requests. |
| Cron triggers | 5/account | Use exactly one. UTC schedule, no native date-limited cron contract. |
| Cron propagation | Up to 15 minutes; invocations can be missed before effective | Freeze intended START_AT in advance after warm-up allowance; report setup misses separately and preserve overall evidence. Never choose the start retrospectively to hide misses. |
| D1 reads / writes | 5 million rows / 100,000 rows per day | Application budget ≤250,000 read rows and ≤25,000 written rows/day, including scans and indexes; capture actual D1 metadata. |
| D1 storage | 500 MB/database, 5 GB/account | One hot database target 25 MB; stop at 50 MB; no sharding to manufacture free capacity. |
| D1 recovery window | 7 days Time Travel | Not an independent fourteen-day evidence archive or cross-account backup. Export independently. |

Worker network wait is distinct from CPU execution. Small local elapsed time cannot establish that a payload parses below the hosted CPU limit. D1's query/batch APIs and SQL transaction semantics must be adapted and tested, not assumed identical to Python SQLite BEGIN IMMEDIATE. Keep primary reads initially; read-replication/session guarantees require separate verification. [D1 API](https://developers.cloudflare.com/d1/worker-api/d1-database/) and [read consistency](https://developers.cloudflare.com/d1/best-practices/read-replication/).

## Billing and Hard-Zero Gates

Cloudflare's official [Workers product page](https://www.cloudflare.com/products/workers/) advertises starting free without a credit card. The actual signup/account state is unverified. The Workers documentation says Free is the default. D1 Free exhaustions return query/storage failures. No R2 billing activation is required because R2 is excluded.

Before creating resources, the approved operator must verify and record non-sensitive evidence that Workers is Free, the account has no paid subscription/payment method or billable pilot products, and quotas are available. If the signup flow demands payment information or an upgrade, stop and bring back the exact requirement. No “temporary” card entry, free trial with automatic conversion, billing attachment or upgrade is implied by approval of this proposal.

The zero-cost boundary comes from **remaining on Free-only products**, not a paid budget alert. Current [spending-limit documentation](https://developers.cloudflare.com/workers/platform/spend-management/) explicitly warns that paid usage may continue before reporting/blocking takes effect, the subscription fee remains, and other products are outside the limit. A $0 alert/limit on a paid account is therefore not accepted as equivalent to a no-expense account.

Application counters reduce use but cannot stop arbitrary internet requests from counting as Worker invocations. A hostile/broken client can exhaust the account's Free quota and interrupt the experiment; it must not create permission to upgrade. A dedicated account prevents this proof from consuming production free allowances. Record all quota refusals and lost observation slots as failures/limitations rather than excluding them.

## Finite Workload

Keep three classes separate in both storage and conclusions:

1. **Synthetic scheduler:** 20,160 intended minute slots over fourteen real days. Each records scheduledTime, handler start/end, duplicate count, failure and recovery state. A virtual clock or fast local loop cannot satisfy this gate.
2. **Synthetic publication:** at most 336 ordinary hourly revisions plus a bounded 1,000-observation fault corpus. Small normalized snapshots target about 1 KB; do not materialize 128 KB every minute. Test interruption, retry, duplicate/stale/conflicting observations, complete ranking atomicity, independent reads and unrelated research/browser/prediction/history failures. These do not count as completed live football events.
3. **Existing authorized source observations:** disabled by default. At setup, admit only exact already-authorized endpoints and actions after reviewing the current permission record and robots policy. Initial calendar candidates already appear in the retained project registry: Texas Tech's football ICS and Big 12's football ICS. No ESPN/CBS/AFCA/restricted source, CFBD key or production quota is activated. Ranking observation can use only an existing permitted adapter; if rights, actual release clocks or calendar opportunity are unavailable, its result stays insufficient evidence.

Source reads are capped at two endpoints/tick and four predeclared observation hours/day, with at least 60 seconds per endpoint and max(30 seconds, the publisher's stated crawl delay) between requests to a publisher. No “catch-up burst” bypasses this policy. Source responses cap at 256 KB, ingest fixtures at 8 KB, and public snapshots at 128 KB. Requests have a ten-second source timeout; transient retries are bounded to two attempts and respect the same interval. Unknown robots/authorization, unexpected redirect hosts and oversized payloads fail closed. No copyrighted full-text/video/transcript archive is created.

Projected pilot calls are comfortably below request allowances, but they are **estimates** until account metrics are captured. D1 row scans/index writes are measured rather than inferred from HTTP request counts. Abort/defer on account-plan mismatch, schema/integrity violation, exceeded CPU, permission uncertainty or storage/counter caps; preserve evidence and never substitute new sources automatically.

Conservative peak-day estimate: 1,440 scheduler invocations + 24 hourly publications + 480 source-observation/ingest invocations + 2,880 two-vantage minute probes + 5,760 two continuously open thirty-second readers + 1,000 one-time fault-phase invocations + 48 shell loads = **11,632**, below the pilot's 20,000/day design budget. This deliberately double-counts some overlapping observations and counts static loads conservatively. It is a proposed resource reservation, not measured load or provider-guaranteed capacity; CPU and D1 row accounting remain measured stop gates.

## Independent Public Readback and Actual-Event Timing

The test facts endpoint is cfa-proof-facts.<owner-subdomain>.workers.dev. The reader runs at the separate cfa-proof-reader origin. Allow only that exact origin for GET/HEAD/OPTIONS CORS; no credential cookies, unrestricted write CORS or production app endpoint change. Use no-store manifest responses and hash-addressed immutable snapshots. Verify ordinary URLs/cache paths, not only cache-busted requests.

The reader polls the small manifest every thirty seconds and refreshes on foreground/visibility. Test long-open sessions, pause/resume, Android/PWA behavior, schema mismatch, partial revision fetch and retained coherent prior snapshots. This is a small experimental reader, not the unchanged app declared migrated. workers.dev is appropriate to this noncritical proof; Cloudflare recommends custom routes/domains for business-critical production. Its managed Browser Integrity Check can block some automated clients before Worker execution; use an honest identified observer agent and record blocks. [workers.dev documentation](https://developers.cloudflare.com/workers/configuration/routing/workers-dev/).

An **existing authorized host outside Cloudflare** must record public responses independently. A second existing device/network should verify event-window and foreground observations. Availability of those hosts is not presumed: the temporary chat execution environment is not an assured fourteen-day monitor. The consolidated approval must name the actual observation host(s) before the soak begins. No new paid monitoring account is requested. Another Worker inside the same provider is not an independent external vantage point.

Maintain actual event time/bounds, source first availability, detection, validation, acceptance, manifest activation, ordinary public read and app observation as separate evidence. A manually or officially evidenced final whistle/release clock requires provenance and precision; a feed-update timestamp or estimated end time cannot replace it. Unknown event clocks remain unknown and cannot count as successes.

Keep the permanent **≥95% within 300 seconds of the actual event** objective. Show games, AP, Coaches, CFP and selections separately. Target the original 100-game/six-release representative sample with confidence intervals, unknowns and full eligible denominators. Fourteen days may not contain the needed releases or representative games. If so, the scheduler/fault experiment can pass while the live five-minute objective remains insufficient evidence. Do not silently extend the measurement phase or claim a synthetic result proves the SLO.

## Local Preparation and Hosted Acceptance

Wrangler/Miniflare/workerd support local Worker/D1 and scheduled-handler testing. This can run before account setup using local bindings only; no login, remote binding, --remote or deploy command is needed. Local emulation is useful for API compatibility but **does not enforce every hosted limit or prove scheduler reliability**. [Local development](https://developers.cloudflare.com/workers/local-development/), [D1 local](https://developers.cloudflare.com/d1/best-practices/local-development/), [scheduled handler](https://developers.cloudflare.com/workers/runtime-apis/handlers/scheduled/).

The supplied wrangler.inert.template.json deliberately has no entrypoint, account/database ID, enabled route or cron. It cannot be treated as a deployment-ready approval. The SQL draft names bounded proof tables only; no account was contacted and the schema is not a proven D1 migration.

Hosted acceptance retains original thresholds: scheduler p95 lag ≤30 seconds, ≥99% observed slots, skipped-slot recovery ≤120 seconds; accepted-to-ordinary-visible p95 ≤60 seconds; zero unsafe overwrite/partial poll/unrecovered accepted event; exact protected numerical preservation. Measure provider CPU/errors and D1 row/byte use. Any hosted API/CPU/transaction mismatch changes the architectural recommendation rather than the criteria.

## Export, Shutdown and Reversal

Use D1 SQL export plus normalized JSON and a SHA-256 manifest; encrypt before writing to the separately verified private recovery destination. Do not publish a raw export endpoint. Verify restore and hashes before deleting evidence-bearing resources. D1 exports are SQL, not directly portable raw SQLite file copies. [D1 import/export](https://developers.cloudflare.com/d1/best-practices/import-export-data/).

Cron does **not** have a native end date in the proposed configuration. Every handler therefore checks a frozen STOP_AT; after it, no source acquisition, new acceptance or mutation is allowed, while final read-only evidence can remain visible. This alone does not delete the trigger or stop invocations. The authorized operator must remove the single cron at day fourteen, disable ingest, and verify shutdown after the propagation window. If the control plane is unavailable, the expiry gate prevents continued acquisition but scheduler invocations may continue until removal; disclose this limitation. Do not embed a broad account-management token in the Worker merely to self-delete it.

After final export/restore validation: remove cron, revoke temporary operator token and ingestion secret, remove test bindings/Workers/database, verify deletions, preserve the encrypted evidence and code revision, and record no production endpoint/cutover occurred. Keep owner account closure/deletion as a separate owner action. Any extension beyond fourteen measurement days needs another owner decision.

## Alternative Considered

| Option | Strength | Why It Is Not the Preferred Hosted Proof |
|---|---|---|
| Existing GitHub Actions + Pages | Reuses code and current public standard compute; no new production changes needed for read-only baseline | Existing schedules can delay/drop and are no more frequent than five minutes. A dedicated minute-timer/facts independence proof cannot be established by repeating the same shared service boundary. Continue observing existing runs read-only. |
| Dedicated new GitHub staging repository | A possible $0 finite synthetic publication comparison after approval | Requires new repository/workflow permissions and still shares Actions/Pages availability. Not requested in this packet because it adds resources without resolving the main timer hypothesis. |
| Workers Free + D1 Free | Independent provider runtime, thin facts/store experiment, no domain/card requirement advertised | Selected as a hypothesis; 10 ms CPU and actual readback/scheduling remain acceptance risks. |

No additional provider account is justified for this proof. If Cloudflare Free cannot satisfy measured bounds, report that failure and revisit the runtime within a new concrete decision; do not automatically fall into a paid tier or third vendor.

## Consolidated Approval Requested

The owner would authorize **only** the named three Workers, one D1 database, one finite fourteen-day cron, temporary narrow credentials, explicitly reviewed already-authorized observation endpoints, named existing external observer host(s), and the companion verified private recovery destination. The approval must also identify the operator responsible for verified shutdown. Dates are set prospectively in the signed run configuration once these prerequisites exist.

It would authorize no production deployment/migration, app origin change, prediction-method change, new source permission, recurring service charge, billing attachment or indefinite automation. If any prerequisite cannot be met at $0, continue local work and present the specific blocked portion rather than create resources.

Machine-readable accompanying files: provider-limits.json; resources-and-access.json; observation-plan.json. Offline drafts: schema-proposal.sql; wrangler.inert.template.json.
