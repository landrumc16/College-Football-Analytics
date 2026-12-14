"""Independent review checks for C-20261214T0414Z-Q-002 (reviewer: research desk A).

Alternative specifications of the preregistered ppd model, reusing decline.py's data assembly and OLS:
  A  M1 + ppd percentile two seasons prior (regression-to-the-mean / persistent-level control)
  B  M1 + returning passing PPA share (percentPassingPPA; quarterback-continuity channel)
  C  M1 + returning^2 (nonlinear returning production)
  D  M1 dropping the 10% of change seasons with the lowest returning share (leverage check)
Team-clustered bootstrap, 1000 reps, seed 20261215. Regular season only; 2025 never loaded.
Run from repo root: python3 -I research/autonomous/reviews/C-20261214T0414Z-Q-002-check.py
"""
import importlib.util, json, random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
W = ROOT / 'research/autonomous/work/C-20261214T0414Z-Q-002'
spec = importlib.util.spec_from_file_location('decline', W / 'decline.py')
d = importlib.util.module_from_spec(spec); spec.loader.exec_module(d)
OUT = Path(__file__).resolve().with_suffix('.json')
rng = random.Random(20261215)

tables = {s: {d.canon(t): v for t, v in d.ps.season_table(s)[0].items()} for s in range(2016, 2025)}
found = {(d.canon(r['team']), r['season']): (r.get('coaching') or {})
         for r in json.load(d.gzip.open(ROOT / 'research/v6/foundation.json.gz'))['team_seasons']}
ret, retp = {}, {}
for s in d.TARGETS:
    for t, v in json.load(open(ROOT / f'data/knowledge/acquired/returning-{s}.json'))['data'].items():
        if v.get('percentPPA') is not None:
            ret[(d.canon(t), s)] = 100 * v['percentPPA']
            if v.get('percentPassingPPA') is not None:
                retp[(d.canon(t), s)] = 100 * v['percentPassingPPA']
rows = []
for s in d.TARGETS:
    for t, cur in tables[s].items():
        c = found.get((t, s)) or {}
        if not c.get('unambiguous_dominant_coach'):
            continue
        change = c.get('consecutive_observed_seasons') == 1
        if not change and not c.get('same_dominant_coach_as_prior_season'):
            continue
        prior = tables[s - 1].get(t)
        if not prior or prior.get('ppd_adj_pct') is None or cur.get('ppd_adj_pct') is None or (t, s) not in ret:
            continue
        p2 = tables.get(s - 2, {}).get(t)
        rows.append({'team': t, 'season': s, 'change': int(change), 'ret': ret[(t, s)], 'retp': retp.get((t, s)),
                     'ppd': cur['ppd_adj_pct'], 'prev': prior['ppd_adj_pct'],
                     'prev2': p2.get('ppd_adj_pct') if p2 else None})

cut = sorted(r['ret'] for r in rows if r['change'])[len([r for r in rows if r['change']]) // 10]
SPECS = {
    'M1_reproduced': (lambda r: True, lambda r: [1, r['prev'], r['ret'], r['change']]),
    'A_plus_two_seasons_prior': (lambda r: r['prev2'] is not None, lambda r: [1, r['prev'], r['prev2'], r['ret'], r['change']]),
    'A_base_M1_same_rows': (lambda r: r['prev2'] is not None, lambda r: [1, r['prev'], r['ret'], r['change']]),
    'B_plus_returning_passing': (lambda r: r['retp'] is not None, lambda r: [1, r['prev'], r['ret'], r['retp'], r['change']]),
    'C_returning_squared': (lambda r: True, lambda r: [1, r['prev'], r['ret'], r['ret'] ** 2 / 100, r['change']]),
    'D_drop_lowest_decile_change_returning': (lambda r: not (r['change'] and r['ret'] < cut), lambda r: [1, r['prev'], r['ret'], r['change']]),
}


def coef(rs, xf):
    return d.solve([xf(r) for r in rs], [r['ppd'] for r in rs])[-1]


out = {}
for name, (sel, xf) in SPECS.items():
    rs = [r for r in rows if sel(r)]
    teams = sorted({r['team'] for r in rs}); by = {t: [r for r in rs if r['team'] == t] for t in teams}
    bs = sorted(coef([r for t in rng.choices(teams, k=len(teams)) for r in by[t]], xf) for _ in range(1000))
    out[name] = {'n': len(rs), 'n_change': sum(r['change'] for r in rs), 'change_coef': round(coef(rs, xf), 2),
                 'ci95': [round(bs[25], 2), round(bs[974], 2)]}
OUT.write_text(json.dumps(out, indent=1) + '\n')
print(json.dumps(out, indent=1))
