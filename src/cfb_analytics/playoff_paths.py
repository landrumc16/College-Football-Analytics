"""Championship and playoff paths (Version 10, M8): Playoffs -> Paths & Bubble.

  python -m cfb_analytics.playoff_paths --output /tmp/v10-evidence/v10-playoff-paths.json [--outlook v10-team-outlook.json]

Built only from published evidence, with no new calculation of odds:

- the season report's CFP simulation (`cfp`), including its game impacts: conditional field and bye shares from the same
  simulated seasons, listed only when material and clearly above simulation noise;
- the championship games the simulation verified against the official registry (`operations/conference-championships.json`),
  with their final results;
- the official committee rankings (`data/poll-2026-snapshot.json`) and, once announced, the official selections;
- the last projection archived before the official field (`research/archive/cfp-projections`).

Deterministic statements come only from facts and rules: a team outside its conference's verified championship game
cannot win that title; a final Power Four title game gives its winner an automatic bid; an official field decides
selection. Nothing else is called clinched or eliminated: a simulated 0 is never called elimination, because the
committee's ranking is not a model output. Bracket win chances are the incumbent's published formula (rating gap plus home edge
at the higher seed's field, logistic scale), the same one the simulation uses. Nothing here changes a prediction,
rating, ranking or simulated probability.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from . import cfp_selections, qualification
from .model import model_home_margin, win_probability_from_rating_gap

ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / 'data' / 'season-2026-report.json'
SNAPSHOT = ROOT / 'data' / 'poll-2026-snapshot.json'
REGISTRY = ROOT / 'operations' / 'conference-championships.json'
SELECTIONS = ROOT / cfp_selections.SELECTIONS
ARCHIVE = ROOT / cfp_selections.PROJECTION_ARCHIVE
POSTSEASON = ROOT / 'web' / 'public' / 'postseason-2026.json'
POWER = set(cfp_selections.POWER_CONFERENCES)
BUBBLE = {'cfp_field': (0.02, 0.98), 'committee_ranks': (9, 16)}
ZERO_NOTE = ('0 of {n:,} simulated seasons, not mathematical elimination: the committee ranks the teams, and the model '
             'does not decide its ranking.')
ASSUMPTIONS = ('Conditional chances hold this one result fixed; every other remaining game is simulated by the model, and '
               "selection follows the model's ranking score under the 2026 rules, not the committee's ranking.")


def _load(path):
    try:
        return json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return None


def _pct(p):
    return f'{p * 100:.1f}%' if p is not None else 'unavailable'


def title_games(report):
    """The simulation's verified title games (conference -> {game_id, home, away, winner}); winner only once final."""
    cfp = report.get('cfp') or {}
    verified = set(cfp.get('title_game_verification', {}).get('verified', []))
    return {conf: g for conf, g in (cfp.get('title_games') or {}).items() if conf in verified}


def conference_path(team, conference, odds, games):
    if conference == 'Independent':
        return {'status': 'not applicable', 'statement': 'Independent: no conference championship.', 'basis': 'membership'}
    game = games.get(conference)
    if not game:
        return {'status': 'undecided', 'statement': f'Model-projected finalists only; conference title chance {_pct(odds)}.',
                'basis': 'model projection (no verified championship game)'}
    opponent = game['away'] if game['home'] == team else game['home']
    if team not in (game['home'], game['away']):
        return {'status': 'eliminated', 'basis': 'verified championship game (official conference registry)',
                'statement': f"Not in the {conference} Championship ({game['home']} vs {game['away']}); only its two "
                             'participants can win the title.'}
    if game['winner']:
        won = game['winner'] == team
        return {'status': 'champion' if won else 'runner-up', 'basis': 'final championship game result',
                'statement': f"{'Won' if won else 'Lost'} the {conference} Championship against {opponent}."}
    return {'status': 'in championship game', 'basis': 'verified championship game (official conference registry)',
            'statement': f'Plays {opponent} for the {conference} title; model chance to win {_pct(odds)}.'}


