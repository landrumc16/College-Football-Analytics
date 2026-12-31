"""Historical validation of incremental (provisional) recalculation, 2017-2025 (research only).

Owner decision (2026-12-30): one unreported game should not stop ratings and forecasts from updating. Before the
provisional path is activated, this replay asks whether recalculating WITHOUT one unreported game is closer to the
full-information ratings than the alternative actually used today: keeping the previous ratings (no recalculation).

For sampled weeks W of each regular season, with the incumbent's own functions (ratings.calculate_ratings,
predictions.predict, default ModelSettings, the carry_over prior of historical_walkforward_replay.py):
  full        - ratings from every game through week W;
  stale       - ratings through week W-1 (what is published today while a game is unreported);
  provisional - ratings through week W with one sampled week-W game left out.
Each is used to forecast week W+1's FBS-vs-FBS games. Measured: how far each forecast is from the full-information
forecast, and its error against the actual result.

Acceptance criteria, fixed before the run:
  1. provisional is closer to full than stale in at least 90% of sampled omissions (mean |margin difference|);
  2. provisional's mean absolute error against actual results is no worse than stale's;
  3. once the missing result is added, the recalculation equals full exactly (deterministic).

Samples: regular season only; 2016 is the carry_over burn-in; 2025 uses weeks 1-5 only (R-2025-W6-14 is reserved).
No parameter is fitted or tuned.

  PYTHONPATH=src python scripts/incremental_recalculation_validation.py
"""
from __future__ import annotations

import json
import random
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from historical_walkforward_replay import (LAST_WEEK, MEMBERSHIP, PRIOR_INTERCEPT, PRIOR_WEIGHT, S,  # noqa: E402
                                           load_season)
from cfb_analytics.predictions import predict  # noqa: E402
from cfb_analytics.ratings import Game, Team, calculate_ratings  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "research/retrospective/incremental-recalculation-2017-2025.json"
SEASONS = range(2016, 2026)
WEEKS = tuple(range(3, 14))       # every week W with a scorable W+1 (2025: W <= 4, inside weeks 1-5)
OMISSIONS = 6                         # sampled unreported games per week
SEED = 20261230


def as_game(g):
    return Game(g["home"], g["away"], g["home_score"], g["away_score"], g["week"])


def forecast(ratings, fbs, games):
    rate = lambda t: ratings[t].adaptive_rating if t in ratings else S.fcs_opponent_rating
    return {g["game_id"]: predict(g["home"], g["away"], rate(g["home"]), rate(g["away"]), neutral=g["neutral"]).home_margin
            for g in games}


