"""Deterministic 10,000-season Monte Carlo CFP forecast.

Model approximation: where a conference's championship game is verified (``title_games``, see
``verified_title_games`` and operations/conference-championships.json) its winner is the champion; otherwise the
top-two conference-win finishers play a neutral-site title game. Conference-specific tiebreakers and committee
judgment are not modeled. Automatic bids: by default (2024-25 rule) the five highest-ranked champions; with
``selection_rules`` (2026: CFP_SELECTION_RULES) the ACC, Big Ten, Big 12 and SEC champions, the highest-ranked team
from the other six conferences and Notre Dame if ranked in the top 12. Remaining places are at-large. "Ranked" means
the simulated projected-win/rating score, not the committee's ranking. All twelve seeds follow that score (straight
seeding); the four highest seeds receive byes. Playoff games use neutral-site ratings.
"""
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
import json
from math import isfinite, sqrt
from pathlib import Path
from random import Random
from .model import win_probability_from_rating_gap


CHAMPIONSHIP_WINDOW_DAYS = 3          # conference championship games: the Thursday-Saturday before selection day
SELECTION_DAYS = {2026: date(2026, 12, 6)}   # CFP selection day (cfp_selections.SELECTION_DAY); other seasons: none
REGISTRY = Path(__file__).resolve().parents[2] / 'operations' / 'conference-championships.json'
# Group automatic bid, 2026-27 season: "The highest-ranked team from the American, Conference USA, MAC, Mountain West,
# Pac-12 or Sun Belt — regardless of whether its a conference champion or not — will also get an automatic bid"
# (NCAA.com, "How the College Football Playoff works", updated Aug 27, 2026; read Dec 3, 2026). The CFP's own protocol
# page is behind bot protection and could not be read; the alternative "champion" reading is evaluated alongside.
GROUP_BID_SOURCE = {
    'url': 'https://www.ncaa.com/news/football/article/2026-08-11/how-college-football-playoff-works-schedule-selections-rankings-byes-and-more',
    'season': '2026-27', 'read_at': '2026-12-03',
    'interpretation': 'highest-ranked team from the six group conferences, conference champion or not',
}
# Official 2026-27 CFP selection rules (NCAA.com, "How the College Football Playoff works", 2026-08-11).
CFP_SELECTION_RULES = {2026: {
    'power_conferences': ['ACC', 'Big 12', 'Big Ten', 'SEC'],
    'group_conferences': ['American', 'Conference USA', 'MAC', 'Mountain West', 'Pac-12', 'Sun Belt'],
    'ranked_independent': 'Notre Dame', 'ranked_independent_top': 12, 'field_size': 12,
}, 2027: {
    # 24-team format, 2027-28 through 2031-32 (CFP announcement Nov. 9, 2026, as published by NCAA.com Nov. 10, 2026:
    # https://www.ncaa.com/news/football/article/2026-11-10/college-football-playoff-expand-24-teams-2027-28-season).
    # Stated: ACC, Big Ten, Big 12 and SEC champions; the highest-ranked team from the six group conferences; the 19
    # highest-ranked remaining teams; seeds 1-8 have byes and host second-round games on campus; seeds 9-16 host
    # 9-24, 10-23, ..., 16-17; quarterfinals and semifinals at the six bowl partners. No independent provision is stated.
    # See CFP_FORMAT_UNCONFIRMED for what the announcement leaves open.
    'power_conferences': ['ACC', 'Big 12', 'Big Ten', 'SEC'],
    'group_conferences': ['American', 'Conference USA', 'MAC', 'Mountain West', 'Pac-12', 'Sun Belt'],
    'ranked_independent': None, 'ranked_independent_top': 0, 'field_size': 24, 'byes': 8, 'campus_rounds': 2,
}}
# Assumptions the 2027 model makes where the published announcement is silent. Each is shown with 2027 outputs and must
# be replaced by the official rule when the CFP publishes it (the CFP's own format page could not be read: bot protection).
CFP_FORMAT_UNCONFIRMED = {2027: [
    "Seeding: straight by ranking (as in 2025-26); the announcement does not say how seeds 1-24 are assigned.",
    "Second round: fixed bracket, seed 1 hosts the 16-17 winner, 2 hosts 15-18, ... 8 hosts 9-24; not stated.",
    "Quarterfinals and semifinals: fixed bracket by seed line (1-8, 4-5, 2-7, 3-6), no reseeding; bowl assignments "
    "not stated.",
    "Conference champions: each conference will determine its process (details to be announced); the model keeps "
    "verified championship games where recorded and otherwise a game between the two leading conference-win teams.",
    "Dates: only the end of the regular season (Nov. 27, 2027), the CFP starting the first full week of December and "
    "the title game (Jan. 24, 2028, New Orleans) are stated; selection day and round dates are not.",
]}


