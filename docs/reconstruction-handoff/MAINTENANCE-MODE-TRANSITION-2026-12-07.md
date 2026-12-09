# Existing application: maintenance mode transition (2026-12-07)

Owner direction, 2026-12-07: the existing application moves to essential maintenance. Development effort shifts to the foundational reconstruction, coordinated with ChatGPT Work.

## 1. Immediate corrections (final status, 13:50 UTC)

| Item | Outcome |
| --- | --- |
| **PR #164** (favorite's next game on Home and the Team page; postseason-aware sections; Model Projections postseason games) | Merged with owner approval at `f185565bceb19d7700c41ff45824d03ef4a18d67`; merge commit `7476d4c06afef3f3b9ba1ee013f6a3198e467638`. The frozen engine (`model.py`, `pipeline.py`, `predictions.py`) and the projection and postseason code are unchanged. The only analytical change is the additive `postseason_games` list in `dual_publish.py`. |
| **Owner-authorized full refresh** (run 47831227001) | Succeeded. Commit `793f150b` (13:32 UTC) rebuilt the report with `field_source = official_cfp_selections`. Deploy run 47831702830 published it at 13:40 UTC. Archives grew append-only: no lines removed in `docs/evidence`, `research/archive` or the pregame history. |
| **Official playoff participants in every model (P1)** | **Resolved on the live site.** Official, Standard and Momentum each use exactly the official 12. |
| **Live production acceptance** | 35 of 35 checks pass at Pixel 7 and 1536px. That includes the Standard/Momentum field and Texas Tech's CFP game with both models in Model Projections. Three checks were updated to current wording first (see §3, item 10). |
| **New defect after the refresh** (critical, user-facing) | CFBD now lists the CFP games itself, with kickoff times, under the label "College Football Playoff First Round Game". The app recognized only "CFP First Round". Live cards therefore show model ranks instead of official seeds (#8 Texas Tech at #5 Miami (FL) instead of No. 10 at No. 7), and playoff ordering is lost. After the Dec 19–20 games, CFP losses would also not register as elimination. **Fix prepared**: branch `fix/cfp-round-labels` at `3bb42d7a`, two files plus tests. It needs owner approval to open a PR and merge. |

## 2. Maintenance scope (in effect)

**In scope:**
- Scores, rankings, schedules and predictions.
- Critical user-facing inaccuracies.
- Historical data and prediction archives (append-only archives untouched).
- Security and data integrity.
- Operational failure documentation.

**Suspended:**
- Nonessential enhancements.
- Extensive refactoring.
- Interface expansion.
- Version 10 completion work (Passes C–E follow-ups and roadmap items).
- Architectural improvements to the existing foundation.

**Unchanged constraints:**
- No new expenses or automations.
- No merges without explicit owner approval at an exact revision.
- No methodology changes. The frozen incumbent engine stays hash-guarded.
- PR #145 stays under separate approval.
- Friday, Saturday and Sunday operational acceptance remain recorded as failed.

## 3. Operational failure register (for the reconstruction)

Each entry: what happened, the evidence, and the lesson for the successor.

1. **Scheduled baseline refresh not started.** GitHub dropped the `23 11 * * *` cron on Dec 7, and nothing else dispatches a full baseline outside game windows. *Lesson:* the successor needs a scheduler with guaranteed execution, or a watchdog that confirms the daily baseline happened.
2. **Derived-output ordering (P1).** `dashboard.yml` runs `dual_publish` before regenerating the season report, so derived files can come from a stale report. *Lesson:* build derived outputs from one dependency graph, with each step reading the output of the step before it.
3. **Repeated rapid-only dispatches of an already-refused batch.** Batch `ai-20261206T062112Z-97d72c667662` was dispatched four times on Dec 7 (05:42, 06:03, 11:32, 11:52 UTC). Each was refused as stale, ended in a failed run, and skipped its refresh. *Lesson:* make dispatch idempotent with terminal states recorded, so refused inputs are never re-sent.
4. **Concurrent poll refreshes collided.** Run 47744903550 failed with a merge conflict on `data/postseason-announced-2026.json`. *Lesson:* use single-writer publication with serialized commits.
5. **Workflow success is not proof of publication.** Verification has to read the live artifacts, as was done here. *Lesson:* end-to-end publication checks belong in the successor's contract.
6. **Performance benchmark is machine-sensitive.** The v6-browser 4× CPU benchmark measured 3,175 ms and 3,388 ms against a 3,000 ms budget, and passed on a third run. *Lesson:* use stable performance budgets measured on controlled hardware.
7. **Missing postseason facts.** Until Dec 7 no approved source gave CFP dates or kickoff times. CFBD has listed kickoff times since the Dec 7 refresh, and the app shows them. TV networks, stadium names for campus games and team logos remain unavailable from any approved source. *Lesson:* the successor's data plan needs licensed sources for these.
8. **Championship weekend and Selection Sunday.** Full details are in `CHAMPIONSHIP-WEEKEND-SELECTION-SUNDAY-FAILURE-RECORD-2026-12-06.md`.
9. **Source label format changed without notice.** On Dec 7 CFBD's own CFP listing ("College Football Playoff First Round Game") replaced the placeholders built from the official selections. Round recognition keyed on one spelling broke the seeds and playoff ordering on live cards. *Lesson:* treat round and stage as structured fields, never parsed display text, and test against each source's real formats.
10. **Tests coupled to the data state.** The Model Projections test expected "No remaining games" for a team without regular-season games. It passed at merge time, before postseason projections existed, and failed once real data arrived. My production acceptance script had the same coupling to the old labels. *Lesson:* make tests assert behavior for each data state explicitly (before, during and after the postseason).
11. **Release exception file left on main.** The branch exception manifest `.github/release-manifests/favorite-next-game.json` is still on main after #164's merge. Under the #129 precedent it is removed after merge. It applies only to that branch name, so it grants nothing now. Removal is deferred under maintenance mode.
12. **Home two-phone-screen budget already exceeded with real data.** The `editorial-home` and `editorial-polish` checks require Home to fit within 1,688px at 375px (three saved favorites: Texas Tech, Texas A&M, Georgia). Measured locally with CI's data staging: 1,749px at the merge state of #164 (`7476d4c0`), 1,731px on current `main` after the refresh, and 1,763px with the CFP label fix (the official seeds and real kickoff line make the Texas Tech card wrap: 273px versus 235px). CI passed at merge time on the data available then. The next frontend CI run on `main` is likely to fail this check, and `model-projections` too (its expected message predates postseason projections; corrected on the fix branch). Fitting Home back within two screens needs a change to the protected `EditorialHome.tsx` layout or an owner decision on the budget. I have not changed either. *Lesson:* layout budgets need testing against worst-case real content, not only the data on hand at merge.

## 4. Preservation inventory for migration

All of the following stay in the repository on `main` (or on PR #164's branch until it is decided). Nothing is deleted.

- **Models:** the incumbent prediction engine (`model.py`, `pipeline.py`, `predictions.py`, hash-guarded); Standard and Momentum (`dual_projection.py`, `dual_publish.py`); the CFP simulation and official-field handling (#160); playoff paths.
- **Archives:** pregame forecast archives (`docs/evidence/v9/pregame`, `docs/evidence/v10/synchronized`), strength history, rapid-confirmed results and model accountability.
- **Historical research:** `research/`, `data/`, V2–V8 evaluation documents and the program report cards.
- **Product requirements and contracts:** `docs/*-ROADMAP.md`, `docs/V6-PRODUCT-UX-CONTRACT.md`, `docs/UX-NAVIGATION.md`, the sticky-table standard, `docs/POLL-SNAPSHOT-CONTRACT.md`, `docs/EVENT-DRIVEN-DATA.md`, `docs/SHARED-ACQUISITION-CONTROL.md` and `docs/V10-ROADMAP.md` (requirements only; implementation suspended).
- **Tests:** the Python suite (1264 tests) and the browser acceptance suites. These are executable specifications of current behavior and are useful as migration parity checks.

## 5. Coordination with ChatGPT Work

I have no direct channel to ChatGPT Work. The handoff reports are published in the repository on branch `ccr-cc826551-5uw4py`, folder `docs/reconstruction-handoff/`, readable on GitHub without merging anything to `main`:

- this document;
- the championship weekend and Selection Sunday failure record;
- the production verification report;
- the PR #164 approval report.

Unknowns stay unknown; nothing in them is estimated.
