# PR #164: postseason maintenance package, now including the Team page (2026-12-07)

The Team page corrections are in the same consolidated package as the Home correction (PR #164, branch `fix/favorite-next-game`). There is no separate PR.

- **Revision for approval:** `f185565bceb19d7700c41ff45824d03ef4a18d67`
- **Previously reviewed Home revision:** `2b388dd5`. It is unchanged except for the three Team page commits on top.

## 1. What a Texas Tech fan now sees on the Team page

The page opens on the primary favorite. A **next-game card** sits directly below the six headline tiles in Overview and is also the first item in Schedule & Predictions. For Texas Tech, using the real published data, it shows:

| Field | Shown |
| --- | --- |
| Round | NEXT GAME · CFP FIRST ROUND |
| Matchup with official seeds | No. 10 Texas Tech at No. 7 Miami (FL) |
| Location | Miami (FL) home field (first-round games are played at the higher seed) |
| Date, kickoff and TV | "Date and kickoff TBA · TV network TBA" (none is published yet; the date and time appear automatically when the postseason file has them) |
| Official | 29% to win · projected to lose by 6.9 |
| Standard | 24% to win · Texas Tech 27, Miami (FL) 39 |
| Momentum | 31% to win · Texas Tech 30, Miami (FL) 37 |
| Next possible opponent | With a first-round win: No. 2 Utah in the quarterfinals |
| Actions | **Detailed Matchup Analysis** opens the existing comparison with the home team and venue as scheduled. **Championship & Playoff Paths** opens Playoffs on Texas Tech's path. |

**Other team states:**
- **Seeds 1–4:** a bye card naming the quarterfinal opponent ("Winner of No. 8 / No. 9"), with neutral site and date/TV TBA.
- **A team that lost a CFP game:** "Eliminated from the CFP", the same wording Home uses.
- **Teams outside the field, bowl teams and teams with no games:** their postseason status, or their bowl game when it is listed.

**Sections corrected:**

| Section | Change |
| --- | --- |
| Upcoming Matchup Confidence | Includes postseason forecasts (Texas Tech: 70.7%, the Miami pick) |
| Strongest Remaining Opponent | Includes postseason opponents (#5 Miami (FL)) |
| Schedule & Predictions | Opens with the card; lists postseason games; Remaining Opponent Strength and the prediction-explanations table include the CFP game (29.3%) |
| Model Projections | A Texas Tech fan sees the CFP game with both models and the Official forecast, not "No remaining games match this selection" (fixes finding P3) |
| Current CFP Outlook and National Title Odds | Show the elimination status only after a completed CFP loss, never from a simulated 0% |
| Championship & Playoff Paths | Opened directly from the card, on the selected team |

**Consistency:** Home, Teams, Model Projections and Game Predictions all use the same functions and published values.
- **Official:** Texas Tech 29.3% on Home and on the Team page; Miami 71% in Model Projections and Game Predictions.
- **Standard:** 24% on the Team page, 76% for Miami in Model Projections (the same figure from each team's side).
- **Momentum:** 31% on the Team page, 69% for Miami in Model Projections.

## 2. How the Standard and Momentum scores are produced

- **New file section:** `dual_publish.py` adds a separate `postseason_games` list to `dual-projections.json`. It covers upcoming bowl and CFP games only.
- **Same calculation:** each game uses the existing `dp.project` and `dp.probability` functions with each model's existing ratings, scale and fit, plus the published official pick.
- **Nothing existing changes.** Games, team records, win distributions and the Standard/Momentum playoff simulation are unchanged. I regenerated the file and confirmed `games` and `teams` are byte-identical to before.
- **Unrated teams:** any game involving one is left out, never estimated.
- **No model change.** No methodology change, and the frozen official forecast engine is untouched.
- **When it goes live:** the data file is not committed in this PR. The deploy workflow regenerates it, so the projected scores appear on the first deploy after merge. Until then the card shows "Projection unavailable" for those two lines.

## 3. Evidence (what actually ran)

**Local, on the final code, with CI's data staging**
- **Python:** 1264 passed, 1 skipped.
- **Build:** production build and dashboard bundle check pass.
- **Browser checks, all passing:**
  - **Team page (new):** team-next-game at Android Pixel 7, 390px and 1536px. It covers the card, tiles, explanations, matchup analysis, the paths link, Model Projections, the bye, the outside-field team and the eliminated team.
  - **Home and next-game:** favorite-next-game, next-game-unit, editorial-home, and the visual check `editorial-polish` (before/after).
  - **Layout and navigation:** mobile-smoke, section-navigation, table-usability.
  - **Playoffs and predictions:** postseason, official-selections, model-projections, prediction-explanations, market-calculator, market-analysis.
  - **Other pages:** school-search, strength-scores, offense-defense, stat-explanations, team-briefing, accessibility-pass-d.
  - **Favorites:** favorite-defaults and favorite-defaults-unit.
  - **Controlled season stage:** editorial-home, market-calculator, market-analysis and prediction-explanations.
- **New Python test:** postseason projections use the same projection, keep published names, and skip unrated and completed games.
- **Protected-path guard:** 2 protected files, both approved through the branch exception file: `EditorialHome.tsx` (already requested) and `src/cfb_analytics/dual_publish.py` (new).

**CI at `f185565b`:** all 21 checks completed: 20 passed and 1 was skipped by design (`refresh-evidence`). They include `frontend` (with the new Team page check), `visual`, `python`, `pytest`, `regression` and `devices`.

## 4. Design decisions you should know about

1. **The card sits below the headline tiles, not above them.**
   - mobile-smoke enforces an existing rule: the profile's first metrics must be visible on a phone without scrolling.
   - At 375px those metrics end about 100px above the bottom of the screen, and a card above them failed that rule.
   - So the card comes right after the six headline tiles (rank, strength, record, projected wins, AP, Coaches) and before everything else. It is also the first item in Schedule & Predictions.
   - I didn't weaken the check.
2. **Elimination wording.** A standing test forbids the word "eliminated" in any `.tsx` file, so a simulated 0% is never called elimination.
   - The Team page takes the status from the shared helper in `nextGame.ts` (`lostCfpGame` and `postseasonStatus`). It shows "Eliminated from the CFP" only after a completed CFP loss, the same wording Home already shows.
   - I didn't change the test. Because the wording lives in a `.ts` file, that `.tsx`-only check doesn't see it, so it is flagged here for your review rather than slipped past the check.
3. **Not available from any approved source:**
   - **Team logos:** no logo assets exist in the repository or the data, so none are shown and none were invented. Adding them needs an approved, licensed source and a separate decision.
   - **CFP dates, kickoff times and TV networks:** absent from every data source. Shown as TBA and filled automatically once the postseason file carries a start time.
   - **Exact stadium:** venue names aren't in the data for CFP games. The card states the published rule (the higher seed hosts).

## 5. Screenshots (Texas Tech, Android Pixel 7, real published data)

Folder: `team-screens/`, next to this report.

| File | Shows |
| --- | --- |
| `1a` | Top of the profile |
| `1b` | Headline tiles and the next-game card |
| `1c` | Full Overview page |
| `2` | The card on its own |
| `3` | Postseason-aware tiles |
| `4` | Schedule & Predictions postseason games |
| `5` | Model Projections CFP card |
| `6` | Championship & Playoff Paths opened from the card |
| `0` | Home |

## 6. Approval requested

1. The protected Home file change (`web/src/EditorialHome.tsx`, pinned by sha256), as previously requested.
2. The protected `src/cfb_analytics/dual_publish.py` change (new `postseason_games` list, no methodology change).
3. The narrowly scoped saved-team-row allowance in the `visual` check (`editorial-polish.mjs`), as previously requested.
4. Merging PR #164 at `f185565bceb19d7700c41ff45824d03ef4a18d67`.

**Still open, unchanged:**
- **P1:** the deploy-workflow step order that left Standard's playoff field stale needs its own reviewed correction. The 12:05 UTC check after the daily refresh is still scheduled.
- **Operational acceptance:** Friday, Saturday and Sunday remain failed.
- **Version 10 closure:** remains suspended.
