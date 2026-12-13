# Historical matchup reconstruction and game context: first results (2026-12-13)

This research answers three owner directives issued 2026-12-13:

- **Historical Matchup Reconstruction.**
- **Game Context and Research Bias.**
- **Game Environment and Competitive Conditions.**

It uses only existing archives and permitted sources. No model, forecast or methodology was changed.

Code and results:

| Part | Script | Output |
|---|---|---|
| Context study | `research/v10/context/context_study.py` | `context-study-results.json` |
| Reconstruction | `research/v10/reconstruction/reconstruct.py` | `research/v10/reconstruction/2025-pilot/` |

## 1. How much historical information supports reconstruction

### Coverage today

| Information | Held? | Source and coverage | Supports |
|---|---|---|---|
| Final scores, home/away/neutral, week | Yes | Team-game archive 2016–2026; games 2014–2015 | Everything below |
| Kickoff date and time (UTC) | Yes | Same | Rest, byes, short weeks, kickoff *order*. Not local kickoff time: home time zones are not held. |
| Pregame team strength | Yes | Week-by-week replay of the incumbent method 2016–2025 (`challenger-features`). Built from games before each week, including a constant 3-point home term. | Expected winner, margin, probability |
| Pregame unit performance | Yes | Per-game offense/defense boxes 2016–2026 (rushing, dropbacks, explosives, sacks, stuffs, third down, red zone, turnovers, drives, late-game) | Interactions and progression, season-to-date before kickoff |
| Plays per game (previous-game load, pace) | Yes, with a caveat | Same | Load and tempo. **Boxes exclude garbage-time plays** (margin > 38 in Q2, > 28 in Q3, > 22 in Q4), so blowouts under-count plays. |
| Original forecasts made before kickoff | 2026 only | `data/pregame-2026-history.json` | Original-vs-reconstructed comparison for 2026. Nothing before 2026 is an archived forecast. |
| Head-coach changes | Partial | Coaches per team per season; no names, no change dates | Not usable pregame: a mid-season count reveals the future |
| Coaching identity, scheme, game plans | No | — | Unknown for historical games |
| Personnel, depth charts, injuries | No | Portal counts only | Unknown |
| Venue location, time zone, elevation | No | CFBD `/venues` covers it, but the CFBD quota reserve (205 calls left, 300 reserve) blocks calls until the 2027-01-01 reset | Travel, time zones, altitude: **untestable now** |
| Surface, roof, stadium configuration | No | Same CFBD endpoint (current state only); historical changes need another source | Untestable now |
| Weather (forecast or observed) | No | CFBD weather is not in the authorized free tier. Some school box scores report observed weather. | Untestable at scale. Spot-checked in case studies only. |
| Attendance | Not yet matched | NCAA-origin schedule files (the existing sportsdataverse source) carry attendance 2013–2025. Team names need matching. | Crowd-size research, next |

### What this means

Statistical and unit-level reconstruction is well supported for 2016–2025. Schematic, personnel and coaching
reconstruction is **not** supported at scale. It is possible only in case studies, from public game accounts read
after the fact.

Travel, altitude, surface and weather cannot be studied until venue data is available. Missing context is recorded
as unknown, never assumed normal.

## 2. Large-scale context study (preregistered; 5,815 games)

### Design

- **Question for each factor:** after the pregame rating gap, which already includes a constant 3-point home term,
  does the factor move the margin? A residual near zero means the ratings and home term already capture it.
- **Periods:** model fit on 2016–2021. Verdicts on 2022–2025. 2026 is reported as replication.
- **Decision rule, fixed in advance:**
  1. Benjamini-Hochberg false-discovery control at 0.05.
  2. A practical effect of at least 1.5 points (0.3 points per day for the rest slope).

### Results

