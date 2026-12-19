# Football identity evolution: Texas Tech case study, coordinators who move, and CFP labels against practice

Date: 2026-12-13 (before the CFP first round).

**Evidence labels:**
- **[V]** verified by reading an official athletics document (game notes or postgame transcript), cited by URL.
- **[P]** reported in search summaries or unopened pages.
- **[D]** our data: team-game boxes, FBS-vs-FBS games, 2016–2026.
- **[I]** inference.
- **[U]** unknown.

Previous identities are kept as history; nothing earlier is overwritten. No forecast, methodology or archived assessment
is changed.

## What box data can and cannot say

For every FBS program-season from 2016 to 2026, `research/v10/identity/identity_evolution.py` records these identity
measures:

| Measure | Definition | Note |
|---|---|---|
| Tempo | Seconds per play inside drives | The best tempo measure we have |
| Plays per game | All plays in drives | Also reflects how many drives a team gets |
| Run share | Rushes ÷ (rushes + dropbacks) | Non-garbage snaps |
| Success and explosive rates | By play type | |
| Stuff rate | Runs stopped at or behind the line | |
| Sack rate | Sacks ÷ dropbacks | |
| Points per drive | | |

The same measures are kept for the defense.

**How change is judged.**
- A change counts as **beyond ordinary variability** only when it exceeds two standard deviations of the change seen
  across all programs.
- This applies both season to season and between the first and second halves of a season.
- Smaller changes are recorded but not interpreted.

**Data corrections made in this round:**
- The boxes' `plays` field excludes garbage time. It shows Texas Tech running 33 plays against Murray State in 2022,
  against 65 drive plays. Plays per game therefore uses drive plays.
- A few drive clocks are corrupt (up to 85 seconds per play). Tempo uses only games with 10–45 seconds per play.

**What box data cannot show [U]:**
- formations and personnel packages;
- blocking schemes and run concepts;
- passing concepts and quarterback responsibilities;
- fronts, coverages and pressure packages;
- down-and-distance play-calling.

We hold no play-by-play, charting or film. Those questions stay unanswered unless a permitted source documents them
(section 4).

## 1. Texas Tech: from Air Raid to "balanced Air Raid" [D, V, P]

| Season | Offensive staff | Run share (FBS percentile) | Seconds per play (percentile; low = faster) | Plays per game (percentile) | Points per drive (percentile) |
|---|---|---|---|---|---|
| 2016 | Kliff Kingsbury, head coach and play-caller [P] | 34% (1) | 21.6 (11) | 86.8 (98) | 2.83 (95) |
| 2017 | Kingsbury [P] | 41% (6) | 23.1 (19) | 79.3 (92) | 2.17 (71) |
| 2018 | Kingsbury [P] | 40% (5) | 22.5 (12) | 82.3 (98) | 2.37 (81) |
| 2019 | Matt Wells, head coach; David Yost, OC [P] | 41% (9) | 19.6 (2) | 78.3 (98) | 2.17 (61) |
| 2020 | Wells and Yost [P] | 43% (15) | 18.5 (8) | 72.6 (62) | 1.88 (33) |
| 2021 | Wells, then interim Sonny Cumbie [P] | 50% (49) | 26.0 (54) | 65.8 (19) | 2.56 (77) |
| 2022 | Joey McGuire, head coach; Zach Kittley, OC [V/P] | 43% (20) | 21.5 (6) | **87.9 (100), z +4.3** | 2.39 (68) |
| 2023 | Kittley | 47% (37) | 23.1 (8) | 74.6 (89), z −2.6 | 2.09 (54) |
| 2024 | Kittley | 45% (27) | 22.8 (5) | 79.8 (100) | 2.81 (92) |
| 2025 | Mack Leftwich, OC [V] | 47% (33) | 23.7 (13) | 77.1 (98) | 2.61 (80) |
| 2026 | Leftwich, 2nd season [V] | **55% (76)** | 24.1 (12) | 69.0 (65) | 2.44 (74) |

**Findings:**
- **Tempo is the lasting part of the Air Raid identity.** Texas Tech snapped the ball faster than 80–98% of FBS in
  every season except 2021, through four play-calling regimes.
- **The pass-first part has eroded in steps:**
  - 2016–2019: bottom-decile run share.
  - 2021: run share reached the middle of FBS.
  - Kittley 2022–2024: 20th–37th percentile.
  - Leftwich 2026: 76th percentile, **the most run-oriented Texas Tech offense in our eleven seasons.**
- **Leftwich's change came in his second year, not his first.**
  - His first season shows no change beyond ordinary variability; it looks like a continuation of the Kittley offense.
  - In 2026 the run share rose 7.7 points (1.1 SD), though no single season-to-season step reached 2 SD.
  - **The 2025 balance was achieved in yards rather than in play share.** Leftwich said before 2025 that his offense
    would be "more 50-50 in terms of play calls, focusing heavily on running the football" [V]. Texas Tech then threw
    for 3,500 yards and rushed for 2,560, a first in program history [V]. Our non-garbage snap shares show 47% runs that
    year [D].
