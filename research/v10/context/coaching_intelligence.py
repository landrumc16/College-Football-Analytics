"""Coaching and program persistence beyond statistical expectation (coaching-preregistration.md, 281b8a58).

C1/C2 are confirmatory program-season tests. The twelve CFP head-coach profiles are descriptive only. Head-coach
tenures are public record [P], restricted to seasons in our data (2016-2026). Writes coaching-results.json.
Usage: coaching_intelligence.py <isd-lite directory>   (weather is not used; the directory satisfies the shared builder)
"""
import json, math, sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import matchup_dynamics as md  # noqa: E402
from environment_components import boot, slope, mean  # noqa: E402

TENURE = {  # current head coach during seasons in our data [P]
    'Georgia': ('Kirby Smart', 2016), 'Utah': ('Morgan Scalley', 2026), 'Notre Dame': ('Marcus Freeman', 2022),
    'Wake Forest': ('Jake Dickert (departing; interim Justin Kramer for the CFP)', 2025), 'Texas': ('Steve Sarkisian', 2021),
    'Tennessee': ('Josh Heupel', 2021), 'Miami': ('Mario Cristobal', 2022), 'BYU': ('Kalani Sitake', 2016),
    'Indiana': ('Curt Cignetti', 2024), 'Texas Tech': ('Joey McGuire', 2022), 'Iowa': ('Kirk Ferentz', 2016),
    'Boise State': ('Spencer Danielson', 2024)}
PREV = {'Utah': ('Kyle Whittingham', 2016, 2025), 'Wake Forest': ('Dave Clawson', 2016, 2024)}


