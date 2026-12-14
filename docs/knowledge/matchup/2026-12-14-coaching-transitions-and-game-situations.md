# All-FBS coaching transitions and game situations (2026-12-14)

Status: **exploratory description**. No hypothesis was registered or tested. Evidence labels: [V] read in an official
document; [P] public report not individually re-read; [D] our data; [I] inference; [U] unknown.

Scripts and outputs are in `research/v10/identity/`:

- `coaching_transitions.py` → `coaching-transitions.json`
- `game_situations.py` → `game-situations.json`

## 0. Why this study

The eleven-move portability study (same date) used prominent, mostly successful coaches. This study uses **every FBS
head-coaching tenure** in the retained V6 foundation: dominant-season head-coach attribution from CFBD coach seasons
(via SportsDataverse, CC BY 4.0). Coach identities stay in the private source cache. It covers:

- 1,452 program-seasons (2016–2026);
- 269 tenure starts with an observed prior season;
- 47 seasons with an in-season change or ambiguous attribution.

It includes failed hires. Of the 148 tenures that began in 2016–2022, **69 ended within three seasons** and 79 lasted
four or more.

It cannot follow a coach between schools, so promotions, lateral moves and level transitions remain [U] until coach
identities are acquired: CFBD `/coaches` after the 2027-01-01 reset, within the quota reserve. Coordinator changes,
player development by coach, formations and coverages are also [U].

## 1. Method

- **Percentiles.**
  - Offense: adjusted percentiles from `adjusted-identity.json`, adjusted for game state (tempo, run share) and opponent
    (efficiency).
  - Defense: quality percentiles, so high is good — 100 minus the percentile of points per drive, passing success and
    rushing success allowed. Sack rate is used as is.
- **Excess.** The percentile minus its regression-to-the-mean expectation:
  50 + ρₖ × (inherited percentile − 50). ρₖ is the all-FBS lag-k correlation for that measure.
- **Survivorship.** Within-tenure years 3–4 contain only coaches who kept the job, so they flatter success. Two
  survivorship-free views are reported:
  - **Program after change (intent to treat):** every 2016–2022 change, whoever coaches the program by then.
  - **Lasting cohort:** tenures that lasted four or more seasons, followed in every year. This cohort is successful by
    definition and is shown only for shape.

## 2. What changes when a head coach changes

Mean absolute season-to-season change in percentile: change seasons (n ≈ 260) against continuity seasons (n ≈ 1,000).

| Measure | Change | Continuity | Difference |
|---|---|---|---|
| Tempo (seconds per play) | **29.8** [27.1, 32.6] | 18.9 [17.9, 19.9] | **+10.9** |
| Run share | **26.6** [24.1, 29.2] | 20.4 [19.3, 21.6] | **+6.2** |
| Points per drive | 26.3 | 22.8 | +3.5 |
| Passing success | 28.1 | 25.2 | +2.9 |
| Rushing success | 27.2 | 25.2 | +2.0 |
| Defense: passing success allowed | 28.7 | 25.1 | +3.6 |
| Defense: points per drive | 25.3 | 23.2 | +2.1 |
| Defense: rushing success allowed | 25.9 | 26.4 | −0.5 |
| Defense: sack rate | 28.7 | 28.8 | −0.1 |

**Reading [I].** Across every FBS change, not just famous ones, the offense's **style** is what a new head coach
changes most: tempo first, then run–pass balance. Efficiency moves only a little more than in an ordinary year.
**Defensive style** (run defense, pass rush) does not change more than usual. That is consistent with defensive
identity depending more on personnel, or on coordinators we cannot see. This replicates, on an unbiased sample, the
12-program CFP result.

## 3. Installation: when do different capabilities emerge?

Excess percentile by tenure year, intent-to-treat view (every 2016–2022 change, n ≈ 139 per year):

