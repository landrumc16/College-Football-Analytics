"""What transfers when coaches change schools? Exploratory, descriptive [D] (2026-12-14).

Measures per FBS program-season, adjusted for the confounds the owner named:
  * game state: run share and seconds per play are taken as each team's mean residual from a within-season regression on
    the game's final scoring margin (teams that lead run more and play slower), plus the league mean;
  * opponent strength: rushing success, dropback success and points per drive are adjusted by subtracting the mean of the
    opponents' season defensive allowed rates and adding the league mean;
  * personnel continuity: returning offensive production share (percentPPA, CFBD-derived file already held) for 2017-2025.

Part A (all FBS): year-to-year persistence of each adjusted measure, overall and by tercile of returning production.
  If a measure is mainly carried by the program/staff it should persist regardless of returning production; if it is
  carried by players, persistence should rise with returning production.
Part B (documented moves): the coach's previous-team identity against the new team's season before and first two seasons,
  for adjusted style and efficiency, with the new team's returning production. "Pull" is the share of the percentile gap
  (coach's previous team minus new team's season before) that the new team closed; "excess pull" first subtracts the
  movement ordinary regression to the mean would produce (all-FBS percentile regression at lag 1 and 2), because new
  coaches usually arrive after a poor season and come from a good one.
Descriptive only: no hypothesis is tested, and the move list is small and hand-documented [P/V].
Usage: portability_study.py  (writes portability-study.json)
"""
import gzip
import json
import statistics as st
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SEASONS = range(2016, 2027)
STYLE = ['run_share_gs', 'secs_per_play_gs']
EFF = ['rush_sr_adj', 'pass_sr_adj', 'ppd_adj']

# (coach, role, from_team, last_season_there, to_team, first_season, evidence)
MOVES = [
    ('Mike Leach', 'HC', 'Washington State', 2019, 'Mississippi State', 2020, 'P: multiple January 2020 reports'),
    ('Lane Kiffin', 'HC', 'Florida Atlantic', 2019, 'Ole Miss', 2020, 'P: SI, NBC Sports, Oxford Eagle (Dec. 2019)'),
    ('Josh Heupel', 'HC', 'UCF', 2020, 'Tennessee', 2021, 'P: utsports.com bio via search (2018-20 UCF)'),
    ('Kalen DeBoer', 'HC', 'Fresno State', 2021, 'Washington', 2022, 'P: OPB, UPI (Nov. 2021)'),
    ('Kalen DeBoer', 'HC', 'Washington', 2023, 'Alabama', 2024, 'P: SI and others (after Saban retirement)'),
    ('Jamey Chadwell', 'HC', 'Coastal Carolina', 2022, 'Liberty', 2023, 'P: liberty.edu release (Dec. 2022)'),
    ('Curt Cignetti', 'HC', 'James Madison', 2023, 'Indiana', 2024, 'P: SI, Yahoo'),
    ('Zach Kittley', 'OC', 'Western Kentucky', 2021, 'Texas Tech', 2022, 'P'),
    ('Zach Kittley', 'HC', 'Texas Tech', 2024, 'Florida Atlantic', 2025, 'P: FAU release Dec. 2024'),
    ('Mack Leftwich', 'OC', 'Texas State', 2024, 'Texas Tech', 2025, 'V: Texas Tech game notes'),
    ('Rob Ezell', 'OC', 'South Alabama', 2024, 'Wake Forest', 2025, 'V: Wake Forest game notes'),
]


def load(season):
    return json.load(gzip.open(ROOT / f'research/v8/team-games/{season}.json.gz'))['rows']


def returning(season):
    p = ROOT / f'data/knowledge/acquired/returning-{season}.json'
    if not p.exists():
        return {}
    return {t: v.get('percentPPA') for t, v in json.load(open(p))['data'].items()}


def ols(xs, ys):
    mx, my = st.mean(xs), st.mean(ys)
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
    return my - b * mx, b


