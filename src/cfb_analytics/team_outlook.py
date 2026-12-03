"""Team and matchup intelligence for fans (Version 10, M4).

  python -m cfb_analytics.team_outlook --output web/dist/v10-team-outlook.json

One compact record per supported FBS program that answers, from published evidence only:

1. How good is this team really?       model rating rank, opponent-adjusted offense and defense, schedule faced
2. Improving or declining?             V8 last-four vs earlier opponent-adjusted trends: statistically detectable
                                       (beyond 1.645 SE) and practically meaningful (at least half an FBS SD)
3. Is the record misleading?           actual wins vs wins expected from pregame information only (archived Official
                                       forecasts, else a point-in-time replay of the Official method), one-score record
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
from .model import ModelSettings, model_home_margin, win_probability_from_rating_gap
from .ratings import Game, Team, calculate_ratings

ROOT = Path(__file__).resolve().parents[2]
RULES = {
    'misleading_record_wins': 1.5,   # |actual - rating-expected wins| at or above this flags the record
    'one_score_margin': 8,
    'pythagorean_exponent': 2.37,
    'strength_rank': 25,             # top 25 of FBS in an opponent-adjusted metric is a strength
    'weakness_rank_from_bottom': 25,
    'matchup_edge_ranks': 40,        # unit rank gap at or above this is a notable matchup edge
    'trend': 'V8 label: last 4 games vs earlier, opponent-adjusted, labelled only beyond 1.645 standard errors',
    'practical_trend_sd': 0.5,       # a detectable change must also be at least half the FBS spread of that measure
    'edge_rank_interval_se': 1.0,    # an edge is clear only when the two units' ranks stay apart at +/- 1 SE
}
ASSESSMENT = {(True, True): 'clear and meaningful', (True, False): 'detectable but small',
              (False, True): 'large but uncertain', (False, False): 'no clear change'}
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


def pregame_probabilities(snapshot, roster, history, settings=ModelSettings()):
    """{game_id: (home win probability, basis)} for every completed game, from information available before kickoff.

    basis 'archived': the Official forecast recorded before kickoff (the ledger). Otherwise 'point_in_time': the
    Official rating method replayed with the roster priors and only games from earlier weeks (labelled; computed after
    the fact, never presented as an archived forecast). FCS opponents use the engine's own FCS rating."""
    from .pipeline import _has_verified_pregame_provenance
    teams = [Team(t['name'], t['conference'], t['prior']) for t in roster]
    known = {t.name for t in teams}
    games = [dict(g, home=ALIASES.get(g['home'], g['home']), away=ALIASES.get(g['away'], g['away']))
             for g in snapshot['games'] if g.get('completed') and g.get('home_score') is not None and g.get('away_score') is not None]
    out, by_week = {}, {}
    for g in games:
        by_week.setdefault(g.get('week') or 0, []).append(g)
    for week in sorted(by_week):
        ratings = None
        for g in by_week[week]:
            f = history.get(str(g['game_id']))
            if f and f.get('home_win_probability') is not None and _has_verified_pregame_provenance(g, f):
                out[str(g['game_id'])] = (float(f['home_win_probability']), 'archived')
                continue
            if ratings is None:
                played = [Game(x['home'], x['away'], x['home_score'], x['away_score'], x.get('week') or 0)
                          for w in sorted(by_week) if w < week for x in by_week[w]]
                ratings = calculate_ratings(teams, played, settings)
            h = ratings[g['home']].adaptive_rating if g['home'] in known else settings.fcs_opponent_rating
            a = ratings[g['away']].adaptive_rating if g['away'] in known else settings.fcs_opponent_rating
            margin = model_home_margin(h, a, neutral=bool(g.get('neutral_site')), home_field_advantage=settings.home_field_advantage)
            out[str(g['game_id'])] = (win_probability_from_rating_gap(margin, settings.win_probability_scale), 'point_in_time')
    return out


