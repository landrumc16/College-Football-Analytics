# Matchup dynamics, style clashes, altitude mechanisms and weather extremes

Date: 2026-12-13 (before the CFP first round).

| Item | Location |
|---|---|
| Preregistration | `research/v10/context/matchup-dynamics-preregistration.md` (bfb83405; pre-analysis correction 7c610238) |
| Script | `research/v10/context/matchup_dynamics.py` |
| Results | `matchup-dynamics-results.json` |

- **Data:** team-game boxes for 2016–2026 (garbage time excluded) and season-to-date profiles built only from games
  before kickoff. No acquisition and no CFBD calls.
- **No change:** this changes no prediction, methodology or archived assessment.

**Evidence labels:** [D] data we hold, [I] inference, [U] unknown.

## 1. What the questions were

The #214 reconstruction found that naming a game's decisive unit by the biggest aggregate gap is close to a coin flip.
That leaves two questions this study asks directly:

1. **Is there matchup-specific information** beyond two teams' separate strengths? Same-season rematches are a natural
   test.
2. **Do style clashes matter** (tempo against tempo, run-heavy into a strong run defense, boom-or-bust into a defense that
   limits big plays) beyond the additive expectation?

Margin expectation: residual SD 17.4 in development; 5,939 games built.
- It is fitted on 2,479 non-rematch 2016–2020 games: expected home margin = 1.47 + 1.37·d + 1.77·[home site].
- d is the season-to-date scoring differential.

## 2. Rematches: coaching adjustment and matchup persistence

| Test | Development 2016–20 | Validation 2021–25 (95% CI) | 2026 (descriptive) | Verdict |
|---|---|---|---|---|
| **M1** First-meeting loser beats expectation in the rematch (points) | −0.7 (n = 21) | +0.2 (−5.7, +5.8), n = 30 | +1.7 (n = 9) | Inconclusive |
| **M2** First-meeting residual predicts second-meeting residual (slope) | +0.09 | +0.20 (−0.19, +0.50) | +0.14 | Inconclusive; same sign in all three samples, below the 0.25 threshold |

**Reading** [D]/[I]:
- **There is no evidence that losing the first meeting brings an adjustment edge.** Losers did about as well as their
  ratings said, in every sample.
- **Weak evidence of matchup persistence:** a team that outplayed expectations against an opponent tends to keep a small
  part (about 10–20%) of that edge in the rematch. That is consistent with real matchup-specific factors, such as a
  scheme or personnel fit, that ratings miss.
- With 21–30 pairs per sample, the test can see only effects of about 5 points or more. **Inconclusive here means
  "small or undetected", not "absent".**

**Coverage limit.** A rematch counts only when both teams had at least 3 prior FBS games before the first meeting.
Miami–Wake Forest therefore drops out: they met on Sept. 18 (Miami 33–20) and again in the ACC title game (Wake Forest
34–31).

## 3. Style clashes: thousands of games

| Test | Development | Validation (95% CI) | 2026 | Verdict |
|---|---|---|---|---|
| **S1** Two fast offenses (top-tercile pace): extra total points beyond additive | +1.7 | +1.1 (−1.6, +3.7) | −1.1 | Inconclusive |
| **S2** Run-heavy offense into a top-tercile run defense: extra loss of rushing success | −0.009 | −0.007 (−0.021, +0.007) | −0.003 | Inconclusive; consistent sign, about a third of the 0.02 threshold |
| **S3** Boom-or-bust offense into an explosive-limiting defense: points per drive | +0.04 | −0.08 (−0.29, +0.15) | −0.27 | Inconclusive; inconsistent sign |

**Reading** [I]:
- At this level of measurement, **style clashes add little beyond the additive "offense plus defense minus league"
  expectation.**
- The run-heavy-into-strong-run-defense effect points the predicted way every time, but it is under one percentage point
  of success rate.
- Season-level style labels are coarse. Schematic fit, such as a specific run concept against a specific front, is not
  visible in box data **[U]**. That is where play-level and film-derived study would be needed.

## 4. Altitude: mechanism description (no test)

- **Status:** the altitude finding stays **promising but unconfirmed**. This section describes, pooled over 2016–2026,
  how visitors from below 600 m fared at venues at or above 1,200 m, against their other road games.
- **Not a new test:** these samples have already been used for altitude (see the sample ledger), so the intervals are
  descriptive only.

