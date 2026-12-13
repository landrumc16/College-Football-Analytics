"""Matchup style study (follow-up to R6 and R3). Hypotheses and decision rules fixed before results were seen.

Data: research/v8/team-games/<season>.json.gz (per team-game box) and research/v8/challenger-features.json.gz
(pregame rating gap, home margin). Unit rates for each team are season-to-date from games strictly before the
game's date (minimum 3 prior FBS games). FBS vs FBS only. Gap model margin ~ a + b*gap fit on 2016-2021 (train);
confirmatory verdicts on 2022-2025 (reused holdout); 2026 completed games reported as replication.

PART A - extreme mismatches (R6 next_research). For each unit, a mismatch is an offense in the top 15% of FBS
offenses (that season, as of the game) facing a defense in the bottom 15% of FBS defenses for the same unit.
Outcome: residual (actual minus gap-model margin) from the mismatched offense's perspective.
  A1 rushing success rate   A2 dropback success rate   A3 dropback explosive rate
  A4 sack rate (defense top-15% pass rush vs offense bottom-15% protection; residual from the pass-rush side)
  A5 run stuff rate (defense top-15% vs offense bottom-15% at avoiding stuffs; from the defense side)
Decision: supported if Benjamini-Hochberg q=0.05 across A1-A5 rejects AND mean residual >= +1.5 points.

PART B - outcome spread. Outcome: residual standard deviation. Compare top vs bottom tercile of:
  B1 combined offensive explosive rate (both offenses)   B2 combined pace (both teams' plays per game)
  B3 combined offensive turnovers per drive
Decision: supported if the 95% season-cluster bootstrap interval of the SD ratio (top/bottom) excludes 1 and the
ratio is >= 1.10 or <= 0.91.
B4 "shorten the game": among games with favorite probability 60-90%, is the underdog's upset rate above the stated
rate when the underdog is a top-tercile run-share, bottom-tercile-pace team? Same interval rule on
observed-minus-stated upset rate, practical threshold 5 percentage points.
"""
import gzip, json, math, random, sys
from bisect import bisect_left
from collections import defaultdict
from pathlib import Path

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[3]
TRAIN, HOLD, FRESH = range(2016, 2022), range(2022, 2026), 2026
random.seed(20261213)


def load_games(season):
    p = ROOT / f'research/v8/team-games/{season}.json.gz'
    return json.load(gzip.open(p))['rows'] if p.exists() else []


def rate(n, d):
    return n / d if d else None


UNIT = {  # offense-side rate from an 'off' box; defense value = same rate from the opponent's box (allowed)
    'rush_sr': lambda o: (o['rush_succ'], o['rush']),
    'pass_sr': lambda o: (o['db_succ'], o['db']),
    'pass_expl': lambda o: (o['db_expl'], o['db']),
    'sack': lambda o: (o['sacks'], o['db']),
    'stuff': lambda o: (o['rush_stuff'], o['rush']),
    'expl': lambda o: (o['expl'], o['plays']),
    'to_drive': lambda o: (o['turnovers'], o['drives']),
    'run_share': lambda o: (o['rush'], o['rush'] + o['db']),
}


def season_profiles(season):
    """For each (game_id, team): season-to-date offense and defense rates and plays per game before that game."""
    rows = [r for r in load_games(season) if r['team_fbs'] and r['opp_fbs'] and r.get('off') and r['date']]
    by_game = defaultdict(dict)
    for r in rows:
        by_game[r['game_id']][r['team']] = r
    hist = defaultdict(list)  # team -> list of (date, off_box, def_box)
    for gid, teams in by_game.items():
        if len(teams) != 2:
            continue
        (a, ra), (b, rb) = teams.items()
        hist[a].append((ra['date'], ra['off'], rb['off']))
        hist[b].append((rb['date'], rb['off'], ra['off']))
    for t in hist:
        hist[t].sort(key=lambda x: x[0])
    prof = {}
    for gid, teams in by_game.items():
        if len(teams) != 2:
            continue
        for t, r in teams.items():
            prior = [h for h in hist[t] if h[0] < r['date']]
            if len(prior) < 3:
                continue
            p = {'games': len(prior), 'plays_pg': sum(h[1]['plays'] for h in prior) / len(prior)}
            for k, f in UNIT.items():
                on = [f(h[1]) for h in prior]
                dn = [f(h[2]) for h in prior]
                p['o_' + k] = rate(sum(x[0] for x in on), sum(x[1] for x in on))
                p['d_' + k] = rate(sum(x[0] for x in dn), sum(x[1] for x in dn))
            prof[(gid, t)] = p
    return prof


