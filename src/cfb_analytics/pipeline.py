"""End-to-end season model from a validated CFBD snapshot.

The frozen 2026 workbook roster supplies priors and conferences until a
season-specific preseason-prior feed is implemented. Unknown teams are treated
as FCS opponents, not silently added to the ranked FBS universe.
"""
import json
from pathlib import Path

from .cfp import CFP_SELECTION_RULES, SELECTION_DAYS, load_title_registry, simulate_cfp, verified_title_games
from .ingestion import IngestedGame
from .model import ModelSettings
from .predictions import predict
from .projections import ScheduledGame, project_season
from .rankings import rank_scores, explain_rank_scores
from .ratings import Game, Team, calculate_ratings


def build_season_report(snapshot: dict, roster: list[dict], settings=ModelSettings()) -> dict:
    season = snapshot["season"]
    games = [IngestedGame(**g) for g in snapshot["games"]]
    if any(g.season != season for g in games):
        raise ValueError("Snapshot contains games from a different season")
    if len({g.game_id for g in games}) != len(games):
        raise ValueError("Snapshot contains duplicate game ids")
    if any(g.completed and (g.home_score is None or g.away_score is None) for g in games):
        raise ValueError("Completed game missing score")
    # CFBD uses "Miami" for Miami (FL), while the baseline roster uses
    # "Miami (FL)". Resolve this verified alias before model calculations.
    aliases = {"Miami": "Miami (FL)", "App State": "Appalachian State",
               "Sam Houston": "Sam Houston State", "UL Monroe": "ULM"}
    games = [IngestedGame(**{**g.__dict__,
                           "home": aliases.get(g.home, g.home),
                           "away": aliases.get(g.away, g.away)}) for g in games]
    teams = [Team(t["name"], t["conference"], t["prior"]) for t in roster]
    if not teams:
        raise ValueError("Roster must contain teams")
    if any(g.home == g.away for g in games):
        raise ValueError("Snapshot contains a self-matchup")
    known = {t.name for t in teams}
    if snapshot.get("source") == "collegefootballdata.com/games":
        observed = {name for g in games for name in (g.home, g.away)}
        missing = sorted(known - observed)
        if missing:
            raise ValueError(f"FBS roster schools absent from CFBD games: {missing}")
    conferences = {t.name: t.conference for t in teams}
    completed = [
        Game(g.home, g.away, g.home_score, g.away_score, g.week)
        for g in games if g.completed
    ]
    ratings = calculate_ratings(teams, completed, settings)
    # Verified conference championship games (operations/conference-championships.json) decide those titles. They
    # are identified first so a completed championship game never counts as a regular-season conference win.
    # The registry describes the live CFBD schedule; frozen demos and other sources keep the incumbent rules.
    live = snapshot.get("source") == "collegefootballdata.com/games"
    registry, selection_day = (load_title_registry(season) if live else None), SELECTION_DAYS.get(season)
    title_games, title_issues = verified_title_games(
        [{"game_id": g.game_id, "home": g.home, "away": g.away, "start_date": g.start_date, "completed": g.completed,
          "home_score": g.home_score, "away_score": g.away_score, "neutral_site": g.neutral_site}
         for g in games if g.home in known and g.away in known],
        conferences, registry, selection_day) if registry else ({}, [])
    title_ids = {tg["game_id"] for tg in title_games.values()}
    selection_rules = CFP_SELECTION_RULES.get(season) if registry else None
    conference_wins = {name: 0 for name in known}
    for g in games:
        if not g.completed or g.home not in known or g.away not in known or g.game_id in title_ids:
            continue
        if (conferences[g.home] == conferences[g.away] and
                conferences[g.home] != "Independent"):
            winner = g.home if g.home_score > g.away_score else g.away
            conference_wins[winner] += 1
    projections = project_season(
        {t.name: (t.conference, ratings[t.name].adaptive_rating,
                  ratings[t.name].wins, conference_wins[t.name]) for t in teams},
        # A verified championship game is not a regular-season conference game (amendment A2); a neutral-site game
        # carries no home-field edge (amendment A3).
        [ScheduledGame(g.home, g.away, g.completed, False if g.game_id in title_ids else None, neutral=bool(g.neutral_site))
         for g in games],
        home_field_advantage=settings.home_field_advantage,
        win_probability_scale=settings.win_probability_scale,
        fcs_rating=settings.fcs_opponent_rating,
    )
    order = rank_scores([
        (t.name, projections[t.name].projected_wins,
         ratings[t.name].adaptive_rating, index + 4)
        for index, t in enumerate(teams)
    ])
    ranking_drivers = {item['team']: item for item in explain_rank_scores([
        (t.name, projections[t.name].projected_wins,
         ratings[t.name].adaptive_rating, index + 4)
        for index, t in enumerate(teams)
    ])}
    ranking = [
        {"rank": index + 1, "team": name, "rank_score": score,
         "ranking_explanation": ranking_drivers[name],
         "rating": ratings[name].adaptive_rating,
         "wins": ratings[name].wins,
         "losses": ratings[name].losses,
         "projected_wins": projections[name].projected_wins,
         "projected_conference_wins": projections[name].projected_conference_wins}
        for index, (name, score) in enumerate(order)
    ]
    predictions = []
    for g in games:
        if g.completed:
            continue
        home_rating = ratings[g.home].adaptive_rating if g.home in known else settings.fcs_opponent_rating
        away_rating = ratings[g.away].adaptive_rating if g.away in known else settings.fcs_opponent_rating
        result = predict(g.home, g.away, home_rating, away_rating,
                         neutral=g.neutral_site,
                         home_field_advantage=settings.home_field_advantage,
                         model_scale=settings.win_probability_scale)
        predictions.append({
            "game_id": g.game_id, "week": g.week, "home": g.home, "away": g.away,
            "neutral_site": g.neutral_site, "predicted_winner": result.winner,
            "home_margin": result.home_margin,
            "home_win_probability": result.model_home_probability,
            "confidence": result.confidence,
        })
    cfp = simulate_cfp(
        {t.name: {"conference": t.conference,
                  "rating": ratings[t.name].adaptive_rating,
                  "wins": ratings[t.name].wins,
                  "conference_wins": conference_wins[t.name]} for t in teams},
        [{"home": g.home, "away": g.away, "neutral_site": g.neutral_site}
         for g in games if not g.completed]
        + [{"home": tg["home"], "away": tg["away"], "neutral_site": tg["unscheduled"]["neutral_site"]}
           for tg in title_games.values() if tg.get("unscheduled")],
        scale=settings.win_probability_scale,
        home_edge=settings.home_field_advantage,
        fcs_rating=settings.fcs_opponent_rating,
        title_games=title_games,
        selection_rules=selection_rules,
    )
    if registry:
        cfp["title_game_verification"] = {
            "source": "operations/conference-championships.json",
            "verified": sorted(title_games), "issues": title_issues,
            "note": "Each verified championship game is played once; only its two participants can win the title. "
                    "A simulated probability of 0 is not mathematical elimination."}
    # Deterministic projected field, distinct from Monte Carlo field odds.
    by_conference = {}
    for t in teams:
        if t.conference == "Independent":
            continue
        by_conference.setdefault(t.conference, []).append(t.name)
    ranking_index = {name: i for i, (name, _) in enumerate(order)}
    championship_matchups = []
    projected_champions = []
    for conference, members in sorted(by_conference.items()):
        finalists = sorted(members, key=lambda name: (
            -projections[name].projected_conference_wins, ranking_index[name], name))[:2]
        scheduled = title_games.get(conference)
        if scheduled:
            # The actual championship game: its winner, or the higher-rated finalist while it is unplayed.
            first, second = scheduled["home"], scheduled["away"]
            champion = scheduled["winner"] or min((first, second), key=lambda name: (-ratings[name].adaptive_rating, name))
            championship_matchups.append({"conference": conference, "first": first, "second": second,
                                          "projected_champion": champion, "scheduled": True,
                                          "final": scheduled["winner"] is not None})
        elif len(finalists) == 2:
            first, second = finalists
            # Most likely winner of the neutral-site title game.
            champion = min(finalists, key=lambda name: (-ratings[name].adaptive_rating, name))
            championship_matchups.append({
                "conference": conference, "first": first, "second": second,
                "projected_champion": champion,
            })
        else:
            champion = finalists[0]
        projected_champions.append(champion)
    projected_champions.sort(key=lambda name: ranking_index[name])
    if len(projected_champions) < 5:
        raise ValueError("Projected CFP field requires at least five eligible conference champions")
    if len(known) < 12:
        raise ValueError("Projected CFP field requires at least twelve eligible teams")
    if selection_rules:
        # Official 2026 rules applied to the model ranking (not the committee's).
        ranked = [name for name, _ in order]
        auto_bids = [c for c in projected_champions if conferences[c] in selection_rules["power_conferences"]]
        auto_bids += [n for n in ranked if conferences[n] in selection_rules["group_conferences"]][:1]
        independent = selection_rules["ranked_independent"]
        if independent in ranked[:selection_rules["ranked_independent_top"]] and independent not in auto_bids:
            auto_bids.append(independent)
        at_large = [name for name in ranked if name not in auto_bids][:selection_rules["field_size"] - len(auto_bids)]
        rule_text = ("Official 2026 CFP rules applied to the model ranking: ACC, Big Ten, Big 12 and SEC champions, the "
                     "highest-ranked American, Conference USA, MAC, Mountain West, Pac-12 or Sun Belt team and Notre Dame "
                     "if in the top 12 receive automatic bids; the rest at-large; committee selections not modeled.")
    else:
        auto_bids = projected_champions[:5]
        at_large = [name for name, _ in order if name not in auto_bids][:7]
        rule_text = "Five highest-ranked champions and seven at-large; conference-specific rules and committee selections not modeled."
    field = sorted(auto_bids + at_large, key=lambda name: ranking_index[name])
    projected_bracket = {
        "methodology": ("Verified scheduled conference championship games decide those titles (higher-rated team favored until final); otherwise projected top-two conference finishers play a neutral-site title game, with the higher-rated finalist favored. " if title_games else "Projected top-two conference finishers play a neutral-site title game, with the higher-rated finalist favored. ") + rule_text,
        "conference_championships": championship_matchups,
        "seeds": [
            {"seed": i + 1, "team": name, "conference": conferences[name],
             "bid": "automatic" if name in auto_bids else "at_large",
             "bye": i < 4}
            for i, name in enumerate(field)
        ],
        "first_round": [{"home_seed": a, "away_seed": b,
                         "home": field[a-1], "away": field[b-1]}
                        for a, b in ((5, 12), (6, 11), (7, 10), (8, 9))],
    }
    conference_records = {t.name: {"wins": 0, "losses": 0} for t in teams}
    for g in games:
        if not g.completed or g.home not in known or g.away not in known or g.game_id in title_ids:
            continue
        if conferences[g.home] == conferences[g.away] and conferences[g.home] != "Independent":
            winner = g.home if g.home_score > g.away_score else g.away
            loser = g.away if winner == g.home else g.home
            conference_records[winner]["wins"] += 1
            conference_records[loser]["losses"] += 1
    odds = {row["team"]: row for row in cfp["teams"]}
    conference_standings = {}
    for t in teams:
        conference_standings.setdefault(t.conference, []).append({
            "team": t.name, "conference": t.conference,
            "conference_wins": conference_records[t.name]["wins"],
            "conference_losses": conference_records[t.name]["losses"],
            "wins": ratings[t.name].wins, "losses": ratings[t.name].losses,
            "rating": ratings[t.name].adaptive_rating,
            "projected_wins": projections[t.name].projected_wins,
            "projected_conference_wins": projections[t.name].projected_conference_wins,
            "conference_title_odds": odds[t.name]["conference_title"],
            "cfp_odds": odds[t.name]["cfp_field"],
        })
    for rows in conference_standings.values():
        rows.sort(key=lambda r: (-r["conference_wins"], r["conference_losses"], -r["rating"], r["team"]))
    conference_strength = sorted(
        [{"conference": conf, "teams": len(rows),
          "average_rating": round(sum(r["rating"] for r in rows) / len(rows), 3),
          "best_team": max(rows, key=lambda r: r["rating"])["team"]}
         for conf, rows in conference_standings.items()],
        key=lambda r: -r["average_rating"],
    )
    return {
        "model_metadata": {
            "model_id": "workbook_2026_baseline",
            "model_status": "incumbent_not_v3_promoted",
            "prediction_scale": settings.win_probability_scale,
            "home_field_advantage": settings.home_field_advantage,
            "historical_study": "retrospective_research_only",
        },
        "conference_standings": conference_standings,
        "conference_strength": conference_strength,
        "cfp": cfp,
        "projected_bracket": projected_bracket,
        "season": season, "source": snapshot.get("source"),
        "retrieved_at": snapshot.get("retrieved_at"),
        "data_changed_at": snapshot.get("data_changed_at", snapshot.get("retrieved_at")),
        "summary": {"teams": len(teams), "completed_games": len(completed),
                    "upcoming_games": len(predictions)},
        "schedule": [
            {"game_id": g.game_id, "week": g.week, "home": g.home,
             "away": g.away, "neutral_site": g.neutral_site,
             "completed": g.completed, "home_score": g.home_score,
             "away_score": g.away_score}
            for g in games if g.home in known or g.away in known
        ],
        "rankings": ranking, "predictions": predictions,
    }