def season_table(season):
    by_game = defaultdict(list)
    for r in load(season):
        if r.get('team_fbs') and r.get('opp_fbs') and r.get('has_plays') and r.get('off'):
            by_game[r['game_id']].append(r)
    tg = []  # team-games
    for pair in by_game.values():
        if len(pair) == 2:
            a, b = pair
            for me, them in ((a, b), (b, a)):
                o = me['off']
                if o['rush'] + o['db'] == 0 or not o.get('drives'):
                    continue
                tg.append({'team': me['team'], 'opp': them['team'], 'margin': me['pf'] - me['pa'], 'o': o, 'd': them['off']})
    teams = defaultdict(list)
    for g in tg:
        teams[g['team']].append(g)
    teams = {t: gs for t, gs in teams.items() if len(gs) >= 6}

    def rate(gs, side, num, den):
        n = sum(g[side][num] for g in gs); d = sum(g[side][den] for g in gs)
        return n / d if d else None
    raw = {}
    for t, gs in teams.items():
        raw[t] = {'off': {'rush_sr': rate(gs, 'o', 'rush_succ', 'rush'), 'pass_sr': rate(gs, 'o', 'db_succ', 'db'),
                          'ppd': rate(gs, 'o', 'drive_pts', 'drives')},
                  'def': {'rush_sr': rate(gs, 'd', 'rush_succ', 'rush'), 'pass_sr': rate(gs, 'd', 'db_succ', 'db'),
                          'ppd': rate(gs, 'd', 'drive_pts', 'drives')}}
    league = {m: st.mean(raw[t]['off'][m] for t in raw if raw[t]['off'][m] is not None) for m in ('rush_sr', 'pass_sr', 'ppd')}
    # game-state regressions
    games_rs = [(g['margin'], g['o']['rush'] / (g['o']['rush'] + g['o']['db'])) for gs in teams.values() for g in gs]
    a_rs, b_rs = ols(*zip(*games_rs))
    ok = [g for gs in teams.values() for g in gs if g['o'].get('drive_plays') and 10 <= g['o']['drive_secs'] / g['o']['drive_plays'] <= 45]
    a_sp, b_sp = ols([g['margin'] for g in ok], [g['o']['drive_secs'] / g['o']['drive_plays'] for g in ok])
    mean_rs, mean_sp = st.mean(y for _, y in games_rs), st.mean(g['o']['drive_secs'] / g['o']['drive_plays'] for g in ok)
    out = {}
    for t, gs in teams.items():
        rec = {}
        rec['run_share_gs'] = mean_rs + st.mean(g['o']['rush'] / (g['o']['rush'] + g['o']['db']) - (a_rs + b_rs * g['margin']) for g in gs)
        sp = [g for g in gs if g in ok]
        rec['secs_per_play_gs'] = mean_sp + st.mean(g['o']['drive_secs'] / g['o']['drive_plays'] - (a_sp + b_sp * g['margin']) for g in sp) if sp else None
        for m in ('rush_sr', 'pass_sr', 'ppd'):
            opp_allowed = [raw[g['opp']]['def'][m] for g in gs if g['opp'] in raw and raw[g['opp']]['def'][m] is not None]
            rec[m + '_adj'] = raw[t]['off'][m] - st.mean(opp_allowed) + league[m] if raw[t]['off'][m] is not None and opp_allowed else None
        out[t] = rec
    for m in STYLE + EFF:
        vals = [out[t][m] for t in out if out[t][m] is not None]
        for t in out:
            x = out[t][m]
            out[t][m + '_pct'] = round(100 * sum(v < x for v in vals) / (len(vals) - 1)) if x is not None else None
    return out, {'run_share_per_margin_point': round(b_rs, 5), 'secs_per_play_per_margin_point': round(b_sp, 4)}


def corr(xs, ys):
    mx, my = st.mean(xs), st.mean(ys)
    sx = sum((x - mx) ** 2 for x in xs) ** 0.5; sy = sum((y - my) ** 2 for y in ys) ** 0.5
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / (sx * sy)


