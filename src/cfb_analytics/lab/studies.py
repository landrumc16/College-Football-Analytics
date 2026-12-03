"""Registered foundational studies R1-R14 (Version 10, M5). Each function takes its registration (hypothesis, decision
rule, thresholds fixed before running) and returns a complete, reproducible result. Shared protocol:

- Chronology: models are fitted on TRAIN_SEASONS; the confirmatory test uses HOLDOUT_SEASONS, then a fresh replication
  on completed 2026 games where the study's data exist. 2022-2025 were already used as test seasons by the V8 challenger
  and dual-model evaluations, so they are a reused holdout; 2026 replication is reported separately.
- Leakage: game-level features come from the V8 as-of snapshot (games strictly before each week); team-season studies
  predict season t+1 only from season t.
- Uncertainty: 95% intervals by bootstrap resampling whole seasons (clusters) unless stated.
- Multiplicity: studies testing several measures control the false-discovery rate (Benjamini-Hochberg, q = 0.05)
  within the study's family.
- Conclusions follow the registered decision rule; null and inconclusive results are kept as findings.
"""
from __future__ import annotations

import math
from collections import defaultdict

from ..model import win_probability_from_rating_gap
from . import data as D
from . import stats as S

FRESH = 2026


def _fav_probability(row):
    return win_probability_from_rating_gap(row['x']['gap'])


def _rows(seasons, need=()):
    return [r for r in D.features() if r['season'] in seasons and all(r['x'].get(k) is not None for k in need)]


def incremental(base, extra, *, target=lambda r: r['margin'], train=None, holdout=None, fresh=True, ridge=0.0):
    """Fit target ~ base (+ extra) on train seasons; paired squared-error difference (extended minus base) on the
    holdout, clustered by season; and on completed 2026 games. Negative differences favor adding `extra`."""
    feats = list(base) + list(extra)
    train_rows = _rows(train or D.TRAIN_SEASONS, feats)
    b0 = S.ols([[r['x'][f] for f in base] for r in train_rows], [target(r) for r in train_rows], ridge)
    b1 = S.ols([[r['x'][f] for f in feats] for r in train_rows], [target(r) for r in train_rows], ridge)

    def evaluate(rows):
        e0 = [(target(r) - S.predict(b0, [r['x'][f] for f in base])) ** 2 for r in rows]
        e1 = [(target(r) - S.predict(b1, [r['x'][f] for f in feats])) ** 2 for r in rows]
        d = S.paired_difference(e1, e0, clusters=[r['season'] for r in rows])
        d['rmse_base'] = math.sqrt(S.mean(e0)) if e0 else None
        d['rmse_extended'] = math.sqrt(S.mean(e1)) if e1 else None
        return d

    hold = evaluate(_rows(holdout or D.HOLDOUT_SEASONS, feats))
    out = {'train_games': len(train_rows), 'coefficients': {f: round(c, 4) for f, c in zip(feats, b1[1:])},
           'holdout': hold, 'p_value': S.p_from_ci(hold['mean'], hold['ci95'])}
    if fresh:
        rows = _rows([FRESH], feats)
        if len(rows) >= 30:
            e0 = [(target(r) - S.predict(b0, [r['x'][f] for f in base])) ** 2 for r in rows]
            e1 = [(target(r) - S.predict(b1, [r['x'][f] for f in feats])) ** 2 for r in rows]
            diff = S.paired_difference(e1, e0)       # one season: game-level bootstrap
            out['replication_2026'] = diff
    return out


def _rmse_gain(result):
    h = result['holdout']
    return None if h['rmse_base'] is None else h['rmse_base'] - h['rmse_extended']


def _verdict(supported, inconclusive=False):
    return 'supported' if supported else 'inconclusive' if inconclusive else 'not supported'


# ---- R1 momentum ---------------------------------------------------------------------------------------------------
def r1_momentum(reg):
    """Does recent opponent-adjusted form (last four games vs season) predict margins beyond season strength?"""
    res = incremental(['gap'], ['trend:epa_last4'])
    gain = _rmse_gain(res)
    h = res['holdout']
    supported = h['excludes_zero'] and h['mean'] < 0 and gain >= reg['practical']['rmse_points']
    return {'results': res, 'rmse_gain_points': gain,
            'conclusion': _verdict(supported, h['excludes_zero'] and h['mean'] < 0),
            'finding': (f"Adding recent form to season strength changed holdout error by {gain:+.3f} points RMSE "
                        f"(paired squared-error difference {h['mean']:+.2f}, 95% interval {h['ci95'][0]:+.2f} to {h['ci95'][1]:+.2f})."),
            'alternatives': ['Recent form may already be absorbed by the week-by-week rating update.',
                             'Four-game windows are noisy; a real but small effect may be undetectable at this sample size.'],
            'next_research': ['Test form measured on success rate and points per drive instead of EPA.',
                              'Test whether form matters more late in the season (weeks 9+).']}


# ---- R2 adjusted offense/defense measures --------------------------------------------------------------------------
R2_MEASURES = ['efficiency:epa', 'efficiency:sr', 'scoring:ppd', 'explosive:expl', 'rush_pass:rush_sr', 'rush_pass:pass_sr',
               'situational:third', 'situational:rz_td', 'situational:to', 'situational:sack']


