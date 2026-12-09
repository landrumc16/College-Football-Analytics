# Selection Sunday production verification — consolidated report (2026-12-07)

Public site: https://landrumc16.github.io/College-Football-Analytics/

## 1. Merges

| PR | Approved revision | Merged revision (main merged in only) | Merge commit |
| --- | --- | --- | --- |
| #161 season-stage test audit | `1472dadaef00c2f90ec8514f0d84a0730acd1e32` | same | `2bb871e962c5961534d1e1b15ac48f2f0bb25c2a` |
| #160 official field in the bracket simulation | `8cfb902449d41fddb0e8096edf98e891147cbdef` | `aff34e834ba87b81a196ca839d0c09c4a65171d8` | `ef2e1ee7505c3d4147d019af2f4c8091d128b20c` |
| #159 official status on Team pages | `0754ce42bd5da85d310f873077c85e7aaec0efa4` | `aeace4c09b621feea5215b84ab5d207656cc6665` | `d28d9f5ef00d6e4be96843f065c7ba8fafde9c9b` |

- **Only main was merged in.** For both #160 and #159, the merged revision's diff against main matches the approved revision's diff line for line. The only exception is one #160 test edit that #161 had already put on main in identical form.
- **Not merged:** #164 (the favorite's next-game correction) is not merged. It waits for explicit owner approval at its current revision (see section 6).

## 2. CI and tests (what actually ran)

**#160 at `aff34e83`**
- Every CI check passed except `frontend`. It failed on the acknowledged v6-browser 4× CPU benchmark (3,175 ms against the 3,000 ms budget). I didn't rerun it, raise the budget or disable it.
- That failure stopped the job, so 15 checks never ran in CI. I ran them locally at `aff34e83` with CI's staging, and all passed:
  - market-calculator, market-analysis, strength-scores, school-search, offense-defense, model-projections, prediction-explanations, postseason, official-selections;
  - controlled-stage runs of editorial-home, market-calculator, market-analysis and prediction-explanations;
  - stat-explanations, team-briefing, accessibility-pass-d;
  - the PWA asset check.
- Python: 1258 passed, 6 skipped.

**#159 at `aeace4c0`**
- All CI checks passed.
- Locally, 16 checks also passed: mobile-smoke, editorial-home, section-navigation, table-usability, postseason, official-selections, school-search, four controlled-stage checks, stat-explanations, team-briefing, accessibility-pass-d, favorite-defaults and favorite-defaults-unit.

## 3. #160 analytical revalidation (official field)

- **Field:** exactly the 12 official teams in seed order. Seeds 1–4 have a first-round bye with probability 1.
- **First-round pairs:** the two teams' quarterfinal chances add to 1 for 8/9, 7/10, 6/11 and 5/12.
- **Totals:** round totals are 12, 8, 4, 2 and 1. Every non-selected team is at 0 in every round.
- **Venues:** first-round games are on the higher seed's campus and later rounds are neutral. This is the existing bracket code; #160 doesn't change it.
- **Method:** the game model, the 10,000 simulations and the seed are unchanged. The official field only replaces the field the model used to select itself.
- **Browser vs. Python:** on the live packet, all 138 teams match exactly.
- **Standard and Momentum:** both play the official 12 when the report comes from the official-field simulation. See finding P1.
- **Archive:** no archive files changed.
- **Texas Tech (No. 10):** quarterfinal 28.9%, title 0.94%. Georgia (No. 1): title 43.2%.

## 4. Production acceptance (live site, Pixel 7 and 1536px)

The workflow's success was not taken as proof of deployment. Before testing, I confirmed that the live app code contains #159's text ("Not selected for the CFP", "Official CFP Field") and that the live `season-report.json` reports `cfp.field_source = official_cfp_selections`.

**Result: 34 of 35 checks pass.**

