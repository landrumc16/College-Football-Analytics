"""National intelligence (Version 10, M6): evidence-backed classifications for Playoffs -> Contenders & Pretenders.

  python -m cfb_analytics.national_intelligence --outlook /tmp/v10-evidence/v10-team-outlook.json --output out.json

Built from the team outlook (V10 M4), the season report, the retained statistics and the laboratory's registered study
results. Every classification names its rule and the study behind it, and says whether that support is a supported
historical finding (the study met its registered rule on the reused 2022-2025 holdout; not yet independently confirmed)
or descriptive context. The classification cutoffs themselves were never tested as predictive rules: every rule is
labelled an untested threshold. Prospective predictions come only from the Official model's published probabilities.
Nothing here changes a prediction, rating or ranking.
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STUDIES = ROOT / 'research' / 'v10' / 'studies'
SUPPORTED, DESCRIPTIVE = 'supported historical finding (reused holdout)', 'descriptive'
CONFIRMED = 'independently confirmed'            # reserved: needs a pre-registered fresh-season confirmation (none yet)
UNTESTED = 'untested threshold'                  # every classification cutoff below: chosen, never validated as a rule
# Statistics-provider conference names -> season report names.
CONFERENCES = {'American Athletic': 'American', 'FBS Independents': 'Independent', 'Mid-American': 'MAC'}


def _study(sid):
    try:
        return json.loads((STUDIES / f'{sid}.json').read_text())
    except (OSError, ValueError):
        return None


def evidence(sid):
    s = _study(sid)
    if not s:
        return {'study': sid, 'status': 'study unavailable', 'finding': None}
    from .lab.runner import data_quality_notes      # material data-quality limitation, stated wherever used
    return {'study': sid, 'title': s['title'], 'status': SUPPORTED if s['conclusion'] == 'supported' else DESCRIPTIVE,
            'conclusion': s['conclusion'], 'finding': s['finding'], 'limitations': data_quality_notes().get(sid, [])}


def _q(team):
    return team.get('quality') or {}


def _rank(team, key):
    return (_q(team).get(key) or {}).get('rank')


def championship_profile(teams, k=15):
    rows = [t for t in teams if (_rank(t, 'offense_epa') or 999) <= k and (_rank(t, 'defense_epa') or 999) <= k]
    return {'rule': f'offense and defense both top {k} in opponent-adjusted EPA per play (full season to date)',
            'evidence': evidence('R4'),
            'teams': [{'team': t['team'], 'offense_rank': _rank(t, 'offense_epa'), 'defense_rank': _rank(t, 'defense_epa'),
                       'record': [t['record']['wins'], t['record']['losses']]} for t in sorted(rows, key=lambda t: _q(t)['rating_rank'])]}


def _ranked(team, poll, cutoff=25):
    return team['team'] in poll or (_q(team).get('rating_rank') or 999) <= cutoff


def vulnerable_contenders(teams, poll):
    out = []
    for t in teams:
        r = t['record']
        close_w, close_l = (r.get('one_score_record') or [0, 0])
        lucky_points = (r.get('wins_vs_points') or 0) >= 1.0
        lucky_close = close_w >= 3 and close_w / max(1, close_w + close_l) >= 0.75
        if _ranked(t, poll) and (lucky_points or lucky_close):
            out.append({'team': t['team'], 'poll_rank': poll.get(t['team']), 'model_rank': _q(t).get('rating_rank'),
                        'record': [r['wins'], r['losses']], 'wins_above_points': r.get('wins_vs_points'),
                        'one_score_record': [close_w, close_l],
                        'reason': ' and '.join(x for x, on in (('record ahead of scoring margin', lucky_points),
                                                                 ('heavy reliance on one-score wins', lucky_close)) if on)})
    return {'rule': 'ranked (AP or model top 25) with wins at least 1.0 above points-expected wins, or 3+ one-score wins at a 75%+ rate',
            'evidence': [evidence('R5'), evidence('R8')],
            'teams': sorted(out, key=lambda x: x['model_rank'] or 999)}


def emerging_programs(teams):
    out = []
    for t in teams:
        r = t['record']
        if (r.get('wins_vs_points') or 0) <= -1.0 and (_q(t).get('rating_rank') or 999) <= 60:
            out.append({'team': t['team'], 'model_rank': _q(t)['rating_rank'], 'record': [r['wins'], r['losses']],
                        'wins_below_points': r.get('wins_vs_points'), 'direction': (t.get('direction') or {}).get('overall')})
    return {'rule': 'model top 60 with wins at least 1.0 below points-expected wins (scoring margin ahead of record)',
            'evidence': evidence('R7'), 'teams': sorted(out, key=lambda x: x['wins_below_points'])}


def misleading_records(teams):
    rows = [{'team': t['team'], 'verdict': t['record']['verdict'], 'record': [t['record']['wins'], t['record']['losses']],
             'wins_vs_points': t['record'].get('wins_vs_points'), 'wins_vs_pregame': t['record'].get('wins_vs_pregame')}
            for t in teams if t['record'].get('verdict') and t['record']['verdict'] != 'record matches performance']
    return {'rule': 'team outlook verdict (record versus points-expected and pregame-expected wins)',
            'evidence': [evidence('R5'), evidence('R7')], 'teams': sorted(rows, key=lambda x: -abs(x['wins_vs_points'] or 0))}


def upset_watch(teams, stats, max_favorite=0.80):
    """Upcoming games where the underdog's offense is more explosive than the favorite's (R3 trait)."""
    from .team_outlook import unit
    by = {t['team']: t for t in teams}
    seen, out = set(), []
    for t in teams:
        for g in t.get('upcoming', []):
            p = g.get('official_win_probability')
            if p is None or g['game_id'] in seen:
                continue
            seen.add(g['game_id'])
            fav, dog = (t['team'], g['opponent']) if p >= 0.5 else (g['opponent'], t['team'])
            pf = max(p, 1 - p)
            if pf > max_favorite or dog not in by:
                continue
            fe, de = unit(stats.get(fav), 'offense', 'expl'), unit(stats.get(dog), 'offense', 'expl')
            if not fe or not de or de['rank'] >= fe['rank']:
                continue
            out.append({'game_id': g['game_id'], 'week': g.get('week'), 'favorite': fav, 'underdog': dog,
                        'stated_upset_chance': round(1 - pf, 3), 'underdog_explosive_rank': de['rank'],
                        'favorite_explosive_rank': fe['rank']})
    return {'rule': f'favorite at {max_favorite:.0%} or less and the underdog offense more explosive (adjusted explosive-play rank)',
            'evidence': evidence('R3'),
            'note': 'The stated chance is the published model probability. R3 found explosive underdogs won more often than '
                    'stated in the replay; the size is shown in the study, and the probability itself is not adjusted.',
            'games': sorted(out, key=lambda x: -x['stated_upset_chance'])}


def _season_units(season):
    from . import v8_stats as st
    from .lab import data as D
    rows = [r for r in D.team_games(season) if r['season_type'] == 'regular']
    fit = st.adjust(st.pair_units(rows), 'epa', iterations=80)
    fbs = {r['team'] for r in rows if r['team_fbs']}
    if not fit:
        return {}
    off = sorted((t for t in fit['off'] if t in fbs), key=lambda t: -fit['off'][t])
    de = sorted((t for t in fit['def'] if t in fbs), key=lambda t: fit['def'][t])
    return {t: (off.index(t) + 1, de.index(t) + 1) for t in off if t in de}


def historical_comparisons(teams, top=25, k=3):
    """Nearest 2016-2025 regular seasons by opponent-adjusted offense and defense rank and win rate, and how they finished."""
    from .lab import data as D
    recs = D.records()
    pool = []
    for season in [s for s in D.HISTORICAL_SEASONS if s not in D.ATYPICAL]:
        polls = D.weekly_ap(season)
        final = polls[-1][1] if polls else {}
        for team, (o, d) in _season_units(season).items():
            rec = recs.get(season, {}).get(team)
            if not rec:
                continue
            g = rec['wins'] + rec['losses'] + rec.get('ties', 0)
            pool.append({'season': season, 'team': team, 'off': o, 'def': d, 'win_pct': rec['wins'] / g if g else 0,
                         'final_ap': final.get(team)})
    out = []
    for t in sorted(teams, key=lambda t: _q(t).get('rating_rank') or 999)[:top]:
        o, d = _rank(t, 'offense_epa'), _rank(t, 'defense_epa')
        r = t['record']
        if o is None or d is None:
            continue
        wp = r['wins'] / max(1, r['wins'] + r['losses'])
        dist = lambda p: ((p['off'] - o) / 10) ** 2 + ((p['def'] - d) / 10) ** 2 + ((p['win_pct'] - wp) / 0.1) ** 2
        near = sorted(pool, key=dist)[:k]
        out.append({'team': t['team'], 'offense_rank': o, 'defense_rank': d, 'record': [r['wins'], r['losses']],
                    'comparables': [{'season': p['season'], 'team': p['team'], 'offense_rank': p['off'], 'defense_rank': p['def'],
                                     'final_ap': p['final_ap']} for p in near]})
    return {'rule': 'three nearest 2016-2025 regular seasons by adjusted offense rank, defense rank and win rate',
            'evidence': {'study': None, 'status': DESCRIPTIVE, 'finding': 'Similarity is descriptive context, not a forecast.'},
            'teams': out}


def ranking_movement(poll_history, poll_now):
    """AP movement this season: weeks ranked, best and worst rank, net change since the preseason poll, volatility."""
    from .lab import stats as S
    releases = [ranks for _, ranks in poll_history]
    if poll_now and (not releases or releases[-1] != poll_now):     # never count the same release twice
        releases.append(poll_now)
    if not releases:
        return {'teams': []}
    teams = sorted({t for r in releases for t in r})
    rows = []
    for team in teams:
        ranks = [r.get(team) for r in releases]
        on = [x for x in ranks if x is not None]
        moves = [b - a for a, b in zip(ranks, ranks[1:]) if a is not None and b is not None]
        rows.append({'team': team, 'weeks_ranked': len(on), 'releases': len(releases), 'preseason': ranks[0],
                     'current': ranks[-1], 'best': min(on), 'worst': max(on),
                     'net_change': (ranks[0] - ranks[-1]) if ranks[0] and ranks[-1] else None,
                     'average_weekly_move': round(S.mean([abs(m) for m in moves]), 2) if moves else None})
    rows.sort(key=lambda r: (r['current'] is None, r['current'] or 99, -r['weeks_ranked']))
    return {'rule': 'weekly AP releases this season (research archive) plus the current published poll',
            'evidence': evidence('R12'), 'teams': rows}


def conference_strength(report, season):
    """Season report's average rating by conference, plus this season's results against other FBS conferences."""
    from .lab import data as D
    cross = defaultdict(lambda: {'games': 0, 'wins': 0, 'margin': 0})
    for g in D.games(season):
        if not (g['home_fbs'] and g['away_fbs']) or g['home_conf'] == g['away_conf'] or g['season_type'] != 'regular':
            continue
        for conf, pf, pa in ((g['home_conf'], g['home_score'], g['away_score']), (g['away_conf'], g['away_score'], g['home_score'])):
            c = cross[CONFERENCES.get(conf, conf)]
            c['games'] += 1
            c['wins'] += pf > pa
            c['margin'] += pf - pa
    rows = []
    for c in report.get('conference_strength', []):
        x = cross.get(c['conference'], {'games': 0})
        rows.append({'conference': c['conference'], 'teams': c['teams'], 'average_rating': round(c['average_rating'], 2),
                     'cross_conference_games': x['games'],
                     'cross_conference_win_rate': round(x['wins'] / x['games'], 3) if x['games'] else None,
                     'cross_conference_margin': round(x['margin'] / x['games'], 1) if x['games'] else None})
    return {'rule': 'average model rating by conference (season report) and regular-season results against other FBS conferences',
            'evidence': {'study': None, 'status': DESCRIPTIVE, 'finding': 'Results against other conferences are descriptive.'},
            'conferences': rows}


def build(outlook, report, stats_doc, poll_snapshot, poll_history, *, season=2026):
    from .forecast_ledger import ALIASES
    from .lab import data as D
    D.reset_receipts()
    teams = outlook['teams']
    stats = {ALIASES.get(n, n): row for n, row in (stats_doc.get('teams') or {}).items()}
    poll = {ALIASES.get(r['team'], r['team']): r['rank'] for r in (poll_snapshot or {}).get('ap_top25', [])}
    poll_history = [(label, {ALIASES.get(t, t): r for t, r in ranks.items()}) for label, ranks in poll_history]
    doc = {'schema_version': 1, 'season': season, 'generated_from': {'outlook_generated_at': outlook.get('generated_at'),
                                                                     'report_retrieved_at': report.get('retrieved_at')},
           'classifications': {
               'championship_profile': championship_profile(teams),
               'vulnerable_contenders': vulnerable_contenders(teams, poll),
               'emerging_programs': emerging_programs(teams),
               'misleading_records': misleading_records(teams),
               'upset_watch': upset_watch(teams, stats)},
           'history': {'comparisons': historical_comparisons(teams),
                       'ranking_movement': ranking_movement(poll_history, poll),
                       'conference_strength': conference_strength(report, season)},
           'evidence_levels': {'descriptive': 'an observation about past or current results; no predictive claim',
                               'supported historical finding (reused holdout)': 'the supporting study met its pre-registered '
                               'rule on 2022-2025 games, a holdout already used by earlier versions; not independently confirmed',
                               'independently confirmed': 'none yet: requires a frozen study confirmed on a fresh season',
                               'prospective prediction': 'only the Official model probabilities shown elsewhere in the app'},
           'policy': 'Descriptive observations, supported historical findings and prospective predictions are different things. '
                     'A supported historical finding met its pre-registered rule on the reused 2022-2025 holdout and has not '
                     'been independently confirmed. Every classification cutoff is an untested threshold, not a validated '
                     'predictive rule. Only the Official model publishes predictions; no classification changes one.'}
    for section in doc['classifications'].values():
        section['threshold_status'] = UNTESTED
    doc['data_receipts'] = D.receipts()
    return doc


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--outlook', type=Path, required=True)
    ap.add_argument('--report', type=Path, default=ROOT / 'data' / 'season-2026-report.json')
    ap.add_argument('--stats', type=Path, default=ROOT / 'web' / 'public' / 'v8-team-stats.json')
    ap.add_argument('--polls', type=Path, default=ROOT / 'data' / 'poll-2026-snapshot.json')
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args(argv)
    from .lab import data as D
    report = json.loads(args.report.read_text())
    doc = build(json.loads(args.outlook.read_text()), report, json.loads(args.stats.read_text()),
                json.loads(args.polls.read_text()), D.weekly_ap(report.get('season', 2026)))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(doc, separators=(',', ':'), allow_nan=False) + '\n')
    c = doc['classifications']
    print(f"national intelligence: {len(c['championship_profile']['teams'])} championship profiles, "
          f"{len(c['vulnerable_contenders']['teams'])} vulnerable contenders, {len(c['emerging_programs']['teams'])} emerging, "
          f"{len(c['upset_watch']['games'])} upset-watch games")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
