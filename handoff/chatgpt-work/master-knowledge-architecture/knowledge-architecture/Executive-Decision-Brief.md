# Master Knowledge Architecture — Executive Decision Brief

Prepared December 7, 2026. Hosted-resource creation remains paused. This package implements and tests a local concept; it does not migrate production or change a prediction method.

## Recommended Foundation

Use **15 logical filing cabinets connected by one master catalog**. Begin with one SQLite catalog and immutable, checksum-addressed records. Keep JSON publication compatible with the existing application. Add Parquet partitions for large structured history only where the earlier measurements justify them. These are storage formats and adapters, not fifteen databases, servers or subscriptions.

The catalog answers: **What is this record? Which version? What does it concern? What evidence supports it? May we use it? Where is it stored?** The application and research request those records through one retrieval boundary. Physical storage can move without changing the page contract.

The cabinets are: identities/organizations; seasons/competitions; games/events; statistics/performance; rankings/honors; player careers/rosters; recruiting/transfers; coaches/staff; professional outcomes; football history; schemes/tactics; film/media/education; models/forecasts/accountability; research/findings; and sources/evidence/rights/operations. The full directory defines 45 drawers and 162 uniquely owned record types. That is a long-term inventory, not a recommendation to build 162 tables or populate every cabinet immediately.

## What The Principles Mean In Practice

Collect each authorized observation once, use an idempotent filing key, validate it through the shared process, and store one authoritative version. Classify that same record under many subjects, schools, people, games, seasons, disciplines and sources. A drawer location is a browsing aid; the permanent record ID is its identity.

“Validate once” does not mean accept a claim forever. Corrections create new versions. Competing evidence remains visible. Expired rights can restrict current access. Pages reuse accepted records instead of repeating football interpretation. The catalog is authoritative about provenance and version ownership; it does not turn every filed hypothesis into established truth.

Keep established facts, derived measures, analytical conclusions, predictions, hypotheses, contradictions and unresolved questions distinct. Preserve the exact evidence and inputs behind a forecast. Later results support accountability; they must never rewrite what was predicted earlier.

## Concrete Demonstration Completed

The local proof files **187 records and 188 versions**, using **50 retained games** plus seven explicitly synthetic scenario flows. It imports the retained ranking snapshot, original source qualifiers and an existing research finding without claiming new independent football verification.

- The same record is discoverable through multiple catalog paths without creating additional authoritative versions.
- Home, Rankings, Teams, Playoffs and Research use predetermined shared bundles.
- A newly announced game and its later result share one ID; the old version and issued forecast remain intact.
- A record moved between filesystem and SQLite blob storage retains the same ID, version, hash and HTTP response.
- Rights restrictions exclude retained-source payloads from the prototype's public query path. A link-only film reference does not authorize media storage.
- Historical event dates do not falsely backdate institutional knowledge. Revocation cannot be bypassed by an old version or earlier as-of request.
- Contradictory research survives alongside the original hypothesis. A failed research filing does not block accepted facts.

There are **28 passing local contract tests**, including 12 independently authored checks, plus **18 separate-process HTTP assertions**. Initial failures were retained and corrected, including unresolved/person identities entering facts and unsafe next-game selection. This is real local software evidence; it is not hosted uptime, installed-PWA verification or proof of the five-minute actual-event objective.

An interactive private preview shows the cabinets, catalog filters, five destination manifests, seven scenarios and versioned record details. It is a frozen review copy referencing one exported record index, not a rebuilt production application.

## Existing Value Preserved

The current read-only repository audit pins commit c517803eea0242124cb61c89e1e2370f026bed99, verifies all 1,971 files against GitHub hashes, and inventories 54,406,988 tracked bytes. The migration register maps each file to its preservation role and candidate cabinet. Observations, accepted facts, derived reports and disposable UI copies are not counted as independent sources.

All 104 requirements retain their original fields, values and order; four new columns map cabinet ownership, retrieval contracts, acceptance tests and current status. No requirement is declared completed merely because the architecture accommodates it.

The protected Python 3.11.18 runtime, Official/Standard/Momentum methods, seed/draw settings, forecast archives, historical information, existing research, identity work, season/storage/recovery experiments and publication prototypes remain preserved. Prior exact analytical parity applies to its tested revisions; this newer source audit is not represented as a new model run.

## Scope, Cost And Missing Evidence

The architecture is practical for structured football knowledge. The actual cabinets are unevenly populated. Existing team statistics and forecasts are substantial; complete person careers, documented transfer motivations, coaching responsibilities, NFL outcomes, historical tactics and permitted film processing are not established datasets. Empty space in the directory is not permission or evidence.

The bounded local proof incurred **$0 additional recurring service cost**. Existing structured-history measurements support SQLite/JSON and optional Parquet reuse. Whole-institution growth estimates are materially larger than the existing statistical archive: they describe different scope, not conflicting measurements. The full future institution cannot be promised inside a small free hosted database. Raw video, broad proprietary scouting, unlimited inference and always-on autonomous science are not assumed.

Keep the complete internal evidence catalog separate from bounded public factual/derived publication. Source-specific restrictions can prohibit raw dataset mirrors even when normal application display and private analysis are permitted.

## Recommended Next Work

Continue the knowledge kernel, one retained-domain import at a time, while preserving original bytes and exact model input/output contracts. Integrate the shared retrieval boundary into the existing five destinations after tests establish equivalent behavior. Expand source coverage only after identity, rights and sample-quality gates pass.

Preserve the Architecture B isolation principle—essential facts independent of slower research/analytics—but defer its physical provider choice. The knowledge contracts are portable across the earlier alternatives. No Cloudflare account, new public repository, new schedule or key-custody decision is needed to complete this knowledge-architecture stage.

Before any production migration, still require actual publication timing, full reader/PWA acceptance, exact parity for the migrated revision and a genuinely independent restored backup. The owner-approved permanent vision remains intact; this package establishes its information foundation rather than announcing a completed institution.
