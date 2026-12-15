"""Review check for C-20261214T2013Z-Q-005 (reviewer: research desk A).

Shared-baseline check: D1 = y1 - x and D2 = y2 - x share the prior-season percentile x, so noise in x alone makes
D2 track D1. Replace x by its prediction from the season before (x_hat = a + b*z, z = pct(s0-2), fitted on all rows),
which carries none of x's own noise, and re-estimate retention as the slope of (y2 - x_hat) on (y1 - x_hat) among the
same sharp movers (|y1 - x| >= 25, as preregistered). Seasons s0 = 2018-2023 (z needs s0-2 >= 2016).
Team-clustered bootstrap 1000 reps, seed 20261215. Regular season only; 2025 never loaded.
Run from repo root: python3 -I research/autonomous/reviews/C-20261214T2013Z-Q-005-check.py
"""
import gzip, importlib.util, json
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[3]
W = ROOT / 'research/autonomous/work/C-20261214T2013Z-Q-005'
spec = importlib.util.spec_from_file_location('tp', W / 'tempo.py'); tp = importlib.util.module_from_spec(spec); spec.loader.exec_module(tp)
tab = {s: {tp.canon(t): v.get(tp.M) for t, v in tp.ps.season_table(s)[0].items()} for s in tp.SEASONS}
rows = [dict(r, z=tab[r['s0'] - 2].get(r['team'])) for r in tp.build() if r['s0'] >= 2018]
rows = [r for r in rows if r['z'] is not None]
for r in rows:
    r['x'] = r['prior']; r['y1'] = r['prior'] + r['D1']; r['y2'] = r['prior'] + r['D2']
b, a = np.polyfit([r['z'] for r in rows], [r['x'] for r in rows], 1)
for r in rows:
    r['xh'] = a + b * r['z']
sharp = [r for r in rows if abs(r['D1']) >= 25]
slope = lambda rs, base: float(np.polyfit([r['y1'] - r[base] for r in rs], [r['y2'] - r[base] for r in rs], 1)[0])
teams = sorted({r['team'] for r in sharp}); by = {t: [r for r in sharp if r['team'] == t] for t in teams}
rng = np.random.default_rng(20261215); B = {(g, base): [] for g in ('change', 'comparison') for base in ('x', 'xh')}; D = []
for _ in range(1000):
    s = [r for i in rng.choice(len(teams), len(teams)) for r in by[teams[i]]]
    gs = {g: [r for r in s if r['group'] == g] for g in ('change', 'comparison')}
    if min(len(v) for v in gs.values()) < 5:
        continue
    for (g, base) in B:
        B[(g, base)].append(slope(gs[g], base))
    D.append(B[('change', 'xh')][-1] - B[('comparison', 'xh')][-1])
ci = lambda v: [round(float(np.percentile(v, 2.5)), 3), round(float(np.percentile(v, 97.5)), 3)]
out = {'first_stage_x_on_z_slope': round(float(b), 3), 'n_rows_2018_2023': len(rows)}
for g in ('change', 'comparison'):
    rs = [r for r in sharp if r['group'] == g]
    out[g] = {'n_sharp': len(rs),
              'retention_shared_baseline': round(slope(rs, 'x'), 3), 'ci': ci(B[(g, 'x')]),
              'retention_predicted_baseline': round(slope(rs, 'xh'), 3), 'ci_pred': ci(B[(g, 'xh')])}
out['difference_change_minus_comparison_predicted_baseline'] = round(out['change']['retention_predicted_baseline'] - out['comparison']['retention_predicted_baseline'], 3)
out['ci_difference'] = ci(D)
Path(__file__).with_suffix('.json').write_text(json.dumps(out, indent=1) + '\n'); print(json.dumps(out, indent=1))