def bracket_rules(selection_rules):
    """Field size, number of byes and number of campus rounds; the 12-team values when the rules do not say."""
    rules = selection_rules or {}
    return rules.get('field_size', 12), rules.get('byes', 4), rules.get('campus_rounds', 1 if selection_rules else 0)


# Bracket stage reached, by the number of teams still alive in it.
ROUND_KEYS = {16: 'second_round', 8: 'quarterfinal', 4: 'semifinal', 2: 'final'}
IMPACT_MIN_SEASONS = 200          # conditional shares need at least this many simulated seasons with that result
IMPACT_MIN_CHANGE = 0.02           # effects smaller than two percentage points are not listed
IMPACT_MIN_Z = 3.0                 # ... nor any not clearly larger than simulation noise (three standard errors)
IMPACT_METHOD = ("Conditional shares from the same simulated seasons: among seasons in which this game went each way, the "
                 "share in which a team made the field (or earned a bye). Every other game is still simulated by the model, "
                 "and selection uses the model's ranking score, not the committee's ranking. Shares carry simulation noise "
                 "(an effect is listed only when at least two percentage points and three standard errors).")


def _clear_effect(p_home, p_away, n_home, n_away):
    """A difference in conditional shares that is both material and clearly larger than simulation noise."""
    error = sqrt(p_home * (1 - p_home) / n_home + p_away * (1 - p_away) / n_away)
    return abs(p_home - p_away) >= IMPACT_MIN_CHANGE and abs(p_home - p_away) >= IMPACT_MIN_Z * error


def load_title_registry(season, path=REGISTRY):
    """The verified championship games for a season, or None when none are recorded."""
    try:
        doc = json.loads(Path(path).read_text(encoding='utf-8'))
    except FileNotFoundError:
        return None
    return doc if doc.get('season') == season else None


def verified_title_games(games, conferences, registry, selection_day):
    """Title games from the verified registry, each matched to exactly one scheduled game between its two named
    conference members. Returns ({conference: {game_id, home, away, winner}}, issues). Nothing is inferred: an entry
    that does not match is reported and its conference keeps the standings approximation; a same-conference game in
    the championship window that the registry does not name is reported and treated as an ordinary game."""
    issues, found = [], {}
    for entry in (registry or {}).get('games', []):
        conf, pair = entry['conference'], {entry['home'], entry['away']}
        if any(conferences.get(t) != conf for t in pair):
            issues.append(f"{conf}: {entry['away']} at {entry['home']} are not both {conf} members in the roster")
            continue
        matches = [g for g in games if {g['home'], g['away']} == pair
                   and (g.get('start_date') or '')[:10] == entry.get('kickoff_utc', '')[:10]]
        if not matches and any({g['home'], g['away']} == pair and not g.get('completed') for g in games):
            issues.append(f"{conf}: the verified championship game is not in the schedule snapshot and the two teams "
                          "still meet on another date; not simulated")
            continue
        if not matches:
            # The participants are known: simulate the verified game itself rather than inferring another one.
            issues.append(f"{conf}: {entry['away']} at {entry['home']} is not in the schedule snapshot; simulated from "
                          "the verified registry")
            found[conf] = {'game_id': f"verified:{conf}", 'home': entry['home'], 'away': entry['away'], 'winner': None,
                           'unscheduled': {'neutral_site': bool(entry['neutral_site']), 'start_date': entry.get('kickoff_utc')}}
            continue
        if len(matches) > 1:
            issues.append(f"{conf}: {len(matches)} scheduled games match the verified championship game; not used")
            continue
        g = matches[0]
        if 'neutral_site' in g and bool(g['neutral_site']) != bool(entry['neutral_site']):
            issues.append(f"{conf}: schedule neutral-site flag disagrees with the official site ({entry['site']})")
        winner = None
        if g.get('completed'):
            if g.get('home_score') is None or g.get('away_score') is None or g['home_score'] == g['away_score']:
                issues.append(f"{conf}: completed championship game has no decisive score")
                continue
            winner = g['home'] if g['home_score'] > g['away_score'] else g['away']
        found[conf] = {'game_id': g.get('game_id'), 'home': g['home'], 'away': g['away'], 'winner': winner}
    if selection_day:
        for conf, candidate in conference_title_games(games, conferences, selection_day).items():
            if conf not in found and conf not in {e['conference'] for e in (registry or {}).get('games', [])}:
                issues.append(f"{conf}: same-conference game {candidate['away']} at {candidate['home']} in the "
                              "championship window is not a verified championship game; treated as an ordinary game")
    return found, issues


