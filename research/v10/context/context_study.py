"""Game-context study: scheduling, preparation, travel pattern and home environment (preregistered 2026-12-13).

Question for each factor: after the pregame rating gap (week-by-week incumbent-method replay, which already
includes a constant 3-point home-field term and 0 at neutral sites), does the factor move the margin?
A residual of zero means the ratings and the constant home term already capture it.

Data (existing archives only): research/v8/challenger-features.json.gz (pregame gap, home margin) and
research/v8/team-games/<season>.json.gz (every FBS team's games, including against FCS, with UTC kickoff date,
site and plays). FBS-vs-FBS games with a gap. Gap model margin = a + b*gap fit on 2016-2021 (train);
confirmatory verdicts on 2022-2025 (reused holdout); 2026 reported as replication. Rest uses each team's
previous game of any kind (FCS included); a team's first game of the season has no rest value and is excluded.

Hypotheses and decision rules, fixed before results were seen. Effects are residual points toward the side named.
  C1 bye edge: one team rested >= 12 days, the other <= 8 days        (toward the rested team)
  C2 short week: one team <= 5 days, the other >= 6 days             (toward the short-week team)
  C3 rest differential, days clipped to 3..14: slope per day        (toward the more-rested team)
  C4 visitor's second+ consecutive game away from home vs visitor whose previous game was at home
                                                                     (toward the visitor, comparing the two groups)
  C5 previous-game load: one team's previous game was in the season's top 10% of total plays, the other's not
                                                                     (toward the high-load team)
Decision for C1-C5: supported if Benjamini-Hochberg q=0.05 across C1-C5 rejects (season-cluster permutation p)
AND the absolute effect is >= 1.5 points (C3: >= 0.3 points per day). Otherwise inconclusive at this power.
  C6 home environment: mean residual of non-neutral games by season (what the constant home term misses) and
     2020 (limited or no crowds) versus all other seasons. Descriptive natural experiment: 2020 also differed in
     schedules, opt-outs and testing, so a crowd effect cannot be isolated from it.
Not testable with held data: travel distance, time zones, kickoff time relative to home time zone, elevation,
surface, roof, weather, attendance (not yet matched), injuries, coaching identity. Listed as coverage gaps.
"""
import gzip, json, math, random, sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[3]
OUT = ROOT / 'research/v10/context/context-study-results.json'
TRAIN, HOLD, FRESH = range(2016, 2022), range(2022, 2026), 2026
random.seed(20261213)


def parse(d):
    return datetime.fromisoformat(d.replace('Z', '+00:00'))


feats = json.load(gzip.open(ROOT / 'research/v8/challenger-features.json.gz'))['records']
team_hist = {}   # (season, team) -> list of (datetime, game_id, site, plays_total)
plays_by_game = {}
for season in range(2016, 2027):
    p = ROOT / f'research/v8/team-games/{season}.json.gz'
    if not p.exists():
        continue
    rows = json.load(gzip.open(p))['rows']
    by_game = defaultdict(dict)
    for r in rows:
        by_game[r['game_id']][r['team']] = r
    for gid, sides in by_game.items():
        tot = sum((s.get('off') or {}).get('plays', 0) for s in sides.values())
        if len(sides) == 2 and all(s.get('off') for s in sides.values()):
            plays_by_game[(season, gid)] = tot
    for r in rows:
        if r.get('date'):
            team_hist.setdefault((season, r['team']), []).append((parse(r['date']), r['game_id'], r['site']))
for v in team_hist.values():
    v.sort()
load_cut = {}
for season in range(2016, 2027):
    vals = sorted(t for (s, _), t in plays_by_game.items() if s == season)
    if vals:
        load_cut[season] = vals[int(0.9 * len(vals))]


def previous(season, team, gid):
    h = team_hist.get((season, team), [])
    for i, (dt, g, site) in enumerate(h):
        if g == gid:
            return (dt, h[i - 1]) if i > 0 else (dt, None)
    return None, None


games = []
for f in feats:
    if f['x'].get('gap') is None or f.get('margin') is None:
        continue
    s, gid = f['season'], f['game_id']
    ctx = {}
    for side in ('home', 'away'):
        dt, prev = previous(s, f[side], gid)
        if dt is None or prev is None:
            ctx = None
            break
        rest = (dt - prev[0]).total_seconds() / 86400
        ctx[side] = {'rest': rest, 'prev_site': prev[2],
                     'prev_load': plays_by_game.get((s, prev[1]), 0) >= load_cut.get(s, 1e9)}
    site = None
    for (dtt, g, st) in team_hist.get((s, f['home']), []):
        if g == gid:
            site = st
    games.append({'season': s, 'week': f['week'], 'gap': f['x']['gap'], 'margin': f['margin'], 'ctx': ctx,
                  'neutral': site == 'neutral', 'cluster': s})