def r2_adjusted_measures(reg):
    """Which opponent-adjusted measures add predictive value beyond the rating gap (FDR-controlled family)?"""
    per = {m: incremental(['gap'], [m]) for m in R2_MEASURES}
    pvals = [per[m]['p_value'] for m in R2_MEASURES]
    rejected, adjusted = S.benjamini_hochberg(pvals, reg['fdr_q'])
    rows = []
    for i, m in enumerate(R2_MEASURES):
        h = per[m]['holdout']
        helps = i in rejected and h['mean'] < 0 and _rmse_gain(per[m]) >= reg['practical']['rmse_points']
        rows.append({'measure': m, 'rmse_gain_points': round(_rmse_gain(per[m]), 4), 'diff': h['mean'], 'ci95': h['ci95'],
                     'p_adjusted': adjusted[i], 'adds_value': helps, 'coefficient': per[m]['coefficients'][m],
                     'replication_2026': per[m].get('replication_2026')})
    early = incremental(['gap'], ['efficiency:epa'], train=D.TRAIN_SEASONS, fresh=False)
    early_rows = [r for r in _rows(D.HOLDOUT_SEASONS, ['gap', 'efficiency:epa']) if r['week'] <= 5]
    winners = [r['measure'] for r in rows if r['adds_value']]
    for r in rows:
        rep = r['replication_2026']
        r['replicated_2026'] = bool(rep and rep['excludes_zero'] and rep['mean'] < 0)
    replicated = [r['measure'] for r in rows if r['adds_value'] and r['replicated_2026']]
    return {'measures': rows, 'holdout_games': per[R2_MEASURES[0]]['holdout']['n'], 'early_season_holdout_games': len(early_rows),
            'epa_overall': early['holdout'],
            'conclusion': 'supported' if winners else 'not supported',
            'finding': ('Measures adding value beyond the rating gap after false-discovery control: ' + ', '.join(winners) + '. '
                        'Replicated on completed 2026 games: ' + (', '.join(replicated) or 'none') + '.'
                        if winners else 'No single opponent-adjusted measure adds practically meaningful accuracy beyond '
                        'the rating gap after false-discovery control; the rating already carries most of that information.'),
            'alternatives': ['The rating gap is itself built from margins, which embed offense and defense quality.',
                             'Measures may help in combination (the V8 challenger) while failing individually.'],
            'next_research': ['Measure the combined block (all measures together) with a ridge penalty.']}


# ---- R3 upset characteristics --------------------------------------------------------------------------------------
TIERS = [(0.5, 0.6), (0.6, 0.7), (0.7, 0.8), (0.8, 0.9), (0.9, 1.01)]


def _trait_test(group, feat):
    """Difference in observed-minus-stated upset rate between games where the underdog has the trait and the rest, with
    a season-clustered interval."""
    import random
    by_season = defaultdict(lambda: ([], []))
    for r in group:
        if r['x'][feat] == 0:
            continue
        p_home = _fav_probability(r)
        home_dog = p_home < 0.5
        dog_edge = r['x'][feat] if home_dog else -r['x'][feat]       # feature is home-minus-away
        if feat == 'situational:to':
            dog_edge = -dog_edge                                       # lower turnover differential is better
        upset = 1.0 if (r['margin'] > 0) == home_dog else 0.0
        by_season[r['season']][0 if dog_edge > 0 else 1].append(upset - min(p_home, 1 - p_home))
    a = [d for s in by_season.values() for d in s[0]]
    b = [d for s in by_season.values() for d in s[1]]
    seasons = sorted(by_season)
    rng = random.Random(S.SEED)
    draws = []
    for _ in range(S.RESAMPLES):
        xa, xb = [], []
        for _ in seasons:
            pa, pb = by_season[seasons[rng.randrange(len(seasons))]]
            xa += pa
            xb += pb
        if xa and xb:
            draws.append(S.mean(xa) - S.mean(xb))
    draws.sort()
    return {'seasons': seasons, 'games_with_trait': len(a), 'games_without': len(b),
            'difference_in_excess_upset_rate': S.mean(a) - S.mean(b) if a and b else None,
            'ci95': [draws[int(.025 * len(draws))], draws[int(.975 * len(draws)) - 1]]}


def r3_upsets(reg):
    """Are upsets as frequent as the probabilities imply, and do underdog volatility, explosiveness or turnover
    creation mark more likely upsets within a tier?"""
    rows = _rows(D.HISTORICAL_SEASONS, ['gap'])
    tiers = []
    for lo, hi in TIERS:
        group = [r for r in rows if lo <= max(_fav_probability(r), 1 - _fav_probability(r)) < hi]
        upsets = [1.0 if (r['margin'] > 0) != (_fav_probability(r) >= 0.5) else 0.0 for r in group]
        expected = [1 - max(_fav_probability(r), 1 - _fav_probability(r)) for r in group]
        gap = [u - e for u, e in zip(upsets, expected)]
        tiers.append({'favorite_probability': f'{lo:.0%}-{min(hi, 1):.0%}', 'games': len(group),
                      'upset_rate': S.mean(upsets), 'expected_rate': S.mean(expected),
                      'observed_minus_expected': S.mean(gap), 'ci95': S.bootstrap(gap, clusters=[r['season'] for r in group])})
    traits = {'volatility:epa_sd': 'underdog more volatile', 'explosive:expl': 'underdog more explosive',
              'situational:to': 'underdog forces more turnovers'}
    def trait_tests(seasons):
        tests, pvals = [], []
        for feat, label in traits.items():
            t = _trait_test(_rows(seasons, ['gap', feat]), feat)
            pvals.append(S.p_from_ci(t['difference_in_excess_upset_rate'], t['ci95']))
            tests.append({'trait': label, **t})
        rejected, adjusted = S.benjamini_hochberg(pvals, reg['fdr_q'])
        for i, t in enumerate(tests):
            t['p_adjusted'] = adjusted[i]
            t['marks_upsets'] = i in rejected and abs(t['difference_in_excess_upset_rate']) >= reg['practical']['rate']
        return tests
    # Confirmatory verdict: reused holdout only. Pooled 2016-2025 is reported separately as descriptive context.
    tests = trait_tests(D.HOLDOUT_SEASONS)
    pooled = trait_tests(D.TRAIN_SEASONS + D.HOLDOUT_SEASONS)
    calibrated = all(t['ci95'] and t['ci95'][0] <= 0 <= t['ci95'][1] for t in tiers if t['games'] >= 100)
    marked = [t['trait'] for t in tests if t['marks_upsets']]
    return {'tiers': tiers, 'traits': tests, 'traits_pooled_2016_2025_descriptive': pooled,
            'conclusion': 'supported' if marked else 'not supported',
            'finding': (('Upset frequency matched the stated probabilities in every tier with 100+ games. ' if calibrated else
                         'Upsets were more or less frequent than stated in: ' + ', '.join(
                             f"{t['favorite_probability']} favorites ({t['upset_rate']:.1%} observed vs {t['expected_rate']:.1%} stated)"
                             for t in tiers if t['games'] >= 100 and t['ci95'] and not t['ci95'][0] <= 0 <= t['ci95'][1]) + '. ') + (f"Traits marking excess upsets on the reused 2022-2025 holdout: {', '.join(marked)} (pooled 2016-2025 shown as descriptive)." if marked else
                        'No underdog trait tested marks practically more upsets after false-discovery control.')),
            'alternatives': ['Ratings already reflect much of a team’s volatility through its results.',
                             'Upsets are rare within high tiers, limiting power.'],
            'next_research': ['Examine upsets by kickoff context (rivalry, travel) once a verified context source exists.']}


