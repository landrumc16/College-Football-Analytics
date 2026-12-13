"""Altitude mechanism description (no test): sustained drives, tempo and late-game defense.

Classification as in #215: visitors whose proxy station is below 600 m, at home venues whose proxy station is at or
above 1,200 m, compared with the same visitors' road games elsewhere. Pooled 2016-2026; these games have already been
used for altitude, so nothing here is a confirmation (2027 is reserved for A1, AM1, AM2). Writes
altitude-mechanisms-results.json. Depth and substitution patterns are not observable in box data [U].
Usage: altitude_mechanisms.py
"""
import json, sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import matchup_dynamics as md  # noqa: E402
from environment_components import boot, contrast, mean  # noqa: E402


def main():
    V = json.loads((HERE / 'venue-proxies.json').read_text()); T = V['teams']
    items = defaultdict(list)
    for season in range(2016, 2027):
        rows, by_game, by_team = md.frames(season)
        for g in rows:
            if g['site'] != 'home' or not (g['team_fbs'] and g['opp_fbs']) or g['team'] not in T or g['opp'] not in T:
                continue
            if T[g['opp']]['station_elev_m'] >= 600:
                continue
            h, w = g, by_game[g['game_id']].get(g['opp'])
            if not (w and h.get('off') and w.get('off')):
                continue
            ph, pw = (md.profile(by_team, by_game, t, g['date']) for t in (h['team'], w['team']))
            if ph['n'] < 3 or pw['n'] < 3:
                continue
            alt = int(T[h['team']]['station_elev_m'] >= 1200)
            ho, wo = h['off'], w['off']
            ppd = lambda b: b['drive_plays'] / b['drives'] if b.get('drives') else None
            spd = lambda b: b['drive_secs'] / b['drives'] if b.get('drives') else None
            pdp = lambda p: p['plays_pg'] / 1  # plays per game prior
            add = lambda k, v: v is not None and items[k].append((alt, v))
            # sustained drives faced by the visiting defense (home offense), against the home team's own norm
            if ppd(ho) and ph['off']['spp'] is not None:
                add('home_plays_per_drive', ppd(ho))
                add('home_secs_per_drive', spd(ho))
            add('home_explosive_rate', ho['expl'] / ho['plays'] if ho.get('plays') else None)
            add('visitor_explosive_rate', wo['expl'] / wo['plays'] if wo.get('plays') else None)
            add('home_plays_minus_prior', ho['plays'] - ph['off']['plays_pg'])
            add('total_plays_minus_priors', ho['plays'] + wo['plays'] - ph['off']['plays_pg'] - pw['off']['plays_pg'])
            # late close-game success for each offense
            if ho.get('late_plays'):
                add('home_close_late_sr', ho['late_succ'] / ho['late_plays'])
            if wo.get('late_plays'):
                add('visitor_close_late_sr', wo['late_succ'] / wo['late_plays'])
            add('home_sr', ho['succ'] / ho['plays'] if ho.get('plays') else None)
            add('visitor_sr', wo['succ'] / wo['plays'] if wo.get('plays') else None)
            # does the visitor defense's late fade grow with the number of snaps it defended?
            if ho.get('late_plays') and ho.get('plays'):
                heavy = int(ho['plays'] >= 75)
                items[f'home_late_minus_all_by_defended_load_{heavy}'].append((alt, ho['late_succ'] / ho['late_plays'] - ho['succ'] / ho['plays']))
    out = {}
    for k, v in sorted(items.items()):
        A = [y for g, y in v if g]; O = [y for g, y in v if not g]
        if not A or not O:
            continue
        ci, _ = boot(contrast, v)
        out[k] = {'altitude': round(mean(A), 4), 'elsewhere': round(mean(O), 4), 'difference': round(mean(A) - mean(O), 4),
                  'ci95_descriptive': [round(c, 4) for c in ci], 'n_altitude': len(A), 'n_elsewhere': len(O)}
    doc = {'kind': 'altitude_mechanisms_descriptive', 'definition': __doc__.split('\n\n')[1].strip(), 'measures': out,
           'not_observable': ['depth charts and snap counts', 'substitution frequency', 'oxygen use or sideline treatment', 'in-game injuries']}
    (HERE / 'altitude-mechanisms-results.json').write_text(json.dumps(doc, indent=1) + '\n')
    for k, v in out.items():
        print(k, v)


if __name__ == '__main__':
    main()