def main():
    tables, gs_coef = {}, {}
    for s in SEASONS:
        tables[s], gs_coef[s] = season_table(s)
    # Part A
    pairs = []
    for s in range(2017, 2026):
        ret = returning(s)
        for t, cur in tables[s].items():
            prev = tables[s - 1].get(t)
            if prev and ret.get(t) is not None:
                pairs.append((s, t, prev, cur, ret[t]))
    rets = sorted(p[4] for p in pairs)
    cut1, cut2 = rets[len(rets) // 3], rets[2 * len(rets) // 3]
    part_a = {'pairs': len(pairs), 'returning_tercile_cuts': [round(cut1, 3), round(cut2, 3)], 'persistence_r': {}}
    for m in STYLE + EFF:
        row = {}
        for name, lo, hi in (('all', -1, 9), ('low_returning', -1, cut1), ('mid_returning', cut1, cut2), ('high_returning', cut2, 9)):
            sel = [(p[2][m], p[3][m]) for p in pairs if lo <= p[4] < hi and p[2][m] is not None and p[3][m] is not None]
            row[name] = {'n': len(sel), 'r': round(corr(*zip(*sel)), 3)}
        part_a['persistence_r'][m] = row
    # Baseline: ordinary regression to the mean in percentile space, from all FBS consecutive seasons
    base = {}
    for m in STYLE + EFF:
        for lag in (1, 2):
            xs, ys = [], []
            for s in range(2016 + lag, 2027):
                for t, cur in tables[s].items():
                    prev = tables[s - lag].get(t)
                    if prev and prev[m + '_pct'] is not None and cur[m + '_pct'] is not None:
                        xs.append(prev[m + '_pct']); ys.append(cur[m + '_pct'])
            base[(m, lag)] = ols(xs, ys)
    # Part B
    part_b = []
    for coach, role, frm, fs, to, ts, ev in MOVES:
        prior, before = tables[fs].get(frm), tables[ts - 1].get(to)
        if not prior or not before:
            part_b.append({'coach': coach, 'move': f'{frm} {fs} -> {to} {ts}', 'missing': True})
            continue
        rec = {'coach': coach, 'role': role, 'move': f'{frm} {fs} -> {to} {ts}', 'evidence': ev,
               'new_team_returning_offense_year1': returning(ts).get(to), 'measures': {}}
        for m in STYLE + EFF:
            row = {'coach_prior_pct': prior[m + '_pct'], 'before_pct': before[m + '_pct']}
            for i in (0, 1):
                y = tables.get(ts + i, {}).get(to)
                if y and y[m + '_pct'] is not None:
                    row[f'year{i + 1}_pct'] = y[m + '_pct']
                    gap = row['coach_prior_pct'] - row['before_pct']
                    row[f'year{i + 1}_pull'] = round((y[m + '_pct'] - row['before_pct']) / gap, 2) if abs(gap) >= 15 else None
                    a, b = base[(m, i + 1)]
                    expected = a + b * row['before_pct']
                    row[f'year{i + 1}_expected_pct'] = round(expected)
                    row[f'year{i + 1}_excess_pull'] = round((y[m + '_pct'] - expected) / gap, 2) if abs(gap) >= 15 else None
            rec['measures'][m] = row
        part_b.append(rec)
    summary = {}
    for m in STYLE + EFF:
        for yr in ('year1_pull', 'year2_pull', 'year1_excess_pull', 'year2_excess_pull'):
            v = [r['measures'][m][yr] for r in part_b if 'measures' in r and r['measures'][m].get(yr) is not None]
            summary[f'{m}.{yr}'] = {'n': len(v), 'median': round(st.median(v), 2) if v else None,
                                    'share_toward': round(sum(x > 0 for x in v) / len(v), 2) if v else None}
    doc = {'kind': 'coaching_portability_study', 'evidence': 'D (boxes, returning production); moves P/V as labelled',
           'status': 'exploratory description; no hypothesis tested; small hand-documented move list',
           'game_state_coefficients': gs_coef, 'part_a_all_fbs': part_a, 'part_b_moves': part_b, 'part_b_summary': summary,
           'not_observable': ['formations and personnel groupings', 'play-calling by down and distance', 'recruiting by coach',
                              'player development by coach', 'roster talent (recruiting ratings not held)']}
    (HERE / 'portability-study.json').write_text(json.dumps(doc, indent=1))
    adjusted = {str(s): {t: {k: (round(v, 4) if isinstance(v, float) else v) for k, v in rec.items()} for t, rec in tables[s].items()}
                for s in SEASONS}
    (HERE / 'adjusted-identity.json').write_text(json.dumps(
        {'kind': 'adjusted_identity', 'note': 'game-state-adjusted style and opponent-adjusted offensive efficiency per FBS '
                                              'program-season; percentiles within season', 'seasons': adjusted},
        separators=(',', ':'), sort_keys=True))
    print(json.dumps(part_a, indent=1))
    print(json.dumps(summary, indent=1))
    for r in part_b:
        if 'measures' in r:
            print(r['coach'], r['move'], 'ret', r['new_team_returning_offense_year1'],
                  {m: (v['coach_prior_pct'], v['before_pct'], v.get('year1_pct'), v.get('year2_pct')) for m, v in r['measures'].items()})
        else:
            print(r)


if __name__ == '__main__':
    main()
