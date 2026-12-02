"""Team and matchup intelligence for fans (Version 10, M4).

  python -m cfb_analytics.team_outlook --output web/dist/v10-team-outlook.json

One compact record per supported FBS program that answers, from published evidence only:

1. How good is this team really?       model rating rank, opponent-adjusted offense and defense, schedule faced
2. Improving or declining?             V8 last-four vs earlier opponent-adjusted trends (labelled beyond 1.645 SE)
3. Is the record misleading?           actual wins vs rating-expected and points-expected wins, one-score record
4. Strengths and weaknesses             best and worst opponent-adjusted unit ranks, with power-opponent context
5. Upcoming matchups                    official forecast plus unit-vs-unit rank edges for every scheduled game
6. What the evidence suggests           projected wins and a plain summary assembled from the items above

Reuses the season report (ratings, schedule, official forecasts, projected wins), the model's own probability function
(`model.win_probability_from_rating_gap`, `model.model_home_margin`) and the V8 opponent-adjusted statistics. It adds no
new model and changes no forecast. Every rule is deterministic and listed in RULES; thresholds were fixed before the
first build.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from .forecast_ledger import ALIASES
from .model import model_home_margin, win_probability_from_rating_gap

ROOT = Path(__file__).resolve().parents[2]
RULES = {
    'misleading_record_wins': 1.5,   # |actual - rating-expected wins| at or above this flags the record
    'one_score_margin': 8,
    'pythagorean_exponent': 2.37,
    'strength_rank': 25,             # top 25 of FBS in an opponent-adjusted metric is a strength
    'weakness_rank_from_bottom': 25,
    'matchup_edge_ranks': 40,        # unit rank gap at or above this is a notable matchup edge
    'trend': 'V8 label: last 4 games vs earlier, opponent-adjusted, labelled only beyond 1.645 standard errors',
}
# Metrics a fan recognizes; ordered by importance for ties. (V8 keys and plain labels.)
METRICS = {
    'epa': 'overall efficiency (EPA per play)', 'sr': 'success rate', 'ppd': 'points per drive',
    'expl': 'explosive plays', 'rush_sr': 'running game', 'pass_sr': 'passing game', 'third': 'third downs',
    'rz_td': 'red-zone touchdowns', 'to': 'turnovers', 'sack': 'sacks', 'stuff': 'run stuffs',
}
# Metrics whose meaning depends on the side of the ball (rank 1 is always best for that side).
SIDE_LABELS = {('offense', 'to'): 'ball security', ('defense', 'to'): 'takeaways',
               ('offense', 'sack'): 'pass protection', ('defense', 'sack'): 'pass rush',
               ('offense', 'stuff'): 'avoiding run stuffs', ('defense', 'stuff'): 'run stuffs'}


def label(side, metric):
    return SIDE_LABELS.get((side, metric), METRICS[metric])


MATCHUP_METRICS = ('epa', 'rush_sr', 'pass_sr', 'expl', 'third', 'rz_td', 'to')
F = {name: i for i, name in enumerate(['raw', 'raw_rank', 'power', 'power_rank', 'power_games', 'adjusted', 'se',
                                       'adjusted_rank', 'n'])}


def _ordinal(n):
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def unit(stats_team, side, metric):
    row = ((stats_team or {}).get(side) or {}).get(metric)
    if not row or row[F['adjusted_rank']] is None:
        return None
    return {'adjusted': row[F['adjusted']], 'se': row[F['se']], 'rank': row[F['adjusted_rank']], 'n': row[F['n']],
            'power_rank': row[F['power_rank']], 'power_games': row[F['power_games']]}


def record_check(team, schedule, ratings, settings_hfa=3.0):
    """Actual wins against two expectations built from the same games: the model's current ratings (retrospective:
    today's ratings, not pregame) and points scored and allowed (Pythagorean)."""
    wins = losses = one_w = one_l = 0
    expected = 0.0
    rated = unrated = 0
    pf = pa = 0
    for g in schedule:
        if not g.get('completed') or team not in (g['home'], g['away']) or g.get('home_score') is None:
            continue
        home = g['home'] == team
        us, them = (g['home_score'], g['away_score']) if home else (g['away_score'], g['home_score'])
        won = us > them
        wins, losses = wins + won, losses + (not won)
        pf, pa = pf + us, pa + them
        if abs(us - them) <= RULES['one_score_margin']:
            one_w, one_l = one_w + won, one_l + (not won)
        opp = g['away'] if home else g['home']
        if team in ratings and opp in ratings:
            margin = model_home_margin(ratings[g['home']], ratings[g['away']], neutral=bool(g.get('neutral_site')),
                                       home_field_advantage=settings_hfa)
            p_home = win_probability_from_rating_gap(margin)
            expected += p_home if home else 1 - p_home
            rated += 1
        else:
            unrated += 1
            expected += 1.0 if won else 0.0   # unrated (FCS) opponents: counted at their actual result, never imputed
    games = wins + losses
    k = RULES['pythagorean_exponent']
    pyth = games * pf ** k / (pf ** k + pa ** k) if games and (pf or pa) else None
    gap = wins - expected
    verdict = ('record flatters this team' if gap >= RULES['misleading_record_wins'] else
               'record undersells this team' if gap <= -RULES['misleading_record_wins'] else 'record matches performance')
    return {'wins': wins, 'losses': losses, 'rating_expected_wins': round(expected, 2), 'wins_vs_rating': round(gap, 2),
            'points_expected_wins': round(pyth, 2) if pyth is not None else None, 'points_for': pf, 'points_against': pa,
            'one_score_record': [one_w, one_l], 'rated_games': rated, 'unrated_games_at_actual_result': unrated,
            'verdict': verdict}


