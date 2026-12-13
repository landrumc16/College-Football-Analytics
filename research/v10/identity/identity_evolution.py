"""Chronological offensive and defensive identity of every FBS program, 2016-2026, from retained team-game boxes [D].

Measures (FBS-vs-FBS regular and post-season games; rates use non-garbage-time snaps):
  pace                all plays in drives per game (the boxes' 'plays' field excludes garbage time)
  run_share           rushes / (rushes + dropbacks)
  rush_sr, pass_sr    success rates on rushes and dropbacks
  rush_expl, pass_expl  explosive-play rates by type
  stuff_rate          rushes stopped at or behind the line
  sack_rate           sacks / dropbacks
  secs_per_play       drive seconds / drive plays (tempo proxy; games with implausible drive clocks excluded)
  ppd                 points per drive
Defensive versions use the opponent's offensive rows.

Identity change is judged against ordinary variability:
  * season-to-season: a program's change is expressed as a z-score against the change distribution of all programs;
  * in-season: first-half vs second-half of the season, against the same split for all programs.
A change is called "beyond ordinary variability" only when |z| >= 2. This is description, not a hypothesis test; it
labels nothing about why a change happened. Box data cannot show formations, personnel packages, blocking schemes,
concepts or coverages [U].

Usage: identity_evolution.py [TEAM ...]   (writes identity-evolution.json; prints the named teams)
"""
import gzip
import json
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SEASONS = range(2016, 2027)
MEASURES = ['pace', 'run_share', 'rush_sr', 'pass_sr', 'rush_expl', 'pass_expl', 'stuff_rate', 'sack_rate',
            'secs_per_play', 'ppd']


def rows(season):
    return json.load(gzip.open(ROOT / f'research/v8/team-games/{season}.json.gz'))['rows']


def unit(games):
    """Aggregate a list of offensive box dicts into identity measures."""
    s = defaultdict(float)
    for g in games:
        for k, v in g.items():
            if isinstance(v, (int, float)):
                s[k] += v
    n = len(games)
    # drive clock is corrupted in a few boxes (e.g. 85 s/play); use only games with a plausible 10-45 s per play
    ok = [g for g in games if g.get('drive_plays') and 10 <= g.get('drive_secs', 0) / g['drive_plays'] <= 45]
    secs, splays = sum(g['drive_secs'] for g in ok), sum(g['drive_plays'] for g in ok)
    if not n or not s['rush'] + s['db'] or not s['drives']:
        return None
    return {
        'games': n,
        'pace': s['drive_plays'] / n,
        'run_share': s['rush'] / (s['rush'] + s['db']),
        'rush_sr': s['rush_succ'] / s['rush'] if s['rush'] else None,
        'pass_sr': s['db_succ'] / s['db'] if s['db'] else None,
        'rush_expl': s['rush_expl'] / s['rush'] if s['rush'] else None,
        'pass_expl': s['db_expl'] / s['db'] if s['db'] else None,
        'stuff_rate': s['rush_stuff'] / s['rush'] if s['rush'] else None,
        'sack_rate': s['sacks'] / s['db'] if s['db'] else None,
        'secs_per_play': secs / splays if splays else None,
        'ppd': s['drive_pts'] / s['drives'],
    }


def season_games(season):
    """{team: [(week, off_box, def_box)]} for FBS-vs-FBS games with plays."""
    by_game = defaultdict(list)
    for r in rows(season):
        if r.get('team_fbs') and r.get('opp_fbs') and r.get('has_plays') and r.get('off'):
            by_game[r['game_id']].append(r)
    out = defaultdict(list)
    for pair in by_game.values():
        if len(pair) != 2:
            continue
        a, b = pair
        for me, them in ((a, b), (b, a)):
            out[me['team']].append((me['date'], me['off'], them['off']))
    for t in out:
        out[t].sort(key=lambda x: x[0])
    return out


def pct_rank(values, x):
    vals = [v for v in values if v is not None]
    return round(100 * sum(v < x for v in vals) / max(1, len(vals) - 1)) if x is not None else None


