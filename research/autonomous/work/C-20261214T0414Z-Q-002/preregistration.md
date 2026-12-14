# Q-002 preregistration (written 2026-12-14 04:15 UTC, before any result was computed)

Question: is the year-1 offensive decline after a head-coach change explained by lower returning production rather
than by the coaching change itself?

Data (retained only, no web, no CFBD): research/v6/foundation.json.gz (coaching continuity), research/v8/team-games
(regular season only, R-POST excluded), data/knowledge/acquired/returning-<season>.json (CFBD-derived returning
production, percentPPA = share of prior-season offensive PPA returning). 2025 excluded entirely (R-2025-W6-14), so
target seasons are 2017-2024 with prior seasons 2016-2023. 2026 has no returning-production file and its prior is 2025.

Outcome: regular-season, opponent-adjusted offensive points-per-drive percentile, computed with the existing
portability_study.season_table method restricted to regular-season games (the published adjusted-identity table
includes postseason games, so it is not used for fitting).

Sample: team-seasons s with an observed prior season s-1, unambiguous dominant head coach in s, returning production
for s, and either a change (consecutive_observed_seasons == 1) or continuity (same_dominant_coach_as_prior_season).

Models (OLS, team-clustered bootstrap 2000 reps, seed 20261214):
 M0: ppd_pct(s) = a + b*ppd_pct(s-1) + d0*change
 M1: ppd_pct(s) = a + b*ppd_pct(s-1) + c*returning_pct(s) + d1*change
Also reported: mean returning production for change vs continuity seasons.

Decision rule (H = the decline is explained by returning production):
 - inconclusive : d0's 95% CI includes 0 (no decline to explain in this sample)
 - supported    : |d1| <= 0.5*|d0| and d1's CI includes 0
 - contradicted : |d1| >= 0.75*|d0| and d1's CI excludes 0 (same sign as d0)
 - mixed        : any other outcome
Secondary (descriptive, no verdict): the same models for regular-season adjusted passing success percentile.
Interpretive caution fixed in advance: returning production is measured after departures, some of which a coaching
change may cause; controlling for it can absorb part of a genuine coaching effect (mediator, not only confounder).
