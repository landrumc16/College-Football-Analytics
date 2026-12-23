# Coaching portability and CFP identity timelines (2026-12-14)

Status: **exploratory description**. No hypothesis was registered or tested. Evidence labels: [V] read in an official
document; [P] public report not individually re-read; [D] our team-game boxes; [I] inference; [U] unknown.

Scripts and outputs (all in `research/v10/identity/`):

- `portability_study.py` → `portability-study.json`, `adjusted-identity.json`
- `cfp_identity_timelines.py` → `cfp-identity-timelines.json`

## 0. Correction to the 2026-12-13 findings (PR #217)

The earlier statement "**efficiency does not travel; it belongs to the personnel**" rested on five coordinator moves,
raw rates and no adjustment for regression to the mean. It is **withdrawn as premature**. With eleven moves and
game-state, opponent and regression adjustments (section 2), passing efficiency and points per drive moved toward the
coach's previous team more often than not. Rushing efficiency did not. The earlier wording is retained in that document
with a dated correction note, as the identity directive requires.

A second correction concerns Texas Tech's 2026 run share. The raw 76th percentile is partly game state: Texas Tech
led often. Adjusted for scoring margin it is the **58th** percentile (2025: 9th) [D].

## 1. Method

- **Game-state adjustment.** Within each season, run share and seconds per play are regressed on scoring margin. For
  2025, run share rises 0.0019 and seconds per play rise 0.027 for each point of lead. Each team is then evaluated at a
  tied margin.
- **Opponent adjustment.** Rushing success, passing success and points per drive subtract the mean rate that the
  team's opponents allowed, then add the league mean.
- **Pull.** The share of the percentile gap between the new team's prior season and the coach's previous team that
  closed. A value of 1 means the new team now matches the coach's previous team; 0 means no movement. Pull is computed
  only where the gap is at least 15 percentile points.
- **Excess pull.** Pull minus the movement expected from ordinary regression to the mean. The regression is fitted on
  all FBS lag-1 and lag-2 percentile pairs.
- **Data.** FBS team-games 2016–2026, garbage time excluded. Returning offensive production comes from the retained
  CFBD returning-production files.

## 2. What travels with a coach (eleven moves)

| Measure | Year-1 excess pull (median; share of moves toward) | Year-2 excess pull | n |
|---|---|---|---|
| Run share (game state adjusted) | 0.57 (80%) | 0.77 (80%) | 10 |
| Tempo, seconds per play (game state adjusted) | **0.87 (91%)** | 0.10 (64%) | 11 |
| Rushing success (opponent adjusted) | 0.00 (50%) | 0.20 (50%) | 8 |
| Passing success (opponent adjusted) | 0.70 (73%) | **1.08 (82%)** | 11 |
| Points per drive (opponent adjusted) | 0.80 (67%) | 0.73 (89%) | 9 |

Moves:

- Leach, Washington State 2019 → Mississippi State 2020 (head coach) [P]
- Kiffin, FAU 2019 → Ole Miss 2020 (head coach) [P]
- Heupel, UCF 2020 → Tennessee 2021 (head coach) [P]
- DeBoer, Fresno State 2021 → Washington 2022 (head coach) [P]
- DeBoer, Washington 2023 → Alabama 2024 (head coach) [P]
- Chadwell, Coastal Carolina 2022 → Liberty 2023 (head coach) [P]
- Cignetti, JMU 2023 → Indiana 2024 (head coach) [P]
- Kittley, WKU 2021 → Texas Tech 2022 (offensive coordinator) [P]
- Kittley, Texas Tech 2024 → FAU 2025 (head coach) [P]
- Leftwich, Texas State 2024 → Texas Tech 2025 (offensive coordinator) [V]
- Ezell, South Alabama 2024 → Wake Forest 2025 (offensive coordinator) [V]

**Reading [I]:**

1. **Tempo is the most portable trait, and it arrives immediately.** Ten of eleven moves moved toward the coach's
   previous tempo in year one. The year-two median falls to 0.10 because the year-one shift is already complete, not
   because tempo reverts. Across all FBS, tempo persistence is **flat across returning-production terciles**
   (r 0.53 / 0.51 / 0.52). It is carried by staff and program, not by returning players.
2. **Run–pass balance travels, and often takes two seasons.** Leftwich moved Texas Tech away from his Texas State
   balance in year one (−1.51) and toward it in year two (+1.00). Heupel showed a similar lag (−0.25 → 0.79). These
   coaches appear to adapt to the inherited quarterback and roster before reshaping it.
