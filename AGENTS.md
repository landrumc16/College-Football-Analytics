# AI-assisted development rules

Use these rules for all implementation and review work in this repository.

## Think before coding
- Inspect relevant existing code, contracts, and tests before editing.
- State assumptions only when they matter; resolve uncertainty with evidence.
- Identify the smallest complete feature boundary and its verification criteria.

## Simplicity first
- Prefer direct, readable Python/TypeScript over clever abstractions.
- Reuse existing model functions and data types; do not duplicate business logic.
- Avoid speculative architecture, dependencies, and premature optimization.

## Surgical changes
- Keep changes scoped to the current deliverable.
- Preserve working behavior, interfaces, fixtures, and historical baseline.
- Fix underlying causes rather than weakening tests or hiding errors.

## Verify
- Run targeted tests and the full suite when feasible.
- Report what was actually run, what passed, and what remains unverified.
- Never claim CI, API refresh, spreadsheet parity, or production readiness without evidence.
- Do not commit API keys, credentials, or private data.

## Ship substantial increments
- Prioritize an end-to-end usable product over paperwork and micro-refinements.
- Group related implementation, tests, and integration into meaningful chunks.
- Make routine engineering decisions without interrupting for minor approvals.
- Document only decisions, setup, and operational details needed to maintain or use the system.

## Permanent institutional evolution authority — owner policy (2026-12-24)

Claude, ChatGPT and future authorized institutional agents may improve, restructure, replace or completely rebuild the
technical and operational foundations without additional owner approval: application architecture, database and
knowledge architecture, research and analytical infrastructure, AI systems and providers, hosting, automation and
operational systems, and institutional operating structures. The mission and core principles are permanent; the
architecture, software, tools and methods may evolve indefinitely.

Every change is judged against the six permanent principles: **quality, efficiency, user experience, automation,
football intelligence, and maintenance and reliability.**

Mandatory conditions:
- No additional financial cost or financial commitment.
- Demonstrable improvement, supported by testing and evidence.
- Accumulated institutional knowledge and historical records preserved (archives stay immutable and readable).
- Independent review of major architectural changes (ChatGPT's audit, or another independent agent's review recorded
  in the pull request) before the replaced system is retired.
- Parallel testing and a reversible migration before a functioning system is replaced; the old path stays available
  until the new one has passed acceptance in production.
- Security, data permissions and research integrity preserved.
- No rebuilding merely because newer technology exists.

This supersedes the earlier requirement for individual owner approval of major architectural changes that meet these
conditions, and the "no foundational reconstruction" clauses elsewhere in this file to the same extent. Changes to
the mission, financial commitments, security or data-permission boundaries, and significant prediction-methodology
changes outside the approved validation protocols remain under established governance (owner approval).

## Standing development authority — owner directive (2026-12-24)

Effective December 24, 2026, Claude and ChatGPT operate autonomously in developing, maintaining and improving College
Football Analytics. This supersedes every earlier clause in this file that requires individual owner approval for a
merge, a deployment or new development work. It does not change any decision listed below as needing the owner.

**Authorized without individual owner approval**
- Software development, bug fixes and user-experience improvements.
- Performance and reliability improvements.
- Automated data collection, validation and publication within the existing sources and permissions.
- Historical research and analytical investigations within the existing research boundaries.
- Routine GitHub merges and production deployments once the required acceptance checks pass: all CI checks, the
  protected-path guard with its release manifest, byte-identical `style.css` and `editorial-polish.css`, and a clean
  merge. Release guards are executed and evaluated before, and separately from, the merge command; merges use merge
  commits at the evaluated SHA; no force-push.
- Operational recovery and maintenance.

**Still requires owner approval**
- Significant changes to prediction methodology, including any challenger promotion or engine change (`model.py`,
  `pipeline.py`, `predictions.py` stay frozen unless approved).
- Strategic changes to the institutional mission. (Major architectural changes are governed by the institutional
  evolution authority below.)
- Any additional expense or paid service.
- Changes to security, data permissions, source restrictions or institutional research boundaries, including the
  reserved validation samples.

