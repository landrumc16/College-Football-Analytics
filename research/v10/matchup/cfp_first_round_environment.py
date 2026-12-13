"""Pregame-knowable environment for the 2026 CFP first round (written before the first kickoff).

For each game: travel distance and time-zone shift between home proxies, local and visitor body-clock kickoff,
venue elevation, rest, and December climatology at the venue's proxy station for the kickoff window (NOAA ISD-Lite
2016-2024, Dec 12-26, kickoff hour to +3 h). Climatology stands in for a forecast; it is not one. Also lists each
venue's historical visitor residual against low-elevation visitors where the altitude watch item applies.
Usage: cfp_first_round_environment.py <isd-lite directory>
"""
import gzip, json, math, sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[3]
GAMES = [  # (visitor, host, kickoff UTC) from the archived pregame document
    ('Indiana', 'BYU', '2026-12-19T01:00:00Z'), ('Iowa', 'Tennessee', '2026-12-19T17:00:00Z'),
    ('Boise State', 'Texas', '2026-12-19T20:30:00Z'), ('Texas Tech', 'Miami', '2026-12-20T00:30:00Z')]
VERIFIED_ELEV_M = {'BYU': (1417, 'LaVell Edwards Stadium, about 4,649 ft (Wikipedia, via search summary)')}


def km(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a['lat'], a['lon'], b['lat'], b['lon']))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h))


def climatology(lite, station, kick):
    winds, temps, wet, n = [], [], 0, 0
    for year in range(2016, 2025):
        p = Path(lite) / f'{station}-{year}.gz'
        if not p.exists():
            continue
        obs = {}
        for line in gzip.open(p, 'rt'):
            f = line.split()
            if f[1] == '12':
                obs[(int(f[2]), int(f[3]))] = f
        for day in range(12, 27):
            rows = [obs.get(((datetime(year, 12, day, kick.hour, tzinfo=timezone.utc) + timedelta(hours=h)).day,
                             (kick.hour + h) % 24)) for h in range(4)]
            rows = [r for r in rows if r]
            if len(rows) < 3:
                continue
            n += 1
            w = [int(r[8]) / 10 for r in rows if r[8] != '-9999']; t = [int(r[4]) / 10 for r in rows if r[4] != '-9999']
            pr = [max(int(r[10]), 0) / 10 for r in rows if r[10] != '-9999']
            if w: winds.append(sum(w) / len(w))
            if t: temps.append(min(t))
            if pr and sum(pr) >= 2.5: wet += 1
    q = lambda v, p: sorted(v)[int(p * (len(v) - 1))] if v else None
    return {'windows': n, 'wind_ms_median': q(winds, .5), 'wind_ms_p90': q(winds, .9),
            'share_wind_ge_6_7': round(sum(w >= 6.7 for w in winds) / len(winds), 2) if winds else None,
            'min_temp_c_median': q(temps, .5), 'min_temp_c_p10': q(temps, .1),
            'share_precip_ge_2_5mm': round(wet / n, 2) if n else None}


def main(lite):
    V = json.loads((ROOT / 'research/v10/context/venue-proxies.json').read_text())['teams']
    rows = json.load(gzip.open(ROOT / 'research/v8/team-games/2026.json.gz'))['rows']
    ctx = json.load(gzip.open(ROOT / 'research/v10/context/game-context-2016-2025.json.gz'))['games']
    out = []
    for vis, host, k in GAMES:
        kick = datetime.fromisoformat(k.replace('Z', '+00:00'))
        hv, vv = V[host], V[vis]
        loc = kick.astimezone(ZoneInfo(hv['time_zone'])); body = kick.astimezone(ZoneInfo(vv['time_zone']))
        last = lambda t: max((r['date'] for r in rows if r['team'] == t and r['date'] and r['date'] < k), default=None)
        rest = {t: round((kick - datetime.fromisoformat(last(t).replace('Z', '+00:00'))).total_seconds() / 86400, 1) if last(t) else None for t in (vis, host)}
        elev = VERIFIED_ELEV_M.get(host, (hv['station_elev_m'], f"proxy station {hv['station_name']}"))
        hist = [-x['residual_home'] for x in ctx if x['home'] == host and x['visitor_home_elev_m'] < 600]
        out.append({'game': f'{vis} at {host}', 'kickoff_utc': k, 'local_kickoff': loc.strftime('%a %H:%M %Z'),
                    'visitor_body_clock': body.strftime('%H:%M %Z'), 'distance_km': round(km(hv, vv)),
                    'time_zone_shift_h_for_visitor': (loc.utcoffset() - body.utcoffset()).total_seconds() / 3600,
                    'venue_elevation_m': elev[0], 'venue_elevation_source': elev[1],
                    'visitor_home_elevation_m': vv['station_elev_m'], 'roof': 'open air',
                    'rest_days': rest, 'december_climatology_kickoff_window': climatology(lite, hv['station'], kick),
                    'altitude_watch_applies': elev[0] >= 1200 and vv['station_elev_m'] < 600,
                    'host_history_vs_low_elevation_visitors_2016_2025': {'games': len(hist), 'mean_visitor_residual': round(sum(hist) / len(hist), 1) if hist else None}})
    doc = {'kind': 'cfp_first_round_pregame_environment', 'written_before_kickoff': '2026-12-19T01:00:00Z',
           'note': 'Pregame-knowable context only. Climatology is not a forecast; no archived forecast is held. Nothing here adjusts any forecast.',
           'games': out}
    (ROOT / 'research/v10/matchup/cfp-first-round-environment.json').write_text(json.dumps(doc, indent=1) + '\n')
    for g in out:
        print(json.dumps(g))


if __name__ == '__main__':
    main(sys.argv[1])
