"""Environment components, roof, event circumstances and altitude replication.

Executes environment-components-preregistration.md (committed 38aa7960 before this script existed).
Inputs: team-games, challenger features (gap), venue-proxies.json, game-context-2016-2025.json.gz and the local NOAA
ISD-Lite directory (public domain; not committed). Writes environment-components-results.json.
Usage: environment_components.py <isd-lite directory>
"""
import gzip, json, math, random, sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
SEED = 20261213
UNIT = {'pass_sr': ('db_succ', 'db'), 'sack': ('sacks', 'db'), 'to': ('turnovers', 'drives')}


def iso(d):
    return datetime.fromisoformat(d.replace('Z', '+00:00'))


def gap_model():
    recs = [r for r in json.load(gzip.open(ROOT / 'research/v8/challenger-features.json.gz'))['records'] if r['x'].get('gap') is not None]
    fit = [r for r in recs if 2016 <= r['season'] <= 2021]
    xs = [r['x']['gap'] for r in fit]; ys = [r['margin'] for r in fit]
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
    return my - b * mx, b, {r['game_id']: r for r in recs}


def isd_window(lite, station, kick):
    p = Path(lite) / f'{station}-{kick.year}.gz'
    if not p.exists():
        return None
    start = kick.replace(minute=0, second=0, microsecond=0); want = {start + timedelta(hours=h) for h in range(4)}
    got = []
    for line in gzip.open(p, 'rt'):
        f = line.split()
        t = datetime(int(f[0]), int(f[1]), int(f[2]), int(f[3]), tzinfo=timezone.utc)
        if t in want:
            v = lambda s: None if s == '-9999' else int(s)
            got.append((v(f[4]), v(f[8]), v(f[10])))
    if len(got) < 3:
        return None
    T = [g[0] / 10 for g in got if g[0] is not None]; W = [g[1] / 10 for g in got if g[1] is not None]
    P = [max(g[2], 0) / 10 for g in got if g[2] is not None]
    return {'wind': sum(W) / len(W) if W else None, 'tmin': min(T) if T else None, 'tmax': max(T) if T else None,
            'precip': sum(P) if P else None}


def season_frames(season):
    rows = [r for r in json.load(gzip.open(ROOT / f'research/v8/team-games/{season}.json.gz'))['rows'] if r['date']]
    by_game = defaultdict(dict)
    for r in rows:
        by_game[r['game_id']][r['team']] = r
    by_team = defaultdict(list)
    for r in sorted(rows, key=lambda r: r['date']):
        by_team[r['team']].append(r)
    fbs_rows = sorted((r for r in rows if r['team_fbs'] and r['opp_fbs'] and r.get('off')), key=lambda r: r['date'])
    # previous-game total plays and season top-10% cut
    tot = []
    for g in by_game.values():
        if len(g) == 2 and all(x.get('off') for x in g.values()):
            tot.append(sum(x['off']['plays'] for x in g.values()))
    tot.sort(); cut = tot[int(0.9 * len(tot))] if tot else None
    return rows, by_game, by_team, fbs_rows, cut


def prior(by_team, by_game, team, kick):
    prev = [r for r in by_team[team] if r['date'] < kick]
    off, dfn = defaultdict(float), defaultdict(float); n = pf = pa = 0
    for r in prev:
        o = by_game[r['game_id']].get(r['opp'])
        if r['opp_fbs'] and r.get('off') and o and o.get('off'):
            n += 1; pf += r['pf']; pa += r['pa']
            for k, v in r['off'].items(): off[k] += v
            for k, v in o['off'].items(): dfn[k] += v
    last = prev[-1] if prev else None
    last_total = None
    if last:
        o = by_game[last['game_id']].get(last['opp'])
        if last.get('off') and o and o.get('off'):
            last_total = last['off']['plays'] + o['off']['plays']
    rate = lambda t, u: t[UNIT[u][0]] / t[UNIT[u][1]] if t[UNIT[u][1]] else None
    return {'n': n, 'ppg': pf / n if n else None, 'papg': pa / n if n else None,
            'plays_pg': off['plays'] / n if n else None, 'db_share': off['db'] / (off['db'] + off['rush']) if off['db'] + off['rush'] else None,
            'off': {u: rate(off, u) for u in UNIT}, 'def': {u: rate(dfn, u) for u in UNIT},
            'rest': (iso(kick) - iso(last['date'])).total_seconds() / 86400 if last else None, 'last_total': last_total}