def cfp_path(team, conference, row, games, official, simulations, committee_rank):
    if official is not None:
        seed = next((s for s in official['seeds'] if s['team'] == team), None)
        return ({'status': 'selected', 'basis': 'official CFP selections', 'statement': f"Selected as the No. {seed['seed']} seed."}
                if seed else {'status': 'not selected', 'basis': 'official CFP selections',
                              'statement': 'Not in the official 12-team field.'})
    game = games.get(conference)
    if conference in POWER and game and game['winner'] == team:
        return {'status': 'clinched automatic bid', 'basis': 'official 2026 rules: Power Four champions qualify',
                'statement': f'Won the {conference} Championship: automatic bid.'}
    routes = []
    if conference in POWER and game and team in (game['home'], game['away']) and not game['winner']:
        routes.append('Win the conference championship game: automatic bid (official rule).')
    if conference in cfp_selections.GROUP_CONFERENCES:
        routes.append('Be the committee\'s highest-ranked team from the six group conferences (the reading used; '
                      'disclosed on the CFP page).')
    if conference == 'Independent' and team == 'Notre Dame':
        routes.append('Finish in the committee\'s top 12: automatic bid (official rule).')
    routes.append('At-large selection by the committee.')
    field = row.get('cfp_field', 0)
    statement = f'Model chance to make the field {_pct(field)}; selection is decided by the committee.'
    if field == 0:
        statement = ZERO_NOTE.format(n=simulations)
    return {'status': 'undecided', 'basis': 'committee decision pending', 'statement': statement, 'routes': routes,
            'committee_rank': committee_rank}


def conditionals(team, impacts):
    """The team's chances under each result of its own remaining game(s), and other results that clearly help or hurt."""
    own, others = [], []
    for g in impacts:
        effect = next((e for e in g.get('effects', []) if e['team'] == team), None)
        if effect is None:
            continue
        label = f"{g['away']} vs {g['home']}" + (f" ({g['title_conference']} Championship)" if g.get('title_conference') else '')
        if team in (g['home'], g['away']):
            side = 'home' if g['home'] == team else 'away'
            other = 'away' if side == 'home' else 'home'
            own.append({'game': label, 'opponent': g[other],
                        'win': {'cfp_field': effect[f'cfp_field_if_{side}_wins'], 'first_round_bye': effect[f'first_round_bye_if_{side}_wins']},
                        'loss': {'cfp_field': effect[f'cfp_field_if_{other}_wins'], 'first_round_bye': effect[f'first_round_bye_if_{other}_wins']},
                        'win_share': g[f'{side}_win_share']})
            continue
        for key in ('cfp_field', 'first_round_bye'):
            home, away = effect[f'{key}_if_home_wins'], effect[f'{key}_if_away_wins']
            if home == away:
                continue
            better, worse = ('home', 'away') if home > away else ('away', 'home')
            others.append({'game': label, 'measure': key, 'helps': f'{g[better]} beats {g[worse]}',
                           'hurts': f'{g[worse]} beats {g[better]}', 'if_helps': max(home, away), 'if_hurts': min(home, away),
                           'change': round(abs(home - away), 4)})
    others.sort(key=lambda r: (-r['change'], r['game'], r['measure']))
    return own, others


def resume(team, by_team, schedule, committee):
    """Completed-game résumé facts: wins against the committee Top 25, best win, worst loss, average opponent rating."""
    wins, losses, opp_ratings = [], [], []
    for g in schedule:
        if not g.get('completed') or team not in (g['home'], g['away']) or g.get('home_score') is None:
            continue
        home = g['home'] == team
        opp = g['away'] if home else g['home']
        us, them = (g['home_score'], g['away_score']) if home else (g['away_score'], g['home_score'])
        rating = by_team.get(opp, {}).get('rating')
        if rating is not None:
            opp_ratings.append(rating)
        (wins if us > them else losses).append({'opponent': opp, 'score': f'{us}-{them}', 'opponent_rating': None if rating is None else round(rating, 2),
                                                'opponent_committee_rank': committee.get(opp)})
    rated = lambda rows: [r for r in rows if r['opponent_rating'] is not None]
    t = by_team.get(team, {})
    return {'team': team, 'committee_rank': committee.get(team), 'model_rank': t.get('rank'),
            'record': f"{t.get('wins', 0)}-{t.get('losses', 0)}",
            'wins_vs_committee_top25': sum(1 for r in wins if r['opponent_committee_rank']),
            'losses': losses, 'best_win': max(rated(wins), key=lambda r: r['opponent_rating'], default=None),
            'worst_loss': min(rated(losses), key=lambda r: r['opponent_rating'], default=None),
            'average_opponent_rating': round(sum(opp_ratings) / len(opp_ratings), 2) if opp_ratings else None,
            'rated_opponents': len(opp_ratings), 'rating': None if t.get('rating') is None else round(t['rating'], 2)}


def _opponent(team, by_team, committee, outlook):
    t, o = by_team.get(team, {}), outlook.get(team, {})
    return {'team': team, 'record': f"{t.get('wins', 0)}-{t.get('losses', 0)}", 'model_rank': t.get('rank'),
            'committee_rank': committee.get(team), 'rating': None if t.get('rating') is None else round(t['rating'], 2),
            'strengths': [s['label'] for s in o.get('strengths', [])][:3],
            'weaknesses': [s['label'] for s in o.get('weaknesses', [])][:3]}


