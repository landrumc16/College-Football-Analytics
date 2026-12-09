# Nonproduction Foundation Core

This is an isolated reusable contract/kernel demonstration. It never contacts sources, dispatches production workflows, or changes models. Source acquisition, authentication, hosted execution and production migration remain outside this module.

Run from the foundation-poc root:

    python continuation/core/run_core.py

Only Python's standard library and unchanged local upstream validators are required. The demonstration recreates its own continuation/core/results/runtime and public fixture directories. Prior P1/pass-B evidence is not changed.

Interface: FoundationStore(path, object_dir=None, allowed_sources={...}) in foundation_core.py.

- register_season(manifest): immutable manifest with explicit membership/rules/method/prior versions, baseline UTC time and contiguous phase intervals. A missing prior version is legal for facts.
- register_team(team_id, names, season), resolve_team(name, season), register_game(game): stable canonical identifiers, explicit seasonal membership and registered game identities. Ambiguous aliases/rekeys require an explicit future reviewed migration rather than silent replacement.
- ingest_batch(batch_id, observations): content-bound idempotency key. Each observation is independently accepted, superseded, quarantined or rejected in a savepoint; the whole batch records a terminal result. A caller cannot reuse an ID for changed bytes.
- ensure_baseline(day, now, game_window=False, season=None): enqueue due baseline catch-up independent of game windows. run_job(job_id, handler) claims a short lease, bounds ordinary failures and expired/interrupted claims to three attempts, retains terminal states and avoids holding a publication transaction while the handler works. It does not fetch football data.
- publish_facts(season, at): materialize current accepted data as a content-addressed immutable snapshot and a narrow current facts pointer.
- pin_analytics(job_id, model, facts_revision): pins input hash, canonical official field, method and prior versions. Standard/Momentum cannot start without Official for the exact same facts revision.
- store_analytics(pinned, metrics): validates registered input/configuration metadata and finite numeric values; does not calculate or change any prediction.
- publish_generation(...): activates only a complete same-facts Official/Standard/Momentum generation. Different numeric calculations do not authorize different official participants. Interrupted preparation leaves the last complete generation intact.
- facts_manifest(season), readback_manifest(season=None), status(season): separate current essential facts and completed analytics. status explicitly reports update_pending when facts advance first.
- export_public(target, season): verifies all object hashes, writes immutable objects before atomic manifest replacements, and refuses cross-season directory reuse. Facts and analytical pointers remain separate by design.

Public contracts:

- facts-manifest.json: schema foundation-facts/1, facts_revision, facts_sha256, season, phase, official_field, artifact {path, sha256}, methodology_version.
- manifest.json: schema foundation-public/1, generation, facts_revision, facts_sha256, season, phase, official_field, methodology_version, artifacts {facts, official, standard, momentum}, each with path and sha256.
- status.json: schema foundation-status/1, season, current_facts_revision, analytics_facts_revision, update_pending.
- objects/<sha256>.json: canonical UTF-8 JSON bytes. A reader verifies SHA-256 over raw response bytes before interpreting them.

Three generated fixture bundles support independent readers: results/public (complete), results/public-stale (new facts and older complete analytics), results/public-unapproved (2027 facts, no approved priors and no analytics).

All scores, official selections and example model probabilities in these bundles are controlled synthetic fixtures, not real football results or forecasts. Retained school identifiers and schedule identity are used only to exercise the contract. See results/fixture-provenance.json and receipt.json.

This core does not yet implement source fetch adapters, schedule revision/identity-merge review, real model job execution, distributed hosted leases, cross-host disaster recovery or a production scheduler. Locally passing contracts do not establish real-event timing or hosted reliability.

Job completion uses claim-token fencing. Arbitrary external handler side effects still require adapter-level idempotency/fencing; the store does not promise exactly-once external operations.
