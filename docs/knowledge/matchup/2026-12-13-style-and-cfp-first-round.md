# What we learned: matchup styles, and the 2026 CFP first round (2026-12-13)

Research under the Comprehensive Matchup Intelligence directive (`docs/knowledge/MATCHUP-INTELLIGENCE.md`,
priorities 1–2). Nothing here changes a published forecast. The forecasts quoted are the incumbent model's,
unchanged. Unit statistics are the published opponent-adjusted V8 values (`web/public/v8-team-stats.json`,
generated 2026-12-06: conference championships included, Army–Navy not). Ranks are out of 138 FBS teams, 1 = best.

## 1. Style study (follow-up to R6 and R3)

Reproduce with `python3 research/v10/matchup/style_study.py`; results are in `style-study-results.json`.
Hypotheses and decision rules were written into the script before any result was seen:

- **Data:** 5,799 FBS-vs-FBS games, 2016–2026.
- **Unit rates:** each team's season-to-date rates from games strictly before kickoff, with at least 3 prior games.
- **Baseline:** margin ~ rating gap, fit on 2016–2021.
- **Verdicts:** from 2022–2025, a reused holdout. Completed 2026 games are reported as replication.

### Finding 1: even extreme unit mismatches add little beyond overall strength

A mismatch here means a top-15% unit facing a bottom-15% opposing unit. Each figure is points beyond the
rating-gap expectation, toward the side holding the edge.

| Mismatch | Holdout 2022–25 (95% interval) | 2016–25 pooled | 2026 (small n) |
|---|---|---|---|
| Elite rushing success vs poor run defense | +1.0 (−0.9 to +2.6), n=84 | +1.6 | +7.4, n=12 |
| Elite dropback success vs poor pass defense | −0.6 (−3.5 to +2.1) | +0.1 | +6.5, n=10 |
| Elite explosive passing vs explosive-prone defense | −2.0 (−4.8 to −0.2) | +0.5 | +2.8 |
| Elite pass rush vs poor protection | 0.0 (−1.1 to +1.1) | 0.0 | −0.4 |
| Elite run-stuffing front vs poor run blocking | +1.2 (−1.0 to +3.8) | +1.3 | +5.2 |

None passes false-discovery control with the 1.5-point practical threshold. What it means:

- **Ratings already contain the unit edge.** A team's rating is built from the same plays. Once you know how good
  each team is overall, knowing that one strength happens to meet a weakness adds about a point at most.
- **The run game is the most consistent direction.** Rushing efficiency and run-stuffing mismatches are positive in
  every period, including 2026. That is direction only, not proof.
- **Pass-rush mismatches are the clearest null.** Over 239 games they were worth zero points.
- **Explosive-passing mismatches were slightly negative in the holdout.** The aggregate data cannot say why. A
  defense that allows explosives against average offenses may play a deliberately conservative structure against
  elite passing teams.

**Use in matchup analysis:** unit matchups explain *how* a game is likely won. They are not a reason to move the
expected score away from the ratings.

### Finding 2: how uncertain a game is barely depends on its style

The typical difference between actual and expected margin is **15.8 points** (one standard deviation, holdout).
Comparing the top and bottom thirds of matchups:

| Matchup trait | Spread, top vs bottom third | Ratio (95% interval) |
|---|---|---|
| Combined explosive-play rate | 15.8 vs 15.7 | 1.01 (0.92–1.10) |
| Combined pace (plays per game) | 16.1 vs 15.4 | 1.05 (0.96–1.14) |
| Combined turnovers per drive | 16.3 vs 15.2 | 1.07 (1.03–1.11) |

Turnover-prone matchups are measurably wider, but only by about 7%, under the 10% bar set in advance. Fast and
slow games and explosive and grinding games carry almost the same uncertainty.

**Use in matchup analysis:** an 80% range of about ±20 points around the expected margin is right for almost
every FBS matchup. Widen it slightly when both offenses give the ball away often.

### Finding 3: "shortening the game" does not help underdogs

The test covered run-heavy (top third) and slow (bottom third) underdogs facing favorites of 60–90%. These
underdogs won **less** often than their stated chance, not more:

- Holdout: −4.5 percentage points (−12.0 to +3.7), n=163.
- 2016–25 pooled: −3.1 percentage points.

