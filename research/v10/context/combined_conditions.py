"""Combined game conditions study, executing combined-conditions-preregistration.md (committed 985ab94f).

Inputs: research/v8 team-games and challenger features, venue-proxies.json, NCAA-origin attendance archive, and NOAA
ISD-Lite hourly files (public domain; read from a local directory, not committed). Writes:
  game-context-2016-2025.json.gz   derived per-game context (distance, time-zone shift, local kickoff, elevation,
                                   observed weather summary or unknown, attendance ratio, prior tempo/identity, rest)
  combined-conditions-results.json contrasts, development and validation, bootstrap intervals, BH verdicts
Usage: combined_conditions.py <isd-lite directory>
"""
import csv, gzip, json, math, random, re, sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
SEASONS = range(2016, 2026)
DEV, VAL = range(2016, 2022), range(2022, 2026)
PRACTICAL = 1.5
SEED = 20261213


def gap_model():
    recs = [r for r in json.load(gzip.open(ROOT / 'research/v8/challenger-features.json.gz'))['records']
            if r['x'].get('gap') is not None]
    fit = [r for r in recs if 2016 <= r['season'] <= 2021]
    xs = [r['x']['gap'] for r in fit]; ys = [r['margin'] for r in fit]
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
    return my - b * mx, b, {r['game_id']: r for r in recs}


def haversine_km(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a['lat'], a['lon'], b['lat'], b['lon']))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h))


def utc_offset_h(tz, when):
    return when.astimezone(ZoneInfo(tz)).utcoffset().total_seconds() / 3600


class Weather:
    def __init__(self, lite_dir):
        self.dir, self.cache = Path(lite_dir), {}

    def hours(self, station, year):
        key = (station, year)
        if key not in self.cache:
            obs = {}
            p = self.dir / f'{station}-{year}.gz'
            if p.exists():
                for line in gzip.open(p, 'rt'):
                    f = line.split()
                    if len(f) < 12:
                        continue
                    t = datetime(int(f[0]), int(f[1]), int(f[2]), int(f[3]), tzinfo=timezone.utc)
                    v = lambda s: None if s == '-9999' else int(s)
                    obs[t] = {'temp_c': None if v(f[4]) is None else v(f[4]) / 10,
                              'wind_ms': None if v(f[8]) is None else v(f[8]) / 10,
                              'precip_mm': None if v(f[10]) is None else max(v(f[10]), 0) / 10}
            self.cache[key] = obs
        return self.cache[key]

    def window(self, station, kick):
        start = kick.replace(minute=0, second=0, microsecond=0)
        obs = self.hours(station, start.year)
        got = [obs[start + timedelta(hours=h)] for h in range(4) if start + timedelta(hours=h) in obs]
        if len(got) < 3:
            return None   # unknown, never assumed normal
        winds = [o['wind_ms'] for o in got if o['wind_ms'] is not None]
        temps = [o['temp_c'] for o in got if o['temp_c'] is not None]
        prec = [o['precip_mm'] for o in got if o['precip_mm'] is not None]
        return {'reports': len(got), 'mean_wind_ms': round(sum(winds) / len(winds), 1) if winds else None,
                'min_temp_c': min(temps) if temps else None, 'precip_mm': round(sum(prec), 1) if prec else None}


def attendance():
    def norm(s):
        return set(re.sub(r'[^a-z ]', ' ', s.lower().replace('&', 'and')).split()) - {'university', 'of', 'the', 'state', 'st'}
    out = {}
    for season in SEASONS:
        idx = defaultdict(list)
        for r in csv.DictReader(gzip.open(ROOT / f'research/archive/verified/ncaa/ncaa_mfb_schedule_{season}.csv.gz', 'rt')):
            try:
                idx[(datetime.strptime(r['date'], '%m/%d/%Y').date(), int(r['team_score']), int(r['opponent_score']))].append(r)
            except ValueError:
                continue
        for g in json.load(gzip.open(ROOT / f'research/v8/team-games/{season}.json.gz'))['rows']:
            if g['site'] != 'home' or not g['date']:
                continue
            d = (datetime.fromisoformat(g['date'].replace('Z', '+00:00')) - timedelta(hours=6)).date()
            cands = [c for dd in (d, d - timedelta(days=1), d + timedelta(days=1)) for c in idx.get((dd, g['pf'], g['pa']), [])]
            best = max(cands, key=lambda c: len(norm(c['team_name']) & norm(g['team'])) + len(norm(c['opponent']) & norm(g['opp'])), default=None)
            if best and (len(norm(best['team_name']) & norm(g['team'])) + len(norm(best['opponent']) & norm(g['opp']))) >= 1:
                try:
                    out[g['game_id']] = int(best['attendance']) or None
                except ValueError:
                    pass
    return out