def main():
    membership = json.loads(MEMBERSHIP.read_bytes())
    rng = random.Random(SEED)
    cases, previous_final, deterministic = [], {}, True
    for season in SEASONS:
        fbs = membership[str(season)]
        priors = {t: PRIOR_INTERCEPT + PRIOR_WEIGHT * previous_final.get(t, S.new_team_rating) for t in fbs}
        teams = [Team(t, c, priors[t]) for t, c in sorted(fbs.items())]
        games, _ = load_season(season)
        if season > SEASONS[0]:
            for week in WEEKS:
                if week + 1 > LAST_WEEK.get(season, 99):
                    continue
                before = [as_game(g) for g in games if g["week"] < week]
                this = [g for g in games if g["week"] == week and g["home_score"] != g["away_score"]]
                nxt = [g for g in games if g["week"] == week + 1 and g["home"] in fbs and g["away"] in fbs
                       and g["home_score"] != g["away_score"]]
                if not this or not nxt:
                    continue
                full_r = calculate_ratings(teams, before + [as_game(g) for g in this], S)
                full = forecast(full_r, fbs, nxt)
                stale = forecast(calculate_ratings(teams, before, S), fbs, nxt)
                candidates = [g for g in this if g["home"] in fbs or g["away"] in fbs]
                for missing in rng.sample(candidates, min(OMISSIONS, len(candidates))):
                    kept = [as_game(g) for g in this if g["game_id"] != missing["game_id"]]
                    prov = forecast(calculate_ratings(teams, before + kept, S), fbs, nxt)
                    if missing is candidates[0]:
                        # Criterion 3: adding the missing result back reproduces the full ratings exactly.
                        again = forecast(calculate_ratings(teams, before + kept + [as_game(missing)], S), fbs, nxt)
                        deterministic &= all(abs(again[k] - full[k]) < 1e-9 for k in full) or again == full
                    actual = {g["game_id"]: g["home_score"] - g["away_score"] for g in nxt}
                    # Games next week involving a team of the missing game feel the omission most.
                    touched = {missing["home"], missing["away"]}
                    near = [g["game_id"] for g in nxt if g["home"] in touched or g["away"] in touched]
                    mean = lambda f, ids: statistics.fmean(f(k) for k in ids) if ids else None
                    ids = list(full)
                    cases.append({
                        "season": season, "week": week, "missing_game": missing["game_id"], "next_week_games": len(ids),
                        "provisional_vs_full": round(mean(lambda k: abs(prov[k] - full[k]), ids), 4),
                        "stale_vs_full": round(mean(lambda k: abs(stale[k] - full[k]), ids), 4),
                        "provisional_vs_full_affected_teams": None if not near else round(mean(lambda k: abs(prov[k] - full[k]), near), 4),
                        "stale_vs_full_affected_teams": None if not near else round(mean(lambda k: abs(stale[k] - full[k]), near), 4),
                        "mae_full": round(mean(lambda k: abs(full[k] - actual[k]), ids), 4),
                        "mae_provisional": round(mean(lambda k: abs(prov[k] - actual[k]), ids), 4),
                        "mae_stale": round(mean(lambda k: abs(stale[k] - actual[k]), ids), 4)})
        final = calculate_ratings(teams, [as_game(g) for g in games], S)
        previous_final = {t: r.adaptive_rating for t, r in final.items()}
    closer = sum(c["provisional_vs_full"] < c["stale_vs_full"] for c in cases) / len(cases)
    avg = lambda k: round(statistics.fmean(c[k] for c in cases), 4)
    near = [c for c in cases if c["provisional_vs_full_affected_teams"] is not None]
    results = {
        "cases": len(cases), "provisional_closer_to_full_share": round(closer, 4),
        "mean_abs_margin_difference_from_full": {"provisional": avg("provisional_vs_full"), "stale": avg("stale_vs_full")},
        "affected_teams_mean_abs_margin_difference_from_full": {
            "cases": len(near),
            "provisional": round(statistics.fmean(c["provisional_vs_full_affected_teams"] for c in near), 4) if near else None,
            "stale": round(statistics.fmean(c["stale_vs_full_affected_teams"] for c in near), 4) if near else None},
        "mae_against_actual": {"full": avg("mae_full"), "provisional": avg("mae_provisional"), "stale": avg("mae_stale")},
        "missing_result_added_reproduces_full": deterministic}
    criteria = {"1_provisional_closer_in_90_percent": closer >= 0.90,
                "2_provisional_mae_no_worse_than_stale": results["mae_against_actual"]["provisional"] <= results["mae_against_actual"]["stale"],
                "3_deterministic_recovery": deterministic}
    doc = {"label": "RETROSPECTIVE REPLAY, research only: incremental recalculation validation with the incumbent's functions",
           "generated_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
           "method": __doc__.strip().split("\n\n")[1:4], "seed": SEED, "sampled_weeks": list(WEEKS),
           "omissions_per_week": OMISSIONS, "results": results, "criteria": criteria, "passed": all(criteria.values()),
           "cases": cases}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(doc, indent=1) + "\n")
    print(json.dumps({k: doc[k] for k in ("results", "criteria", "passed")}, indent=1))


if __name__ == "__main__":
    main()