def strengths_weaknesses(stats_team, teams_ranked):
    found = []
    for side in ('offense', 'defense'):
        for metric in METRICS:
            u = unit(stats_team, side, metric)
            if u:
                found.append({'side': side, 'metric': metric, 'label': label(side, metric), **u})
    order = list(METRICS)
    strengths = sorted((f for f in found if f['rank'] <= RULES['strength_rank']),
                       key=lambda f: (f['rank'], order.index(f['metric'])))[:3]
    weak_from = teams_ranked - RULES['weakness_rank_from_bottom'] + 1
    weaknesses = sorted((f for f in found if f['rank'] >= weak_from),
                        key=lambda f: (-f['rank'], order.index(f['metric'])))[:3]
    return strengths, weaknesses


def direction(stats_team):
    trends = (stats_team or {}).get('trend') or {}
    labels = {k: v.get('label') for k, v in trends.items()}
    up = sorted(k for k, v in labels.items() if v == 'improving')
    down = sorted(k for k, v in labels.items() if v == 'declining')
    overall = 'improving' if up and not down else 'declining' if down and not up else 'mixed' if up and down else 'steady'
    detail = {k: [trends[k].get(f) for f in ('recent', 'season', 'change', 'se', 'games', 'label')] for k in sorted(trends)}
    return {'overall': overall, 'improving': up, 'declining': down, 'metrics': detail}


def matchup(team, opp, stats):
    """Unit-vs-unit edges by national rank (1 = best for that side). Positive edge favors `team`."""
    a, b = stats.get(team), stats.get(opp)
    edges = []
    for metric in MATCHUP_METRICS:
        for mine, theirs, when in (('offense', 'defense', 'when it has the ball'), ('defense', 'offense', 'on defense')):
            x, y = unit(a, mine, metric), unit(b, theirs, metric)
            if x and y:
                edges.append({'metric': metric, 'label': label(mine, metric), 'team_side': mine, 'context': when,
                              'team_rank': x['rank'], 'opponent_rank': y['rank'], 'edge': y['rank'] - x['rank']})
    edges.sort(key=lambda e: -e['edge'])
    notable = RULES['matchup_edge_ranks']
    return {'advantages': [e for e in edges if e['edge'] >= notable][:2],
            'concerns': [e for e in sorted(edges, key=lambda e: e['edge']) if e['edge'] <= -notable][:2]}