def build(lite_dir):
    a, b, feats = gap_model()
    venues = json.loads((HERE / 'venue-proxies.json').read_text())
    V, dome = venues['teams'], venues['closed_roof']
    wx, att = Weather(lite_dir), attendance()
    games = []
    for season in SEASONS:
        rows = json.load(gzip.open(ROOT / f'research/v8/team-games/{season}.json.gz'))['rows']
        by_team = defaultdict(list)
        for r in rows:
            if r['date']:
                by_team[r['team']].append(r)
        for t in by_team:
            by_team[t].sort(key=lambda r: r['date'])
        tempo = {}

        def prior(team, kick):
            prev = [r for r in by_team[team] if r['date'] < kick]
            fbs = [r for r in prev if r['opp_fbs'] and r.get('off')]
            rush = sum(r['off']['rush'] for r in fbs); db = sum(r['off']['db'] for r in fbs)
            return {'n': len(fbs), 'last': prev[-1]['date'] if prev else None,
                    'plays_pg': sum(r['off']['plays'] for r in fbs) / len(fbs) if fbs else None,
                    'run_share': rush / (rush + db) if rush + db else None}
        for g in rows:
            if g['site'] != 'home' or not (g['team_fbs'] and g['opp_fbs']) or not g['date']:
                continue
            f = feats.get(g['game_id'])
            if not f or f['home'] != g['team'] or g['team'] not in V or g['opp'] not in V:
                continue
            kick = datetime.fromisoformat(g['date'].replace('Z', '+00:00'))
            home, away = g['team'], g['opp']
            ph, pa_ = prior(home, g['date']), prior(away, g['date'])
            rest = lambda p: (kick - datetime.fromisoformat(p['last'].replace('Z', '+00:00'))).total_seconds() / 86400 if p['last'] else None
            vh, va = V[home], V[away]
            local = kick.astimezone(ZoneInfo(vh['time_zone']))
            roof = home in dome and dome[home][0] <= season <= dome[home][1]
            games.append({
                'game_id': g['game_id'], 'season': season, 'week': g['week'], 'home': home, 'away': away,
                'residual_home': (g['pf'] - g['pa']) - (a + b * f['x']['gap']),
                'distance_km': round(haversine_km(vh, va)),
                'tz_shift_h': utc_offset_h(vh['time_zone'], kick) - utc_offset_h(va['time_zone'], kick),
                'local_kick_h': local.hour + local.minute / 60,
                'venue_elev_m': vh['station_elev_m'], 'visitor_home_elev_m': va['station_elev_m'],
                'closed_roof': roof, 'weather': None if roof else wx.window(vh['station'], kick),
                'attendance': att.get(g['game_id']),
                'rest_home': rest(ph), 'rest_away': rest(pa_),
                'prior_games': {'home': ph['n'], 'away': pa_['n']},
                'plays_pg': {'home': ph['plays_pg'], 'away': pa_['plays_pg']},
                'run_share': {'home': ph['run_share'], 'away': pa_['run_share']}})
    # tempo terciles per season (prior plays per game of teams with >= 3 prior FBS games, at their own kickoffs)
    for season in SEASONS:
        vals = sorted(x['plays_pg'][s] for x in games if x['season'] == season for s in ('home', 'away')
                      if x['prior_games'][s] >= 3 and x['plays_pg'][s] is not None)
        cut = vals[int(len(vals) * 2 / 3)] if vals else None
        for x in games:
            if x['season'] == season:
                x['fast_tercile_cut'] = cut
    # attendance ratio within season group (2016-2019, 2021-2025), 2020 excluded
    grp = lambda s: None if s == 2020 else ('pre' if s < 2020 else 'post')
    means = defaultdict(list)
    for x in games:
        if x['attendance'] and grp(x['season']):
            means[(x['home'], grp(x['season']))].append(x['attendance'])
    for x in games:
        m = means.get((x['home'], grp(x['season'])))
        x['attendance_ratio'] = round(x['attendance'] / (sum(m) / len(m)), 3) if x['attendance'] and m and grp(x['season']) else None
    return games


# ---------- contrasts ----------
def mean(v):
    return sum(v) / len(v) if v else None


