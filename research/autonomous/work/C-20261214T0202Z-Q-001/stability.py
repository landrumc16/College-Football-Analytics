"""Q-001: season-to-season stability of close-game run share under an unchanged head coach.

Preregistered in preregistration.md (same folder) before results. Descriptive/statistical; no API calls.
Excludes postseason games (R-POST) and all of 2025 (R-2025-W6-14). Run from the repository root:
    python3 -I research/autonomous/work/C-20261214T0210Z-Q-001/stability.py
"""
import gzip, json, random, statistics as st
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent / 'stability.json'
ALIAS = {'App State': 'Appalachian State', 'Miami': 'Miami (FL)', 'Sam Houston': 'Sam Houston State', 'UL Monroe': 'ULM'}
SEASONS = [s for s in range(2016, 2027) if s != 2025]
random.seed(20261214)


def canon(t):
    return ALIAS.get(t, t)


def load_games():
    ts = {}
    for s in SEASONS:
        for g in json.load(gzip.open(ROOT / f'research/v8/team-games/{s}.json.gz'))['rows']:
            if g.get('season_type') != 'regular':
                continue
            o = g.get('off') or {}
            n = (o.get('rush') or 0) + (o.get('db') or 0)
            if not (g.get('team_fbs') and g.get('opp_fbs') and g.get('has_plays')) or n < 30:
                continue
            close = abs(g['pf'] - g['pa']) <= 8
            ts.setdefault((canon(g['team']), s), []).append((o['rush'] / n, close))
    return ts


def load_coaching():
    out = {}
    for r in json.load(gzip.open(ROOT / 'research/v6/foundation.json.gz'))['team_seasons']:
        c = r.get('coaching') or {}
        out[(canon(r['team']), r['season'])] = (c.get('unambiguous_dominant_coach'), c.get('same_dominant_coach_as_prior_season'))
    return out


def r(xs, ys):
    mx, my = st.mean(xs), st.mean(ys)
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    return num / (sum((x - mx) ** 2 for x in xs) * sum((y - my) ** 2 for y in ys)) ** .5


def boot(pairs, fn, reps=2000):
    vals = sorted(fn(random.choices(pairs, k=len(pairs))) for _ in range(reps))
    return [round(vals[int(.025 * reps)], 3), round(vals[int(.975 * reps)], 3)]