tr = [g for g in games if g['season'] in TRAIN]
mx = sum(g['gap'] for g in tr) / len(tr); my = sum(g['margin'] for g in tr) / len(tr)
b = sum((g['gap'] - mx) * (g['margin'] - my) for g in tr) / sum((g['gap'] - mx) ** 2 for g in tr); a = my - b * mx
for g in games:
    g['res'] = g['margin'] - (a + b * g['gap'])


def mean(v):
    return sum(v) / len(v) if v else None


def boot(vals, clusters, stat=mean, n=2000):
    by = defaultdict(list)
    for v, c in zip(vals, clusters):
        by[c].append(v)
    keys, out = list(by), []
    for _ in range(n):
        pick = [v for k in (random.choice(keys) for _ in keys) for v in by[k]]
        if pick:
            out.append(stat(pick))
    out.sort()
    return [round(out[int(0.025 * len(out))], 2), round(out[int(0.975 * len(out)) - 1], 2)]


def perm_p(vals, n=4000):
    """Sign-flip permutation p (two-sided) for a mean of oriented residuals."""
    m0 = abs(mean(vals)); cnt = 0
    for _ in range(n):
        if abs(mean([v if random.random() < 0.5 else -v for v in vals])) >= m0:
            cnt += 1
    return (cnt + 1) / (n + 1)


def oriented(pick):
    """pick(game) -> +1 (effect toward home), -1 (toward away) or 0 (not in the group). Returns oriented residuals."""
    out = defaultdict(list)
    for g in games:
        if g['ctx'] is None:
            continue
        o = pick(g)
        if o:
            out[g['season']].append(o * g['res'])
    return out


def c1(g):
    h, w = g['ctx']['home']['rest'], g['ctx']['away']['rest']
    return 1 if h >= 12 and w <= 8 else -1 if w >= 12 and h <= 8 else 0


def c2(g):
    h, w = g['ctx']['home']['rest'], g['ctx']['away']['rest']
    return 1 if h <= 5 and w >= 6 else -1 if w <= 5 and h >= 6 else 0


def c5(g):
    h, w = g['ctx']['home']['prev_load'], g['ctx']['away']['prev_load']
    return 1 if h and not w else -1 if w and not h else 0


def summarize(by_season, label):
    res = {'label': label}
    for name, ss in (('holdout', HOLD), ('train', TRAIN), ('pooled_2016_2025', range(2016, 2026)), ('fresh_2026', [FRESH])):
        vals, cl = [], []
        for s in ss:
            vals += by_season.get(s, []); cl += [s] * len(by_season.get(s, []))
        res[name] = {'n': len(vals), 'mean': round(mean(vals), 2) if vals else None}
        if name == 'holdout' and len(vals) > 10:
            res[name]['ci95'] = boot(vals, cl)
            res[name]['p'] = round(perm_p(vals), 4)
    return res


R = {'gap_model': {'a': round(a, 3), 'b': round(b, 4), 'note': 'gap includes the incumbent constant 3-point home term'}}
R['C1'] = summarize(oriented(c1), 'bye edge (>=12 days vs <=8), toward rested team')
R['C2'] = summarize(oriented(c2), 'short week (<=5 vs >=6 days), toward short-week team')
R['C5'] = summarize(oriented(c5), 'previous game top-10% plays, toward high-load team')

# C4: visitor second+ straight away game minus visitor coming off a home game (away perspective = -res)
c4 = {'streak': defaultdict(list), 'fresh': defaultdict(list)}
for g in games:
    if g['ctx'] is None or g['neutral']:
        continue
    key = 'streak' if g['ctx']['away']['prev_site'] in ('away', 'neutral') else 'fresh' if g['ctx']['away']['prev_site'] == 'home' else None
    if key:
        c4[key][g['season']].append(-g['res'])
c4r = {'label': "visitor on 2nd+ straight game away minus visitor coming off a home game (toward visitor)"}
for name, ss in (('holdout', HOLD), ('train', TRAIN), ('pooled_2016_2025', range(2016, 2026)), ('fresh_2026', [FRESH])):
    a_ = [v for s in ss for v in c4['streak'].get(s, [])]; b_ = [v for s in ss for v in c4['fresh'].get(s, [])]
    entry = {'n_streak': len(a_), 'n_fresh': len(b_), 'mean': round(mean(a_) - mean(b_), 2) if a_ and b_ else None}
    if name == 'holdout' and a_ and b_:
        diffs = []
        for _ in range(2000):
            ks = [random.choice(list(ss)) for _ in ss]
            x = [v for k in ks for v in c4['streak'].get(k, [])]; y = [v for k in ks for v in c4['fresh'].get(k, [])]
            if x and y:
                diffs.append(mean(x) - mean(y))
        diffs.sort(); entry['ci95'] = [round(diffs[50], 2), round(diffs[1949], 2)]
        pooled = [(v, 1) for v in a_] + [(v, 0) for v in b_]; obs = abs(entry['mean']); cnt = 0
        for _ in range(4000):
            labs = [l for _, l in pooled]; random.shuffle(labs)
            x = [v for (v, _), l in zip(pooled, labs) if l]; y = [v for (v, _), l in zip(pooled, labs) if not l]
            cnt += abs(mean(x) - mean(y)) >= obs
        entry['p'] = round((cnt + 1) / 4001, 4)
    c4r[name] = entry
