"""Independent review checks for C-20261214T1610Z-Q-003 (research desk B, 2026-12-15).
Reuses the finding's defense_table(); rebuilds its rows with the same filters, then adds checks it did not run:
 (1) persistence D excluding target seasons 2020-2021 (pandemic seasons; Q-002 found fragility there);
 (2) persistence D with continuity seasons reweighted to the change group's prior-level distribution (deciles), since
     coaches are changed after bad seasons and range differences can move correlations;
 (3) the full model on 2019-2024 without 2020-2021.
Team-clustered bootstrap, 2000 reps, seed 20261214. Run: python3 -I research/autonomous/reviews/C-20261214T1610Z-Q-003-check.py
"""
import gzip, importlib.util, json
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location('rd', ROOT / 'research/autonomous/work/C-20261214T1610Z-Q-003/run_defense.py')
rd = importlib.util.module_from_spec(spec); spec.loader.exec_module(rd)
tables = {s: rd.defense_table(s) for s in rd.SEASONS}
fnd = {(rd.canon(r['team']), r['season']): r for r in json.load(gzip.open(ROOT / 'research/v6/foundation.json.gz'))['team_seasons']}
def blue4(t, s):
    cls = [(fnd.get((t, y)) or {}).get('recruiting') or {} for y in range(s - 3, s + 1)]
    if any(c.get('blue_chip_share') is None or not c.get('players') for c in cls): return None
    return 100 * sum(c['blue_chip_share'] * c['players'] for c in cls) / sum(c['players'] for c in cls)
rows = []
for s in range(2017, 2025):
    for t, cur in tables[s].items():
        c = (fnd.get((t, s)) or {}).get('coaching') or {}
        if not c.get('unambiguous_dominant_coach') or t not in tables[s - 1]: continue
        ch = c.get('consecutive_observed_seasons') == 1
        if not ch and not c.get('same_dominant_coach_as_prior_season'): continue
        ret = ((fnd.get((t, s)) or {}).get('roster') or {}).get('retained_share_of_prior_roster')
        rows.append({'team': t, 's': s, 'change': int(ch), 'blue4': blue4(t, s) if s >= 2019 else None,
                     'retained': None if ret is None else 100 * ret, 'y': cur.get('def_rush_q'), 'p': tables[s - 1][t].get('def_rush_q')})
rows = [r for r in rows if r['y'] is not None and r['p'] is not None]
def wcorr(x, y, w):
    w = w / w.sum(); mx, my = (w * x).sum(), (w * y).sum()
    return ((w * (x - mx) * (y - my)).sum()) / np.sqrt((w * (x - mx) ** 2).sum() * (w * (y - my) ** 2).sum())
def D(rs, reweight=False):
    ch = [r for r in rs if r['change']]; co = [r for r in rs if not r['change']]
    rc = wcorr(np.array([r['p'] for r in ch]), np.array([r['y'] for r in ch]), np.ones(len(ch)))
    w = np.ones(len(co))
    if reweight:
        edges = np.percentile([r['p'] for r in ch], np.arange(10, 100, 10))
        bc = np.bincount(np.digitize([r['p'] for r in ch], edges), minlength=10) / len(ch)
        bo = np.bincount(np.digitize([r['p'] for r in co], edges), minlength=10) / len(co)
        w = np.array([bc[k] / bo[k] if bo[k] else 0 for k in np.digitize([r['p'] for r in co], edges)])
    return wcorr(np.array([r['p'] for r in co]), np.array([r['y'] for r in co]), w) - rc
def model(rs):
    rs = [r for r in rs if r['blue4'] is not None and r['retained'] is not None]
    X = np.array([[1, r['p'], r['change'], r['blue4'], r['retained']] for r in rs], float)
    return np.linalg.lstsq(X, np.array([r['y'] for r in rs], float), rcond=None)[0], len(rs)
teams = sorted({r['team'] for r in rows}); by = {t: [r for r in rows if r['team'] == t] for t in teams}
rng = np.random.default_rng(20261214); boots = [[r for i in rng.choice(len(teams), len(teams)) for r in by[teams[i]]] for _ in range(2000)]
ci = lambda f: [round(float(np.percentile([f(b) for b in boots], q)), 3) for q in (2.5, 97.5)]
no2021 = lambda rs: [r for r in rs if r['s'] not in (2020, 2021)]
b, n = model(no2021(rows))
out = {'n_rows': len(rows),
       'D_all_reproduced': round(D(rows), 3),
       'D_excluding_2020_2021': round(D(no2021(rows)), 3), 'ci': ci(lambda b: D(no2021(b))),
       'D_reweighted_continuity_to_change_prior_deciles': round(D(rows, True), 3), 'ci_reweighted': ci(lambda b: D(b, True)),
       'model_excluding_2020_2021': {'n': n, 'change': round(float(b[2]), 2), 'ci_change': ci(lambda x: model(no2021(x))[0][2]),
                                     'blue4_per_pp': round(float(b[3]), 3), 'ci_blue4': ci(lambda x: model(no2021(x))[0][3])}}
Path(__file__).with_suffix('.json').write_text(json.dumps(out, indent=1) + '\n'); print(json.dumps(out, indent=1))
