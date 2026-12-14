"""Independent review check for C-20261214T0815Z-Q-004 (research desk B, 2026-12-14).
Reuses the finding's own build()/stats(); varies only the composition of the null windows, which the finding did not
test: (a) windows whose s0 coach is unambiguous and continuing (tenure year >= 2) only; (b) additionally excluding
windows with any coaching change or ambiguous season in s0+1..s0+3 (stable programs only). Team-clustered bootstrap,
2000 reps, seed 20261214. Run from repo root: python3 -I research/autonomous/reviews/C-20261214T0815Z-Q-004-check.py
"""
import gzip, importlib.util, json
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location('sv', ROOT / 'research/autonomous/work/C-20261214T0815Z-Q-004/survivorship.py')
sv = importlib.util.module_from_spec(spec); spec.loader.exec_module(sv)
starts, windows, rho = sv.build()
coach = {}
for r in json.load(gzip.open(ROOT / 'research/v6/foundation.json.gz'))['team_seasons']:
    c = r.get('coaching') or {}
    coach[(sv.canon(r['team']), r['season'])] = (c.get('unambiguous_dominant_coach'), c.get('consecutive_observed_seasons'))
def cont(w): u, ty = coach.get((w['team'], w['s0']), (None, None)); return bool(u) and (ty or 0) >= 2
def stable(w): return cont(w) and all(coach.get((w['team'], w['s0'] + k), (None, None))[0] is True and
                                      coach.get((w['team'], w['s0'] + k))[1] == coach[(w['team'], w['s0'])][1] + k for k in (1, 2, 3))
out = {}
for name, keep in (('null_continuing_coach_at_s0', cont), ('null_stable_coach_through_window', stable)):
    ws = [dict(w, is_start=w['is_start'] or not keep(w)) for w in windows]
    point, _ = sv.stats(starts, ws)
    rng = np.random.default_rng(20261214); teams = sorted({w['team'] for w in ws})
    sb = {t: [w for w in starts if w['team'] == t] for t in teams}; wb = {t: [w for w in ws if w['team'] == t] for t in teams}
    boots = []
    for _ in range(2000):
        pick = rng.choice(len(teams), len(teams))
        s = [w for i in pick for w in sb[teams[i]]]; v = [w for i in pick for w in wb[teams[i]]]
        if sum(w['lasted'] for w in s) < 5: continue
        b, _ = sv.stats(s, v); boots.append([b[(m, 4)][2] for m in sv.MEAS])
    a = np.array(boots)
    out[name] = {'n_null_windows': sum(not w['is_start'] for w in ws),
                 **{m: {'O': round(point[(m, 4)][0], 1), 'N': round(point[(m, 4)][1], 1), 'G': round(point[(m, 4)][2], 1),
                        'ci_G': [round(float(np.percentile(a[:, j], 2.5)), 1), round(float(np.percentile(a[:, j], 97.5)), 1)]}
                    for j, m in enumerate(sv.MEAS)}}
Path(__file__).with_suffix('.json').write_text(json.dumps(out, indent=1) + '\n'); print(json.dumps(out, indent=1))