def describe_edge(e, opp):
    side = 'offense' if e['team_side'] == 'offense' else 'defense'
    return (f"{side} {e['label']} ranks {_ordinal(e['team_rank'])} against {opp}'s "
            f"{_ordinal(e['opponent_rank'])}-ranked {'defense' if side == 'offense' else 'offense'}")


def build(report, stats_doc, *, generated_at=None):
    # Statistics use provider names (Miami, App State, ...); the report uses roster names. Same aliases as the ledger.
    stats = {ALIASES.get(name, name): row for name, row in stats_doc.get('teams', {}).items()}
    ratings = {r['team']: r['rating'] for r in report['rankings']}
    by_rating = sorted(ratings, key=lambda t: -ratings[t])
    rating_rank = {t: i + 1 for i, t in enumerate(by_rating)}
    n_teams = len(ratings)
    forecasts = {p['game_id']: p for p in report.get('predictions', [])}
    schedule = report['schedule']
    sos = {}
    for team in ratings:
        opps = [ratings.get(g['away'] if g['home'] == team else g['home']) for g in schedule
                if g.get('completed') and team in (g['home'], g['away'])]
        opps = [o for o in opps if o is not None]
        sos[team] = sum(opps) / len(opps) if opps else None
    sos_rank = {t: i + 1 for i, t in enumerate(sorted((t for t in sos if sos[t] is not None), key=lambda t: -sos[t]))}
    teams = []
    for row in report['rankings']:
        team = row['team']
        st = stats.get(team)
        off, de = unit(st, 'offense', 'epa'), unit(st, 'defense', 'epa')
        record = record_check(team, schedule, ratings)
        strengths, weaknesses = strengths_weaknesses(st, n_teams)
        trend = direction(st)
        upcoming = []
        for g in schedule:
            if g.get('completed') or team not in (g['home'], g['away']):
                continue
            home = g['home'] == team
            opp = g['away'] if home else g['home']
            f = forecasts.get(g['game_id'])
            p = f.get('home_win_probability') if f else None
            m = matchup(team, opp, stats)
            upcoming.append({'game_id': g['game_id'], 'week': g.get('week'), 'opponent': opp,
                             'site': 'neutral' if g.get('neutral_site') else 'home' if home else 'away',
                             'official_win_probability': None if p is None else round(p if home else 1 - p, 4),
                             'official_margin': None if not f or f.get('home_margin') is None
                             else round(f['home_margin'] if home else -f['home_margin'], 1),
                             'opponent_rating_rank': rating_rank.get(opp), 'advantages': m['advantages'],
                             'concerns': m['concerns']})
        quality = {'rating': round(row['rating'], 2), 'rating_rank': rating_rank[team], 'teams': n_teams,
                   'offense_epa': off, 'defense_epa': de,
                   'schedule_rating': None if sos[team] is None else round(sos[team], 2),
                   'schedule_rank': sos_rank.get(team), 'power_games': (st or {}).get('power_games')}
        answers = {
            'how_good': (f"{_ordinal(rating_rank[team])} of {n_teams} in model strength"
                         + (f"; offense {_ordinal(off['rank'])}, defense {_ordinal(de['rank'])} after adjusting for opponents"
                            if off and de else '') + (f"; schedule faced {_ordinal(sos_rank[team])} toughest" if team in sos_rank else '') + '.'),
            'direction': {'improving': 'Improving: recent opponent-adjusted play is clearly better than earlier games.',
                          'declining': 'Declining: recent opponent-adjusted play is clearly worse than earlier games.',
                          'mixed': 'Mixed: some units improved clearly while others declined.',
                          'steady': 'Steady: the last four games are within normal variation of the season.'}[trend['overall']],
            'record': (f"{record['wins']}–{record['losses']} against {record['rating_expected_wins']:.1f} wins expected from "
                       f"strength and schedule: {record['verdict']}."
                       + (f" One-score games: {record['one_score_record'][0]}–{record['one_score_record'][1]}."
                          if sum(record['one_score_record']) else '')),
            'strengths': '; '.join(f"{s['side']} {s['label']} ({_ordinal(s['rank'])})" for s in strengths) or 'No unit ranks in the top 25.',
            'weaknesses': '; '.join(f"{w['side']} {w['label']} ({_ordinal(w['rank'])})" for w in weaknesses) or 'No unit ranks in the bottom 25.',
        }
        if upcoming:
            nxt = upcoming[0]
            chance = f"{nxt['official_win_probability'] * 100:.0f}% official win chance" if nxt['official_win_probability'] is not None else 'no official forecast yet'
            notes = [describe_edge(e, nxt['opponent']) for e in nxt['advantages'][:1]] + \
                    [describe_edge(e, nxt['opponent']) for e in nxt['concerns'][:1]]
            answers['next_matchup'] = f"vs {nxt['opponent']}: {chance}." + (
                f" Edge: {notes[0]}." if nxt['advantages'] else '') + (f" Concern: {notes[-1]}." if nxt['concerns'] else '')
        remaining = sum(u['official_win_probability'] for u in upcoming if u['official_win_probability'] is not None)
        answers['outlook'] = (f"Projected {row['projected_wins']:.1f} wins"
                              + (f", including {remaining:.1f} expected in {len(upcoming)} scheduled game{'s' if len(upcoming) != 1 else ''}" if upcoming else '')
                              + ('. Recent form is better than the season rating suggests.' if trend['overall'] == 'improving' else
                                 '. Recent form is weaker than the season rating suggests.' if trend['overall'] == 'declining' else
                                 '. The season rating remains the best guide.'))
        teams.append({'team': team, 'conference': (st or {}).get('conference'), 'quality': quality, 'direction': trend,
                      'record': record, 'strengths': strengths, 'weaknesses': weaknesses, 'upcoming': upcoming,
                      'projected_wins': round(row['projected_wins'], 2), 'answers': answers})
    return {'schema_version': 1, 'season': report.get('season'),
            'generated_at': generated_at or datetime.now(timezone.utc).isoformat(timespec='seconds'),
            'sources': {'report_retrieved_at': report.get('retrieved_at'), 'statistics_generated_at': stats_doc.get('generated_at'),
                        'power_definition': (stats_doc.get('method') or {}).get('power')},
            'rules': RULES, 'trend_fields': ['recent', 'season', 'change', 'se', 'games', 'label'], 'teams': teams,
            'limitations': [
                'Rating-expected wins use current ratings for past games (retrospective), not the forecasts issued before kickoff.',
                'Unit ranks describe this season against FBS opponents; FCS games are excluded from opponent adjustment.',
                'Matchup edges compare national ranks; they are context, not an additional prediction.',
                'Injuries, weather and personnel changes are not inferred.',
            ]}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--report', type=Path, default=ROOT / 'data' / 'season-2026-report.json')
    ap.add_argument('--stats', type=Path, default=ROOT / 'web' / 'public' / 'v8-team-stats.json')
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args(argv)
    doc = build(json.loads(args.report.read_text()), json.loads(args.stats.read_text()))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(doc, separators=(',', ':'), allow_nan=False) + '\n')
    flagged = sum(t['record']['verdict'] != 'record matches performance' for t in doc['teams'])
    print(f"team outlook: {len(doc['teams'])} teams, {flagged} misleading records, "
          f"{sum(len(t['upcoming']) for t in doc['teams'])} upcoming team-games")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