def league(fbs_rows, kick, cache):
    if kick not in cache:
        t = defaultdict(float)
        for r in fbs_rows:
            if r['date'] >= kick:
                break
            for k, v in r['off'].items(): t[k] += v
        cache[kick] = {u: (t[UNIT[u][0]] / t[UNIT[u][1]]) if t[UNIT[u][1]] else None for u in UNIT}
    return cache[kick]


def build(lite):
    a, b, feats = gap_model()
    V = json.loads((HERE / 'venue-proxies.json').read_text())
    T, dome = V['teams'], V['closed_roof']
    out = []
    for season in range(2016, 2027):
        rows, by_game, by_team, fbs_rows, cut = season_frames(season); lcache = {}
        for g in rows:
            if g['site'] != 'home' or not (g['team_fbs'] and g['opp_fbs']) or g['team'] not in T or g['opp'] not in T:
                continue
            f = feats.get(g['game_id'])
            if not f or f['home'] != g['team']:
                continue
            h, w = g, by_game[g['game_id']].get(g['opp'])
            if not (w and h.get('off') and w.get('off')):
                continue
            ph, pw = prior(by_team, by_game, g['team'], g['date']), prior(by_team, by_game, g['opp'], g['date'])
            if ph['n'] < 3 or pw['n'] < 3:
                continue
            lg = league(fbs_rows, g['date'], lcache)
            kick = iso(g['date'])
            roof = g['team'] in dome and dome[g['team']][0] <= season <= dome[g['team']][1]
            wx = None if roof or season >= 2025 else isd_window(lite, T[g['team']]['station'], kick)
            exp_unit = lambda o, d, u: (o['off'][u] + d['def'][u] - lg[u]) if None not in (o['off'][u], d['def'][u], lg[u]) else None
            act = lambda box, u: box[UNIT[u][0]] / box[UNIT[u][1]] if box[UNIT[u][1]] else None
            offs = {}
            for side, box, po, pd in (('home', h['off'], ph, pw), ('away', w['off'], pw, ph)):
                offs[side] = {u: (act(box, u) - exp_unit(po, pd, u)) if act(box, u) is not None and exp_unit(po, pd, u) is not None else None for u in UNIT}
                offs[side].update({'rest': po['rest'], 'prev_load_top10': (po['last_total'] is not None and cut is not None and po['last_total'] >= cut),
                                   'db_share': po['db_share'], 'prior_sack_allowed': po['off']['sack'], 'opp_prior_sack_rate': pd['def']['sack']})
            late = None
            if w['off'].get('late_plays') and w['off']['plays']:
                late = w['off']['late_succ'] / w['off']['late_plays'] - w['off']['succ'] / w['off']['plays']
            out.append({'game_id': g['game_id'], 'season': season, 'home': g['team'], 'away': g['opp'],
                        'visitor_res': -((g['pf'] - g['pa']) - (a + b * f['x']['gap'])),
                        'total_res': (g['pf'] + g['pa']) - (ph['ppg'] + pw['papg'] + pw['ppg'] + ph['papg']) / 2,
                        'roof': roof, 'wx': wx, 'off': offs,
                        'venue_elev': T[g['team']]['station_elev_m'], 'visitor_elev': T[g['opp']]['station_elev_m'],
                        'visitor_lat': T[g['opp']]['lat'],
                        'visitor_late_minus_all': late,
                        'visitor_plays_minus_prior': w['off']['plays'] - pw['plays_pg']})
    return out


def boot(fn, items, n=2000):
    rng = random.Random(SEED); est = []
    for _ in range(n):
        s = [items[rng.randrange(len(items))] for _ in items]
        try:
            e = fn(s)
        except ZeroDivisionError:
            e = None
        if e is not None:
            est.append(e)
    est.sort(); m = sum(est) / len(est); sd = math.sqrt(sum((e - m) ** 2 for e in est) / (len(est) - 1))
    return [est[int(0.025 * len(est))], est[int(0.975 * len(est))]], sd


def mean(v):
    return sum(v) / len(v) if v else None


def slope(items):
    xs = [x for x, _ in items]; ys = [y for _, y in items]
    mx, my = mean(xs), mean(ys)
    return sum((x - mx) * (y - my) for x, y in items) / sum((x - mx) ** 2 for x in xs)


def contrast(items):   # items: (group 0/1, y)
    a = [y for g, y in items if g == 1]; b = [y for g, y in items if g == 0]
    return None if not a or not b else mean(a) - mean(b)


def did(items):        # items: ((a, b), y) -> (m11 - m01) - (m10 - m00)
    c = defaultdict(list)
    for k, y in items:
        c[k].append(y)
    if any(not c[k] for k in ((1, 1), (0, 1), (1, 0), (0, 0))):
        return None
    m = {k: mean(v) for k, v in c.items()}
    return (m[(1, 1)] - m[(0, 1)]) - (m[(1, 0)] - m[(0, 0)])


