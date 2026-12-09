# Latest-Production Analytical Parity

**Outcome: Passed, bounded to commit 793f150bb2c9998db44df019641c97a1fe3e42bc and the independently observed public deployment at run 47831702830.**

The current code and its retained input snapshots reproduce both the stored protected report and the served production analytical payloads exactly. Only the explicitly identified generated_at display timestamps differ. No prediction method, numerical tolerance, source code, production file or deployment was changed. This is local analytical reproduction and public-artifact verification, not a hosted engine migration.

## Coherent Source and Public Evidence

- Main was pinned through the GitHub branch API to 793f150bb2c9998db44df019641c97a1fe3e42bc. A single GitHub source archive was downloaded by that immutable revision: 31,503,691 bytes, SHA256 3108ca004e604aff3a059d8e42ba57b56101810de4bcac01a8c3aa351292dff1. All 1,971 tracked blobs were checked against the GitHub tree; zero mismatches. Source acquisition contains retained repository data, not new provider acquisition.
- Public deploy-version.json was read before and after the payloads and again after postseason retrieval; all markers agreed on the same commit, full lane, run 47831702830, deployed 2026-12-07T13:35:16.281453+00:00. Public raw bytes, URLs, response metadata and hashes are preserved.
- Latest build job 146672125094 independently logs Ubuntu 24.04 and CPython 3.11.18. Local execution reused the already digest-verified actions/python-versions 3.11.18 distribution; runtime/compiler/library/float/environment locks remain in continuation/portability.

## Strict Results

| Component | Paired Roots | Retained Golden / Public |
|---|---|---|
| Team ratings/rankings, Official predictions, margins and probabilities | Exact | Exact |
| Conference standings/strength/projections and CFP probabilities | Exact | Exact |
| Official CFP field and archived projected bracket | Exact | Exact |
| Standard/Momentum regular and postseason projections | Exact | Exact served payload |
| Authentic prediction accountability and performance | Exact | Exact served accountability payload |
| Postseason facts and supported Official projections | Exact | Exact served postseason payload |
| Forecast archives | Unchanged in both | 303 files, 976 ledger game keys; first-observation overwrite attempt ignored |

There are 138 modeled teams, 25 Official upcoming predictions, 1 regular Standard/Momentum matchup and 40 postseason model-projection rows. Accountability evaluates 268 archived eligible games. Entire output objects match, including identities, ordering, source/as-of information and uncertainty/metadata. A deliberate one-ULP rating mutation fails exact comparison. Numerical tolerance is zero.

All simulations retain 10,000 draws and seed 2026; model-specific scales/home-field inputs are retained as configured. Two separate copied roots and interpreter processes use identical inputs. The complete model-accountability, accuracy, performance, report, dual and postseason outputs agree. Worker network denial was positively self-tested; domain-runtime network attempts were zero. Raw archival hashes before/after agree in each root.

## Correct Current Invocation, Not a Methodology Change

The current report applies existing cfp_selections.apply and official_bracket_odds after the frozen ratings/prediction pipeline. The current v6_scenarios adapter supplies official_field when the report says its field is official. The replay therefore passes that existing argument alongside the retained rules/title-game/seed/draw inputs. Omitting the official field would compare a different hypothesis to the public official-field simulation.

The experiment also rebuilds the postseason read model from retained CFBD postseason rows, official selection records and announced games through existing postseason.public/merge functions. It never calls postseason.fetch or any source-provider endpoint. Recomputing dual_publish with those paired inputs yields the exact current public regular/postseason payload. Recomputing with the current committed postseason read model also matches; the older committed dual-projection materialization itself has different postseason rows and is not substituted for the public golden.

The first adapted comparator failed with KeyError because its old preselection projected_bracket label no longer exists in the postselection report; current code retains that evidence as archived_projected_bracket. That failed attempt is kept. Comparator coverage was updated to include the archived bracket AND official selections; no value or numerical field was removed to gain acceptance.

## Handoff Reconciliation

The read MAINTENANCE-MODE-TRANSITION-2026-12-07.md describes an earlier missing official-field marker and stale Standard field pending a refresh. At this pinned latest source/public snapshot, both report versions contain cfp.field_source=official_cfp_selections and share retrieved_at 2026-12-07T13:30:37.147618+00:00. Thus that earlier pending-state observation is superseded for this snapshot. The recorded scheduling/build-order/idempotency risks are not disproved by this one successful analytical comparison. Pending PR authority and maintenance scope remain unaffected.

## Resources and Cost

The two successful workers used 31.159 CPU seconds in 32.073s combined orchestration wall time, peak 44,437,504 bytes RSS. Each worker ran in about 15.689s/15.525s. The initial comparator-failure attempt used 16.555 seconds orchestration wall time. Source archive acquisition/extraction used 13.967 seconds. No unbounded workloads, new accounts, hosted compute, payments or football-provider requests were used; additional recurring service cost is $0.

The exact newest-source and public-artifact boundary is demonstrated. Linux/CPU/library equivalence beyond these inputs, browser behavior, sustained five-minute publication SLO and execution of heavy analytics inside an edge Worker remain separate questions. No experimental success authorizes production migration.

## Reproduction

Use Reproduce-Latest-Parity.sh after obtaining the pinned source via Prepare-Pinned-Source.py and the separately authorized runtime bootstrap in continuation/portability. The source bootstrap checks every tracked blob against the saved tree. Computation then runs network-denied in its two experimental roots. Frozen public payloads and strict comparison receipts are included; live website observation is intentionally not repeated automatically. The original source snapshot and logs/receipts remain immutable evidence.

## Evidence Links

- [Pinned source](https://github.com/landrumc16/College-Football-Analytics/tree/793f150bb2c9998db44df019641c97a1fe3e42bc)
- [Production run](https://github.com/landrumc16/College-Football-Analytics/actions/runs/47831702830)
- [Production build job](https://github.com/landrumc16/College-Football-Analytics/actions/runs/47831702830/job/146672125094)
- [Public deployment marker](https://landrumc16.github.io/College-Football-Analytics/deploy-version.json)
