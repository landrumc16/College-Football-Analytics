"""Kickoff-window weather for 2025-2026 home games from NOAA GHCNh (AWS Open Data; U.S. Government public domain).

Streams each needed station-year once from noaa-ghcnh-pds and keeps only the hourly values inside kickoff windows, so no
raw file is stored. Window semantics match environment_components.isd_window (ISD-Lite): the four hours from the
kickoff hour, at least three present; wind = mean of hourly speeds; tmin/tmax; precip = sum of hourly amounts.
For each target hour the observation nearest the top of the hour (within 30 minutes) is used, as in ISD-Lite.

  ghcnh_windows.py acquire            -> weather-windows-2025-2026.json (committed; derived public-domain values)
  ghcnh_windows.py calibrate <lite> <ghcnh dir>  -> compares hourly GHCNh with ISD-Lite where both exist (no outcomes)
"""
import csv, gzip, io, json, sys, urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BASE = 'https://noaa-ghcnh-pds.s3.amazonaws.com/hourly/access/by-year/{y}/psv/GHCNh_USW000{w}_{y}.psv'
OUT = HERE / 'weather-windows-2025-2026.json'


def ghcnh_id(station):
    return station.split('-')[1]


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def parse_hours(lines, want=None, blank_as_zero=False):
    """Return {hour (UTC datetime): (temp, wind, precip)} using the obs nearest the top of each hour."""
    rd = csv.reader(lines, delimiter='|'); head = next(rd); ix = {k: i for i, k in enumerate(head)}
    best = {}
    for f in rd:
        try:
            t = datetime.fromisoformat(f[ix['DATE']]).replace(tzinfo=timezone.utc)
        except (ValueError, IndexError):
            continue
        h = (t + timedelta(minutes=30)).replace(minute=0, second=0)
        if want is not None and h not in want:
            continue
        vals = (num(f[ix['temperature']]), num(f[ix['wind_speed']]), num(f[ix['precipitation']]))
        if all(v is None for v in vals):  # 2026 files carry empty 5-minute placeholder rows
            continue
        routine = f[ix['temperature_Report_Type']] == 'FM15' or f[ix['wind_speed_Report_Type']] == 'FM15'
        blank_p = routine and vals[2] is None
        if blank_p and blank_as_zero:
            # From late Aug 2025 GHCNh leaves hourly precipitation blank when a routine METAR carries no precipitation
            # group (METAR convention: the group is reported only when precipitation fell; P0000 = trace). Documented
            # deviation: blank in a routine report = no precipitation. Counted per window as 'precip_blank_hours'.
            vals = (vals[0], vals[1], 0.0, True)
        else:
            vals = vals + (False,)
        # prefer the routine hourly report (FM-15, the basis of ISD-Lite), then the nearest report
        d = (0 if routine else 1, abs((t - h).total_seconds()))
        if d[1] > 1800 or (h in best and best[h][0] <= d):
            continue
        best[h] = (d,) + vals
    return {h: v[1:] for h, v in best.items()}


def window(hours, kick):
    start = kick.replace(minute=0, second=0, microsecond=0)
    got = [hours[start + timedelta(hours=k)] for k in range(4) if start + timedelta(hours=k) in hours]
    if len(got) < 3:
        return None
    T = [g[0] for g in got if g[0] is not None]; W = [g[1] for g in got if g[1] is not None]
    P = [max(g[2], 0) for g in got if g[2] is not None]
    return {'wind': round(sum(W) / len(W), 2) if W else None, 'tmin': min(T) if T else None, 'tmax': max(T) if T else None,
            'precip': round(sum(P), 2) if P else None, 'hours': len(got), 'precip_blank_hours': sum(1 for g in got if g[3])}


def games():
    V = json.loads((HERE / 'venue-proxies.json').read_text()); T, dome = V['teams'], V['closed_roof']
    need = defaultdict(list)
    for s in (2025, 2026):
        for r in json.load(gzip.open(ROOT / f'research/v8/team-games/{s}.json.gz'))['rows']:
            if r['site'] != 'home' or not (r['team_fbs'] and r['opp_fbs'] and r['date']) or r['team'] not in T:
                continue
            if r['team'] in dome and dome[r['team']][0] <= s <= dome[r['team']][1]:
                continue
            need[(T[r['team']]['station'], s)].append((r['game_id'], datetime.fromisoformat(r['date'].replace('Z', '+00:00'))))
    return need