def _played(postseason):
    """Verified CFP finals in the published postseason file: {frozenset(pair): {winner, home, away, scores}}."""
    from .postseason import CFP_ROUND
    out = {}
    for g in (postseason or {}).get('games', []):
        if g.get('completed') and CFP_ROUND.search(g.get('label') or '') and g.get('home_score') is not None \
                and g.get('away_score') is not None and g['home_score'] != g['away_score']:
            out[frozenset((g['home'], g['away']))] = {'winner': g['home'] if g['home_score'] > g['away_score'] else g['away'],
                                                       'home': g['home'], 'away': g['away'], 'home_score': g['home_score'],
                                                       'away_score': g['away_score'], 'status': (g.get('result') or {}).get('status', 'confirmed')}
    return out


def bracket(report, official, by_team, committee, outlook, postseason=None):
    meta = report.get('model_metadata', {})
    hfa, scale = meta.get('home_field_advantage', 3.0), meta.get('prediction_scale', 18.0)
    source = official or report.get('projected_bracket') or report.get('archived_projected_bracket')
    if not source or not source.get('seeds'):
        return {'status': 'unavailable', 'matchups': [], 'byes': []}
    seeds = {s['seed']: s['team'] for s in source['seeds']}

    def chance(home, away, neutral):
        if home not in by_team or away not in by_team:
            return None
        return round(win_probability_from_rating_gap(
            model_home_margin(by_team[home]['rating'], by_team[away]['rating'], neutral=neutral, home_field_advantage=hfa), scale), 4)

    played = _played(postseason) if official else {}
    matchups = []
    for high, low in cfp_selections.FIRST_ROUND:
        home, away = seeds.get(high), seeds.get(low)
        if not home or not away:
            continue
        p = chance(home, away, False)
        matchups.append({'round': 'First Round', 'home_seed': high, 'away_seed': low, 'home': home, 'away': away,
                         'venue': f'{home} home field (higher seed)', 'home_win_probability': p,
                         'favorite': None if p is None else home if p >= 0.5 else away,
                         'teams': [_opponent(home, by_team, committee, outlook), _opponent(away, by_team, committee, outlook)],
                         **({'result': played[frozenset((home, away))]} if frozenset((home, away)) in played else {})})
    byes = []
    for seed, (high, low) in zip((4, 3, 2, 1), cfp_selections.FIRST_ROUND):
        team, a, b = seeds.get(seed), seeds.get(high), seeds.get(low)
        if team and a and b:
            won = (played.get(frozenset((a, b))) or {}).get('winner')
            byes.append({'seed': seed, 'team': team,
                         'awaits': f'No. {high if won == a else low} {won} (won No. {high} {a} vs No. {low} {b})' if won
                         else f'winner of No. {high} {a} vs No. {low} {b}',
                         'quarterfinal_win_probability': {won: chance(team, won, True)} if won else {a: chance(team, a, True), b: chance(team, b, True)},
                         'profile': _opponent(team, by_team, committee, outlook)})
    return {'status': 'official' if official else 'projected (model ranking under the 2026 rules)',
            'method': ('Incumbent formula: rating gap plus a home edge of '
                       f'{hfa:g} points at the higher seed\'s field in the first round (quarterfinals neutral), logistic scale {scale:g}. '
                       'A single-game chance, not a simulation.'),
            'matchups': matchups, 'byes': byes}


def accountability(official, archive, report):
    if official is None:
        return {'status': 'pending', 'statement': ('Scored after the official selections (Selection Sunday). The last projection made '
                                                    'before the field is announced is archived permanently and is never changed.')}
    if not archive:
        return {'status': 'unavailable', 'statement': 'No pre-selection projection was archived; nothing is scored.'}
    selected = {s['team']: s['seed'] for s in official['seeds']}
    odds = [r for r in archive.get('cfp_odds', []) if r.get('cfp_field') is not None]
    brier = sum((r['cfp_field'] - (r['team'] in selected)) ** 2 for r in odds) / len(odds) if odds else None
    projected = {s['team']: s['seed'] for s in (archive.get('projected_bracket') or {}).get('seeds', [])}
    return {'status': 'scored', 'archived_at': archive.get('archived_at'), 'teams_scored': len(odds),
            'field_brier_score': None if brier is None else round(brier, 5),
            'projected_teams_selected': sorted(set(projected) & set(selected)),
            'projected_not_selected': sorted(set(projected) - set(selected)),
            'selected_not_projected': sorted(set(selected) - set(projected)),
            'exact_seeds': sorted(t for t in projected if selected.get(t) == projected[t]),
            'byes_matched': sorted(t for t in projected if projected[t] <= 4 and selected.get(t, 99) <= 4),
            'statement': 'The archived projection against the official field; projections are never relabelled official.'}


