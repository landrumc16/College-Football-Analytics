# Q-007 preregistration (written 2026-12-15 ~04:20 UTC and pushed before any result was computed)

Question: was Iowa's 2026 fall in close-game run share a choice, or forced by game state and opponents?

Data (retained only; no web, no CFBD): research/v8/team-games 2024 and 2026, REGULAR SEASON ONLY (Iowa's 2026 CFP game
is R-POST and excluded); 2025 never loaded (R-2025-W6-14). FBS-vs-FBS team-games with plays and >= 30 run+dropback.
Run share = rush / (rush + db).

Why not close games alone: Iowa has 3 close games (final margin within 8) in each season (C-20261214T0202Z-Q-001), too
few to separate choice from circumstance. The primary test therefore uses all of Iowa's regular-season FBS games with
a game-state and opponent adjustment; close games are reported descriptively.

Expected run share (league-wide, fitted separately for 2024 and 2026 on every FBS team-game): OLS of game run share on
final margin (capped at +/-28), opponent's season rushing success allowed and opponent's season dropback success
allowed (regular season, FBS games). Iowa residual = actual - expected, per game.

Quantities (2026 minus 2024, Iowa game means): D_raw (actual), D_exp (expected), D_resid = D_raw - D_exp.
95% CIs: 2000 bootstrap resamples of Iowa's games within each season, seed 20261215 (expected values held fixed).

Decision rule (H = the fall was a choice, not forced):
 - inconclusive : D_raw CI includes 0 (no reliable fall over all games)
 - supported    : D_resid CI excludes 0 (negative) AND |D_exp| <= 0.5 * |D_raw|
 - contradicted : |D_exp| >= 0.5 * |D_raw| AND D_resid CI includes 0
 - mixed        : any other outcome
Descriptive: the same quantities for close games (|margin| <= 8) and for games Iowa led by more than 8; Iowa's league
rank of mean residual in each season.
