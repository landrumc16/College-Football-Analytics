# Q-001 preregistration (written 2026-12-14 shortly after 02:02 UTC, before any result was computed)

Question: is a team's close-game run share stable from one season to the next under an unchanged head coach, or is
most season-to-season variation noise?

Data: research/v8/team-games/<season>.json.gz, FBS vs FBS, has_plays, >=30 run+dropback plays, REGULAR SEASON ONLY
(R-POST excluded). Season 2025 excluded entirely (R-2025-W6-14 game-level results are reserved; excluding the whole
season avoids partial-season bias). Pairs therefore: 2016->17 ... 2023->24. No 2026 pairs (they would need 2025).
Close = final margin within 8 (same definition as research/v10/identity/game_situations.py).
Head coach unchanged: V6 foundation, season s and s+1 both unambiguous dominant coach and s+1
same_dominant_coach_as_prior_season = true. Changed-coach pairs reported as a contrast.

Primary measures (same-HC pairs with >=3 close games in both seasons):
 M1 r_close: Pearson r between close-game run share in s and s+1.
 M2 noise share of the season-to-season change: E[sampling var of difference] / var(observed differences), where
    sampling var of a season's close mean = (pooled within-team-season game-level variance of close-game run share) / n_close.
 M3 predictive comparison: r(all-game run share in s, close share in s+1) vs r(close share s, close share s+1).

Hypothesis H (stable preference): r_close >= 0.5 AND M2 <= 0.5.
Decision rule:
 - supported   : r_close >= 0.5 and M2 <= 0.5
 - contradicted: M2 > 0.5 (most season-to-season variation is noise) and r_close < 0.5
 - mixed       : any other combination
Operational reading (decided in advance): if M3 all->close r >= close->close r, the full-season run share is the better
identity indicator and close-game percentiles from 3-7 games should not stand alone as identity.
Bootstrap 95% CIs (2000 reps, seed 20261214, resampling pairs).