def did(cells):
    """cells: dict of 4 lists keyed (a1,b1),(a0,b1),(a1,b0),(a0,b0) -> (m11-m01)-(m10-m00)"""
    m = {k: mean(v) for k, v in cells.items()}
    if any(v is None for v in m.values()):
        return None
    return (m[(1, 1)] - m[(0, 1)]) - (m[(1, 0)] - m[(0, 0)])


def diff(cells):
    m1, m0 = mean(cells[1]), mean(cells[0])
    return None if m1 is None or m0 is None else m1 - m0


def assign(h, x):
    """Return (cell key, outcome) for game x under hypothesis h, or None if the game is not in the comparison."""
    vis = -x['residual_home']
    known = lambda s: x['prior_games'][s] >= 3
    if h == 'H1':
        if x['rest_away'] is None:
            return None
        short = 1 if x['rest_away'] <= 6 else (0 if x['rest_away'] >= 7 else None)
        return None if short is None else ((int(x['distance_km'] >= 1500), short), vis)
    if h in ('H2a', 'H2b'):
        s = x['tz_shift_h']; k = x['local_kick_h']
        grp = (1 if s >= 2 else 0 if s == 0 else None) if h == 'H2a' else (1 if s <= -2 else 0 if s == 0 else None)
        if grp is None:
            return None
        if h == 'H2a':
            t = 1 if k < 13 else (0 if k >= 15 else None)
        else:
            t = 1 if k >= 19 else (0 if 12 <= k < 17 else None)
        return None if t is None else ((t, grp), vis)
    if h == 'H3a':
        if x['visitor_home_elev_m'] >= 600:
            return None
        return (int(x['venue_elev_m'] >= 1200), vis)
    if h == 'H3b':
        if x['visitor_home_elev_m'] >= 600 or not known('away') or x['fast_tercile_cut'] is None:
            return None
        return ((int(x['plays_pg']['away'] >= x['fast_tercile_cut']), int(x['venue_elev_m'] >= 1200)), vis)
    if h == 'H4':
        w = x['weather']
        if w is None or not (known('home') and known('away')):
            return None
        dh, da = 1 - x['run_share']['home'], 1 - x['run_share']['away']
        if abs(dh - da) < 0.08:
            return None
        adverse = ((w['mean_wind_ms'] or 0) >= 6.7) or ((w['precip_mm'] or 0) >= 2.5) or (w['min_temp_c'] is not None and w['min_temp_c'] <= 0)
        if w['mean_wind_ms'] is None and w['precip_mm'] is None and w['min_temp_c'] is None:
            return None
        return (int(adverse), x['residual_home'] if dh > da else -x['residual_home'])
    if h == 'H6':
        out = []
        for side, opp in (('home', 'away'), ('away', 'home')):
            r = x[f'rest_{side}']
            if r is None or not known(opp):
                continue
            prep = 1 if r >= 12 else (0 if 6 <= r <= 8 else None)
            if prep is None:
                continue
            res = x['residual_home'] if side == 'home' else -x['residual_home']
            out.append(((prep, int(x['run_share'][opp] >= 0.68)), res))
        return out or None
    if h == 'C7':
        return None   # handled separately (terciles)
    raise ValueError(h)


KIND = {'H1': 'did', 'H2a': 'did', 'H2b': 'did', 'H3a': 'diff', 'H3b': 'did', 'H4': 'diff', 'H6': 'did', 'C7': 'diff'}
SIGN = {'H1': -1, 'H2a': -1, 'H2b': -1, 'H3a': -1, 'H3b': -1, 'H4': -1, 'H6': 1, 'C7': 1}


