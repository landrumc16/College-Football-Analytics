# Environmental components, event circumstances and altitude replication: preregistration (2026-12-13)

Committed before any analysis below was run. This preregistration responds to the owner directive "Historical
Football Intelligence — Continued Operations", Priorities 3–5.

**What has already been seen** (see `research/v10/SAMPLE-LEDGER.md`):
- Weather in 2016–2025 has been used once: in the combined adverse-weather × pass-orientation test (H4), which was
  inconclusive.
- No weather component, roof contrast, or event-circumstance relationship below has been computed before.
- The 2026 season has never been used for any condition test.

## Data

- **Games:** the home-venue FBS games in `game-context-2016-2025.json.gz` (2016–2025), plus 2026 home-venue games
  for family A.
- **Weather is recomputed from NOAA ISD-Lite** at the home proxy station, over kickoff hour to kickoff + 3 h:
  - mean wind (m/s);
  - minimum and maximum temperature (°C);
  - total precipitation (mm).

  Fewer than 3 hourly reports means *unknown*. Closed-roof games are excluded from W tests and used in R1. 2025
  weather is unknown (the source ends 2025-08-27), so W tests use 2016–2024.
- **Expected values** use pregame season-to-date data only:
  - Expected total points: (home points for per game + away points allowed per game + away points for + home
    points allowed) / 2, from prior FBS games.
  - Expected unit rate for an offense: its prior rate + the opponent's prior allowed rate − the league rate before
    kickoff.
  - The unit outcomes are dropback success, sacks per dropback and turnovers per drive. Residual = actual − expected.
- Both teams need at least 3 prior FBS games.
- **Split:**
  - W and R families: development 2016–2020, validation 2021–2024.
  - E family: development 2016–2020, validation 2021–2025.
- **Statistics:**
  - Slope tests: ordinary least-squares slope, with bootstrap 95% interval and two-sided p (2,000 resamples, seed
    20261213).
  - Contrasts: difference in means with the same bootstrap.
- **Decision:** a result is **supported** when:
  - the predicted sign holds in both periods;
  - the validation result is at least the practical threshold stated per test;
  - the validation p survives BH at q = 0.05 within its family.

  Otherwise it is **inconclusive**: never "no effect".
- **No forecast changes.**

## Family W: weather components (observed conditions, not pregame forecasts)

| Test | Outcome | Predicted | Threshold |
|---|---|---|---|
| **W1** wind, slope per m/s | Total-points residual | − | 0.5 pt per m/s |
| **W2** wind, slope per m/s | Dropback-success residual (both offenses) | − | 0.004 per m/s |
| **W3** wind ≥ 6.7 vs < 4.5 m/s, × pass orientation (prior dropback share at or above the season median vs below), difference-in-differences | Dropback-success residual | − (pass-oriented offenses hurt more) | 0.02 |
| **W4** precipitation ≥ 2.5 mm vs none recorded | Turnovers-per-drive residual (both offenses) | + | 0.02 per drive |
| **W5** minimum temperature ≤ 0 °C vs ≥ 10 °C, × visitor from a warm home (home station latitude < 33°N) vs not, difference-in-differences | Visitor margin residual | − | 1.5 pt |
| **W6** maximum temperature ≥ 30 °C, × visitor from a cool home (latitude ≥ 40°N) vs not, difference-in-differences | Visitor margin residual | − | 1.5 pt |

## Family R: roof

| Test | Outcome | Predicted | Threshold |
|---|---|---|---|
| **R1** closed roof vs open-air games with mean wind < 4.5 m/s, no precipitation and minimum temperature ≥ 10 °C | Total-points residual | two-sided | 3 pt |

Closed-roof home games are few (99), and Syracuse, UTSA and UNLV are confounded with roof.

**Surface:** untestable. No surface data is held.

## Family E: circumstances of decisive events (box-score level)

| Test | Outcome | Predicted | Threshold |
|---|---|---|---|
| **E1** offense on short rest (≤ 6 days) vs 7–8 days | Sacks-per-dropback residual | + | 0.01 |
| **E2** offense whose previous game was in its season's top 10% of total plays vs other | Sacks-per-dropback residual | + | 0.01 |
| **E3** short rest vs 7–8 days | Turnovers-per-drive residual | + | 0.02 |
| **E4** offense facing a top-third pregame sack-rate defense: dropback-success residual of offenses with a bottom-third prior sacks-allowed rate minus offenses with a top-third rate | Dropback-success residual | − | 0.02 |

E4 asks whether protection weakness compounds against a strong rush beyond what the additive expectation already
includes.

## Family A: altitude (replication and mechanism)

- **A1, replication on the never-used 2026 season.**
  - Outcome: visitor margin residual. The gap model is fitted on 2016–2021, as before.
  - The comparison is defined as in the earlier test, with the classification fixed in advance: the same 11 home
    venues whose proxy station is at or above 1,200 m, against all other road games by visitors from below 600 m.
  - Prediction: negative.
  - **Power stated in advance:** about 20 qualifying games, giving a standard error near 3.5 points. A1 can show
    direction only. It cannot confirm a 3-point effect, and a null would not refute one.
  - **Reading rule:**
    - *Consistent* if the estimate is below 0.
    - *Strongly inconsistent* if the upper 95% bound is below −8 or the lower bound is above +2.
- **A2, mechanism on 2016–2025 (same games as before: not independent).**
  - Outcome: the visitor's late-game success rate (close-game fourth-quarter success) minus its whole-game success
    rate in the same game.
  - Contrast: altitude games minus other road games, low-elevation visitors only.
  - Prediction: negative (fatigue would show late). Threshold 0.03.
- **A3, mechanism.**
  - Outcome: visitor offensive plays minus its prior plays per game.
  - Contrast: altitude minus other road games, low-elevation visitors only.
  - Prediction: negative (slower pace). Threshold 2 plays.

A2 and A3 test whether the altitude pattern has a plausible physical signature. They are not independent
confirmation of A1.
