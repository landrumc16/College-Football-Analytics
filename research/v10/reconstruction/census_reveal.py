"""Reveal evaluation for the expanded reconstruction census (analysis plan fixed before outcomes were read).

Committed after the pregame census (ed40fd28) and before this script was first run. Each season file's hash is
verified before any outcome is read. Development (2017-2020) and validation (2022-2024) are reported separately;
anything derived from data (turnover value, the unit-residual model) is fitted on development only and applied
unchanged to validation.

Analyses
1. Forecast quality: winner accuracy, Brier, calibration by stated-probability bin, inside-80 coverage, margin MAE,
   total-points MAE and bias, tempo error.
2. Interaction-measure review (Priority 4: does the unit-interaction measure measure competitive success?)
   M0  original pilot measure: the game's unit rate lands nearer the advantaged side's own norm.
   M1  midpoint measure: the rate lands on the advantaged side of the midpoint between the offense's norm and the
       defense's allowed norm.
   M2  additive expectation: expected rate = offense norm + defense allowed norm - league norm (league norm from FBS
       games before kickoff). Compared with offense-only and defense-only predictors by correlation with the game rate.
   Each is checked against a no-information baseline and across |edge| bins; M2 is also checked for whether the
   expected unit edges predict the margin residual (information beyond the rating gap).
3. Postgame decomposition: margin residual regressed on actual-minus-expected unit residuals (development fit, applied
   to validation) to show which unit deviations account for misses. At census scale a miss can only be attributed to
   box-score-evident contributing events; documented causes require sourced case study.
4. POST-HOC (added after the first run, labelled as such): M3 league-norm measure. M1 fell below 50%, which a
   regression-to-the-mean artefact would produce (when both norms are extreme, the game rate drifts toward the league
   norm, i.e. past the midpoint). M3 asks whether the advantaged side's unit landed on its good side of the league norm.
Usage: census_reveal.py
"""
import gzip, hashlib, json, math, random
from collections import defaultdict
from pathlib import Path

from reconstruct import ROOT, UNITS, EXPANDED, EXPANDED_DIR, load_rows

OUT = EXPANDED_DIR / 'reveal-evaluation.json'
BINS = [(0.5, 0.6), (0.6, 0.7), (0.7, 0.8), (0.8, 0.9), (0.9, 1.01)]
EDGE_BINS = [(0, 20), (20, 40), (40, 60), (60, 101)]
RESID_UNITS = ['rush_sr', 'pass_sr', 'expl', 'sack', 'third', 'to_drive']


def load(season):
    doc = json.load(gzip.open(EXPANDED_DIR / f'pregame-{season}.json.gz'))
    body = json.dumps(doc['assessments'], indent=1, sort_keys=True)
    assert hashlib.sha256(body.encode()).hexdigest() == doc['assessments_sha256'], f'{season} pregame changed'
    return doc


def rate(box, u):
    num, den, _ = UNITS[u]
    return box[num] / box[den] if box.get(den) else None


def league_norms(rows, before):
    tot = defaultdict(float)
    for r in rows:
        if r['date'] and r['date'] < before and r['team_fbs'] and r['opp_fbs'] and r.get('off'):
            for k, v in r['off'].items():
                tot[k] += v
    return {u: (tot[UNITS[u][0]] / tot[UNITS[u][1]]) if tot[UNITS[u][1]] else None for u in UNITS}


def corr(xs, ys):
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    sxx = sum((x - mx) ** 2 for x in xs); syy = sum((y - my) ** 2 for y in ys)
    return sxy / math.sqrt(sxx * syy) if sxx and syy else None


def ols(X, y):
    """Least squares with intercept via normal equations (small k)."""
    X = [[1.0] + list(r) for r in X]; k = len(X[0])
    A = [[sum(r[i] * r[j] for r in X) for j in range(k)] for i in range(k)]
    v = [sum(r[i] * t for r, t in zip(X, y)) for i in range(k)]
    for i in range(k):  # Gauss-Jordan
        p = max(range(i, k), key=lambda r: abs(A[r][i])); A[i], A[p] = A[p], A[i]; v[i], v[p] = v[p], v[i]
        for r in range(k):
            if r != i and A[i][i]:
                f = A[r][i] / A[i][i]
                A[r] = [a - f * b for a, b in zip(A[r], A[i])]; v[r] -= f * v[i]
    return [v[i] / A[i][i] for i in range(k)]


