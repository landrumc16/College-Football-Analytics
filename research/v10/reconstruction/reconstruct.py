"""Historical matchup reconstruction: blind pregame assessments, then a separate reveal (protocol 2026-12-13).

Phase `pregame` (run and committed first):
  - Selects games by a seeded rule that uses only pregame information (season, week, pregame rating gap).
  - Builds each assessment only from games played strictly before kickoff. The target game's outcome is never
    read: the margin is dropped from the feature records on load, and the target game's box is excluded by date.
  - Gap model and uncertainty come from 2016-2021 only, so a 2025 reconstruction uses no 2022-2025 calibration.
  - Writes pregame-assessments.json and .md with a SHA-256 of the assessments.
Phase `reveal` (run only after the pregame commit exists):
  - Verifies the pregame file's hash, then compares each assessment with the actual game.

These are RECONSTRUCTED forecasts made in 2026, never archived historical forecasts. Coaching identity, scheme,
personnel, injuries, travel, venue and weather are not held for these games and are recorded as unknown.
Usage: reconstruct.py pregame|reveal [--season 2025] [--n-per-tier 10]
       reconstruct.py census-pregame   (expanded development 2017-2020 / validation 2022-2024 census)
"""
import argparse, gzip, hashlib, json, math, random
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
UNITS = {  # name: (numerator, denominator, higher_is_better_for_offense)
    'rush_sr': ('rush_succ', 'rush', True), 'pass_sr': ('db_succ', 'db', True), 'expl': ('expl', 'plays', True),
    'pass_expl': ('db_expl', 'db', True), 'sack': ('sacks', 'db', False), 'stuff': ('rush_stuff', 'rush', False),
    'third': ('third_conv', 'third', True), 'to_drive': ('turnovers', 'drives', False), 'ppd': ('drive_pts', 'drives', True),
}
LABEL = {'rush_sr': 'rushing success', 'pass_sr': 'dropback success', 'expl': 'explosive plays',
         'pass_expl': 'explosive passes', 'sack': 'sacks', 'stuff': 'run stuffs', 'third': 'third-down conversion',
         'to_drive': 'turnovers', 'ppd': 'points per drive'}
TIERS = [(0.5, 0.6), (0.6, 0.75), (0.75, 0.9), (0.9, 1.01)]


def load_rows(season):
    return json.load(gzip.open(ROOT / f'research/v8/team-games/{season}.json.gz'))['rows']


def gap_model():
    recs = [r for r in json.load(gzip.open(ROOT / 'research/v8/challenger-features.json.gz'))['records']
            if 2016 <= r['season'] <= 2021 and r['x'].get('gap') is not None]
    xs = [r['x']['gap'] for r in recs]; ys = [r['margin'] for r in recs]
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs); a = my - b * mx
    res = sorted(abs(y - (a + b * x)) for x, y in zip(xs, ys))
    sd = math.sqrt(sum(r * r for r in res) / len(res))
    return a, b, sd, res[int(0.8 * len(res))]


def profile(rows, team, before):
    """Season-to-date offense and defense totals for `team` from FBS-vs-FBS games strictly before `before`."""
    by_game = defaultdict(dict)
    for r in rows:
        by_game[r['game_id']][r['team']] = r
    off, dfn, n, pf, pa, plays, rush, db = defaultdict(float), defaultdict(float), 0, 0, 0, 0, 0, 0
    last_date, last_site, last_plays = None, None, None
    for r in sorted((r for r in rows if r['team'] == team and r['date'] and r['date'] < before), key=lambda r: r['date']):
        last_date, last_site = r['date'], r['site']
        other = by_game[r['game_id']].get(r['opp'])
        last_plays = ((r.get('off') or {}).get('plays', 0) + ((other or {}).get('off') or {}).get('plays', 0)) or None
        if not (r['opp_fbs'] and r.get('off') and other and other.get('off')):
            continue
        n += 1; pf += r['pf']; pa += r['pa']
        for k, v in r['off'].items():
            off[k] += v
        for k, v in other['off'].items():
            dfn[k] += v
    rate = lambda t, u: (t[UNITS[u][0]] / t[UNITS[u][1]]) if t[UNITS[u][1]] else None
    return {'games': n, 'ppg': pf / n if n else None, 'papg': pa / n if n else None,
            'plays_pg': off['plays'] / n if n else None, 'run_share': off['rush'] / (off['rush'] + off['db']) if n else None,
            'off': {u: rate(off, u) for u in UNITS}, 'def': {u: rate(dfn, u) for u in UNITS},
            'last_date': last_date, 'last_site': last_site, 'last_plays': last_plays}


