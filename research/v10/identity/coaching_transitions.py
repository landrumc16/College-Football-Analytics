"""All-FBS head-coaching transitions, 2016-2026: what changes, when, and how tenures develop (descriptive).

Unlike the eleven hand-picked moves in portability_study.py, this uses EVERY FBS program-season with an unambiguous
dominant head coach from the retained V6 foundation (CFBD coach seasons via SportsDataverse; identities stay in the
private source cache). It therefore includes unsuccessful hires and short tenures. It cannot follow a coach between
schools (no identities), so promotions, lateral moves and level transitions remain [U] here.

Inputs (all already held; no acquisition, no CFBD calls):
  research/v6/foundation.json.gz                  coaching continuity, recruiting, roster retention per team-season
  research/v10/identity/adjusted-identity.json    game-state / opponent adjusted offensive percentiles
  research/v10/identity/identity-evolution.json   defensive percentiles (rates allowed)
  data/knowledge/acquired/returning-<season>.json returning offensive production share

Output: research/v10/identity/coaching-transitions.json
"""
import gzip
import json
import random
import statistics as st
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ALIAS = {'App State': 'Appalachian State', 'Miami': 'Miami (FL)', 'Sam Houston': 'Sam Houston State', 'UL Monroe': 'ULM'}
OFF = ['run_share_gs', 'secs_per_play_gs', 'pass_sr_adj', 'rush_sr_adj', 'ppd_adj']
DEF = ['def_ppd_q', 'def_pass_q', 'def_rush_q', 'def_sack']       # quality percentiles: high = good defense
MEASURES = OFF + DEF
EFFICIENCY = ['pass_sr_adj', 'rush_sr_adj', 'ppd_adj', 'def_ppd_q', 'def_pass_q', 'def_rush_q', 'def_sack']
random.seed(20261214)


def load():
    found = json.load(gzip.open(ROOT / 'research/v6/foundation.json.gz'))['team_seasons']
    adj = json.load(open(HERE / 'adjusted-identity.json'))['seasons']
    evo = json.load(open(HERE / 'identity-evolution.json'))['teams']
    table = {}
    for season, teams in adj.items():
        for team, v in teams.items():
            table.setdefault((ALIAS.get(team, team), int(season)), {}).update({m: v.get(m + '_pct') for m in OFF})
    for team, rows in evo.items():
        for r in rows:
            d = r.get('def_pct') or {}
            if d.get('ppd') is None:
                continue
            row = table.setdefault((ALIAS.get(team, team), r['season']), {})
            row.update(def_ppd_q=100 - d['ppd'], def_pass_q=100 - d['pass_sr'], def_rush_q=100 - d['rush_sr'],
                       def_sack=d['sack_rate'])
    returning = {}
    for season in range(2016, 2026):
        p = ROOT / f'data/knowledge/acquired/returning-{season}.json'
        if p.exists():
            for team, v in json.load(open(p))['data'].items():
                returning[(ALIAS.get(team, team), season)] = v.get('percentPPA')
    seasons = {}
    for r in found:
        c = r.get('coaching') or {}
        seasons[(r['team'], r['season'])] = {
            'unambiguous': c.get('unambiguous_dominant_coach'), 'tenure_year': c.get('consecutive_observed_seasons'),
            'same_as_prior': c.get('same_dominant_coach_as_prior_season'),
            'blue_chip': (r.get('recruiting') or {}).get('blue_chip_share'),
            'retained': (r.get('roster') or {}).get('retained_share_of_prior_roster'),
            'stats': table.get((r['team'], r['season']), {}), 'returning': returning.get((r['team'], r['season']))}
    return seasons


def ci(values, reps=2000):
    if len(values) < 5:
        return None
    boots = sorted(st.mean(random.choices(values, k=len(values))) for _ in range(reps))
    return [round(boots[int(.025 * reps)], 1), round(boots[int(.975 * reps)], 1)]


def summary(values):
    values = [v for v in values if v is not None]
    return {'n': len(values), 'mean': round(st.mean(values), 1) if values else None, 'ci95': ci(values)}


def lag_rho(seasons, measure, k):
    xs, ys = [], []
    for (team, season), s in seasons.items():
        later = seasons.get((team, season + k))
        a, b = s['stats'].get(measure), later and later['stats'].get(measure)
        if a is not None and b is not None:
            xs.append(a); ys.append(b)
    mx, my = st.mean(xs), st.mean(ys)
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    return num / (sum((x - mx) ** 2 for x in xs) * sum((y - my) ** 2 for y in ys)) ** .5


def tenure_starts(seasons):
    """Seasons that begin an unambiguous tenure and follow an observed prior season (the inherited baseline)."""
    return sorted((team, season) for (team, season), s in seasons.items()
                  if s['unambiguous'] and s['tenure_year'] == 1 and (team, season - 1) in seasons)


def tenure_length(seasons, team, start):
    """Seasons the tenure lasted, and whether it is still running at the end of the data (censored)."""
    k = 1
    while True:
        nxt = seasons.get((team, start + k))
        if nxt is None:
            return k, True
        if not (nxt['unambiguous'] and nxt['tenure_year'] == k + 1):
            return k, False
        k += 1