# ---- R4 championship-caliber profiles ------------------------------------------------------------------------------
def _midseason_units(season, cutoff_week=9):
    from .. import v8_stats as st
    rows = D.team_games(season)
    dates = sorted(r['date'] for r in rows if r['week'] == cutoff_week and r['season_type'] == 'regular' and r['date'])
    if not dates:
        return {}
    units = st.pair_units(st.before(rows, dates[0]))
    fit = st.adjust(units, 'epa', iterations=80)
    if not fit:
        return {}
    fbs = {r['team'] for r in rows if r['team_fbs']}
    off = sorted((t for t in fit['off'] if t in fbs), key=lambda t: -fit['off'][t])
    de = sorted((t for t in fit['def'] if t in fbs), key=lambda t: fit['def'][t])
    return {t: (off.index(t) + 1, de.index(t) + 1) for t in off if t in de}


def r4_championship_profiles(reg):
    """Did teams finishing in the final AP top 4 share a mid-season (before week 9) offense/defense profile, and does
    that profile identify them better than a top-10 rank in the same mid-season adjustment?"""
    k = reg['profile_rank']
    rows = []
    for season in [s for s in D.HISTORICAL_SEASONS if s not in D.ATYPICAL]:
        units = _midseason_units(season)
        final = dict((D.weekly_ap(season) or [(None, {})])[-1][1])
        for team, (o, d) in units.items():
            rows.append({'season': season, 'team': team, 'off_rank': o, 'def_rank': d,
                         'profile': o <= k and d <= k, 'top4': final.get(team, 99) <= 4})
    finalists = [r for r in rows if r['top4']]
    share = S.mean(1.0 if r['profile'] else 0.0 for r in finalists)
    share_ci = S.bootstrap([1.0 if r['profile'] else 0.0 for r in finalists], clusters=[r['season'] for r in finalists])
    flagged = [r for r in rows if r['profile']]
    precision = S.mean(1.0 if r['top4'] else 0.0 for r in flagged) if flagged else None
    base_rate = S.mean(1.0 if r['top4'] else 0.0 for r in rows)
    holdout_flagged = [r for r in flagged if r['season'] in D.HOLDOUT_SEASONS]
    holdout_precision = S.mean(1.0 if r['top4'] else 0.0 for r in holdout_flagged) if holdout_flagged else None
    supported = share is not None and share >= reg['practical']['share'] and share_ci and share_ci[0] >= reg['practical']['share_lower']
    return {'profile_rule': f'offense and defense both top {k} in opponent-adjusted EPA before week 9',
            'team_seasons': len(rows), 'final_top4_team_seasons': len(finalists),
            'share_of_finalists_with_profile': share, 'share_ci95': share_ci,
            'profile_teams_per_season': len(flagged) / max(1, len({r['season'] for r in rows})),
            'precision': precision, 'holdout_precision': holdout_precision, 'base_rate': base_rate,
            'conclusion': _verdict(supported, share is not None and share >= reg['practical']['share']),
            'finding': (f"{share:.0%} of final top-4 teams (95% interval {share_ci[0]:.0%} to {share_ci[1]:.0%}) had both "
                        f"units in the top {k} by week 8; about {len(flagged) / max(1, len({r['season'] for r in rows})):.1f} "
                        f"teams per season fit the profile and {precision:.0%} of them finished top 4."),
            'alternatives': ['Final AP top 4 is a proxy for the playoff field and champion, not identical to it.',
                             'Strong programs both build balanced rosters and earn favorable poll treatment.'],
            'next_research': ['Repeat with the CFP field once the ranking archive (V10-6.2) is complete.']}


# ---- R5 turnover and close-game sustainability ---------------------------------------------------------------------
def _season_halves(season, split_week=7):
    games = [g for g in D.games(season) if g['season_type'] == 'regular']
    tos = defaultdict(lambda: {'first': [], 'second': []})
    for r in D.team_games(season):
        if r['season_type'] != 'regular' or not r['team_fbs'] or not r.get('off'):
            continue
        tos[r['team']]['first' if r['week'] <= split_week else 'second'].append(r)
    opp = {}
    for r in D.team_games(season):
        opp[(r['game_id'], r['team'])] = r
    out = {}
    for team, parts in tos.items():
        row = {}
        for half, rs in parts.items():
            to_margin, close, margin = [], [], []
            for r in rs:
                o = opp.get((r['game_id'], r['opp']))
                if o and o.get('off') and 'turnovers' in r['off'] and 'turnovers' in o['off']:
                    to_margin.append(o['off']['turnovers'] - r['off']['turnovers'])
                diff = r['pf'] - r['pa']
                margin.append(diff)
                if abs(diff) <= 8 and diff != 0:
                    close.append(1.0 if diff > 0 else 0.0)
            row[half] = {'to': S.mean(to_margin), 'close': S.mean(close) if len(close) >= 2 else None, 'margin': S.mean(margin)}
        out[team] = row
    return out