def conference_title_games(games, conferences, selection_day):
    """Cross-check only (never decisive): the one game per conference between two members played in the window
    ending on selection day (UTC kickoff date). Returns {conference: {game_id, home, away, winner}}; a conference with
    no game, or more than one candidate, is omitted. verified_title_games uses it to report unregistered candidates."""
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
                 winner_overrides=None, random_source=None, title_games=None,
                 selection_rules=None, official_field=None):
    """teams: name -> {conference,rating,wins,conference_wins}.
    games: remaining {home,away,neutral_site} records.
    title_games: optional {conference: {home, away, winner}} from conference_title_games. A final title game fixes
    the champion; a scheduled one is played once as a remaining game and its winner is the champion.
    selection_rules: optional CFP_SELECTION_RULES entry; None keeps the incumbent five-highest-champions rule.
    official_field: optional {"seeds": [12 team names in seed order], "automatic": [names]} from the committee's official
    selections (cfp_selections). Once announced, the field and seeds are facts: every simulated season plays the bracket
    from them with the unchanged game model (same probabilities, first-round home edge and neutral later rounds) and the
    same random draws, instead of selecting and seeding its own field from model scores.
    """
    if simulations <= 0:
        raise ValueError("simulations must be positive")
    if not teams:
        raise ValueError("at least one team is required")
    if scale <= 0:
        raise ValueError("probability scale must be positive")
    field_size, byes, campus_rounds = bracket_rules(selection_rules)
    if len(teams) < field_size:
        raise ValueError(f"CFP simulation requires at least {field_size} eligible teams")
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
    if official_field is not None:
        official_seeds = list(official_field["seeds"])
        official_automatic = set(official_field.get("automatic") or ())
        if len(official_seeds) != field_size or len(set(official_seeds)) != field_size \
                or any(n not in teams for n in official_seeds) or not official_automatic <= set(official_seeds):
            raise ValueError(f"official_field must name {field_size} distinct modeled teams in seed order")
    if selection_rules:
        power, group = set(selection_rules["power_conferences"]), set(selection_rules["group_conferences"])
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
    # Group-bid sensitivity (2026): the field under the alternative "highest-ranked group champion" reading, chosen from
    # the same simulated season. It draws no random numbers, so the published simulation is unchanged.
    alternative_field = Counter()
    # Game impacts (2026 rules): which remaining result each simulated season drew, joined with that season's field. Pure
    # bookkeeping on the same draws (no random numbers), so every published probability is unchanged.
    outcome_counts = Counter()
    outcome_field = defaultdict(Counter)
    outcome_bye = defaultdict(Counter)
    for _ in range(simulations):
        results = []
        wins = {n: teams[n]["wins"] for n in names}
        conf_wins = {n: teams[n]["conference_wins"] for n in names}
        decided = {conf: tg["winner"] for conf, tg in title_games.items() if tg.get("winner")}
        for home, away, p, same_conf, forced, title in prepared:
            drawn = home if rng.random() < p else away
            winner = forced or drawn
            results.append(winner)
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
        if selection_rules:
            ranked = sorted(names, key=lambda n: (-scores[n], n))
            automatic = [c for c in champions if teams[c]["conference"] in power]
            group_teams = [n for n in ranked if teams[n]["conference"] in group]
            if group_teams:
                automatic.append(group_teams[0])          # highest-ranked, champion or not
            independent = selection_rules.get("ranked_independent")
            if independent in ranked[:selection_rules["ranked_independent_top"]] and independent not in automatic:
                automatic.append(independent)
            others = [n for n in ranked if n not in automatic]
            field = sorted(automatic + others[:selection_rules["field_size"] - len(automatic)], key=lambda n: (-scores[n], n))
            alternative = [c for c in champions if teams[c]["conference"] in power]
            alternative += [n for n in ranked if teams[n]["conference"] in group and n in champions][:1]
            if independent in ranked[:selection_rules["ranked_independent_top"]] and independent not in alternative:
                alternative.append(independent)
            alternative_field.update(alternative + [n for n in ranked if n not in alternative][:selection_rules["field_size"] - len(alternative)])
        else:
            automatic = sorted(champions, key=lambda n: (-scores[n], n))[:5]
            others = sorted((n for n in names if n not in automatic), key=lambda n: (-scores[n], n))
            field = sorted(automatic + others[:7], key=lambda n: (-scores[n], n))
        if official_field is not None:
            # The committee's announced field replaces the model-selected one (no random numbers are drawn above).
            field, automatic = official_seeds, [n for n in official_seeds if n in official_automatic]
        if selection_rules:
            for index, winner in enumerate(results):
                outcome_counts[index, winner] += 1
                outcome_field[index, winner].update(field)
                outcome_bye[index, winner].update(field[:byes])
        for i, n in enumerate(field):
            seed_counts[n][i + 1] += 1
            totals[n]["cfp_field"] += 1
            totals[n]["automatic_bid" if n in automatic else "at_large_bid"] += 1
            if i < byes:
                totals[n]["first_round_bye"] += 1
        if len(field) != field_size:
            continue
        def game(a, b, edge=0.0):
            p = win_probability_from_rating_gap(teams[a]["rating"]-teams[b]["rating"]+edge, scale)
            return a if rng.random() < p else b
        # First round: seed byes+1+k hosts seed field_size-k (12 teams: 5-12, 6-11, 7-10, 8-9; 24 teams: 9-24 ... 16-17).
        # Bye seeds byes-k then meet those winners (4,3,2,1 or 8,...,1); each later round pairs the list's ends (the
        # fixed bracket by seed line, no reseeding). Campus rounds give the higher seed the home edge; the rest are
        # neutral (12 teams, 2026 rules: first round only; 24 teams: first and second rounds; incumbent: none). The
        # draw order and argument order are the incumbent's, so 12-team results are unchanged.
        round_one = [game(field[byes+k], field[field_size-1-k], home_edge if campus_rounds >= 1 else 0.0)
                     for k in range((field_size - byes) // 2)]
        for n in field[:byes] + round_one:
            totals[n][ROUND_KEYS[byes + len(round_one)]] += 1
        alive = [game(field[byes-1-k], winner, home_edge if campus_rounds >= 2 else 0.0)
                 for k, winner in enumerate(round_one)]
        while len(alive) > 1:
            for n in alive:
                totals[n][ROUND_KEYS[len(alive)]] += 1
            alive = [game(alive[i], alive[-1-i]) for i in range(len(alive) // 2)]
        title_counts[alive[0]] += 1
    def percentile_win(histogram, percentile):
        target = simulations * percentile
        count = 0
        for wins, occurrences in sorted(histogram.items()):
            count += occurrences
            if count >= target:
                return wins
        return max(histogram)

    sensitivity = None
    if selection_rules and official_field is None:          # the group-bid reading no longer matters once announced
        differing = sorted(({"team": n, "cfp_field": round(totals[n]["cfp_field"]/simulations, 4),
                             "cfp_field_alternative_reading": round(alternative_field[n]/simulations, 4)} for n in names
                            if totals[n]["cfp_field"] != alternative_field[n]),
                           key=lambda r: (-abs(r["cfp_field"] - r["cfp_field_alternative_reading"]), r["team"]))
        sensitivity = {
            "assumption": "highest_ranked_group_team",
            "source": GROUP_BID_SOURCE,
            "alternative": "highest_ranked_group_champion",
            "max_cfp_field_difference": round(max((abs(r["cfp_field"] - r["cfp_field_alternative_reading"]) for r in differing), default=0.0), 4),
            "teams": differing,
            "note": ("The CFP's own selection protocol could not be read; an earlier unpreserved reading described this bid "
                     "as going to the highest-ranked champion. Both readings are evaluated on the same simulated seasons."),
        }
    impacts = None
    if selection_rules:
        impacts = []
        for index, (home, away, p, _, forced, title) in enumerate(prepared):
            n_home, n_away = outcome_counts[index, home], outcome_counts[index, away]
            entry = {"home": home, "away": away, "title_conference": title,
                     "fixed_by_scenario": forced is not None,
                     "home_win_share": round(n_home / simulations, 4), "away_win_share": round(n_away / simulations, 4),
                     "effects": []}
            if min(n_home, n_away) >= IMPACT_MIN_SEASONS:
                for n in names:
                    rows = {}
                    for key, counts in (("cfp_field", outcome_field), ("first_round_bye", outcome_bye)):
                        rows[key] = (round(counts[index, home][n] / n_home, 4), round(counts[index, away][n] / n_away, 4))
                    # The two teams playing are always listed (their own conditional chances); others only when clear.
                    if n in (home, away) or any(_clear_effect(a, b, n_home, n_away) for a, b in rows.values()):
                        entry["effects"].append({"team": n, **{f"{k}_if_{side}_wins": v[i] for k, v in rows.items()
                                                               for i, side in enumerate(("home", "away"))}})
                entry["effects"].sort(key=lambda e: (-abs(e["cfp_field_if_home_wins"] - e["cfp_field_if_away_wins"]), e["team"]))
            else:
                entry["insufficient_seasons"] = True
            impacts.append(entry)
    rule_text = ("Official 2026 CFP rules: ACC, Big Ten, Big 12 and SEC champions, the highest-ranked team from the American, Conference USA, MAC, Mountain West, Pac-12 and Sun Belt (champion or not) and Notre Dame if ranked in the top 12 receive automatic bids; the rest are at-large; straight seeding with byes for the top four; first-round games at the higher seed's home field, later rounds at neutral sites. "
                 + (f"Group-bid wording follows the NCAA.com 2026-27 format article; the CFP's own protocol text could not be verified. If the bid instead goes to the highest-ranked group champion, no team's playoff chance changes by more than {sensitivity['max_cfp_field_difference'] * 100:.1f} percentage points. " if sensitivity else "")
                 + "Ranked means the model's projected-win/rating score, not the committee's ranking; committee decisions and conference tiebreakers not modeled.") if selection_rules else None
    rule_text = ("Official 2027-28 CFP format (24 teams): ACC, Big Ten, Big 12 and SEC champions and the highest-ranked team from the American, Conference USA, MAC, Mountain West, Pac-12 and Sun Belt receive automatic bids; the 19 highest-ranked remaining teams are at-large; seeds 1-8 have byes and host second-round games on campus; seeds 9-16 host first-round games against seeds 17-24; quarterfinals and later rounds at neutral sites. "
                 "Not yet published, and assumed here: " + " ".join(CFP_FORMAT_UNCONFIRMED[2027]) + " "
                 "Ranked means the model's projected-win/rating score, not the committee's ranking; committee decisions and conference tiebreakers not modeled.") if field_size == 24 else rule_text
    return {
        "simulations": simulations, "seed": seed,
        "scenario": "current_model_probabilities",
        **({"field_source": "official_cfp_selections"} if official_field is not None else {}),
        "methodology": ("Official CFP field and seeds as announced by the selection committee; the remaining bracket is "
                        "simulated from them with the same game model (first round at the higher seed's home field, later "
                        "rounds neutral). " if official_field is not None else "") + ("Verified scheduled conference championship games decide those titles; otherwise neutral-site championship games between each conference's two leading conference-win teams, ties resolved by model rating. " if title_games else "Neutral-site championship games between each conference's two leading conference-win teams; ties resolved by model rating. ") + (rule_text if selection_rules else "Five highest-ranked champions plus seven at-large. Conference-specific qualification and tiebreak rules and CFP committee decisions not modeled."),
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
             **{k: round(totals[n][k]/simulations, 4) for k in ("conference_title","cfp_field","first_round_bye")
                 + (("second_round",) if field_size > 12 else ()) + ("quarterfinal","semifinal","final")},
             "national_title": round(title_counts[n]/simulations, 4),
             **({k: round(totals[n][k]/simulations, 4) for k in ("automatic_bid", "at_large_bid")} if selection_rules else {})}
            for n in sorted(names, key=lambda n:(-title_counts[n],n))
        ],
        **({"selection_rule_sensitivity": sensitivity} if sensitivity else {}),
        **({"title_games": {conf: {k: tg.get(k) for k in ("game_id", "home", "away", "winner")}
                            for conf, tg in sorted(title_games.items())}} if title_games else {}),
        **({"game_impacts": {"method": IMPACT_METHOD, "min_seasons_per_outcome": IMPACT_MIN_SEASONS,
                             "min_change": IMPACT_MIN_CHANGE, "min_standard_errors": IMPACT_MIN_Z, "games": impacts}} if impacts is not None else {}),
    }
