"""Empirical coverage of the +/-20 point '80%' margin band. Two independent checks:
(1) rating-gap model fit 2016-2021, residuals on 2022-2025 and 2026 (all FBS-v-FBS games with a gap);
(2) the incumbent's authentic pregame archive (source generated_before_kickoff), 2026 FBS-v-FBS completed games."""
import gzip, json, math, sys
from collections import defaultdict
from pathlib import Path
R = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[3]
OUT = sys.argv[2] if len(sys.argv) > 2 else str(R / "research/v10/matchup/margin-coverage-results.json")
feats = json.load(gzip.open(R/'research/v8/challenger-features.json.gz'))['records']
meta = {}
for s in range(2016, 2027):
    p = R/f'research/v8/team-games/{s}.json.gz'
    if p.exists():
        for r in json.load(gzip.open(p))['rows']:
            meta.setdefault(str(r['game_id']), r)
gs = [f for f in feats if f['x'].get('gap') is not None and f.get('margin') is not None]
tr = [g for g in gs if g['season'] <= 2021]
mx = sum(g['x']['gap'] for g in tr)/len(tr); my = sum(g['margin'] for g in tr)/len(tr)
b = sum((g['x']['gap']-mx)*(g['margin']-my) for g in tr)/sum((g['x']['gap']-mx)**2 for g in tr); a = my-b*mx
def gtype(gid):
    m = meta.get(str(gid))
    if not m: return 'unknown'
    if m.get('season_type') == 'postseason': return 'postseason'
    if m.get('site') == 'neutral': return 'neutral regular'
    return 'conference' if m.get('team_conf') and m.get('team_conf') == m.get('opp_conf') else 'non-conference'
def tier(pred, sd=15.79):
    p = 0.5*(1+math.erf(abs(pred)/(sd*math.sqrt(2))))
    return '50-60%' if p < .6 else '60-75%' if p < .75 else '75-90%' if p < .9 else '90%+'
def summarize(rows):
    n = len(rows)
    if not n: return None
    abs_r = sorted(abs(r) for r in rows)
    q80 = abs_r[min(n-1, int(math.ceil(0.8*n))-1)]
    inside = sum(x <= 20 for x in abs_r)/n
    se = math.sqrt(inside*(1-inside)/n)
    return {'n': n, 'within_20': round(inside, 3), 'ci95': [round(inside-1.96*se, 3), round(inside+1.96*se, 3)], 'half_width_80': round(q80, 1)}
def breakdown(items):  # items: (res, season, type, tier)
    out = {'all': summarize([i[0] for i in items])}
    for idx, name in ((1, 'season'), (2, 'game_type'), (3, 'favorite_tier')):
        g = defaultdict(list)
        for i in items: g[i[idx]].append(i[0])
        out[name] = {str(k): summarize(v) for k, v in sorted(g.items())}
    return out
gap_items = [(g['margin']-(a+b*g['x']['gap']), g['season'], gtype(g['game_id']), tier(a+b*g['x']['gap'])) for g in gs if g['season'] >= 2022]
# incumbent authentic archive
arc = json.load(open(R/'data/pregame-2026-history.json'))
rows26 = json.load(gzip.open(R/'research/v8/team-games/2026.json.gz'))['rows']
res = {}
for r in rows26:
    if r['team_fbs'] and r['opp_fbs'] and r['pf'] is not None:
        res[str(r['game_id'])] = (r['team'], r['pf']-r['pa'])
inc_items = []
for gid, f in arc.items():
    if f.get('source') != 'generated_before_kickoff' or str(gid) not in res: continue
    team, m = res[str(gid)]
    home_margin = m if team == f['home'] else -m
    inc_items.append((home_margin-f['home_margin'], 2026, gtype(gid), tier(f['home_margin'])))
out = {'gap_model': {'fit': 'margin = %.2f + %.3f*gap (2016-2021)' % (a, b), **breakdown(gap_items)},
       'incumbent_archive_2026': {'note': 'authentic pregame forecasts (generated_before_kickoff), FBS-v-FBS with final scores', **breakdown(inc_items)}}
json.dump(out, open(OUT, 'w'), indent=1)
for k in out:
    o = out[k]; print('==', k, o['all'])
    for sec in ('season', 'game_type', 'favorite_tier'):
        for kk, v in o[sec].items(): print('  ', sec, kk, v)