def pct_rank(values):
    s = sorted(values)
    return lambda v: bisect_left(s, v) / max(1, len(s) - 1)


feats = json.load(gzip.open(ROOT / 'research/v8/challenger-features.json.gz'))['records']
seasons = sorted({r['season'] for r in feats} | {FRESH})
games = []
for season in seasons:
    prof = season_profiles(season)
    for r in (x for x in feats if x['season'] == season):
        h, a = prof.get((r['game_id'], r['home'])), prof.get((r['game_id'], r['away']))
        if h and a and r['x'].get('gap') is not None:
            games.append({'season': season, 'week': r['week'], 'home': r['home'], 'away': r['away'], 'gap': r['x']['gap'],
                          'margin': r['margin'], 'h': h, 'a': a})
print('games with profiles', len(games), {s: sum(g['season'] == s for g in games) for s in seasons})

# gap model on train
tr = [g for g in games if g['season'] in TRAIN]
mx = sum(g['gap'] for g in tr) / len(tr); my = sum(g['margin'] for g in tr) / len(tr)
b = sum((g['gap'] - mx) * (g['margin'] - my) for g in tr) / sum((g['gap'] - mx) ** 2 for g in tr); a = my - b * mx
for g in games:
    g['pred'] = a + b * g['gap']; g['res'] = g['margin'] - g['pred']
sd_all = math.sqrt(sum(g['res'] ** 2 for g in games if g['season'] in HOLD) / sum(g['season'] in HOLD for g in games))
print(f'gap model: margin = {a:.2f} + {b:.3f}*gap; holdout residual SD {sd_all:.2f}')


def boot(vals, clusters, stat=lambda v: sum(v) / len(v), n=2000):
    by = defaultdict(list)
    for v, c in zip(vals, clusters):
        by[c].append(v)
    keys = list(by)
    out = []
    for _ in range(n):
        pick = [v for k in (random.choice(keys) for _ in keys) for v in by[k]]
        if pick:
            out.append(stat(pick))
    out.sort()
    return [out[int(0.025 * len(out))], out[int(0.975 * len(out)) - 1]]


def p_two(vals, clusters, n=4000):
    by = defaultdict(list)
    for v, c in zip(vals, clusters):
        by[c].append(v)
    keys = list(by); m0 = sum(vals) / len(vals); cnt = 0
    centered = {k: [v - m0 for v in by[k]] for k in keys}
    for _ in range(n):
        pick = [v for k in (random.choice(keys) for _ in keys) for v in centered[k]]
        if abs(sum(pick) / len(pick)) >= abs(m0):
            cnt += 1
    return (cnt + 1) / (n + 1)


def bh(ps, q=0.05):
    order = sorted(range(len(ps)), key=lambda i: ps[i]); m = len(ps); k = 0
    for rank, i in enumerate(order, 1):
        if ps[i] <= q * rank / m:
            k = rank
    return {order[j] for j in range(k)}


# within-season percentile ranks among game-side profiles (as of each game; ranks use all profiles that season)
def ranks(season, key):
    vals = [g[s][key] for g in games if g['season'] == season for s in 'ha' if g[s][key] is not None]
    return pct_rank(vals)


