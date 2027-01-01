"""Research laboratory runner (Version 10, V10-5.2). Runs registered studies from retained data, writes one result file
per study with the exact data receipts and registration hash, and publishes the app summary.

  python -m cfb_analytics.lab.runner run [R1 R2 ...]     # run studies, write research/v10/studies and the publication
  python -m cfb_analytics.lab.runner check               # CI: re-run every study and require identical results
  python -m cfb_analytics.lab.runner agenda [--execute]  # refresh the continuing agenda (optionally run within budget)
  python -m cfb_analytics.lab.runner quality             # data-quality exposure of every study (lab/data_quality.py)

Results are deterministic (fixed seed, no clock, no network), so `check` proves reproducibility rather than asserting it.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

from . import data as D
from . import studies as S

ROOT = D.ROOT
REGISTRY = ROOT / 'operations' / 'research-registry.json'
OUT = ROOT / 'research' / 'v10' / 'studies'
PUBLIC = ROOT / 'web' / 'public' / 'v10-research.json'


def registry():
    return json.loads(REGISTRY.read_text())


# What each conclusion may be called (owner safeguard, 2026-12-03): reused-holdout support is never independent confirmation.
EVIDENCE_LEVELS = {'supported': 'supported historical finding (reused 2022-2025 holdout; not independently confirmed)',
                   'confirmed': 'independently confirmed (frozen design, fresh season)',
                   'not supported': 'null result', 'inconclusive': 'inconclusive', 'descriptive': 'descriptive observation',
                   'awaiting data': 'not yet tested', 'not run': 'not yet tested'}


def _hash(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def _clean(value):
    """Round floats so results are stable, readable and comparable byte for byte."""
    if isinstance(value, float):
        return round(value, 5)
    if isinstance(value, dict):
        return {str(k): _clean(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_clean(v) for v in value]
    return value


def run_study(reg):
    D.reset_receipts()
    result = S.STUDIES[reg['id']](reg)
    return _clean({'id': reg['id'], 'title': reg['title'], 'kind': reg['kind'], 'registration_sha256': _hash(reg),
                   'data_receipts': D.receipts(), 'holdout_status': registry()['protocol']['holdout_status']
                   if reg['kind'] == 'confirmatory' else None, **result})


def run(ids=None, write=True):
    reg = registry()
    chosen = [s for s in reg['studies'] if not ids or s['id'] in ids]
    results = {s['id']: run_study(s) for s in chosen}
    if write:
        OUT.mkdir(parents=True, exist_ok=True)
        for k, r in results.items():
            (OUT / f'{k}.json').write_text(json.dumps(r, indent=1, ensure_ascii=False) + '\n')
        publish(reg)
    return results


def load_results():
    return {p.stem: json.loads(p.read_text()) for p in sorted(OUT.glob('R*.json'))}


def data_quality_notes():
    """The material data-quality limitation of each exposed study (lab/data_quality.py), stated wherever its conclusion
    is published. Read from the committed exposure review and sensitivity versions; nothing is recomputed here."""
    path = ROOT / 'research' / 'v10' / 'data-quality-exposure.json'
    if not path.exists():
        return {}
    notes = {}
    for s in json.loads(path.read_text())['studies']:
        if not s['material']:
            continue
        text = (f"Data quality: {s['material_size_team_games']:,} of {s['team_games']:,} team-games "
                f"({s['material_size_share']:.1%}) carry a material-size record discrepancy in the measures this study uses.")
        sens = s.get('sensitivity')
        if sens:
            version = json.loads((ROOT / sens['file']).read_text())
            text += (f" Re-run without the {sens['rows_excluded']:,} affected games: the conclusion "
                     f"{'changes' if sens['conclusion_changed'] else 'holds'}")
            text += (f"; the detail changes ({version['finding']})" if sens['finding_changed'] else '') + '.'
            text += ' Fewer games lower statistical power, so this shows sensitivity, not error.'
        notes[s['id']] = [text]
    return notes


def publish(reg=None):
    """App summary for Research -> Historical Research: every registered study, its verdict and evidence, null results
    included, plus the agenda. Built only from committed result files."""
    from . import agenda
    reg = reg or registry()
    results = load_results()
    quality = data_quality_notes()
    rows = []
    for s in reg['studies']:
        r = results.get(s['id'])
        rows.append({'id': s['id'], 'title': s['title'], 'question': s['question'], 'hypothesis': s['hypothesis'],
                     'kind': s['kind'], 'decision_rule': s['decision_rule'], 'baseline': s['baseline'],
                     'conclusion': r['conclusion'] if r else 'not run', 'finding': r['finding'] if r else '',
                     'alternatives': r.get('alternatives', []) if r else [], 'limitations': s['limitations'] + quality.get(s['id'], []),
                     'next_research': r.get('next_research', []) if r else [], 'data': s['data'],
                     'holdout_status': r.get('holdout_status') if r else None,
                     'evidence_level': EVIDENCE_LEVELS.get(r['conclusion'] if r else 'not run'), 'table': summary_table(s['id'], r) if r else None})
    counts = {}
    for row in rows:
        counts[row['conclusion']] = counts.get(row['conclusion'], 0) + 1
    payload = {'schema': 'v10-research/1', 'protocol': reg['protocol'], 'holdout_ledger': reg['holdout_ledger'],
               'studies': rows, 'counts': counts, 'completed': sum(1 for r in rows if r['conclusion'] not in ('not run', 'awaiting data')),
               'agenda': agenda.public(reg)}
    PUBLIC.write_text(json.dumps(payload, indent=1, ensure_ascii=False) + '\n')
    return payload


def _pct(x):
    return None if x is None else round(100 * x, 1)


def summary_table(sid, r):
    """A compact table per study for the app ({columns, rows}); detail stays in the result file."""
    if sid == 'R2':
        return {'columns': ['Measure', 'RMSE Gain (pts)', 'Adds Value', 'Replicated 2026'],
                'rows': [[m['measure'], m['rmse_gain_points'], 'Yes' if m['adds_value'] else 'No',
                          'Yes' if m['replicated_2026'] else 'No'] for m in r['measures']]}
    if sid == 'R3':
        return {'columns': ['Favorite Probability', 'Games', 'Upset Rate %', 'Stated %'],
                'rows': [[t['favorite_probability'], t['games'], _pct(t['upset_rate']), _pct(t['expected_rate'])] for t in r['tiers']]}
    if sid == 'R5':
        return {'columns': ['Measure', 'Team-Seasons', 'Half-to-Half Correlation', '95% Interval'],
                'rows': [[k, v['team_seasons'], v['first_to_second_half_correlation'], f"{v['ci95'][0]:.2f} to {v['ci95'][1]:.2f}"]
                         for k, v in r['persistence'].items()]}
    if sid == 'R6':
        return {'columns': ['Mismatch', 'RMSE Gain (pts)', 'Explains Margin'],
                'rows': [[m['interaction'], m['rmse_gain_points'], 'Yes' if m['explains_margin'] else 'No'] for m in r['interactions']]}
    if sid == 'R10':
        return {'columns': ['Season', 'Games', 'Home Edge (pts)'],
                'rows': [[b['season'], b['games'], b['home_edge_points']] for b in r['by_season']]}
    if sid == 'R12':
        return {'columns': ['Rank Tier', 'Result', 'Opponent', 'Cases', 'Avg. Places Gained'],
                'rows': [[t['rank_tier'], t['result'], t['opponent'], t['cases'], t['mean_places_gained']] for t in r['table']]}
    return None


def check():
    """Re-run every study and compare with the committed results. Returns the list of differing study ids."""
    committed = load_results()
    fresh = run(write=False)
    return sorted(k for k in set(committed) | set(fresh) if committed.get(k) != fresh.get(k))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('command', choices=['run', 'check', 'agenda', 'publish', 'quality'])
    ap.add_argument('ids', nargs='*')
    ap.add_argument('--execute', action='store_true')
    ap.add_argument('--library', help='quality: file materially exposed studies in this library findings ledger')
    args = ap.parse_args(argv)
    if args.command == 'run':
        for k, r in run(args.ids or None).items():
            print(f"{k}: {r['conclusion']}")
        return 0
    if args.command == 'publish':
        publish()
        return 0
    if args.command == 'quality':
        from . import data_quality
        out = data_quality.write()
        if args.library:
            data_quality.register(out, args.library)
        print(f"data-quality exposure: materially exposed {', '.join(out['material']) or 'none'}")
        for s in out['studies']:
            if 'sensitivity' in s:
                print(f"  {s['id']}: sensitivity re-run without {s['sensitivity']['rows_excluded']} games; conclusion "
                      f"{'changed' if s['sensitivity']['conclusion_changed'] else 'unchanged'}, detail "
                      f"{'changed' if s['sensitivity']['finding_changed'] else 'unchanged'}")
        return 0
    if args.command == 'check':
        bad = check()
        print('reproduced: all studies identical' if not bad else f'NOT reproduced: {", ".join(bad)}')
        return 1 if bad else 0
    from . import agenda
    report = agenda.refresh(execute_items=args.execute)
    print(json.dumps(report, indent=1))
    publish()
    return 0


if __name__ == '__main__':
    sys.exit(main())