def run_snapshot(snapshot_path: Path, roster_path: Path, output_path: Path):
    snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))
    roster = json.loads(roster_path.read_text(encoding="utf-8"))
    report = build_season_report(snapshot, roster)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    temp = output_path.with_suffix(output_path.suffix + ".tmp")
    try:
        temp.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        temp.replace(output_path)
    finally:
        temp.unlink(missing_ok=True)
    return report


def _has_verified_pregame_provenance(game: dict, forecast: dict) -> bool:
    """Exclude historical forecasts unless publication demonstrably preceded kickoff."""
    from datetime import datetime, timezone
    def aware(value):
        if not isinstance(value, str):
            return None
        try:
            timestamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
            return timestamp.astimezone(timezone.utc) if timestamp.tzinfo else None
        except ValueError:
            return None
    published = aware(forecast.get("forecast_recorded_at"))
    kickoff = aware(game.get("start_date"))
    return published is not None and kickoff is not None and published < kickoff


def build_performance_against_expectations(snapshot: dict, roster: list[dict],
                                           history: dict) -> dict:
    """Only score completed games with an archived, previously published forecast."""
    aliases = {"Miami": "Miami (FL)", "App State": "Appalachian State",
               "Sam Houston": "Sam Houston State", "UL Monroe": "ULM"}
    known = {t["name"] for t in roster}
    performance = {name: {"actual_wins": 0, "expected_wins": 0.0,
                          "games_with_forecasts": 0, "wins_above_expected": None}
                   for name in known}
    # Only unique completed fixtures contribute to program performance.
    # A duplicate or conflicting final result must not inflate wins.
    unique_games = {}
    conflicting = set()
    for g in snapshot["games"]:
        key = str(g["game_id"])
        previous = unique_games.get(key)
        if previous is None or (g.get("completed") and not previous.get("completed")):
            unique_games[key] = g
        elif g.get("completed") and previous.get("completed"):
            if any(g.get(field) != previous.get(field)
                   for field in ("home", "away", "home_score", "away_score")):
                conflicting.add(key)
    for key, g in unique_games.items():
        if key in conflicting:
            continue
        if not g["completed"] or g["home_score"] is None or g["away_score"] is None:
            continue
        forecast = history.get(str(g["game_id"]))
        if not forecast or not _has_verified_pregame_provenance(g, forecast):
            continue
        home = aliases.get(g["home"], g["home"])
        away = aliases.get(g["away"], g["away"])
        if (forecast.get("home") != home or forecast.get("away") != away):
            continue
        probability = forecast.get("home_win_probability")
        if isinstance(probability, bool) or not isinstance(probability, (float, int)) or not 0 <= probability <= 1:
            continue
        for team, expected, won in (
            (home, probability, g["home_score"] > g["away_score"]),
            (away, 1 - probability, g["away_score"] > g["home_score"]),
        ):
            if team in performance:
                row = performance[team]
                row["games_with_forecasts"] += 1
                row["expected_wins"] += expected
                row["actual_wins"] += int(won)
    for row in performance.values():
        if row["games_with_forecasts"]:
            row["expected_wins"] = round(row["expected_wins"], 3)
            row["wins_above_expected"] = round(
                row["actual_wins"] - row["expected_wins"], 3)
    return performance