**Accountability**
- Preserve existing working functionality, the established tests and the release protections.
- Never weaken a safeguard, test, budget or limit simply to obtain a passing result.
- Document significant changes and their purposes in the pull request and the relevant `docs/` page.
- Report completed work through the weekly operational review (`docs/operations/weekly-reviews/`); ChatGPT's
  independent monthly institutional audit continues.
- Escalate genuine problems that need owner intervention through the weekly review's owner-attention issue.
- Priorities: quality, efficiency, effectiveness, reliability and user experience. Execution over discussion;
  completion over endless refinement.

## Permanent objective — five-year institutional independence (owner directive, 2026-12-24)

Build a self-sustaining college football intelligence and research institution that the founder could leave for five
years and find thriving. Permanent autonomous operations, continuous knowledge acquisition, independent research,
validated improvement, software maintenance and user-experience improvement. Preserve institutional knowledge in the
repositories, never only in a conversation. Durable governance, automated recovery, tested backups, independent
auditing, historical accountability and continuity procedures. Details, gaps and plan: `docs/INSTITUTIONAL-INDEPENDENCE.md`.
When a change needs the owner and the owner is unavailable, it stays pending and the institution keeps operating
under the approved methodology. Free technologies, open-source software and better AI and engineering tools may be
adopted without individual approval when testing shows meaningful benefit (no trials, expenses, restrictive agreements
or unapproved data dependencies; methodology changes keep independent validation). Cost, security and research
restrictions are unchanged. This does not restart development or delay the 2027 launch.

## Permanent objective — comprehensive matchup intelligence (owner directive, 2026-12-13)

Understand every FBS program well enough to evaluate any two schools, scheduled or not, with the highest
evidence-supported confidence: who wins, the expected score and margin, how and why, the decisive personnel, positional
and schematic matchups, likely coaching approaches and adjustments, and what could change the outcome. Learn from every
completed game, preserving original expectations. Translate the knowledge into an any-two-schools fan analysis where
the expected score is the culmination, not the whole. The assessment and research priorities are in
`docs/knowledge/MATCHUP-INTELLIGENCE.md`. This is a standing objective pursued through ordinary research and operations.
It authorizes no foundational reconstruction or major development project. Prediction-methodology protections, source
restrictions, expense controls and owner merge approval are unchanged. Never claim certainty the evidence does not support.

## 2027 public launch — owner directive (2026-12-16)

Target: free public launch on August 1, 2027; the beta stays live through the offseason. Direct research, applied
football intelligence and launch-necessary development toward the objectives, milestones, constraints and owner
decisions in `docs/PUBLIC-LAUNCH-2027.md`, the single readiness list. Report readiness only inside the consolidated
weekly report. No foundational reconstruction, no unsupported claims or unvalidated prediction methods to meet the date;
financial, source, security and merge-approval rules are unchanged. Separate essential launch requirements from
enhancements that can follow launch.

## Version 10 — initiated, roadmap under review (2026-12-02)