def r2(pred, y):
    my = sum(y) / len(y)
    return 1 - sum((a - b) ** 2 for a, b in zip(y, pred)) / sum((a - my) ** 2 for a in y)


def binom_ci(k, n):
    p = k / n; h = 1.96 * math.sqrt(p * (1 - p) / n)
    return [round(p - h, 3), round(p + h, 3)]


def evaluate_sample(seasons):
    games, units, m0, m1 = [], [], defaultdict(lambda: [0, 0]), defaultdict(lambda: [0, 0])
    m3 = defaultdict(lambda: [0, 0])
    for season in seasons:
        doc = load(season); half = doc['model']['half_width_80_2016_2021']
        rows = load_rows(season)
        by = defaultdict(dict)
        for r in rows:
            by[r['game_id']][r['team']] = r
        norm_cache = {}
        for x in doc['assessments']:
            g = by[x['game_id']]; h, w = g[x['home']], g[x['away']]
            if not (h.get('off') and w.get('off')):
                continue
            e = x['expected']; margin = h['pf'] - h['pa']; res = margin - e['home_margin']
            p_home = e['home_win_probability']; fav_home = e['home_margin'] >= 0
            p_fav = p_home if fav_home else 1 - p_home
            fav_won = None if margin == 0 else ((margin > 0) == fav_home)
            kick = x['kickoff_utc']
            if kick not in norm_cache:
                norm_cache[kick] = league_norms(rows, kick)
            norms = norm_cache[kick]
            # the four named (largest-edge) interactions recorded in the blind assessment
            for i in x['decisive_interactions']:
                box = g[i['offense']]['off']; actual = rate(box, i['unit'])
                if actual is None:
                    continue
                hib = UNITS[i['unit']][2]
                off_adv = (i['edge'] > 0)       # percentiles are oriented so a positive edge favours the offense
                eb = next(k for k, (lo, hi) in enumerate(EDGE_BINS) if lo <= abs(i['edge']) < hi)
                nearer_off = abs(actual - i['offense_rate']) < abs(actual - i['defense_allowed_rate'])
                m0[eb][0] += (nearer_off == off_adv); m0[eb][1] += 1
                mid = (i['offense_rate'] + i['defense_allowed_rate']) / 2
                if actual != mid and i['offense_rate'] != i['defense_allowed_rate']:
                    # "good for the offense" side of the midpoint, oriented by whether a higher rate helps the offense
                    good_for_off = (actual > mid) == hib
                    m1[eb][0] += (good_for_off == off_adv); m1[eb][1] += 1
                lg = norms.get(i['unit'])
                if lg is not None and actual != lg:
                    m3[eb][0] += (((actual > lg) == hib) == off_adv); m3[eb][1] += 1
                if lg is not None:
                    units.append({'unit': i['unit'], 'actual': actual, 'off': i['offense_rate'],
                                  'def': i['defense_allowed_rate'], 'add': i['offense_rate'] + i['defense_allowed_rate'] - lg,
                                  'weight': box[UNITS[i['unit']][1]]})
            games.append({'season': season, 'game_id': x['game_id'], 'p_fav': p_fav, 'fav_won': fav_won,
                          'res': res, 'inside': abs(res) <= half, 'total_err': h['pf'] + h['pa'] - e['total_points'],
                          'tempo_err': (h['off']['plays'] + w['off']['plays']) / 2 - x['progression']['expected_plays_per_team'],
                          'to_margin': w['off']['turnovers'] - h['off']['turnovers'],
                          'box': {'h': h['off'], 'w': w['off']}})
    return games, units, m0, m1, m3


