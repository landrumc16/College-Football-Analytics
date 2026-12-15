"""Post-hoc (after the primary result; no verdict). The preregistered tau2 floored at its minimum: var(close - all)
did not exceed the noise term. Because close games are a subset of all games, the preregistered noise term (sw / n)
ignores their overlap. Here: close - all = ((N - n) / N) * (close - nonclose), so its noise variance is
((N - n) / N)^2 * sw * (1 / n + 1 / (N - n)) using the same pooled game-level variance. Reports observed vs expected
variance of (close - all) both ways, the implied tau2 and weight on close-game share, and the refitted shrinkage r.
Team-clustered bootstrap, 2000 reps, seed 20261215. Run: python3 -I research/autonomous/work/C-20261215T1212Z-Q-001-S1/posthoc_tau.py
"""
import importlib.util, json, statistics as st
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('sh', HERE / 'shrinkage.py'); sh = importlib.util.module_from_spec(spec); spec.loader.exec_module(sh)
ts = sh.q1.load_games()
pairs, sw = sh.build()
N = {}
for p in pairs:
    N[(p['team'], p['s'])] = len(ts[(p['team'], p['s'])])
def calc(ps):
    d = np.array([p['close'] - p['all'] for p in ps]); obs = float(np.var(d, ddof=1))
    naive = float(np.mean([sw / p['n'] for p in ps]))
    corr = float(np.mean([((N[(p['team'], p['s'])] - p['n']) / N[(p['team'], p['s'])]) ** 2 * sw *
                          (1 / p['n'] + 1 / max(1, N[(p['team'], p['s'])] - p['n'])) for p in ps]))
    tau2 = max(obs - corr, 1e-5)
    w = {n: n * tau2 / (n * tau2 + sw) for n in (3, 5, 7)}
    shr = np.array([p['all'] + (p['n'] * tau2 / (p['n'] * tau2 + sw)) * (p['close'] - p['all']) for p in ps])
    y = np.array([p['y'] for p in ps])
    return obs, naive, corr, tau2, w, float(np.corrcoef(shr, y)[0, 1]) - float(np.corrcoef([p['all'] for p in ps], y)[0, 1])
obs, naive, corr, tau2, w, dr = calc(pairs)
teams = sorted({p['team'] for p in pairs}); by = {t: [p for p in pairs if p['team'] == t] for t in teams}
rng = np.random.default_rng(20261215); B = []
for _ in range(2000):
    b = [p for i in rng.choice(len(teams), len(teams)) for p in by[teams[i]]]
    o, n_, c, t2, _, d = calc(b); B.append((o - c, d, t2))
B = np.array(B); ci = lambda j: [round(float(np.percentile(B[:, j], q)), 6 if j != 1 else 3) for q in (2.5, 97.5)]
out = {'note': 'post-hoc', 'var_close_minus_all_observed_pp2': round(1e4 * obs, 2),
       'expected_noise_naive_pp2': round(1e4 * naive, 2), 'expected_noise_overlap_corrected_pp2': round(1e4 * corr, 2),
       'excess_obs_minus_corrected_pp2': round(1e4 * (obs - corr), 2), 'ci95_excess_pp2': [round(1e4 * x, 2) for x in ci(0)],
       'tau_sd_pp': round(100 * tau2 ** .5, 2), 'weight_on_close_at_n': {n: round(v, 3) for n, v in w.items()},
       'r_shrink_minus_r_all': round(dr, 3), 'ci95': ci(1)}
(HERE / 'posthoc_tau.json').write_text(json.dumps(out, indent=1) + '\n'); print(json.dumps(out, indent=1))
