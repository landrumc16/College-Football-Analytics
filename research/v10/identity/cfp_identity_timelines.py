"""Dated offensive, defensive and special-teams identity timelines for the twelve 2026 CFP programs, 2016-2026 [D],
aligned with documented head-coach eras [P/V]. Descriptive; writes cfp-identity-timelines.json.

Sources: identity-evolution.json (raw measures, season-to-season and in-season z), adjusted-identity.json (game-state-
adjusted style, opponent-adjusted offensive efficiency), special_teams_plays-<season>.json (2016-2025, CFBD-derived,
already held). Special-teams measures: punts per offensive drive (lower = fewer punts: better offense and/or more
fourth-down attempts; the two cannot be separated here), field-goal accuracy from 40+ yards, share of field-goal attempts
from 50+, kickoff touchback rate. A 'break' is a season-to-season change with |z| >= 2 on any raw identity measure.
"""
import json
import statistics as st
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RAW = json.loads((HERE / 'identity-evolution.json').read_text())['teams']
ADJ = json.loads((HERE / 'adjusted-identity.json').read_text())['seasons']

# Head-coach eras within 2016-2026: general public record [P], not individually re-verified in this session unless noted;
# current coaches as in coaching_intelligence.TENURE. Mid-season interim coaches are not separated.
ERAS = {
    'Georgia': [(2016, 'Kirby Smart')],
    'Utah': [(2016, 'Kyle Whittingham'), (2026, 'Morgan Scalley')],
    'Notre Dame': [(2016, 'Brian Kelly'), (2022, 'Marcus Freeman')],
    'Wake Forest': [(2016, 'Dave Clawson'), (2025, 'Jake Dickert (V: 2025 notes)')],
    'Texas': [(2016, 'Charlie Strong'), (2017, 'Tom Herman'), (2021, 'Steve Sarkisian')],
    'Tennessee': [(2016, 'Butch Jones'), (2018, 'Jeremy Pruitt'), (2021, 'Josh Heupel')],
    'Miami': [(2016, 'Mark Richt'), (2019, 'Manny Diaz'), (2022, 'Mario Cristobal')],
    'BYU': [(2016, 'Kalani Sitake')],
    'Indiana': [(2016, 'Kevin Wilson'), (2017, 'Tom Allen'), (2024, 'Curt Cignetti')],
    'Texas Tech': [(2016, 'Kliff Kingsbury'), (2019, 'Matt Wells'), (2022, 'Joey McGuire')],
    'Iowa': [(2016, 'Kirk Ferentz')],
    'Boise State': [(2016, 'Bryan Harsin'), (2021, 'Andy Avalos'), (2024, 'Spencer Danielson')],
}
RAW_KEYS = ['run_share', 'secs_per_play', 'pass_sr', 'rush_sr', 'pass_expl', 'ppd']


def st_table(season):
    p = ROOT / f'data/knowledge/acquired/special_teams_plays-{season}.json'
    if not p.exists():
        return {}
    data = json.loads(p.read_text())['data']
    drives = {}
    for team, rows in RAW.items():
        for r in rows:
            if r['season'] == season:
                drives[team] = r['games']
    out = {}
    for t, v in data.items():
        fg40a = v.get('fg_att_40_49', 0) + v.get('fg_att_50_plus', 0)
        fg40m = v.get('fg_made_40_49', 0) + v.get('fg_made_50_plus', 0)
        out[t] = {'punts': v.get('punts'), 'fg40_pct': fg40m / fg40a if fg40a >= 5 else None,
                  'fg50_share': v.get('fg_att_50_plus', 0) / v['fg_att'] if v.get('fg_att') else None,
                  'touchback_rate': v.get('touchbacks', 0) / v['kickoffs'] if v.get('kickoffs') else None}
    return out


def drives_for(team, season):
    import gzip
    rows = json.load(gzip.open(ROOT / f'research/v8/team-games/{season}.json.gz'))['rows']
    return sum(r['off'].get('drives', 0) for r in rows if r['team'] == team and r.get('off'))


def pct(vals, x):
    vals = [v for v in vals if v is not None]
    return round(100 * sum(v < x for v in vals) / (len(vals) - 1)) if x is not None and len(vals) > 1 else None


