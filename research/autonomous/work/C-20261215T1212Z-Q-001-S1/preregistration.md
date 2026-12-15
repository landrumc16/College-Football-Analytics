# C-20261214T0202Z-Q-001-S1 preregistration (pushed before any result was computed; commit time is authoritative)

Question: does a shrinkage estimate of run-share identity (close-game share pulled toward full-season share by
close-game count) predict next-season close-game share better than either raw measure?

Data and sample: exactly the same-coach pairs of C-20261214T0202Z-Q-001, built with that cycle's own stability.py
functions (load_games, load_coaching, season): regular-season FBS-vs-FBS team-games with plays and >= 30 run+dropback,
close = final margin within 8, same unambiguous head coach in s and s+1, >= 3 close games in both seasons; pairs
2016->17 ... 2023->24 (2025 never used: R-2025-W6-14; postseason excluded: R-POST).

Predictors of close-game share in s+1, all computed from season-s data only:
 close_s, all_s, and shrink_s = w * close_s + (1 - w) * all_s with w = n_close / (n_close + k).
 k = sigma2_w / tau2, where sigma2_w is the pooled within-team-season game-level variance of close-game run share
 (as in Q-001) and tau2 = var(close_s - all_s) - mean(sigma2_w / n_close) across all team-seasons used (floored at a
 small positive value). k is computed once from season-s team-seasons and never from s+1 outcomes.

Primary: r(shrink_s, close_s+1) - r(all_s, close_s+1) (all_s was the better raw predictor in Q-001).
Uncertainty: team-clustered bootstrap, 2000 reps, seed 20261215; k is recomputed in each replicate.
Decision rule:
 - supported    : 95% CI of the primary difference has lower bound > 0
 - contradicted : 95% CI upper bound < 0 (shrinkage predicts worse than the full-season share)
 - inconclusive : CI includes 0
Descriptive: r(shrink) - r(close); root-mean-square error of each predictor after a linear calibration fitted on the
same pairs; the value of k and the implied weight on close-game share at 3, 5 and 7 close games.
