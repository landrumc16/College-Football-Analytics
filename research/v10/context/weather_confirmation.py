"""Independent confirmation of weather-extreme hypotheses X1-X3, plus labelled descriptive follow-ups.

X1-X3 were registered in matchup-dynamics-preregistration.md (eff88352) before any 2025-2026 weather was acquired.
Confirmation sample: 2025-2026 open-air home games with GHCNh kickoff windows (weather-windows-2025-2026.json).
Descriptive section (no test, no claim): dose-response, unit effects, game progression and style interactions pooled over
2016-2026 (ISD-Lite 2016-2024, GHCNh 2025-2026). Writes weather-confirmation-results.json.
Usage: weather_confirmation.py <isd-lite directory>
"""
import json, math, sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import environment_components as ec  # noqa: E402
import matchup_dynamics as md  # noqa: E402

CONF = (2025, 2026)


def heavy(w):
    return None if w['precip'] is None else (1 if w['precip'] >= 5 else (0 if w['precip'] == 0 else None))


def strong(w):
    return None if w['wind'] is None else int(w['wind'] >= 8)


def main(lite):
    G = md.build(lite)
    win = json.loads((HERE / 'weather-windows-2025-2026.json').read_text())['games']
    V = json.loads((HERE / 'venue-proxies.json').read_text())
    for x in G:
        if x['wx'] is None and x['home_site'] and not x['roof'] and x['home'] in V['teams']:
            if x['season'] >= 2025:
                x['wx'] = (win.get(x['game_id']) or {}).get('window')
            elif x['season'] >= 2021:
                x['wx'] = ec.isd_window(lite, V['teams'][x['home']]['station'], ec.iso(x['date']))
    # sacks and turnovers residuals from the components builder (home-venue games with gap records)
    E = {e['game_id']: e for e in ec.build(lite)}
    C = md.terciles(G)
    conf = [x for x in G if x['wx'] and not x['roof'] and CONF[0] <= x['season'] <= CONF[1]]
    pass_items = lambda g, f: [(f(x['wx']), s['res']['pass_sr']) for x in g if f(x['wx']) is not None for s in x['sides'].values() if s['res']['pass_sr'] is not None]

    def x3(g):
        out = []
        for x in g:
            h = heavy(x['wx'])
            if h is None:
                continue
            c = C[x['season']]['o_run_share']
            for s in x['sides'].values():
                rs = s['prof']['run_share']
                if rs is None or s['res']['ppd'] is None or c[0] <= rs < c[2]:
                    continue
                out.append(((h, int(rs < c[0])), s['res']['ppd']))
        return out
    tests = {
        'X1_total': (md.contrast, lambda g: [(heavy(x['wx']), x['total_res']) for x in g if heavy(x['wx']) is not None], -1, 3.0),
        'X1_dropback': (md.contrast, lambda g: pass_items(g, heavy), -1, 0.03),
        'X2_total': (md.contrast, lambda g: [(strong(x['wx']), x['total_res']) for x in g if strong(x['wx']) is not None], -1, 3.0),
        'X2_dropback': (md.contrast, lambda g: pass_items(g, strong), -1, 0.015),
        'X3_style_heavy_rain': (md.did, x3, -1, 0.2),
    }
    res = {}
    for k, (fn, items, sign, thr) in tests.items():
        it = items(conf)
        r = md.summarize(fn, it, sign, thr)
        r['n_extreme'] = sum(1 for g_, _ in it if (g_ == 1 if not isinstance(g_, tuple) else g_[0] == 1))
        res[k] = r
    ps = sorted((v['p'], k) for k, v in res.items() if v.get('p') is not None)
    passed, m = set(), len(ps)
    for i, (p, k) in enumerate(ps, 1):
        if p <= 0.05 * i / m:
            passed = {kk for _, kk in ps[:i]}
    for k, v in res.items():
        e = v.get('estimate')
        v['bh_pass'] = k in passed
        v['sign_as_predicted'] = e is not None and e * v['predicted_sign'] > 0
        v['verdict'] = 'confirmed' if v['sign_as_predicted'] and abs(e) >= v['threshold'] and k in passed else (
            'consistent (not confirmed)' if v['sign_as_predicted'] else 'not consistent')

    # ---- descriptive (all weather years; already-used samples; no claims) ----
    allw = [x for x in G if x['wx'] and not x['roof']]
    bins = {'wind m/s': (lambda w: w['wind'], [0, 2, 4, 6, 8, 10, 99]),
            'precip mm (4 h)': (lambda w: w['precip'], [-0.1, 0, 1, 5, 15, 999]),
            'tmin C': (lambda w: w['tmin'], [-99, -5, 0, 5, 10, 20, 99]),
            'tmax C': (lambda w: w['tmax'], [-99, 25, 30, 33, 99])}
    dose = {}
    for name, (f, edges) in bins.items():
        rows = []
        for lo, hi in zip(edges, edges[1:]):
            g = [x for x in allw if f(x['wx']) is not None and lo < f(x['wx']) <= hi]
            if not g:
                continue
            sv = lambda u: md.mean([s['res'][u] for x in g for s in x['sides'].values() if s['res'][u] is not None])
            late = [s['late_minus_all'] for x in g for s in x['sides'].values() if s['late_minus_all'] is not None]
            un = defaultdict(list)
            for x in g:
                e = E.get(x['game_id'])
                if e:
                    for s in e['off'].values():
                        for u in ('sack', 'to'):
                            if s[u] is not None:
                                un[u].append(s[u])
            rows.append({'range': f'({lo}, {hi}]', 'games': len(g), 'total_res': round(md.mean([x['total_res'] for x in g]), 2),
                         'rush_sr_res': round(sv('rush_sr'), 4), 'pass_sr_res': round(sv('pass_sr'), 4), 'ppd_res': round(sv('ppd'), 3),
                         'sack_rate_res': round(md.mean(un['sack']), 4) if un['sack'] else None,
                         'turnovers_per_drive_res': round(md.mean(un['to']), 4) if un['to'] else None,
                         'close_late_minus_all': round(md.mean(late), 4) if late else None, 'n_late': len(late)})
        dose[name] = rows
    style = {}
    for cname, cf in (('heavy precip', heavy), ('strong wind', strong)):
        out = {}
        for lab, pick in (('run-oriented', lambda rs, c: rs >= c[2]), ('balanced', lambda rs, c: c[0] <= rs < c[2]), ('pass-oriented', lambda rs, c: rs < c[0])):
            vals = defaultdict(list)
            for x in allw:
                k = cf(x['wx'])
                if k is None:
                    continue
                c = C[x['season']]['o_run_share']
                for s in x['sides'].values():
                    if s['prof']['run_share'] is not None and pick(s['prof']['run_share'], c):
                        for u in ('rush_sr', 'pass_sr', 'ppd'):
                            if s['res'][u] is not None:
                                vals[(k, u)].append(s['res'][u])
            out[lab] = {u: {'extreme': round(md.mean(vals[(1, u)]), 4) if vals[(1, u)] else None, 'ordinary': round(md.mean(vals[(0, u)]), 4),
                            'n_extreme_sides': len(vals[(1, u)])} for u in ('rush_sr', 'pass_sr', 'ppd')}
        style[cname] = out
    doc = {'kind': 'weather_confirmation_results', 'registered': 'matchup-dynamics-preregistration.md (eff88352)',
           'confirmation_sample': {'seasons': list(CONF), 'games_with_window': len(conf),
                                   'heavy_precip_games': sum(1 for x in conf if heavy(x['wx']) == 1),
                                   'strong_wind_games': sum(1 for x in conf if strong(x['wx']) == 1)},
           'confirmatory': res,
           'descriptive_all_years': {'note': 'Pooled 2016-2026; includes samples already used (W1-W6, exploratory X). Description only.',
                                     'games': len(allw), 'dose_response': dose, 'style_by_condition': style}}
    (HERE / 'weather-confirmation-results.json').write_text(json.dumps(doc, indent=1) + '\n')
    print(json.dumps(doc['confirmation_sample']))
    for k, v in res.items():
        print(k, v.get('n'), v.get('n_extreme'), v.get('estimate'), v.get('ci95'), v.get('p'), v['verdict'])


if __name__ == '__main__':
    main(sys.argv[1])
