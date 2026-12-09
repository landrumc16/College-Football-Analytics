# Current-source preservation audit

Read-only snapshot: `c517803eea0242124cb61c89e1e2370f026bed99`. The GitHub archive contains 1,971 tracked blobs, 54,406,988 uncompressed bytes. Every file matches its pinned Git blob SHA; zero mismatches. `audit-evidence/source-acquisition.json`, `expected-tree.json`, `inventory-summary.json` and reproducible `build_inventory.py` establish acquisition and integrity. `migration.csv` inventories every tracked file, SHA256, byte count, initial cabinet candidate, role and JSON collection counts. Candidate cabinets are routing suggestions, not semantic approval: multi-domain files must be split into linked records while the original remains immutable.

No source-provider acquisition, production write, model rerun, deployment, branch or new automation occurred. The source checkout is an inspection copy, not a migration target. Public GitHub availability establishes inspectability, not permission to republish upstream raw datasets.

## What can be preserved

| Cabinet | Present assets and exact scope | Coverage / migration treatment |
|---|---|---|
| ID | `research/v6/identities.json`, `research/v8/fbs-membership.json` (2016–2026, 138 FBS in 2026), school aliases in source | Partial: retain source-specific IDs, season membership and verification flags; no global player crosswalk demonstrated. |
| SE | `operations/conference-championships.json` (10 games), season schedule/rules and CFP configuration | Partial: preserve season-specific competition/rules versions; not a universal historical competition registry. |
| GE | `data/cfbd-2026-games.json` (3,803 broad-provider games), postseason 41 games; official-calendar announcements 42; rapid observations and confirmed archives | Substantial current coverage; provider total includes non-FBS. Normalize event identities and observation times separately from verified facts. |
| ST | `research/v8/team-games/2016..2026.json.gz` (19,068 team-game rows); descriptive historical results | Team-level counts, not complete player or snap-level performance. Preserve season units and derivation receipts. |
| RA | Complete retained AP/Coaches/CFP top-25 snapshot; official 12-seed field; weekly historical polls | Partial: some historical poll manifests explicitly research-only/nonpublishable. Current official field retains `alternate_source_pending`. Never upgrade those labels during migration. |
| PL | `research/v6/foundation.json.gz` (1,452 derived team-seasons), `web/public/v10-personnel.json` | Partial team-level roster retention, not persistent individual career histories. Starting QB/availability unknowns must stay null. |
| RE | Foundation aggregate recruit stars/grades and `web/public/v34-recruiting-research.json` (1,309 joined team-seasons) | Partial aggregate recruiting; historical-as-of false. No comprehensive retained player-level transfer transaction or documented motivation history established. |
| CO | Foundation dominant season-coach continuity; personnel summary | Partial: not exact hire dates, staff responsibilities, coordinator history or complete coaching trees; private coach identity cache not recovered. |
| PR | No dedicated retained NFL draft, roster, starts, snap, award or career-outcome dataset found in current file inventory | Missing operational data foundation. Prediction files belong to AN, not PR. Do not invent player career links or infer absence of an NFL career. |
| HI | Historical methods, seasonal results, poll histories and research narrative | Partial historical statistical knowledge; no comprehensive historical football evolution corpus. Distinguish retrospective descriptions from point-in-time forecasts. |
| SC | Matchup/efficiency research (`research/v10/studies/R6.json`, V8 features) | Partial statistical proxies; no validated play concepts, coverage assignments or scheme-labeled film dataset. |
| ME | Official source URLs and educational references | Metadata starting point only. No authorized full-game film corpus or automated visual scouting established; UI screenshots are acceptance evidence, not football film. |
| AN | `src/cfb_analytics/`, frozen incumbent/amendment manifests, Standard/Momentum engines, report, CFP, accountability and immutable archives | Preserve code/configuration/inputs/runtime together. JSON readmodels are derived outputs, not replacement model inputs or recreated authentic archives. |
| RS | `operations/research-registry.json` (15 studies, 21 agenda entries); R1–R15 results, protocols, receipts, alternatives and reused-holdout qualifiers | Existing reusable institutional research; retain null and contradictory findings and explicit awaiting-data status. No claim of autonomous scientific discovery. |
| EV | Source receipts/licensing records, acquisition contracts, quotas, publication states and acceptance evidence | Preserve rights at source/action level. Existing permission for one endpoint/purpose does not extend to another. Audit attachments are evidence, not automatically public content. |

## Authority and duplication

Retained source observations (`data/cfbd-*`, polls, official selections, rapid inbox) retain provenance; they do not become unquestionable facts. Reconciliation state and confirmed-result archives retain acceptance decisions. `data/season-2026-report.json` is derived (902 schedule games, 138 rankings, 25 predictions); `web/public/*` are consumer readmodels. Never count these three representations as three independent sources. Source observations, validated canonical records and public materializations need separate identities and lineage. Forecast archives remain immutable publication evidence; do not regenerate their original bytes from current methods.

Originals must remain byte-preserved before any normalized import. New relational records should retain original source path/hash, source-specific ID, valid time, observed time, decision time, publication time, method revision, claim status and rights decision. Unknown and excluded records must remain queryable. The retained sample contains 50 games and 50 team summaries, complete current poll release and official field plus R9 finding with source hashes; it is sufficient for bounded lineage demonstrations, not complete migration.

## Frozen analytical preservation

Reuse prior exact-parity results, not a fresh claim about this newer snapshot. `prior/foundation-poc/continuation/portability/Portability-Continuation.md` establishes CPython 3.11.18 exact replay of two frozen retained snapshots. CPython 3.12 changed summation and produced genuine strict failures; no tolerance adjustment or methodology patch is permitted. Runtime archive SHA256: `099ef30fc27f0d7067a67be5a5fb7fd66154cfa1e4186c88f71c3a3070c81abc` from official actions/python-versions release `3.11.18-40260280589`. Preserve lock, compiler/libc/CPU/environment and all module/input hashes from those receipts.

`prior/foundation-poc/hosted-validation/parity/Latest-Production-Parity.md` verifies exact ratings, Official/Standard/Momentum predictions, margins/probabilities, conferences, CFP, accountability and immutable forecast bytes at **793f150bb2c9998db44df019641c97a1fe3e42bc** against retained and public artifacts. This newer c517 snapshot has not been re-executed; do not extend prior parity claims to it. Prior exact model protection remains the migration acceptance baseline, not permission to modify it.

## Maintenance evidence

Recovered owner-supplied `prior/continuation-inputs/MAINTENANCE-MODE-TRANSITION-2026-12-07.md` documents essential maintenance, immutable archives, frozen incumbent and no unapproved expenses/merges. No equivalent new maintenance handoff was found in this pinned repository tree. Its stale Standard-field finding was time-specific: later prior parity observed the corrected public artifact, so it is not reported as a current unresolved production defect. Keep its scheduler/ordering/concurrency/public-verification failure evidence as requirements. No production status was inferred merely from source presence.

## Remaining requirements

Actual private source caches, full institutional player identities, detailed transfer reasons, individual professional outcomes, snap data, historical point-in-time roster states, rights for film processing, and an independent durable backup destination are not supplied by this repository snapshot. Retained summary coverage cannot substitute for those. Obtain specific authorization/rights and measurable validation before extending acquisition. This audit supports preserving the working statistical foundation; it does not approve full reconstruction or claim operational completion of all 15 cabinets.