| Area | Result |
| --- | --- |
| Official bracket (Playoffs): all 12 teams, Opening-Round Matchups, projected field replaced | Pass at both widths |
| Official probabilities: field from the official simulation, totals, eliminated teams at 0 | Pass |
| All 12 Team pages: "Selected: No. N seed" (bye noted for 1–4), title odds equal to the report | Pass at Pixel 7. Georgia, Texas Tech and Alabama also at 1536 |
| Eliminated status: Alabama "Not selected for the CFP", title "Not in the CFP field" | Pass |
| Texas Tech's path: Championship & Playoff Paths panel ("Official selections are published") | Pass |
| First-round predictions: 4 CFP first-round cards in Game Predictions | Pass at both widths |
| Standard and Momentum page loads with both models | Pass at both widths |
| **Standard and Momentum playoff field = official 12** | **FAIL for Standard** (finding P1) |
| What-if: Explore Scenarios opens; the packet carries the official field | Pass |
| Favorite defaults: each Team page opens on the saved favorite | Pass |
| Accountability and archive: Prediction Track Record, 268 archived pregame forecasts | Pass at both widths |
| Home and Playoffs load with official positions; no page errors | Pass, but see finding P2 |

Screenshots are in the `prodacc/` folder next to this report: Home, Playoffs, Texas Tech's Team page (both widths) and the playoff path panel.

## 5. Findings

**P1 — Standard's playoff field on the live site is not the official field (production data, Standard/Momentum page).**
- **What's wrong:** the live `dual-projections.json` (generated 03:55 UTC) puts Alabama and New Mexico into Standard's field in place of BYU and Boise State. Momentum matches the official 12, but only by coincidence.
- **Cause:** `dashboard.yml` refreshes the Standard/Momentum file before it regenerates the season report. That step reads the committed `data/season-2026-report.json`, which was built before #160 and has no `field_source` marker. Without the marker, the official field is never passed to the simulation.
- **Self-correction expected:** the daily refresh (11:23 UTC) regenerates the report and then the Standard/Momentum file, in that order, and commits both. The next deploy should then publish the official field for both models.
- **Follow-up:** a check-in is scheduled for 12:05 UTC to verify this. The underlying step-order issue in the deploy workflow is a separate correction and needs its own review; nothing has been changed.
- **Official forecasts are unaffected.** The site labels the Standard/Momentum file as a preview.

**P2 — The favorite's CFP game is still not on Home in production (the owner's usability report).**
- The live Home row reads "Texas Tech · No upcoming game listed". This is what #164 fixes, and it is unmerged pending approval.

**P3 — Model Projections for a postseason-only favorite.**
- With Texas Tech saved, the page shows "No remaining games match this selection" until the fan taps "Show Every Team".
- The cause is that the Standard/Momentum projections cover regular-season games only. This is existing behaviour, recorded and not changed.

**Operations — two poll refreshes overlapped.**
- Two "Refresh official polls" runs collided after #160 merged. Run 47744903550 failed with a merge conflict on `data/postseason-announced-2026.json`.
- The other run's refresh (`f0f17f4b`) published, so no data was lost. Recorded in the failure record; nothing was changed.

## 6. #164 status (correction, not merged)

- **Revision:** `2b388dd533d699f7297587c55aa897aacaba1dcc`. It is the reviewed `3b5d4722` with main merged in. The only conflict was the guard test's exception list, resolved by keeping both entries.
- **CI:** fully green at `3b5d4722`. A new run has started on the merged head.
- **Local checks on the merged head:** Python 1262 passed / 2 skipped, the build passes, and next-game-unit, favorite-next-game, editorial-home, official-selections, postseason and school-search all pass.
- **Needs owner authorization:** the protected `EditorialHome.tsx` pin (branch exception file plus V9 pin) and the narrowly scoped saved-team-row allowance in `editorial-polish.mjs`.

## 7. Correctness by category

