"""Q-004: do lasting-cohort tenure gains exceed what selection on early performance alone would produce?

Preregistered in preregistration.md (pushed before analysis, commit bba24fb). Regular season only (R-POST);
2025 never loaded (R-2025-W6-14). Reuses portability_study.season_table restricted to regular-season games.
Run from the repository root:
    python3 -I research/autonomous/work/C-20261214T0815Z-Q-004/survivorship.py
"""
import gzip, importlib.util, json, sys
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
MEAS = ['ppd_adj', 'pass_sr_adj', 'rush_sr_adj']
REPS = 2000


def build():
    tables = {s: {canon(t): v for t, v in ps.season_table(s)[0].items()} for s in SEASONS}
    wins = {}
    for s in SEASONS:
        for r in ps.load(s):
            w = wins.setdefault((canon(r['team']), s), [0, 0])
            w[0] += r['pf'] > r['pa']; w[1] += 1
    wp = {k: 100 * a / n for k, (a, n) in wins.items() if n}
    coach = {}
    for r in json.load(gzip.open(ROOT / 'research/v6/foundation.json.gz'))['team_seasons']:
        if r['season'] in SEASONS:
            c = r.get('coaching') or {}
            coach[(canon(r['team']), r['season'])] = (c.get('unambiguous_dominant_coach'), c.get('consecutive_observed_seasons'))
    rho = {}
    for m in MEAS:
        rho[m] = {}
        for k in (1, 2, 3, 4):
            xs = [(tables[s][t][m + '_pct'], tables[s + k][t][m + '_pct']) for s in SEASONS if s + k in tables
                  for t in tables[s] if t in tables[s + k]]
            a, b = np.array(xs, float).T
            rho[m][k] = float(np.corrcoef(a, b)[0, 1])

    def window(t, s0):
        """Excess vectors for seasons s0..s0+3 relative to s0-1, plus win pct s0..s0+2; None if incomplete."""
        if any(t not in tables.get(s, {}) for s in range(s0 - 1, s0 + 4)) or any((t, s) not in wp for s in range(s0, s0 + 3)):
            return None
        ex = {m: [tables[s0 + k - 1][t][m + '_pct'] - (50 + rho[m][k] * (tables[s0 - 1][t][m + '_pct'] - 50))
                  for k in (1, 2, 3, 4)] for m in MEAS}
        return {'team': t, 's0': s0, 'ex': ex, 'wp': [wp[(t, s)] for s in range(s0, s0 + 3)]}

    starts, windows = [], []
    for s0 in range(2017, 2022):
        for t in tables[s0]:
            u, ty = coach.get((t, s0), (None, None))
            w = window(t, s0)
            if w is None:
                continue
            is_start = bool(u) and ty == 1
            w['is_start'] = is_start
            if is_start:
                lasted = all((coach.get((t, s0 + k)) or (None, None)) == (True, k + 1) for k in (1, 2, 3))
                w['lasted'] = int(lasted)
                starts.append(w)
            windows.append(w)
    # 2016 starts: prior season 2015 not in tables, so not usable (stated: observed starts 2017-2021 in practice)
    return starts, windows, rho


def X(ws, wins=True):
    return np.array([w['ex']['ppd_adj'][:3] + (w['wp'] if wins else []) for w in ws], float)


def logit(Xm, y, ridge=1e-3):
    mu, sd = Xm.mean(0), Xm.std(0) + 1e-9
    Z = np.c_[np.ones(len(Xm)), (Xm - mu) / sd]
    b = np.zeros(Z.shape[1])
    for _ in range(50):
        p = 1 / (1 + np.exp(-Z @ b))
        H = Z.T @ (Z * (p * (1 - p))[:, None]) + ridge * np.eye(len(b))
        step = np.linalg.solve(H, Z.T @ (y - p) - ridge * b)
        b += step
        if np.abs(step).max() < 1e-8:
            break
    return lambda Xn: 1 / (1 + np.exp(-np.c_[np.ones(len(Xn)), (Xn - mu) / sd] @ b)), b


