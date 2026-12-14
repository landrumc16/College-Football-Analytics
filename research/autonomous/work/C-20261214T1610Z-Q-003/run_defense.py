"""Q-003: is defensive run quality tied to personnel more than to head-coach changes?

Preregistered in preregistration.md (commit fe488d4, pushed before analysis). Regular season only (R-POST); 2025 never
loaded (R-2025-W6-14). Run from the repository root:
    python3 -I research/autonomous/work/C-20261214T1610Z-Q-003/run_defense.py
"""
import gzip, importlib.util, json, statistics as st
from collections import defaultdict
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
REPS = 2000


def pct_map(vals):
    xs = [v for v in vals.values() if v is not None]
    return {t: 100 * sum(x < v for x in xs) / (len(xs) - 1) for t, v in vals.items() if v is not None}


def defense_table(season):
    by_game = defaultdict(list)
    for r in ps.load(season):
        if r.get('team_fbs') and r.get('opp_fbs') and r.get('has_plays') and r.get('off'):
            by_game[r['game_id']].append(r)
    tg = defaultdict(list)
    for pair in by_game.values():
        if len(pair) == 2:
            a, b = pair
            for me, them in ((a, b), (b, a)):
                tg[me['team']].append({'opp': them['team'], 'o': me['off'], 'd': them['off']})
    tg = {t: g for t, g in tg.items() if len(g) >= 6}
    rate = lambda gs, side, n, d: (lambda N, D: N / D if D else None)(sum(g[side][n] for g in gs), sum(g[side][d] for g in gs))
    off = {t: {'rush': rate(g, 'o', 'rush_succ', 'rush'), 'pass': rate(g, 'o', 'db_succ', 'db')} for t, g in tg.items()}
    out = {}
    for m, n, d in (('rush', 'rush_succ', 'rush'), ('pass', 'db_succ', 'db')):
        league = st.mean(v[m] for v in off.values() if v[m] is not None)
        adj = {}
        for t, g in tg.items():
            allowed = rate(g, 'd', n, d)
            opp = [off[x['opp']][m] for x in g if x['opp'] in off and off[x['opp']][m] is not None]
            adj[canon(t)] = allowed - st.mean(opp) + league if allowed is not None and opp else None
        for t, p in pct_map(adj).items():
            out.setdefault(t, {})[f'def_{m}_q'] = 100 - p
    tempo = ps.season_table(season)[0]
    for t, v in tempo.items():
        if v.get('secs_per_play_gs_pct') is not None:
            out.setdefault(canon(t), {})['tempo'] = v['secs_per_play_gs_pct']
    return out


