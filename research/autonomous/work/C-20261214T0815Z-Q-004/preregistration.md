# Q-004 preregistration (written 2026-12-14 08:16 UTC and pushed to research/journal before any result was computed)

Question: do the lasting-cohort tenure gains (published: ppd +13.0, passing +12.7, rushing +9.0 percentile excess by
tenure year 4) exceed what selection on early performance alone would produce?

Data (retained only; no web, no CFBD): research/v8/team-games 2016-2024, REGULAR SEASON ONLY (R-POST);
2025 excluded entirely (R-2025-W6-14). Offensive opponent-adjusted percentiles from
portability_study.season_table restricted to regular-season games (ppd_adj, pass_sr_adj, rush_sr_adj).
Coaching continuity from research/v6/foundation.json.gz. Regular-season win percentage from team-games.
rho_k = all-program lag-k correlation of each percentile, 2016-2024 regular-season tables.
Excess_k = pct(start+k-1) - (50 + rho_k * (pct(start-1) - 50)), k = 1..4.

Observed: tenure starts 2016-2021 (unambiguous, tenure year 1, prior season in tables) so year 4 <= 2024.
Lasted = tenure reached year 4 (tenure_year == k in each following season). Observed statistic O = mean year-4 excess
of lasted tenures.

Selection model: logistic regression, fitted on the observed tenure starts, of lasted on ppd excess years 1-3 and
regular-season win percentage years 1-3 (the information available when retention decisions are made).

Null (no coach-specific trajectory): every program window (team, s0), s0 = 2017..2021, s0 NOT a tenure start, with
percentiles in s0-1..s0+3. Each window's excess vector is computed the same way; its survival weight is the fitted
model's probability given its own ppd excess years 1-3 and win pct years 1-3. Null statistic N = survival-weighted
mean year-4 excess. Selection gain G = O - N.

Uncertainty: 2000-rep bootstrap, seed 20261214, resampling teams (clusters) for tenures and windows jointly, refitting
the selection model in each replicate.

Decision rule (primary measure: ppd_adj year 4):
 - supported    : 95% CI of G has lower bound > 0 (gains exceed selection)
 - contradicted : CI of G includes 0 AND N >= 0.5 * O (selection explains at least half)
 - inconclusive : any other outcome
Passing and rushing: same statistics, descriptive, no verdict. Years 1-3 reported descriptively.
Sensitivity fixed in advance: (a) null windows including tenure-start windows; (b) selection model on ppd excess only.
Known limitation stated in advance: defense is not modelled in selection (season_table gives offense only); selection
on unmodelled factors (defense, recruiting, buyouts) is not captured, which would make N too small.
