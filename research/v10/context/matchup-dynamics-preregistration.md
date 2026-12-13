# Preregistration: matchup dynamics (rematches, style clashes), altitude mechanisms and weather extremes

Written and committed **before** any of these analyses were run (2026-12-13). The script that runs them
(`matchup_dynamics.py`) does not exist at the time of this commit.

## Background

- The #214 reconstruction found that naming a matchup's decisive unit by the size of an aggregate gap is close to a coin
  flip. So this study asks two different questions:
  - Do *matchup-specific* effects exist beyond the teams' separate strengths?
  - Do *style* clashes, as distinct from strength gaps, change outcomes?
- Data: team-game boxes 2016–2026 (garbage time excluded) and season-to-date profiles built only from games before
  kickoff. No new acquisition and no CFBD calls.

## Expectations used

- **Margin expectation (all FBS-vs-FBS games, including postseason):**
  - expected home margin = a + b·d + h·[home site], where d = (home off ppg + away def papg)/2 − (away off ppg + home def
    papg)/2, from season-to-date games before kickoff.
  - a, b and h are fitted once by least squares on non-rematch 2016–2020 games, with both teams having at least 3 prior
    FBS games.
  - Residual = actual margin − expected margin.
- **Total expectation:** home ppg, home papg, away ppg and away papg averaged into an expected per-team score; the
  residual is the actual total − 2 × that average (as in #215).
- **Unit expectation (additive):** offense rate + opposing defense rate allowed − league rate to date (as in #215).

## Splits

| Use | Seasons |
|---|---|
| Development | 2016–2020 |
| Validation | 2021–2025 |
| 2026 | Descriptive only; not used for any confirmatory claim |

Multiple-testing control is Benjamini–Hochberg at q = 0.05 across the five confirmatory validation tests (M1, M2, S1,
S2, S3). Confidence intervals are 2,000 bootstrap resamples with seed 20261213.

## Family M: same-season rematches (coaching adjustment and matchup persistence)

- Sample: FBS pairs that met twice in the same season (including conference championships and bowls), both meetings
  having expectations. There are about 26 development pairs, 32 validation pairs and 10 in 2026.
- **Power statement.** With residual SD ≈ 14 and about 30 validation pairs, the SE of a mean is about 2.6 points. Only
  effects of about 5 points or more could be detected, so results are **direction-only** unless that bar is cleared.
- **M1 (adjustment).** In the second meeting, the first meeting's loser beats its expectation: mean loser residual > 0.
  The practical threshold is 3 points.
- **M2 (matchup persistence).** The first-meeting residual (from a fixed team's perspective) predicts the
  second-meeting residual: OLS slope > 0. The practical threshold is a slope of 0.25.
- Inconclusive does not mean no effect.

## Family S: style clashes (thousands of games)

Style terciles come from season-to-date profiles, cut within each season.

| Test | Prediction | Statistic | Practical threshold |
|---|---|---|---|
| **S1. Pace clash** | Both offenses in the top plays-per-game tercile raises the total beyond the additive expectation | Difference-in-differences of total residual across fast/not-fast × fast/not-fast; predicted > 0 | 3 points |
| **S2. Run-heavy into a strong run defense** | An offense in the top run-share tercile loses more rushing success, beyond the additive expectation, against a defense in the best tercile for rushing success allowed than other offenses do | Difference-in-differences of rushing-success residual; predicted < 0 | 0.02 |
| **S3. Boom-or-bust offense into an explosive-limiting defense** | An offense with a top-tercile explosive rate and a bottom-half success rate scores fewer points per drive, beyond additive, against a defense in the best tercile for explosive rate allowed than other offenses do | Difference-in-differences of points-per-drive residual (actual − (offense ppd + defense ppd allowed − league ppd)); predicted < 0 | 0.15 |

## Altitude mechanisms: descriptive only, no new test

The owner asked for mechanisms (fatigue, pace, late-game performance). Altitude games are few, and all of 2016–2026 has
now been used (A1 and A2 in #215). This section therefore **describes and does not test**.

- **Pooled measures,** for visitors whose proxy station is below 600 m at venues whose proxy station is at or above
  1,200 m (the #215 classification), compared with the same visitors' other road games:
  - visitor offense: close-game fourth-quarter success minus overall success (offensive fade);
  - home offense: the same measure (visitor *defensive* fade);
  - visitor plays relative to the visitor's prior average, and seconds per play (pace);
  - visitor rushing and dropback success residuals (which phase suffers);
  - visitor margin residual by visitor offense tempo tercile.
- The 2026 altitude games are listed individually.
- **Confirmatory hypotheses for 2027** (registered here, tested only on 2027 data):
  - **AM1.** Visitor defensive fade at altitude is more negative than elsewhere: home late-minus-overall success is
    higher by at least 0.03.
  - **AM2.** The visitor deficit is larger for visitors with top-tercile tempo.
- Inconclusive does not mean no effect.

## Weather extremes vs ordinary conditions: exploratory, development years only

- **Sample:** 2016–2020 only, from the same ISD-Lite windows as #215. Weather for 2021–2024 has already been used by
  W1–W6 and is not reused here.
- **Conditions:**
  - ordinary wind below 8 m/s; extreme wind at or above 8 m/s, about 18 mph;
  - ordinary temperature at or above 0 °C; extreme cold, a minimum at or below −5 °C;
  - extreme precipitation at or above 5 mm in the four-hour window.
- **Measures:** total residual, dropback success residual, rushing success residual and the margin residual of the
  more pass-oriented team, each split by offense pass-share tercile.
- **Use:** results generate hypotheses only. Any pattern becomes a confirmatory hypothesis registered for 2025–2026
  weather, once that weather is acquired from GHCNh, the permitted public-domain source. It is not a claim.

## Pre-analysis correction (committed before any analysis)

The first commit of this file said "visitors from below 1,000 m" while also saying "same classification as #215".
#215 uses below 600 m. The 600 m definition applies. No analysis had been run when this correction was made.

## Not changed

- No production methodology, prediction or archived assessment is changed.
- No numerical adjustment is introduced by any result.

## Registered after the exploratory 2016–2020 weather analysis, before any 2025–2026 weather was acquired

These hypotheses come from the exploratory weather-extremes section. They will be tested **only** on 2025–2026 home
games with GHCNh observations. Those observations have not yet been acquired or examined for extremes. The definitions
and residuals are those of this study.

| Test | Prediction | Practical threshold |
|---|---|---|
| **X1. Heavy precipitation** (≥ 5 mm in the four-hour window vs none) | Lowers total points | 3 points |
| | Lowers dropback success | 0.03 |
| **X2. Strong wind** (≥ 8 m/s vs below 8) | Lowers total points | 3 points |
| | Lowers dropback success | 0.015 |
| **X3. Style under heavy precipitation** | Pass-oriented offenses (bottom run-share tercile) lose more points per drive than run-oriented offenses (top tercile) | 0.2 |

- Extreme cold (minimum at or below −5 °C) had only 14 development games, so no hypothesis is registered for it.
- Benjamini–Hochberg at q = 0.05 applies across X1–X3, with 95% bootstrap intervals.
- With about 40 heavy-precipitation games expected in two seasons, X3 is direction-only.