def record_check(team, schedule, ratings, settings_hfa=3.0, pregame=None):
    """Actual wins against wins expected before each kickoff (`pregame`, the basis of the verdict), with two
    descriptive references: today's ratings applied to past games (retrospective) and points scored and allowed."""
    wins = losses = one_w = one_l = 0
    expected = 0.0
    rated = unrated = 0
    pre_expected, basis = 0.0, {'archived': 0, 'point_in_time': 0, 'unavailable': 0}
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
        pg = (pregame or {}).get(str(g.get('game_id')))
        if pg:
            pre_expected += pg[0] if home else 1 - pg[0]
            basis[pg[1]] += 1
        else:
            pre_expected += 1.0 if won else 0.0
            basis['unavailable'] += 1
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
    threshold = RULES['misleading_record_wins']
    # Is the record misleading? Points scored and allowed in the same games (no hindsight ratings involved).
    luck = None if pyth is None else wins - pyth
    verdict = ('record matches performance' if luck is None or abs(luck) < threshold else
               'record flatters this team' if luck > 0 else 'record undersells this team')
    # Over/underperformance: wins against expectations knowable before each kickoff.
    use_pregame = pregame is not None
    surprise = round(wins - pre_expected, 2) if use_pregame else None
    performance = (None if surprise is None else 'exceeded pregame expectations' if surprise >= threshold else
                   'fell short of pregame expectations' if surprise <= -threshold else 'in line with pregame expectations')
    return {'wins': wins, 'losses': losses, 'wins_vs_points': None if luck is None else round(luck, 2),
            'pregame_expected_wins': round(pre_expected, 2) if use_pregame else None,
            'pregame_basis': basis if use_pregame else None, 'wins_vs_pregame': surprise, 'performance': performance,
            'rating_expected_wins': round(expected, 2), 'wins_vs_rating': round(wins - expected, 2),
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


def trend_spread(stats):
    """FBS standard deviation of each trend measure's season value: the yardstick for a practically meaningful change."""
    vals = {}
    for row in stats.values():
        for k, v in ((row or {}).get('trend') or {}).items():
            if v.get('season') is not None:
                vals.setdefault(k, []).append(v['season'])
    out = {}
    for k, xs in vals.items():
        mean = sum(xs) / len(xs)
        out[k] = (sum((x - mean) ** 2 for x in xs) / len(xs)) ** .5 if len(xs) > 1 else None
    return out


def direction(stats_team, spread=None):
    """Overall direction counts only changes that are both statistically detectable (V8 label) and practically
    meaningful (|change| >= RULES['practical_trend_sd'] FBS SDs). Without a spread, practicality is not assessed."""
    trends = (stats_team or {}).get('trend') or {}
    detail, assessment, up, down = {}, {}, [], []
    for k in sorted(trends):
        t = trends[k]
        sd = (spread or {}).get(k)
        detectable = t.get('label') in ('improving', 'declining')
        practical = None if sd is None or t.get('change') is None else abs(t['change']) >= RULES['practical_trend_sd'] * sd
        assessment[k] = ASSESSMENT[(detectable, practical if practical is not None else detectable)]
        if detectable and practical is not False:
            (up if t['label'] == 'improving' else down).append(k)
        detail[k] = [t.get(f) for f in ('recent', 'season', 'change', 'se', 'games', 'label')]
    overall = 'improving' if up and not down else 'declining' if down and not up else 'mixed' if up and down else 'steady'
    return {'overall': overall, 'improving': up, 'declining': down, 'metrics': detail, 'assessment': assessment,
            'small_detectable': sorted(k for k, v in assessment.items() if v == 'detectable but small'),
            'large_uncertain': sorted(k for k, v in assessment.items() if v == 'large but uncertain')}


def distributions(stats):
    """Adjusted values per (side, metric) across FBS, to turn a value +/- SE into a plausible rank range."""
    out = {}
    for row in stats.values():
        for side in ('offense', 'defense'):
            for metric, r in ((row or {}).get(side) or {}).items():
                if r and r[F['adjusted']] is not None:
                    out.setdefault((side, metric), []).append(r[F['adjusted']])
    return out


def rank_range(u, side, metric, dist, higher_is_better):
    """Best and worst plausible national rank for a unit at +/- RULES['edge_rank_interval_se'] standard errors."""
    values = dist.get((side, metric))
    if not values or u.get('se') is None:
        return [u['rank'], u['rank']]
    better_high = higher_is_better.get(metric, True) == (side == 'offense')
    z = RULES['edge_rank_interval_se'] * u['se']
    rank_of = lambda v: 1 + sum(1 for x in values if (x > v if better_high else x < v))
    best, worst = (u['adjusted'] + z, u['adjusted'] - z) if better_high else (u['adjusted'] - z, u['adjusted'] + z)
    return [rank_of(best), rank_of(worst)]


def matchup(team, opp, stats, dist=None, higher_is_better=None):
    """Unit-vs-unit edges by national rank (1 = best for that side). Positive edge favors `team`. An edge is notable
    at a gap of RULES['matchup_edge_ranks'] places and `clear` only when the plausible rank ranges (+/- 1 SE, which
    widen with fewer games) do not overlap; each edge carries the sample sizes behind it."""
    a, b = stats.get(team), stats.get(opp)
    edges = []
    for metric in MATCHUP_METRICS:
        for mine, theirs, when in (('offense', 'defense', 'when it has the ball'), ('defense', 'offense', 'on defense')):
            x, y = unit(a, mine, metric), unit(b, theirs, metric)
            if x and y:
                e = {'metric': metric, 'label': label(mine, metric), 'team_side': mine, 'context': when,
                     'team_rank': x['rank'], 'opponent_rank': y['rank'], 'edge': y['rank'] - x['rank'],
                     'team_n': x['n'], 'opponent_n': y['n']}
                if dist is not None:
                    tr = rank_range(x, mine, metric, dist, higher_is_better or {})
                    orr = rank_range(y, theirs, metric, dist, higher_is_better or {})
                    e.update(team_rank_range=tr, opponent_rank_range=orr,
                             clear=tr[1] < orr[0] if e['edge'] > 0 else orr[1] < tr[0] if e['edge'] < 0 else False)
                edges.append(e)
    edges.sort(key=lambda e: -e['edge'])
    notable = RULES['matchup_edge_ranks']
    return {'advantages': [e for e in edges if e['edge'] >= notable][:2],
            'concerns': [e for e in sorted(edges, key=lambda e: e['edge']) if e['edge'] <= -notable][:2]}


def describe_edge(e, opp):
    side = 'offense' if e['team_side'] == 'offense' else 'defense'
    return (f"{side} {e['label']} ranks {_ordinal(e['team_rank'])} against {opp}'s "
            f"{_ordinal(e['opponent_rank'])}-ranked {'defense' if side == 'offense' else 'offense'}"
            + ('' if e.get('clear', True) else ' (within the uncertainty of both units)'))


def consistency(report, stats):
    """Teams whose statistics cover a different number of completed games than the report (stale or ahead)."""
    played = {}
    for g in report['schedule']:
        if g.get('completed'):
            for t in (g['home'], g['away']):
                played[t] = played.get(t, 0) + 1
    out = []
    for row in report['rankings']:
        t = row['team']
        have = (stats.get(t) or {}).get('games')
        if have is not None and have != played.get(t, 0):
            out.append({'team': t, 'report_games': played.get(t, 0), 'statistics_games': have})
    return out


def build(report, stats_doc, *, generated_at=None, pregame=None):
    # Statistics use provider names (Miami, App State, ...); the report uses roster names. Same aliases as the ledger.
    stats = {ALIASES.get(name, name): row for name, row in stats_doc.get('teams', {}).items()}
    higher = {k: v.get('offense_higher_is_better', True) for k, v in (stats_doc.get('definitions') or {}).items()}
    dist, spread = distributions(stats), trend_spread(stats)
    mismatched = consistency(report, stats)
    lagging = {m['team'] for m in mismatched}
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
        record = record_check(team, schedule, ratings, pregame=pregame)
        strengths, weaknesses = strengths_weaknesses(st, n_teams)
        trend = direction(st, spread)
        unavailable = {k: why for k, why in (
            ('statistics', None if st else 'no opponent-adjusted statistics for this program'),
            ('offense_epa', None if not st or off else 'offense efficiency not ranked'),
            ('defense_epa', None if not st or de else 'defense efficiency not ranked'),
            ('trend', None if not st or st.get('trend') else 'fewer games than the recent-form window'),
            ('schedule_rank', None if team in sos_rank else 'no completed games against rated opponents'),
            ('statistics_current', None if team not in lagging else 'statistics cover a different number of games than the results'),
        ) if why}
        upcoming = []
        for g in schedule:
            if g.get('completed') or team not in (g['home'], g['away']):
                continue
            home = g['home'] == team
            opp = g['away'] if home else g['home']
            f = forecasts.get(g['game_id'])
            p = f.get('home_win_probability') if f else None
            m = matchup(team, opp, stats, dist, higher)
            opp_rec = record_check(opp, schedule, ratings)
            upcoming.append({'game_id': g['game_id'], 'week': g.get('week'), 'opponent': opp,
                             'site': 'neutral' if g.get('neutral_site') else 'home' if home else 'away',
                             'official_win_probability': None if p is None else round(p if home else 1 - p, 4),
                             'official_margin': None if not f or f.get('home_margin') is None
                             else round(f['home_margin'] if home else -f['home_margin'], 1),
                             'opponent_rating_rank': rating_rank.get(opp),
                             'opponent_record': [opp_rec['wins'], opp_rec['losses']] if opp in ratings else None,
                             'opponent_games_measured': (stats.get(opp) or {}).get('games'),
                             'advantages': m['advantages'],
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
                          'steady': 'Steady: the last four games are within normal variation of the season.'}[trend['overall']]
                         + (' Some changes are detectable but too small to matter.' if trend['small_detectable'] else ''),
            'record': (f"{record['wins']}–{record['losses']}"
                       + (f" against {record['points_expected_wins']:.1f} wins expected from points scored and allowed"
                          if record['points_expected_wins'] is not None else '') + f": {record['verdict']}."
                       + (f" Before kickoff, {record['pregame_expected_wins']:.1f} wins were expected: "
                          f"{record['performance']}." if record['performance'] else '')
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
            opp_note = (f" {nxt['opponent']} is {_ordinal(nxt['opponent_rating_rank'])} in model strength"
                        + (f" ({nxt['opponent_record'][0]}–{nxt['opponent_record'][1]})" if nxt['opponent_record'] else '') + '.'
                        if nxt['opponent_rating_rank'] else '')
            answers['next_matchup'] = f"vs {nxt['opponent']}: {chance}.{opp_note}" + (
                f" Edge: {notes[0]}." if nxt['advantages'] else '') + (f" Concern: {notes[-1]}." if nxt['concerns'] else '')
        remaining = sum(u['official_win_probability'] for u in upcoming if u['official_win_probability'] is not None)
        answers['outlook'] = (f"Projected {row['projected_wins']:.1f} wins"
                              + (f", including {remaining:.1f} expected in {len(upcoming)} scheduled game{'s' if len(upcoming) != 1 else ''}" if upcoming else '')
                              + ('. Recent form is better than the season rating suggests.' if trend['overall'] == 'improving' else
                                 '. Recent form is weaker than the season rating suggests.' if trend['overall'] == 'declining' else
                                 '. The season rating remains the best guide.'))
        teams.append({'team': team, 'conference': (st or {}).get('conference'), 'quality': quality, 'direction': trend,
                      'record': record, 'strengths': strengths, 'weaknesses': weaknesses, 'upcoming': upcoming,
                      'projected_wins': round(row['projected_wins'], 2), 'answers': answers, 'unavailable': unavailable})
    return {'schema_version': 1, 'season': report.get('season'),
            'generated_at': generated_at or datetime.now(timezone.utc).isoformat(timespec='seconds'),
            'sources': {'report_retrieved_at': report.get('retrieved_at'), 'statistics_generated_at': stats_doc.get('generated_at'),
                        'power_definition': (stats_doc.get('method') or {}).get('power')},
            'consistency': {'statistics_match_results': not mismatched, 'mismatched_teams': mismatched,
                            'pregame_basis': None if pregame is None else
                            {b: sum(1 for v in pregame.values() if v[1] == b) for b in ('archived', 'point_in_time')}},
            'trend_spread': {k: None if v is None else round(v, 4) for k, v in sorted(spread.items())},
            'rules': RULES, 'trend_fields': ['recent', 'season', 'change', 'se', 'games', 'label'], 'teams': teams,
            'limitations': [
                'A record is called misleading only from points scored and allowed in the same games (Pythagorean '
                'expectation) at a gap of 1.5 wins; one-score results are shown alongside.',
                'Pregame expectations use the Official forecast archived before kickoff where one exists (from November 1); earlier '
                "games use a point-in-time replay of the Official method with only earlier weeks' results, computed after the "
                "fact. Wins expected from today's ratings are shown for reference only.",
                'Unit ranks describe this season against FBS opponents; FCS games are excluded from opponent adjustment.',
                'Matchup edges compare national ranks; they are context, not an additional prediction.',
                'Injuries, weather and personnel changes are not inferred.',
            ]}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--report', type=Path, default=ROOT / 'data' / 'season-2026-report.json')
    ap.add_argument('--stats', type=Path, default=ROOT / 'web' / 'public' / 'v8-team-stats.json')
    ap.add_argument('--games', type=Path, default=ROOT / 'data' / 'cfbd-2026-games.json')
    ap.add_argument('--history', type=Path, default=ROOT / 'data' / 'pregame-2026-history.json')
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args(argv)
    from .parity import load_baseline
    history = json.loads(args.history.read_text()) if args.history.exists() else {}
    pregame = pregame_probabilities(json.loads(args.games.read_text()), load_baseline()[0], history)
    doc = build(json.loads(args.report.read_text()), json.loads(args.stats.read_text()), pregame=pregame)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(doc, separators=(',', ':'), allow_nan=False) + '\n')
    flagged = sum(t['record']['verdict'] != 'record matches performance' for t in doc['teams'])
    if doc['consistency']['mismatched_teams']:
        print(f"team outlook: WARNING statistics and results disagree for {len(doc['consistency']['mismatched_teams'])} teams")
    print(f"team outlook: {len(doc['teams'])} teams, {flagged} misleading records, "
          f"{sum(len(t['upcoming']) for t in doc['teams'])} upcoming team-games")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
