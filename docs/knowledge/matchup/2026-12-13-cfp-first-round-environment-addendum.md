# CFP first round: pregame environment addendum (written 2026-12-13, before any kickoff)

**What this is**
- A dated addendum to the archived pregame assessments in `2026-12-13-cfp-first-round-pregame.md`. That archive is
  in PR #213 and **is not modified here**.
- It applies the historical context research (PR #214 and the continued study) to the four first-round games, using
  only information knowable before kickoff.
- **It changes no probability, margin or range.** No environmental adjustment has been validated, so none is applied.

Data: `research/v10/matchup/cfp-first-round-environment.json`, produced by `cfp_first_round_environment.py`.

**Climatology, not a forecast.** The weather figures are NOAA observations from the venue's proxy station:
- the same kickoff window;
- December 12–26 of 2016–2024;
- 135 windows per venue.

No archived or live forecast is held. This environment cannot reach the National Weather Service.

| Game (kickoff) | Local / visitor body clock | Travel | Venue elevation | Rest (visitor / host) | December kickoff-window climatology |
|---|---|---|---|---|---|
| Indiana at BYU (Fri 01:00 UTC) | 6:00 pm MST / 8:00 pm EST | 2,145 km, 2 zones west | **1,417 m** (stadium, verified) against Indiana's ~250 m | 13.0 / 20.2 days | Median min temp −1.7 °C (10% of windows −6.7 °C or colder); median wind 1.8 m/s; strong wind in 9% |
| Iowa at Tennessee (Sat noon ET) | 12:00 pm EST / 11:00 am CST | 921 km, 1 zone east | ~296 m | 22.0 / 20.7 | Median min 7.2 °C; wind 2.7 m/s; strong wind in 11%; heavy rain in 4% |
| Boise State at Texas (Sat 2:30 pm CT) | 2:30 pm CST / 1:30 pm MST | 2,213 km, 1 zone east | ~146 m (Boise ~860 m) | 14.8 / 14.0 | Median min 17.2 °C; wind 4.1 m/s; strong wind in 15% |
| Texas Tech at Miami (Sat 7:30 pm ET) | 7:30 pm EST / 6:30 pm CST | 2,248 km, 1 zone east | ~1 m (Lubbock ~990 m) | 15.0 / 14.3 | Median min 22.8 °C; wind 3.0 m/s; strong wind in 4% |

## What the historical research says about these conditions

**1. Altitude: Indiana at BYU. A watch item, not an adjustment.**
- Across all high-elevation venues, low-elevation visitors have under-performed the rating gap by about 3–4 points:
  - 2016–2021: −3.1;
  - 2022–2025: −3.8;
  - unseen 2026: −5.2 on 20 games (95% CI −10.7 to +1.5).
- That is not established. It fails the multiple-testing rule, and 2026 can show only direction.
- **At BYU specifically**, low-elevation visitors in 2016–2025 show no deficit: mean visitor residual 0.0 over 23
  games.
  - 2026 home games against Baylor, Notre Dame and Iowa State went against the visitor; Arizona State did not.
  - That is 4 games: too few to read.
- The venue-specific history and the pooled pattern disagree. **Honest reading:** this is a possible headwind for
  Indiana of unknown size, possibly zero, and it is not reflected in our numbers.
- Two further details:
  - **Rest:** BYU has had a week more than Indiana.
  - **Body clock:** the late-evening kickoff falls at 8 pm on Indiana's home clock, which is not an early-clock
    disadvantage. The time-zone hypotheses are untested at the needed power.

**2. Weather: wind is the only component with a consistent historical sign, and it is small.**
- Each m/s of mean wind is associated with about 0.4 fewer total points and slightly lower dropback success, with
  the same sign in both periods. It falls below the preregistered practical threshold and fails correction.
- Typical December winds at these venues (2–4 m/s) imply well under 2 points of total.
- A strong-wind evening would matter more for the totals than for the winner. That is relevant to Iowa–Tennessee,
  whose public total (36.5) is already the round's lowest.
- **Cold:** no historical effect was found for cold weather in general, or for warm-climate visitors in the cold.
  Provo's sub-freezing median is therefore context only.
- **Rain:** precipitation showed no link to turnovers.

**3. Travel and time zones.**
- The three eastward trips are one hour each. No visitor faces the 2+ zone eastward early kickoff that H2a tested.
- These conditions are untested at adequate power, not shown to be harmless.

**4. Unknown before kickoff**
- Actual game-day weather.
- Playing surfaces and their condition.
- Injury availability.
- Travel arrangements.
- Any player opt-outs.

## Post-game checks (fixed now, evaluated after the games)

1. Observed game-window weather at each venue: wind, temperature, precipitation. Is it within the climatological
   range above?
2. **Indiana at BYU**
   - Indiana's margin residual against the archived expectation (BYU by 0.5).
   - Indiana's late-game success compared with its whole-game success.
   - Indiana's plays compared with its season average.

   These are the altitude mechanism measures (A2, A3). One game is an anecdote, never evidence.
3. **Iowa at Tennessee**
   - If mean wind is 6.7 m/s or more, compare total points and dropback success with the archived expectations.

These checks inform the case record only. They do not count as confirmation of any hypothesis; 2027 is reserved
for that (`research/v10/SAMPLE-LEDGER.md`).
