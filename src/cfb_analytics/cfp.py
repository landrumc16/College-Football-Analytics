"""Deterministic 10,000-season Monte Carlo CFP forecast.

Model approximation: where a conference's championship game is scheduled (``title_games``, see
``conference_title_games``) its winner is the champion; before the pairings are known, the top-two conference-win
finishers play a neutral-site title game. Conference-specific tiebreakers and committee judgment are not modeled. The five highest-ranked champions receive automatic bids,
then seven at-large teams. All twelve seeds follow simulated projected-win/rating
scores. Four highest seeds receive byes. Playoff games use neutral-site ratings.
"""
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from math import isfinite, sqrt
from random import Random
from .model import win_probability_from_rating_gap


CHAMPIONSHIP_WINDOW_DAYS = 3          # conference championship games: the Thursday-Saturday before selection day
SELECTION_DAYS = {2026: date(2026, 12, 6)}   # CFP selection day (cfp_selections.SELECTION_DAY); other seasons: none


def conference_title_games(games, conferences, selection_day):
    """Scheduled conference championship games: the one game per conference between two members played in the
    window ending on selection day (UTC kickoff date). Returns {conference: {game_id, home, away, winner}}; winner is
    None until the game is final. A conference with no game, or more than one candidate, is left to the
    approximation."""
    start, found = selection_day - timedelta(days=CHAMPIONSHIP_WINDOW_DAYS), defaultdict(list)
    for g in games:
        home, away, kickoff = g["home"], g["away"], g.get("start_date")
        conf = conferences.get(home)
        if not kickoff or conf in (None, "Independent") or conferences.get(away) != conf:
            continue
        day = datetime.fromisoformat(str(kickoff).replace("Z", "+00:00")).date()
        if not start <= day <= selection_day:
            continue
        winner = None
        if g.get("completed"):
            if g.get("home_score") is None or g.get("away_score") is None or g["home_score"] == g["away_score"]:
                continue
            winner = home if g["home_score"] > g["away_score"] else away
        found[conf].append({"game_id": g.get("game_id"), "home": home, "away": away, "winner": winner})
    return {conf: rows[0] for conf, rows in sorted(found.items()) if len(rows) == 1}