| Factor | 2022–25 holdout | 2016–21 | 2026 | Verdict |
|---|---|---|---|---|
| C1 bye edge: ≥ 12 days' rest vs ≤ 8 | +1.1 toward rested team (−1.1 to +3.0), n=356 | +0.9 | +3.0, n=69 | Inconclusive |
| C2 short week: ≤ 5 days vs ≥ 6 | n=1 | n=3 | n=1 | **Untestable.** Asymmetric short weeks almost never happen between FBS teams; midweek games put both teams on short rest. |
| C3 rest differential | +0.14 points per day (−0.17 to +0.36) | +0.13 | +0.37 | Inconclusive |
| C4 visitor on 2nd+ straight road game vs coming off a home game | +0.7 toward visitor (−0.9 to +1.8) | −0.5 | +0.9 | Inconclusive; the sign is not even stable |
| C5 previous game in the season's top 10% of plays | −1.3 toward the high-load team (−2.0 to −0.1), p=0.07 | −1.4 | +0.8, n=92 | Inconclusive. The most consistent historical direction, but it misses both thresholds and reverses in 2026. |

### Home environment (C6)

The home residual beyond the constant 3-point term is near zero in every season:

- Range −1.0 to +1.1.
- Every season's 95% interval includes zero.

What this shows:

1. **Raw home margins overstate home-field advantage.** Home teams outscore visitors by about 4–5 points a season
   (2.1 in 2020), but after team strength the home edge is about 3 points. The difference arises because home teams
   are stronger on average, most likely because stronger programs host more games against weaker opponents.
2. **The constant home term captures the average home edge.** This does not show that every venue is equal. With no
   venue, crowd or travel data, venue-specific effects are **untested**, not disproven.
3. **2020, the limited-crowd season, was 0.7 points lower** than other seasons, with an interval wide enough to
   include no difference. 2020 also differed in schedules, opt-outs and testing, so this is not a clean crowd
   experiment. It does not support large crowd effects, and it cannot rule out a 1–2 point effect.

### Against the research objectives

| Objective | Answer so far |
|---|---|
| 1. Does the factor matter? | No scheduling factor showed a detectable effect beyond ratings at this power. Byes and rest point weakly positive (about +1 point per bye edge, +0.1 per day). |
| 2. Who is most affected? | Not yet tested. The effects are too small to split reliably by team, personnel or scheme with this data. |
| 3. Magnitude | Any real effect is probably under 3 points for byes and under 0.4 points per rest day (upper interval bounds). |
| 4. Compounding | Not tested. Conditioning on combinations without a main effect invites false discovery. Deferred until travel data exists. |
| 5. Already captured by ratings and home term? | For the average home edge, yes. For scheduling factors, the residuals are small. |
| 6. Better forecasts? | The V8 challenger already tested rest as a feature group: removing it *improved* held-out Brier slightly. Nothing here justifies a forecast adjustment. |

These are **inconclusive results, not proof of no effect**. Travel, time zones, altitude, surface and weather
remain untested.

## 3. Reconstruction pilot: 40 randomly chosen 2025 games

### Protocol and integrity

**Selection:** a seeded random draw, `reconstruction-2025`.
- 10 games from each pregame favorite tier: 50–60%, 60–75%, 75–90%, 90%+.
- Weeks 6–14, FBS vs FBS.
- Chosen by rule, not by interest or outcome. Representative games, not unusual ones.

**Blind pregame phase:**
- Each assessment uses only games played strictly before kickoff.
- The margin field is removed on load.
- The model and its 80% range (±21.8) were fitted on 2016–2021, so no 2022–2025 calibration leaked in.
- Each assessment records: expected winner, probability, margin and range, final score, total, each team's
  pregame unit percentiles, the four largest unit interactions, expected tempo, each side's strongest path, rest,
  previous site and previous-game load, and explicit unknowns.

**Order is proven by git:**
- The pregame assessments were committed and pushed at `30175758` (2026-12-13T17:27:58Z), SHA-256
  `4285ece9d7f4875956d089129e4eea1186bffa8e6c5c4a0a2ec62cbd740a713b`.
- The reveal script verifies that hash before reading any outcome.

**Labels:** these are 2026 reconstructions, never archived 2025 forecasts.

**Hindsight risk:** the analyst (this AI system) may already know some 2025 results from training. The pregame
phase is fully mechanical, so that knowledge cannot reach it. The case studies below are explicitly
post-reveal analysis.

### Results

