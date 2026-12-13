# Combined game conditions: preregistration (2026-12-13)

Committed before any weather observation was downloaded and before any condition effect below was computed. The
owner directive (2026-12-13) asks for combined conditions to be studied without first requiring independent main
effects, with comparison groups and independent validation to control false discoveries.

## Data

- **Games:** every FBS-vs-FBS game, 2016–2025, played at a home team's stadium (`site == home`).
  - Neutral-site games are excluded, because their venue is not held.
- **Outcome:** the residual of the affected team, i.e. its margin minus the margin expected from the pregame rating
  gap. The gap model is −0.484 + 1.018·gap, fitted on 2016–2021, as in `context_study.py`.
- **Locations:** `venue-proxies.json`.
  - Home-stadium city, state and time zone are analyst-compiled and unverified.
  - Coordinates and elevation come from the nearest NOAA ISD station.
  - Travel distance is great-circle distance between the two programs' home stations, not verified actual travel.
- **Weather:** NOAA ISD-Lite hourly observations at the home station, from kickoff hour through kickoff + 3 h.
  - These are observed conditions near the stadium, not at it, and not pregame forecasts.
  - Closed-roof home games (Syracuse, UTSA, and UNLV from 2020) are excluded from weather tests.
  - A game with fewer than 3 hourly reports in the window has *unknown* weather, never "normal".
- **Team identity, tempo and rest:** taken only from games before kickoff in the same season, and only for teams
  with ≥ 3 prior FBS games.
- **Attendance:** NCAA-origin schedule files already archived at `research/archive/verified/ncaa`.

## Split and decision rule

- **Development:** 2016–2021. **Validation:** 2022–2025.
- A hypothesis is **supported** only if all of the following hold:
  1. The development and validation contrasts have the predicted sign.
  2. The validation contrast is at least the practical threshold, 1.5 points.
  3. The validation p-value survives Benjamini–Hochberg at q = 0.05 across the family H1, H2a, H2b, H3a, H3b, H4, H6
     and C7.
- Otherwise the result is **inconclusive**: not evidence of no effect.
- **Statistics:** p-values are two-sided normal approximations from a game-level bootstrap with 2,000 resamples and
  seed 20261213. A season-cluster bootstrap interval is also reported.
- **No result here changes any forecast.** Any adjustment would need separate validation and owner approval.

## Hypotheses (affected team in brackets; predicted sign)

- **H1, travel distance × short rest [visitor, −].**
  - Long travel means ≥ 1,500 km. Short rest means ≤ 6 days; normal rest means ≥ 7 days.
  - Contrast: (long − not-long | short rest) − (long − not-long | normal rest).
- **H2a, eastward time-zone change × early kickoff [visitor, −].**
  - Shift is the venue UTC offset minus the visitor's home UTC offset on the game date.
  - Contrast: (early − late | shift ≥ +2 h) − (early − late | shift = 0).
  - Early means a local kickoff before 13:00; late means 15:00 or later.
- **H2b, westward change × night kickoff [visitor, −].**
  - Contrast: (night − afternoon | shift ≤ −2 h) − (night − afternoon | shift = 0).
  - Night means a local kickoff at 19:00 or later; afternoon means 12:00–16:59.
- **H3a, altitude [visitor, −].**
  - Venue station at or above 1,200 m, visitor's home station below 600 m.
  - Contrast: those games minus all other road games by visitors from below 600 m.
- **H3b, altitude × visitor tempo [visitor, −].**
  - Contrast: (fast − other | altitude) − (fast − other | no altitude).
  - Fast means the visitor's prior plays per game is in the top third of that season's FBS teams.
- **H4, adverse weather × offensive identity [the more pass-oriented team, −].**
  - The game needs a prior dropback-share gap of at least 0.08 between the teams.
  - Adverse means, in the window: mean wind ≥ 6.7 m/s (15 mph), or total precipitation ≥ 2.5 mm, or minimum
    temperature ≤ 0 °C.
  - Contrast: adverse − not adverse.
- **H5, surface × weather: untestable.** Playing surface is not held for any game. Recorded as unknown, not absent.
- **H6, preparation time × option opponent [team facing an option offense, +].**
  - An option offense has a prior run share of at least 0.68.
  - Prepared means ≥ 12 days of rest; normal means 6–8 days.
  - Contrast: (prepared − normal | option opponent) − (prepared − normal | non-option opponent).
- **C7, crowd [home, +].**
  - Attendance ratio is the game's attendance divided by the home team's mean home attendance in the same season
    group. 2020 is excluded.
  - Contrast: top third of ratios minus bottom third, within the season group.
  - Explanatory only: attendance is known after kickoff.