def r5_sustainability(reg):
    """Do turnover margin and one-score win rate persist from the first half of a season to the second, compared with
    point margin (a persistent benchmark)?"""
    pairs = {'turnover margin': [], 'one-score win rate': [], 'point margin (benchmark)': []}
    for season in [s for s in D.HISTORICAL_SEASONS if s not in D.ATYPICAL]:
        for team, row in _season_halves(season).items():
            f, s = row.get('first'), row.get('second')
            if not f or not s:
                continue
            for key, field in (('turnover margin', 'to'), ('one-score win rate', 'close'), ('point margin (benchmark)', 'margin')):
                if f[field] is not None and s[field] is not None:
                    pairs[key].append((season, f[field], s[field]))
    results = {}
    for key, ps in pairs.items():
        r = S.corr([p[1] for p in ps], [p[2] for p in ps])
        # Season-clustered interval for the correlation.
        by = defaultdict(list)
        for p in ps:
            by[p[0]].append(p)
        seasons = sorted(by)
        import random
        rng = random.Random(S.SEED)
        draws = []
        for _ in range(S.RESAMPLES):
            sample = []
            for _ in seasons:
                sample += by[seasons[rng.randrange(len(seasons))]]
            c = S.corr([p[1] for p in sample], [p[2] for p in sample])
            if c is not None:
                draws.append(c)
        draws.sort()
        results[key] = {'team_seasons': len(ps), 'first_to_second_half_correlation': r,
                        'ci95': [draws[int(.025 * len(draws))], draws[int(.975 * len(draws)) - 1]]}
    weak = reg['practical']['persistent_correlation']
    to_r, close_r = results['turnover margin']['first_to_second_half_correlation'], results['one-score win rate']['first_to_second_half_correlation']
    supported = results['turnover margin']['ci95'][1] < weak and results['one-score win rate']['ci95'][1] < weak
    return {'persistence': results, 'split': 'weeks 1-7 vs weeks 8+ of the regular season',
            'conclusion': _verdict(supported),
            'finding': (f"First-half turnover margin correlates {to_r:.2f} with second-half turnover margin and one-score "
                        f"win rate {close_r:.2f}, against {results['point margin (benchmark)']['first_to_second_half_correlation']:.2f} "
                        f"for point margin: both largely regress, so records built on them are fragile."),
            'alternatives': ['Second-half schedules differ (conference play), which lowers every correlation.',
                             'Turnover forcing has a small real component (pressure, ball skills) inside the noise.'],
            'next_research': ['Separate fumble recoveries from interceptions once play-level turnover types are retained.']}


# ---- R6 matchup compatibility --------------------------------------------------------------------------------------
R6_INTERACTIONS = ['vulnerability_interactions:pass_expl', 'vulnerability_interactions:pass_sr',
                   'vulnerability_interactions:rush_sr', 'vulnerability_interactions:sack']


def r6_matchups(reg):
    """Do unit-versus-unit mismatches explain margins beyond the rating gap and the units' own quality?"""
    per = {m: incremental(['gap', 'efficiency:epa'], [m], fresh=False) for m in R6_INTERACTIONS}
    pvals = [per[m]['p_value'] for m in R6_INTERACTIONS]
    rejected, adjusted = S.benjamini_hochberg(pvals, reg['fdr_q'])
    rows = []
    for i, m in enumerate(R6_INTERACTIONS):
        gain = _rmse_gain(per[m])
        rows.append({'interaction': m.split(':')[1], 'rmse_gain_points': round(gain, 4), 'diff': per[m]['holdout']['mean'],
                     'ci95': per[m]['holdout']['ci95'], 'p_adjusted': adjusted[i],
                     'explains_margin': i in rejected and per[m]['holdout']['mean'] < 0 and gain >= reg['practical']['rmse_points']})
    found = [r['interaction'] for r in rows if r['explains_margin']]
    return {'interactions': rows, 'conclusion': 'supported' if found else 'not supported',
            'finding': ('Mismatches that explain margins beyond ratings: ' + ', '.join(found) + '.' if found else
                        'No unit-versus-unit mismatch explains margins beyond the rating gap and overall efficiency after '
                        'false-discovery control. Matchup edges are context, not an extra prediction.'),
            'alternatives': ['Mismatch measures are noisy products of two noisy unit estimates.'],
            'next_research': ['Test mismatches only between extreme units (top and bottom 15%), where effects should be largest.']}


# ---- team-season helpers (R7, R8, R11) ------------------------------------------------------------------------------
def _team_seasons():
    recs = D.records()
    out = {}
    for season, teams in recs.items():
        for team, t in teams.items():
            g = t['wins'] + t['losses'] + t.get('ties', 0)
            if not g:
                continue
            pf, pa = t['points_for'], t['points_against']
            pyth = pf ** 2.37 / (pf ** 2.37 + pa ** 2.37) if pf + pa else None
            out[(season, team)] = {'season': season, 'team': team, 'win_pct': t['wins'] / g, 'games': g,
                                   'pyth': pyth, 'margin_pg': (pf - pa) / g}
    return out


def _next_season_pairs():
    ts = _team_seasons()
    return [(ts[(s, t)], ts[(s + 1, t)]) for (s, t) in ts if (s + 1, t) in ts and s not in D.ATYPICAL and s + 1 not in D.ATYPICAL]


def r7_emerging(reg):
    """Does a season whose scoring margin outran its record (Pythagorean expectation above win rate) precede a rise in
    win rate the next season, beyond simple regression to the mean?"""
    pairs = _next_season_pairs()
    train = [p for p in pairs if p[0]['season'] in D.TRAIN_SEASONS]
    test = [p for p in pairs if p[0]['season'] in D.HOLDOUT_SEASONS and p[1]['season'] <= 2025]
    y = lambda p: p[1]['win_pct'] - p[0]['win_pct']
    base = S.ols([[p[0]['win_pct']] for p in train], [y(p) for p in train])
    ext = S.ols([[p[0]['win_pct'], p[0]['pyth'] - p[0]['win_pct']] for p in train], [y(p) for p in train])
    e0 = [(y(p) - S.predict(base, [p[0]['win_pct']])) ** 2 for p in test]
    e1 = [(y(p) - S.predict(ext, [p[0]['win_pct'], p[0]['pyth'] - p[0]['win_pct']])) ** 2 for p in test]
    d = S.paired_difference(e1, e0, clusters=[p[0]['season'] for p in test])
    rise = [p for p in test if p[0]['pyth'] - p[0]['win_pct'] >= reg['practical']['underperformance']]
    rise_change = S.mean(y(p) for p in rise) if rise else None
    supported = d['excludes_zero'] and d['mean'] < 0 and ext[2] > 0
    return {'train_pairs': len(train), 'holdout_pairs': len(test), 'coefficients': {'win_pct': ext[1], 'pythagorean_gap': ext[2]},
            'holdout': d, 'underperformers': {'threshold': reg['practical']['underperformance'], 'teams': len(rise),
                                               'mean_next_season_change': rise_change},
            'conclusion': _verdict(supported),
            'finding': (f"Each 0.10 by which scoring margin outran the record added {ext[2] * 0.1:+.3f} to next season's win-rate "
                        f"change; holdout squared-error difference {d['mean']:+.4f} (95% interval {d['ci95'][0]:+.4f} to {d['ci95'][1]:+.4f}). "
                        f"Teams whose margin outran their record by {reg['practical']['underperformance']:.2f}+ changed by "
                        f"{rise_change:+.3f} win rate on average the next season." if rise_change is not None else ''),
            'alternatives': ['Roster turnover, coaching changes and schedules move win rates independently of luck.'],
            'next_research': ['Add returning production and coaching continuity once personnel data are acquired (M7).']}