| Category | Status |
| --- | --- |
| Product correctness | Official bracket, Team pages, eliminated status, paths and predictions are correct live. The favorite's next game on Home is pending #164 |
| Analytical correctness | Official-field odds are correct and browser and Python match. Standard's playoff field on the live site is wrong (P1, preview data) |
| Seasonal-test correctness | Season-stage-dependent checks pass on both the live and controlled stages (#161) |
| Performance | The v6-browser 4× CPU benchmark is an existing deficiency: 3,175 ms and 3,388 ms on two runs, within budget on a third. Unchanged and not tuned |
| Essential data publication | Report, postseason and what-if packet are published with the official field. The Standard/Momentum file is waiting on the daily refresh |
| Public availability | All checked pages load on Pixel 7 and 1536px with no page errors |

Friday, Saturday and Sunday operational acceptance remain failed, as previously recorded. Version 10 closure remains suspended.

## 8. Update: 12:05 UTC re-check of finding P1

**Result: P1 did not self-correct. Standard's playoff field on the live site is still not the official field.**

| Check | Result |
| --- | --- |
| Daily 11:23 UTC full data refresh | **Did not run.** GitHub started no scheduled run of "Refresh college football data" today. No full refresh has been dispatched since. |
| Committed `data/season-2026-report.json` | Unchanged since Dec 6 19:24 UTC. It still has no `cfp.field_source` marker. |
| Live `season-report.json` | `field_source = official_cfp_selections` (correct; regenerated at deploy) |
| Live `dual-projections.json` | Still the file generated at 03:55 UTC; the 05:44 and 06:14 deploys did not regenerate it. **Standard:** Alabama and New Mexico in place of BYU and Boise State. **Momentum:** equals the official 12. |
| Production acceptance rerun (Pixel 7 and 1536px) | **34 of 35 pass**, the same as at 04:20 UTC. The only failure is P1. Screenshots and results are in `prodacc-1205/`. |

**Why there was no refresh.**
- Every "Refresh college football data" run today (05:42, 06:03, 11:32, 11:52 UTC) was a rapid-only dispatch for the old batch `ai-20261206T062112Z-97d72c667662`.
- The rapid-publication guard correctly refused that batch ("Refusing stale observation"), so each run failed by design and its refresh job was skipped.
- The 11:23 scheduled start was dropped. Nothing else dispatches a full baseline refresh outside game-window events.
- I made no changes and did not dispatch a refresh. Dispatching one, or correcting the `dashboard.yml` step order, needs owner direction and a separate review.

**What fixes P1.** Either of these would correct it:
- a full data refresh that rebuilds the committed report with the official field and then regenerates the Standard/Momentum file; or
- a reviewed fix to the `dashboard.yml` step order.

Official forecasts, the official bracket and all Team pages are unaffected.

**Operations note.** The repeated rapid-only dispatches of an already-refused batch are recorded as an operational observation. Each one ends as a failed run.

**PR #164.** Head `f185565b`, unchanged: 20 checks passed, 1 skipped by design, mergeable and clean. Main is 4 commits ahead (data and operations files only). It still needs explicit owner approval.

## 9. Update: 13:50 UTC, after the owner-authorized merge and refresh

| Step | Result |
| --- | --- |
| PR #164 merge | Merged at the approved `f185565b`; merge commit `7476d4c0`. Its push deploy (run 47831222793) succeeded. |
| Full data refresh | Run 47831227001 succeeded. Commit `793f150b` rebuilt the report with `field_source = official_cfp_selections`. |
| Deploy of the refreshed data | Run 47831702830 succeeded and was live at 13:40 UTC. |
| **P1: Standard and Momentum playoff field** | **Resolved.** The live Official, Standard and Momentum fields are each exactly the official 12. |
| Archives | Append-only. No line removed from any evidence, archive or pregame history file. |
| Production acceptance (Pixel 7 and 1536px) | **35 of 35 pass.** Three checks were first updated to the current wording and the new postseason section in Model Projections. Results and screenshots are in `prodacc-1345/`. |
| Live Home and Team page (Texas Tech) | Live with #164. The card shows the real kickoff (Sun, Dec 20, 12:30 AM UTC), TV TBA, Official 29% (projected to lose by 6.9), Standard 24% (27–39), Momentum 31% (30–37) and the quarterfinal opponent (No. 2 Utah). |

**New defect introduced by the refresh: official seeds not shown on live cards.**
- **What changed:** CFBD's own CFP listing ("College Football Playoff First Round Game") replaced the placeholders built from the official selections.
- **Effect:** the app's playoff-round recognition expected "CFP First Round". Cards now show model ranks (#8 Texas Tech at #5 Miami (FL)) instead of seeds (No. 10 at No. 7), and playoff-first ordering is lost.
- **After Dec 19–20:** CFP losses would not register as elimination.
- **Fix prepared:** branch `fix/cfp-round-labels` at `3bb42d7a`. It needs owner approval for a PR and merge.