def main():
    tables = {s: defense_table(s) for s in SEASONS}
    fnd = {(canon(r['team']), r['season']): r for r in json.load(gzip.open(ROOT / 'research/v6/foundation.json.gz'))['team_seasons']}

    def blue4(t, s):
        cls = [(fnd.get((t, y)) or {}).get('recruiting') or {} for y in range(s - 3, s + 1)]
        if any(c.get('blue_chip_share') is None or not c.get('players') for c in cls):
            return None
        return 100 * sum(c['blue_chip_share'] * c['players'] for c in cls) / sum(c['players'] for c in cls)

    rows = []
    for s in range(2017, 2025):
        for t, cur in tables[s].items():
            c = (fnd.get((t, s)) or {}).get('coaching') or {}
            if not c.get('unambiguous_dominant_coach') or t not in tables[s - 1]:
                continue
            change = c.get('consecutive_observed_seasons') == 1
            if not change and not c.get('same_dominant_coach_as_prior_season'):
                continue
            ret = ((fnd.get((t, s)) or {}).get('roster') or {}).get('retained_share_of_prior_roster')
            rows.append({'team': t, 's': s, 'change': int(change), 'blue4': blue4(t, s) if s >= 2019 else None,
                         'retained': None if ret is None else 100 * ret,
                         **{m: cur.get(m) for m in ('def_rush_q', 'def_pass_q', 'tempo')},
                         **{m + '_prev': tables[s - 1][t].get(m) for m in ('def_rush_q', 'def_pass_q', 'tempo')}})
    teams = sorted({r['team'] for r in rows}); by = {t: [r for r in rows if r['team'] == t] for t in teams}
    rng = np.random.default_rng(20261214)
    boot_sets = [[r for i in rng.choice(len(teams), len(teams)) for r in by[teams[i]]] for _ in range(REPS)]

    def ci(fn):
        v = np.array([fn(b) for b in boot_sets]); v = v[~np.isnan(v)]
        return [round(float(np.percentile(v, 2.5)), 3), round(float(np.percentile(v, 97.5)), 3)]

    def r_of(rs, m, ch):
        p = [(r[m + '_prev'], r[m]) for r in rs if r['change'] == ch and r[m] is not None and r[m + '_prev'] is not None]
        return float(np.corrcoef(*zip(*p))[0, 1]) if len(p) > 5 else np.nan

    persistence = {}
    for m in ('def_rush_q', 'def_pass_q', 'tempo'):
        D = lambda rs: r_of(rs, m, 0) - r_of(rs, m, 1)
        persistence[m] = {'r_continuity': round(r_of(rows, m, 0), 3), 'r_change': round(r_of(rows, m, 1), 3),
                          'n_continuity': sum(1 for r in rows if not r['change'] and r[m] is not None and r[m + '_prev'] is not None),
                          'n_change': sum(1 for r in rows if r['change'] and r[m] is not None and r[m + '_prev'] is not None),
                          'D': round(D(rows), 3), 'ci_D': ci(D)}

    def r2(rs, m, cols):
        rs = [r for r in rs if r[m] is not None and r[m + '_prev'] is not None and r['blue4'] is not None and r['retained'] is not None]
        X = np.array([[1, r[m + '_prev']] + [r[c] for c in cols] for r in rs], float); y = np.array([r[m] for r in rs], float)
        b, *_ = np.linalg.lstsq(X, y, rcond=None)
        return 1 - ((y - X @ b) ** 2).sum() / ((y - y.mean()) ** 2).sum(), b, len(rs)

    models = {}
    for m in ('def_rush_q', 'def_pass_q', 'tempo'):
        base, _, n = r2(rows, m, [])
        rc, bc, _ = r2(rows, m, ['change'])
        rp, bp, _ = r2(rows, m, ['blue4', 'retained'])
        rf, bf, _ = r2(rows, m, ['change', 'blue4', 'retained'])
        models[m] = {'n': n, 'R2_base_prior_only': round(base, 4), 'dR2_change': round(rc - base, 4),
                     'dR2_personnel': round(rp - base, 4), 'ci_dR2_personnel_minus_change': ci(lambda b: (lambda x: (r2(b, m, ['blue4', 'retained'])[0] - r2(b, m, ['change'])[0]))(0)),
                     'full_model': {'prior': round(float(bf[1]), 3), 'change': round(float(bf[2]), 2), 'blue4_per_pp': round(float(bf[3]), 3),
                                    'retained_per_pp': round(float(bf[4]), 3)},
                     'ci_change': ci(lambda b: r2(b, m, ['change', 'blue4', 'retained'])[1][2]),
                     'ci_blue4': ci(lambda b: r2(b, m, ['change', 'blue4', 'retained'])[1][3]),
                     'ci_retained': ci(lambda b: r2(b, m, ['change', 'blue4', 'retained'])[1][4])}
    p, mm = persistence['def_rush_q'], models['def_rush_q']
    h1 = p['D'] < 0.10 and p['ci_D'][0] <= 0 <= p['ci_D'][1]
    h2 = mm['dR2_personnel'] > mm['dR2_change'] and mm['ci_blue4'][0] > 0
    control_ok = persistence['tempo']['ci_D'][0] > 0
    verdict = 'inconclusive' if not control_ok else 'supported' if h1 and h2 else 'contradicted' if not (h1 or h2) else 'mixed'
    doc = {'question': 'Q-003', 'seasons': list(SEASONS), 'excluded': ['postseason (R-POST)', '2025 (R-2025-W6-14)'],
           'n_rows': len(rows), 'n_change': sum(r['change'] for r in rows), 'n_teams': len(teams),
           'persistence_lag1': persistence, 'models_2019_2024': models,
           'H1_holds': h1, 'H2_holds': h2, 'positive_control_tempo_ok': control_ok, 'preregistered_verdict': verdict}
    (HERE / 'run_defense.json').write_text(json.dumps(doc, indent=1) + '\n')
    return doc


if __name__ == '__main__':
    print(json.dumps(main(), indent=1))