def main(lite):
    G = md.build(lite)
    for x in G:
        x['key'] = frozenset((x['home'], x['away']))
    cnt = defaultdict(int)
    for x in G:
        cnt[(x['season'], x['key'])] += 1
    fit = [(x['d'], int(x['home_site']), x['margin']) for x in G if 2016 <= x['season'] <= 2020 and cnt[(x['season'], x['key'])] == 1]
    a, b, h = md.ols3(fit)
    tg = []  # team-game records
    raw = {}
    for season in range(2016, 2027):
        rows, by_game, by_team = md.frames(season)
        for r in rows:
            raw[(r['game_id'], r['team'])] = r
    for x in G:
        exp = a + b * x['d'] + h * int(x['home_site']); res = x['margin'] - exp
        for team, sign in ((x['home'], 1), (x['away'], -1)):
            r = raw[(x['game_id'], team)]
            tg.append({'season': x['season'], 'date': x['date'], 'team': team, 'opp': x['away'] if sign == 1 else x['home'],
                       'res': sign * res, 'exp': sign * exp, 'margin': sign * x['margin'], 'off': r['off']})
    by_ts = defaultdict(list)
    for t in tg:
        by_ts[(t['team'], t['season'])].append(t)
    prof = {}
    for k, v in by_ts.items():
        if len(v) < 6:
            continue
        lp = sum(t['off'].get('late_plays', 0) or 0 for t in v); ls = sum(t['off'].get('late_succ', 0) or 0 for t in v)
        pl = sum(t['off']['plays'] for t in v); sc = sum(t['off']['succ'] for t in v)
        prof[k] = {'res': mean([t['res'] for t in v]), 'finish': (ls / lp - sc / pl) if lp >= 20 and pl else None}

    def pairs(t0, t1, key):
        out = []
        for (team, s), p in prof.items():
            q = prof.get((team, s + 1))
            if t0 <= s <= t1 and q and p[key] is not None and q[key] is not None:
                out.append((p[key], q[key]))
        return out
    res = {}
    for name, key, thr in (('C1', 'res', 0.2), ('C2', 'finish', 0.2)):
        r = {}
        for lab, (t0, t1) in (('development', (2016, 2019)), ('validation', (2021, 2024)), ('descriptive_2025_to_2026', (2025, 2025))):
            it = pairs(t0, t1, key)
            r[lab] = md.summarize(slope, it, 1, thr)
        res[name] = r
    ps = sorted((v['validation']['p'], k) for k, v in res.items())
    passed = set()
    for i, (p, k) in enumerate(ps, 1):
        if p <= 0.05 * i / len(ps):
            passed = {kk for _, kk in ps[:i]}
    for k, v in res.items():
        d, vv = v['development']['estimate'], v['validation']['estimate']
        v['bh_pass'] = k in passed
        v['verdict'] = 'supported' if d > 0 and vv > 0 and vv >= v['validation']['threshold'] and k in passed else (
            'consistent, below threshold' if d > 0 and vv > 0 and k in passed else 'inconclusive')

    # descriptive CFP coach profiles
    R = md.rematches([dict(x, res=x['margin'] - (a + b * x['d'] + h * int(x['home_site']))) for x in G])
    days = lambda p, q: (datetime.fromisoformat(q.replace('Z', '+00:00')) - datetime.fromisoformat(p.replace('Z', '+00:00'))).days

    def profile(team, start, end=2026):
        v = sorted((t for t in tg if (team is None or t['team'] == team) and start <= t['season'] <= end), key=lambda t: (t['team'], t['date']))
        after_l, after_w, rest = [], [], []
        for p, q in zip(v, v[1:]):
            if p['season'] != q['season'] or p['team'] != q['team']:
                continue
            (after_l if p['margin'] < 0 else after_w).append(q['res'])
            if days(p['date'], q['date']) >= 13:
                rest.append(q['res'])
        if team is None:
            fin = [p['finish'] for (t, s), p in prof.items() if start <= s <= end and p['finish'] is not None]
        else:
            fin = [prof[(team, s)]['finish'] for s in range(start, end + 1) if (team, s) in prof and prof[(team, s)]['finish'] is not None]
        rm = [] if team is None else [e for e in R if team in e['teams'] and start <= e['season'] <= end]
        rm_out = [{'season': e['season'], 'opponent': [t for t in e['teams'] if t != team][0],
                   'first_margin': e['first_margin_fixed'] if e['fixed'] == team else -e['first_margin_fixed'],
                   'second_margin': e['second_margin_fixed'] if e['fixed'] == team else -e['second_margin_fixed'],
                   'second_residual': e['r2'] if e['fixed'] == team else -e['r2']} for e in rm]
        r1 = lambda xs: None if not xs else round(mean(xs), 1)
        return {'games': len(v), 'mean_residual': r1([t['res'] for t in v]),
                'residual_sd': round(math.sqrt(mean([(t['res'] - mean([u['res'] for u in v])) ** 2 for t in v])), 1) if v else None,
                'after_loss': {'n': len(after_l), 'mean_residual': r1(after_l)}, 'after_win': {'n': len(after_w), 'mean_residual': r1(after_w)},
                'as_clear_underdog': {'n': sum(1 for t in v if t['exp'] <= -7), 'mean_residual': r1([t['res'] for t in v if t['exp'] <= -7])},
                'as_clear_favourite': {'n': sum(1 for t in v if t['exp'] >= 7), 'mean_residual': r1([t['res'] for t in v if t['exp'] >= 7])},
                'after_13_plus_days_rest': {'n': len(rest), 'mean_residual': r1(rest)},
                'finishing_mean': None if not fin else round(mean(fin), 3), 'finishing_seasons': len(fin), 'rematches': rm_out,
                'by_season': {} if team is None else {s: round(prof[(team, s)]['res'], 1) for s in range(start, end + 1) if (team, s) in prof}}
    coaches = {}
    for team, (coach, start) in TENURE.items():
        coaches[team] = {'coach': coach, 'since_season': start, 'source_label': 'P (public record)', 'profile': profile(team, start)}
    for team, (coach, s0, s1) in PREV.items():
        coaches[team]['previous_coach'] = {'coach': coach, 'seasons': [s0, s1], 'profile': profile(team, s0, s1)}
    sd_all = math.sqrt(mean([p['res'] ** 2 for p in prof.values()]))
    doc = {'kind': 'coaching_results', 'preregistration': 'coaching-preregistration.md (281b8a58)',
           'model': {'a': round(a, 3), 'b': round(b, 3), 'home': round(h, 3)}, 'program_seasons': len(prof),
           'program_season_residual_rms': round(sd_all, 2), 'confirmatory': res,
           'population_baseline_2016_2026': profile(None, 2016, 2026),
           'expectation_caveat': 'The margin expectation uses season-to-date scoring without schedule adjustment, so strong programs that play strong schedules tend to show positive residuals. Compare a coach with the population baseline and within the coach (after loss vs after win), not across coaches.',
           'cfp_coaches_descriptive': coaches}
    (HERE / 'coaching-results.json').write_text(json.dumps(doc, indent=1) + '\n')
    for k, v in res.items():
        print(k, {l: (v[l]['n'], v[l]['estimate'], v[l].get('ci95'), v[l].get('p')) for l in ('development', 'validation', 'descriptive_2025_to_2026')}, v['verdict'])


if __name__ == '__main__':
    main(sys.argv[1])
