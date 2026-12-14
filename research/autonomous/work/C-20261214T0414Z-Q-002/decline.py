"""Q-002: is the year-1 offensive decline after a head-coach change explained by lower returning production?

Preregistered in preregistration.md (same folder). Regular season only (R-POST), 2025 excluded (R-2025-W6-14).
Reuses portability_study.season_table, restricted to regular-season games. Run from the repository root:
    python3 -I research/autonomous/work/C-20261214T0414Z-Q-002/decline.py
"""
import gzip, importlib.util, json, random, statistics as st
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent / 'decline.json'
spec = importlib.util.spec_from_file_location('ps', ROOT / 'research/v10/identity/portability_study.py')
ps = importlib.util.module_from_spec(spec); spec.loader.exec_module(ps)
_load = ps.load
ps.load = lambda season: [r for r in _load(season) if r.get('season_type') == 'regular']
ALIAS = {'App State': 'Appalachian State', 'Miami': 'Miami (FL)', 'Sam Houston': 'Sam Houston State', 'UL Monroe': 'ULM'}
canon = lambda t: ALIAS.get(t, t)
TARGETS = range(2017, 2025)                      # prior seasons 2016-2023; 2025 never touched
rng = random.Random(20261214)


def solve(X, y):
    """OLS via normal equations (small k, Gauss-Jordan)."""
    k = len(X[0])
    A = [[sum(r[i] * r[j] for r in X) for j in range(k)] + [sum(r[i] * v for r, v in zip(X, y))] for i in range(k)]
    for i in range(k):
        p = max(range(i, k), key=lambda r: abs(A[r][i])); A[i], A[p] = A[p], A[i]
        for r in range(k):
            if r != i:
                f = A[r][i] / A[i][i]; A[r] = [a - f * b for a, b in zip(A[r], A[i])]
    return [A[i][k] / A[i][i] for i in range(k)]


def main():
    found = {(canon(r['team']), r['season']): (r.get('coaching') or {}) for r in json.load(gzip.open(ROOT / 'research/v6/foundation.json.gz'))['team_seasons']}
    tables = {s: {canon(t): v for t, v in ps.season_table(s)[0].items()} for s in range(2016, 2025)}
    ret = {}
    for s in TARGETS:
        for t, v in json.load(open(ROOT / f'data/knowledge/acquired/returning-{s}.json'))['data'].items():
            if v.get('percentPPA') is not None:
                ret[(canon(t), s)] = 100 * v['percentPPA']
    rows, drops = [], {'no_prior_stats': 0, 'no_returning': 0, 'ambiguous_or_unknown': 0}
    for s in TARGETS:
        for t, cur in tables[s].items():
            c = found.get((t, s)) or {}
            if not c.get('unambiguous_dominant_coach'):
                drops['ambiguous_or_unknown'] += 1; continue
            change = c.get('consecutive_observed_seasons') == 1
            if not change and not c.get('same_dominant_coach_as_prior_season'):
                drops['ambiguous_or_unknown'] += 1; continue
            prior = tables[s - 1].get(t)
            if not prior or prior.get('ppd_adj_pct') is None or cur.get('ppd_adj_pct') is None:
                drops['no_prior_stats'] += 1; continue
            if (t, s) not in ret:
                drops['no_returning'] += 1; continue
            rows.append({'team': t, 'season': s, 'change': int(change), 'ret': ret[(t, s)],
                         'ppd': cur['ppd_adj_pct'], 'ppd_prev': prior['ppd_adj_pct'],
                         'pass': cur.get('pass_sr_adj_pct'), 'pass_prev': prior.get('pass_sr_adj_pct')})

    def fit(rs, y, prev, with_ret):
        rs = [r for r in rs if r[y] is not None and r[prev] is not None]
        X = [[1, r[prev]] + ([r['ret']] if with_ret else []) + [r['change']] for r in rs]
        return solve(X, [r[y] for r in rs])

    teams = sorted({r['team'] for r in rows}); by = {t: [r for r in rows if r['team'] == t] for t in teams}

    def boot(fn, reps=2000):
        v = sorted(fn([r for t in rng.choices(teams, k=len(teams)) for r in by[t]]) for _ in range(reps))
        return [round(v[int(.025 * reps)], 2), round(v[int(.975 * reps)], 2)]

    res = {}
    for y, prev in (('ppd', 'ppd_prev'), ('pass', 'pass_prev')):
        m0, m1 = fit(rows, y, prev, False), fit(rows, y, prev, True)
        res[y] = {'M0': {'intercept': round(m0[0], 2), 'prior': round(m0[1], 3), 'change_d0': round(m0[2], 2),
                         'ci95_d0': boot(lambda p: fit(p, y, prev, False)[2])},
                  'M1': {'intercept': round(m1[0], 2), 'prior': round(m1[1], 3), 'returning_per_pp': round(m1[2], 3),
                         'ci95_returning': boot(lambda p: fit(p, y, prev, True)[2]),
                         'change_d1': round(m1[3], 2), 'ci95_d1': boot(lambda p: fit(p, y, prev, True)[3])},
                  'share_of_d0_remaining': round(m1[3] / m0[2], 3) if m0[2] else None,
                  'ci95_share_remaining': boot(lambda p: fit(p, y, prev, True)[3] / fit(p, y, prev, False)[2])}
    ch = [r['ret'] for r in rows if r['change']]; co = [r['ret'] for r in rows if not r['change']]
    gap = lambda p: st.mean(r['ret'] for r in p if r['change']) - st.mean(r['ret'] for r in p if not r['change'])
    p = res['ppd']; d0, d1 = p['M0']['change_d0'], p['M1']['change_d1']; c0, c1 = p['M0']['ci95_d0'], p['M1']['ci95_d1']
    inc = lambda c: c[0] <= 0 <= c[1]
    if inc(c0):
        verdict = 'inconclusive'
    elif abs(d1) <= .5 * abs(d0) and inc(c1):
        verdict = 'supported'
    elif abs(d1) >= .75 * abs(d0) and not inc(c1) and d1 * d0 > 0:
        verdict = 'contradicted'
    else:
        verdict = 'mixed'
    doc = {'question': 'Q-002', 'target_seasons': list(TARGETS), 'excluded': ['postseason (R-POST)', '2025 (R-2025-W6-14)'],
           'n_rows': len(rows), 'n_change': len(ch), 'n_continuity': len(co), 'n_teams': len(teams), 'drops': drops,
           'returning_pct_mean': {'change': round(st.mean(ch), 1), 'continuity': round(st.mean(co), 1),
                                  'gap_change_minus_continuity': round(gap(rows), 1), 'ci95_gap': boot(gap)},
           'models': res, 'preregistered_verdict': verdict}
    OUT.write_text(json.dumps(doc, indent=1) + '\n')
    return doc


if __name__ == '__main__':
    print(json.dumps(main(), indent=1))
