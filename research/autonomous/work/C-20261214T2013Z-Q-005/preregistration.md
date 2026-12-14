# Q-005 preregistration (written 2026-12-14 20:13 UTC and pushed before any result was computed)

Question: after a coaching change moves tempo sharply in year 1, does the new tempo persist in year 2, or partly revert?

Data (retained only; no web, no CFBD): research/v8/team-games 2016-2024, REGULAR SEASON ONLY (R-POST); 2025 never
loaded (R-2025-W6-14). Tempo = game-state-adjusted seconds per play percentile (secs_per_play_gs_pct) from
portability_study.season_table restricted to regular-season games. Coaching from research/v6/foundation.json.gz.

Change group: tenure starts s0 = 2017..2023 (unambiguous, consecutive_observed_seasons == 1), the same coach
unambiguous in s0+1 (tenure year 2), tempo percentile present in s0-1, s0, s0+1.
Comparison group: same-coach seasons s0 (unambiguous, tenure year >= 2) with the same coach unambiguous in s0+1.
Sharp move: |pct(s0) - pct(s0-1)| >= 25 percentile points (fixed in advance).
D1 = pct(s0) - pct(s0-1); D2 = pct(s0+1) - pct(s0-1).

Model, fitted separately on sharp movers in each group (OLS): D2 = a + beta * D1 + g * (pct(s0-1) - 50).
beta = share of the year-1 move still present in year 2 (1 = full persistence, 0 = full reversion).
Uncertainty: team-clustered bootstrap, 2000 reps, seed 20261214; beta difference (change - comparison) from the same
replicates.

Decision rule (H = the new tempo persists):
 - supported    : beta_change 95% CI lower bound >= 0.5 AND (beta_change - beta_comparison) CI lower bound > 0
 - contradicted : beta_change 95% CI upper bound < 0.5 (more than half of the move reverts)
 - mixed        : any other outcome
 - suspended    : fewer than 25 sharp-moving tenure starts
Descriptive (no verdict): mean |D1| and mean D2/D1 sign agreement in each group; the same model with a 15-point threshold.