def r8_regression(reg):
    """How strongly do win rates regress toward the mean the next season, and do extreme seasons decline?"""
    pairs = _next_season_pairs()
    slope = S.ols([[p[0]['win_pct']] for p in pairs], [p[1]['win_pct'] for p in pairs])[1]
    import random
    rng = random.Random(S.SEED)
    by = defaultdict(list)
    for p in pairs:
        by[p[0]['season']].append(p)
    seasons = sorted(by)
    draws = []
    for _ in range(S.RESAMPLES):
        sample = []
        for _ in seasons:
            sample += by[seasons[rng.randrange(len(seasons))]]
        draws.append(S.ols([[p[0]['win_pct']] for p in sample], [p[1]['win_pct'] for p in sample])[1])
    draws.sort()
    ci = [draws[int(.025 * len(draws))], draws[int(.975 * len(draws)) - 1]]
    extreme = [p for p in pairs if p[0]['win_pct'] >= reg['practical']['extreme_win_pct']]
    change = [p[1]['win_pct'] - p[0]['win_pct'] for p in extreme]
    lucky = [p for p in extreme if p[0]['win_pct'] - p[0]['pyth'] >= 0.05]
    solid = [p for p in extreme if p[0]['win_pct'] - p[0]['pyth'] < 0.05]
    supported = ci[1] < reg['practical']['max_persistence_slope']
    return {'pairs': len(pairs), 'persistence_slope': slope, 'ci95': ci,
            'extreme_seasons': {'threshold': reg['practical']['extreme_win_pct'], 'teams': len(extreme),
                                'mean_change': S.mean(change), 'ci95': S.bootstrap(change, clusters=[p[0]['season'] for p in extreme])},
            'extreme_with_record_above_points': {'teams': len(lucky), 'mean_change': S.mean(p[1]['win_pct'] - p[0]['win_pct'] for p in lucky) if lucky else None},
            'extreme_with_record_matching_points': {'teams': len(solid), 'mean_change': S.mean(p[1]['win_pct'] - p[0]['win_pct'] for p in solid) if solid else None},
            'conclusion': _verdict(supported),
            'finding': (f"Next-season win rate keeps {slope:.0%} of a team's distance from average (95% interval {ci[0]:.0%} to "
                        f"{ci[1]:.0%}). Teams winning {reg['practical']['extreme_win_pct']:.0%}+ fell by {-S.mean(change):.3f} win rate on "
                        f"average; those whose record outran their points fell further."),
            'alternatives': ['Strong programs recruit and retain talent, which sustains part of their level (the slope is not zero).'],
            'next_research': ['Model the decline with returning production once acquired (M7).']}


R9_FROZEN = D.ROOT / 'research' / 'v10' / 'frozen' / 'r9-authentic.json'


def freeze_r9():
    """Write the authentic-forecast summary R9 uses, with the hashes of the inputs it was computed from."""
    import hashlib
    import json
    from .. import model_accountability as ma
    b = ma.build(D.ROOT)['incumbent_baseline']
    inputs = ['data/season-2026-report.json', 'data/cfbd-2026-games.json', 'data/pregame-2026-history.json']
    doc = {'frozen_for': 'R9', 'games': b['games'], 'calibration_slope': b['calibration_slope'], 'brier': b['brier'],
           'input_sha256': {p: hashlib.sha256((D.ROOT / p).read_bytes()).hexdigest() for p in inputs}}
    R9_FROZEN.parent.mkdir(parents=True, exist_ok=True)
    R9_FROZEN.write_text(json.dumps(doc, indent=1) + '\n')
    return doc


# ---- R9 calibration ------------------------------------------------------------------------------------------------
def r9_calibration(reg):
    """Is the incumbent method over- or under-confident? Authentic 2026 forecasts plus the labelled retrospective
    replay 2016-2025."""
    from .. import model_accountability as ma
    rows = _rows(D.HISTORICAL_SEASONS, ['gap'])
    replay = [{'p': _fav_probability(r), 'won': r['margin'] > 0} for r in rows if r['margin'] != 0]
    a, b = ma.logistic_fit(replay)
    import random
    rng = random.Random(S.SEED)
    by = defaultdict(list)
    for r, x in zip([r for r in rows if r['margin'] != 0], replay):
        by[r['season']].append(x)
    seasons = sorted(by)
    draws = []
    for _ in range(400):
        sample = []
        for _ in seasons:
            sample += by[seasons[rng.randrange(len(seasons))]]
        slope = ma.logistic_fit(sample)[1]
        if slope is not None:
            draws.append(slope)
    draws.sort()
    ci = [draws[int(.025 * len(draws))], draws[int(.975 * len(draws)) - 1]]
    import json
    # Frozen at registration (freeze_r9): live monitoring of new forecasts stays in v10-model-accountability.json, so
    # ordinary results never change this registered result. Re-freezing is an explicit re-registration.
    authentic = json.loads(D._read(R9_FROZEN))
    lo, hi = reg['practical']['band']
    supported = not (lo <= b <= hi) and not (ci[0] <= 1 <= ci[1])
    return {'retrospective_replay': {'label': 'retrospective replay, not archived forecasts', 'games': len(replay),
                                     'calibration_slope': b, 'ci95': ci, 'intercept': a},
            'authentic_2026': {'games': authentic['games'], 'calibration_slope': authentic['calibration_slope'],
                               'brier': authentic['brier']},
            'conclusion': _verdict(supported),
            'finding': (f"Retrospective slope {b:.2f} (95% interval {ci[0]:.2f} to {ci[1]:.2f}) over {len(replay)} games; authentic "
                        f"2026 slope {authentic['calibration_slope']:.2f} over {authentic['games']} games. "
                        + ('Both sit inside the 0.8-1.2 review band: no recalibration is indicated.'
                           if lo <= b <= hi and lo <= (authentic['calibration_slope'] or 0) <= hi else 'Review indicated.')),
            'alternatives': ['The replay omits talent and coaching inputs the 2026 engine uses, so it is not identical.'],
            'next_research': ['Track calibration by week in 2027 with authentic forecasts from the first week.']}