def percentile(value, population, higher_better):
    pop = [p for p in population if p is not None]
    if value is None or not pop:
        return None
    better = sum((p < value) if higher_better else (p > value) for p in pop)
    return round(100 * better / len(pop))


def days(a, b):
    from datetime import datetime
    f = lambda d: datetime.fromisoformat(d.replace('Z', '+00:00'))
    return round((f(b) - f(a)).total_seconds() / 86400, 1)


def assess(rows, rec, a, b, sd, half80, cache=None):
    home, away, kick = rec['home'], rec['away'], rec['date']
    fbs = sorted({r['team'] for r in rows if r['team_fbs']})
    if cache is not None and kick in cache:   # same kickoff time -> identical pre-kickoff information
        profs = cache[kick]
    else:
        profs = {t: profile(rows, t, kick) for t in fbs}
        if cache is not None:
            cache[kick] = profs
    P = {}
    for side, t in (('home', home), ('away', away)):
        p = profs[t]
        pct = {'off': {u: percentile(p['off'][u], [profs[x]['off'][u] for x in fbs if profs[x]['games'] >= 3], UNITS[u][2]) for u in UNITS},
               'def': {u: percentile(p['def'][u], [profs[x]['def'][u] for x in fbs if profs[x]['games'] >= 3], not UNITS[u][2]) for u in UNITS}}
        P[side] = {'team': t, 'profile': p, 'pct': pct}
    margin = a + b * rec['gap']
    prob = 0.5 * (1 + math.erf(margin / (sd * math.sqrt(2))))
    hp, ap = P['home']['profile'], P['away']['profile']
    exp_home = (hp['ppg'] + ap['papg']) / 2; exp_away = (ap['ppg'] + hp['papg']) / 2
    total = exp_home + exp_away
    interactions = []
    for o, d in (('home', 'away'), ('away', 'home')):
        for u in UNITS:
            po, pd = P[o]['pct']['off'][u], P[d]['pct']['def'][u]
            if po is not None and pd is not None:
                ro, rd = P[o]['profile']['off'][u], P[d]['profile']['def'][u]
                interactions.append({'offense': P[o]['team'], 'defense': P[d]['team'], 'unit': u,
                                     'offense_pct': po, 'defense_pct': pd, 'edge': po - pd,
                                     'offense_rate': round(ro, 3), 'defense_allowed_rate': round(rd, 3)})
    interactions.sort(key=lambda x: -abs(x['edge']))
    fav = home if margin >= 0 else away
    dog = away if fav == home else home
    best = lambda team: max((i for i in interactions if i['offense'] == team), key=lambda i: i['edge'], default=None)
    ctx = {}
    for side, t in (('home', home), ('away', away)):
        p = P[side]['profile']
        ctx[side] = {'rest_days': days(p['last_date'], kick) if p['last_date'] else None,
                     'previous_site': p['last_site'], 'previous_game_total_plays': p['last_plays']}
    pace = (hp['plays_pg'] + ap['plays_pg']) / 2
    return {
        'game_id': rec['game_id'], 'season': rec['season'], 'week': rec['week'], 'kickoff_utc': kick,
        'home': home, 'away': away, 'site': rec['site'], 'pregame_gap': round(rec['gap'], 2),
        'expected': {'winner': fav, 'home_margin': round(margin, 1), 'home_win_probability': round(prob, 3),
                     'range_80': [round(margin - half80, 1), round(margin + half80, 1)],
                     'score': {home: round((total + margin) / 2, 1), away: round((total - margin) / 2, 1)},
                     'total_points': round(total, 1), 'score_method': 'total from both teams\' prior points for and against (FBS games); split by the expected margin'},
        'teams': {P[s]['team']: {'prior_fbs_games': P[s]['profile']['games'],
                                 'plays_per_game': round(P[s]['profile']['plays_pg'], 1),
                                 'run_share': round(P[s]['profile']['run_share'], 3),
                                 'offense_percentiles': P[s]['pct']['off'], 'defense_percentiles': P[s]['pct']['def']}
                  for s in ('home', 'away')},
        'decisive_interactions': interactions[:4],
        'progression': {'expected_plays_per_team': round(pace, 1),
                        'favorite_path': best(fav), 'underdog_path': best(dog),
                        'note': 'Aggregate unit percentiles describe how the game is likely played; they do not adjust the margin.'},
        'context': ctx,
        'unknown': ['coaching identity and game plan', 'scheme detail', 'personnel and injuries', 'travel and time zones',
                    'venue elevation, surface, roof', 'weather', 'in-game events'],
    }


