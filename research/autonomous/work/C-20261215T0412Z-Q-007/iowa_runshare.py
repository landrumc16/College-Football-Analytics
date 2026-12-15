"""Q-007: was Iowa's 2026 fall in run share a choice, or forced by game state and opponents?

Preregistered in preregistration.md (commit 141eb3b, pushed before analysis). Regular season only (R-POST); 2025
never loaded (R-2025-W6-14). Run from the repository root:
    python3 -I research/autonomous/work/C-20261215T0412Z-Q-007/iowa_runshare.py
"""
import gzip, json
from collections import defaultdict
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
TEAM, SEASONS = 'Iowa', (2024, 2026)


def season_games(s):
    rows = [r for r in json.load(gzip.open(ROOT / f'research/v8/team-games/{s}.json.gz'))['rows']
            if r.get('season_type') == 'regular' and r.get('team_fbs') and r.get('opp_fbs') and r.get('has_plays') and r.get('off')]
    games = [r for r in rows if (r['off'].get('rush') or 0) + (r['off'].get('db') or 0) >= 30]
    # opponent season defence: success allowed = the opposing offences' success in games against that team
    allowed = defaultdict(lambda: [0, 0, 0, 0])
    for r in rows:
        o = r['off']; a = allowed[r['opp']]
        a[0] += o.get('rush_succ') or 0; a[1] += o.get('rush') or 0; a[2] += o.get('db_succ') or 0; a[3] += o.get('db') or 0
    d = {t: (v[0] / v[1], v[2] / v[3]) for t, v in allowed.items() if v[1] and v[3]}
    out = []
    for r in games:
        if r['opp'] not in d:
            continue
        o = r['off']; m = r['pf'] - r['pa']
        out.append({'team': r['team'], 'opp': r['opp'], 'week': r['week'], 'margin': m,
                    'rs': o['rush'] / (o['rush'] + o['db']), 'x': [1, max(-28, min(28, m)), *d[r['opp']]]})
    X = np.array([g['x'] for g in out], float); y = np.array([g['rs'] for g in out])
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    for g in out:
        g['exp'] = float(np.array(g['x']) @ b); g['resid'] = g['rs'] - g['exp']
    return out, b


def main():
    rng = np.random.default_rng(20261215)
    data, coefs, ranks = {}, {}, {}
    for s in SEASONS:
        games, b = season_games(s)
        coefs[s] = {'intercept': round(float(b[0]), 4), 'per_margin_point': round(float(b[1]), 5),
                    'opp_rush_success_allowed': round(float(b[2]), 3), 'opp_dropback_success_allowed': round(float(b[3]), 3),
                    'n_team_games': len(games)}
        data[s] = [g for g in games if g['team'] == TEAM]
        by = defaultdict(list)
        for g in games:
            by[g['team']].append(g['resid'])
        means = {t: np.mean(v) for t, v in by.items() if len(v) >= 6}
        order = sorted(means, key=means.get, reverse=True)
        ranks[s] = {'rank_of_mean_residual_high_is_run_heavier': order.index(TEAM) + 1, 'of': len(order),
                    'iowa_mean_residual_pp': round(100 * means[TEAM], 1)}

    def block(sel):
        a = [g for g in data[2024] if sel(g)]; c = [g for g in data[2026] if sel(g)]
        if not a or not c:
            return {'n_2024': len(a), 'n_2026': len(c)}
        m = lambda gs, k: float(np.mean([g[k] for g in gs]))
        res = {'n_2024': len(a), 'n_2026': len(c)}
        for k, name in (('rs', 'D_raw'), ('exp', 'D_exp'), ('resid', 'D_resid')):
            res[name] = round(100 * (m(c, k) - m(a, k)), 1)
            bs = [m([a[i] for i in rng.integers(0, len(a), len(a))], k) for _ in range(1)]  # placeholder overwritten below
        boots = {k: [] for k in ('rs', 'exp', 'resid')}
        for _ in range(2000):
            ia, ic = rng.integers(0, len(a), len(a)), rng.integers(0, len(c), len(c))
            for k in boots:
                boots[k].append(100 * (np.mean([c[i][k] for i in ic]) - np.mean([a[i][k] for i in ia])))
        for k, name in (('rs', 'D_raw'), ('exp', 'D_exp'), ('resid', 'D_resid')):
            res[name + '_ci95'] = [round(float(np.percentile(boots[k], q)), 1) for q in (2.5, 97.5)]
        res['levels'] = {str(s): {k: round(100 * m(gs, k), 1) for k in ('rs', 'exp', 'resid')} for s, gs in ((2024, a), (2026, c))}
        return res

    prim = block(lambda g: True)
    inc = lambda ci: ci[0] <= 0 <= ci[1]
    if inc(prim['D_raw_ci95']):
        verdict = 'inconclusive'
    elif prim['D_resid_ci95'][1] < 0 and abs(prim['D_exp']) <= .5 * abs(prim['D_raw']):
        verdict = 'supported'
    elif abs(prim['D_exp']) >= .5 * abs(prim['D_raw']) and inc(prim['D_resid_ci95']):
        verdict = 'contradicted'
    else:
        verdict = 'mixed'
    doc = {'question': 'Q-007', 'team': TEAM, 'seasons': list(SEASONS),
           'excluded': ['postseason (R-POST)', '2025 (R-2025-W6-14)'], 'league_models': coefs,
           'primary_all_games': prim, 'descriptive_close_games': block(lambda g: abs(g['margin']) <= 8),
           'descriptive_led_by_more_than_8': block(lambda g: g['margin'] > 8), 'league_rank': ranks,
           'iowa_games': {str(s): [{k: (round(v, 3) if isinstance(v, float) else v) for k, v in g.items() if k != 'x'} for g in data[s]] for s in SEASONS},
           'preregistered_verdict': verdict}
    (HERE / 'iowa_runshare.json').write_text(json.dumps(doc, indent=1) + '\n')
    return doc


if __name__ == '__main__':
    d = main(); print(json.dumps({k: v for k, v in d.items() if k != 'iowa_games'}, indent=1))