def fetch(key, kicks):
    station, y = key; url = BASE.format(y=y, w=ghcnh_id(station))
    want = {k.replace(minute=0, second=0, microsecond=0) + timedelta(hours=h) for _, k in kicks for h in range(4)}
    try:
        with urllib.request.urlopen(url, timeout=300) as resp:
            hours = parse_hours(io.TextIOWrapper(resp, encoding='utf-8', errors='replace'), want, blank_as_zero=True)
    except Exception as e:  # recorded, not retried silently
        return key, url, None, f'{type(e).__name__}: {e}'
    return key, url, {gid: window(hours, k) for gid, k in kicks}, None


def acquire():
    need = games(); out, failures = {}, []
    with ThreadPoolExecutor(8) as ex:
        for key, url, res, err in ex.map(lambda kv: fetch(*kv), need.items()):
            if err:
                failures.append({'station': key[0], 'season': key[1], 'url': url, 'error': err}); continue
            for gid, w in res.items():
                out[gid] = {'station': key[0], 'season': key[1], 'window': w}
    doc = {'kind': 'ghcnh_kickoff_windows', 'source': 'NOAA GHCNh via AWS Open Data (noaa-ghcnh-pds); U.S. Government public domain',
           'retrieved_at': datetime.now(timezone.utc).isoformat(timespec='seconds'), 'semantics': __doc__.split('\n\n')[1].strip(),
           'games': dict(sorted(out.items())), 'failures': failures,
           'coverage': {'games': len(out), 'with_window': sum(1 for v in out.values() if v['window'])}}
    OUT.write_text(json.dumps(doc, indent=0) + '\n')
    print(json.dumps(doc['coverage']), len(failures), 'failures')


def calibrate(lite, gdir):
    V = json.loads((HERE / 'venue-proxies.json').read_text())
    by_wban = {ghcnh_id(t['station']): t['station'] for t in V['teams'].values()}
    pairs = defaultdict(list)
    for p in sorted(Path(gdir).glob('GHCNh_USW000*_2025.psv')):
        wban = p.name.split('_')[1][-5:]; st = by_wban.get(wban)
        lp = Path(lite) / f'{st}-2025.gz'
        if not st or not lp.exists():
            continue
        g = parse_hours(open(p, encoding='utf-8', errors='replace'))
        for line in gzip.open(lp, 'rt'):
            f = line.split(); h = datetime(int(f[0]), int(f[1]), int(f[2]), int(f[3]), tzinfo=timezone.utc)
            if h not in g:
                continue
            v = lambda s, d=10: None if s == '-9999' else int(s) / d
            for name, a, b in (('temp', v(f[4]), g[h][0]), ('wind', v(f[8]), g[h][1]), ('precip', None if f[10] == '-9999' else max(int(f[10]), 0) / 10, g[h][2])):  # calibration: blanks stay blank
                if a is not None and b is not None:
                    pairs[name].append((a, b))
    res = {}
    for name, ps in pairs.items():
        diff = [b - a for a, b in ps]; n = len(ps)
        res[name] = {'hours': n, 'mean_diff_ghcnh_minus_isd': round(sum(diff) / n, 3), 'share_abs_diff_le_0.5': round(sum(abs(d) <= 0.5 for d in diff) / n, 4)}
        if name == 'precip':
            res[name]['agree_on_ge_1mm'] = round(sum((a >= 1) == (b >= 1) for a, b in ps) / n, 4)
            res[name]['isd_total'] = round(sum(a for a, _ in ps), 1); res[name]['ghcnh_total'] = round(sum(b for _, b in ps), 1)
        if name == 'wind':
            res[name]['agree_on_ge_8'] = round(sum((a >= 8) == (b >= 8) for a, b in ps) / n, 4)
    print(json.dumps(res, indent=1))
    return res


if __name__ == '__main__':
    acquire() if sys.argv[1] == 'acquire' else calibrate(sys.argv[2], sys.argv[3])