| Measure | Year 1 | Year 2 | Year 3 | Year 4 |
|---|---|---|---|---|
| Points per drive | **−4.9** [−9.3, −0.4] | +1.7 | +2.7 | +3.5 [−0.8, 8.4] |
| Passing success | **−4.8** [−9.2, −0.6] | +2.5 | +2.9 | **+6.2** [1.5, 10.8] |
| Rushing success | −3.1 | +0.4 | +2.1 | +0.7 |
| Tempo | **−5.6** (faster) | −3.7 | −0.5 | −1.4 |
| Defense: points per drive | −2.0 | −1.4 | −1.9 | +0.1 |
| Defense: rushing success allowed | **−4.6** [−8.6, −0.5] | +0.1 | −4.0 | −0.4 |
| Defense: sack rate | −1.9 | **−4.5** [−8.8, −0.1] | −1.3 | +2.6 |

In the lasting cohort (successful by selection), the shape is clearer:

- **Offense:** points per drive −2.2, then +7.2, +10.3 and +13.0 in years 1–4. Passing success −1.2, +7.6, +9.4,
  +12.7. **Rushing success +1.2, +4.1, +6.4, +9.0** (year 4 interval [3.1, 14.4]).
- **Defense:** points per drive −3.2, +3.0, +2.4, +8.1.

**Readings [I]:**

1. **There is a first-year transition cost, on average and across all hires.** Offense, defense against the run and
   tempo all sit below their regression expectation in year one. This holds even though the "expected" rebound already
   accounts for programs that fire coaches after bad years.
2. **Passing efficiency recovers first; rushing improves later.** Rushing does improve under staffs that last: +9 by
   year 4 in the lasting cohort. The earlier eleven-move result ("rushing efficiency does not travel") describes only
   the first one or two years, and should not be read as "rushing cannot transfer."
3. **Defense is the slowest.** The defense shows no net gain after a change in the intent-to-treat view, and a gain
   only by year 4 among lasting tenures.
4. **Year 1 carries signal.** Excess in year 1 correlates with excess in year 3:
   - points per drive r = 0.40, passing 0.30, rushing 0.27, defense 0.13;
   - when year-1 offensive excess was positive, year-3 points-per-drive excess averaged +19.5 [13.0, 25.5];
   - when it was negative, it averaged −3.7 [−9.6, 2.4].

   A poor first year is common and not fatal. On average, though, the strong later tenures had already shown offensive
   improvement in year one. The weak correlation for defense means its first year says little about its third.
5. **Installation periods vary.** The averages hide a wide spread, and some first-year jumps (Indiana 2024) and
   second-year jumps (Wake Forest 2026) are large. "Passing needs a year" is a tendency, not a requirement.

## 4. Unsuccessful and successful tenures

Tenures from 2016–2022. Excess percentile in years 1 and 2:

| Measure | Ended within 3 seasons (n 62 / 52) | Lasted 4+ (n 77 / 76) |
|---|---|---|
| Points per drive | **−8.2** [−15.0, −1.2] / −4.0 | −2.2 / **+7.2** [1.1, 13.2] |
| Passing success | **−9.3** / −1.4 | −1.2 / **+7.6** |
| Rushing success | **−8.4** / −4.7 | +1.2 / +4.1 |
| Defense: points per drive | −0.4 / −6.1 | −3.2 / +3.0 |
| Tempo | −5.1 / −10.2 | −6.0 / +0.8 |

**Reading [I].** Short tenures were mainly distinguished by **offense in years one and two**. Their first-year defense
was no worse than that of lasting tenures. Whether offense causes dismissals, or simply shows the same underlying
problems first, cannot be separated here. Records, recruiting, resources and buyouts are not modelled.

## 5. Recruiting and roster

- **Blue-chip share** (percentage-point change from the inherited roster):
  - new staffs: −1.6 [−2.9, −0.4] in year 1, then −0.3, +1.2 and +1.1;
  - continuing staffs drift by +0.5 to +0.8.

  The transition class costs talent; recovery by years 3–4 is small and uncertain.
