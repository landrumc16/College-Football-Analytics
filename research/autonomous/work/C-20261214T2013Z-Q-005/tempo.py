"""Q-005: after a coaching change moves tempo sharply in year 1, does it persist in year 2?

Preregistered in preregistration.md (commit 3958524, pushed before analysis). Regular season only (R-POST); 2025 never
loaded (R-2025-W6-14). Reuses portability_study.season_table restricted to regular-season games.
Run from the repository root: python3 -I research/autonomous/work/C-20261214T2013Z-Q-005/tempo.py
"""
import gzip, importlib.util, json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('ps', ROOT / 'research/v10/identity/portability_study.py')
ps = importlib.util.module_from_spec(spec); spec.loader.exec_module(ps)
_load = ps.load
ps.load = lambda season: [r for r in _load(season) if r.get('season_type') == 'regular']
ALIAS = {'App State': 'Appalachian State', 'Miami': 'Miami (FL)', 'Sam Houston': 'Sam Houston State', 'UL Monroe': 'ULM'}
canon = lambda t: ALIAS.get(t, t)
SEASONS = range(2016, 2025)
M = 'secs_per_play_gs_pct'


def build():
    tab = {s: {canon(t): v.get(M) for t, v in ps.season_table(s)[0].items()} for s in SEASONS}
    coach = {}
    for r in json.load(gzip.open(ROOT / 'research/v6/foundation.json.gz'))['team_seasons']:
        c = r.get('coaching') or {}
        coach[(canon(r['team']), r['season'])] = (c.get('unambiguous_dominant_coach'), c.get('consecutive_observed_seasons'))
    rows = []
    for s0 in range(2017, 2024):
        for t, y1 in tab[s0].items():
            p, y2 = tab[s0 - 1].get(t), tab[s0 + 1].get(t)
            u0, ty0 = coach.get((t, s0), (None, None)); u1, ty1 = coach.get((t, s0 + 1), (None, None))
            if None in (p, y1, y2) or not (u0 and u1 and ty0 and ty1 == ty0 + 1):
                continue
            rows.append({'team': t, 's0': s0, 'group': 'change' if ty0 == 1 else 'comparison',
                         'prior': p, 'D1': y1 - p, 'D2': y2 - p})
    return rows


def fit(rs):
    X = np.array([[1, r['D1'], r['prior'] - 50] for r in rs], float); y = np.array([r['D2'] for r in rs], float)
    return np.linalg.lstsq(X, y, rcond=None)[0]


def analyse(rows, thr, reps=2000):
    sharp = [r for r in rows if abs(r['D1']) >= thr]
    g = {k: [r for r in sharp if r['group'] == k] for k in ('change', 'comparison')}
    teams = sorted({r['team'] for r in sharp}); by = {t: [r for r in sharp if r['team'] == t] for t in teams}
    rng = np.random.default_rng(20261214); bc, bn, bd = [], [], []
    for _ in range(reps):
        s = [r for i in rng.choice(len(teams), len(teams)) for r in by[teams[i]]]
        c = [r for r in s if r['group'] == 'change']; n = [r for r in s if r['group'] == 'comparison']
        if len(c) < 5 or len(n) < 5:
            continue
        a, b = fit(c)[1], fit(n)[1]; bc.append(a); bn.append(b); bd.append(a - b)
    ci = lambda v: [round(float(np.percentile(v, 2.5)), 3), round(float(np.percentile(v, 97.5)), 3)]
    out = {'threshold_pct_points': thr}
    for k, rs in g.items():
        co = fit(rs)
        out[k] = {'n': len(rs), 'n_teams': len({r['team'] for r in rs}), 'mean_abs_D1': round(float(np.mean([abs(r['D1']) for r in rs])), 1),
                  'beta': round(float(co[1]), 3), 'ci95_beta': ci(bc if k == 'change' else bn),
                  'g_prior': round(float(co[2]), 3),
                  'share_same_sign_D2': round(float(np.mean([np.sign(r['D2']) == np.sign(r['D1']) for r in rs])), 2),
                  'mean_ratio_D2_over_D1': round(float(np.mean([r['D2'] / r['D1'] for r in rs])), 2)}
    out['beta_difference_change_minus_comparison'] = round(out['change']['beta'] - out['comparison']['beta'], 3)
    out['ci95_difference'] = ci(bd)
    return out


def main():
    rows = build()
    prim, sens = analyse(rows, 25), analyse(rows, 15)
    c = prim['change']
    if c['n'] < 25:
        verdict = 'suspended'
    elif c['ci95_beta'][0] >= .5 and prim['ci95_difference'][0] > 0:
        verdict = 'supported'
    elif c['ci95_beta'][1] < .5:
        verdict = 'contradicted'
    else:
        verdict = 'mixed'
    doc = {'question': 'Q-005', 'seasons': list(SEASONS), 'excluded': ['postseason (R-POST)', '2025 (R-2025-W6-14)'],
           'measure': M + ' (game-state-adjusted seconds per play percentile; regular season)', 'n_rows': len(rows),
           'primary_threshold_25': prim, 'descriptive_threshold_15': sens, 'preregistered_verdict': verdict}
    (HERE / 'tempo.json').write_text(json.dumps(doc, indent=1) + '\n')
    return doc


if __name__ == '__main__':
    print(json.dumps(main(), indent=1))