def summarize(games, units, m0, m1, m3):
    dec = [g for g in games if g['fav_won'] is not None]
    n = len(dec); k = sum(g['fav_won'] for g in dec)
    brier = sum((g['p_fav'] - g['fav_won']) ** 2 for g in dec) / n
    calib = []
    for lo, hi in BINS:
        b = [g for g in dec if lo <= g['p_fav'] < hi]
        if b:
            calib.append({'bin': f'{lo:.0%}-{min(hi, 1):.0%}', 'games': len(b),
                          'stated': round(sum(g['p_fav'] for g in b) / len(b), 3),
                          'observed': round(sum(g['fav_won'] for g in b) / len(b), 3),
                          'observed_95ci': binom_ci(sum(g['fav_won'] for g in b), len(b))})
    out = {'games': len(games), 'decided': n, 'winner_accuracy': round(k / n, 3), 'winner_accuracy_95ci': binom_ci(k, n),
           'mean_stated_probability': round(sum(g['p_fav'] for g in dec) / n, 3), 'brier': round(brier, 4),
           'calibration': calib, 'inside_80': round(sum(g['inside'] for g in games) / len(games), 3),
           'margin_mae': round(sum(abs(g['res']) for g in games) / len(games), 2),
           'margin_bias': round(sum(g['res'] for g in games) / len(games), 2),
           'total_mae': round(sum(abs(g['total_err']) for g in games) / len(games), 2),
           'total_bias': round(sum(g['total_err'] for g in games) / len(games), 2),
           'tempo_bias_plays_per_team': round(sum(g['tempo_err'] for g in games) / len(games), 2)}
    out['M0_nearer_own_norm'] = [{'abs_edge': f'{EDGE_BINS[b][0]}-{EDGE_BINS[b][1] - 1}', 'n': m0[b][1],
                                  'advantaged_side': round(m0[b][0] / m0[b][1], 3), '95ci': binom_ci(*m0[b])}
                                 for b in sorted(m0) if m0[b][1]]
    out['M1_midpoint'] = [{'abs_edge': f'{EDGE_BINS[b][0]}-{EDGE_BINS[b][1] - 1}', 'n': m1[b][1],
                           'advantaged_side': round(m1[b][0] / m1[b][1], 3), '95ci': binom_ci(*m1[b])}
                          for b in sorted(m1) if m1[b][1]]
    out['M3_league_norm_POST_HOC'] = [{'abs_edge': f'{EDGE_BINS[b][0]}-{EDGE_BINS[b][1] - 1}', 'n': m3[b][1],
                                       'advantaged_side': round(m3[b][0] / m3[b][1], 3), '95ci': binom_ci(*m3[b])}
                                      for b in sorted(m3) if m3[b][1]]
    by_unit = defaultdict(list)
    for u in units:
        by_unit[u['unit']].append(u)
    out['M2_additive_by_unit'] = {}
    for u, L in sorted(by_unit.items()):
        a = [x['actual'] for x in L]
        out['M2_additive_by_unit'][u] = {'n': len(L), 'r_additive': round(corr([x['add'] for x in L], a), 3),
                                         'r_offense_only': round(corr([x['off'] for x in L], a), 3),
                                         'r_defense_only': round(corr([x['def'] for x in L], a), 3),
                                         'mean_abs_error_additive': round(sum(abs(x['add'] - x['actual']) for x in L) / len(L), 3)}
    return out


def unit_matrix(games, expected_by_game):
    X, y = [], []
    for g in games:
        e = expected_by_game.get(g['game_id'])
        if e is None:
            continue
        row = []
        for u in RESID_UNITS:
            ah, aw = rate(g['box']['h'], u), rate(g['box']['w'], u)
            if ah is None or aw is None or e['h'][u] is None or e['w'][u] is None:
                break
            row.append((ah - e['h'][u]) - (aw - e['w'][u]))
        else:
            X.append(row); y.append(g['res'])
    return X, y