def tests(G):
    T = {}
    W = [x for x in G if x['wx'] and not x['roof']]
    both = lambda x, u: [x['off'][s][u] for s in ('home', 'away') if x['off'][s][u] is not None]
    T['W1'] = ('slope', -1, 0.5, lambda g: [(x['wx']['wind'], x['total_res']) for x in g if x['wx'] and x['wx']['wind'] is not None])
    T['W2'] = ('slope', -1, 0.004, lambda g: [(x['wx']['wind'], y) for x in g if x['wx'] and x['wx']['wind'] is not None for y in both(x, 'pass_sr')])

    def w3(g):
        out = []
        for x in g:
            wd = x['wx'] and x['wx']['wind']
            if wd is None or not (wd >= 6.7 or wd < 4.5):
                continue
            med = MEDIAN_DB[x['season']]
            for s in ('home', 'away'):
                o = x['off'][s]
                if o['pass_sr'] is not None and o['db_share'] is not None:
                    out.append(((int(wd >= 6.7), int(o['db_share'] >= med)), o['pass_sr']))
        return out
    T['W3'] = ('did', -1, 0.02, w3)
    T['W4'] = ('contrast', 1, 0.02, lambda g: [(int(x['wx']['precip'] >= 2.5), y) for x in g if x['wx'] and x['wx']['precip'] is not None
                                                 and (x['wx']['precip'] >= 2.5 or x['wx']['precip'] == 0) for y in both(x, 'to')])
    T['W5'] = ('did', -1, 1.5, lambda g: [((int(x['wx']['tmin'] <= 0), int(x['visitor_lat'] < 33)), x['visitor_res']) for x in g
                                          if x['wx'] and x['wx']['tmin'] is not None and (x['wx']['tmin'] <= 0 or x['wx']['tmin'] >= 10)])
    T['W6'] = ('did', -1, 1.5, lambda g: [((int(x['wx']['tmax'] >= 30), int(x['visitor_lat'] >= 40)), x['visitor_res']) for x in g
                                          if x['wx'] and x['wx']['tmax'] is not None])
    T['R1'] = ('contrast', 0, 3.0, lambda g: [(1, x['total_res']) for x in g if x['roof']] +
               [(0, x['total_res']) for x in g if not x['roof'] and x['wx'] and (x['wx']['wind'] or 0) < 4.5 and (x['wx']['precip'] or 0) == 0
                and x['wx']['tmin'] is not None and x['wx']['tmin'] >= 10])

    def off_items(g, cond, unit):
        out = []
        for x in g:
            for s in ('home', 'away'):
                o = x['off'][s]; c = cond(o)
                if c is not None and o[unit] is not None:
                    out.append((c, o[unit]))
        return out
    rest_grp = lambda o: None if o['rest'] is None else (1 if o['rest'] <= 6 else (0 if 7 <= o['rest'] <= 8.9 else None))
    T['E1'] = ('contrast', 1, 0.01, lambda g: off_items(g, rest_grp, 'sack'))
    T['E2'] = ('contrast', 1, 0.01, lambda g: off_items(g, lambda o: int(bool(o['prev_load_top10'])), 'sack'))
    T['E3'] = ('contrast', 1, 0.02, lambda g: off_items(g, rest_grp, 'to'))

    def e4(g):
        out = []
        for x in g:
            cuts = TERC[x['season']]
            for s in ('home', 'away'):
                o = x['off'][s]
                if None in (o['opp_prior_sack_rate'], o['prior_sack_allowed'], o['pass_sr']) or o['opp_prior_sack_rate'] < cuts['rush_hi']:
                    continue
                if o['prior_sack_allowed'] >= cuts['allow_hi']:
                    out.append((1, o['pass_sr']))
                elif o['prior_sack_allowed'] <= cuts['allow_lo']:
                    out.append((0, o['pass_sr']))
        return out
    T['E4'] = ('contrast', -1, 0.02, e4)
    alt = lambda x: x['visitor_elev'] < 600
    T['A2'] = ('contrast', -1, 0.03, lambda g: [(int(x['venue_elev'] >= 1200), x['visitor_late_minus_all']) for x in g if alt(x) and x['visitor_late_minus_all'] is not None])
    T['A3'] = ('contrast', -1, 2.0, lambda g: [(int(x['venue_elev'] >= 1200), x['visitor_plays_minus_prior']) for x in g if alt(x)])
    return T