| Measure | Result |
|---|---|
| Winner correct | 31 of 40 (77.5%) against a mean stated favorite probability of 74.4%. *Corrected (see section 6, K2):* 40 games cannot establish calibration; this is only not in conflict with it. |
| Inside the 80% range | 34 of 40 (85%) |
| Mean absolute margin error | 10.9 points |
| Mean absolute error of total points | 14.2. Games averaged 3.0 points more than expected. |
| Tempo (plays per team) | 1.1 more than expected on average |
| Named unit interactions | In 84 of 160, the side holding the pregame advantage played nearer its own norm. **52.5%: essentially a coin flip.** |

**The interaction finding is the most important result.**
- Season-average unit edges, however large, barely predicted which side won that unit in the actual game.
- Single-game unit rates are noisy.
- The measure is crude: did the game land nearer the offense's norm or the defense's allowed norm?
- This agrees with the style study. Aggregate mismatches carry little information about a single game.

What actually decides the unit battle in a given game must come from below the aggregate: personnel, scheme and
game plan. That is precisely the knowledge we do not hold historically.

### Case studies

The case-study set was chosen by rule:
- all six games outside the 80% range (large misses);
- the three games whose error was closest to the median, as representative cases.

Each is classified under the Game Context directive:
- incomplete football understanding;
- overlooked pregame circumstance;
- unexpected in-game development;
- incorrect assumption;
- ordinary variability.

**1. South Florida at North Texas, week 7 — expected North Texas by 1.5; USF won 63–36 (error −28.5).**
- *Pregame read:* North Texas's run game (97th percentile) against a middling USF run defense. North Texas's pass
  defense (95th) against a weak USF dropback offense (28th).
