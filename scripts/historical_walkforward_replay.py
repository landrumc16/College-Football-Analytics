"""Labelled historical walk-forward replay of the incumbent rating and prediction method, 2016-2025 (research only).

RETROSPECTIVE REPLAY, not a pregame forecast: computed in December 2026 from archived results. No forecast was published
for these games by this application.

For every week W of each regular season, the incumbent's own functions (ratings.calculate_ratings, predictions.predict,
default ModelSettings) rate the FBS teams from games played before week W, and week W's games are predicted and scored.

Information availability. The 2026 preseason priors combined last season's rating with talent, returning production
and coaching change. Point-in-time values of those inputs are not archived for 2016-2025, so two pre-declared variants
are reported:
  - results_only: every FBS prior is 0; ratings learn only from the season's results (no outside information);
  - carry_over: prior = 0.9847 + 0.4569 x the team's final regular-season rating of the previous season in this
    replay (the workbook's prior formula with the unavailable inputs left out). The two coefficients were fitted by
    the workbook on 2016-2025, so this variant is partly in-sample and flatters itself; 2016 has no previous season
    and is a burn-in season, never scored.

Samples. Regular season only (bowl and CFP games are never read). 2025 stops after week 5: weeks 6-14 are the reserved
R-2025-W6-14 sample. No parameter is fitted or tuned here.

  PYTHONPATH=src python scripts/historical_walkforward_replay.py
"""
from __future__ import annotations

import gzip
import hashlib
import json
import math
import statistics
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

from cfb_analytics.model import ModelSettings
from cfb_analytics.predictions import predict
from cfb_analytics.ratings import Game, Team, calculate_ratings

ROOT = Path(__file__).resolve().parents[1]
GAMES = ROOT / "research/v8/team-games"
MEMBERSHIP = ROOT / "research/v8/fbs-membership.json"
OUT = ROOT / "research/retrospective/historical-walkforward-2016-2025"
SEASONS = range(2016, 2026)
LAST_WEEK = {2025: 5}                      # R-2025-W6-14 is reserved
PRIOR_INTERCEPT, PRIOR_WEIGHT = 0.9847, 0.4569
BIG_MISS = 28.0                            # two touchdowns beyond a 14-point typical error; fixed before scoring
LABEL = ("RETROSPECTIVE REPLAY, not a pregame forecast: computed in December 2026 from archived results with the "
         "incumbent's rating and prediction functions, using only games played before each week")
S = ModelSettings()


def load_season(season):
    rows = json.loads(gzip.decompress((GAMES / f"{season}.json.gz").read_bytes()))["rows"]
    games, explain = {}, defaultdict(dict)
    for r in rows:
        if r["season_type"] != "regular" or r["week"] > LAST_WEEK.get(season, 99):
            continue
        gid = r["game_id"]
        off = r.get("off") or {}
        explain[gid][r["team"]] = {"turnovers": off.get("turnovers"), "plays": off.get("plays")}
        if gid in games:
            continue
        if r["site"] == "away":
            home, away, hs, as_ = r["opp"], r["team"], r["pa"], r["pf"]
        else:
            home, away, hs, as_ = r["team"], r["opp"], r["pf"], r["pa"]
        games[gid] = {"game_id": gid, "week": r["week"], "date": r["date"], "home": home, "away": away,
                      "home_score": hs, "away_score": as_, "neutral": r["site"] == "neutral"}
    return sorted(games.values(), key=lambda g: (g["week"], g["date"], g["game_id"])), explain


def replay(variant, membership):
    rows, previous_final = [], {}
    for season in SEASONS:
        fbs = membership[str(season)]
        priors = {t: 0.0 for t in fbs}
        if variant == "carry_over":
            priors = {t: PRIOR_INTERCEPT + PRIOR_WEIGHT * previous_final.get(t, S.new_team_rating) for t in fbs}
        teams = [Team(t, c, priors[t]) for t, c in sorted(fbs.items())]
        games, explain = load_season(season)
        played = []
        for week in sorted({g["week"] for g in games}):
            ratings = calculate_ratings(teams, played, S)
            rate = lambda t: ratings[t].adaptive_rating if t in ratings else S.fcs_opponent_rating
            games_played = lambda t: ratings[t].games if t in ratings else None
            for g in (x for x in games if x["week"] == week):
                if g["home_score"] == g["away_score"] or (variant == "carry_over" and season == SEASONS[0]):
                    continue
                p = predict(g["home"], g["away"], rate(g["home"]), rate(g["away"]), neutral=g["neutral"])
                actual = g["home_score"] - g["away_score"]
                ex = explain[g["game_id"]]
                to = [ex.get(t, {}).get("turnovers") for t in (g["home"], g["away"])]
                rows.append({"season": season, "week": week, "game_id": g["game_id"], "home": g["home"], "away": g["away"],
                             "neutral": g["neutral"], "fbs_vs_fbs": g["home"] in fbs and g["away"] in fbs,
                             "home_margin": round(p.home_margin, 2), "home_win_probability": round(p.model_home_probability, 4),
                             "actual_home_margin": actual, "home_won": actual > 0,
                             "games_before": min(n for n in (games_played(g["home"]), games_played(g["away"])) if n is not None),
                             "turnover_margin_home": (to[1] - to[0]) if None not in to else None})
            played += [Game(g["home"], g["away"], g["home_score"], g["away_score"], g["week"]) for g in games if g["week"] == week]
        final = calculate_ratings(teams, played, S)
        previous_final = {t: r.adaptive_rating for t, r in final.items()}
    return rows