def pregame(season, n_per_tier, out_dir):
    a, b, sd, half80 = gap_model()
    recs = []
    for r in json.load(gzip.open(ROOT / 'research/v8/challenger-features.json.gz'))['records']:
        if r['season'] == season and r['x'].get('gap') is not None and 6 <= r['week'] <= 14:
            r = {k: v for k, v in r.items() if k != 'margin'}   # outcome never carried into this phase
            recs.append(r)
    rows = load_rows(season)
    meta = {}
    for row in rows:
        meta.setdefault(row['game_id'], {})[row['team']] = row
    sel = []
    rng = random.Random(f'reconstruction-{season}')
    for lo, hi in TIERS:
        pool = []
        for r in recs:
            m = a + b * r['x']['gap']; p = 0.5 * (1 + math.erf(abs(m) / (sd * math.sqrt(2))))
            if lo <= p < hi:
                pool.append(r)
        pool.sort(key=lambda r: r['game_id'])
        sel += rng.sample(pool, min(n_per_tier, len(pool)))
    out = []
    for r in sorted(sel, key=lambda r: (r['week'], r['game_id'])):
        home_row = meta[r['game_id']][r['home']]
        # rows strictly before kickoff only: the target game is excluded by the date filter in profile()
        rec = {'game_id': r['game_id'], 'season': season, 'week': r['week'], 'home': r['home'], 'away': r['away'],
               'gap': r['x']['gap'], 'date': home_row['date'], 'site': home_row['site']}
        out.append(assess(rows, rec, a, b, sd, half80))
    body = json.dumps(out, indent=1, sort_keys=True)
    doc = {'kind': 'reconstructed_pregame_assessments', 'season': season, 'not_archived_forecasts': True,
           'selection': f'seeded random (reconstruction-{season}), {n_per_tier} per pregame favorite-probability tier '
                        f'{TIERS}, weeks 6-14, FBS vs FBS; selection uses pregame gap only',
           'model': {'margin': f'{a:.3f} + {b:.4f}*gap (fit 2016-2021)', 'residual_sd_2016_2021': round(sd, 2),
                     'half_width_80_2016_2021': round(half80, 1)},
           'assessments_sha256': hashlib.sha256(body.encode()).hexdigest(), 'assessments': out}
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / 'pregame-assessments.json').write_text(json.dumps(doc, indent=1, sort_keys=True) + '\n')
    lines = [f'# Reconstructed pregame assessments: {season} pilot ({len(out)} games)', '',
             'Generated from pre-kickoff data only, before outcomes were examined. Reconstructions, not archived forecasts.',
             f'Assessments SHA-256: `{doc["assessments_sha256"]}`.', '',
             '| Week | Away at home | Expected winner | Home margin (80% range) | Expected score | Top interaction |',
             '|---|---|---|---|---|---|']
    for x in out:
        e = x['expected']; i = x['decisive_interactions'][0]
        sc = ' – '.join(f'{t} {v}' for t, v in e['score'].items())
        lines.append(f"| {x['week']} | {x['away']} at {x['home']}{' (neutral)' if x['site'] == 'neutral' else ''} | "
                     f"{e['winner']} ({max(e['home_win_probability'], 1 - e['home_win_probability']):.0%}) | "
                     f"{e['home_margin']:+} ({e['range_80'][0]:+} to {e['range_80'][1]:+}) | {sc} | "
                     f"{i['offense']} {LABEL[i['unit']]} ({i['offense_pct']}th pct) vs {i['defense']} ({i['defense_pct']}th) |")
    (out_dir / 'pregame-assessments.md').write_text('\n'.join(lines) + '\n')
    print(f'{len(out)} assessments written; sha256 {doc["assessments_sha256"]}')