R['C4'] = c4r

# C3: slope of oriented residual (home perspective) on clipped rest differential
def clip(d):
    return max(3, min(14, d))
c3r = {'label': 'rest differential slope, points per extra day of rest (home minus away, clipped 3-14)'}
for name, ss in (('holdout', HOLD), ('train', TRAIN), ('pooled_2016_2025', range(2016, 2026)), ('fresh_2026', [FRESH])):
    pts = [(clip(g['ctx']['home']['rest']) - clip(g['ctx']['away']['rest']), g['res'], g['season'])
           for g in games if g['ctx'] and g['season'] in ss]
    def slope(pp):
        xm = mean([p[0] for p in pp]); ym = mean([p[1] for p in pp])
        den = sum((p[0] - xm) ** 2 for p in pp)
        return sum((p[0] - xm) * (p[1] - ym) for p in pp) / den if den else 0
    entry = {'n': len(pts), 'slope': round(slope(pts), 3) if pts else None,
             'n_nonzero_diff': sum(1 for p in pts if p[0] != 0)}
    if name == 'holdout':
        sl = []
        for _ in range(2000):
            ks = [random.choice(list(ss)) for _ in ss]
            pp = [p for k in ks for p in pts if p[2] == k]
            sl.append(slope(pp))
        sl.sort(); entry['ci95'] = [round(sl[50], 3), round(sl[1949], 3)]
        obs = abs(entry['slope']); cnt = 0; ys = [p[1] for p in pts]
        for _ in range(2000):
            random.shuffle(ys)
            cnt += abs(slope([(p[0], y, p[2]) for p, y in zip(pts, ys)])) >= obs
        entry['p'] = round((cnt + 1) / 2001, 4)
    c3r[name] = entry
R['C3'] = c3r

# Benjamini-Hochberg across C1-C5 holdout p-values, plus the practical threshold
ps = {k: R[k]['holdout'].get('p', 1.0) for k in ('C1', 'C2', 'C3', 'C4', 'C5')}
order = sorted(ps, key=ps.get); m = len(order); passed = set()
for i, k in enumerate(order, 1):
    if ps[k] <= 0.05 * i / m:
        passed = set(order[:i])
for k in ps:
    eff = R[k]['holdout'].get('slope' if k == 'C3' else 'mean')
    big = eff is not None and abs(eff) >= (0.3 if k == 'C3' else 1.5)
    R[k]['verdict'] = 'supported' if k in passed and big else (
        'statistically detectable but below the practical threshold' if k in passed else 'inconclusive at this power')

# C6: home environment by season
c6 = {}
for s in range(2016, 2027):
    v = [g['res'] for g in games if g['season'] == s and not g['neutral']]
    n_ = [g['res'] for g in games if g['season'] == s and g['neutral']]
    if v:
        c6[str(s)] = {'home_games': len(v), 'mean_home_residual': round(mean(v), 2),
                      'ci95': boot(v, list(range(len(v)))), 'neutral_games': len(n_),
                      'mean_neutral_residual': round(mean(n_), 2) if n_ else None}
other = [g['res'] for g in games if not g['neutral'] and g['season'] != 2020 and g['season'] <= 2025]
y2020 = [g['res'] for g in games if not g['neutral'] and g['season'] == 2020]
c6['2020_minus_other_2016_2025'] = round(mean(y2020) - mean(other), 2)
R['C6'] = {'label': 'home residual beyond the constant 3-point home term, by season; 2020 natural experiment',
           'by_season': c6}
R['games'] = {'total': len(games), 'with_context': sum(g['ctx'] is not None for g in games)}
OUT.parent.mkdir(parents=True, exist_ok=True)
json.dump(R, open(OUT, 'w'), indent=1)
for k in ('C1', 'C2', 'C3', 'C4', 'C5'):
    print(k, R[k]['label'], '|', R[k]['holdout'], '| pooled', R[k]['pooled_2016_2025'], '| 2026', R[k]['fresh_2026'], '|', R[k]['verdict'])
print('C6', json.dumps(c6))
print(R['games'], R['gap_model'])