| Measure | Altitude | Elsewhere | Difference (descriptive 95%) | Games at altitude |
|---|---|---|---|---|
| Visitor margin residual | −2.35 | +0.16 | −2.5 (−4.8, −0.2) | 221 |
| Visitor offensive fade (close 4th-quarter success minus overall) | −0.007 | −0.006 | −0.001 (−0.046, +0.044) | 111 |
| **Visitor defensive fade** (home team's close 4th-quarter success minus overall) | +0.018 | −0.004 | **+0.023** (−0.016, +0.064) | 116 |
| **Home dropback success residual** | +0.030 | +0.007 | **+0.023** (+0.005, +0.039) | 221 |
| Home rushing success residual | −0.001 | +0.009 | −0.010 (−0.027, +0.005) | 221 |
| Visitor rushing success residual | −0.013 | −0.003 | −0.010 | 221 |
| Visitor dropback success residual | −0.021 | −0.013 | −0.008 | 220 |
| Visitor plays relative to own average | −1.0 | +0.3 | −1.3 (−3.4, +0.7) | 221 |
| Visitor seconds per play relative to own average | −3.1 | −0.8 | −2.3 (−4.5, −0.5) | 221 |

**Visitor margin residual by the visitor's offensive tempo** (season-to-date plays per game)

| Visitor tempo | Altitude | Elsewhere | Games at altitude |
|---|---|---|---|
| Slowest third | +1.5 | +0.1 | 77 |
| Middle third | −4.7 | +0.7 | 65 |
| Fastest third | −4.2 | −0.3 | 79 |

**What the pattern suggests** [I], with none of it confirmed:

- **The visitor deficit shows up on defense more than on offense.**
  - Home passing success is about 2.3 points of success rate above its additive expectation, and home late-game success
    holds up better.
  - Visiting offenses barely fade late.

  This fits **defensive fatigue**: defensive backs and pass rushers make the longest repeated sprints. A play-calling
  explanation (hosts throwing more against tired visitors) cannot be separated from that with box data **[U]**.
- **Visitors play faster per snap at altitude** (2.3 seconds shorter per play) but run *fewer* plays. That fits trailing
  and hurrying, or shorter drives. It does not yet point to a pacing strategy that helps.
- **Slow visitors show no deficit.** Moderate- and fast-tempo visitors show about 4–5 points. That is consistent with
  tempo (more plays per minute for the visitor's own defense, too) as part of the mechanism.

These patterns are registered as **AM1 (visitor defensive fade)** and **AM2 (tempo)**, to be tested only on 2027. They
change no prediction.

The 2026 altitude games are listed in the results file.
- Notre Dame at BYU (Oct. 17): the visitor was −14.8 against expectation.
- Baylor and Cincinnati at BYU: −21.9 and −21.3.

## 5. Weather: extremes against ordinary conditions (exploratory, 2016–2020 only)

#215 found ordinary weather variation mostly invisible: wind about −0.4 points per m/s, nothing else consistent. Extremes
look different [D]:

| Condition (development games) | Games | Total points vs expected | Dropback success residual | Rushing success residual |
|---|---|---|---|---|
| Heavy precipitation, ≥ 5 mm in the kickoff window, vs none | 58 vs 1,643 | **−9.0 vs −0.1** | **−0.082 vs +0.001** | −0.034 vs +0.003 |
| Strong wind, ≥ 8 m/s (about 18 mph), vs below | 104 vs 2,057 | **−5.9 vs −0.3** | −0.030 vs −0.003 | −0.012 vs +0.003 |
| Extreme cold, minimum ≤ −5 °C, vs ≥ 0 °C | 14 vs 2,098 | −6.5 vs −0.5 | −0.010 vs −0.005 | −0.019 vs +0.002 |

**Interaction with team style** (points per drive residual; extreme vs ordinary)

| Condition | Run-oriented offenses | Pass-oriented offenses |
|---|---|---|
| Heavy precipitation | −0.14 vs +0.03 | **−0.51 vs +0.06** |
| Strong wind | −0.37 vs +0.04 | −0.20 vs +0.04 |

**Reading** [I]:
- The effects concentrate in the **extremes**. Heavy rain cuts the total by about 9 points and passing efficiency by about
  8 points of success rate. Strong wind cuts the total by about 6.
- A linear "per unit of weather" test dilutes this, because most games are played in ordinary conditions.
- **Heavy rain appears to hurt pass-oriented offenses more.** Strong wind does not: run-oriented offenses lost as much or
  more, perhaps through the kicking game and field position **[U]**.
- **These are exploratory, hypothesis-generating results only.** They are registered as **X1–X3** for confirmation on
  2025–2026 weather, which is not yet acquired. Extreme cold is too rare (14 games) to say anything.

## 6. CFP field: style profiles (pregame, 2026 season to date)

- **Measures:** raw season-to-date FBS rates, not schedule-adjusted. Each figure is a percentile among 2026 FBS teams with
  at least 6 FBS games; higher is better for defense. [D]
- **Pace** is plays per game: a higher percentile means faster.
- **No change:** these are style descriptions. They do not change the archived #213 assessments or any number.

| Team | Pace | Run share | Offensive rush / pass success | Offensive explosive rate | Offensive points per drive | Defensive rush / pass success | Defensive explosive rate | Defensive points per drive |
|---|---|---|---|---|---|---|---|---|
| Georgia | 3 (52.4 plays) | 85 | 92 / 97 | 91 | 96 | 91 / 94 | 92 | 98 |
| Utah | 34 | 50 | 93 / 90 | 99 | 92 | 64 / **99** | 64 | 88 |
| Notre Dame | 5 | 53 | 91 / 99 | 59 | 99 | 94 / 85 | 98 | 97 |
| Wake Forest | 4 | 58 | 96 / 95 | 96 | 100 | 84 / **46** | 99 | 66 |
| Texas | 56 | 40 | 52 / 41 | 39 | 65 | 98 / 92 | 96 | 99 |
| Tennessee | 93 (67.7) | **93** | 75 / 45 | 41 | 50 | 77 / 93 | 81 | 100 |
| Miami | 64 | 22 | 70 / **100** | 78 | 99 | 92 / **28** | 84 | 66 |
| BYU | 50 | 67 | 81 / 58 | 51 | 74 | 59 / 87 | 88 | 80 |
| Indiana | 14 | 73 | **20** / 77 | 90 | 67 | 93 / 82 | 94 | 96 |
| Texas Tech | 73 | 76 | 55 / 64 | **95** | 74 | **97** / 45 | 66 | 73 |
| Iowa | 24 | 63 | 72 / 81 | 32 | 48 | **95** / 48 | **99** | 99 |
| Boise State | 90 (67.0) | 86 | 87 / 92 | 85 | 97 | 53 / 58 | 39 | **41** |

**Style notes for the first round** [I]. Section 3 suggests style clashes add little beyond the additive expectation, so
these describe *how* a game may unfold, not *who* wins.

- **Iowa at Tennessee.**
  - Tennessee is the most run-heavy team in the field (93rd percentile) and runs into Iowa's 95th-percentile run defense.
    This is the S2 situation; the historical extra effect is under one point of success rate.
  - Iowa's 48th-percentile pass defense is the more likely pressure point. Tennessee's passing success is only 45th
    percentile, so whether Tennessee can exploit it is open **[U]**.
- **Texas Tech at Miami.**
  - Miami's pass offense (100th) meets Texas Tech's 45th-percentile pass defense.
  - Texas Tech's explosive offense (95th) meets Miami's 28th-percentile pass defense.
  - Both teams' strengths point at the other's weakness, which is a recipe for a higher-variance game.
- **Indiana at BYU.**
  - Indiana's rushing success is 20th percentile, the weakest unit among the twelve offenses. BYU's run defense is 59th.
  - Indiana relies on explosive plays (90th). Altitude watch: section 4's tempo pattern does not apply, because Indiana
    is slow (14th).
- **Boise State at Texas.**
  - Boise State's fast, efficient offense (pace 90th, points per drive 97th) meets one of the field's best defenses
    (Texas: success rate allowed 99th, the field's best; points per drive 99th).
  - Boise State's defense (points per drive 41st) is the weakest in the field.

**Possible quarterfinal rematch.**
- The quarterfinal pairings are 4 v 5/12, 3 v 6/11, 2 v 7/10 and 1 v 8/9.
- So a Texas Tech win at Miami produces **Utah vs Texas Tech**, a rematch of the Big 12 title game (Utah 34–33, Dec. 5).
- Section 2's evidence:
  - there is **no loser-adjustment edge**;
  - matchup-specific persistence is **weakly positive**. A team tends to keep a small share of its edge over
    expectation from the first meeting.
- Neither is strong enough to move an expectation.

No other potential quarterfinal pairing met in 2026. Field teams' 2026 meetings: Notre Dame–BYU, Utah–BYU,
Miami–Notre Dame, Miami–Wake Forest (twice), Tennessee–Texas and Georgia–Texas. These pairs could only meet again in
later rounds.

## 7. What changed in our understanding

- **Measured matchup-specific information is small.**
  - Ratings plus additive unit expectations capture most of what box-level style data can see.
  - Rematch persistence suggests a small residual real effect. Its source (scheme fit, personnel) is not observable here
    **[U]**.
- **Altitude:** the deficit appears to run through the **visitor's defense**, especially pass defense and late-game
  defense, and through **non-slow visitors**. This is a sharper hypothesis to confirm in 2027.
- **Weather:** effects are **threshold-like.** Heavy rain and strong wind matter; ordinary variation barely does. Heavy
  rain may hurt pass-first teams more.

## 8. Unresolved and next

- **Play-level** rematch and style analysis (concept against front, coverage against route family) needs play-by-play
  detail with formation and personnel. We hold none of that **[U]**.
- **2025–2026 weather from GHCNh** (public domain) is needed to test X1–X3.
- **2027** is reserved for testing A1, AM1 and AM2.
- **After the CFP first round,** compare these style notes and the #213 assessments with the observed games, as ordinary
  evaluation.
