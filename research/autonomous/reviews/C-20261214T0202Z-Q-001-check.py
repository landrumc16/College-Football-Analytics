"""Independent review checks for C-20261214T0202Z-Q-001 (research desk B, 2026-12-14).

Imports the finding's own loaders (re-used, not rewritten) and adds checks the finding did not run:
  1. team-clustered bootstrap (pairs from one team are not independent);
  2. an empirical noise test: random split-halves of each team-season's close games, compared with the analytic
     pooled-variance prediction of the half-to-half difference variance;
  3. coaching lookup miss rate (alias mismatches silently drop pairs);
  4. heterogeneity of within-team-season variance (does the pooled variance fit high-run teams?).
Run from repo root: python3 -I research/autonomous/reviews/C-20261214T0202Z-Q-001-check.py
"""
import importlib.util, json, random, statistics as st
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location('q', ROOT / 'research/autonomous/work/C-20261214T0202Z-Q-001/stability.py')
q = importlib.util.module_from_spec(spec); spec.loader.exec_module(q)
rng = random.Random(20261214)

ts, coach = q.load_games(), q.load_coaching()
resid = []
for rows in ts.values():
    c = [x for x, cl in rows if cl]
    if len(c) >= 2:
        m = st.mean(c); resid += [(x - m) ** 2 * len(c) / (len(c) - 1) for x in c]
within_var = st.mean(resid)

def season(key):
    rows = ts.get(key) or []; c = [x for x, cl in rows if cl]
    return {'all': st.mean(x for x, _ in rows) if rows else None, 'close': st.mean(c) if c else None, 'n_close': len(c)}

pairs, miss = [], 0
cand = 0
for (team, s) in ts:
    if s + 1 not in q.SEASONS or (team, s + 1) not in ts: continue
    a, b = season((team, s)), season((team, s + 1))
    if a['n_close'] < 3 or b['n_close'] < 3: continue
    cand += 1
    if (team, s) not in coach or (team, s + 1) not in coach: miss += 1; continue
    ua, _ = coach[(team, s)]; ub, same = coach[(team, s + 1)]
    if ua and ub and same: pairs.append((team, a, b))

def rc(p): return q.r([a['close'] for _, a, _ in p], [b['close'] for _, _, b in p])
def ns(p):
    exp = st.mean(within_var / a['n_close'] + within_var / b['n_close'] for _, a, b in p)
    return exp / st.variance([b['close'] - a['close'] for _, a, b in p])
def adv(p):
    return q.r([a['all'] for _, a, _ in p], [b['close'] for _, _, b in p]) - rc(p)

teams = sorted({t for t, _, _ in pairs}); by = {t: [x for x in pairs if x[0] == t] for t in teams}
def cboot(fn, reps=2000):
    v = sorted(fn([x for t in rng.choices(teams, k=len(teams)) for x in by[t]]) for _ in range(reps))
    return [round(v[int(.025 * reps)], 3), round(v[int(.975 * reps)], 3)]

# empirical split-half: team-seasons with >=6 close games, random halves
obs, pred = [], []
for rows in ts.values():
    c = [x for x, cl in rows if cl]
    if len(c) < 6: continue
    c = c[:]; rng.shuffle(c); h = len(c) // 2; A, B = c[:h], c[h:2 * h]
    obs.append(st.mean(A) - st.mean(B)); pred.append(2 * within_var / h)
split = {'team_seasons': len(obs), 'observed_var_half_diff': st.variance(obs), 'analytic_pred_mean': st.mean(pred)}
split['ratio_observed_over_predicted'] = round(split['observed_var_half_diff'] / split['analytic_pred_mean'], 3)

# heterogeneity: within-season close-game variance vs the team's all-game run share (top vs bottom quartile)
het = []
for rows in ts.values():
    c = [x for x, cl in rows if cl]
    if len(c) >= 4: het.append((st.mean(x for x, _ in rows), st.variance(c)))
het.sort(); k = len(het) // 4
hetero = {'team_seasons': len(het), 'sd_pp_lowest_run_quartile': round(100 * st.mean(v for _, v in het[:k]) ** .5, 2),
          'sd_pp_highest_run_quartile': round(100 * st.mean(v for _, v in het[-k:]) ** .5, 2)}

out = {'same_coach_pairs': len(pairs), 'distinct_teams': len(teams), 'candidate_pairs': cand, 'coach_lookup_misses': miss,
       'r_close': round(rc(pairs), 3), 'cluster_ci95_r_close': cboot(rc),
       'noise_share': round(ns(pairs), 3), 'cluster_ci95_noise_share': cboot(ns),
       'advantage_all_minus_close': round(adv(pairs), 3), 'cluster_ci95_advantage': cboot(adv),
       'empirical_split_half': {k: round(v, 5) if isinstance(v, float) else v for k, v in split.items()},
       'variance_heterogeneity': hetero}
(Path(__file__).with_suffix('.json')).write_text(json.dumps(out, indent=1) + '\n')
print(json.dumps(out, indent=1))