3. **Passing efficiency travels more than rushing efficiency.** Year-two passing excess is 1.08, with 82% of moves
   toward the previous team. Rushing is a coin flip. A coherent explanation is that passing efficiency is
   structure-dependent: concepts, progressions, quarterback coaching and protection plans move with the staff. Rushing
   efficiency depends more on offensive-line personnel, who are slower to change. This is an inference, not a test.
4. **There is an installation lag.** Leach (−1.31 → +1.72), Ezell (−2.50 → +2.78) and Kittley at FAU (0.16 → 1.81) all
   went backward or flat in year one, then moved strongly toward their previous passing efficiency in year two.
5. **Personnel still matters, in visible ways.**
   - Kittley's move to Texas Tech is the clearest counter-example: passing excess was −1.77 and −1.59. His WKU
     quarterback did not follow him [P].
   - Cignetti's Indiana passed like his JMU teams (+1.83, +1.94) but ran far worse than them (−3.02, −2.17).
   - Across all FBS, efficiency persistence rises with returning production. Points per drive r is 0.47 / 0.45 / 0.58
     across low, middle and high terciles; rushing success r is 0.38 / 0.36 / 0.52.

   Efficiency is joint: coaching sets the structure, and personnel sets the ceiling and the speed of installation.

**Limits.**

- **Selection bias is the main threat.** These are well-known, mostly successful moves, chosen because they were easy
  to document. Coaches whose systems failed to transfer are under-represented. An unbiased list of every FBS
  head-coach change needs CFBD `/coaches`. That call is planned after the 2027-01-01 quota reset, within the reserve.
- With n = 8 to 11, a single move changes a median.
- Recruiting, roster talent and player development by coach are not held [U].
- Formations, personnel groupings and down-and-distance play-calling need play-by-play, which we do not hold [U].
- **Forecasting use [I].** In year one, a new staff's previous tempo and run share are informative. Their previous
  passing efficiency is a weaker, lagged prior, discounted when the quarterback does not follow. Their previous
  rushing efficiency is not informative.

## 3. Twelve CFP programs: dated identity timelines (2016–2026)

`cfp-identity-timelines.json` records, for each program-season:

