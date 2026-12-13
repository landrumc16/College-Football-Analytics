"""Matchup dynamics (rematches, style clashes), altitude mechanisms and weather extremes.

Executes matchup-dynamics-preregistration.md (committed bfb83405 and corrected 7c610238 before this script existed).
Inputs: team-games 2016-2026, venue-proxies.json and the local NOAA ISD-Lite directory (public domain; not committed).
Writes matchup-dynamics-results.json. Usage: matchup_dynamics.py <isd-lite directory>
"""
import gzip, json, math, sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from environment_components import ROOT, iso, isd_window, boot, mean, slope, did, contrast  # noqa: E402

DEV, VAL = (2016, 2020), (2021, 2025)
CFP = ['Georgia', 'Utah', 'Notre Dame', 'Wake Forest', 'Texas', 'Tennessee', 'Miami', 'BYU', 'Indiana', 'Texas Tech', 'Iowa', 'Boise State']
KEYS = ('plays', 'db', 'db_succ', 'rush', 'rush_succ', 'expl', 'succ', 'drives', 'drive_pts', 'drive_plays', 'drive_secs')


def rates(t, n):
    q = lambda a, b: t[a] / t[b] if t[b] else None
    return {'plays_pg': t['plays'] / n if n else None, 'run_share': q('rush', 'plays_rd'), 'rush_sr': q('rush_succ', 'rush'),
            'pass_sr': q('db_succ', 'db'), 'expl': q('expl', 'plays'), 'sr': q('succ', 'plays'), 'ppd': q('drive_pts', 'drives'),
            'spp': q('drive_secs', 'drive_plays')}


def add(t, box):
    for k in KEYS:
        t[k] += box.get(k, 0) or 0
    t['plays_rd'] += (box.get('rush', 0) or 0) + (box.get('db', 0) or 0)


def frames(season):
    rows = [r for r in json.load(gzip.open(ROOT / f'research/v8/team-games/{season}.json.gz'))['rows'] if r['date']]
    by_game = defaultdict(dict)
    for r in rows:
        by_game[r['game_id']][r['team']] = r
    by_team = defaultdict(list)
    for r in sorted(rows, key=lambda r: r['date']):
        by_team[r['team']].append(r)
    return rows, by_game, by_team


def profile(by_team, by_game, team, kick):
    off, dfn = defaultdict(float), defaultdict(float); n = pf = pa = 0
    for r in by_team[team]:
        if r['date'] >= kick:
            break
        o = by_game[r['game_id']].get(r['opp'])
        if r['opp_fbs'] and r.get('off') and o and o.get('off'):
            n += 1; pf += r['pf']; pa += r['pa']; add(off, r['off']); add(dfn, o['off'])
    return {'n': n, 'ppg': pf / n if n else None, 'papg': pa / n if n else None, 'off': rates(off, n), 'def': rates(dfn, n)}


def league(rows_sorted, kick, cache):
    if kick not in cache:
        t = defaultdict(float); n = 0
        for r in rows_sorted:
            if r['date'] >= kick:
                break
            add(t, r['off']); n += 1
        cache[kick] = rates(t, n)
    return cache[kick]