R = {}
for season in seasons:
    for key in [p + k for k in UNIT for p in ('o_', 'd_')] + ['plays_pg']:
        R[(season, key)] = ranks(season, key)

# PART A
A = [('A1 rushing success', 'o_rush_sr', 'd_rush_sr', True), ('A2 dropback success', 'o_pass_sr', 'd_pass_sr', True),
     ('A3 dropback explosives', 'o_pass_expl', 'd_pass_expl', True),
     ('A4 pass rush vs protection', 'd_sack', 'o_sack', False), ('A5 run stuffs vs run blocking', 'd_stuff', 'o_stuff', False)]


def mismatch_rows(seasons_, ok, dk, offense_side):
    out = []
    for g in games:
        if g['season'] not in seasons_:
            continue
        for side, other, sign in (('h', 'a', 1), ('a', 'h', -1)):
            x, y = g[side][ok], g[other][dk]
            if x is None or y is None:
                continue
            rx, ry = R[(g['season'], ok)](x), R[(g['season'], dk)](y)
            # offense units: high offense rate good, high defense-allowed rate bad for the defense.
            # A4/A5: 'side' is the defense; high d_sack/d_stuff (its own defense making sacks/stuffs) good;
            # o_sack/o_stuff of the other team high = poor protection/blocking.
            if rx >= 0.85 and ry >= 0.85:
                out.append({'res': sign * g['res'], 'season': g['season'], 'g': g, 'side': side})
    return out


resA = []
for name, ok, dk, off in A:
    hold = mismatch_rows(HOLD, ok, dk, off)
    pooled = mismatch_rows(list(TRAIN) + list(HOLD), ok, dk, off)
    fresh = mismatch_rows([FRESH], ok, dk, off)
    v = [r['res'] for r in hold]; c = [r['season'] for r in hold]
    resA.append({'test': name, 'n_holdout': len(v), 'mean_holdout': sum(v) / len(v), 'ci95_holdout': boot(v, c),
                 'p': p_two(v, c), 'n_pooled_2016_2025': len(pooled), 'mean_pooled': sum(r['res'] for r in pooled) / len(pooled),
                 'n_2026': len(fresh), 'mean_2026': (sum(r['res'] for r in fresh) / len(fresh)) if fresh else None})
rej = bh([r['p'] for r in resA])
for i, r in enumerate(resA):
    r['supported'] = i in rej and r['mean_holdout'] >= 1.5
print('\nPART A extreme mismatches (residual points toward the mismatched side)')
for r in resA:
    print(f"  {r['test']:32s} hold n={r['n_holdout']:4d} mean {r['mean_holdout']:+.2f} CI [{r['ci95_holdout'][0]:+.2f},{r['ci95_holdout'][1]:+.2f}] "
          f"p={r['p']:.3f} | pooled n={r['n_pooled_2016_2025']} {r['mean_pooled']:+.2f} | 2026 n={r['n_2026']} "
          f"{(r['mean_2026'] if r['mean_2026'] is not None else float('nan')):+.2f} | supported={r['supported']}")

# PART B spread
def sd(v):
    m = sum(v) / len(v); return math.sqrt(sum((x - m) ** 2 for x in v) / (len(v) - 1))


B = [('B1 combined explosive rate', lambda g: g['h']['o_expl'] + g['a']['o_expl']),
     ('B2 combined pace (plays/game)', lambda g: g['h']['plays_pg'] + g['a']['plays_pg']),
     ('B3 combined turnovers per drive', lambda g: g['h']['o_to_drive'] + g['a']['o_to_drive'])]
