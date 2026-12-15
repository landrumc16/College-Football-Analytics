"""C-20261214T0202Z-Q-001-S1: does a shrinkage estimate of run-share identity predict next-season close-game share
better than either raw measure? Preregistered in preregistration.md (commit f4cd8d2, pushed before analysis).
Reuses C-20261214T0202Z-Q-001's stability.py loaders (regular season; 2025 excluded). Run from the repository root:
    python3 -I research/autonomous/work/C-20261215T1212Z-Q-001-S1/shrinkage.py
"""
import importlib.util, json, statistics as st
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('q1', ROOT / 'research/autonomous/work/C-20261214T0202Z-Q-001/stability.py')
q1 = importlib.util.module_from_spec(spec); spec.loader.exec_module(q1)


def build():
    ts, coach = q1.load_games(), q1.load_coaching()
    resid = []
    for rows in ts.values():
        c = [x for x, cl in rows if cl]
        if len(c) >= 2:
            m = st.mean(c); resid += [(x - m) ** 2 * len(c) / (len(c) - 1) for x in c]
    sw = st.mean(resid)

    def season(key):
        rows = ts.get(key) or []; c = [x for x, cl in rows if cl]
        return {'all': st.mean(x for x, _ in rows) if rows else None, 'close': st.mean(c) if c else None, 'n': len(c)}

    pairs = []
    for (team, s) in ts:
        if s + 1 not in q1.SEASONS or (team, s + 1) not in ts:
            continue
        a, b = season((team, s)), season((team, s + 1))
        if a['n'] < 3 or b['n'] < 3:
            continue
        ua, _ = coach.get((team, s), (None, None)); ub, same = coach.get((team, s + 1), (None, None))
        if ua and ub and same:
            pairs.append({'team': team, 's': s, 'close': a['close'], 'all': a['all'], 'n': a['n'], 'y': b['close']})
    return pairs, sw


def k_of(ps, sw):
    d = np.array([p['close'] - p['all'] for p in ps]); noise = np.mean([sw / p['n'] for p in ps])
    tau2 = max(float(np.var(d, ddof=1)) - noise, 1e-5)
    return sw / tau2, tau2


def preds(ps, sw):
    k, _ = k_of(ps, sw)
    sh = np.array([(p['n'] / (p['n'] + k)) * p['close'] + (k / (p['n'] + k)) * p['all'] for p in ps])
    return {'close': np.array([p['close'] for p in ps]), 'all': np.array([p['all'] for p in ps]), 'shrink': sh}, k


def r(x, y):
    return float(np.corrcoef(x, y)[0, 1])


def stats(ps, sw):
    P, k = preds(ps, sw); y = np.array([p['y'] for p in ps])
    rs = {m: r(v, y) for m, v in P.items()}
    rm = {}
    for m, v in P.items():
        X = np.c_[np.ones(len(v)), v]; b = np.linalg.lstsq(X, y, rcond=None)[0]
        rm[m] = float(np.sqrt(np.mean((y - X @ b) ** 2)))
    return rs, rm, k


def main():
    pairs, sw = build()
    rs, rm, k = stats(pairs, sw)
    teams = sorted({p['team'] for p in pairs}); by = {t: [p for p in pairs if p['team'] == t] for t in teams}
    rng = np.random.default_rng(20261215)
    d_all, d_close, ks = [], [], []
    for _ in range(2000):
        b = [p for i in rng.choice(len(teams), len(teams)) for p in by[teams[i]]]
        x, _, kk = stats(b, sw)
        d_all.append(x['shrink'] - x['all']); d_close.append(x['shrink'] - x['close']); ks.append(kk)
    ci = lambda v: [round(float(np.percentile(v, 2.5)), 3), round(float(np.percentile(v, 97.5)), 3)]
    prim = {'diff': round(rs['shrink'] - rs['all'], 3), 'ci95': ci(d_all)}
    verdict = 'supported' if prim['ci95'][0] > 0 else 'contradicted' if prim['ci95'][1] < 0 else 'inconclusive'
    doc = {'question': 'C-20261214T0202Z-Q-001-S1', 'pairs': len(pairs), 'teams': len(teams),
           'excluded': ['postseason (R-POST)', '2025 (R-2025-W6-14)'],
           'within_sd_pp': round(100 * sw ** .5, 2), 'k': round(k, 2), 'ci95_k': ci(ks),
           'weight_on_close_at_n': {n: round(n / (n + k), 3) for n in (3, 5, 7)},
           'r_next_close': {m: round(v, 3) for m, v in rs.items()},
           'primary_r_shrink_minus_r_all': prim,
           'descriptive_r_shrink_minus_r_close': {'diff': round(rs['shrink'] - rs['close'], 3), 'ci95': ci(d_close)},
           'rmse_pp_after_linear_calibration': {m: round(100 * v, 2) for m, v in rm.items()},
           'preregistered_verdict': verdict}
    (HERE / 'shrinkage.json').write_text(json.dumps(doc, indent=1) + '\n')
    return doc


if __name__ == '__main__':
    print(json.dumps(main(), indent=1))
