"""Q-005 post-hoc sensitivity (added after the primary result; no verdict).
The prior-level term and D1 are strongly correlated among sharp movers, so beta and g share the reversion. This refits
D2 = a + beta*D1 without the prior term, reports corr(D1, prior-50), and reports the predicted year-2 retention of a
typical move (mean D1 at mean prior) under the preregistered model. Team-clustered bootstrap, 2000 reps, seed 20261214.
Run from repo root: python3 -I research/autonomous/work/C-20261214T2013Z-Q-005/sensitivity.py
"""
import importlib.util, json
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('tp', HERE / 'tempo.py'); tp = importlib.util.module_from_spec(spec); spec.loader.exec_module(tp)
rows = [r for r in tp.build() if abs(r['D1']) >= 25]
def simple(rs):
    X = np.array([[1, r['D1']] for r in rs], float); return np.linalg.lstsq(X, np.array([r['D2'] for r in rs], float), rcond=None)[0][1]
def retained(rs):
    co = tp.fit(rs); d1 = np.array([abs(r['D1']) for r in rs]); out = []
    # predicted D2/D1 for each sharp mover under the preregistered model, averaged (sign-aligned)
    for r in rs:
        out.append((co[0] + co[1] * r['D1'] + co[2] * (r['prior'] - 50)) / r['D1'])
    return float(np.mean(out))
teams = sorted({r['team'] for r in rows}); by = {t: [r for r in rows if r['team'] == t] for t in teams}
rng = np.random.default_rng(20261214); B = {k: {'simple': [], 'retained': []} for k in ('change', 'comparison')}; diff = []
for _ in range(2000):
    s = [r for i in rng.choice(len(teams), len(teams)) for r in by[teams[i]]]
    g = {k: [r for r in s if r['group'] == k] for k in B}
    if min(len(v) for v in g.values()) < 5: continue
    for k in B: B[k]['simple'].append(simple(g[k])); B[k]['retained'].append(retained(g[k]))
    diff.append(B['change']['simple'][-1] - B['comparison']['simple'][-1])
ci = lambda v: [round(float(np.percentile(v, 2.5)), 3), round(float(np.percentile(v, 97.5)), 3)]
out = {'note': 'post-hoc; threshold 25', 'simple_beta_difference_ci95': ci(diff)}
for k in B:
    rs = [r for r in rows if r['group'] == k]
    out[k] = {'n': len(rs), 'corr_D1_prior': round(float(np.corrcoef([r['D1'] for r in rs], [r['prior'] - 50 for r in rs])[0, 1]), 3),
              'simple_beta': round(float(simple(rs)), 3), 'ci95_simple_beta': ci(B[k]['simple']),
              'model_mean_retained_share': round(retained(rs), 3), 'ci95_retained': ci(B[k]['retained'])}
(HERE / 'sensitivity.json').write_text(json.dumps(out, indent=1) + '\n'); print(json.dumps(out, indent=1))