- **Roster retention:** 56.5% of the prior roster is retained in a new staff's first year, against 61.6% under
  continuing staffs. That is about five points more turnover.
- **Player development by coach:** [U]. Development needs player-level tracking, which we do not hold.

## 6. Game situations: preference, game state and opponent (all FBS)

Data: 16,311 FBS-vs-FBS team-games; boxes only. "State" is the final margin: close is within 8 points, led and
trailed mean by 9 or more. Possession, time remaining and per-play margin are [U] because no play-by-play is held.
Final margin is partly a result of the play mix, so these are associations.

Effect on run share, relative to the team-season's own mean, in percentage points:

| Led | Trailed | vs strong run defense | vs weak run defense |
|---|---|---|---|
| +4.6 | −4.9 | −2.2 | +2.1 |

A team's **preference** is its close-game run share. It is ranked against 1,212 team-seasons with three or more close
games.

| Team | Season | All | Close (n; percentile) | Led | Trailed |
|---|---|---|---|---|---|
| Texas Tech | 2023 | 47.3 | 45.8 (6; 28th) | 54.0 | 43.5 |
| Texas Tech | 2024 | 45.3 | 47.2 (6; 35th) | 43.8 | 43.3 |
| Texas Tech | 2025 | 46.1 | 39.1 (1; —) | 47.2 | 40.7 |
| Texas Tech | 2026 | 53.5 | **55.8 (4; 76th)** | 53.3 | 45.9 |
| Tennessee | 2024 | 56.2 | 53.8 (3; 68th) | 59.5 | 50.3 |
| Tennessee | 2025 | 52.0 | 50.2 (5; 49th) | 59.9 | 36.6 |
| Tennessee | 2026 | 61.3 | **54.8 (3; 72nd)** | 63.7 | — |
| Iowa | 2024 | 62.1 | 59.9 (4; 89th) | 68.6 | 47.0 |
| Iowa | 2025 | 59.2 | 58.9 (7; 86th) | 59.5 | — |
| Iowa | 2026 | 52.0 | **44.1 (3; 22nd)** | 57.4 | 37.8 |

**Readings [I].** The close-game samples are three to seven games, so these readings are fragile.

- **Texas Tech 2026.** Balance is a preference, not just protecting leads: the close-game run share is at the 76th
  percentile, up from the 28th–35th in 2023–24. This matches the official description of Leftwich's "more 50-50" Air
  Raid [V].
- **Tennessee 2026.** Part of the run-heavy profile is game state: 63.7% when leading, and no losses by 9 or more. Part
  is preference, with a 72nd-percentile close-game share. The tempo change is separate and still unexplained [U].
- **Iowa 2026.** This is a genuine preference shift toward passing, not something trailing forced: close-game run
  share fell from the 86th–89th percentile to the 22nd. Official notes [V] confirm Kirk Ferentz in his 28th season and
  fourth-year quarterback Hank Brown starting the week-2 win over Iowa State (21 of 30, 191 yards). They also note that
  a 56-yard completion in that game was Iowa's longest since 2024. Whether 2026 brought a new offensive coordinator or
  quarterback is [U]; the documents were not read.

## 7. Corrections and qualifications to earlier readings

- **"Rushing efficiency does not travel" (eleven-move study).** This holds for years 1–2 only. Under lasting staffs,
  rushing efficiency improves by years 3–4. The statement is qualified, not reversed.
- **"Passing needs an installation year."** This is a tendency across all hires: the year-1 deficit is −4.8 against a
  regression expectation. It is not a requirement; many programs improve in year 1.

## 8. Sample use

- All data is used descriptively, 2016–2026.
- Season-level aggregates include 2025. The roughly 466 reserved 2025 week 6–14 games remain untouched by game-level
  reconstruction, the purpose they are reserved for.
- No CFP, bowl or 2027 data was used.
- Any portability or installation hypothesis suggested here must be registered before it is tested on 2027 tenures.
