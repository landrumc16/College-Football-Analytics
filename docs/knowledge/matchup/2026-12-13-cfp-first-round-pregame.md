# 2026 CFP: the twelve teams and the first round, pregame record (2026-12-13)

This is the pregame archive for the 2026 College Football Playoff first round. The git commit timestamp is the
record that it was written before the first kickoff (Indiana at BYU, 2026-12-19 01:00 UTC).

- **Not to be edited after kickoff.** Post-game evaluations go in a separate file that quotes this one.
- **Forecasts unchanged.** The forecasts are the incumbent model's (`web/public/postseason-2026.json`,
  `workbook_2026_baseline`, ratings from 2026-12-13). Nothing here changes them.

## How to read the evidence

| Tag | Meaning |
|---|---|
| **[D]** | Our data. Ranks are opponent-adjusted 2026 unit ranks from `web/public/v8-team-stats.json` (1 = best of 138 FBS; garbage time excluded). Splits are raw per-game boxes from `research/v8/team-games/2026.json.gz`; raw splits are not opponent-adjusted, and the samples are small. |
| **[P]** | A public report, linked. Search summaries only: page fetches to these sites are refused by this environment's network allowlist. Treat [P] as reported, not verified. Where 2025 and 2026 reports conflicted, the item is marked or left out. |
| **[I]** | Our football inference from [D] and [P]. Not evidence by itself. |
| **[U]** | Unknown. Not guessed. |

### Statistical mismatch versus football interaction

The style study (`2026-12-13-style-and-cfp-first-round.md`) asked one question: do *season-aggregate unit
mismatches* add to the margin beyond overall strength? In this data, at this sample size, we could not detect that
they do.

That is a statement about aggregates. It does not say that schemes, personnel and in-game adjustments don't decide
games. They obviously do, and they are what the ratings are made of. It says only that a single season-average
number like "rush success 4th vs 82nd" is too coarse to add a forecastable edge on top of the ratings.

The analysis below uses unit data to describe *how* each game is likely played. It treats the specific football
interactions (protection plans, coverage choices, quarterback run use, play-calling after halftime) as real. Where
we lack the information to assess them, they are listed as unknowns.

### Uncertainty

The 80% ranges below are validated, not assumed (`research/v10/matchup/margin-coverage-results.json`).

| Check | Games | Share within ±20 points | 80% half-width |
|---|---|---|---|
| Rating-gap model, 2022–2026 | 2,717 | 79.8% (78.3–81.3) | 20.0 |
| Incumbent's authentic 2026 pregame forecasts | 269 | 81.4% (76.8–86.1) | 19.0 |
| **Bowl and playoff games, gap model** | 176 | **75.6% (69.2–81.9)** | **21.2** |

By season, the share stayed between 77.7% and 81.0%. By favorite tier, it stayed between 78.4% and 86.5%.

Postseason games are wider. These are postseason games, so **the 80% range used here is ±21 points**. The
postseason sample mixes bowls (opt-outs, motivation) with playoff games, and a playoff-only sample is too small to
estimate on its own.

## Part 1. The twelve teams

Each profile follows the same order:

1. **Systems:** how the team plays.
2. **Personnel:** who plays.
3. **Coaching:** tendencies.
4. **Attack:** preferred way to move the ball.
5. **Vulnerabilities.**
6. **Situational:** third down, red zone, late in close games.
7. **Adjustment evidence.**
8. **Unknowns.**

Ranks cite [D] unless marked.

### Texas Tech (11-2, No. 10 seed)

