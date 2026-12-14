"""Q-004 post-hoc sensitivity (added after the primary result; no verdict).
(c) 'reached year 4': a tenure counts as lasting if the coach was retained into year 4 even when year 4 is an
    ambiguous (in-season change) season, removing selection on year-4 performance from the cohort definition.
Run from repo root: python3 -I research/autonomous/work/C-20261214T0815Z-Q-004/sensitivity_posthoc.py
"""
import gzip, importlib.util, json
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('sv', HERE / 'survivorship.py')
sv = importlib.util.module_from_spec(spec); spec.loader.exec_module(sv)
starts, windows, rho = sv.build()
coach = {}
for r in json.load(gzip.open(sv.ROOT / 'research/v6/foundation.json.gz'))['team_seasons']:
    c = r.get('coaching') or {}
    coach[(sv.canon(r['team']), r['season'])] = (c.get('unambiguous_dominant_coach'), c.get('consecutive_observed_seasons'))
changed = 0
for w in starts:
    t, s0 = w['team'], w['s0']
    keep = all(coach.get((t, s0 + k)) == (True, k + 1) for k in (1, 2)) and coach.get((t, s0 + 3), (None, None))[0] is False
    if keep and not w['lasted']:
        w['lasted'] = 1; changed += 1
rng = np.random.default_rng(20261214)
teams = sorted({w['team'] for w in windows})
st_by = {t: [w for w in starts if w['team'] == t] for t in teams}; wi_by = {t: [w for w in windows if w['team'] == t] for t in teams}
point, _ = sv.stats(starts, windows)
boots = {k: [] for k in point}
for _ in range(sv.REPS):
    pick = rng.choice(len(teams), len(teams))
    bs, _ = sv.stats([w for i in pick for w in st_by[teams[i]]], [w for i in pick for w in wi_by[teams[i]]])
    for k, v in bs.items():
        boots[k].append(v)
out = {'tenures_reclassified_as_lasting': changed, 'n_lasted': sum(w['lasted'] for w in starts), 'table': {}}
for (m, k), (o, n, g) in point.items():
    a = np.array(boots[(m, k)])
    out['table'].setdefault(m, {})[f'year{k}'] = {'O': round(o, 1), 'N': round(n, 1), 'G': round(g, 1),
        'ci_G': [round(float(np.percentile(a[:, 2], 2.5)), 1), round(float(np.percentile(a[:, 2], 97.5)), 1)]}
(HERE / 'sensitivity_posthoc.json').write_text(json.dumps(out, indent=1) + '\n')
print(json.dumps(out))