def build(lite):
    V = json.loads((HERE / 'venue-proxies.json').read_text()); T, dome = V['teams'], V['closed_roof']
    G = []
    for season in range(2016, 2027):
        rows, by_game, by_team = frames(season)
        fbs = sorted((r for r in rows if r['team_fbs'] and r['opp_fbs'] and r.get('off')), key=lambda r: r['date']); lc = {}
        seen = set()
        for g in rows:
            if g['game_id'] in seen or not (g['team_fbs'] and g['opp_fbs']):
                continue
            pair = by_game[g['game_id']]
            if len(pair) != 2 or not all(x.get('off') for x in pair.values()):
                continue
            if g['site'] == 'away' or (g['site'] == 'neutral' and g['team'] > g['opp']):
                continue
            seen.add(g['game_id'])
            h, w = g, pair[g['opp']]
            ph, pw = profile(by_team, by_game, h['team'], g['date']), profile(by_team, by_game, w['team'], g['date'])
            if ph['n'] < 3 or pw['n'] < 3:
                continue
            lg = league(fbs, g['date'], lc)
            sides = {}
            for s, box, po, pd in (('home', h['off'], ph, pw), ('away', w['off'], pw, ph)):
                act = rates({**{k: box.get(k, 0) or 0 for k in KEYS}, 'plays_rd': (box.get('rush', 0) or 0) + (box.get('db', 0) or 0)}, 1)
                res = {}
                for u in ('rush_sr', 'pass_sr', 'ppd'):
                    e = (po['off'][u], pd['def'][u], lg[u])
                    res[u] = act[u] - (e[0] + e[1] - e[2]) if act[u] is not None and None not in e else None
                late = box['late_succ'] / box['late_plays'] - box['succ'] / box['plays'] if box.get('late_plays') and box.get('plays') else None
                sides[s] = {'team': h['team'] if s == 'home' else w['team'], 'prof': po['off'], 'def_allowed': pd['def'], 'res': res,
                            'late_minus_all': late, 'plays_minus_prior': box['plays'] - po['off']['plays_pg'],
                            'spp_minus_prior': (act['spp'] - po['off']['spp']) if act['spp'] is not None and po['off']['spp'] is not None else None}
            home_site = h['site'] == 'home'
            roof = home_site and h['team'] in dome and dome[h['team']][0] <= season <= dome[h['team']][1]
            wx = None
            if home_site and not roof and DEV[0] <= season <= DEV[1] and h['team'] in T:
                wx = isd_window(lite, T[h['team']]['station'], iso(g['date']))
            G.append({'game_id': g['game_id'], 'season': season, 'date': g['date'], 'week': g['week'], 'season_type': g['season_type'],
                      'home': h['team'], 'away': w['team'], 'home_site': home_site,
                      'd': (ph['ppg'] + pw['papg']) / 2 - (pw['ppg'] + ph['papg']) / 2,
                      'margin': h['pf'] - h['pa'], 'total': h['pf'] + h['pa'],
                      'total_res': (h['pf'] + h['pa']) - (ph['ppg'] + pw['papg'] + pw['ppg'] + ph['papg']) / 2,
                      'sides': sides, 'roof': roof, 'wx': wx,
                      'venue_elev': T[h['team']]['station_elev_m'] if home_site and h['team'] in T else None,
                      'visitor_elev': T[w['team']]['station_elev_m'] if w['team'] in T else None})
    return G


def ols3(rows):  # y ~ 1 + d + home; normal equations solved by Cramer's rule
    X = [(1.0, d, hm) for d, hm, _ in rows]; Y = [y for *_, y in rows]
    A = [[sum(x[i] * x[j] for x in X) for j in range(3)] for i in range(3)]; B = [sum(x[i] * y for x, y in zip(X, Y)) for i in range(3)]
    det = lambda M: (M[0][0] * (M[1][1] * M[2][2] - M[1][2] * M[2][1]) - M[0][1] * (M[1][0] * M[2][2] - M[1][2] * M[2][0])
                     + M[0][2] * (M[1][0] * M[2][1] - M[1][1] * M[2][0]))
    D = det(A)
    return [det([[B[r] if c == k else A[r][c] for c in range(3)] for r in range(3)]) / D for k in range(3)]


def rematches(G):
    by = defaultdict(list)
    for x in G:
        by[(x['season'], frozenset((x['home'], x['away'])))].append(x)
    out = []
    for (season, pair), v in by.items():
        if len(v) < 2:
            continue
        v.sort(key=lambda x: x['date']); a, b = v[0], v[1]
        fixed = min(pair)
        r = lambda x: x['res'] if x['home'] == fixed else -x['res']
        m1 = a['margin'] if a['home'] == fixed else -a['margin']
        loser_res2 = None if m1 == 0 else (-r(b) if m1 > 0 else r(b))
        out.append({'season': season, 'teams': sorted(pair), 'first': a['date'][:10], 'second': b['date'][:10],
                    'second_type': b['season_type'], 'fixed': fixed, 'r1': round(r(a), 2), 'r2': round(r(b), 2),
                    'first_margin_fixed': m1, 'second_margin_fixed': b['margin'] if b['home'] == fixed else -b['margin'],
                    'loser_res2': None if loser_res2 is None else round(loser_res2, 2)})
    return sorted(out, key=lambda e: (e['season'], e['second']))