# ---- R10 home-field advantage --------------------------------------------------------------------------------------
def r10_home_field(reg):
    """Has home-field advantage changed by season or conference tier, and does the single 3-point constant fit?"""
    neutral = {}
    for season in D.HISTORICAL_SEASONS:
        for g in D.games(season):
            neutral[g['game_id']] = g['neutral']
    rows = [r for r in _rows(D.HISTORICAL_SEASONS, ['gap']) if neutral.get(r['game_id']) is False]
    # gap includes the +3 home constant; the residual margin - gap estimates (true home edge - 3).
    est = lambda rs: S.mean(r['margin'] - r['x']['gap'] for r in rs) + 3.0
    by_season = []
    for season in D.HISTORICAL_SEASONS:
        rs = [r for r in rows if r['season'] == season]
        res = [r['margin'] - r['x']['gap'] + 3.0 for r in rs]
        by_season.append({'season': season, 'games': len(rs), 'home_edge_points': S.mean(res), 'ci95': S.bootstrap(res)})
    tiers = {}
    for label, cond in (('power home', lambda r: r['home_power']), ('group home', lambda r: not r['home_power'])):
        rs = [r for r in rows if cond(r)]
        res = [r['margin'] - r['x']['gap'] + 3.0 for r in rs]
        tiers[label] = {'games': len(rs), 'home_edge_points': S.mean(res), 'ci95': S.bootstrap(res, clusters=[r['season'] for r in rs])}
    overall = [r['margin'] - r['x']['gap'] + 3.0 for r in rows]
    ci = S.bootstrap(overall, clusters=[r['season'] for r in rows])
    tol = reg['practical']['points']
    differs = ci[1] < 3.0 - tol or ci[0] > 3.0 + tol
    return {'games': len(rows), 'home_edge_points': est(rows), 'ci95': ci, 'by_season': by_season, 'by_tier': tiers,
            'conclusion': _verdict(differs),
            'finding': (f"Estimated home edge {est(rows):.2f} points (95% interval {ci[0]:.2f} to {ci[1]:.2f}) against the model's "
                        f"3.0; " + ('a practically different constant is indicated.' if differs else
                        f'no practically meaningful departure (tolerance {tol} points).')),
            'alternatives': ['Ratings fitted with a 3-point constant partly absorb any mis-specification.'],
            'next_research': ['Add travel distance once verified venue coordinates are retained.']}


# ---- R11 preseason expectation vs outcome --------------------------------------------------------------------------
def r11_preseason(reg):
    """How informative is the preseason AP poll about final outcomes, beyond the previous season's final rank?"""
    ts = _team_seasons()
    rows = []
    for season in [s for s in D.HISTORICAL_SEASONS if s not in D.ATYPICAL and s - 1 >= 2016]:
        polls = D.weekly_ap(season)
        prev = D.weekly_ap(season - 1)
        if not polls or not prev:
            continue
        pre, final, last = polls[0][1], polls[-1][1], prev[-1][1]
        for team, rank in pre.items():
            if (season, team) in ts:
                rows.append({'season': season, 'team': team, 'pre': rank, 'final': final.get(team, 30),
                             'prev_final': last.get(team, 30), 'win_pct': ts[(season, team)]['win_pct']})
    corr_pre = S.corr([-r['pre'] for r in rows], [r['win_pct'] for r in rows])
    corr_prev = S.corr([-r['prev_final'] for r in rows], [r['win_pct'] for r in rows])
    train = [r for r in rows if r['season'] in D.TRAIN_SEASONS]
    test = [r for r in rows if r['season'] in D.HOLDOUT_SEASONS]
    b0 = S.ols([[r['prev_final']] for r in train], [r['win_pct'] for r in train])
    b1 = S.ols([[r['prev_final'], r['pre']] for r in train], [r['win_pct'] for r in train])
    e0 = [(r['win_pct'] - S.predict(b0, [r['prev_final']])) ** 2 for r in test]
    e1 = [(r['win_pct'] - S.predict(b1, [r['prev_final'], r['pre']])) ** 2 for r in test]
    d = S.paired_difference(e1, e0, clusters=[r['season'] for r in test])
    top10 = [r for r in rows if r['pre'] <= 10]
    stay = S.mean(1.0 if r['final'] <= 10 else 0.0 for r in top10)
    supported = d['excludes_zero'] and d['mean'] < 0
    return {'preseason_ranked_team_seasons': len(rows), 'correlation_preseason_rank_win_pct': corr_pre,
            'correlation_previous_final_rank_win_pct': corr_prev, 'holdout': d, 'preseason_top10_finishing_top10': stay,
            'conclusion': _verdict(supported),
            'finding': (f"Among preseason-ranked teams, preseason rank correlates {corr_pre:.2f} with final win rate "
                        f"(previous final rank: {corr_prev:.2f}); {stay:.0%} of preseason top-10 teams finished top 10. "
                        + ('The preseason poll adds information beyond last season’s finish.' if supported else
                           'The preseason poll does not add detectable information beyond last season’s finish in the holdout.')),
            'alternatives': ['Voters already use last season’s finish, so the two measures overlap heavily.',
                             'Unranked teams (rank 26+ coded as 30) compress the scale.'],
            'next_research': ['Compare with Hype Index expectations (V4) on the same team-seasons.']}