def main():
    doc = {'kind': 'cfp_identity_timelines', 'evidence': 'D measures; P/V coach eras', 'teams': {}}
    st_cache = {s: st_table(s) for s in range(2016, 2026)}
    for team, eras in ERAS.items():
        rows = []
        for r in RAW[team]:
            s = r['season']
            coach = [c for start, c in eras if start <= s][-1]
            adj = ADJ[str(s)].get(team, {})
            rec = {'season': s, 'head_coach': coach, 'coach_change': any(start == s for start, _ in eras) and s > 2016,
                   'off_adj_pct': {k: adj.get(k + '_pct') for k in ('run_share_gs', 'secs_per_play_gs', 'pass_sr_adj', 'rush_sr_adj', 'ppd_adj')},
                   'def_pct': {k: r['def_pct'][k] for k in ('rush_sr', 'pass_sr', 'pass_expl', 'sack_rate', 'ppd')},
                   'breaks': sorted([f'off.{k} {v:+.1f}' for k, v in r.get('off_change_z', {}).items() if abs(v) >= 2 and k in RAW_KEYS + ['pace', 'sack_rate', 'stuff_rate']]
                                    + [f'def.{k} {v:+.1f}' for k, v in r.get('def_change_z', {}).items() if abs(v) >= 2 and k in RAW_KEYS + ['sack_rate']]),
                   'in_season': sorted([f'off.{k} {v:+.1f}' for k, v in r.get('off_in_season_z', {}).items() if abs(v) >= 2]
                                       + [f'def.{k} {v:+.1f}' for k, v in r.get('def_in_season_z', {}).items() if abs(v) >= 2])}
            stt = st_cache.get(s, {})
            if team in stt:
                ppd_all = {}
                for t2, v in stt.items():
                    ppd_all[t2] = v
                d = drives_for(team, s)
                rec['special_teams'] = {
                    'punts_per_drive': round(stt[team]['punts'] / d, 3) if d and stt[team]['punts'] is not None else None,
                    'fg40_pct': round(stt[team]['fg40_pct'], 3) if stt[team]['fg40_pct'] is not None else None,
                    'fg50_share': round(stt[team]['fg50_share'], 3) if stt[team]['fg50_share'] is not None else None,
                    'touchback_rate_pct': pct([v['touchback_rate'] for v in stt.values()], stt[team]['touchback_rate'])}
            rows.append(rec)
        doc['teams'][team] = rows
    # how often do breaks coincide with a coach change?
    with_change = [r for rows in doc['teams'].values() for r in rows if r['coach_change']]
    without = [r for rows in doc['teams'].values() for r in rows if not r['coach_change'] and r['season'] > 2016]
    style = lambda r: any(b.startswith(('off.run_share', 'off.secs_per_play', 'off.pace')) for b in r['breaks'])
    doc['break_alignment'] = {
        'coach_change_seasons': len(with_change), 'with_offensive_style_break': sum(map(style, with_change)),
        'other_seasons': len(without), 'other_with_offensive_style_break': sum(map(style, without))}
    # mean absolute change in adjusted percentile, coach-change seasons vs others (all 12 programs pooled)
    def mean_abs(rows_sel, key):
        vals = []
        for team, rows in doc['teams'].items():
            by = {r['season']: r for r in rows}
            for r in rows:
                if r in rows_sel and (r['season'] - 1) in by:
                    a, b = by[r['season'] - 1]['off_adj_pct'][key], r['off_adj_pct'][key]
                    if a is not None and b is not None:
                        vals.append(abs(b - a))
        return {'n': len(vals), 'mean_abs_change': round(st.mean(vals), 1) if vals else None}
    doc['break_alignment']['mean_abs_pct_change'] = {
        k: {'coach_change': mean_abs(with_change, k), 'other': mean_abs(without, k)}
        for k in ('run_share_gs', 'secs_per_play_gs', 'pass_sr_adj', 'rush_sr_adj', 'ppd_adj')}
    (HERE / 'cfp-identity-timelines.json').write_text(json.dumps(doc, indent=1))
    print(json.dumps(doc['break_alignment'], indent=1))
    for team, rows in doc['teams'].items():
        print('==', team)
        for r in rows:
            o, sp = r['off_adj_pct'], r.get('special_teams', {})
            print(r['season'], r['head_coach'][:16].ljust(16), 'CHG' if r['coach_change'] else '   ',
                  'run', o['run_share_gs'], 'tempo', o['secs_per_play_gs'], 'pass', o['pass_sr_adj'], 'rush', o['rush_sr_adj'],
                  '| D ppd', r['def_pct']['ppd'], 'sack', r['def_pct']['sack_rate'], '| punt/dr', sp.get('punts_per_drive'),
                  '|', ' '.join(r['breaks'])[:90], '| in:', ' '.join(r['in_season'])[:60])


if __name__ == '__main__':
    main()