The usual reasoning is that fewer possessions mean more variance for the weaker team. That effect does not appear.
A plausible explanation is that the underdogs that grind are mostly weaker offenses that grind because they cannot
create explosives, not because they choose to.

## 2. Program development: who wins more than their recruiting predicts

This uses the existing program recruiting baseline (`web/public/v34-recruiting-research.json`): wins per season
relative to the recruiting-based expectation, held out over 2019–2025. It is descriptive and history-level, not a
2026 forecast input.

| CFP team | Wins above recruiting baseline | Rank of 133 |
|---|---|---|
| BYU | +2.36 | 8 |
| Georgia | +2.26 | 10 |
| Boise State | +2.25 | 11 |
| Notre Dame | +2.05 | 15 |
| Iowa | +1.49 | 23 |
| Utah | +1.35 | 28 |
| Indiana | +0.38 | 47 |
| Wake Forest | +0.31 | 50 |
| Texas Tech | +0.13 | 60 |
| Texas | +0.11 | 61 |
| Tennessee | −0.16 | 69 |
| Miami | −0.30 | 75 |

Seven of the twelve playoff teams sit in the top 50 for development. BYU, Boise State, Iowa and Utah are
long-running examples of programs that consistently outperform their recruiting rankings.

Caveats: the residual also absorbs schedule strength and coaching, and it cannot separate development from
transfer acquisition. **Draft outcomes are not yet measured.** The owner-approved program-level draft acquisition
was withheld by the existing quota guard: 205 calls remain against a 300-call reserve, and the quota resets
2027-01-01. It runs after the reset, without changing the reserve.

## 3. 2026 CFP first round: how each game is likely decided

Margins and probabilities are the published incumbent forecasts, unchanged. The 80% range is ±20 points (Finding 2).

### No. 12 Boise State at No. 5 Texas: Texas 93%, by 20.5

- **Texas wins with defense.** It is among the best defenses in the country in every phase:

  | Texas defense | Rank |
  |---|---|
  | Success rate allowed | 1 |
  | Points per drive allowed | 1 |
  | Red-zone touchdown rate allowed | 1 |
  | Third down | 2 |
  | Rushing success allowed | 2 |
  | Passing success allowed | 3 |
  | EPA per play allowed | 6 |

  The offense is average: EPA 71, passing success 60. Its line has been a problem: run stuffs 108, sacks
  allowed 107.
- **Boise State's offense is efficient.** EPA 6, sacks allowed 6, third down 11, red zone 17. It is also the one
  playoff offense formally labelled *declining*: EPA per play over the last four games is down by more than 1.645
  standard errors. Earlier research (R1) found recent form adds nothing to the forecast beyond ratings, so treat the
  decline as description, not an adjustment.
- **Decisive matchup: Boise's offense against Texas's success-rate defense.**
  - Boise's defense is weak (EPA 75) and gives up explosive passes (112).
  - Texas's offense is not built to exploit that: its explosive passing ranks 73.
  - Boise's run-stuffing front (17) meets a Texas line that allows stuffs (108). Finding 1 says this kind of edge
    shows *how* Boise keeps it close, not that it changes the expected margin.
- **Program context:** Boise State outperforms its recruiting by more than two wins a season; Texas is at par.
- **What changes the outcome:** Boise turnover luck and red-zone touchdowns. Texas allows the fewest red-zone
  touchdowns in the country.

### No. 11 Iowa at No. 6 Tennessee: Tennessee 72%, by 7.5

- **Two defense-first teams.**

  | Defense | Iowa | Tennessee |
  |---|---|---|
  | EPA per play allowed | 10 | 1 |
  | Points per drive allowed | 6 | 2 |
  | Explosive plays allowed | 4 | — |
  | Explosive runs allowed | 1 | — |
  | Sacks | — | 2 |

  Tennessee's defense is labelled *improving* over its last four games.
- **Neither offense creates big plays.** Explosive passing: Tennessee 118, Iowa 111. Overall offensive EPA:
  Tennessee 65, Iowa 64. Expect long drives, field position and few points.
- **Decisive matchups:**
  - Iowa avoids negative runs (offensive stuffs 14) against a Tennessee front that is middling at creating them (59).
  - Tennessee converts third downs poorly (98) against an Iowa third-down defense ranked 8.