def reveal(out_dir):
    doc = json.loads((out_dir / 'pregame-assessments.json').read_text())
    body = json.dumps(doc['assessments'], indent=1, sort_keys=True)
    assert hashlib.sha256(body.encode()).hexdigest() == doc['assessments_sha256'], 'pregame file changed after commit'
    season = doc['season']; half = doc['model']['half_width_80_2016_2021']
    rows = load_rows(season)
    by = defaultdict(dict)
    for r in rows:
        by[r['game_id']][r['team']] = r
    ev = []
    for x in doc['assessments']:
        g = by[x['game_id']]; h, w = g[x['home']], g[x['away']]
        margin = h['pf'] - h['pa']; e = x['expected']
        res = margin - e['home_margin']
        checks = []
        for i in x['decisive_interactions']:
            o = g[i['offense']]['off']; num, den, hib = UNITS[i['unit']]
            actual = o[num] / o[den] if o[den] else None
            # which side's norm did the game land nearer? 'offense' = the offense played to its own level
            nearer = None
            if actual is not None:
                nearer = 'offense' if abs(actual - i['offense_rate']) < abs(actual - i['defense_allowed_rate']) else 'defense'
            checks.append({'interaction': i, 'actual_rate_in_game': round(actual, 3) if actual is not None else None,
                           'game_nearer_to': nearer})
        to_margin = w['off']['turnovers'] - h['off']['turnovers']
        ev.append({'game_id': x['game_id'], 'home': x['home'], 'away': x['away'],
                   'actual_score': {x['home']: h['pf'], x['away']: h['pa']}, 'actual_home_margin': margin,
                   'expected_home_margin': e['home_margin'], 'residual': round(res, 1),
                   'winner_correct': (margin > 0) == (e['home_margin'] > 0) if margin != 0 else None,
                   'inside_80': abs(res) <= half,
                   'score_error': {t: round(({x['home']: h['pf'], x['away']: h['pa']}[t]) - v, 1) for t, v in e['score'].items()},
                   'total_error': round(h['pf'] + h['pa'] - e['total_points'], 1),
                   'plays_per_team_actual': (h['off']['plays'] + w['off']['plays']) / 2,
                   'plays_per_team_expected': x['progression']['expected_plays_per_team'],
                   'home_turnover_margin': to_margin, 'interaction_checks': checks,
                   'first_pass_classification': 'within ordinary variability' if abs(res) <= half else
                       ('large miss with turnover swing >= 3: in-game development candidate' if abs(to_margin) >= 3
                        else 'large miss: investigate')})
    n = len(ev)
    summary = {'games': n, 'winner_accuracy': round(sum(1 for e in ev if e['winner_correct']) / n, 3),
               'inside_80': round(sum(e['inside_80'] for e in ev) / n, 3),
               'margin_mae': round(sum(abs(e['residual']) for e in ev) / n, 2),
               'total_mae': round(sum(abs(e['total_error']) for e in ev) / n, 2),
               'mean_total_error': round(sum(e['total_error'] for e in ev) / n, 2),
               'expected_win_probability_mean': round(sum(max(x['expected']['home_win_probability'], 1 - x['expected']['home_win_probability']) for x in doc['assessments']) / n, 3)}
    (out_dir / 'reveal-evaluation.json').write_text(json.dumps({'kind': 'reveal_evaluation', 'pregame_sha256': doc['assessments_sha256'],
                                                                'summary': summary, 'games': ev}, indent=1) + '\n')
    print(json.dumps(summary))
    for e in sorted(ev, key=lambda e: -abs(e['residual'])):
        print(f"{e['away']:>20} at {e['home']:<20} exp {e['expected_home_margin']:+6.1f} act {e['actual_home_margin']:+4d} res {e['residual']:+6.1f} TO {e['home_turnover_margin']:+d} {e['first_pass_classification']}")