def collect(h, games):
    items = []
    if h == 'C7':
        for season_grp in ('pre', 'post'):
            g = [x for x in games if x['attendance_ratio'] is not None and x['season'] != 2020
                 and (x['season'] < 2020) == (season_grp == 'pre')]
            r = sorted(x['attendance_ratio'] for x in g)
            if len(r) < 9:
                continue
            lo, hi = r[len(r) // 3], r[2 * len(r) // 3]
            items += [(1 if x['attendance_ratio'] >= hi else 0, x['residual_home'], x['season']) for x in g
                      if x['attendance_ratio'] >= hi or x['attendance_ratio'] < lo]
        return items
    for x in games:
        a = assign(h, x)
        if a is None:
            continue
        for key, y in (a if isinstance(a, list) else [a]):
            items.append((key, y, x['season']))
    return items


def estimate(h, items):
    cells = defaultdict(list)
    for k, y, _ in items:
        cells[k].append(y)
    if KIND[h] == 'did':
        for k in ((1, 1), (0, 1), (1, 0), (0, 0)):
            cells.setdefault(k, [])
        return did(cells), {f'{k[0]}{k[1]}': len(v) for k, v in sorted(cells.items())}
    cells.setdefault(0, []); cells.setdefault(1, [])
    return diff(cells), {str(k): len(v) for k, v in sorted(cells.items())}


def bootstrap(h, items, n=2000, cluster=False):
    rng = random.Random(SEED); est = []
    if cluster:
        by = defaultdict(list)
        for it in items:
            by[it[2]].append(it)
        seasons = sorted(by)
    for _ in range(n):
        if cluster:
            sample = [it for s in (rng.choice(seasons) for _ in seasons) for it in by[s]]
        else:
            sample = [items[rng.randrange(len(items))] for _ in items]
        e, _c = estimate(h, sample)
        if e is not None:
            est.append(e)
    est.sort()
    if len(est) < n * 0.9:
        return None
    m = sum(est) / len(est); sd = math.sqrt(sum((e - m) ** 2 for e in est) / (len(est) - 1))
    return {'ci95': [round(est[int(0.025 * len(est))], 2), round(est[int(0.975 * len(est))], 2)], 'se': sd}


def p_two_sided(est, se):
    if est is None or not se:
        return None
    z = abs(est) / se
    return math.erfc(z / math.sqrt(2))


def main(lite_dir):
    games = build(lite_dir)
    with gzip.GzipFile(HERE / 'game-context-2016-2025.json.gz', 'wb', mtime=0) as f:
        f.write((json.dumps({'kind': 'derived_game_context', 'preregistration': 'combined-conditions-preregistration.md',
                             'weather_source': 'NOAA ISD-Lite hourly, nearest home station, kickoff to kickoff+3h; null = unknown',
                             'games': games}, sort_keys=True) + '\n').encode())
    res = {'kind': 'combined_conditions_results', 'preregistration_commit': '985ab94f', 'practical_threshold_points': PRACTICAL,
           'coverage': {'games': len(games),
                        'weather_known': sum(x['weather'] is not None for x in games),
                        'weather_unknown_open_air': sum(x['weather'] is None and not x['closed_roof'] for x in games),
                        'closed_roof': sum(x['closed_roof'] for x in games),
                        'attendance_ratio_known': sum(x['attendance_ratio'] is not None for x in games)},
           'H5': 'untestable: playing surface is not held for any game', 'hypotheses': {}}
    for h in KIND:
        r = {'kind': KIND[h], 'predicted_sign': SIGN[h]}
        for name, seasons in (('development', DEV), ('validation', VAL)):
            items = collect(h, [x for x in games if x['season'] in seasons])
            est, cells = estimate(h, items)
            bs = bootstrap(h, items) if est is not None else None
            cl = bootstrap(h, items, cluster=True) if est is not None else None
            r[name] = {'estimate': None if est is None else round(est, 2), 'cells_n': cells,
                       'ci95_game_bootstrap': bs and bs['ci95'], 'ci95_season_cluster': cl and cl['ci95'],
                       'p': None if not bs else round(p_two_sided(est, bs['se']), 4)}
        res['hypotheses'][h] = r
    # Benjamini-Hochberg on validation p-values
    ps = sorted((v['validation']['p'], h) for h, v in res['hypotheses'].items() if v['validation']['p'] is not None)
    m = len(ps); passed = set()
    for i, (p, h) in enumerate(ps, 1):
        if p <= 0.05 * i / m:
            passed = {hh for _, hh in ps[:i]}
    for h, v in res['hypotheses'].items():
        d, val = v['development']['estimate'], v['validation']['estimate']
        ok = (d is not None and val is not None and d * SIGN[h] > 0 and val * SIGN[h] > 0
              and abs(val) >= PRACTICAL and h in passed)
        v['bh_pass_validation'] = h in passed
        v['verdict'] = 'supported' if ok else ('untestable (empty comparison cell)' if val is None else 'inconclusive')
    (HERE / 'combined-conditions-results.json').write_text(json.dumps(res, indent=1) + '\n')
    print(json.dumps(res['coverage']))
    for h, v in res['hypotheses'].items():
        print(f"{h:4} dev {v['development']['estimate']} n{v['development']['cells_n']} | val {v['validation']['estimate']} "
              f"{v['validation']['ci95_game_bootstrap']} p={v['validation']['p']} n{v['validation']['cells_n']} -> {v['verdict']}")


if __name__ == '__main__':
    main(sys.argv[1])