def build(report, snapshot=None, official=None, archive=None, outlook=None, now=None, postseason=None):
    cfp = report.get('cfp') or {}
    simulations = cfp.get('simulations', 0)
    impacts = (cfp.get('game_impacts') or {}).get('games', [])
    by_team = {r['team']: r for r in report.get('rankings', [])}
    committee = {r['team']: r['rank'] for r in (snapshot or {}).get('cfp_top25', [])}
    games = title_games(report)
    outlook = {t['team']: t for t in (outlook or {}).get('teams', [])}
    order = [r['team'] for r in sorted((snapshot or {}).get('cfp_top25', []), key=lambda r: r['rank'])]
    rules = qualification.verify(report, games, order or None, official)
    teams = []
    for row in cfp.get('teams', []):
        team, conference = row['team'], row['conference']
        playing = any(team in (g['home'], g['away']) for g in games.values())
        if not (row.get('cfp_field', 0) > 0 or team in committee or playing):
            continue
        own, others = conditionals(team, impacts)
        teams.append({'team': team, 'conference': conference, 'committee_rank': committee.get(team),
                      'model_rank': by_team.get(team, {}).get('rank'),
                      **{k: row.get(k) for k in ('conference_title', 'cfp_field', 'automatic_bid', 'at_large_bid', 'first_round_bye')},
                      'conference_path': conference_path(team, conference, row.get('conference_title'), games),
                      'cfp_path': cfp_path(team, conference, row, games, official, simulations, committee.get(team)),
                      'rules_check': rules['teams'].get(team),
                      'own_games': own, 'other_results': others[:5], 'other_results_that_matter': len(others)})
    teams.sort(key=lambda t: (-(t['cfp_field'] or 0), t['committee_rank'] or 99, t['team']))
    low, high = BUBBLE['cfp_field']
    rlo, rhi = BUBBLE['committee_ranks']
    bubble = [resume(t['team'], by_team, report.get('schedule', []), committee) | {'cfp_field': t['cfp_field']}
              for t in teams if low <= (t['cfp_field'] or 0) <= high or rlo <= (t['committee_rank'] or 0) <= rhi]
    bubble.sort(key=lambda r: (r['committee_rank'] or 99, r['model_rank'] or 999))
    digest = hashlib.sha256(json.dumps(report, sort_keys=True).encode()).hexdigest()
    return {
        'schema_version': 1, 'season': report.get('season'),
        'generated_at': (now or datetime.now(timezone.utc)).isoformat(timespec='seconds'),
        'status': 'official' if official else 'projection',
        'sources': {'report_generated_at': report.get('generated_at'), 'report_sha256': digest,
                    'simulations': simulations,
                    'committee_rankings': {k: (snapshot or {}).get(k) for k in ('cfp_published_at', 'cfp_week', 'cfp_source')},
                    'registry': str(REGISTRY.relative_to(ROOT)),
                    'official_selections': 'published' if official else 'not yet announced'},
        'method': {'assumptions': ASSUMPTIONS, 'impacts': (cfp.get('game_impacts') or {}).get('method'),
                   'deterministic': ('Clinched or eliminated only by facts and rules, proven over every outcome of the remaining '
                                     'games: the verified championship games, final results, the official 2026 automatic-bid '
                                     'rules and the official selections. ' + qualification.COMMITTEE_LIMIT),
                   'zero': ZERO_NOTE.format(n=simulations)},
        'qualification': rules['summary'],
        'teams': teams,
        'bubble': {'rule': (f'Model field chance between {low:.0%} and {high:.0%}, or committee rank {rlo}-{rhi}. Résumé facts '
                            'only; the committee\'s criteria are not modeled.'), 'teams': bubble},
        'bracket': bracket(report, official, by_team, committee, outlook, postseason),
        'accountability': accountability(official, archive, report),
        'limitations': [
            'The committee ranking is not modeled; selection in the simulation follows the model ranking score.',
            'Conference tiebreakers are not modeled where no verified championship game exists.',
            'Conditional chances share the simulation\'s noise; small effects are not listed.',
            'The group-bid reading follows NCAA.com; the CFP\'s own protocol text could not be read (disclosed).',
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--output', required=True)
    parser.add_argument('--report', default=str(REPORT))
    parser.add_argument('--outlook')
    args = parser.parse_args()
    report = _load(args.report)
    if not report or not (report.get('cfp') or {}).get('teams'):
        raise SystemExit('season report with CFP simulation required')
    doc = build(report, _load(SNAPSHOT), cfp_selections.official(SELECTIONS), _load(ARCHIVE),
                _load(args.outlook) if args.outlook else None, postseason=_load(POSTSEASON))
    Path(args.output).write_text(json.dumps(doc, indent=1) + '\n')
    print(f"playoff paths: {len(doc['teams'])} teams, {len(doc['bubble']['teams'])} bubble, status {doc['status']}")


if __name__ == '__main__':
    main()
