# Working Proof — Validation And Limits

## Reproduce

Use Python's standard library; no account, provider credentials, model inference or new paid dependency is required.

    python knowledge-architecture/proof/demo.py
    python knowledge-architecture/proof/build_preview.py
    python -m unittest discover -s knowledge-architecture/proof -p 'test_*.py' -v
    python knowledge-architecture/proof/verify_http.py

To run the read-only local API:

    python knowledge-architecture/proof/serve.py --db knowledge-architecture/results/runtime/catalog.sqlite --objects knowledge-architecture/results/runtime/objects --port 8765

It binds only to127.0.0.1, rejects unexpected Host headers and accepts no mutations. The /api paths are owner-review/internal; /api/public paths enforce the explicit public policy. This is not an authenticated production server or an authorized public release. The interactive HTML is a separate frozen review export; it does not quietly acquire data or call production.

## Actual Evidence

Proof-Receipt.json captures actual time, memory/storage, input commit, source provenance, code hashes and limitations. The final demonstration imports50 retained games and creates187 current records/188 versions with seven synthetic flows. Current payloads and historical versions are stored once per version; page manifests reference their IDs/versions. A physical move file→SQLite→file preserves the resolved record exactly. Authentic forecast fixture bytes remain unchanged.

Sixteen primary contract tests and12 independently authored tests pass. They challenge atomic interruption, idempotent re-delivery/collision, concurrent compare-and-swap, media rights, expiry/revocation, old-version/as-of leakage, historical text search, changed dependencies, duplicates names, invalid statuses/scores, unresolved/person team identities, incomplete rankings, contradictions, hash corruption, source withdrawal and local restore of the catalog plus content.

The independent HTTP process performs18 assertions through ordinary loopback requests. It validates hashes without using the catalog hashing helper, obtains all five page contracts, retrieves preserved history, checks public rights filtering and verifies that a physical backend move is invisible over HTTP. It is not a browser rendering test or internet/CDN availability measurement.

The initial independent test log and ranking-identity probe are preserved. Review found unsafe completed-string handling, unresolved identities entering a verified game, unknown/canceled next-game precedence and a person entering a ranking. The corrected implementation rejects invalid facts and uses a shared selector. The explicit-version/as-of path was also hardened against future-version leakage. Increasing tolerances or silently changing a prediction method was never involved.

## Target Versus Demonstration

The cabinet directory defines162 target record types. The code implements a smaller set of generic envelopes/validators and representative flows; do not equate directory entries with162 working acquisition pipelines. Coaching/transfer/film findings in the seven scenarios are synthetic, not newly discovered athletic facts. Retained source labels remain unverified/provisional where applicable. Demo identity registration is not a nationally validated player crosswalk.

All source permissions in the code are explicit proof policies. They demonstrate enforcement, not a new publisher license. Source retention and reasonable factual publication need a source-specific production review. Duplicate-content storage does not establish independent corroboration.

The prototype implements server-assigned known_at plus observed/event/valid_from fields; richer first-known institutional evidence, valid_until, effective-role intervals and jurisdiction-specific deletion/purge are target contracts. Current rights can withhold old content, but withdrawing a record does not physically erase every byte, old backup, browser copy or issued forecast. Orphan staged objects after an interrupted transaction need reviewed garbage collection. Administrative SQL/filesystem access is not a write-once storage guarantee.

The current shared selector is a bounded example, not complete live/in-progress/bye/cross-season application behavior. It excludes canceled/completed games and respects known kickoff or an explicit schedule_order; unqualified sequence numbers do not determine order. Full favorite defaults, five-page season transitions, installed-PWA freshness and mobile visual acceptance remain required migration tests.

No existing analytical engine is executed by this proof. Protected Python3.11.18 parity receipts are reused with their original source/input scope. Storage is local and transient until a permitted independent destination is chosen; local restoration is not account/provider disaster recovery. No real-event five-minute latency, hosted performance, million-record performance, autonomous discovery, film recognition or recurring acquisition has been demonstrated.
