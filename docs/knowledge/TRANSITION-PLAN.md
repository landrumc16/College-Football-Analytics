# Records Room operational transition plan (prepared and tested; not executed)

**Status:** every stage is built and tested on this branch. **None runs in production.**
- Production keeps publishing from its existing files.
- Starting any stage needs your approval at a tested SHA.
- Code: `src/cfa_knowledge/transition.py`. Tests: `tests/knowledge/test_transition.py`.

## Stages

The setting `RECORDS_ROOM_STAGE` chooses the stage. A missing or unknown value reads as `dormant`, so the system fails closed.

| Stage | Files through intake | Publishes a generation | Independent readback | Reaches the public site | Entry condition |
|---|---|---|---|---|---|
| 1 `dormant` | no | no | no | no | Merge with your approval. The app already falls back when no verified generation exists |
| 2 `parallel` | yes | to a private directory only | no | no | Your approval to add the intake step to the production workflows |
| 3 `observation` | yes | private | yes | no | Stage 2 shows no filing failures for at least one full game day |
| 4 `active` | yes | yes | yes | **yes** | `gate()` reports no blockers **and** you approve a tested SHA |

**Rollback at any stage:**
- Set the setting back to `dormant`.
- Stage 4 additionally restores the previous generation with `cfa_knowledge.recovery`; the CI job `restore-and-roll-back` tests this.
- The existing files are never removed, so the app's fallback stays available.

## What is measured, separately

Each item (one game result, one ranking release) carries a chain of timestamps. Each timestamp records where it came from.

| Step | Origin | Source of the timestamp |
|---|---|---|
| event | artifact | scheduled kickoff (the final whistle is not in any retained artifact, so event→available includes the game itself) |
| source available | production | `available_after` in the production latency ledger |
| detected | production, or local in a rehearsal | the ledger's `detected_at` |
| validated | local | after the artifact contract check (`validate_games`) |
| filed | local | after the universal intake files it |
| published | local | after a verified generation is written |
| readback | local | after an independent fresh read of the published manifest and facts, verified by hash |

**Measurement rules:**
- A segment is timed only when both ends come from the same clock: actual (artifact or production) or local.
- Mixed segments are counted as excluded, never timed. Comparing a production time with a rehearsal's present-day time would be meaningless.
- **The objective:** 95% of items from source availability to readback within 5 minutes. It is computed only over complete chains measured in production.
- Before that, its status is `unknown`, not met and not failed.

**Representative evidence**, required before the objective can be stated. Elapsed time alone is not enough.

| Criterion | Minimum |
|---|---:|
| Games with a complete actual chain | 100 |
| Ranking releases with a complete actual chain | 6 |
| Distinct game days | 6 |
| Saturdays | 3 |
| Games on the busiest day | 40 |

## Rehearsal on actual events (run 2026-12-08)

`python -m cfa_knowledge.transition rehearse --ledger operations/latency-ledger.json`

- **Ledger:** the production latency ledger on `main` (cbd85f37), with 12 items.
- **Method:** each of the 10 actual games was replayed through stage 3 on a scratch catalog. Its scheduled row was filed first, then the final row was filed.
- **Not replayed:** the 2 ranking items. Polls take a separate intake path that this rehearsal does not cover.
- **Evidence file:** `transition-rehearsal.json`.

| Segment | Items | Median | Max | Clock |
|---|---:|---:|---:|---|
| event → source available | 3 | 3 h 49 min | 4 h 7 min | actual (kickoff to final availability) |
| source available → detected | 3 | 126 s | 131 s | actual (production) |
| detected → validated | 0 | — | — | 10 excluded (mixed clocks) |
| validated → filed | 10 | 0.008 s | 0.013 s | local |
| filed → published | 10 | 0.25 s | 0.27 s | local |
| published → readback | 10 | < 0.01 s | < 0.01 s | local |

**What this shows:**
- Filing, publishing and reading back one game takes under a second on this machine.
- In production, detection followed availability by about two minutes, on the only three games where the ledger recorded both times.

**What it does not show:**
- The objective is **unknown**. There are 0 complete production chains, against 100 games and 6 releases required.
- Only 3 of the 12 ledger items record when the source became available, and 7 record the production run's publication
  step (about 1.3 s after detection). **No item records both**, so no production chain from availability to publication
  exists yet. The ledger's publication step is also not a readback from the public site.
- Production timing of the intake itself is unmeasured. Production runners are slower than this machine, and deployment to the site adds time that only stage 4 can measure.

## Current activation blockers (output of `gate()`)

1. The objective is unknown: 0 complete actual-event chains.
2. The evidence is not representative: games 0/100, ranking releases 0/6, game days 0/6, Saturdays 0/3, busiest day 0/40.
3. Physical Android PWA acceptance is not recorded. The procedure is in `ANDROID-PWA-ACCEPTANCE.md`.
4. You have not approved a tested SHA.

## Season-calendar note

The 2026 regular season and conference championships are over. The bowl games and the playoff give roughly 40 more games across about 15 days, but no day with 40 games. **Representative evidence therefore cannot be collected before the 2027 season**, even if stage 2 started now. Stages 2 and 3 can still run through the postseason to measure filing reliability and segment timings. That is useful evidence but not sufficient for activation.