- *What happened:*
  - USF's dropback success was 58% against a 95th-percentile pass defense, its rushing success 61%.
  - USF scored four touchdowns in about 3½ minutes in the third quarter
    ([American Athletic Conference](https://theamerican.org/news/2025/10/11/football-browns-5-tds-help-no-24-south-florida-to-63-36-win-at-north-texas.aspx)).
  - USF QB Byrum Brown accounted for five touchdowns, completing 22 of 28 passes.
  - North Texas's QB threw three interceptions. *Reported, not verified from an official source; the original citation was withdrawn (section 6, K1).*
- *Pregame circumstances found:* none. No quarterback injury was reported.
- *Classification:* **incomplete football understanding plus an in-game development.**
  - USF's season-to-date passing numbers (28th percentile) understated a quarterback who played at a different level
    here. The aggregate could not see it.
  - The turnover burst then compounded the miss.

**2. App State at James Madison, week 12 — expected JMU by 20.8; won 58–10 (+27.2).**
- *Pregame read:* JMU's defense was elite on every unit (90th–97th percentile); App State's offense was below
  average.
- *What happened:* App State's success rate was 12%, with 1 of 12 on third down.
- *Weather:* mild, sunny, 65°F with an 8 mph wind, per the school box score
  ([App State](https://appstatesports.com/boxscore.aspx?id=9485)). Weather is ruled out.
- *Classification:* **right direction, wrong magnitude: ordinary tail variability with a dominant unit
  edge.** The pregame read was right.
- *Data note:* App State's box shows only 24 non-garbage-time plays, so per-play rates rest on few plays.

**3. California at Stanford, week 13 — expected Cal by 3; Stanford won 31–10 (+24.0).**
- *What happened:* Cal lost three fumbles, after losing two in its previous ten games. Two were returned for
  Stanford touchdowns ([Cal official box score](https://calbears.com/boxscore.aspx?id=37417); citation replaced, section 6, K1).
  Cal also allowed five sacks.
- *Classification:* **unexpected in-game development (turnovers)**. Two defensive touchdowns account for about 14
  points of the 24-point error.
- *Context:* both teams were coming off a bye, so rest is neutral.

**4. Texas State at Southern Miss, week 12 — expected Texas State by 3.1; won 41–14 (−23.9).**
- *Pregame read:* the reconstruction favoured 4-6 Texas State over 7-3 Southern Miss. The rating gap disagreed with
  the records, and it was right about the winner.
- *What happened:* Texas State led 27–0 at half, with a 100-yard interception return
  ([Texas State official recap](https://txst.com/news/2025/11/15/football-game-recap-bobcats-dominate-at-southern-miss-41-14.aspx);
  [Southern Miss official release](https://southernmiss.com/news/2025/11/15/football-texas-state-ends-five-game-golden-eagle-win-streak-with-41-14-win);
  citation replaced, section 6, K1).
  Southern Miss lost three turnovers.
- *Classification:* **correct understanding of strength, plus a turnover-driven margin.** This is a useful case
  against reading won-lost records over efficiency.

**5. UTEP at Delaware, week 14 — expected Delaware by 6.2; won 61–31 (+23.8).**
- *Pregame read:* UTEP's dropback offense was the weakest in the sample (1st percentile).
- *What happened:* UTEP turned the ball over six times and took four sacks.
- *Classification:* **in-game development (six turnovers) amplifying a correctly identified weakness.** The
  pregame read pointed the right way, and the turnover count was not foreseeable.

**6. Rice at South Florida, week 14 — expected USF by 25.4; won 52–3 (+23.6).**
- *What happened:* Rice's offense was already weak pregame (10th–20th percentile), and it produced 0.30 points per
  drive.
- *Classification:* **ordinary tail variability in the expected direction.**

**Representative cases (errors near the median of 8.3 points)**

- **Arizona at Cincinnati:** expected Cincinnati by 3.8; Arizona won by 6.
  - The named interaction, Cincinnati's rushing (96th) against Arizona's run defense (22nd), was won by
    Cincinnati as expected: 46% rushing success.
  - Arizona's pass defense (95th) held Cincinnati's passing to 28% success. Cincinnati went 3 for 12 on third down.
  - The decisive unit was not the one named. **This is a limitation of naming interactions by size of aggregate
    gap.**
- **Florida State at Clemson:** expected Clemson by 4.1; won by 14. Florida State allowed six sacks and had 27%
  dropback success. Pregame data had no sign of a protection weakness that size. Classification: **incomplete
  understanding**; protection and personnel detail are not held.
- **Western Michigan at Massachusetts:** expected WMU by 11.3; won by 18. UMass went 0 for 3 in the red zone and
  allowed five sacks; its offense was bottom-percentile in every unit pregame. Classification: **correct
  understanding, ordinary variability.**

### Classification summary (9 case studies)

The six large misses split as follows:
- Turnover-driven in-game developments: Cal–Stanford, Texas State–Southern Miss, UTEP–Delaware.
- Direction right, tail magnitude: App State–JMU, Rice–USF.
- Genuine misreading of one team's ability: USF's passing at North Texas.

**No overlooked pregame circumstance was found in the cases checked.** Weather was checked in one game, and
availability was checked through public game accounts. Injury reports before kickoff are not held, so this is
"none found", not "none existed".

## 4. What this establishes, and what it does not

**Established on this evidence:**
- The reconstruction method works and is honest: blind, hashed, rule-selected, with commit order in git.
- Its probabilities were not in conflict with results in this sample (77.5% correct against 74.4% stated); 40 games cannot establish calibration (section 6, K2).
- The home edge beyond team strength averages about 3 points. Raw home margins overstate it.

**Inconclusive (not proof of no effect):**
- Byes, rest, road streaks and previous-game load. All are small at most at this power.
- Venue-specific home edges are untested.

**Limits recognised:**
- Naming interactions by aggregate gap picks the wrong decisive unit often: about half the time the advantaged side
  did not win that unit.
- Understanding *why* a unit wins requires personnel and scheme detail we do not hold historically.
- Case studies can add it only from public accounts after the fact.

**Not changed:** no forecast or methodology change is proposed.

## 5. Next steps (ordinary research, no new infrastructure)

1. **Venue data after 2027-01-01.** One CFBD `/venues` call, made within the reserve after the quota reset. It would
   provide coordinates, elevation, time zone, surface and roof. That enables travel distance, time zones crossed,
   local kickoff time relative to each team's home zone, and altitude.
   - It gives current venue state only; historical changes need dated sources.
   - Tests: preregistered, the same design as above.
2. **Attendance.** Match NCAA-origin attendance (2013–2025, an existing source) to games, to study crowd size against
   the home edge.
3. **More reconstruction batches** with new seeds and new seasons: 2024 next, never re-scoring these 40 games.
   - Also reconstruct 2026 games that have authentic archived forecasts, so original and reconstructed assessments
     can be compared directly.
4. **Weather.** Observed weather is printed in many school box scores, so spot checks are possible in case studies.
   A systematic weather source would need owner approval; the CFBD weather endpoint is not in the authorized free
   tier.

## 6. Corrections log (Priority 5 integrity review, 2026-12-13)

Corrections are added here; findings and negative results above are otherwise unchanged.

**K1. Source eligibility of case-study citations.**
- The library host register (`data/knowledge/public/discovery-sources.json`, `restricted_hosts` in
  `data/knowledge/library/filing-standards.json`) lists **www.cbssports.com as excluded**: its terms limit use to
  noncommercial personal use and bar republishing without consent. Citing it was an error; the same host is already
  quarantined in the library for this reason.
- **www.thescore.com and www.foxsports.com are not in the register**, so their terms are unreviewed and they carry
  no permitted use. Citing them was also an error.
- Action:
  - Texas State at Southern Miss: the CBS citation is replaced by the two schools' official releases.
  - Cal at Stanford: the Fox Sports/AP citation is replaced by Cal's official box score.
  - USF at North Texas: the theScore citation is withdrawn. No official page confirming the three interceptions was
    retrieved, so that detail is now labelled *reported, unverified*. The case classification does not depend on it.
- Remaining citations are official conference or school athletics pages (theamerican.org, appstatesports.com,
  calbears.com, txst.com, southernmiss.com). They are not yet in the host register either. They are cited as
  URL references with independently written facts, no text reproduced; their terms were not reviewed from this
  environment, because these hosts are not reachable here. They are flagged for Research Librarian review.
- None of these pages was fetched; facts come from public search-result summaries and are restated, not copied.

**K2. Calibration wording.**
- The original wording "consistent with calibration" overstated a 40-game result. 31 of 40 correct against 74.4%
  stated is only *not in conflict* with calibration: if the 40 stated probabilities were exactly right, 90% of
  outcomes would fall between 25 and 34 correct (100,000 simulations), so the test has almost no power. The stratified draw (10 per probability tier) also over-represents close games relative to the
  population, so the pilot's raw rates are not population rates (see the expanded study for weighted figures).

**K3. Inconclusive results.** Inconclusive context tests (byes, rest, road streaks, previous-game load) remain
inconclusive. They do not establish absence of an effect.

**K4. The pilot's interaction finding was a measurement artefact** (found by the expanded study, section 7).
- **Original statement (preserved above):** "52.5%: essentially a coin flip … aggregate mismatches carry little
  information about a single game."
- **Why it was wrong:** the measure asked whether a game's unit rate landed nearer the offense's norm or the
  defense's allowed norm.
  - When both norms are extreme, the game's rate regresses toward the league norm.
  - That pulls it past the midpoint whatever the football.
  - At census scale, both the original measure and a midpoint variant sit at or *below* 50%: 45–51%.
- **What a sound measure shows:** the advantaged side lands on its good side of the league norm 55–69% of the time
  in validation, rising with the size of the edge (section 7).
  - So aggregate unit edges *do* carry real information about who wins that unit.
  - They still add nothing to the margin beyond the rating gap.
- **The pilot's other conclusion stands.** Naming the decisive unit by largest gap often picks the wrong unit, and
  why a unit wins still needs personnel and scheme detail.

**K5. Pilot figures weighted to the population.** The pilot drew 10 games per probability tier. The 2025 weeks 6–14
population is spread 24.9% / 41.9% / 24.3% / 8.9% across those tiers. Weighted to it:

| Pilot measure | Raw | Population-weighted |
|---|---|---|
| Winner accuracy | 77.5% | 72.6% |
| Mean stated probability | 74.4% | 69.7% |
| Inside the 80% range | 85% | 85.0% |

These are still 40 games: descriptive only.

## 7. Expanded reconstruction: 3,114 games (development and validation)

**Protocol**
- A census, not a sample: every FBS-vs-FBS game in weeks 6–14 in which both teams had at least 3 prior FBS games.
  No sampling weights are needed.
- **Development:** 2017–2020, 1,672 games. These seasons are in-sample for the gap model.
- **Validation:** 2022–2024, 1,438 games, out of sample.
- 2021 is excluded because it lies inside the 2016–2021 fit window. The 40 pilot games are not re-scored.
- The blind assessments were hashed and pushed at `ed40fd28` (17:53Z). The analysis plan was committed at `ff13ca28`
  before its first run, and each season's hash is verified before outcomes are read.
- One measure (M3) was added after the first run. It is labelled post-hoc in the code and the results, together
  with the reason it was added.

**Forecast quality** (`research/v10/reconstruction/expanded/reveal-evaluation.json`)

| | Development 2017–2020 | Validation 2022–2024 |
|---|---|---|
| Winner accuracy (95% CI) | 73.0% (70.9–75.2) | 69.5% (67.2–71.9) |
| Mean stated probability | 71.8% | 70.1% |
| Brier | 0.176 | 0.192 |
| Inside the 80% range | 81.2% | 83.7% |
| Margin MAE / bias | 12.8 / +0.1 | 12.6 / −0.1 |
| Total-points MAE / bias | 14.2 / −0.4 | 13.1 / −0.1 |

**Calibration by stated probability, validation 2022–2024**

| Stated | Games | Observed (95% CI) |
|---|---|---|
| 55% | 400 | 51.5% (46.6–56.4) |
| 65% | 368 | 64.9% (60.1–69.8) |
| 75% | 305 | 76.1% (71.3–80.9) |
| 85% | 237 | 86.5% (82.1–90.8) |
| 94% | 126 | 92.9% (88.4–97.4) |

- Every validation bin contains its stated probability within the 95% interval.
- That is evidence of calibration for this reconstruction method over 2022–2024 weeks 6–14.
- It is not evidence for postseason games, early weeks, or the production incumbent.

**Interaction measures** (validation; advantaged side's share by |percentile edge|)

| Measure | Edge 20–39 | Edge 40–59 | Edge 60–100 |
|---|---|---|---|
| M0 original: nearer own norm | 48.4% | 50.9% | 49.7% |
| M1 midpoint | 46.7% | 45.1% | 45.4% |
| **M3 league norm (post-hoc)** | **55.3%** | **60.1%** | **68.7%** (n = 3,492) |

- **M2, additive expectation:** the offense norm plus the defense allowed norm minus the league norm.
  - It correlates with the game's unit rate at r = 0.32–0.55 for every unit except turnovers.
  - It matches or beats both offense-only and defense-only predictors in 6 of 8 units in validation; the exceptions
    are dropback success and run stuffs.
- **Turnovers per drive are nearly unpredictable from season rates:** r = 0.07 (validation) and 0.10 (development).
- **Unit edges add nothing to the margin beyond the rating gap:** the additive points-per-drive edge against the
  margin residual is r = −0.01 in validation.

**Postgame decomposition: why big misses happen**
- Actual-minus-expected unit differences were fitted on development and applied unchanged to validation.
- Together they explain **50% of the margin miss out of sample** (R² = 0.50).
- Single units, validation R²: dropback success 0.24, turnovers per drive 0.19, third downs 0.17, explosive plays
  0.16, rushing success 0.06, sacks 0.06.
- Games outside the 80% range had a turnover swing of 3 or more in **22% of cases, against 10% of other games**, in
  both samples. In 86–90% of those misses the turnover swing pointed the same way as the miss.
- These are box-score contributing events. They identify *what* went wrong, not *why*.

## 8. Combined game conditions (preregistered at `985ab94f`)

**Data acquired for this study (all zero-cost, permission checked)**
- **NOAA ISD-Lite hourly observations** for the 129 home-stadium proxy stations, 2016–2025, from AWS Open Data.
  - U.S. Government data, public domain. Raw files are not committed; only derived per-game values are.
- **The AWS ISD-Lite copy ends on 2025-08-27.** All 2025 weather is therefore unknown in this run, and the weather
  validation effectively covers 2022–2024.
  - NOAA's successor product, GHCNh (`noaa-ghcnh-pds`), holds complete 2025 data. It was used only for the case
    studies below.
- **Weather is also unknown** for 168 games outside 2025 because of gaps in the hourly reports. 144 of them are at
  the stations for Stanford, Army, Oklahoma, Maryland and FAU.
- **Attendance:** from the NCAA-origin archive already in the repository. 4,598 games have a usable ratio.
- **Locations:** `research/v10/context/venue-proxies.json`.
  - Home-stadium cities and time zones are analyst-compiled and unverified.
  - Coordinates and elevation are those of the nearest NOAA station. Travel is the distance between home cities,
    not verified actual travel.

**Results** (`combined-conditions-results.json`; 4,889 home-venue games; residual of the affected team in points)

| Hypothesis | Development 2016–21 | Validation 2022–25 (95% CI) | Smallest cell (val) | Verdict |
|---|---|---|---|---|
| H1 travel ≥ 1,500 km × rest ≤ 6 d | −2.5 | +0.2 (−8.3, 11.2) | 5 | inconclusive (underpowered) |
| H2a 2+ zones east × kickoff before 1 pm | +0.6 | −2.2 (−10.6, 7.0) | 26 | inconclusive (underpowered) |
| H2b 2+ zones west × night kickoff | −17.5 | +0.2 (−7.7, 8.1) | 15 | inconclusive (dev n = 2) |
| **H3a altitude (≥ 1,200 m venue, visitor < 600 m)** | **−3.1** | **−3.8 (−7.3, −0.3), p = 0.038** | 88 | inconclusive: fails BH |
| H3b altitude × fast visitor | +2.4 | −5.1 (−13.3, 3.1) | 29 | inconclusive |
| H4 adverse weather × pass-oriented team | +0.3 | +1.3 (−1.9, 5.1) | 90 | inconclusive |
| H5 surface × weather | — | — | — | untestable: surface not held |
| H6 bye × option opponent | +1.4 | +0.4 (−6.8, 8.5) | 19 | inconclusive (underpowered) |
| C7 crowd (top vs bottom third of own attendance) | −0.3 | −0.1 (−1.7, 1.5) | 692 | inconclusive (well powered, near zero) |

**Reading these honestly**
- **Altitude is the one condition that replicated in sign and size.**
  - Low-elevation visitors lost about 3–4 points beyond the rating gap at the 11 high-elevation venues, in both
    periods.
  - It does not survive the multiple-testing rule, so it is **not established**.
  - A post-hoc split (not preregistered) points the same way. At those venues:
    - visitors from below 600 m: −3.3 (n = 194);
    - acclimatized visitors from ≥ 1,200 m: +1.0 (n = 128);
    - low-elevation visitors elsewhere: +0.1 (n = 4,008).
  - **Next step:** confirm on games the study has not seen (2026 and later), stated in advance. No forecast change.
- **Travel × short rest, time zone × kickoff, and preparation × option** have cells of 5–29 games in validation.
  These are **unanswered, not negative**.
- **Crowd size relative to a program's norm** shows essentially no effect with large samples, within ±1.7 points.
  - This measures attendance variation, not noise, and is confounded by schedule and weather.

## 9. Postgame understanding: revised classification of the nine case studies

Each case is now graded by the strength of evidence, replacing the single first-pass label.

| Grade | Meaning |
|---|---|
| **Documented cause** | Sourced, specific, and sufficient to account for most of the miss |
| **Contributing events** | Box-score or sourced events that account for part of it |
| **Plausible explanation** | Consistent with the evidence, but not shown |
| **Unresolved** | What remains |

**Observed game-window weather** (NOAA GHCNh; kickoff to kickoff + 3 h):
- App State at JMU: 16–19 °C, wind 4.4 m/s.
- Cal at Stanford: 12–16 °C, wind 1.1 m/s; precipitation not reported by that station.
- Texas State at Southern Miss: 17–24 °C, calm, no precipitation.
- UTEP at Delaware: 5–6 °C, wind 4.0 m/s, dry.
- Rice at USF: 20–22 °C, light wind, dry.
- Arizona at Cincinnati: 19–21 °C, wind 7.2 m/s, gusts to 12.4.
- FSU at Clemson: 14–17 °C, calm, dry.
- WMU at UMass: 23–26 °C, wind 3.7 m/s.
- USF at North Texas: **no station reports in the window: unknown.**

Weather is not implicated in any case.

**Other context:**
- Rest was normal or equal in every case.
- Two cases involved a 2-hour eastward trip: UTEP at Delaware, at 1 pm local (just outside the preregistered "before 1 pm" window), and Arizona at Cincinnati, at noon
  local. Both visitors under-performed, which matches the direction of H2a. H2a itself is untested at the required
  power, so this is **plausible, not shown**.
- Attendance at North Texas was 1.6× its season norm, and at Stanford's Big Game 1.6×. Crowd effects are not
  supported generally (C7).

| Case | Documented cause | Contributing events | Plausible explanation | Unresolved |
|---|---|---|---|---|
| USF at North Texas (−28.5) | — | Three North Texas interceptions (reported, not officially verified); a 4-TD third-quarter burst | USF's quarterback outplayed his season-to-date passing | Why the passing level changed: personnel and scheme detail not held |
| App State at JMU (+27.2) | — | 12% success rate; 1 of 12 on third down | A dominant JMU defense against a weak offense, in the expected direction | Whether App State had availability problems: no injury data |
| Cal at Stanford (+24.0) | Three Cal lost fumbles, two returned for touchdowns (official box score) | 5 sacks allowed; 13 penalties | — | Why Cal fumbled three times after two in ten games: not explained by any source held |
| Texas State at Southern Miss (−23.9) | — | 100-yard interception return; 3 Southern Miss turnovers | The efficiency rating was right and records misled | — |
| UTEP at Delaware (+23.8) | — | Six UTEP turnovers; 4 sacks | A weak dropback offense (1st percentile), plus an early eastward kickoff (untested) | Why six turnovers: personnel not held |
| Rice at USF (+23.6) | — | 0.30 points per drive | Tail of a correctly expected mismatch | — |
| Arizona at Cincinnati (−9.8) | — | 28% Cincinnati passing success; 3 of 12 third downs | Arizona's pass defense, the unit not named; a noon kickoff for a west-coast visitor that won anyway | — |
| FSU at Clemson (+9.9) | — | 6 sacks allowed; 27% dropback success | A protection weakness absent from FSU's season-to-date data | Cause of the protection failure: personnel, injuries or scheme, none held |
| WMU at UMass (−6.7) | — | 0 of 3 in the red zone; 5 sacks allowed | Ordinary variability with a correct read | — |

**Status:** one documented cause (Cal's fumbles). None of the misses can be put down to a pregame circumstance on
the evidence held. Three remain partly unresolved, because availability, protection personnel and scheme detail are
not held for 2025.

## 10. Source acquisition (Priority 1): what is available, permitted and blocked

| Need | Source checked | Status |
|---|---|---|
| Stadium coordinates and elevation | NOAA ISD station history on AWS (public domain) | **Acquired** as city-level proxies |
| | AWS terrain tiles (`elevation-tiles-prod`) | Reachable, but redundant until stadium coordinates are held |
| | USGS EPQS, Wikidata, Wikipedia | Not reachable from this environment |
| | CFBD `/venues` | One call after the 2027-01-01 reset, within the reserve (no call made now) |
| Historical weather observations | NOAA ISD-Lite (AWS) | **Acquired** 2016 to Aug 2025 |
| | NOAA GHCNh (AWS) | Complete 2025, used for case studies; available for a full refresh |
| | NCEI direct | Blocked (not on the allowlist) |
| Archived weather forecasts | None found that is zero-cost and reachable | **Unknown**: forecasts are not held, only observations |
| Time zones and travel distances | Derived from the compiled home cities and NOAA coordinates | **Acquired**, unverified, flagged for reconciliation |
| Attendance | NCAA-origin archive already in the repository | **Acquired**: 7,867 of 8,017 home games matched |
| Indoor/outdoor | Compiled closed-roof list (Syracuse, UTSA, UNLV from 2020) | Acquired, unverified |
| Surface (historical) | No permitted source found | **Unknown**; H5 untestable |
| Coaching histories | CFBD `/coaches` (quota-blocked until January); official sites not reachable | Unknown |
| Personnel and availability | Restricted or person-level | **Not acquired**, by rule |
| cfbfastR-data team and venue files | A CC-BY repository, but its content is ESPN- and CFBD-derived | **Not used**: ESPN-origin data is excluded, and mirroring CFBD would sidestep the quota |
