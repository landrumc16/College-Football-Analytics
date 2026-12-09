# Security And Portability Assessment

## Boundaries Demonstrated

- The validated Python 3.11.18 distribution/build lock, input/configuration hashes,10,000 draws and fixed seeds are preserved. Latest source and independently served payloads reproduce exactly. Interpreter upgrades require a deliberate exact-golden review; no rounding shim or tolerance expansion is proposed.
- The Worker/D1 adapter is a small separate runtime. It does not import protected model code, production credentials, provider acquisition or deploy controls. Sources are fixture-only. The reader has no database binding, signing secret or schedule. Only the scheduler has a trigger.
- HMAC-signed ingestion binds method/path/time/nonce/body hash; WebCrypto verification, freshness and durable nonce checks reject replay. The ingestion secret is not a browser value. Exact field contracts and canonical identities reject unsupported material. CORS is restricted to the specific staging reader; it is not treated as mutation authentication.
- Conditional D1 publication and immutable revision hashes protect concurrent updates. Daily ingestion/tick caps, streamed body bounds, snapshot/observation byte reservations and physical-size stop latching limit useful work. Free provider limits are the outer no-paid-fallback boundary. Application caps cannot prevent public requests from exhausting a Free account.
- Public readback independently validates raw bytes, revision, season and official field. The service worker only caches shell assets. Persistent last-verified facts carry an old receipt and explicit offline/invalid label. Rendering uses textContent, not source-provided HTML.
- The observer uses signed prospective configuration and chained local evidence, one finite workflow, first-dispatch-only gates, absolute expiry and bounded public evidence export. Production queue/visibility uncertainty aborts the experiment. Credentials are scoped to the new proof resources; no production workflow is canceled or changed.

## Residual Risks And Gates

The actual Cloudflare account does not exist yet. Free-only/no-card state, least-privilege scopes, storage usage, hosted10 ms CPU, actual D1 metadata and control-plane teardown must be verified after authorized signup. Miniflare does not establish those facts.

A new public repository exposes only reviewed proof code, fictional fixtures, public normalized test metadata and receipts. Secrets, real private athletic/provider material and private recovery keys must never enter it. Public evidence generation has an explicit allowlist and size caps. Review branch/workflow permissions before enabling secrets; fork/PR triggers are absent. GitHub public runners still share owner concurrency; the guard reduces but cannot eliminate the instant before a runner is acquired.

Automatic expiry and administrative cleanup differ. The Worker stops useful work at STOP_AT without external credentials. Trigger removal is an independently attempted provider API operation. Outages/cancellation can leave an inert trigger, so guaranteed physical removal under simultaneous provider failure is not demonstrated. No unattended availability of ChatGPT/Claude/Andy is assumed.

SQLite and D1 portability is supported by explicit exported contracts, not by copying raw database files between services. D1 exports need normalized JSON/SQL plus schema versions. The richer Python dependency core and the thin D1 proof are distinct implementations; actual engine jobs still need integration without duplicating model arithmetic.

Same-GitHub-account backups do not establish recovery from loss of that account. Key custody in a separate private ChatGPT file is a proposed low-burden proof option awaiting owner choice, not permanent institutional secret policy. Do not substitute plaintext fixtures for the authorized encrypted external-backup acceptance.

The actual browser/installed-PWA gate is blocked by the local missing Chromium binary and denied official distribution download. Browser-compatible module and service-worker handler tests passed; no real rendering or Android installation is inferred from them. A functioning approved browser host must execute the retained acceptance script and installed-app observations.

## Independent Verification Assignment

Claude should verify the latest pinned source tree/public deploy markers; reproduce exact model outputs and archives using the locked interpreter; review API signature/nonce/CAS races and byte-budget logic; challenge stale/season/official-field contracts; verify external expiry/cleanup and real Free account state; audit public evidence/secret boundaries; and restore from an actual approved external backup without primary access. All 104 product requirements remain release acceptance obligations. No verification success grants merge or migration authority.
