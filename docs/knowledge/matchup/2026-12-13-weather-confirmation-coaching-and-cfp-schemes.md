# Weather confirmation, altitude mechanisms, coaching persistence and documented CFP schemes

Date: 2026-12-13 (before the CFP first round).

**Evidence labels:**
- **[D]** data we hold.
- **[P]** publicly reported. Every [P] item here comes from web-search summaries, and the pages were not opened (see the
  source reference standard).
- **[I]** inference.
- **[U]** unknown.

No forecast, methodology or archived assessment is changed.

## 1. Weather: registered confirmation of X1–X3 (2025–2026)

**Data.**
- **Source:** NOAA GHCNh hourly observations (AWS Open Data; U.S. Government public domain), streamed for the 129 home
  proxy stations. Only kickoff windows were kept: `weather-windows-2025-2026.json`, 1,447 of 1,478 games.
- **Calibration against ISD-Lite** (the source used in development), over about 45,000 shared hours in January–August
  2025:
  - temperature and wind agree within 0.5 in more than 99% of hours;
  - strong-wind (≥ 8 m/s) classification agrees 99.96% of the time;
  - precipitation of 1 mm or more agrees 99.7% of the time;
  - GHCNh's precipitation total is about 18% higher.

**Integrity record: a defective first run, kept on record.** The first acquisition (`d1b7ff76`) had two defects:
- 2026 files contain empty 5-minute placeholder rows, and the parser picked those over the real hourly reports.
- From late August 2025, GHCNh leaves hourly precipitation blank when a routine METAR carries no precipitation group.

The tests were run once on that data. Its results were:

| Test | Result |
|---|---|
| X1 total | −8.9 (6 heavy-rain games) |
| X1 dropback | −0.061 |
| X2 total | −5.9 |
| X2 dropback | −0.039 |
| X3 | +0.30 |

That run is **invalid**: only 53 games had any precipitation value.

**The correction (`0b1a6275`), committed before the rerun:**
- Skip empty rows.
- Prefer the routine hourly (FM-15) report, which is ISD-Lite's basis.
- **Documented deviation:** treat a blank precipitation value in a routine report as "no precipitation reported". Under
  the METAR convention the group appears only when precipitation fell; trace is reported as zero.
  - 1,209 windows rely entirely on this reading.
  - Heavy-rain hours are unaffected, because positive amounts are recorded.
  - Only the "no rain" comparison group depends on it.

The registered tests themselves were not changed.

**Confirmation results** [D]. The analysis sample is 1,029 games, after the 3-prior-game requirement; 13 heavy-rain and
25 strong-wind games are usable.

| Test | Estimate (95% CI) | p | Threshold | Verdict |
|---|---|---|---|---|
| X1 heavy rain → total points | −1.1 (−11.2, +8.0) | 0.82 | 3 | Consistent in sign, not confirmed |
| X1 heavy rain → dropback success | −0.037 (−0.085, +0.005) | 0.10 | 0.03 | Consistent; past threshold; not confirmed |
| X2 strong wind → total points | −3.3 (−9.1, +2.8) | 0.28 | 3 | Consistent; past threshold; not confirmed |
| X2 strong wind → dropback success | −0.030 (−0.061, +0.002) | 0.06 | 0.015 | Consistent; past threshold; not confirmed |
| X3 heavy rain hurts pass-oriented more (points per drive) | −0.17 (−1.23, +0.98) | 0.76 | 0.2 | Consistent, not confirmed |

**Reading** [I]:
- All five estimates point the predicted way. None is confirmed, because two seasons give too few extreme games.
- **Wind's effect on passing** is the most consistent weather finding we hold. Across all three samples, strong wind cuts
  dropback success by about 3 points of success rate:
  - development −0.030;
  - confirmation −0.030;
  - #215's linear tests had the same sign.
- **Heavy rain's effect on total points was much smaller here** than in development (−1.1 against −9.0). The development
  figure was probably inflated by a few deluge games. The exploratory finding stays exploratory.

## 2. Weather: nonlinear dose-response (descriptive, all 5,119 open-air games 2016–2026)

This pools samples already used, so it describes and does not test [D].