EXPANDED = {'development': [2017, 2018, 2019, 2020], 'validation': [2022, 2023, 2024]}
EXPANDED_DIR = ROOT / 'research/v10/reconstruction/expanded'


def census_pregame():
    """Every FBS-vs-FBS game in weeks 6-14 of the development and validation seasons (a census, so no sampling
    weights are needed). 2021 is excluded because it lies inside the 2016-2021 gap-model fit window, and the 2025
    pilot games are not re-scored. Development seasons are in-sample for the gap model; validation seasons are not."""
    a, b, sd, half80 = gap_model()
    feats = json.load(gzip.open(ROOT / 'research/v8/challenger-features.json.gz'))['records']
    EXPANDED_DIR.mkdir(parents=True, exist_ok=True)
    manifest = {}
    for sample, seasons in EXPANDED.items():
        for season in seasons:
            rows = load_rows(season)
            meta = defaultdict(dict)
            for row in rows:
                meta[row['game_id']][row['team']] = row
            cache, out = {}, []
            recs = sorted((r for r in feats if r['season'] == season and r['x'].get('gap') is not None and 6 <= r['week'] <= 14),
                          key=lambda r: (r['week'], r['game_id']))
            for r in recs:
                home_row = (meta.get(r['game_id']) or {}).get(r['home'])
                if not home_row or not home_row['date']:
                    continue
                rec = {'game_id': r['game_id'], 'season': season, 'week': r['week'], 'home': r['home'],
                       'away': r['away'], 'gap': r['x']['gap'], 'date': home_row['date'], 'site': home_row['site']}
                x = assess(rows, rec, a, b, sd, half80, cache)
                if all(t['prior_fbs_games'] >= 3 for t in x['teams'].values()):
                    out.append(x)
            body = json.dumps(out, indent=1, sort_keys=True)
            doc = {'kind': 'reconstructed_pregame_assessments', 'season': season, 'sample': sample,
                   'not_archived_forecasts': True,
                   'selection': 'census: every FBS-vs-FBS game, weeks 6-14, both teams with >= 3 prior FBS games',
                   'model': {'margin': f'{a:.3f} + {b:.4f}*gap (fit 2016-2021)', 'residual_sd_2016_2021': round(sd, 2),
                             'half_width_80_2016_2021': round(half80, 1),
                             'in_sample_for_gap_model': season <= 2021},
                   'assessments_sha256': hashlib.sha256(body.encode()).hexdigest(), 'assessments': out}
            path = EXPANDED_DIR / f'pregame-{season}.json.gz'
            with gzip.GzipFile(path, 'wb', mtime=0) as f:
                f.write((json.dumps(doc, sort_keys=True) + '\n').encode())
            manifest[str(season)] = {'sample': sample, 'games': len(out), 'assessments_sha256': doc['assessments_sha256']}
            print(season, sample, len(out), doc['assessments_sha256'][:16])
    (EXPANDED_DIR / 'pregame-manifest.json').write_text(json.dumps(manifest, indent=1, sort_keys=True) + '\n')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('phase', choices=['pregame', 'reveal', 'census-pregame'])
    ap.add_argument('--season', type=int, default=2025)
    ap.add_argument('--n-per-tier', type=int, default=10)
    args = ap.parse_args()
    out_dir = ROOT / f'research/v10/reconstruction/{args.season}-pilot'
    if args.phase == 'census-pregame':
        census_pregame()
    else:
        pregame(args.season, args.n_per_tier, out_dir) if args.phase == 'pregame' else reveal(out_dir)