def expected_units(seasons):
    """Additive expected rate for every unit and both offenses, from pre-kickoff season-to-date rates only."""
    from reconstruct import profile
    exp = {}
    for season in seasons:
        doc = load(season); rows = load_rows(season); cache = {}
        for x in doc['assessments']:
            kick = x['kickoff_utc']
            if kick not in cache:
                cache[kick] = league_norms(rows, kick)
            lg = cache[kick]
            ph, pw = profile(rows, x['home'], kick), profile(rows, x['away'], kick)
            f = lambda o, d, u: (o['off'][u] + d['def'][u] - lg[u]) if None not in (o['off'][u], d['def'][u], lg[u]) else None
            exp[x['game_id']] = {'h': {u: f(ph, pw, u) for u in UNITS}, 'w': {u: f(pw, ph, u) for u in UNITS}}
    return exp


def main():
    result = {'kind': 'census_reveal_evaluation', 'pregame_manifest': json.loads((EXPANDED_DIR / 'pregame-manifest.json').read_text()),
              'samples': {}}
    data = {}
    for sample, seasons in EXPANDED.items():
        games, units, m0, m1, m3 = evaluate_sample(seasons)
        data[sample] = (games, expected_units(seasons))
        result['samples'][sample] = summarize(games, units, m0, m1, m3)
    # postgame decomposition: fit on development, apply to validation
    Xd, yd = unit_matrix(*data['development']); Xv, yv = unit_matrix(*data['validation'])
    coef = ols(Xd, yd)
    pred = lambda X: [coef[0] + sum(c * v for c, v in zip(coef[1:], r)) for r in X]
    result['postgame_decomposition'] = {
        'what': 'margin residual explained by actual-minus-expected unit differences (home minus away)',
        'units': RESID_UNITS, 'coefficients_development': [round(c, 2) for c in coef],
        'r2_development': round(r2(pred(Xd), yd), 3), 'r2_validation_out_of_sample': round(r2(pred(Xv), yv), 3),
        'games': {'development': len(Xd), 'validation': len(Xv)}}
    # single-unit shares on validation (how much of the miss each unit alone accounts for)
    shares = {}
    for j, u in enumerate(RESID_UNITS):
        c = ols([[r[j]] for r in Xd], yd)
        shares[u] = round(r2([c[0] + c[1] * r[j] for r in Xv], yv), 3)
    result['postgame_decomposition']['single_unit_r2_validation'] = shares
    # does the pregame additive unit edge add information beyond the rating gap? (expected ppd edge vs residual)
    for sample in EXPANDED:
        games, exp = data[sample]
        xs, ys = [], []
        for g in games:
            e = exp.get(g['game_id'])
            if e and e['h']['ppd'] is not None and e['w']['ppd'] is not None:
                xs.append(e['h']['ppd'] - e['w']['ppd']); ys.append(g['res'])
        result['samples'][sample]['additive_ppd_edge_vs_residual_r'] = round(corr(xs, ys), 3)
    # large misses: box-evident contributing events only
    for sample in EXPANDED:
        games = data[sample][0]
        big = [g for g in games if not g['inside']]
        result['samples'][sample]['large_misses'] = {
            'games': len(big),
            'turnover_swing_3plus_share': round(sum(abs(g['to_margin']) >= 3 for g in big) / len(big), 3),
            'turnover_swing_3plus_share_other_games': round(sum(abs(g['to_margin']) >= 3 for g in games if g['inside']) / sum(g['inside'] for g in games), 3),
            'turnover_direction_agrees_share': round(sum((g['to_margin'] > 0) == (g['res'] > 0) for g in big if g['to_margin']) / max(1, sum(1 for g in big if g['to_margin'])), 3),
            'note': 'Box-score evident contributing events only; causes need sourced case study.'}
    OUT.write_text(json.dumps(result, indent=1) + '\n')
    print(json.dumps({s: {k: v for k, v in r.items() if k not in ('calibration', 'M2_additive_by_unit', 'M0_nearer_own_norm', 'M1_midpoint', 'M3_league_norm_POST_HOC')}
                      for s, r in result['samples'].items()}, indent=1))


if __name__ == '__main__':
    main()