def build():
    table = {}  # (team, season) -> {'off':..., 'def':..., 'off_h1':..., 'off_h2':..., ...}
    for season in SEASONS:
        for team, gs in season_games(season).items():
            if len(gs) < 6:
                continue
            half = len(gs) // 2
            table[(team, season)] = {
                'off': unit([g[1] for g in gs]), 'def': unit([g[2] for g in gs]),
                'off_h1': unit([g[1] for g in gs[:half]]), 'off_h2': unit([g[1] for g in gs[half:]]),
                'def_h1': unit([g[2] for g in gs[:half]]), 'def_h2': unit([g[2] for g in gs[half:]]),
            }
    # percentiles within season
    for side in ('off', 'def'):
        for season in SEASONS:
            keys = [k for k in table if k[1] == season and table[k][side]]
            for m in MEASURES:
                vals = [table[k][side][m] for k in keys]
                for k in keys:
                    table[k][side][m + '_pct'] = pct_rank(vals, table[k][side][m])
    # variability baselines
    yoy, ins = defaultdict(list), defaultdict(list)
    for (team, season), v in table.items():
        prev = table.get((team, season - 1))
        for side in ('off', 'def'):
            for m in MEASURES:
                if prev and prev[side] and v[side] and prev[side][m] is not None and v[side][m] is not None:
                    yoy[(side, m)].append(v[side][m] - prev[side][m])
                h1, h2 = v[side + '_h1'], v[side + '_h2']
                if h1 and h2 and h1[m] is not None and h2[m] is not None:
                    ins[(side, m)].append(h2[m] - h1[m])
    base = {'season_to_season_sd': {f'{s}.{m}': round(st.pstdev(x), 4) for (s, m), x in yoy.items()},
            'in_season_sd': {f'{s}.{m}': round(st.pstdev(x), 4) for (s, m), x in ins.items()},
            'in_season_mean': {f'{s}.{m}': round(st.mean(x), 4) for (s, m), x in ins.items()}}
    return table, base


def profile(team, table, base):
    out = []
    for season in SEASONS:
        v = table.get((team, season))
        if not v:
            continue
        prev = table.get((team, season - 1))
        rec = {'season': season, 'games': v['off']['games']}
        for side in ('off', 'def'):
            rec[side] = {m: (round(v[side][m], 3) if v[side][m] is not None else None) for m in MEASURES}
            rec[side + '_pct'] = {m: v[side][m + '_pct'] for m in MEASURES}
            if prev and prev[side]:
                rec[side + '_change_z'] = {
                    m: round((v[side][m] - prev[side][m]) / base['season_to_season_sd'][f'{side}.{m}'], 2)
                    for m in MEASURES if v[side][m] is not None and prev[side][m] is not None}
            h1, h2 = v[side + '_h1'], v[side + '_h2']
            if h1 and h2:
                rec[side + '_in_season_z'] = {
                    m: round((h2[m] - h1[m] - base['in_season_mean'][f'{side}.{m}'])
                             / base['in_season_sd'][f'{side}.{m}'], 2)
                    for m in MEASURES if h1[m] is not None and h2[m] is not None}
        out.append(rec)
    return out


def main(argv):
    table, base = build()
    teams = sorted({k[0] for k in table})
    doc = {'kind': 'identity_evolution', 'evidence': 'D (team-game boxes, FBS-vs-FBS)', 'seasons': [2016, 2026],
           'threshold': 'change called beyond ordinary variability only when |z| >= 2', 'baselines': base,
           'not_observable': ['formations and personnel packages', 'blocking schemes and run concepts',
                              'passing concepts and QB responsibilities', 'fronts, coverages and pressure packages',
                              'down-and-distance play-calling'],
           'teams': {t: profile(t, table, base) for t in teams}}
    (HERE / 'identity-evolution.json').write_text(json.dumps(doc, separators=(',', ':'), sort_keys=True))
    for t in argv:
        print('==', t)
        for r in doc['teams'][t]:
            o, p, z = r['off'], r['off_pct'], r.get('off_change_z', {})
            print(r['season'], r['games'], ' '.join(f"{m}={o[m]}({p[m]}{'' if abs(z.get(m, 0)) < 2 else ' z' + str(z[m])})"
                                                     for m in ('pace', 'run_share', 'pass_sr', 'rush_sr', 'pass_expl', 'secs_per_play', 'ppd')))


if __name__ == '__main__':
    main(sys.argv[1:])