- **The Iowa-as-a-grinding-underdog theory does not hold up (Finding 3).** A slow, run-first approach has not
  historically lifted underdogs. Iowa's path is its defense and field position.
- **Program context:** Iowa wins about 1.5 more games a season than its recruiting predicts; Tennessee is near par.

### No. 9 Indiana at No. 8 BYU: BYU 52%, by 0.5 (a toss-up)

- **Strength against strength:** Indiana's explosive passing (13) meets one of the best defenses in the country
  at preventing explosive passes, BYU at 2 (explosives overall 7).
- **Indiana's profile:**
  - Defense: success rate 8, third down 5, red zone 5, points per drive 4. Its defensive success rate is labelled
    *declining* over the last four games.
  - Offense: protects the ball better than any FBS offense (turnovers per drive 1). It cannot run (rushing success
    105) and stalls on third down (103) and in the red zone (95).
- **BYU's profile:**
  - Offense: good on the ground (rushing success 22), protects the passer (sacks allowed 15), converts third downs
    (13). It gives the ball away (turnovers per drive 102).
  - Defense: weak on third down (85).
- **Decisive matchups:**
  - BYU's turnovers against Indiana's ball security. Finding 2 says turnover-prone games are slightly wider, and R5
    found turnover margin largely regresses. A turnover swing decides close games but cannot be forecast.
  - BYU's third-down defense (85) against Indiana's third-down offense (103): the side that converts more often
    on third down likely wins field position.
- **Program context:** BYU is one of the strongest development programs nationally (8th of 133).

### No. 10 Texas Tech at No. 7 Miami: Miami 71%, by 6.9

- **Miami has the best offense in the country by EPA per play (1).** Passing success 2, explosive passes 6,
  points per drive 1, third down 3.
- **Miami's defense is the weakest unit in the game.**
  - Weak areas: EPA 52, passing success allowed 82, third down 91, red zone 82.
  - Strong areas: run success allowed 10, explosive runs allowed 9.
- **Texas Tech's profile:**
  - Defense: rushing success allowed 4, but it is less effective against the pass (passing success allowed 46).
  - Offense: explosive overall (11), especially on the ground (explosive runs 8).
- **Decisive matchups:**
  1. Miami's passing game (2) against Texas Tech's pass defense (46). This is where Miami's expected margin comes from.
  2. Texas Tech's explosive run game (8) runs into one of the best defenses against explosive runs (Miami 9).
     Tech's more realistic path is the pass: its passing success (49) against Miami's pass defense (82).
- **One descriptive flag:** Texas Tech's offense ranks last in FBS (133) in fourth-quarter success in close games.
  R5 showed close-game performance largely regresses, so this is weak evidence about the next game.
- **Program context:** both programs win about what their recruiting predicts.

### First-round byes, in one line each

| Team | Profile |
|---|---|
| No. 1 Georgia | Complete team: offense EPA 5, success 2; defense EPA 2, points per drive 5. Its defense rarely creates run stuffs (89). |
| No. 2 Utah | Most explosive offense in FBS (1), including explosive runs (1). Offense gives up stuffs (97) and sacks (99); defense rarely sacks the passer (92). |
| No. 3 Notre Dame | Top-5 offense and defense by EPA (2 and 4); protects the passer best in FBS (1); defense takes the ball away (3). |
| No. 4 Wake Forest | Offense EPA 3; defense allows the fewest explosive plays in FBS (1) but is ordinary on a per-play basis (success 29). |

## What this changes in how we explain matchups

1. **Expected scores stay anchored to the ratings.** Unit matchups explain how a game unfolds, not by how much,
   and no evidence supports adjusting margins for mismatches.
2. **One uncertainty band for every game:** about ±20 points for 80%, a little wider when both offenses give the
   ball away often.
3. **Stop presenting "shorten the game" or "hot streak" as underdog advantages.** Neither held up (Finding 3; R1).
4. **Development context is program-level history.** Draft outcomes await the post-reset acquisition.

## Open questions this raised

- Why were explosive-passing mismatches negative in the 2022–2025 holdout? This needs play-level coverage splits,
  which we do not hold.
- Do run-game mismatches have a small real effect? The direction is consistent, but power is low (about 90
  extreme games per four seasons). 2027 games will add evidence without retesting the same data.
- Score these four games after they are played against the decisive matchups named here. That is the "learning from
  every game" step: did the named units actually decide the game?