resB = []
print('\nPART B outcome spread (residual SD, top vs bottom tercile)')
for name, f in B:
    out = {'test': name}
    for label, ss in (('holdout', HOLD), ('pooled_2016_2025', list(TRAIN) + list(HOLD)), ('2026', [FRESH])):
        gs = [g for g in games if g['season'] in ss]
        vals = sorted(f(g) for g in gs); lo, hi = vals[len(vals) // 3], vals[2 * len(vals) // 3]
        top = [g for g in gs if f(g) >= hi]; bot = [g for g in gs if f(g) <= lo]
        pairs = [(g['res'], 1, g['season']) for g in top] + [(g['res'], 0, g['season']) for g in bot]
        ratio = sd([g['res'] for g in top]) / sd([g['res'] for g in bot])

        def stat(pick):
            t = [x[0] for x in pick if x[1]]; bb = [x[0] for x in pick if not x[1]]
            return sd(t) / sd(bb) if len(t) > 2 and len(bb) > 2 else 1.0
        ci = boot(pairs, [p[2] for p in pairs], stat=stat, n=1500) if label != '2026' else None
        out[label] = {'n_top': len(top), 'n_bottom': len(bot), 'sd_top': sd([g['res'] for g in top]),
                      'sd_bottom': sd([g['res'] for g in bot]), 'ratio': ratio, 'ci95': ci}
    h = out['holdout']
    out['supported'] = (h['ci95'][0] > 1 or h['ci95'][1] < 1) and (h['ratio'] >= 1.10 or h['ratio'] <= 0.91)
    resB.append(out)
    print(f"  {name:32s} hold SD top {h['sd_top']:.2f} vs bottom {h['sd_bottom']:.2f} ratio {h['ratio']:.3f} "
          f"CI [{h['ci95'][0]:.3f},{h['ci95'][1]:.3f}] | pooled ratio {out['pooled_2016_2025']['ratio']:.3f} | 2026 ratio "
          f"{out['2026']['ratio']:.3f} | supported={out['supported']}")

# B4 shorten the game
from math import erf
def prob(gap_margin):  # stated favorite probability from the gap-model margin, normal with holdout residual SD
    return 0.5 * (1 + erf(gap_margin / (sd_all * math.sqrt(2))))


def b4(ss):
    rows = []
    for g in games:
        if g['season'] not in ss:
            continue
        p_home = prob(g['pred']); fav = 'h' if p_home >= 0.5 else 'a'; dog = 'a' if fav == 'h' else 'h'
        pf = max(p_home, 1 - p_home)
        if not 0.6 <= pf < 0.9:
            continue
        rs, pace = R[(g['season'], 'o_run_share')](g[dog]['o_run_share']), R[(g['season'], 'plays_pg')](g[dog]['plays_pg'])
        upset = 1.0 if ((g['margin'] > 0) != (fav == 'h')) else 0.0
        rows.append({'grind': rs >= 2 / 3 and pace <= 1 / 3, 'x': upset - (1 - pf), 'season': g['season']})
    return rows


print('\nB4 shorten the game (underdog run-heavy and slow; favorites 60-90%)')
B4 = {}
for label, ss in (('holdout', HOLD), ('pooled_2016_2025', list(TRAIN) + list(HOLD)), ('2026', [FRESH])):
    rows = b4(ss); gr = [r for r in rows if r['grind']]; ot = [r for r in rows if not r['grind']]
    v = [r['x'] for r in gr]
    B4[label] = {'n_grind': len(gr), 'excess_upset_grind': sum(v) / len(v) if v else None,
                 'excess_upset_other': sum(r['x'] for r in ot) / len(ot), 'ci95': boot(v, [r['season'] for r in gr]) if len(v) > 10 and label != '2026' else None}
    print(f"  {label:18s} grind underdogs n={len(gr)} excess upset {B4[label]['excess_upset_grind']:+.3f} CI {B4[label]['ci95']} | others {B4[label]['excess_upset_other']:+.3f}")
h = B4['holdout']
B4['supported'] = bool(h['ci95'] and h['ci95'][0] > 0 and h['excess_upset_grind'] >= 0.05)
json.dump({'gap_model': {'a': a, 'b': b, 'holdout_residual_sd': sd_all}, 'A': resA, 'B': resB, 'B4': B4},
          open(Path(__file__).parent / 'style-study-results.json', 'w'), indent=1, default=str)