# ---- R12 poll movement ---------------------------------------------------------------------------------------------
def r12_poll_movement(reg):
    """How does AP rank move after wins and losses, by rank tier and opponent ranking (weekly polls 2016-2025)?"""
    moves = defaultdict(list)
    for season in [s for s in D.HISTORICAL_SEASONS if s not in D.ATYPICAL]:
        polls = D.weekly_ap(season)
        played = defaultdict(list)
        for g in D.games(season):
            if g['season_type'] == 'regular':
                played[g['week']].append(g)
        for i in range(len(polls) - 1):
            before, after = polls[i][1], polls[i + 1][1]
            week = i + 1                     # games between release i and i+1 (preseason precedes week 1)
            for g in played.get(week, []):
                for team, opp, pts, opts in ((g['home'], g['away'], g['home_score'], g['away_score']),
                                             (g['away'], g['home'], g['away_score'], g['home_score'])):
                    if team not in before or pts == opts:
                        continue
                    r0 = before[team]
                    r1 = after.get(team, 26)
                    tier = 'top 5' if r0 <= 5 else '6-15' if r0 <= 15 else '16-25'
                    outcome = 'win' if pts > opts else 'loss'
                    opponent = 'ranked opponent' if opp in before else 'unranked opponent'
                    moves[(tier, outcome, opponent)].append((season, r0 - r1))
    table = []
    for key in sorted(moves):
        vals = moves[key]
        table.append({'rank_tier': key[0], 'result': key[1], 'opponent': key[2], 'cases': len(vals),
                      'mean_places_gained': S.mean(v for _, v in vals),
                      'ci95': S.bootstrap([v for _, v in vals], clusters=[s for s, _ in vals])})
    loss_un = [t for t in table if t['result'] == 'loss' and t['opponent'] == 'unranked opponent']
    loss_rk = [t for t in table if t['result'] == 'loss' and t['opponent'] == 'ranked opponent']
    return {'table': table, 'week_alignment': 'games of week N fall between consecutive weekly releases (approximation; '
            'bye weeks and midweek games are attributed to the release that follows them)',
            'data_status': 'College Poll Archive weekly pages: research-only, not independently verified',
            'conclusion': 'descriptive',
            'finding': ('Losses to unranked opponents cost '
                        + ', '.join(f"{-t['mean_places_gained']:.1f} places ({t['rank_tier']})" for t in loss_un)
                        + '; losses to ranked opponents cost '
                        + ', '.join(f"{-t['mean_places_gained']:.1f} ({t['rank_tier']})" for t in loss_rk) + '.'),
            'alternatives': ['Movement also depends on results elsewhere; this table does not condition on them.'],
            'next_research': ['Model committee (CFP) movement once the official release archive is complete (V10-6.2).']}


# ---- R13 model vs closing line ------------------------------------------------------------------------------------
def r13_market(reg):
    """Where does the closing market add information the model lacks? Re-reports the retained V7 validation of
    authentic 2026 forecasts against closing spreads (no new test of that archive)."""
    import json
    v = json.loads(D._read(R13_FROZEN))
    a = v['model_vs_market']['all_authentic']
    diff = a['paired_differences_model_minus_market']
    dis = a['disagreement_information']['signed_residual_toward_model']
    cover = v['national_market_checks']['favorite_cover']
    return {'source': 'research/v7/historical-validation.json (V7 M6, authentic 2026 forecasts vs closing spreads)',
            'games': a['games'], 'brier': {'model': a['model']['brier'], 'market': a['market_spread_implied']['brier'],
                                          'average': a['model_market_average']['brier']},
            'model_minus_market_brier': diff['brier'], 'margin_mae_points': a['margin_mae_points'],
            'disagreement_information': dis, 'national_favorite_cover_rate': cover,
            'limitations_from_source': v['limitations'],
            'conclusion': 'descriptive',
            'finding': (f"On {a['games']} authentic forecasts the closing market was more accurate (Brier {a['market_spread_implied']['brier']:.3f} "
                        f"vs model {a['model']['brier']:.3f}; paired difference {diff['brier']['mean']:+.4f}, 95% interval "
                        f"{diff['brier']['ci95'][0]:+.4f} to {diff['brier']['ci95'][1]:+.4f}). Where the model disagreed, outcomes did not "
                        f"move toward it beyond chance (interval {dis['ci95'][0]:+.3f} to {dis['ci95'][1]:+.3f}). Nationally, favorites "
                        f"covered {cover['rate']:.1%} of {cover['n']} spreads, consistent with an efficient market."),
            'alternatives': ['Closing lines incorporate injury, weather and personnel news the model does not use, and are set later.'],
            'next_research': ['Re-run on the full 2026 season once closing lines through the bowls are archived.']}


R13_FROZEN = D.ROOT / 'research' / 'v10' / 'frozen' / 'r13-market.json'


def freeze_r13():
    """Freeze the V7 validation sections R13 reports. The source file is rewritten by every data refresh, so R13 reads
    this snapshot (with the source hash) to stay reproducible; re-freezing is a deliberate, reviewed step."""
    import hashlib
    import json
    src = D.ROOT / 'research' / 'v7' / 'historical-validation.json'
    raw = src.read_bytes()
    v = json.loads(raw)
    doc = {'frozen_for': 'R13', 'source': str(src.relative_to(D.ROOT)), 'source_sha256': hashlib.sha256(raw).hexdigest(),
           'model_vs_market': {'all_authentic': v['model_vs_market']['all_authentic']},
           'national_market_checks': {'favorite_cover': v['national_market_checks']['favorite_cover']},
           'limitations': v['limitations']}
    R13_FROZEN.parent.mkdir(parents=True, exist_ok=True)
    R13_FROZEN.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + '\n')
    return doc


# ---- R14 personnel effects -----------------------------------------------------------------------------------------
def r14_personnel(reg):
    """First-season head coach and verified starting-QB change effects (requires personnel data, M7)."""
    from .. import personnel
    from . import data as D_
    D_._read(personnel.FOUNDATION)
    coverage = personnel.coverage()
    if not coverage.get('head_coach_seasons'):
        return {'conclusion': 'awaiting data', 'coverage': coverage,
                'finding': 'Not run: verified coaching and quarterback data are not yet retained. Historical acquisition is '
                           'scheduled after Selection Sunday within the approved budget.',
                'alternatives': [], 'next_research': ['Run once personnel acquisition completes.']}
    return personnel.coach_change_study(reg)