| Wind (m/s) | Games | Total points vs expected | Dropback success | Points per drive | Close 4th-quarter success minus overall |
|---|---|---|---|---|---|
| 0–2 | 1,241 | −0.5 | −0.001 | −0.00 | −0.004 |
| 2–4 | 1,952 | +0.7 | −0.001 | +0.04 | −0.002 |
| 4–6 | 1,070 | −0.4 | −0.003 | +0.02 | −0.008 |
| 6–8 | 468 | −1.5 | −0.011 | −0.04 | −0.010 |
| 8–10 | 144 | −4.0 | −0.026 | −0.18 | −0.001 |
| > 10 | 35 | **−9.6** | **−0.042** | −0.36 | **−0.069** |

| Precipitation in the 4-hour window (mm) | Games | Total | Dropback success | Rushing success |
|---|---|---|---|---|
| 0 | 4,060 | −0.1 | −0.001 | +0.002 |
| 0–1 | 180 | −1.8 | −0.015 | +0.001 |
| 1–5 | 172 | −0.3 | −0.031 | +0.001 |
| 5–15 | 77 | −5.3 | −0.053 | −0.013 |
| > 15 | 15 | **−14.2** | **−0.163** | −0.057 |

**Other bands** (four-hour kickoff window):
- **Extreme cold** (minimum ≤ −5 °C, 25 games): total −7.4; close-late success −0.068.
- **Heat** (maximum > 33 °C, 33 games): total **+5.8**, rushing success +0.034, points per drive +0.28. This is
  unexpected. It is consistent with defensive fatigue in heat [I]; the small sample means [U].

**What this shows** [I]:
- **Weather effects are thresholds, not slopes.**
  - Wind does nothing measurable below about 6 m/s.
  - Rain does nothing measurable below about 5 mm per four hours, apart from a small drop in passing success.
- In the **windiest games, late close-game offense collapses** (−0.069). That fits the kicking game and passing both
  failing when it matters [I].
- **By offensive style:**
  - In heavy rain, pass-oriented offenses lost about 0.41 points per drive and run-oriented about 0.11.
  - In strong wind, run-oriented offenses lost about 0.29 and pass-oriented about 0.10.
  - **Wind does not spare run-first teams.** Field position and kicking may explain this [U].
- **Playing surface (turf or grass) by precipitation: [U].** We hold no dated surface records for 129 stadiums. Surfaces
  change over time, so a single current list would misclassify past seasons. This needs a dated source. Nothing is
  inferred.

## 3. Altitude mechanisms (descriptive; 2027 reserved)

The altitude finding remains **promising but unconfirmed**. These measures describe visitors from below 600 m at venues
at or above 1,200 m, pooled over 2016–2026 [D].

| Possible mechanism | Measure | Altitude | Elsewhere |
|---|---|---|---|
| Sustained drives wear down the visiting defense | Home plays per drive | 5.92 | 5.80 |
| | Home seconds per drive | 156 | 160 |
| Fatigue accumulates with snaps defended | Home late-minus-overall success, visitor defense facing < 75 snaps | +0.014 | −0.009 |
| | Same, facing ≥ 75 snaps (29 games) | +0.031 | +0.007 |
| Tempo | Combined plays relative to both teams' norms | +1.3 | +1.2 |
| Late-game defense | Home close 4th-quarter success | 0.442 | 0.416 |

**Reading** [I]:
- **Drives are not meaningfully longer at altitude,** and the home late-game edge is about the same whatever the snap
  load. So the "long drives wear down the visitor" and "fatigue accumulates with snaps" mechanisms find no support in box
  data.