def simulate_cfp(teams, games, *, simulations=10000, seed=2026,
                 scale=18.0, home_edge=3.0, fcs_rating=-26.0,
                 winner_overrides=None, random_source=None, title_games=None):
    """teams: name -> {conference,rating,wins,conference_wins}.
    games: remaining {home,away,neutral_site} records.
    title_games: optional {conference: {home, away, winner}} from conference_title_games. A final title game fixes
    the champion; a scheduled one is played once as a remaining game and its winner is the champion.
    """
    if simulations <= 0:
        raise ValueError("simulations must be positive")
    if not teams:
        raise ValueError("at least one team is required")
    if scale <= 0:
        raise ValueError("probability scale must be positive")
    if len(teams) < 12:
        raise ValueError("CFP simulation requires at least 12 eligible teams")
    for name, team in teams.items():
        if not isinstance(team["rating"], (int, float)) or not isfinite(team["rating"]):
            raise ValueError(f"Invalid rating for {name}")
        for key in ("wins", "conference_wins"):
            value = team[key]
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"Invalid {key} for {name}")
        if team["conference"] != "Independent" and not team["conference"]:
            raise ValueError(f"Missing conference for {name}")
    title_games = title_games or {}
    for conf, tg in title_games.items():
        if any(teams.get(t, {}).get("conference") != conf for t in (tg["home"], tg["away"])):
            raise ValueError(f"Title game teams must be {conf} members")
        if tg.get("winner") not in (None, tg["home"], tg["away"]):
            raise ValueError(f"Invalid {conf} title game winner")
    title_pairs = {tuple(sorted((tg["home"], tg["away"]))): conf for conf, tg in title_games.items() if tg.get("winner") is None}
    # Optional scenario adapters leave every incumbent/default random draw intact.
    winner_overrides = winner_overrides or {}
    by_id = {str(g['game_id']): g for g in games if 'game_id' in g}
    if winner_overrides and len(by_id) != len(games):
        raise ValueError('Scenario games require unique identities')
    for game_id, winner in winner_overrides.items():
        g = by_id.get(str(game_id))
        if not g or g.get('completed') or winner not in (g['home'], g['away']):
            raise ValueError('Invalid or completed-game scenario override')
    rng = random_source if random_source is not None else Random(seed)
    names = sorted(teams)
    if len(names) != len(set(names)):
        raise ValueError("duplicate team names")
    conferences = defaultdict(list)
    for name in names:
        conf = teams[name]["conference"]
        if conf != "Independent":
            conferences[conf].append(name)
    # Static rating standardization; each season recomputes win standardization.
    rating_mean = sum(teams[n]["rating"] for n in names) / len(names)
    rating_std = sqrt(sum((teams[n]["rating"] - rating_mean)**2 for n in names) / len(names)) or 1
    rating_z = {n:(teams[n]["rating"]-rating_mean)/rating_std for n in names}
    prepared = []
    seen_games = set()
    for game in games:
        home, away = game["home"], game["away"]
        if home not in teams and away not in teams:
            # FCS-only games cannot affect modeled FBS standings; skip before
            # duplicate checks because their fixtures are outside CFP scope.
            continue
        matchup = tuple(sorted((home, away)))
        if matchup in seen_games:
            raise ValueError(f"Duplicate remaining matchup: {matchup}")
        seen_games.add(matchup)
        if home == away:
            raise ValueError("self-matchup in remaining schedule")
        gap = (teams[home]["rating"] if home in teams else fcs_rating) - (teams[away]["rating"] if away in teams else fcs_rating)
        if not game.get("neutral_site", False):
            gap += home_edge
        same_conf = home in teams and away in teams and teams[home]["conference"] == teams[away]["conference"] and teams[home]["conference"] != "Independent"
        prepared.append((home, away, win_probability_from_rating_gap(gap, scale), same_conf,
                         winner_overrides.get(str(game.get('game_id'))), title_pairs.pop(matchup, None)))
    if title_pairs:
        raise ValueError(f"Scheduled title games missing from the remaining schedule: {sorted(title_pairs.values())}")
    totals = defaultdict(Counter)
    conference_matchups = defaultdict(Counter)
    sum_wins = Counter()
    win_histograms = defaultdict(Counter)
    title_counts = Counter()
    seed_counts = defaultdict(Counter)
    for _ in range(simulations):
        wins = {n: teams[n]["wins"] for n in names}
        conf_wins = {n: teams[n]["conference_wins"] for n in names}
        decided = {conf: tg["winner"] for conf, tg in title_games.items() if tg.get("winner")}
        for home, away, p, same_conf, forced, title in prepared:
            drawn = home if rng.random() < p else away
            winner = forced or drawn
            if winner in wins:
                wins[winner] += 1
                if same_conf and not title:
                    conf_wins[winner] += 1
            if title:
                decided[title] = winner
        champions = []
        for conference, members in conferences.items():
            if conference in title_games:
                # The scheduled (or final) championship game decides the title; its win is already counted.
                tg = title_games[conference]
                conference_matchups[conference][tuple(sorted((tg["home"], tg["away"])))] += 1
                champion = decided[conference]
                champions.append(champion)
                totals[champion]["conference_title"] += 1
                continue
            # Model the two highest conference-win finishers in a neutral-site
            # championship. Ties for finalists are resolved by model rating,
            # then team name. Conference-specific tiebreakers are not modeled.
            finalists = sorted(members, key=lambda n: (-conf_wins[n], -teams[n]["rating"], n))[:2]
            if len(finalists) == 2:
                a, b = finalists
                conference_matchups[conference][tuple(sorted((a, b)))] += 1
                probability = win_probability_from_rating_gap(
                    teams[a]["rating"] - teams[b]["rating"], scale)
                champion = a if rng.random() < probability else b
            else:
                champion = finalists[0]
            champions.append(champion)
            totals[champion]["conference_title"] += 1
            # Conference title games count toward final wins and selection scores.
            if len(finalists) == 2:
                wins[champion] += 1
        for n in names:
            sum_wins[n] += wins[n]
            win_histograms[n][wins[n]] += 1
        mean = sum(wins.values()) / len(names)
        std = sqrt(sum((wins[n]-mean)**2 for n in names)/len(names)) or 1
        scores = {n: 0.5*(wins[n]-mean)/std + 0.5*rating_z[n] for n in names}
        automatic = sorted(champions, key=lambda n: (-scores[n], n))[:5]
        others = sorted((n for n in names if n not in automatic), key=lambda n: (-scores[n], n))
        field = sorted(automatic + others[:7], key=lambda n: (-scores[n], n))
        for i, n in enumerate(field):
            seed_counts[n][i + 1] += 1
            totals[n]["cfp_field"] += 1
            if i < 4:
                totals[n]["first_round_bye"] += 1
        if len(field) != 12:
            continue
        def game(a, b):
            p = win_probability_from_rating_gap(teams[a]["rating"]-teams[b]["rating"], scale)
            return a if rng.random() < p else b
        # Seeds 5-12, 6-11, 7-10, 8-9; winners play 4,3,2,1.
        round_one = [game(field[a-1],field[b-1]) for a,b in ((5,12),(6,11),(7,10),(8,9))]
        for n in field[:4] + round_one:
            totals[n]["quarterfinal"] += 1
        quarter = [game(field[a-1],n) for a,n in zip((4,3,2,1),round_one)]
        for n in quarter:
            totals[n]["semifinal"] += 1
        semis = [game(quarter[0],quarter[3]), game(quarter[1],quarter[2])]
        for n in semis:
            totals[n]["final"] += 1
        title_counts[game(*semis)] += 1
    def percentile_win(histogram, percentile):
        target = simulations * percentile
        count = 0
        for wins, occurrences in sorted(histogram.items()):
            count += occurrences
            if count >= target:
                return wins
        return max(histogram)

    return {
        "simulations": simulations, "seed": seed,
        "scenario": "current_model_probabilities",
        "methodology": ("Scheduled conference championship games decide those titles; otherwise neutral-site championship games between each conference's two leading conference-win teams, ties resolved by model rating. " if title_games else "Neutral-site championship games between each conference's two leading conference-win teams; ties resolved by model rating. ") + "Five highest-ranked champions plus seven at-large. Conference-specific qualification and tiebreak rules and CFP committee decisions not modeled.",
        "conference_championships": [
            {"conference": conference,
             "most_common_matchup": list(max(matchups, key=matchups.get)) if matchups else [],
             "matchup_probability": round(max(matchups.values()) / simulations, 4) if matchups else 0}
            for conference, matchups in sorted(conference_matchups.items())
        ],
        "teams": [
            {"team": n, "conference": teams[n]["conference"],
             "average_wins": round(sum_wins[n]/simulations, 3),
             "wins_p10": percentile_win(win_histograms[n], 0.10),
             "wins_p90": percentile_win(win_histograms[n], 0.90),
             "most_likely_seed": (max(seed_counts[n], key=lambda seed: (seed_counts[n][seed], -seed)) if seed_counts[n] else None),
             "average_seed_when_selected": (round(sum(seed * count for seed, count in seed_counts[n].items()) / sum(seed_counts[n].values()), 2) if seed_counts[n] else None),
             "bowl_eligible": round(sum(count for wins, count in win_histograms[n].items() if wins >= 6) / simulations, 4),
             **{k: round(totals[n][k]/simulations, 4) for k in ("conference_title","cfp_field","first_round_bye","quarterfinal","semifinal","final")},
             "national_title": round(title_counts[n]/simulations, 4)}
            for n in sorted(names, key=lambda n:(-title_counts[n],n))
        ],
    }