SPLITS = {'W': ((2016, 2020), (2021, 2024)), 'R': ((2016, 2020), (2021, 2024)), 'E': ((2016, 2020), (2021, 2025)), 'A': ((2016, 2020), (2021, 2025))}
MEDIAN_DB, TERC = {}, {}


def main(lite):
    G = build(lite)
    for s in range(2016, 2027):
        sh = sorted(x['off'][k]['db_share'] for x in G if x['season'] == s for k in ('home', 'away') if x['off'][k]['db_share'] is not None)
        rs = sorted(x['off'][k]['opp_prior_sack_rate'] for x in G if x['season'] == s for k in ('home', 'away') if x['off'][k]['opp_prior_sack_rate'] is not None)
        al = sorted(x['off'][k]['prior_sack_allowed'] for x in G if x['season'] == s for k in ('home', 'away') if x['off'][k]['prior_sack_allowed'] is not None)
        if sh:
            MEDIAN_DB[s] = sh[len(sh) // 2]
            TERC[s] = {'rush_hi': rs[2 * len(rs) // 3], 'allow_hi': al[2 * len(al) // 3], 'allow_lo': al[len(al) // 3]}
    T = tests(G); fn = {'slope': slope, 'contrast': contrast, 'did': did}
    res = {'kind': 'environment_components_results', 'preregistration_commit': '38aa7960',
           'coverage': {'games_2016_2026': len(G), 'weather_known_2016_2024': sum(1 for x in G if x['wx']),
                        'closed_roof': sum(x['roof'] for x in G)}, 'tests': {}}
    for name, (kind, sign, thr, sel) in T.items():
        r = {'kind': kind, 'predicted_sign': sign, 'threshold': thr}
        dev, val = SPLITS[name[0]]
        for label, (lo, hi) in (('development', dev), ('validation', val)):
            items = sel([x for x in G if lo <= x['season'] <= hi])
            est = fn[kind](items) if items else None
            if est is None:
                r[label] = {'n': len(items), 'estimate': None}
                continue
            ci, se = boot(fn[kind], items)
            p = math.erfc(abs(est) / se / math.sqrt(2)) if se else None
            r[label] = {'n': len(items), 'estimate': round(est, 4), 'ci95': [round(c, 4) for c in ci], 'p': None if p is None else round(p, 4)}
        res['tests'][name] = r
    # BH within families on validation
    for fam in 'WREA':
        ps = sorted((v['validation']['p'], k) for k, v in res['tests'].items() if k[0] == fam and v['validation'].get('p') is not None)
        passed = set()
        for i, (p, k) in enumerate(ps, 1):
            if p <= 0.05 * i / len(ps):
                passed = {kk for _, kk in ps[:i]}
        for k, v in res['tests'].items():
            if k[0] != fam:
                continue
            d, vv, s = v['development'].get('estimate'), v['validation'].get('estimate'), v['predicted_sign']
            sign_ok = (d is not None and vv is not None) and ((d * s > 0 and vv * s > 0) if s else (d * vv > 0))
            v['bh_pass'] = k in passed
            v['verdict'] = 'supported' if sign_ok and abs(vv) >= v['threshold'] and k in passed else 'inconclusive'
    # A1: altitude replication on 2026 (never used for altitude)
    g26 = [x for x in G if x['season'] == 2026 and x['visitor_elev'] < 600]
    items = [(int(x['venue_elev'] >= 1200), x['visitor_res']) for x in g26]
    est = contrast(items)
    a1 = {'n_altitude': sum(1 for g, _ in items if g), 'n_other': sum(1 for g, _ in items if not g), 'estimate': None}
    if est is not None:
        ci, se = boot(contrast, items)
        a1.update({'estimate': round(est, 2), 'ci95': [round(c, 2) for c in ci],
                   'reading': 'strongly inconsistent' if ci[1] < -8 or ci[0] > 2 else ('consistent (direction only)' if est < 0 else 'not consistent in direction (underpowered; not a refutation)')})
    res['A1_altitude_replication_2026'] = a1
    (HERE / 'environment-components-results.json').write_text(json.dumps(res, indent=1) + '\n')
    print(json.dumps(res['coverage']))
    for k, v in res['tests'].items():
        print(f"{k} dev {v['development'].get('estimate')} (n{v['development']['n']}) | val {v['validation'].get('estimate')} {v['validation'].get('ci95')} p={v['validation'].get('p')} (n{v['validation']['n']}) -> {v['verdict']}")
    print('A1', a1)


if __name__ == '__main__':
    main(sys.argv[1])