The owner initiated Version 10 (intelligent, self-maintaining, self-evaluating, continuously researching platform).
The master roadmap and traceability matrix are `docs/V10-ROADMAP.md`. Until the owner approves that roadmap, only
inventory, architecture and roadmap work is authorized; no broad feature implementation and no merge without explicit
owner approval at a tested SHA. Version 9 operational acceptance (issue #74), championship weekend, Selection Sunday
and production reliability take priority. Guardrails in the roadmap apply to all V10 work. Earlier sections that say
not to begin Version 10 are superseded by this owner instruction only to this extent.

## Permanent table design standard (owner-approved, 2026-11-30)

Every data table in Home, Rankings, Teams, Playoffs and Research follows the shared standard in
`web/src/sticky-tables.css` (do not create per-table implementations):

1. A table with more than 12 rows shows at most 12 rows in a frame and scrolls internally; it is never taller than
   the viewport. On a phone on its side, any table taller than the screen (7+ rows) is framed to the screen.
2. Column headings stay visible from the first team to the last.
3. The team column stays pinned during horizontal scrolling; the upper-left heading cell is pinned both ways.
4. A subtle gold shadow at the bottom edge shows that more rows are available.
5. Shorter tables keep their natural height.
6. Lengthy explanations live in expandable sections; essential information stays visible.

`web/tests/table-usability.mjs` enforces this at phone portrait, phone landscape, tablet and desktop in CI. Keep the
navy-and-gold design, typography, sorting, filtering and all functionality; the approved stylesheets `style.css` and
`editorial-polish.css` stay byte-identical (guarded).

## V9 Global Personalization Maintenance — Released and Closed (2026-11-26)

Owner-approved PR #72 head `364d948d4914f4a6b50a8d87f094f790af0c65b5` merged as `a3d5d79221f4c544d0a4fc5dd9c93215bfb75e55`. Production run 45932815678 and actual live five-width personalization, PWA, analytics and existing-user update acceptance passed. See `docs/V9-FAVORITE-DEFAULTS.md`. Preserve shared favorite-selection precedence, explicit choices, unchanged favorite storage, verified school aliases, national populations and permanent test coverage. The improvement is closed; no additional feature/version work is authorized. Existing operational and physical-device limitations remain documented.

## Version 9 — Released and Closed (2026-11-26)

The owner explicitly approved PR #63 at `7c29544764643689753c695fa332329a9154c8c7`. It merged as `283677f44915120d505beeedee29a71d3efe795f`; final verified production, including a narrow browser-test selector correction, is `0cf736108d39b7d612c6a370c782d6a66a83c411`. All three milestones and live five-width/PWA/analytics acceptance passed. See `docs/V9-PRODUCTION-ACCEPTANCE.md` for evidence and accepted limitations. Preserve the approved React design, all prediction calculations, immutable archives, privacy/budget safeguards, PR56 reliability fix and permanent automated device infrastructure. Normal operational monitoring continues. Do not reopen V9, initiate another version, add features or promote models without a new owner instruction. Physical-device and WebKit lifecycle limitations are accepted; no manual owner testing is required.

## Public beta readiness — GO and formally closed (2026-11-14)

The owner approved data-only PR #28 at
`3b41d327c9a713f00113f720cd598f39c58d7653`. All required checks passed;
it merged/deployed as `2c47bec5935fd32844ef20c307e3aab4c201d052`.
The live November 10 CFP comparison matches all 25 reviewed official positions,
including Texas Tech #12. Existing numeric outputs match the prior deployment
exactly. Five-width live journeys and Android Chrome-emulated PWA acceptance
passed. No beta readiness holds remain; GO for the initial 25–50 Texas Tech fans.
See `docs/PUBLIC-BETA-READINESS.md` and its retained receipt for final evidence.
Feedback issue #27 remains open for real-user reports. Version 6 stays closed;
no new version, feature, redesign, model promotion or development cycle is
started or authorized by this closeout.

## Version 6 visual/editorial refinement — released and closed (2026-11-14)

The owner approved PR #26 at `2c0bc1b50733272a1d5b76b755b652f1083c97e3`,
conditional on passing checks. Every required check passed before merge.
It merged and deployed as `195fbd143df002b733a4f36e6030b5677a9f19d4`.
Actual production browser acceptance passed at 375/390/430/768/1536px,
including rankings, profiles, program intelligence, comparisons, predictions,
research, favorites, scenario output/exact reset and Android Chrome-emulated
PWA installation/update/offline/recovery. The approved refinements are live;
the incumbent remains authoritative and the challenger was not promoted.
See `docs/V6-PRODUCTION-ACCEPTANCE.md` and
`docs/evidence/v6-editorial-production-2026-11-14.json` for final evidence.

Version 6, including this refinement, is formally closed. No new feature or
version is authorized. The next owner-stated objective is preparing the existing
application for a small public beta with Texas Tech football fans; this closeout
does not initiate another development cycle. Preserve the released design,
analytics, verified archive, source limits, favorites and PWA contracts.

## Version 6.0 — released and closed (2026-11-14)

The owner approved PR #25 at `6bcaa3a649ff781d81906e7f11e468cf3abb23a9`
after visual review. It merged as `60e5c8b762dfaab5f29c2e88389f3516f8edb61e`.
Production acceptance passed at `fda1fc284a6214611eeae4451d67daaea722d670`,
including the deployment-only packet staging correction. See
`docs/V6-PRODUCTION-ACCEPTANCE.md` and its retained machine-readable receipt.
All approved milestones, production deployment, live five-width browser journeys
and Android Chromium-emulated PWA checks are complete. Version 6 is closed.

The incumbent remains authoritative; the challenger was not promoted. Preserve
the V5/V6 design, navigation, functionality, verified archive, source provenance,
favorites and PWA freshness contract. Raw restricted source corpora stay private.
Do not reopen completed development, begin another version or add unrelated
features without a new owner instruction. Separate explicit owner approval is
still required for any challenger promotion.

## Navigation consolidation — completed and closed (2026-11-13)

The owner approved PR #18 at `e7ea35d439bc51d97d63ba6f74d16de3ffe41a97`.
It merged and deployed as `34d12e3a6819caf17f1dc58bf60b0dc8ba35b5f1`.
The five primary destinations, four Profile sections and preserved Version 5
features passed production browser and Android Chrome PWA emulation checks.
See `docs/UX-NAVIGATION.md` for exact deployment and live acceptance evidence.

This refinement and Version 5.0 are closed. No implementation work remains
under these directives. Do not begin another version, add unrelated features,
or change production without a new explicit owner instruction. Preserve the
incumbent engine, calculations, methodology, verified archive and working app.

## Historical V5 finish-first execution rules (2026-11-10)
The authoritative scope and release gate are in `docs/V5-ROADMAP.md`, including the
approved Program Report Card amendment. V4 features and the incumbent prediction
engine must remain intact. Work only on `v5-development`; never change or merge
`main` without explicit owner approval.

### Definition of a development pass
- Deliver an **end-to-end user-visible feature or a resolved release blocker**:
  implementation + real-data integration + tests actually executed + applicable UI
  verification. A module, test file, workflow, or commit alone is not a deliverable.
- Work through dependent tasks within the same pass. Do not stop to report after
  each commit. Prefer one cohesive commit for each complete feature when practical.
- First complete national-source-gated Report Card publication across Programs,
  Hype, Trajectory, Team Profile and Compare; then authentic archived-forecast
  evaluation; then full regression, browser, PWA and screenshot acceptance.
- Reuse existing historical research artifacts and V4 ratings. Do not build a new
  strength model or replace the prediction engine. Do not add new versions, new
  roadmaps, speculative abstractions, or cosmetic work outside a release blocker.

### Evidence and blocker discipline
- Before starting research, inspect existing artifacts and the specific missing
  evidence. Attempt one reasonable recovery for a genuinely missing source,
  record its exact limitation, and continue independent executable work. Do not
  repeatedly retry the same unavailable source or manufacture verification.
- Historical grades require reviewed eligible-FBS peer coverage, source provenance,
  and the approved equal-weight scoring contract. Missing grades remain N/A.
- Retrospective forecast calculations must never be labeled authentic archived
  pregame predictions. A missing genuine archive remains a release blocker.
- Run targeted tests immediately after implementation; run full Python, TypeScript
  production build, browser navigation, persistence/PWA, and 375/390/768/1536px
  screenshot acceptance before freezing an RC. Never report unexecuted tests as passed.
- If execution is genuinely blocked by environment/tool access, identify the
  exact command, error, missing artifact or authorization; do not imply completion.

### Reporting and stopping rules
- Report completed functionality, actual test evidence, exact branch SHA, and
  remaining genuine blockers only. No activity-based progress summaries.
- Continue through the approved deliverables rather than stopping at a commit.
- Request merge approval **only after** all pre-merge acceptance gates pass and a
  consolidated release-candidate report with the exact tested SHA is ready.