def build_prediction_accuracy(snapshot: dict, history: dict, eligible_teams: set[str] | None = None) -> dict:
    """Evaluate verified archived pregame forecasts, never retrospective estimates."""
    import math
    from .forecast_ledger import aware_utc, ALIASES
    games = correct = eligible_completed = home_wins = 0
    brier_total = log_total = margin_abs_total = 0.0
    margin_games = 0
    bins = [{"count": 0, "predicted_total": 0.0, "actual_total": 0.0}
            for _ in range(5)]
    # A provider may repeat a fixture. Prefer a completed row over an earlier
    # pending row, and reject conflicting completed results rather than choosing
    # whichever happens to appear first.
    unique_games = {}
    conflicting_ids = set()
    for game in snapshot["games"]:
        key = str(game["game_id"])
        previous = unique_games.get(key)
        if previous is None:
            unique_games[key] = game
        elif game.get("completed") and previous.get("completed"):
            fields = ("home", "away", "home_score", "away_score")
            if any(previous.get(field) != game.get(field) for field in fields):
                conflicting_ids.add(key)
        elif game.get("completed"):
            unique_games[key] = game
    for game_id, game in unique_games.items():
        if game_id in conflicting_ids:
            continue
        if not game["completed"] or game["home_score"] is None or game["away_score"] is None:
            continue
        if game["home_score"] == game["away_score"]:
            continue
        home = ALIASES.get(game["home"], game["home"])
        away = ALIASES.get(game["away"], game["away"])
        if eligible_teams is not None and (home not in eligible_teams or away not in eligible_teams):
            continue
        eligible_completed += 1
        forecast = history.get(str(game["game_id"]))
        if not forecast or not _has_verified_pregame_provenance(game, forecast):
            continue
        home = ALIASES.get(game["home"], game["home"])
        away = ALIASES.get(game["away"], game["away"])
        if eligible_teams is not None and (home not in eligible_teams or away not in eligible_teams):
            continue
        probability = forecast.get("home_win_probability")
        if (forecast.get("home") != home or forecast.get("away") != away
                or isinstance(probability, bool)
                or not isinstance(probability, (float, int))
                or not math.isfinite(probability) or not 0 <= probability <= 1):
            continue
        outcome = int(game["home_score"] > game["away_score"])
        games += 1
        home_wins += outcome
        correct += int((probability >= 0.5) == bool(outcome))
        brier_total += (probability - outcome) ** 2
        clipped = min(max(probability, 1e-15), 1 - 1e-15)
        log_total -= outcome * math.log(clipped) + (1 - outcome) * math.log(1 - clipped)
        bucket = bins[min(int(probability * 5), 4)]
        bucket["count"] += 1
        bucket["predicted_total"] += probability
        bucket["actual_total"] += outcome
        margin = forecast.get("home_margin")
        if isinstance(margin, (int, float)) and not isinstance(margin, bool) and math.isfinite(margin):
            margin_abs_total += abs(margin - (game["home_score"] - game["away_score"]))
            margin_games += 1
    calibration = [
        {"range": f"{i * 20}-{(i + 1) * 20}%", "games": b["count"],
         "mean_predicted": round(b["predicted_total"] / b["count"], 4) if b["count"] else None,
         "actual_home_win_rate": round(b["actual_total"] / b["count"], 4) if b["count"] else None}
        for i, b in enumerate(bins)
    ]
    # Keep a compact weekly scorecard from the same verified, deduplicated
    # game population; never treat a retrospective prediction as pregame.
    weekly = {}
    for game_id, game in unique_games.items():
        if game_id in conflicting_ids or not game.get("completed"):
            continue
        hs, aw = game.get("home_score"), game.get("away_score")
        if hs is None or aw is None or hs == aw:
            continue
        home = ALIASES.get(game["home"], game["home"])
        away = ALIASES.get(game["away"], game["away"])
        if eligible_teams is not None and (home not in eligible_teams or away not in eligible_teams):
            continue
        forecast = history.get(game_id)
        if not forecast or not _has_verified_pregame_provenance(game, forecast):
            continue
        probability = forecast.get("home_win_probability")
        if (forecast.get("home") != home or forecast.get("away") != away
                or isinstance(probability, bool) or not isinstance(probability, (int, float))
                or not math.isfinite(probability) or not 0 <= probability <= 1):
            continue
        week = game.get("week")
        if isinstance(week, bool) or not isinstance(week, int):
            continue
        bucket = weekly.setdefault(week, {"week": week, "games_evaluated": 0,
                                          "correct_winners": 0, "brier_sum": 0.0})
        outcome = int(hs > aw)
        bucket["games_evaluated"] += 1
        bucket["correct_winners"] += int((probability >= 0.5) == bool(outcome))
        bucket["brier_sum"] += (probability - outcome) ** 2
    weekly_scorecard = [
        {"week": row["week"], "games_evaluated": row["games_evaluated"],
         "correct_winners": row["correct_winners"],
         "winner_accuracy": round(row["correct_winners"] / row["games_evaluated"], 4),
         "brier_score": round(row["brier_sum"] / row["games_evaluated"], 4)}
        for _, row in sorted(weekly.items())
    ]
    # Same-game neutral baseline: always predicts a 50% home-win chance.
    # A 0.5 tie selects the home team, matching the incumbent accuracy cutoff.
    neutral_baseline = {"games": games,
                        "winner_accuracy": round(home_wins / games, 4) if games else None,
                        "brier_score": 0.25 if games else None,
                        "log_loss": round(math.log(2), 4) if games else None,
                        "description": "50/50 probability on the identical archived games"}
    return {"weekly_scorecard": weekly_scorecard,
            "neutral_baseline": neutral_baseline,
            "games_evaluated": games, "eligible_completed_games": eligible_completed,
            "forecast_coverage": round(games / eligible_completed, 4) if eligible_completed else None,
            "correct_winners": correct,
            "winner_accuracy": round(correct / games, 4) if games else None,
            "brier_score": round(brier_total / games, 4) if games else None,
            "log_loss": round(log_total / games, 4) if games else None,
            "margin_mae": round(margin_abs_total / margin_games, 3) if margin_games else None,
            "margin_games": margin_games, "calibration": calibration,
            "evaluation_scope": "archived_pregame_fbs_vs_fbs" if eligible_teams is not None
                                else "archived_pregame_all_eligible"}