def main():
    seasons = load()
    rho = {m: {k: lag_rho(seasons, m, k) for k in (1, 2, 3, 4)} for m in MEASURES}
    starts = tenure_starts(seasons)

    # 1. Change seasons against continuity seasons, by returning production.
    change_vs = {}
    for m in MEASURES:
        groups = {'change': [], 'continuity': []}
        by_ret = {}
        for (team, season), s in seasons.items():
            prior = seasons.get((team, season - 1))
            if not prior or not s['unambiguous'] or s['stats'].get(m) is None or prior['stats'].get(m) is None:
                continue
            kind = 'change' if s['tenure_year'] == 1 else 'continuity' if s['same_as_prior'] else None
            if not kind:
                continue
            delta = abs(s['stats'][m] - prior['stats'][m])
            groups[kind].append(delta)
            r = s['returning']
            if r is not None:
                band = 'low' if r < .45 else 'high' if r >= .68 else 'mid'
                by_ret.setdefault(f'{kind}_{band}_returning', []).append(delta)
        diff = [round(st.mean(groups['change']) - st.mean(groups['continuity']), 1)]
        change_vs[m] = {'change': summary(groups['change']), 'continuity': summary(groups['continuity']),
                        'difference': diff[0], 'by_returning': {k: summary(v) for k, v in sorted(by_ret.items())}}

    # 2. Tenure trajectories: excess over regression to the mean, by tenure year and by inherited level.
    traj = {m: {} for m in MEASURES}
    for m in MEASURES:
        for team, start in starts:
            prior = seasons[(team, start - 1)]['stats'].get(m)
            if prior is None:
                continue
            level = 'inherited_bottom_third' if prior < 34 else 'inherited_top_third' if prior > 66 else 'inherited_middle'
            for k in (1, 2, 3, 4):
                s = seasons.get((team, start + k - 1))
                if not s or s['tenure_year'] != k or s['stats'].get(m) is None:
                    break
                excess = s['stats'][m] - (50 + rho[m][k] * (prior - 50))
                traj[m].setdefault(f'year{k}', []).append(excess)
                traj[m].setdefault(f'{level}_year{k}', []).append(excess)
    trajectories = {m: {k: summary(v) for k, v in sorted(d.items())} for m, d in traj.items()}

    # 2b. Survivorship-free views. Within-tenure years 3-4 contain only coaches who kept the job, which favours success.
    # Intent-to-treat: the program k seasons after every 2016-2022 change, whoever coaches it by then.
    # Fixed cohort: tenures starting 2016-2022 that lasted 4+ seasons, followed in every year (successful by definition).
    itt, cohort = {m: {} for m in MEASURES}, {m: {} for m in MEASURES}
    for m in MEASURES:
        for team, start in starts:
            if start > 2022:
                continue
            prior = seasons[(team, start - 1)]['stats'].get(m)
            if prior is None:
                continue
            lasted = tenure_length(seasons, team, start)[0] >= 4
            for k in (1, 2, 3, 4):
                s = seasons.get((team, start + k - 1))
                if not s or s['stats'].get(m) is None:
                    continue
                excess = s['stats'][m] - (50 + rho[m][k] * (prior - 50))
                itt[m].setdefault(f'year{k}', []).append(excess)
                if lasted:
                    cohort[m].setdefault(f'year{k}', []).append(excess)
    itt = {m: {k: summary(v) for k, v in sorted(d.items())} for m, d in itt.items()}
    cohort = {m: {k: summary(v) for k, v in sorted(d.items())} for m, d in cohort.items()}

    # 3. Short tenures (ended within three seasons) against longer ones, tenures starting 2016-2022.
    outcomes = {}
    for m in ['ppd_adj', 'pass_sr_adj', 'rush_sr_adj', 'def_ppd_q', 'secs_per_play_gs', 'run_share_gs']:
        groups = {}
        for team, start in starts:
            if start > 2022:
                continue
            length, censored = tenure_length(seasons, team, start)
            if censored and length < 4:
                continue
            kind = 'ended_within_3' if length <= 3 else 'lasted_4_plus'
            prior = seasons[(team, start - 1)]['stats'].get(m)
            for k in (1, 2):
                s = seasons.get((team, start + k - 1))
                if prior is None or not s or s['tenure_year'] != k or s['stats'].get(m) is None:
                    continue
                groups.setdefault(f'{kind}_year{k}', []).append(s['stats'][m] - (50 + rho[m][k] * (prior - 50)))
        outcomes[m] = {k: summary(v) for k, v in sorted(groups.items())}
    lengths = [tenure_length(seasons, t, s) for t, s in starts if s <= 2022]

    # 4. Recruiting and roster: blue-chip share against the inherited class mix; first-year roster retention.
    recruiting = {}
    for k in (1, 2, 3, 4):
        changes, drift = [], []
        for team, start in starts:
            prior, s = seasons[(team, start - 1)], seasons.get((team, start + k - 1))
            if s and s['tenure_year'] == k and prior['blue_chip'] is not None and s['blue_chip'] is not None:
                changes.append(100 * (s['blue_chip'] - prior['blue_chip']))
        for (team, season), s in seasons.items():
            base, later = seasons.get((team, season - 1)), seasons.get((team, season + k - 1))
            if (s['same_as_prior'] and s['tenure_year'] and s['tenure_year'] >= 3 and base and later
                    and later['same_as_prior'] and base['blue_chip'] is not None and later['blue_chip'] is not None):
                drift.append(100 * (later['blue_chip'] - base['blue_chip']))
        recruiting[f'year{k}'] = {'new_staff_pp': summary(changes), 'continuing_staff_pp': summary(drift)}
    retention = {'new_staff_year1': summary([100 * seasons[(t, s)]['retained'] for t, s in starts
                                             if seasons[(t, s)]['retained'] is not None]),
                 'continuing_staff': summary([100 * s['retained'] for s in seasons.values()
                                              if s['same_as_prior'] and s['retained'] is not None])}

    # 5. Does early improvement predict later level? (installation horizon)
    horizon = {}
    for m in ['ppd_adj', 'pass_sr_adj', 'rush_sr_adj', 'def_ppd_q']:
        pairs = []
        for team, start in starts:
            prior = seasons[(team, start - 1)]['stats'].get(m)
            y1, y3 = seasons.get((team, start)), seasons.get((team, start + 2))
            if prior is None or not y3 or y3['tenure_year'] != 3 or y1['stats'].get(m) is None or y3['stats'].get(m) is None:
                continue
            pairs.append((y1['stats'][m] - (50 + rho[m][1] * (prior - 50)), y3['stats'][m] - (50 + rho[m][3] * (prior - 50))))
        if len(pairs) > 10:
            xs, ys = zip(*pairs)
            mx, my = st.mean(xs), st.mean(ys)
            r = sum((x - mx) * (y - my) for x, y in pairs) / (sum((x - mx) ** 2 for x in xs) * sum((y - my) ** 2 for y in ys)) ** .5
            horizon[m] = {'n': len(pairs), 'r_year1_excess_vs_year3_excess': round(r, 2),
                          'year3_excess_when_year1_negative': summary([y for x, y in pairs if x < 0]),
                          'year3_excess_when_year1_positive': summary([y for x, y in pairs if x >= 0])}

    doc = {'kind': 'all_fbs_coaching_transitions',
           'status': 'exploratory description; no hypothesis registered or tested',
           'evidence': 'D: V6 foundation (CFBD coach seasons via SportsDataverse, CC BY 4.0), team-game boxes, returning production',
           'definitions': {
               'tenure_start': 'unambiguous dominant head coach with consecutive_observed_seasons == 1 and an observed prior season',
               'excess': 'percentile minus 50 + rho_k * (inherited percentile - 50), rho_k = all-FBS lag-k correlation',
               'defense': 'quality percentiles: 100 - percentile of rate allowed (points per drive, passing, rushing success); sack rate as is'},
           'counts': {'program_seasons': len(seasons), 'tenure_starts': len(starts),
                      'ambiguous_or_in_season_change_seasons': sum(1 for s in seasons.values() if s['unambiguous'] is False),
                      'tenures_2016_2022': len(lengths),
                      'ended_within_3': sum(1 for n, c in lengths if n <= 3 and not c),
                      'lasted_4_plus': sum(1 for n, c in lengths if n >= 4)},
           'lag_rho': {m: {k: round(v, 3) for k, v in d.items()} for m, d in rho.items()},
           'change_vs_continuity_abs_pct_change': change_vs, 'tenure_trajectories_excess': trajectories,
           'program_after_change_excess_intent_to_treat': itt, 'lasting_tenures_cohort_excess': cohort,
           'short_vs_long_tenures_excess': outcomes, 'recruiting_blue_chip_change': recruiting,
           'roster_retention_pct': retention, 'installation_horizon': horizon,
           'not_observable': ['individual coach identities (private cache) and therefore portability between schools',
                              'promotions, lateral moves and level transitions', 'coordinator changes',
                              'player development by coach', 'formations, concepts, coverages']}
    (HERE / 'coaching-transitions.json').write_text(json.dumps(doc, indent=1) + '\n')
    return doc


if __name__ == '__main__':
    d = main()
    print(json.dumps(d['counts']))
    for m, v in d['change_vs_continuity_abs_pct_change'].items():
        print(f"{m:18} change {v['change']['mean']} {v['change']['ci95']}  continuity {v['continuity']['mean']} {v['continuity']['ci95']}  diff {v['difference']}")
    for label in ('tenure_trajectories_excess', 'program_after_change_excess_intent_to_treat', 'lasting_tenures_cohort_excess'):
        print(label)
        for m, v in d[label].items():
            print('  ', m, {k: (x['mean'], x['ci95'], x['n']) for k, x in v.items() if k.startswith('year')})
    for label in ('short_vs_long_tenures_excess', 'recruiting_blue_chip_change', 'roster_retention_pct', 'installation_horizon'):
        print(label, json.dumps(d[label]))
