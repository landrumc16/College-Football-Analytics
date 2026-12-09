# Existing application: maintenance mode transition (2026-12-07)

Owner direction, 2026-12-07: the existing application moves to essential maintenance. Development effort shifts to the foundational reconstruction, coordinated with ChatGPT Work.

## 1. Immediate corrections

| Item | Status | What remains |
| --- | --- | --- |
| **Favorite-team matchup correction (PR #164).** Home next game, Team page next-game card, postseason-aware sections and Model Projections postseason games. | Ready at `f185565bceb19d7700c41ff45824d03ef4a18d67`. CI: 20 passed, 1 skipped by design; mergeable and clean. Not merged. | Explicit owner approval of the merge at that revision. It changes two protected files (`web/src/EditorialHome.tsx` and `src/cfb_analytics/dual_publish.py`) and adds the saved-team-row allowance in the `visual` check. |
| **Accurate official playoff participants in every model (finding P1).** Official and Momentum are correct. The live Standard field has Alabama and New Mexico in place of BYU and Boise State. | Not corrected. The 11:23 UTC daily refresh was never started by GitHub. My dispatch of a one-time full refresh was blocked by this session's permission system. | Either the owner runs **Actions → Refresh college football data → Run workflow** on `main` (season 2026, other options off), or authorizes me to dispatch it. The run rebuilds the season report with the official field, then regenerates Standard/Momentum. Tests must pass before anything is committed. The commit triggers the deploy. I will then re-verify production. |

**Why one refresh is enough.** Once the committed report has the official field, later deploys stay correct. The deploy workflow's step order, which runs Standard/Momentum before the report is rebuilt, only causes stale output when the committed report is stale. That defect is recorded below for the reconstruction. Under maintenance mode it is not being refactored; it would be fixed only if the inaccuracy recurs, and only with separate review.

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
7. **Missing postseason facts.** No approved source provides CFP dates, kickoff times, TV networks, stadium names for campus games, or team logos. *Lesson:* the successor's data plan needs licensed sources for these.
8. **Championship weekend and Selection Sunday.** Full details are in `CHAMPIONSHIP-WEEKEND-SELECTION-SUNDAY-FAILURE-RECORD-2026-12-06.md`.

## 4. Preservation inventory for migration

All of the following stay in the repository on `main` (or on PR #164's branch until it is decided). Nothing is deleted.

- **Models:** the incumbent prediction engine (`model.py`, `pipeline.py`, `predictions.py`, hash-guarded); Standard and Momentum (`dual_projection.py`, `dual_publish.py`); the CFP simulation and official-field handling (#160); playoff paths.
- **Archives:** pregame forecast archives (`docs/evidence/v9/pregame`, `docs/evidence/v10/synchronized`), strength history, rapid-confirmed results and model accountability.
- **Historical research:** `research/`, `data/`, V2–V8 evaluation documents and the program report cards.
- **Product requirements and contracts:** `docs/*-ROADMAP.md`, `docs/V6-PRODUCT-UX-CONTRACT.md`, `docs/UX-NAVIGATION.md`, the sticky-table standard, `docs/POLL-SNAPSHOT-CONTRACT.md`, `docs/EVENT-DRIVEN-DATA.md`, `docs/SHARED-ACQUISITION-CONTROL.md` and `docs/V10-ROADMAP.md` (requirements only; implementation suspended).
- **Tests:** the Python suite (1264 tests) and the browser acceptance suites. These are executable specifications of current behavior and are useful as migration parity checks.

## 5. Coordination with ChatGPT Work

I have no direct channel to ChatGPT Work. This document, the failure record and the production verification report are the handoff material. Unknowns stay unknown; nothing in them is estimated.