- **Pass explosiveness rose under Leftwich:** 68th percentile in 2025, 84th in 2026. That matches the "big plays in the
  passing game" half of his description [V].
  - In 2026 the second-half explosive rate exceeded the first half by 3.1 SD [D].
  - Will Hammond started the whole 6–0 opening run [V]. So the rise is **not** explained by a quarterback change at
    midseason. The cause is [U]; schedule strength is a candidate.

**Possible game-script confound [U]:** teams that lead run more, and Texas Tech led often in 2025–26. Our boxes cannot
split run share by score, so part of the 2026 rise may be game state rather than design.

**Defense under Shiel Wood:**
- **2025:** points per drive allowed fell from the 68th to the 0th percentile (z −2.8); rushing and passing success
  allowed fell to the 1st percentile [D]. This agrees with the official account of the largest year-over-year
  improvement in points and yards allowed by any FBS program since 2000 [V].
- **2026:** the run defense held (3rd percentile, success allowed). The pass defense regressed to the 55th percentile
  (z +2.1) [D].
- **Pressure proxy:** sack rate rose from the 27th to the 73rd and then 84th percentile [D].

**What remains [U]:**
- which run concepts Leftwich and run game coordinator Josh Cochran use;
- how the passing tree differs from Kittley's or Leach's Air Raid;
- the fronts and pressure packages behind Wood's turnaround.

## 2. Do coordinators carry an identity when they move? [D on documented moves]

`coordinator_portability.py` covers five documented moves. "Pull" is how far, as a share of the gap, the new team moved
from its previous season toward the coordinator's previous team (1 = all the way, 0 = no movement). Pull is shown only
where the gap is at least 15 percentile points.

| Coordinator, move | Tempo (seconds per play) pull, years 1 and 2 | Run-share pull, years 1 and 2 | Efficiency |
|---|---|---|---|
| Zach Kittley, Western Kentucky 2021 → Texas Tech 2022 [P] | **0.91 / 0.87** | 0.60 / 0.25 | WKU's 98th-percentile passing success did not travel (Texas Tech: 25th) |
| Mack Leftwich, Texas State 2024 → Texas Tech 2025 [V] | 0.42 / 0.37 | **0.18 / 1.48** | Mixed |
| Rob Ezell, South Alabama 2024 → Wake Forest 2025 [V] | **1.04 / 1.32** | — (gap too small) | Year 2: rushing success 96th, passing success 95th, points per drive 100th percentile |

**Defensive moves** (pressure proxy: sack rate):

| Coordinator, move | Sack-rate pull, years 1 and 2 | Points per drive allowed |
|---|---|---|
| Shiel Wood, Houston 2024 → Texas Tech 2025 [V] | 2.30 / 2.85 | Improved from 68th to 0th, then 27th percentile |
| Corey Hetherman, Minnesota 2024 → Miami 2025 [V] | — | Improved from 59th to 4th, then 34th percentile |

**Reading** [I]. Five cases; this is a description, not a test.
- **Tempo moves with the coordinator, at once, in all three offensive cases.**
- **Run–pass balance moves partially and can lag a year.** Leftwich's offense moved only in year two, consistent with
  adapting to an inherited quarterback and roster before reshaping it.
- **Efficiency does not travel.** It belongs to the personnel. Kittley's record-setting WKU passing came with quarterback
  Bailey Zappe [P], who did not follow him to Texas Tech.
- **Head-coach cases point the same way.** When Heupel arrived at Tennessee in 2021, seconds per play went from the 72nd
  to the 0th percentile in one season [D].
- For forecasting, a coordinator's previous **style** is informative in year one; their previous **efficiency** is
  not [I].

> **Correction (2026-12-14).** The "efficiency does not travel" reading above was premature: five cases, raw rates and no
> regression-to-the-mean baseline. With eleven moves and game-state, opponent and regression adjustments, passing
> efficiency and points per drive moved toward the coach's previous team in most moves, often after a one-year
> installation lag; rushing efficiency did not. See
> `2026-12-14-coaching-portability-and-cfp-identity-timelines.md`. The original text is kept as the dated record.

## 3. CFP labels against 2026 practice [P labels, D practice]

Practice is shown as 2026 FBS percentiles: run share / seconds per play (low = fast) / pass explosive rate.