def main():
    ts, coach = load_games(), load_coaching()
    # pooled within-team-season variance of close-game run share (game level)
    resid = []
    for rows in ts.values():
        c = [x for x, cl in rows if cl]
        if len(c) >= 2:
            m = st.mean(c)
            resid += [(x - m) ** 2 * len(c) / (len(c) - 1) for x in c]
    within_var = st.mean(resid)

    def season(key):
        rows = ts.get(key) or []
        c = [x for x, cl in rows if cl]
        return {'all': st.mean(x for x, _ in rows) if rows else None, 'close': st.mean(c) if c else None, 'n_close': len(c)}

    groups = {'same_coach': [], 'changed_coach': []}
    for (team, s) in ts:
        if s + 1 not in SEASONS or (team, s + 1) not in ts:
            continue
        a, b = season((team, s)), season((team, s + 1))
        if a['n_close'] < 3 or b['n_close'] < 3:
            continue
        ua, _ = coach.get((team, s), (None, None))
        ub, same = coach.get((team, s + 1), (None, None))
        if not (ua and ub) or same is None:
            continue
        groups['same_coach' if same else 'changed_coach'].append((a, b))

    def noise_share(pairs):
        exp = st.mean(within_var / a['n_close'] + within_var / b['n_close'] for a, b in pairs)
        return exp / st.variance([b['close'] - a['close'] for a, b in pairs])

    def stats(pairs):
        rc = lambda p: r([a['close'] for a, _ in p], [b['close'] for _, b in p])
        ra = lambda p: r([a['all'] for a, _ in p], [b['all'] for _, b in p])
        rac = lambda p: r([a['all'] for a, _ in p], [b['close'] for _, b in p])
        closes = [a['close'] for a, _ in pairs] + [b['close'] for _, b in pairs]
        mean_n = st.mean([a['n_close'] for a, _ in pairs] + [b['n_close'] for _, b in pairs])
        reliability = 1 - (within_var / mean_n) / st.variance(closes)
        return {'pairs': len(pairs), 'mean_close_games_per_season': round(mean_n, 2),
                'r_close_to_close': round(rc(pairs), 3), 'ci95': boot(pairs, rc),
                'r_all_to_all': round(ra(pairs), 3), 'ci95_all': boot(pairs, ra),
                'r_all_to_next_close': round(rac(pairs), 3), 'ci95_all_to_next_close': boot(pairs, rac),
                'predictive_advantage_all_minus_close': round(rac(pairs) - rc(pairs), 3),
                'ci95_advantage': boot(pairs, lambda p: rac(p) - rc(p)),
                'noise_share_of_change_variance': round(noise_share(pairs), 3), 'ci95_noise_share': boot(pairs, noise_share),
                'single_season_reliability_close': round(reliability, 3),
                'sd_close_share_pp': round(100 * st.pstdev(closes), 2),
                'sd_change_pp': round(100 * st.stdev([b['close'] - a['close'] for a, b in pairs]), 2),
                'expected_noise_sd_change_pp': round(100 * st.mean(within_var / a['n_close'] + within_var / b['n_close'] for a, b in pairs) ** .5, 2)}

    res = {g: stats(p) for g, p in groups.items()}
    # implied true-preference correlation, corrected for attenuation by single-season reliability
    sc = res['same_coach']
    res['same_coach']['r_close_disattenuated'] = round(sc['r_close_to_close'] / sc['single_season_reliability_close'], 3)
    sc_pairs = groups['same_coach']
    rc = sc['r_close_to_close']; ns = sc['noise_share_of_change_variance']
    verdict = 'supported' if rc >= .5 and ns <= .5 else 'contradicted' if ns > .5 and rc < .5 else 'mixed'
    # post-hoc sensitivity (added after the primary result; labelled as such)
    sens = {}
    tagged = []
    for (team, s0) in ts:
        if s0 + 1 not in SEASONS or (team, s0 + 1) not in ts:
            continue
        a, b = season((team, s0)), season((team, s0 + 1))
        ua, _ = coach.get((team, s0), (None, None)); ub, same = coach.get((team, s0 + 1), (None, None))
        if a['n_close'] >= 3 and b['n_close'] >= 3 and ua and ub and same:
            tagged.append((s0, a, b))
    for name, sel in (('excluding_2020_pairs', lambda s0, a, b: s0 not in (2019, 2020)),
                      ('both_seasons_5plus_close', lambda s0, a, b: a['n_close'] >= 5 and b['n_close'] >= 5)):
        sub = [(a, b) for s0, a, b in tagged if sel(s0, a, b)]
        x = stats(sub)
        sens[name] = {k: x[k] for k in ('pairs', 'r_close_to_close', 'ci95', 'noise_share_of_change_variance',
                                         'ci95_noise_share', 'predictive_advantage_all_minus_close', 'ci95_advantage')}
    focus = {}
    for team in ('Texas Tech', 'Tennessee', 'Iowa'):
        a, b = season((team, 2024)), season((team, 2026))
        if a['n_close'] and b['n_close']:
            band = 100 * (within_var / a['n_close'] + within_var / b['n_close']) ** .5
            focus[team] = {'2024': {k: round(100 * v, 1) if k != 'n_close' else v for k, v in a.items()},
                           '2026': {k: round(100 * v, 1) if k != 'n_close' else v for k, v in b.items()},
                           'close_change_pp': round(100 * (b['close'] - a['close']), 1),
                           'noise_sd_of_change_pp': round(band, 1),
                           'change_in_noise_sds': round((b['close'] - a['close']) * 100 / band, 2),
                           'all_game_change_pp': round(100 * (b['all'] - a['all']), 1)}
    doc = {'question': 'Q-001', 'seasons': SEASONS, 'excluded': ['postseason (R-POST)', '2025 entire season (R-2025-W6-14)'],
           'within_team_season_game_sd_close_pp': round(100 * within_var ** .5, 2), 'results': res,
           'preregistered_verdict': verdict,
           'n_close_distribution_same_coach': {k: sum(1 for a, b in sc_pairs for x in (a, b) if x['n_close'] == k)
                                               for k in range(3, 13)},
           'post_hoc_sensitivity': sens, 'post_hoc_focus_2024_to_2026': focus}
    OUT.write_text(json.dumps(doc, indent=1) + '\n')
    return doc


if __name__ == '__main__':
    print(json.dumps(main(), indent=1))