- What remains (from #216):
  - a **visitor pass-defense** deficit;
  - a modest **late-game defensive** deficit;
  - no deficit for **slow-tempo visitors**.
- Depth, substitution frequency, snap counts and in-game injuries are **not observable [U]**. They are the natural next
  evidence: official participation charts, where a school publishes them.

## 4. Coaching: persistence beyond expectation

The tests were preregistered (`281b8a58`). There are 1,374 program-seasons [D].

| Test | Development 2016–19 → next | Validation 2021–24 → next | 2025 → 2026 (descriptive) | Verdict |
|---|---|---|---|---|
| **C1** A program's beat-expectation margin persists into the next season | +0.21 (+0.13, +0.30) | **+0.11 (+0.02, +0.20), p = 0.013** | +0.17 | Passes multiple-testing correction; consistent; **below the 0.2 practical threshold** |
| **C2** Close-game "finishing" persists | +0.02 | +0.01 | +0.14 | Inconclusive |

**Reading** [I]:
- **Programs do carry a small, real "beats its numbers" tendency** from one year to the next: about 10–20% of the
  deviation.
- **Caveat:** our expectation has **no schedule adjustment.** Part of C1 may be strong programs being underrated by
  scoring averages, rather than coaching.
- **Close-game "finishing" is not a stable trait.** It behaves like noise from year to year, so a "clutch coach"
  narrative is not supported at program level.

**The twelve CFP head coaches** (descriptive). These are residuals in points against expectation, during the current
coach's tenure.
- **Population baseline:** after a loss −0.7; after a win +0.6; as a clear underdog +0.7; as a clear favourite −0.7.
- **Compare within a coach against the baseline, not across coaches:** schedule strength inflates the residuals of elite
  programs.

| Program (coach, from season) [P] | Games | After a loss | After a win | Clear underdog | Clear favourite | Same-season rematches (first → second margin) |
|---|---|---|---|---|---|---|
| Georgia (Kirby Smart, 2016) | 107 | +11.0 (15) | +6.7 | +8.4 (9) | +5.8 | Auburn −23 → +21; Alabama −17 → +15; Texas +15 → +3; Ole Miss +8 → −5 |
| Utah (Morgan Scalley, 2026) | 9 | — | +1.6 | — | −0.3 | — |
| Notre Dame (Marcus Freeman, 2022) | 44 | +14.0 (5) | +9.8 | +12.0 (3) | +10.2 | — |
| Wake Forest (Jake Dickert, 2025; **not coaching the CFP**) | 17 | +14.8 (2) | +10.1 | — | +19.5 | — |
| Texas (Steve Sarkisian, 2021) | 57 | −1.6 (15) | +1.8 | — | −1.0 | Georgia −15 → −3 |
| Tennessee (Josh Heupel, 2021) | 53 | **+11.2 (14)** | −0.8 | −11.2 (3) | +4.5 | — |
| Miami (Mario Cristobal, 2022) | 47 | +2.9 (14) | −4.8 | −1.8 (3) | −4.0 | — |
| BYU (Kalani Sitake, 2016) | 90 | +2.3 (32) | +2.6 | +2.6 (21) | +1.4 | Texas Tech −22 → −27 |
| Indiana (Curt Cignetti, 2024) | 30 | +13.1 (3) | +5.6 | — | +7.8 | Oregon +10 → +34 |
| Texas Tech (Joey McGuire, 2022) | 46 | **+8.9 (12)** | +0.3 | −2.2 (5) | +2.2 | BYU +22 → +27 |
| Iowa (Kirk Ferentz, 2016 in our data) | 97 | +4.1 (31) | +2.9 | **+5.2 (14)** | **−2.2** | — |
| Boise State (Spencer Danielson, 2024) | 29 | +8.0 (4) | −0.6 | — | −1.8 | UNLV +5 → +14 and +25 → +17; Colorado State +26 → +21; San Diego State −2 → +11 |

Figures in brackets are game counts.

**Within-coach patterns worth tracking** [I]. Small samples; descriptive, not established:
- **Heupel and McGuire:** responses after a loss beat their responses after a win by about 9–12 points, against a
  population difference of −1.3. Both coach in the first round.
- **Ferentz's Iowa:** beats expectation as an underdog and falls short as a favourite, a spread of 7.4 points against a
  population spread of 1.4. That fits a low-variance, margin-compressing style [I].
- **Smart's Georgia:** won the second meeting in both rematches it had lost (Auburn, Alabama).
- **Dickert's Wake Forest:** its residuals belong to a coach who will not coach the playoff.

## 5. Documented schemes for the twelve CFP programs [P]

These are the schemes and staff as publicly reported. Our statistical style profiles from #216 are a separate, [D]
layer: a documented scheme label is not a measured tendency, and neither is invented where unreported. Where sources
disagree, both versions are recorded.

| Program | Head coach | Offense (coordinator; reported scheme) | Defense (coordinator; reported base) | Notes |
|---|---|---|---|---|
| Georgia | Kirby Smart | Mike Bobo; "pro spread" | Glenn Schumann; 3-4 base; Travaris Robinson co-DC | — |
| Utah | Morgan Scalley (1st season; Kyle Whittingham left for Michigan) | Kevin McGiven (new, from Utah State); spread with RPO and designed QB runs | Colton Swan (new); 4-2-5 reported, one source says 4-3 | Base front [U] |
| Notre Dame | Marcus Freeman | Mike Denbrock; "multiple", described as built on 11 personnel | Chris Ash; Aaron Henry co-DC | Defensive scheme detail [U] |
| Wake Forest | **Interim: Justin Kramer** (Jake Dickert to Michigan, Dec 10–11) | Rob Ezell; Dan Enos co-OC/QB | Scottie Hazelton; Freddie Banks co-DC | Both coordinators reported to stay for the CFP. Scheme detail [U] |
| Texas | Steve Sarkisian (play-caller) | Kyle Flood; A. J. Milwee co-OC; "pro-style spread" | **Will Muschamp (new)**, replacing Pete Kwiatkowski; Johnny Nansen co-DC | Kwiatkowski's 2-4-5 and coverage mix no longer apply. Muschamp's 2026 structure [U] |
| Tennessee | Josh Heupel | Joey Halzle; "veer and shoot" | **Jim Knowles (new; ex-Ohio State, Penn State)**; Anthony Poindexter co-DC; 4-2-5 listed | Knowles's defense described as complex |
| Miami | Mario Cristobal | Shannon Dawson; "air raid" | Corey Hetherman (2nd season); 4-2-5 | Both extended April 2026 |
| BYU | Kalani Sitake | Aaron Roderick; "power spread" | **Kelly Poppinga (promoted; Jay Hill left for Michigan)**; multiple odd and even fronts and 5-DB looks reported | One base-4-3 listing comes from a video-game profile and is discounted |
| Indiana | Curt Cignetti | Mike Shanahan; Tino Sunseri co-OC; "pro spread" | Bryant Haines; multiple 4-2-5 | Staff stable since 2024 |
| Texas Tech | Joey McGuire | Mack Leftwich; Air Raid concepts with RPO ("run and gun" in one listing) | Shiel Wood; multiple 3-4 with pre-snap movement and blitz packages | — |
| Iowa | Kirk Ferentz | Tim Lester; descriptions conflict: wide zone and play-action (Shanahan tree), RPO blend, or "West Coast" | Phil Parker; 4-2-5 with disciplined zone, some 3-3-5, pressure mostly on passing downs | A preview notes vulnerability to run game and motion |
| Boise State | Spencer Danielson | Nate Potter; Zak Hill co-OC; "pro spread" | Erik Chinander; Terrence Brown co-DC; 4-2-5 | — |

**Where documented schemes and our data line up or conflict** [I]:
- **Texas Tech:** the reported Air Raid/RPO identity fits its 95th-percentile explosive rate [D], but **not** its
  76th-percentile run share [D]. In 2026 it runs more than an "Air Raid" label implies, so the label should not stand
  in for measured tendency. Its multiple 3-4 defense is 97th percentile against the run and 45th against the pass [D].
- **Iowa:** the reported vulnerability to run games and motion [P] **conflicts** with its 95th-percentile run defense
  [D]. Our data does not support that preview claim for 2026.
- **Miami:** an "air raid" with a 22nd-percentile run share [D] is consistent. Its 4-2-5 pass defense is 28th [D].
- **Texas:** the defensive coordinator changed, yet the 2026 defense is elite [D]: 98th/92nd percentile in run/pass
  success allowed, 99th in points per drive. Tennessee, also under a new DC, is 100th. No statistical cost from either
  change is visible.

**Coaching changes that matter for evaluation.** Wake Forest (interim head coach for the quarterfinal), Utah (new head
coach and both coordinators), Texas (new DC), Tennessee (new DC) and BYU (new DC). For these programs, multi-year
coaching profiles describe a different staff [I].

**Sources** (URL references; pages not opened unless stated):
- **Official athletics sites:** [georgiadogs.com](https://georgiadogs.com/sports/football/coaches),
  [godeacs.com](https://godeacs.com/sports/football/coaches), [utsports.com](https://utsports.com/sports/football/roster),
  [iuhoosiers.com](https://iuhoosiers.com/sports/football/coaches),
  [hawkeyesports.com](https://hawkeyesports.com/sports/football/roster),
  [broncosports.com](https://broncosports.com/sports/football/coaches),
  [byucougars.com](https://byucougars.com/sports/football/roster/season/2026/staff/aaron-roderick),
  [miamihurricanes.com](https://miamihurricanes.com/news/2026/08/19/canes-camp-report-aug-19),
  [texastech.com game notes](https://texastech.com/documents/download/2026/8/31/2026_Texas_Tech_Game_Notes_-_GM1_-_ACU.pdf).
- **Wikipedia 2026 team pages:** [Georgia](https://en.wikipedia.org/wiki/2026_Georgia_Bulldogs_football_team),
  [Utah](https://en.wikipedia.org/wiki/2026_Utah_Utes_football_team),
  [Notre Dame](https://en.wikipedia.org/wiki/2026_Notre_Dame_Fighting_Irish_football_team),
  [Texas](https://en.wikipedia.org/wiki/2026_Texas_Longhorns_football_team),
  [Tennessee](https://en.wikipedia.org/wiki/2026_Tennessee_Volunteers_football_team),
  [Miami](https://en.wikipedia.org/wiki/2026_Miami_Hurricanes_football_team),
  [BYU](https://en.wikipedia.org/wiki/2026_BYU_Cougars_football_team),
  [Indiana](https://en.wikipedia.org/wiki/2026_Indiana_Hoosiers_football_team),
  [Texas Tech](https://en.wikipedia.org/wiki/2026_Texas_Tech_Red_Raiders_football_team),
  [Iowa](https://en.wikipedia.org/wiki/2026_Iowa_Hawkeyes_football_team),
  [Boise State](https://en.wikipedia.org/wiki/2026_Boise_State_Broncos_football_team).
- **Reporting:**
  - Utah: Deseret News on [McGiven](https://www.deseret.com/sports/2026/03/26/utah-utes-new-offense-install-kevin-mcgiven-devon-dampier/)
    and [Swan](https://www.deseret.com/sports/2026/04/02/colton-swan-new-utah-defensive-coordinator/).
  - Dickert: [Michigan Daily](https://www.michigandaily.com/sports/football/michigan-hires-jake-dickert-as-head-football-coach/),
    [Yahoo](https://sports.yahoo.com/college-football/breaking-news/article/michigan-hires-wake-forests-jake-dickert-as-head-coach-141430254.html),
    [FootballScoop](https://www.footballscoop.com/2026/12/10/michigan-hiring-jake-dickert-as-new-head-football-coach),
    [Washington Post](https://www.washingtonpost.com/sports/colleges/2026/12/11/wake-forest-playoff-coach-jake-dickert/58c559a8-f58d-11f1-86fa-1c77a3d526b5_story.html).
  - Texas: [SI](https://www.si.com/college/texas/football/steve-sarkisian-makes-pair-of-shocking-texas-longhorns-coaching-moves)
    and [Eyes Up](https://www.eyesup.football/teams/texas/schemes), which is out of date on the DC.
  - Tennessee: [A to Z Sports](https://atozsports.com/nashville/volunteers/josh-heupel-updates-vols-tennessee-football-defensive-coordinator-jim-knowles-complicated-defense/).
  - Miami: [The Miami Hurricane](https://themiamihurricane.com/2026/04/14/miami-football-extends-both-coordinators-after-national-championship-appearance/).
  - BYU: [KSL](https://sports.ksl.com/ncaa/byu-football/byu-football-depth-chart-spring-projection/573387).
  - Iowa: [Daily Iowan](https://dailyiowan.com/2026/04/22/takeaways-from-iowa-footballs-coordinator-press-conference/)
    and [Illini Board](https://www.illiniboard.com/craig-has-the-scout-iowa-2026/).
  - Texas Tech: [Staking the Plains](https://www.stakingtheplains.com/2026/12/01/the-week-ahead-texas-tech-vs-utah/)
    and [Sharp Football Analysis](https://www.sharpfootballanalysis.com/betting/texas-tech-utah-college-football-prediction-2026/).
  - Boise State: [SI](https://www.si.com/college/boise-state/football/boise-state-assistant-receives-promotion-to-co-offensive-coordinator).

**Still unknown [U]:**
- formation and personnel-package frequencies;
- coverage-shell mixes for 2026;
- blitz rates;
- play-caller tendencies by down and distance.

These need play-level charting or film. We hold none and do not infer them.

## 6. CFP accountability: what will be evaluated after each game

The archived pregame assessments (#213), the environment addendum (#215), the style notes (#216) and this document stay
unchanged.

After each first-round game (Dec. 19–20), I will compare actual results with these items, using box data and public game
reports:
- expected and actual score and margin;
- game progression: halves and the late close-game phase;
- unit matchups: run against run defense, pass against pass defense, pressure, explosives;
- documented tactical and coaching adjustments, [P] only;
- personnel performance as reported;
- observed weather against the pre-kickoff climatology;
- decisive events and their causes.

Each item will be recorded as understood correctly, misunderstood or unresolved.
