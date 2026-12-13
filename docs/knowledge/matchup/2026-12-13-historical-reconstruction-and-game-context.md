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