def stats(starts, windows, include_starts=False, wins=True):
    y = np.array([w['lasted'] for w in starts], float)
    pred, b = logit(X(starts, wins), y)
    null = [w for w in windows if include_starts or not w['is_start']]
    p = pred(X(null, wins))
    out = {}
    for m in MEAS:
        for k in (1, 2, 3, 4):
            o = np.mean([w['ex'][m][k - 1] for w in starts if w['lasted']])
            n = float(np.sum(p * np.array([w['ex'][m][k - 1] for w in null])) / p.sum())
            out[(m, k)] = (o, n, o - n)
    return out, b


def main():
    starts, windows, rho = build()
    rng = np.random.default_rng(20261214)
    teams = sorted({w['team'] for w in windows})
    st_by = {t: [w for w in starts if w['team'] == t] for t in teams}
    wi_by = {t: [w for w in windows if w['team'] == t] for t in teams}
    variants = {'primary': {}, 'sens_a_null_includes_starts': {'include_starts': True}, 'sens_b_ppd_only_selection': {'wins': False}}
    res = {}
    for name, kw in variants.items():
        point, b = stats(starts, windows, **kw)
        boots = {key: [] for key in point}
        for _ in range(REPS):
            pick = rng.choice(len(teams), len(teams))
            s = [w for i in pick for w in st_by[teams[i]]]; wv = [w for i in pick for w in wi_by[teams[i]]]
            if sum(w['lasted'] for w in s) < 5:
                continue
            bs, _ = stats(s, wv, **kw)
            for key, v in bs.items():
                boots[key].append(v)
        tab = {}
        for (m, k), (o, n, g) in point.items():
            arr = np.array(boots[(m, k)])
            q = lambda j: [round(float(np.percentile(arr[:, j], 2.5)), 1), round(float(np.percentile(arr[:, j], 97.5)), 1)]
            tab.setdefault(m, {})[f'year{k}'] = {'observed_O': round(o, 1), 'ci_O': q(0), 'null_N': round(n, 1), 'ci_N': q(1),
                                                 'gain_G': round(g, 1), 'ci_G': q(2), 'null_share_N_over_O': round(n / o, 2) if o else None}
        res[name] = {'table': tab, 'selection_coefs_standardized': [round(float(x), 3) for x in b]}
    pr = res['primary']['table']['ppd_adj']['year4']
    lo = pr['ci_G'][0]
    verdict = 'supported' if lo > 0 else 'contradicted' if pr['ci_G'][0] <= 0 <= pr['ci_G'][1] and pr['null_N'] >= .5 * pr['observed_O'] else 'inconclusive'
    doc = {'question': 'Q-004', 'seasons': list(SEASONS), 'excluded': ['postseason (R-POST)', '2025 (R-2025-W6-14)'],
           'n_tenure_starts': len(starts), 'n_lasted_4': sum(w['lasted'] for w in starts),
           'n_null_windows_non_start': sum(not w['is_start'] for w in windows), 'n_null_windows_all': len(windows),
           'start_seasons': sorted({w['s0'] for w in starts}), 'rho': {m: {k: round(v, 3) for k, v in d.items()} for m, d in rho.items()},
           'results': res, 'preregistered_verdict': verdict}
    (HERE / 'survivorship.json').write_text(json.dumps(doc, indent=1) + '\n')
    return doc


if __name__ == '__main__':
    d = main()
    print(json.dumps({k: v for k, v in d.items() if k != 'results'}, indent=1))
    for name, r in d['results'].items():
        print(name, r['selection_coefs_standardized'])
        for m, t in r['table'].items():
            for y, v in t.items():
                print(f"  {m:12} {y}: O {v['observed_O']:6} {v['ci_O']}  N {v['null_N']:6} {v['ci_N']}  G {v['gain_G']:6} {v['ci_G']}  N/O {v['null_share_N_over_O']}")