- the head coach (eras from the public record [P]; Wake Forest's 2025 change [V]);
- adjusted offensive percentiles and defensive percentiles (defensive values are percentiles of rates **allowed**, so low
  is good, except sack rate, where high is good);
- season-to-season and in-season breaks at |z| ≥ 2;
- special-teams markers for 2016–2025: punts per drive, 40+ yard field-goal percentage, 50+ yard attempt share and
  touchback-rate percentile.

### Do head-coach changes change identity?

Across the 12 programs, 15 seasons had a head-coach change and 103–104 did not [D].

| Mean absolute change in percentile | Coach-change season | Other seasons |
|---|---|---|
| Run share (game state adjusted) | **29.1** | 19.8 |
| Tempo (game state adjusted) | **29.9** | 19.2 |
| Passing success (opponent adjusted) | 22.2 | 24.7 |
| Rushing success (opponent adjusted) | 24.7 | 23.1 |
| Points per drive (opponent adjusted) | 21.1 | 21.3 |

**Reading [I].** A new head coach changes **how** a team plays (balance and tempo shift about 50% more than usual) but
not, on average, **how well** it plays in the first season. This agrees with section 2. Under the strict single-measure
|z| ≥ 2 rule, only 1 of 15 change seasons registered a break (3 of 104 otherwise), so that rule is too conservative to
detect coaching transitions. Percentile changes are the better descriptor.

### Dated identities

All values are 2026 adjusted percentiles unless stated; 100 means the most run-heavy, slowest-tempo or most efficient.

- **Tennessee (Heupel 2021–).**
  - Tempo was in the 1st, 0th, 1st, 8th and 3rd percentiles in 2021–25, then 40th in 2026.
  - Run share 93 in 2026, against 44–68 in 2023–25. Passing success fell from 91 to 37.
  - The 2026 offense is not the "veer and shoot" of 2021–25. The cause (quarterback, staff or deliberate change) is [U].
  - The 2026 defense allowed the fewest points per drive in FBS (0th percentile of points allowed; low is good) and
    was in the 99th percentile for sack rate. In 2026 the defense, not the offense, is Tennessee's strength.
- **Texas Tech (McGuire 2022–; offensive coordinators Kittley 2022–24, Leftwich 2025–).**
  - Fast in every year except 2021: tempo 2nd–19th percentile.
  - Run share 9 in 2025, 58 in 2026 after game-state adjustment.
  - Official notes call Leftwich's Air Raid "more 50-50 in terms of play calls" [V]; 2026 matches that description,
    2025 did not.
- **Indiana (Cignetti 2024–).**
  - Passing success 99, 99, 78 and points per drive 98, 99, 69 (2024, 2025, 2026). The 2026 offense is good, not the
    historic level of 2024–25.
  - Defensive points-per-drive allowed in the 5th, 2nd and 4th percentiles (lower is better). The defense is the
    constant.
- **Wake Forest (Clawson to 2024, Dickert 2025–).**
  - Clawson's offenses had very fast tempo in 2017–22 (4th–8th percentile).
  - Dickert's are mid-tempo (36, 29).
  - Passing success went 12 → 96 and points per drive 16 → 99 between 2025 and 2026. This is the year-two installation
    pattern from section 2 (Ezell, offensive coordinator [V]).
- **Iowa (Ferentz).**
  - Run share 95 and 84 in 2024–25, 47 in 2026. Passing success 9–26 in 2023–25, 82 in 2026.
  - This is the largest stylistic change in the field. It is not tied to a head-coach change; the staff and personnel
    cause is [U] and not yet verified in official notes.
- **Miami (Cristobal).** One of the most pass-heavy offenses: run share 5 in 2024, 7 in 2026. Passing success 97–99
  and points per drive 100 in both seasons. The 2025 season (run share 37) is the outlier.
- **Georgia (Smart).**
  - Elite passing efficiency every year (78–98).
  - Balance and tempo swing: run share 14 in 2024, 76 in 2025, 45 in 2026. Tempo 29 in 2024 and 95 in 2026, among
    the slowest in FBS.
  - Georgia's style adapts to its personnel; its efficiency does not move much.
- **Notre Dame, Utah, BYU and Boise State** are in the JSON:
  - Notre Dame 2026: run share 20; defensive points per drive allowed in the 3rd percentile (low is good).
  - Utah in Scalley's first season: run share 31; passing success allowed in the 1st percentile.
  - BYU: stable across the Sitake era.
  - Boise State 2026: tempo 90.

### Special teams

The JSON has kicking and punting markers for 2016–2025; 2026 special-teams files are not held.

Punts per drive mixes offensive failure with fourth-down aggressiveness and cannot separate them, so it is not read as
a coaching trait here [I].

## 4. Labels against practice

- Labels describe eras, not programs. Tennessee's "veer and shoot" fits 2021–25 and not 2026. Texas Tech's "Air Raid"
  in 2026 is balanced after game-state adjustment, which matches the official description of Leftwich's version [V].
- Style labels should be dated by coach and by season. Efficiency labels should also carry the quarterback and
  returning production.

## 5. Official-source progress (Priority 3)

- Read and verified [V]: 2025–26 Sidearm game notes for Texas Tech, Texas, BYU, Wake Forest, Miami, Tennessee and
  Boise State (staff, coordinator histories, venue surfaces). Georgia SEC Championship quotes are in
  `staff-and-venue-records.json`.
- **Method.** One document is fetched at a time from the official Sidearm document host, an allowed host serving
  official athletic-department publications. Nothing is mirrored or bulk-acquired, and raw PDFs and text stay outside
  the repository.
- **Next.**
  - 2026 notes for Georgia, Utah, Notre Dame, Tennessee, Miami, Indiana, Iowa and Boise State.
  - Iowa's 2026 change (quarterback, coordinator).
  - Tennessee's 2026 tempo change.

## 6. Unknowns preserved

- Formations and personnel packages, blocking schemes, passing concepts, fronts, coverages and pressure packages:
  [U] for all programs, except where an official document is quoted.
- Player-level evaluations: not made.
- Recruiting and development by coach: not held.
- Causes of the Tennessee 2026, Iowa 2026 and Wake Forest 2026 changes: [U].

## 7. Sample use

All 2016–2026 seasons are used **descriptively**. A registered portability hypothesis (for example, "tempo pull > 0.5
in year one") needs moves not examined here: 2027 hires, or an unbiased all-FBS head-coach-change list. The reserved
samples (2027 altitude and weather, the untouched 2025 games, CFP and bowl games) were not used for any test.