| Team | Reported label [P] | 2026 practice [D] | Verdict [I] |
|---|---|---|---|
| Texas Tech | Air Raid / "run and gun" | 76 / 12 / 84 | Tempo and vertical passing remain; play share is **run-leaning**. "Balanced Air Raid" [V] fits better than "Air Raid" |
| Tennessee | "Veer and shoot" | **93 / 50 / 12** | **Label describes 2021–25, not 2026.** Heupel offenses snapped at the 0th–10th percentile in 2021–25; 2026 is mid-tempo and the most run-heavy of his era, and vertical passing is 12th percentile. Cause [U] (personnel and staff detail not verified) |
| Miami | Air raid | 22 / 74 / 90 | Pass-first and explosive; consistent, though not fast |
| Iowa | Wide zone and play-action, RPO or West Coast (conflicting) | 63 / 76 / 16 | Less run-heavy than 2024–25 (97th and 91st), but still slow and low on explosives. No change beyond 2 SD |
| Georgia | Pro spread | 85 / **99** / 96 | **Among the slowest offenses in FBS (99th percentile)**, run-leaning, explosive when it passes. A reversal of 2024 (17th-percentile run share) |
| Indiana | Pro spread | 73 / 68 / 92 | Run-leaning, deliberate, explosive passing |
| Boise State | Pro spread | 86 / 94 / 96 | Run-heavy and slow |
| BYU | Power spread | 67 / 85 / 64 | Run-leaning and slow; consistent with "power" |
| Utah | Spread with RPO and QB runs | 50 / 58 / 83 | Balanced |
| Notre Dame | "Multiple", 11 personnel | 53 / 80 / 81 | Balanced and deliberate. Personnel use [U] |
| Wake Forest | Not documented | 58 / 46 / 94 | Balanced, mid-tempo, explosive. Year two under Ezell's tempo [D] |
| Texas | Pro-style spread | 40 / 39 / 36 | Balanced, slightly pass-leaning; modest explosives |

**General lesson** [I]. Labels like "Air Raid", "veer and shoot" and "pro spread" describe a lineage or a playbook, not
how often a team runs, how fast it plays or whether it creates explosive plays in a given season. Two of twelve labels
(Texas Tech, Tennessee) clearly misdescribe 2026 practice. Matchup analysis should use dated practice, with the label as
background.

## 4. Documented coaching decisions (official transcripts) [V], checked against data [D]

**SEC Championship, Dec. 5, 2026: Georgia 34, Texas 17.**
- **Kirby Smart:** "You got to affect the quarterback", making Texas "one-dimensional", with Schumann calling "some good
  pressures". He also said of Georgia's offense against Muschamp's defense: "We couldn't run the ball very well."
- **Box check:**
  - Georgia's rushing success was 37.2%, well below its 92nd-percentile season rate.
  - Texas had 39 dropbacks to 24 rushes, took 2 sacks and lost 2 turnovers, including a strip-sack.

The stated plan and the box agree. This is one documented, opponent-specific defensive approach (pressure to force
passing). It is not a measured tendency.

## 5. Personnel: permitted sources and alternatives

**We hold** only team-level boxes, returning-production and transfer-portal aggregates.

**Alternatives that are permitted and practical:**
- **Official game notes** on Sidearm's document host (an allowed AWS host). They carry depth charts, starters, injury
  returns stated by the school, staff biographies and player season statistics. Example: Texas Tech's notes document
  quarterback Will Hammond's return from injury and the 6–0 start.
- **Official cumulative statistics PDFs** (for example Tennessee's `cume.pdf`) give player-level season statistics.
- **Use:** these are read one document at a time for reference. They are not bulk-acquired, and no restricted
  person-level information is collected.
- **Limit:** in this session the school websites, Wikipedia and On3 are outside the network allowlist. Search finds
  Sidearm documents unevenly: this round found 2026 notes for Texas Tech, Texas and BYU, but only 2025 notes for Wake
  Forest, Miami, Tennessee and Boise State.
- **Player evaluations** (capability, scheme fit) are not inferred from these documents.

## 6. Environment: venue surfaces

Dated surface facts are now recorded from official notes [V]. They are in `research/v10/identity/staff-and-venue-records.json`.

| Venue | Surface | Since |
|---|---|---|
| Jones AT&T Stadium (Texas Tech) | Hellas Matrix Helix | 2023 |
| Allegacy Stadium (Wake Forest) | FieldTurf | 2006 |
| Albertsons Stadium (Boise State) | FieldTurf | — |
| LaVell Edwards Stadium (BYU) | Natural grass | — |

That is four of about 130 venues. The surface × precipitation question remains **unstudied**, and no surface is
inferred for any other venue.

## 7. What remains to be learned
- **Scheme detail [U]:** concepts, protections, fronts, coverages and personnel groupings for all twelve programs.
  Official notes rarely state them. Coordinator press conferences, where transcripts are officially published, are the
  next permitted source.
- **Remaining CFP staff records:** 2026 notes for Georgia, Utah, Notre Dame, Tennessee, Miami, Indiana, Iowa and Boise
  State, to move their 2026 staff from [P] to [V].
- **Coordinator careers across FBS:** the five-case portability series should grow as more moves are documented.
  Head-coach records from CFBD (after the 2027-01-01 quota reset, within the reserve) would let us extend the tempo
  finding to head coaches.
- **Game state:** run share by score state needs play-level data, which we do not hold.