1. **Systems.**
   - **Offense:** "tempo-based, balanced" under OC Mack Leftwich, who replaced Zach Kittley
     (reported by Fox Sports and in head coach Joey McGuire's comments; exact URLs from the earlier search were not retained) [P].
     The data agrees: pace rank 35, run share 54% (rank 38), shortest drives in the field (128 s per drive) [D].
   - **Defense:** DC Shiel Wood. Coordinators are reported extended through 2028 (SI; URL not retained). Public praise for Wood's defense: [roundtable.io](https://roundtable.io/RTTTECH/news/texas-tech-s-shiel-wood-is-building-a-defensive-death-star-and-the-nation-finally-noticed) [P].
     Run-first stopping (rushing success allowed rank 4) with a real pass rush (sack rate rank 24) [D].
2. **Personnel.**
   - QB Tommy (Thomas) Castellanos, a Florida State transfer, took over from Will Hammond for the Oct. 31 Arizona
     game: 19 carries for 117 yards in a 328-yard team rushing night
     ([Deadspin](https://deadspin.com/no-13-texas-tech-rushes-for-328-yards-in-win-over-no-22-arizona/)) [P].
   - RB J'Koby Williams had 175 yards in that game [P].
   - In the Big 12 title game, LB John Curry returned an interception for a touchdown, and the defense recorded seven
     sacks ([Fox 4](https://fox4news.com/sports/texas-tech-falls-utah-final-big-12-championship-game)) [P; seven sacks also in D].
3. **Coaching.** Leftwich runs a two-back run game. In 2025 he called two backs "No. 1 backs" ([SI](https://www.si.com/college/texas-tech/football/how-the-red-raiders-running-game-went-from-preseason-concern-to-critical-strength)) [P].
4. **Attack: the quarterback change reshaped the offense** [D, raw].

   | Weeks (FBS games) | EPA/play | Success | Yards per dropback | Explosive rate | Run share | Turnovers per drive |
   |---|---|---|---|---|---|---|
   | 1–8, Hammond (6) | 0.147 | 45.9% | 6.3 | 13.5% | 51% | 0.12 |
   | 9–14, Castellanos (6) | 0.223 | 39.1% | 9.0 | 16.5% | 58% | 0.06 |

   [I] The new offense is more boom-or-bust: fewer successful plays, but bigger ones, especially through the air
   (yards per dropback 6.3 → 9.0), and it turns the ball over half as often. Season-long ranks blend both
   offenses, so the late-season version is the better guide. Its samples are six games and not opponent-adjusted.
5. **Vulnerabilities.**
   - Offensive consistency: success rate rank 52, third down 67, red zone TD 65, run stuffs 87 [D].
   - Close-game fourth-quarter offense: rank 133 [D]. In the title game it went 0 for 6 [D].
   - Explosive passes allowed when the rush does not get home [I]. Utah threw for 378 yards on 46 dropbacks with
     9 explosive passes in the title game despite taking 7 sacks [D].
6. **Situational.** Defense ranks 4th in close-game fourth-quarter success allowed and 29th on third down. The
   offense ranks 133 in late close-game success [D].
7. **Adjustment evidence.** Utah trailed 33–14 late in the third quarter and scored the last 20 points
   ([Deseret News](https://www.deseret.com/sports/2026/12/04/3-takeaways-from-utahs-dramatic-comeback-victory-to-take-the-big-12-crown-over-texas-tech)) [P].
   Tech's offense did not score again, and Tech's defense was not able to stop the comeback. Why Tech lost the lead
   (Utah's adjustment, Tech's play-calling with a lead, or fatigue) is **[U]**. We hold no play-by-quarter
   breakdown of that game.
8. **Unknowns.**
   - Injuries and availability for the playoff [U].
   - Castellanos's 2026 season totals [U].
   - Who calls defense on third and long: blitz versus four-man rush tendencies [U].

### Miami (11-2, No. 7 seed, host)

1. **Systems.**
   - **Offense:** OC Shannon Dawson; quarterback Darian Mensah, a Duke transfer ([SI](https://www.si.com/college/miami/football/five-reasons-believe-miami-football-can-exceed-expectations-this-season)) [P].
     Pass-leaning: run share 46%, rank 104 of 138 [D].
   - **Defense:** DC Corey Hetherman. A 2025 report credited him with the turnaround ([SI](https://www.si.com/college/miami/football/miami-defensive-pieces-were-already-place-just-took-a-new-coach-to-lead)) [P].
     Whether that 2025 identity carried into 2026 is a separate question; the 2026 data below answers it partly.
2. **Personnel.**
   - WR Malachi Toney returned from a four-game absence in the ACC title game with an ACC-record 16 catches for
     152 yards ([ABC/AP](https://abcnews.com/Sports/wireStory/gio-lopez-7-wake-forest-battle-back-beat-138693797)) [P].
   - RB Mark Fletcher Jr. ran for 64 yards and two scores in that game [P].
3. **Coaching.** Head coach Mario Cristobal. Tied 31–31 with six minutes left in the ACC title game, he passed up
   a 35-yard field goal for a fake on fourth-and-5. It failed, and Wake Forest kicked the winning field goal [P].
   One data point on aggressive game management, not a tendency.
4. **Attack.** The best offense in FBS by EPA per play (1) and points per drive (1). Passing success rank 2,
   explosive passes 6, third down 3, sacks allowed 25 [D].

   **With and without Toney** [D, raw]. The absence weeks are inferred as weeks 10–13 from the report of a
   four-game absence before the ACC title game.

   | Games | Dropback success | Yards per dropback | Points per drive | Turnovers per drive |
   |---|---|---|---|---|
   | With Toney (8 FBS games) | 56.5% | 8.6 | 3.91 | 0.035 |
   | Without (Notre Dame, Duke, Virginia Tech, Boston College) | 50.3% | 8.3 | 3.09 | 0.116 |

   [I] Miami was still good without him but measurably better with him. He is available again, so the
   full-strength offense is the relevant one. Still unknown [U]: whether he is fully healthy.
5. **Vulnerabilities.** The defense, not the run defense:
   - EPA allowed rank 52, passing success allowed 82, third down 91, red zone 82 [D].
   - Against the run it is strong: rushing success allowed 10, explosive runs allowed 9 [D].
   - Wake Forest erased an 11-point first-half lead in the ACC title game [P].
6. **Situational.** Offense ranks 3rd on third down and 13th in red-zone TD rate. Defense ranks 91st and 82nd [D].
7. **Adjustment evidence.** Two of Miami's three biggest tests ended in defeat after competitive games: at Notre
   Dame 24–31 (zero sacks made) and the ACC title game 31–34 [D].
8. **Unknowns.**
   - Defensive coverage structure and pressure rate [U].
   - Mensah's time to throw [U]. It matters directly against Texas Tech's pass rush.
   - Injuries [U].

### Indiana (11-2, No. 9 seed; defending national champion)

1. **Systems.**
   - **Offense:** slow (pace rank 126), run-leaning (54%), built on avoiding mistakes. Turnovers per drive rank 1 [D].
   - **Defense:** elite situational defense: third down 5, red zone 5, points per drive 4 [D].
2. **Personnel.** Single-source reports, unverified:
   - QB Josh Hoover threw two touchdowns in the Big Ten title game.
   - RBs Lee Beebe Jr. (88 yards) and Turbo Richard (93 yards).
   - WR Charlie Becker set a school receiving record.
   - Source: [Bleacher Report via search](https://bleacherreport.com/articles/25541881-indiana-earns-cfp-spot-ucla-win-box-score-player-stats-highlights-big-ten-championship).
   - Treat the quarterback's identity as **unverified** until a second source confirms it.
3. **Coaching.** Curt Cignetti. Indiana beat UCLA 31–21 for a second straight Big Ten title, including a
   strip-sack touchdown and a late interception
   ([Times Free Press](https://www.timesfreepress.com/news/2026/dec/05/indiana-wins-big-ten-again-keeps-national-title-repeat-bid-alive/)) [P].
4. **Attack.** Explosive passing (rank 13) off a run game that is inefficient on average (rushing success 105) [D].
   In the title game Indiana ran on 75% of snaps; Cignetti: "we finally got the run game going" [P, D].
5. **Vulnerabilities.**
   - Sustaining drives: third down 103, red zone TD 95 [D].
   - Defensive success rate is labelled *declining* over the last four games [D].
6. **Situational.** Two losses, both one-score: Ohio State 15–19 and at Washington 24–27 [D].
7. **Adjustment evidence** [U]. Not assessable from our data.
8. **Unknowns** [U].
   - The starting quarterback's season profile.
   - Indiana's playoff health.

### BYU (10-2, No. 8 seed, host)

1. **Systems.** Run-leaning and balanced (53% run, rank 46); average pace [D].
2. **Personnel.**
   - QB Bear Bachmeier was the preseason starter. 2025: 12-2 as a true freshman
     ([KSL](https://www.ksl.com/article/51457838/can-bear-bachmeier-take-next-step-lead-byu-football-to-next-level-as-sophomore)) [P].
   - Conflicting preseason reports mention a quarterback competition, so who started all of 2026 is **[U]**.
   - RB LJ Martin, 2025 Big 12 Offensive Player of the Year
     ([Deseret News](https://deseret.com/sports/2026/08/05/byu-football-roster-camp-opens-training-sitake-bachmeier-new-qb-bear-martin)) [P].
3. **Coaching.** Kalani Sitake.
4. **Attack.** Efficient rushing (rushing success 22), good protection (sacks allowed 15), third down 13 [D].
5. **Vulnerabilities.**
   - Turnovers: 102nd in turnovers per drive [D]. Four giveaways in the 20–28 loss at Utah [D].
   - Third-down defense: rank 85 [D].
6. **Situational.** Explosive passes allowed rank 2. BYU makes opponents earn every yard [D].
7. **Adjustment evidence** [U].
8. **Unknowns** [U]. Quarterback status and health.

### Tennessee (10-2, No. 6 seed per most reports, host)

1. **Systems.**
   - **Offense:** Josh Heupel's tempo run game. Pace rank 16, run share 61.5% (8th-most run-heavy in FBS) [D].
     SI reports 57% of yards come on the ground ([SI](https://www.si.com/betting/iowa-vs-tennessee-prediction-odds-and-key-players-for-college-football-playoff-first-round-2026)) [P].
   - OC Joey Halzle ([Wikipedia](https://en.wikipedia.org/wiki/2026_Tennessee_Volunteers_football_team)) [P].
   - **Defense:** EPA allowed rank 1, sacks 2, points per drive 2, labelled *improving* over the last four games [D].
     Covers attributes the defense to Jim Knowles; that is single-source, so treat it as unverified [P].
2. **Personnel.** QB George MacIntyre and RB DeSean Bishop are named in previews [P]. Seasons [U].
3. **Coaching.** Heupel, sixth season; third 10-win regular season [P].
4. **Attack.** The run: rushing success 18 [D]. The passing game is the weak link:
   - Passing success 70, explosive passes 118, third down 98, red zone 70 [D].
5. **Vulnerabilities.**
   - Protection: eight sacks allowed in the 17–20 loss to Texas [D].
   - Inability to create explosive passes [D].
6. **Situational.** One-score record 1–2 [D].
7. **Adjustment evidence** [U].
8. **Unknowns** [U]. MacIntyre's health and passing splits.

### Iowa (10-2, No. 11 seed; first CFP appearance)

1. **Systems.**
   - Kirk Ferentz, 28th season; DC Phil Parker, 15th season; OC Tim Lester ([SI](https://www.si.com/college/iowa/football/iowa-football-2026-coaching-staff)) [P].
   - Slow (pace 114). Defense-first: explosive plays allowed 4, explosive runs allowed 1, points per drive 6,
     third down 8 [D].
2. **Personnel.** The quarterback who replaced Mark Gronowski is **[U]** in the sources we could read.
3. **Coaching.** Field position, special teams and avoiding mistakes [I, consistent with D: pace and explosives].
4. **Attack.**
   - Efficient short passing: passing success 24 [D].
   - Rarely explosive: explosive passes 111 [D].
   - Avoids negative runs: run stuffs allowed rank 14 [D].
5. **Vulnerabilities.**
   - Pass defense is the softest unit: passing success allowed 42 [D].
   - Offense cannot catch up from behind [I]. Iowa's losses were 14–31 to Ohio State and 10–13 at Minnesota with four
     turnovers [D].
6. **Situational.** Red-zone TD offense 76 [D].
7. **Adjustment evidence** [U].
8. **Unknowns** [U]. The quarterback, and the injury report.

### Texas (10-3, No. 5 seed, host)

1. **Systems.**
   - Steve Sarkisian.
   - **Offense:** average: EPA 71, passing success 60. The line is the problem: run stuffs 108, sacks allowed 107 [D].
   - **Defense:** best in the field. Success rate allowed 1, points per drive 1, red zone 1, third down 2, rushing
     success 2, passing success 3 [D].
2. **Personnel.** QB Arch Manning. Georgia pressured him a career-high 11 times and sacked him three times before
   halftime in the 17–34 SEC title loss. Texas ran for 95 yards
   ([AJC](https://www.ajc.com/news/2026/12/arch-manning-battered-by-georgias-defense-in-first-half-of-sec-title-game/)) [P].
3. **Coaching.** Manning: "Today, we beat ourselves a lot" [P].
4. **Attack.** Balanced but not explosive (explosive passes 73) [D].
5. **Vulnerabilities.** Protection [D, P].
6. **Situational.** Defense allows the fewest red-zone touchdowns in FBS [D].
7. **Adjustment evidence** [U].
8. **Unknowns** [U]. Manning's health after the Georgia game. He dismissed injury concerns, per
   [ClutchPoints](https://clutchpoints.com/ncaa-football/texas-football-news-arch-manning-blows-off-injury-concerns-getting-beaten-pulp-georgia) [P].

### Boise State (11-2, No. 12 seed; Mountain West champion)

1. **Systems.**
   - Spencer Danielson.
   - **Offense:** third-fastest pace in FBS, run share 56% [D].
   - **Defense:** weak: EPA 75, explosive passes allowed 112 [D].
2. **Personnel.** QB Maddux Madsen, who started in Boise's previous CFP run ([SI](https://www.si.com/betting/boise-state-vs-texas-prediction-odds-and-key-players-for-college-football-playoff-first-round)) [P].
   A 1,500-yard rusher is reported, but the name is **[U]** in readable sources.
3. **Coaching** [U] beyond tempo.
4. **Attack.** Efficient offense: EPA 6, sacks allowed 6, third down 11 [D]. Labelled *declining* over the last
   four games [D].
5. **Vulnerabilities.**
   - Pass defense [D].
   - Schedule: only one power-conference game, a 27–34 loss at Oregon [D]. That makes every Boise rank less
     certain than the others.
6. **Situational.** Lost 20–22 to San Diego State, then beat the Aztecs 28–17 in the title game [D].
7. **Adjustment evidence.** The title-game rematch reversal is one data point [D].
8. **Unknowns** [U]. The rusher's name, and the defense's personnel.

### First-round byes

**Georgia (12-1, No. 1)**
- [D] Offense: EPA 5, success 2, third down 2. Defense: EPA 2, points per drive 5. Slowest pace of the twelve
  (136th).
- [D] Its defense rarely creates run stuffs (89) or red-zone stops (91).
- [P] Beat Texas 34–17 for the SEC title.
- [U] Quarterback identity not confirmed in sources we read.

**Utah (13-0, No. 2)**
- [D] Most explosive offense in FBS (1), including explosive runs (1). Offense allows stuffs (97) and sacks (99).
- [D] Defense: passing success allowed 2, but sack rate 92.
- [P] QB Devon Dampier threw the winning touchdown with two seconds left against Texas Tech.

**Notre Dame (11-1, No. 3)**
- [D] Offense EPA 2; best pass protection in FBS (1). Defense EPA 4 with takeaways rank 3.
- [P] QB CJ Carr.

**Wake Forest (12-1, No. 4)**
- [D] Offense EPA 3. Defense allows the fewest explosive plays in FBS (1).
- [P] QB Gio Lopez was ACC title MVP: 206 yards passing and 82 rushing.
- [P] First ACC title in 20 years.

## Part 2. The first round

Each game answers the same eight questions:

1. How each offense attacks.
2. How each defense responds.
3. The interactions that matter most.
4. Expected progression.
5. Likely adjustments.
6. Each side's path to victory.
7. The supporting evidence.
8. Where uncertainty remains.

The expected margin is the incumbent's. The 80% range is the validated postseason ±21 points.

### Texas Tech at Miami: Miami 70.7%, by 6.9 (80% range: Tech by 14 to Miami by 28)

Saturday, Dec. 19, 7:30 p.m. ET (00:30 UTC Dec. 20), Miami. The winner plays Utah. The public line was about
Miami −6.5 (BetMGM, per search), effectively equal to our forecast.

**1. How each offense attacks.**
- *Miami* passes on early downs with an efficient, explosive passing game (dropback success 56.5% with Toney).
  Its run game is a complement: rushing success 36th, stuffs avoided 10th.
- *Texas Tech*, since the quarterback change, uses Castellanos's legs and a two-back run game: run share 58%,
  explosive runs rank 8. It takes deep shots off that (9.0 yards per dropback). It plays fast (pace 35) with short
  drives.

**2. How each defense responds.**
- *Tech* wins first by stopping the run (rushing success allowed 4), which suits Miami poorly only if Miami insists
  on running. Its real test is the pass: passing success allowed 46.
- Tech's pass rush has been strong late: sack rate 9.3% in weeks 9–14, 7 sacks against Utah.
- *Miami's* defense stops the run (rushing success allowed 10, explosive runs allowed 9). It struggles on third
  down (91) and in the red zone (82).

**3. Interactions that matter most** [I, ordered by our judgment].
1. **Tech's pass rush against Miami's protection and Mensah's release.** Miami allows few sacks (25th; 3–4% of
   dropbacks). Tech got home 7 times against Utah but still gave up 9 explosive passes.
   - Whether Tech can pressure Mensah without blitzing into coverage busts is the central schematic question.
   - We cannot measure it: release time and blitz rate are [U].
2. **Toney against Tech's secondary.** Miami's passing efficiency drops about 6 points of success rate without
   him [D].
   - Tech's secondary is middling: passing success allowed 46, explosive passes allowed 29.
   - Which Tech defender, if any, can match Toney is [U].
3. **Castellanos's running against Miami's run defense.** Miami is elite against *designed* runs. A quarterback
   scramble or option keep adds a runner the defense has to account for. Whether Miami's run defense holds against
   a quarterback-run offense is untested in our data: we cannot separate quarterback runs [U].
4. **Third down: Miami's offense (3) against Tech's defense (29); Tech's offense (67) against Miami's defense (91).**
   Both defenses are worse on third down than on first and second. The game may turn on which offense gets there
   more often in manageable distance.
5. **Late-game execution.** Tech's offense ranks 133 in close fourth-quarter success, and it lost a 19-point lead.
   Miami lost an 11-point lead in its title game. Both teams have a recent record of not closing [D, P].
   - R5 found that close-game performance largely regresses. Treat it as a question to watch, not a prediction.

**4. Expected progression** [I].
- Miami moves the ball through the air early. Tech's run defense makes Miami one-dimensional, which Miami prefers
  anyway.
- Tech's offense alternates explosive plays with stalled drives, because its success rate fell after the
  quarterback change.
- The expected shape is a game Miami leads by about one score through the middle, with Tech's chances resting on
  explosive plays and sacks producing short fields or stalled Miami drives.

**5. Likely adjustments** [I].
- If Tech's four-man rush is not getting home, expect more pressure looks, which opens the shots Utah hit.
- If Miami's offense stalls on third down, expect more quick game to Toney.
- If Tech leads late, its fourth-quarter offense is the documented weakness.
- Watch whether Leftwich keeps the tempo and keeps calling explosive shots, or shortens the game.

**6. Paths to victory.**
- *Miami:* sustained passing success with Toney; avoid Tech sacks on third down; hold Tech to field goals (Tech's
  red-zone TD offense ranks 65).
- *Texas Tech:*
  - 3+ sacks or turnovers creating short fields;
  - Castellanos's runs and deep shots producing points without long drives;
  - a lead protected better than in the Utah game;
  - not needing to win a long fourth-quarter drive.

**7. Supporting evidence.** All ranks and splits above are [D]. Public facts are [P] with links in Part 1.

**8. Remaining uncertainty.**
- Injuries.
- Mensah's release time and Miami's protection scheme.
- Tech's blitz rate.
- How Miami's run defense handles a running quarterback.
- Whether the Big 12 title collapse reflects a repeatable fourth-quarter problem or a single game.
- ±21 points is a wide range. Texas Tech wins this game in about 3 of 10 trials by our forecast.

### Indiana at BYU: BYU 51.6%, by 0.5 (80% range: about ±21)

Friday, Dec. 18, 8 p.m. ET (01:00 UTC Dec. 19), Provo. The winner plays Georgia. Public lines split, from BYU −2.5
to Indiana −1, with a total of 43.5 [P].

1. **Offenses.**
   - Indiana runs to set up explosive passes (13), protects the ball (1), stalls on third down (103).
   - BYU runs efficiently (22), protects the passer (15), converts third downs (13), turns it over (102).
2. **Defenses.**
   - Indiana's is elite in situations: third down 5, red zone 5.
   - BYU's allows almost no explosive passes (2) but is weak on third down (85).
3. **Interactions that matter most.**
   - **Indiana's explosive passing against BYU's explosive prevention.** Indiana's main way to score quickly meets
     the defense best built to deny it.
   - **BYU's turnovers against Indiana's takeaways.** Indiana's defense created a strip-sack touchdown and a late
     interception in its title game [P].
   - **Both offenses on third down.** Indiana's offense ranks 103 and BYU's defense 85: the side that wins this
     matchup sustains drives.
4. **Expected progression** [I]. A low-possession, field-position game (Indiana's pace ranks 126). One turnover,
   or one explosive play allowed by BYU, likely decides it.
5. **Likely adjustments** [I].
   - If Indiana cannot get explosive passes, it leans further on the run, as in the UCLA game (75% run).
   - If BYU's ball security fails early, it has to play from behind against a top-five situational defense.
6. **Paths to victory.**
   - *BYU:* no turnovers, efficient early downs, keep Indiana in third-and-long.
   - *Indiana:* +1 or better in turnovers, one or two explosive passes, red-zone stops.
7. **Evidence.** [D] ranks; [P] title-game facts.
8. **Uncertainty.**
   - Both quarterbacks' identities and seasons are only partly verified.
   - Turnovers decide toss-ups and largely cannot be forecast (R5).
   - This is a genuine coin flip.

### Iowa at Tennessee: Tennessee 72.2%, by 7.5 (80% range: about ±21)

Saturday, Dec. 19, noon ET, Knoxville. The winner plays Notre Dame. Public line Tennessee −3.5 to −4.5, total
36.5, the lowest of the round [P]. Our margin is about three points more pro-Tennessee than the market [D vs P].

1. **Offenses.**
   - Tennessee: tempo run game (pace 16, run share 61.5%, rushing success 18). The passing game is weak (passing
     success 70, explosive passes 118).
   - Iowa: slow (114), short passing (passing success 24), no explosives (111).
2. **Defenses.**
   - Tennessee's is the best by EPA (1), with a pass rush (2) and improving form.
   - Iowa's prevents explosive runs better than anyone (1) and is strong on third down (8). Its pass defense is
     weaker (42).
3. **Interactions that matter most.**
   - **Tennessee's tempo run game against Iowa's explosive-run prevention.** Tennessee runs efficiently but must
     sustain drives if Iowa removes the big runs.
   - **Tennessee's pass rush (2) against Iowa's protection (30).** Iowa's offense depends on staying on schedule.
   - **Tennessee's passing (70) against Iowa's softest unit (42).** If Tennessee can throw on early downs, it gets
     the advantage the market may be underrating [I].
4. **Expected progression** [I]. Few points and long drives (Iowa) against fast drives (Tennessee). Field position
   and red-zone trips matter more than usual; both red-zone offenses are weak (70 and 76).
5. **Likely adjustments** [I].
   - If Iowa stops the run, Tennessee must pass.
   - If Tennessee leads, Iowa's lack of explosives makes a comeback unlikely.
6. **Paths to victory.**
   - *Tennessee:* early lead, sacks, enough passing to keep Iowa's defense honest.
   - *Iowa:* turnovers, special teams and field position, a low-scoring game decided late.
7. **Evidence.** [D] ranks and splits; [P] line and coaching facts.
8. **Uncertainty.** Iowa's quarterback (identity [U]); MacIntyre's passing; Tennessee's defensive coordinator
   (single source).

### Boise State at Texas: Texas 93.2%, by 20.5 (80% range: about ±21)

Saturday, Dec. 19, 3:30 p.m. ET, Austin. The winner plays Wake Forest. Public line about Texas −20 to −21.5,
total 51.5 [P]; ours is essentially equal.

1. **Offenses.**
   - Boise: very fast (pace 3), efficient (EPA 6), protects well (sacks allowed 6). Labelled *declining* over the
     last four games.
   - Texas: average, with a leaky line (stuffs 108, sacks allowed 107).
2. **Defenses.**
   - Texas's is the best in the field in nearly every phase.
   - Boise's is weak (EPA 75) and allows explosive passes (112). It stuffs runs well (17).
3. **Interactions that matter most.**
   - **Boise's tempo and efficiency against Texas's success-rate defense (1).** Boise's offensive numbers come
     almost entirely from Group of Six opponents.
   - **Boise's front (stuffs 17) against Texas's run blocking (108).** This is the one Boise advantage, and Georgia
     just exposed Texas's line [P].
   - **Texas's passing against Boise's explosive-pass defense (112).** Texas has not been explosive (73), so the
     weakness may go unexploited.
4. **Expected progression** [I]. Texas's defense limits Boise; Texas's offense may start slowly (BetMGM: "probably
   won't need three quarters to get going" [P]). Boise's tempo adds possessions, which helps the stronger team on
   average.
5. **Likely adjustments** [I]. If Boise's pressure works, Texas shifts to a quick passing game. If Texas leads big,
   Boise must abandon its run game.
6. **Paths to victory.**
   - *Boise:* run stuffs and pressure keep it close; win the turnover margin; red-zone touchdowns against the best
     red-zone defense.
   - *Texas:* protect Manning and let the defense decide it.
7. **Evidence.** [D]; [P] for the SEC title game.
8. **Uncertainty.**
   - Boise's ranks rest on a weak schedule.
   - Manning's health.
   - About 1 in 15 by our forecast.

## Part 3. What we will check after each game

Recorded before kickoff so the evaluation cannot be fitted after the fact. For each game, from the box data when it
is filed, and from public game accounts:

**Outcome**
- Winner and margin against the forecast.
- Inside or outside the 80% range.

**Expected progression**
- Did the game take the expected shape? Lead holder at half, and number of possessions.

**Decisive interactions.** For each named interaction:
- Did it occur?
- Did it matter?
- Which side won it?

Measurable markers:

| Game | Markers |
|---|---|
| TTU–Miami | Tech sacks; Miami dropback success (≥50% expected); Toney's involvement; Castellanos rushing; third-down rates both ways; Tech's fourth-quarter offensive success if close. |
| Indiana–BYU | Turnover margin; Indiana explosive passes (expected few); third-down rates. |
| Iowa–Tennessee | Tennessee rushing success and explosive runs; Tennessee sacks; Tennessee early-down passing; total points (36.5 market). |
| Boise–Texas | Texas sacks allowed and run stuffs; Boise success rate against a power defense. |

**Adjustments.** What changed at halftime or after the first big swing, from public accounts.

**Classification.** Each finding goes in one of three groups:
1. **Understood correctly.**
2. **Misunderstood:** the evidence was available and we read it wrong.
3. **Not reasonably foreseeable:** injury during the game, a single fluke play, weather.

This is evaluated separately from whether the forecast picked the winner.

**Archive rule.** This file stays as written. Evaluations go in
`docs/knowledge/matchup/2026-12-2x-cfp-first-round-evaluation.md`.
