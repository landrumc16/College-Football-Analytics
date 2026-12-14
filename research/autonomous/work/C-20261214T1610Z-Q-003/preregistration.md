# Q-003 preregistration (written 2026-12-14 ~16:11 UTC; pushed to research/journal before any result was computed)

Question: why does defensive run quality barely change when the head coach changes - is it more closely tied to
personnel (blue-chip share, roster retention) than to staff?

Data (retained only; no web, no CFBD): research/v8/team-games 2016-2024 REGULAR SEASON ONLY (R-POST); 2025 excluded
(R-2025-W6-14). research/v6/foundation.json.gz for coaching continuity, recruiting class blue-chip share and
roster retention. Returning DEFENSIVE production is not held (returning-<season>.json is offense only): [U].

Measures per team-season (FBS vs FBS games with plays; teams with >= 6 such games):
 def_rush_q : 100 - percentile of opponent-adjusted rushing success allowed
              (allowed rate - mean of opponents' offensive rush success + league mean), so high = good run defense.
 def_pass_q : same for dropback success allowed (contrast, descriptive).
 tempo      : portability_study.season_table secs_per_play_gs percentile (positive control: known to move with coach).
 blue4      : four-class blue-chip share, classes s-3..s, weighted by class size (needs all four classes -> s >= 2019).
 retained   : roster retained_share_of_prior_roster (whole roster; not defense-specific).
Sample: seasons s with s-1 present, unambiguous coach in s, and change (consecutive_observed_seasons == 1) or
continuity (same_dominant_coach_as_prior_season).

H1 (staff-independent persistence): lag-1 r(def_rush_q s-1, s) under change is not materially lower than under
continuity: D = r_cont - r_change < 0.10 and its 95% CI includes 0. (Seasons 2017-2024.)
H2 (personnel tie): seasons 2019-2024, OLS y = a + b*prior. Adding the change indicator gives dR2_change; adding
blue4 + retained gives dR2_personnel. H2 holds if dR2_personnel > dR2_change and the blue4 coefficient CI > 0.
Verdict: supported if H1 and H2 hold; contradicted if both fail; mixed if exactly one holds.
Positive control: the same D for tempo should be clearly positive; if it is not, the method cannot detect staff
effects and the verdict is reported as inconclusive.
Uncertainty: 2000-rep team-clustered bootstrap, seed 20261214.