def metrics(rows):
    if not rows:
        return {"games": 0}
    n = len(rows)
    err = [r["home_margin"] - r["actual_home_margin"] for r in rows]
    eps = 1e-9
    brier = sum((r["home_win_probability"] - r["home_won"]) ** 2 for r in rows) / n
    base = sum(r["home_won"] for r in rows) / n
    return {"games": n,
            "winner_accuracy": round(sum((r["home_win_probability"] >= .5) == r["home_won"] for r in rows) / n, 4),
            "margin_mae": round(sum(abs(e) for e in err) / n, 2), "margin_bias": round(sum(err) / n, 2),
            "margin_rmse": round(math.sqrt(sum(e * e for e in err) / n), 2),
            "brier_score": round(brier, 4),
            "brier_skill_vs_home_rate": round(1 - brier / (base * (1 - base)), 4) if 0 < base < 1 else None,
            "log_loss": round(-sum(math.log(max(eps, r["home_win_probability"] if r["home_won"] else 1 - r["home_win_probability"])) for r in rows) / n, 4)}


def calibration(rows):
    bins = defaultdict(list)
    for r in rows:
        p = max(r["home_win_probability"], 1 - r["home_win_probability"])
        bins[min(9, int(p * 10))].append(r["home_won"] == (r["home_win_probability"] >= .5))
    return [{"favourite_probability": f"{b / 10:.1f}-{(b + 1) / 10:.1f}", "games": len(v),
             "favourite_won": round(sum(v) / len(v), 4)} for b, v in sorted(bins.items())]


def big_misses(rows):
    """Explanatory, not pregame: what large errors have in common. Turnovers are observed after kickoff."""
    big = [r for r in rows if abs(r["home_margin"] - r["actual_home_margin"]) >= BIG_MISS]
    def share(sel, pool):
        pool = [r for r in pool if sel(r) is not None]
        return round(sum(1 for r in pool if sel(r)) / len(pool), 4) if pool else None
    to = lambda r: (None if r["turnover_margin_home"] is None else
                    abs(r["turnover_margin_home"]) >= 3)
    early = lambda r: r["games_before"] < 3
    sign = lambda r: (None if r["turnover_margin_home"] is None or r["turnover_margin_home"] == 0 else
                      (r["turnover_margin_home"] > 0) == (r["actual_home_margin"] > r["home_margin"]))
    return {"threshold_points": BIG_MISS, "games": len(big), "share_of_games": round(len(big) / len(rows), 4),
            "turnover_margin_3_plus": {"big_misses": share(to, big), "all_games": share(to, rows)},
            "turnovers_favoured_the_side_that_beat_the_prediction": {"big_misses": share(sign, big), "all_games": share(sign, rows)},
            "a_team_with_fewer_than_3_games": {"big_misses": share(early, big), "all_games": share(early, rows)},
            "season_2020": {"big_misses": share(lambda r: r["season"] == 2020, big), "all_games": share(lambda r: r["season"] == 2020, rows)},
            "neutral_site": {"big_misses": share(lambda r: r["neutral"], big), "all_games": share(lambda r: r["neutral"], rows)},
            "note": "Explanatory only: turnover margins are observed after kickoff and cannot be used before a game."}


def summarize(rows):
    fbs = [r for r in rows if r["fbs_vs_fbs"]]
    by_season = {str(s): metrics([r for r in fbs if r["season"] == s]) for s in SEASONS}
    phase = {"weeks_1_3": [r for r in fbs if r["week"] <= 3], "weeks_4_8": [r for r in fbs if 4 <= r["week"] <= 8],
             "weeks_9_plus": [r for r in fbs if r["week"] >= 9]}
    return {"fbs_vs_fbs": metrics(fbs), "all_games_including_fcs": metrics(rows),
            "by_season": {k: v for k, v in by_season.items() if v["games"]},
            "by_phase": {k: metrics(v) for k, v in phase.items()},
            "eras": {"2017_2019": metrics([r for r in fbs if 2017 <= r["season"] <= 2019]), "2020": metrics([r for r in fbs if r["season"] == 2020]),
                     "2021_2023": metrics([r for r in fbs if 2021 <= r["season"] <= 2023]),
                     "2024_2025_expanded_playoff_era": metrics([r for r in fbs if r["season"] >= 2024])},
            "calibration": calibration(fbs), "large_errors": big_misses(fbs)}


def main():
    membership = json.loads(MEMBERSHIP.read_bytes())
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    variants = {v: replay(v, membership) for v in ("results_only", "carry_over")}
    doc = {"label": LABEL, "kind": "retrospective_replay", "authentic_pregame": False,
           "generated_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
           "method": __doc__.strip().split("\n\n")[1:4],
           "samples": {"seasons": "2016-2024 regular season; 2025 weeks 1-5", "excluded": ["all bowl and CFP games", "2025 weeks 6-14 (R-2025-W6-14)", "2026 and later"],
                       "fitted_or_tuned": "nothing", "carry_over_burn_in": 2016},
           "inputs_sha256": {str(p.relative_to(ROOT)): sha(p) for p in [MEMBERSHIP, *sorted(GAMES.glob("*.json.gz"))]},
           "engine_sha256": {p: sha(ROOT / p) for p in ("src/cfb_analytics/ratings.py", "src/cfb_analytics/model.py", "src/cfb_analytics/predictions.py")},
           "variants": {v: summarize(rows) for v, rows in variants.items()},
           # Like for like: the same FBS-vs-FBS games (2017 onward; carry_over has no 2016).
           "paired_2017_2025": {v: metrics([r for r in rows if r["fbs_vs_fbs"] and r["season"] >= 2017]) for v, rows in variants.items()}}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    (OUT.with_suffix(".json")).write_text(json.dumps(doc, indent=1) + "\n")
    print(json.dumps({v: {k: d[k] for k in ("fbs_vs_fbs", "by_phase", "eras")} for v, d in doc["variants"].items()}, indent=1))


if __name__ == "__main__":
    main()