# ---- R15 combined opponent-adjusted measures: frozen confirmatory registration, prospective 2027 ------------------
R15_FROZEN = D.ROOT / 'research' / 'v10' / 'frozen' / 'r15-combined-measures.json'


def _r15_hash(reg):
    import hashlib
    import json
    return hashlib.sha256(json.dumps(reg, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def _r15_design(reg, rows, frozen):
    st = frozen['standardization']
    return [[r['x']['gap']] + [(r['x'][f] - st[f]['mean']) / st[f]['sd'] for f in reg['features']] for r in rows]


def freeze_r15(reg):
    """Freeze R15 before any confirmation data exist: standardization, the ridge penalty chosen by the registered
    leave-one-season-out procedure, and the final extended and baseline coefficients. Written once; the study refuses
    to evaluate if the registration changes afterwards."""
    import hashlib
    import json
    feats = ['gap'] + reg['features']
    fit = _rows(reg['fit_seasons'], feats)
    st = {f: {'mean': S.mean([r['x'][f] for r in fit]), 'sd': S.sd([r['x'][f] for r in fit])} for f in reg['features']}
    frozen = {'standardization': st}
    X, y = _r15_design(reg, fit, frozen), [r['margin'] for r in fit]
    cv = []
    for lam in reg['tuning']['grid']:
        errors = []
        for season in reg['fit_seasons']:
            idx = [i for i, r in enumerate(fit) if r['season'] != season]
            b = S.ols([X[i] for i in idx], [y[i] for i in idx], lam)
            errors += [(y[i] - S.predict(b, X[i])) ** 2 for i, r in enumerate(fit) if r['season'] == season]
        cv.append({'ridge': lam, 'cv_mse': S.mean(errors)})
    best = min(cv, key=lambda c: (round(c['cv_mse'], 6), -c['ridge']))['ridge']
    confirmation = [r for r in D.features() if r['season'] in reg['confirmation_seasons']]
    doc = {'frozen_for': 'R15', 'registration_sha256': _r15_hash(reg), 'frozen_on': reg['registered'],
           'fit_games': len(fit), 'fit_games_by_season': {str(s): sum(1 for r in fit if r['season'] == s) for s in reg['fit_seasons']},
           'confirmation_games_present_at_freeze': len(confirmation),
           'standardization': st, 'tuning': {'grid_results': cv, 'chosen_ridge': best},
           'extended_coefficients': dict(zip(['intercept'] + feats, S.ols(X, y, best))),
           'baseline_coefficients': dict(zip(['intercept', 'gap'], S.ols([[r['x']['gap']] for r in fit], y))),
           'input_sha256': {str(D.FEATURES.relative_to(D.ROOT)): hashlib.sha256(D.FEATURES.read_bytes()).hexdigest()}}
    R15_FROZEN.parent.mkdir(parents=True, exist_ok=True)
    R15_FROZEN.write_text(json.dumps(doc, indent=1) + '\n')
    return doc


def r15_combined_measures(reg, today=None):
    """Prospective confirmation of the combined adjusted-measures block (exploratory agenda item A-4de1746e70) on 2027
    games only, with everything frozen at registration. One evaluation, after the 2027 season ends; no interim test."""
    import json
    from datetime import date
    frozen = json.loads(D._read(R15_FROZEN))
    if frozen['registration_sha256'] != _r15_hash(reg):
        raise ValueError('R15 registration changed after freezing; a changed design needs a new registration')
    feats = ['gap'] + reg['features']
    rows = _rows(reg['confirmation_seasons'], feats)
    base = {'frozen_ridge': frozen['tuning']['chosen_ridge'], 'frozen_fit_games': frozen['fit_games'],
            'confirmation_games_available': len(rows),
            'holdout_status': 'prospective: 2027 games did not exist when the design and coefficients were frozen'}
    if (today or date.today()).isoformat() < reg['evaluate_on_or_after']:
        return {**base, 'conclusion': 'awaiting data',
                'finding': f"Registered and frozen on {reg['registered']}. Evaluated once on 2027 games after "
                           f"{reg['evaluate_on_or_after']}; no interim results are computed.",
                'alternatives': [], 'next_research': []}
    if len(rows) < reg['practical']['min_games']:
        return {**base, 'conclusion': 'inconclusive',
                'finding': f"Only {len(rows)} complete 2027 games (registered minimum {reg['practical']['min_games']}).",
                'alternatives': [], 'next_research': []}
    coef_e = [frozen['extended_coefficients'][k] for k in ['intercept'] + feats]
    coef_b = [frozen['baseline_coefficients'][k] for k in ('intercept', 'gap')]
    X = _r15_design(reg, rows, frozen)
    e1 = [(r['margin'] - S.predict(coef_e, x)) ** 2 for r, x in zip(rows, X)]
    e0 = [(r['margin'] - S.predict(coef_b, [r['x']['gap']])) ** 2 for r in rows]
    d = S.paired_difference(e1, e0, clusters=[r['week'] for r in rows])
    gain = math.sqrt(S.mean(e0)) - math.sqrt(S.mean(e1))
    confirmed = d['ci95'][1] < 0 and gain >= reg['practical']['rmse_points']
    return {**base, 'paired_squared_error_difference': d, 'rmse_gain_points': gain,
            'conclusion': 'confirmed' if confirmed else 'not supported',
            'finding': (f"On {len(rows)} 2027 games the frozen combined model changed squared error by {d['mean']:+.2f} "
                        f"(95% interval {d['ci95'][0]:+.2f} to {d['ci95'][1]:+.2f}); RMSE gain {gain:+.3f} points. "
                        + ('Independently confirmed under the registered rule.' if confirmed else
                           'Not confirmed under the registered rule.') + ' No model is changed without owner approval.'),
            'alternatives': [], 'next_research': []}


STUDIES = {'R1': r1_momentum, 'R2': r2_adjusted_measures, 'R3': r3_upsets, 'R4': r4_championship_profiles,
           'R5': r5_sustainability, 'R6': r6_matchups, 'R7': r7_emerging, 'R8': r8_regression, 'R9': r9_calibration,
           'R10': r10_home_field, 'R11': r11_preseason, 'R12': r12_poll_movement, 'R13': r13_market, 'R14': r14_personnel,
           'R15': r15_combined_measures}