def terciles(G):
    C = {}
    for season in {x['season'] for x in G}:
        vals = defaultdict(list)
        for x in G:
            if x['season'] != season:
                continue
            for s in x['sides'].values():
                for k in ('plays_pg', 'run_share', 'expl', 'sr'):
                    if s['prof'][k] is not None:
                        vals['o_' + k].append(s['prof'][k])
                for k in ('rush_sr', 'expl'):
                    if s['def_allowed'][k] is not None:
                        vals['d_' + k].append(s['def_allowed'][k])
        C[season] = {k: (sorted(v)[len(v) // 3], sorted(v)[len(v) // 2], sorted(v)[2 * len(v) // 3]) for k, v in vals.items()}
    return C


def pnorm(est, se):
    return 2 * (1 - 0.5 * (1 + math.erf(abs(est) / se / math.sqrt(2)))) if se else None


def summarize(fn, items, sign, thr):
    est = fn(items) if items else None
    if est is None:
        return {'n': len(items), 'estimate': None}
    ci, se = boot(fn, items)
    return {'n': len(items), 'estimate': round(est, 4), 'ci95': [round(c, 4) for c in ci], 'p': round(pnorm(est, se), 4),
            'predicted_sign': sign, 'threshold': thr}


def main(lite):
    G = build(lite)
    for x in G:
        x['key'] = frozenset((x['home'], x['away']))
    pair_count = defaultdict(int)
    for x in G:
        pair_count[(x['season'], x['key'])] += 1
    fit = [(x['d'], int(x['home_site']), x['margin']) for x in G if DEV[0] <= x['season'] <= DEV[1] and pair_count[(x['season'], x['key'])] == 1]
    a, b, h = ols3(fit)
    for x in G:
        x['res'] = x['margin'] - (a + b * x['d'] + h * int(x['home_site']))
    sd = math.sqrt(mean([x['res'] ** 2 for x in G if DEV[0] <= x['season'] <= DEV[1]]))
    R = rematches(G); C = terciles(G)
    inside = lambda yrs, s: yrs[0] <= s <= yrs[1]

    def S1(g):
        out = []
        for x in g:
            c = C[x['season']]['o_plays_pg'][2]
            out.append(((int(x['sides']['home']['prof']['plays_pg'] >= c), int(x['sides']['away']['prof']['plays_pg'] >= c)), x['total_res']))
        return out

    def S2(g):
        out = []
        for x in g:
            c = C[x['season']]
            for s in x['sides'].values():
                if s['res']['rush_sr'] is None or s['prof']['run_share'] is None or s['def_allowed']['rush_sr'] is None:
                    continue
                out.append(((int(s['prof']['run_share'] >= c['o_run_share'][2]), int(s['def_allowed']['rush_sr'] <= c['d_rush_sr'][0])), s['res']['rush_sr']))
        return out

    def S3(g):
        out = []
        for x in g:
            c = C[x['season']]
            for s in x['sides'].values():
                p = s['prof']
                if s['res']['ppd'] is None or None in (p['expl'], p['sr'], s['def_allowed']['expl']):
                    continue
                boom = int(p['expl'] >= c['o_expl'][2] and p['sr'] < c['o_sr'][1])
                out.append(((boom, int(s['def_allowed']['expl'] <= c['d_expl'][0])), s['res']['ppd']))
        return out

    M1 = lambda rs: [e['loser_res2'] for e in rs if e['loser_res2'] is not None]
    fams = {
        'M1': (lambda v: mean(v), lambda yrs: M1([e for e in R if inside(yrs, e['season'])]), 1, 3.0),
        'M2': (slope, lambda yrs: [(e['r1'], e['r2']) for e in R if inside(yrs, e['season'])], 1, 0.25),
        'S1': (did, lambda yrs: S1([x for x in G if inside(yrs, x['season'])]), 1, 3.0),
        'S2': (did, lambda yrs: S2([x for x in G if inside(yrs, x['season'])]), -1, 0.02),
        'S3': (did, lambda yrs: S3([x for x in G if inside(yrs, x['season'])]), -1, 0.15),
    }
    res = {}
    for k, (fn, items, sign, thr) in fams.items():
        res[k] = {'development': summarize(fn, items(DEV), sign, thr), 'validation': summarize(fn, items(VAL), sign, thr),
                  'descriptive_2026': summarize(fn, items((2026, 2026)), sign, thr)}
    ps = sorted((v['validation']['p'], k) for k, v in res.items() if v['validation'].get('p') is not None)
    passed, m = set(), len(ps)
    for i, (p, k) in enumerate(ps, 1):
        if p <= 0.05 * i / m:
            passed = {kk for _, kk in ps[:i]}
    for k, v in res.items():
        d, vv, s, thr = v['development'].get('estimate'), v['validation'].get('estimate'), fams[k][2], fams[k][3]
        sign_ok = d is not None and vv is not None and d * s > 0 and vv * s > 0
        v['bh_pass'] = k in passed
        v['verdict'] = 'supported' if sign_ok and abs(vv) >= thr and k in passed else 'inconclusive'
        v['signs_consistent'] = sign_ok

    # altitude mechanisms: descriptive
    ag = [x for x in G if x['home_site'] and x['venue_elev'] is not None and x['visitor_elev'] is not None and x['visitor_elev'] < 600]
    grp = lambda x: int(x['venue_elev'] >= 1200)
    meas = {
        'visitor_offense_fade': lambda x: x['sides']['away']['late_minus_all'],
        'visitor_defense_fade (home late minus all)': lambda x: x['sides']['home']['late_minus_all'],
        'visitor_plays_minus_prior': lambda x: x['sides']['away']['plays_minus_prior'],
        'visitor_secs_per_play_minus_prior': lambda x: x['sides']['away']['spp_minus_prior'],
        'visitor_rush_sr_residual': lambda x: x['sides']['away']['res']['rush_sr'],
        'visitor_pass_sr_residual': lambda x: x['sides']['away']['res']['pass_sr'],
        'home_rush_sr_residual': lambda x: x['sides']['home']['res']['rush_sr'],
        'home_pass_sr_residual': lambda x: x['sides']['home']['res']['pass_sr'],
        'visitor_margin_residual': lambda x: -x['res'],
    }
    alt = {}
    for name, f in meas.items():
        items = [(grp(x), f(x)) for x in ag if f(x) is not None]
        A = [y for g_, y in items if g_]; O = [y for g_, y in items if not g_]
        ci, _ = boot(contrast, items)
        alt[name] = {'altitude_mean': round(mean(A), 4), 'other_mean': round(mean(O), 4), 'difference': round(mean(A) - mean(O), 4),
                     'ci95_descriptive': [round(c, 4) for c in ci], 'n_altitude': len(A), 'n_other': len(O)}
    tempo = {}
    for lab, lo, hi in (('slow', 0, 0), ('middle', 0, 2), ('fast', 2, 2)):
        def tt(x, lo=lo, hi=hi, lab=lab):
            c = C[x['season']]['o_plays_pg']; v = x['sides']['away']['prof']['plays_pg']
            return v < c[0] if lab == 'slow' else (v >= c[2] if lab == 'fast' else c[0] <= v < c[2])
        A = [-x['res'] for x in ag if grp(x) and tt(x)]; O = [-x['res'] for x in ag if not grp(x) and tt(x)]
        tempo[lab] = {'altitude_mean': round(mean(A), 2) if A else None, 'other_mean': round(mean(O), 2), 'n_altitude': len(A)}
    alt26 = [{'date': x['date'][:10], 'home': x['home'], 'away': x['away'], 'visitor_margin_residual': round(-x['res'], 1),
              'visitor_offense_fade': None if x['sides']['away']['late_minus_all'] is None else round(x['sides']['away']['late_minus_all'], 3),
              'visitor_defense_fade': None if x['sides']['home']['late_minus_all'] is None else round(x['sides']['home']['late_minus_all'], 3),
              'visitor_plays_minus_prior': round(x['sides']['away']['plays_minus_prior'], 1)}
             for x in ag if x['season'] == 2026 and grp(x)]

    # weather extremes: development years only, exploratory
    W = [x for x in G if x['wx'] and not x['roof'] and DEV[0] <= x['season'] <= DEV[1]]
    conds = {'wind>=8 vs <8 m/s': lambda w: None if w['wind'] is None else int(w['wind'] >= 8),
             'tmin<=-5 vs >=0 C': lambda w: None if w['tmin'] is None else (1 if w['tmin'] <= -5 else (0 if w['tmin'] >= 0 else None)),
             'precip>=5 vs 0 mm': lambda w: None if w['precip'] is None else (1 if w['precip'] >= 5 else (0 if w['precip'] == 0 else None))}
    wx = {}
    for cname, cf in conds.items():
        rows = [(cf(x['wx']), x) for x in W]; rows = [(c, x) for c, x in rows if c is not None]
        e = {'n_extreme': sum(c for c, _ in rows), 'n_ordinary': sum(1 - c for c, _ in rows)}
        e['total_residual'] = [round(mean([x['total_res'] for c, x in rows if c == k]), 2) for k in (1, 0)]
        for u in ('pass_sr', 'rush_sr'):
            e[u + '_residual'] = [round(mean([s['res'][u] for c, x in rows if c == k for s in x['sides'].values() if s['res'][u] is not None]), 4) for k in (1, 0)]
        by = {}
        for lab, idx in (('run-oriented', 0), ('pass-oriented', 2)):
            def sel(s, x, idx=idx):
                rs = s['prof']['run_share']; c = C[x['season']]['o_run_share']
                return rs is not None and (rs >= c[2] if idx == 0 else rs < c[0])
            by[lab] = {u: [None if not v else round(mean(v), 4) for v in
                           ([s['res'][u] for c, x in rows if c == k for s in x['sides'].values() if sel(s, x) and s['res'][u] is not None] for k in (1, 0))]
                       for u in ('pass_sr', 'rush_sr', 'ppd')}
        e['by_offense_style [extreme, ordinary]'] = by
        wx[cname] = e

    # CFP 2026 profiles from all 2026 games to date
    rows, by_game, by_team = frames(2026)
    fbs26 = sorted((r for r in rows if r['team_fbs'] and r['opp_fbs'] and r.get('off')), key=lambda r: r['date'])
    end = '9999'
    lg = league(fbs26, end, {})
    allp = {t: profile(by_team, by_game, t, end) for t in {r['team'] for r in fbs26}}
    allp = {t: p for t, p in allp.items() if p['n'] >= 6}

    def pct(team, side, k, higher_better):
        vals = [p[side][k] for p in allp.values() if p[side][k] is not None]; v = allp[team][side][k]
        r = sum(1 for z in vals if (z < v if higher_better else z > v)) / (len(vals) - 1)
        return round(100 * r)
    prof = {}
    for t in CFP:
        if t not in allp:
            prof[t] = None; continue
        p = allp[t]
        prof[t] = {'games': p['n'],
                   'offense': {k: round(p['off'][k], 3) for k in ('plays_pg', 'run_share', 'rush_sr', 'pass_sr', 'expl', 'sr', 'ppd', 'spp')},
                   'offense_pct': {k: pct(t, 'off', k, True) for k in ('plays_pg', 'run_share', 'rush_sr', 'pass_sr', 'expl', 'sr', 'ppd')},
                   'defense_allowed': {k: round(p['def'][k], 3) for k in ('rush_sr', 'pass_sr', 'expl', 'sr', 'ppd')},
                   'defense_pct (higher = better)': {k: pct(t, 'def', k, False) for k in ('rush_sr', 'pass_sr', 'expl', 'sr', 'ppd')}}
    met26 = [e for e in R if e['season'] == 2026]
    cfp_meetings = sorted({(r['date'][:10], r['team'], r['opp'], r['pf'], r['pa']) for r in rows if r['team'] in CFP and r['opp'] in CFP and r['team'] < r['opp']})
    out = {'kind': 'matchup_dynamics_results', 'preregistration': 'matchup-dynamics-preregistration.md (bfb83405, corrected 7c610238)',
           'margin_model': {'a': round(a, 3), 'b': round(b, 3), 'home': round(h, 3), 'fit': 'non-rematch FBS games 2016-2020', 'n_fit': len(fit), 'residual_sd_dev': round(sd, 2)},
           'games_built': len(G), 'rematch_pairs': {'development': sum(1 for e in R if inside(DEV, e['season'])), 'validation': sum(1 for e in R if inside(VAL, e['season'])), '2026': len(met26)},
           'confirmatory': res, 'rematches': R,
           'altitude_mechanisms_descriptive': {'definition': 'visitors with proxy station < 600 m; altitude venue proxy >= 1200 m vs other venues; 2016-2026 pooled; no test',
                                               'measures': alt, 'visitor_margin_residual_by_visitor_tempo': tempo, 'games_2026': alt26},
           'weather_extremes_exploratory_2016_2020': {'n_games': len(W), 'conditions': wx},
           'cfp_2026_profiles': {'league_2026': {k: (round(v, 3) if v is not None else None) for k, v in lg.items()}, 'teams': prof},
           'cfp_2026_meetings_between_field_teams': cfp_meetings}
    (HERE / 'matchup-dynamics-results.json').write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps({k: {'dev': v['development'].get('estimate'), 'val': v['validation'].get('estimate'), 'val_ci': v['validation'].get('ci95'),
                          'p': v['validation'].get('p'), 'n': (v['development']['n'], v['validation']['n']), 'verdict': v['verdict']} for k, v in res.items()}, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
