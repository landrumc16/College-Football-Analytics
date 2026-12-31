"""Data-quality exposure of every registered study (owner direction, 2026-12-31).

  python -m cfb_analytics.lab.runner quality      # write research/v10/data-quality-exposure.json

For each study: the metrics it relies on, the historical integrity findings that can distort those metrics
(`data_integrity.EFFECTS`), the affected team-games and team-seasons in the seasons it reads, the statistical
definition differences that apply, and any unresolved score conflict. A study is materially exposed when at least
1% of its team-games carry a relevant finding of material size (SEVERE), or any game it uses as a ratings input does.
Most findings are small (1,280 of 1,598 EPA findings are one play without a value), so every count is reported both
in full and at material size.

The review never changes a study's committed result (research/v10/studies/R*.json stay byte-identical, so
`runner check` still proves reproducibility). A correction, when one is needed, is a new versioned result with the
affected records excluded, registered beside the original. Findings are recorded discrepancies, not proven errors.
Deterministic: it reads only committed files and is dated by the integrity report it reads.
"""
from __future__ import annotations

import gzip
import hashlib
import json
from collections import Counter

from . import data as D
from .. import data_integrity as DI

INTEGRITY = D.ROOT / 'research' / 'retrospective' / 'data-integrity.json'
OUT = D.ROOT / 'research' / 'v10' / 'data-quality-exposure.json'
MATERIAL_SHARE = 0.01
# A finding of material size for one team-game; checks not listed are always material (whole data missing, scores).
SEVERE = {'epa_missing': lambda d: d['plays'] and (d['plays'] - d['with_epa']) / d['plays'] >= 0.05,
          'drive_points_exceed_score': lambda d: d['drive_points'] - d['final'] >= 7}
SEVERE_RULE = {'epa_missing': 'at least 5% of the team-game\'s plays without EPA',
               'drive_points_exceed_score': 'drive points exceed the final score by a touchdown or more'}


def severe(finding):
    test = SEVERE.get(finding['check'])
    return True if test is None else bool(test(finding.get('detail') or {}))

FEATURE_SEASONS = D.HISTORICAL_SEASONS + [2026]
# Metrics each study relies on, from its registered data and the features its code reads (lab/studies.py).
FEATURE_MEASURES = ['epa', 'success_rate', 'points_per_drive', 'red_zone', 'plays']
STUDY_METRICS = {
    'R1': (['epa', 'results'], 'last-four-game EPA trend beside the rating gap'),
    'R2': (FEATURE_MEASURES + ['results'], 'opponent-adjusted EPA, success rate, points per drive, red zone, sacks'),
    'R3': (FEATURE_MEASURES + ['results'], 'underdog traits from the adjusted measures'),
    'R4': (['epa', 'results'], 'mid-season adjusted EPA units and AP finish'),
    'R5': (['results'], 'turnover margin and close-game records'),
    'R6': (['epa', 'success_rate', 'plays', 'results'], 'pass and rush vulnerability interactions'),
    'R7': (['results'], 'team-season records'),
    'R8': (['results'], 'team-season records'),
    'R9': (['results'], 'rating-gap probabilities against outcomes'),
    'R10': (['results'], 'margins by site'),
    'R11': (['results'], 'preseason AP rank against records'),
    'R12': (['results'], 'AP movement against results'),
    'R13': (['results'], 'model and closing-line margins'),
    'R14': (['results'], 'returning production against records'),
    'R15': (FEATURE_MEASURES + ['results'], 'combined adjusted measures (prospective, 2027 rows)'),
}
RECORD_STUDIES = {'R7', 'R8', 'R11', 'R14'}          # read season records only (2016-2025)
DEFINITIONS = {'plays': ['plays'], 'red_zone': ['red_zone'], 'success_rate': ['rushing_attempts'],
               'epa': ['sacks']}


def team_game_totals(seasons):
    total = {}
    for season in seasons:
        path = D.TEAM_GAMES / f'{season}.json.gz'
        total[season] = len(json.loads(gzip.decompress(path.read_bytes()))['rows']) if path.exists() else 0
    return total


def exposure(registry, doc, totals):
    findings = doc.get('findings', [])
    conflicts = [f for f in findings if f['check'] == 'independent_final_conflict']
    out = []
    for study in registry['studies']:
        metrics, reads = STUDY_METRICS.get(study['id'], (['results'], 'not mapped'))
        seasons = D.HISTORICAL_SEASONS if study['id'] in RECORD_STUDIES else FEATURE_SEASONS
        checks = sorted({c for m in metrics for c in DI.limitations(m, {'findings': []})['checks']})
        hits = [f for f in findings if f['check'] in checks and f.get('season') in seasons]
        games = {(f['season'], str(f['game_id']), f.get('team')) for f in hits}
        heavy = [f for f in hits if severe(f)]
        severe_games = {(f['season'], str(f['game_id']), f.get('team')) for f in heavy}
        team_seasons = {(s, t) for s, _, t in severe_games}
        total = sum(totals.get(s, 0) for s in seasons)
        share = round(len(games) / total, 5) if total else 0.0
        severe_share = round(len(severe_games) / total, 5) if total else 0.0
        ratings_inputs = sorted({c for c in checks if DI.CHECKS[c][1] and any(f['check'] == c for f in hits)})
        material = severe_share >= MATERIAL_SHARE or bool(ratings_inputs)
        out.append({
            'id': study['id'], 'title': study['title'], 'reads': reads, 'metrics': metrics, 'seasons': [seasons[0], seasons[-1]],
            'checks': checks, 'affected_team_games': len(games), 'team_games': total, 'affected_share': share,
            'material_size_team_games': len(severe_games), 'material_size_share': severe_share,
            'material_size_team_seasons': len(team_seasons),
            'by_check': dict(sorted(Counter(f['check'] for f in hits).items())),
            'material_size_by_check': dict(sorted(Counter(f['check'] for f in heavy).items())),
            'material_size_by_season': {str(k): v for k, v in sorted(Counter(s for s, _, _ in severe_games).items())},
            'definition_differences': sorted({d for m in metrics for d in DEFINITIONS.get(m, [])}),
            'unresolved_conflicts': len(conflicts) if 'results' in metrics else 0,
            'ratings_input_findings': ratings_inputs,
            'material': material,
            'action': ('sensitivity re-run excluding the affected team-games, registered as a new version beside the '
                       'original result' if material else 'none: exposure below the materiality threshold'),
        })
    return out


def build():
    doc = json.loads(INTEGRITY.read_text())
    registry = json.loads((D.ROOT / 'operations' / 'research-registry.json').read_text())
    studies = exposure(registry, doc, team_game_totals(FEATURE_SEASONS))
    return {'schema': 'v10-data-quality-exposure/1', 'integrity_report': str(INTEGRITY.relative_to(D.ROOT)),
            'integrity_sha256': hashlib.sha256(INTEGRITY.read_bytes()).hexdigest(),
            'integrity_generated_at': doc['generated_at'], 'material_share': MATERIAL_SHARE, 'material_size': SEVERE_RULE,
            'note': 'Recorded discrepancies, not proven errors. Committed study results are unchanged; corrections are '
                    'new versions. Lookup per metric: data_integrity.limitations(metric, report).',
            'material': [s['id'] for s in studies if s['material']], 'studies': studies}


def write(sensitivity_runs=True):
    """Exposure of every study, plus a versioned sensitivity re-run of each materially exposed study that has run."""
    payload = build()
    if sensitivity_runs:
        done = {p.stem for p in (D.ROOT / 'research' / 'v10' / 'studies').glob('R*.json')}
        registry = {s['id']: s for s in json.loads((D.ROOT / 'operations' / 'research-registry.json').read_text())['studies']}
        runnable = [sid for sid in payload['material'] if sid in done and registry[sid]['status'] == 'registered']
        runs = write_sensitivity(runnable)
        for s in payload['studies']:
            if s['id'] in runs:
                r = runs[s['id']]
                s['sensitivity'] = {'file': f"research/v10/sensitivity/{s['id']}-data-quality-1.json",
                                    'rows_excluded': r['rows']['excluded'], 'conclusion_changed': r['conclusion_changed'],
                                    'finding_changed': r['finding_changed']}
    OUT.write_text(json.dumps(payload, indent=1, ensure_ascii=False) + '\n')
    return payload


SENSITIVITY = D.ROOT / 'research' / 'v10' / 'sensitivity'


def _finding_week(f):
    return (100 if f.get('season_type') == 'postseason' else 0) + (f.get('week') or 0)


def sensitivity(study_id, doc=None):
    """Re-run one study with every game whose pregame features rest on a material-size finding excluded: a game is
    left out when either team has such a finding in an earlier game of the season (features use only earlier games)
    or in the game itself. Returns the versioned sensitivity result; the committed original is not touched."""
    from . import runner, studies as S
    doc = doc or json.loads(INTEGRITY.read_text())
    reg = next(s for s in runner.registry()['studies'] if s['id'] == study_id)
    metrics = STUDY_METRICS[study_id][0]
    checks = {c for m in metrics for c in DI.limitations(m, {'findings': []})['checks']}
    first = {}
    for f in doc['findings']:
        if f['check'] in checks and severe(f):
            key = (f['season'], f.get('team'))
            first[key] = min(first.get(key, 999), _finding_week(f))
    original = D.features
    rows = original()
    kept = [r for r in rows if not any(first.get((r['season'], t), 999) <= r['week'] for t in (r['home'], r['away']))]
    D.features = lambda: kept
    try:
        D.reset_receipts()
        result = runner._clean(S.STUDIES[study_id](reg))
    finally:
        D.features = original
    committed = json.loads((runner.OUT / f'{study_id}.json').read_text())
    return {'schema': 'v10-study-sensitivity/1', 'study': study_id, 'version': 'data-quality-1',
            'original': f'research/v10/studies/{study_id}.json', 'original_conclusion': committed['conclusion'],
            'registration_sha256': runner._hash(reg), 'integrity_sha256': hashlib.sha256(INTEGRITY.read_bytes()).hexdigest(),
            'exclusion': 'games where either team had a material-size finding (' + '; '.join(
                f'{c}: {SEVERE_RULE.get(c, "any")}' for c in sorted(checks)) + ') in that game or an earlier one that season',
            'rows': {'all': len(rows), 'kept': len(kept), 'excluded': len(rows) - len(kept)},
            'conclusion': result['conclusion'], 'conclusion_changed': result['conclusion'] != committed['conclusion'],
            'finding_changed': result.get('finding') != committed.get('finding'),
            'original_finding': committed.get('finding'), 'finding': result.get('finding'),
            'interpretation': 'Fewer games lower statistical power, so a measure that loses support here is sensitive to '
                              'the affected records, not shown to be wrong; the original result stands as registered.',
            'result': result}


def write_sensitivity(study_ids):
    SENSITIVITY.mkdir(parents=True, exist_ok=True)
    out = {}
    for sid in study_ids:
        out[sid] = sensitivity(sid)
        (SENSITIVITY / f'{sid}-data-quality-1.json').write_text(json.dumps(out[sid], indent=1, ensure_ascii=False) + '\n')
    return out


def register(payload, ledger_path):
    """File each materially exposed study as a research finding in the library, updated in place."""
    from ..source_coverage import file_finding
    out = []
    for s in payload['studies']:
        if not s['material']:
            continue
        sens = s.get('sensitivity')
        out.append(file_finding(ledger_path, f"LAF-study-exposure-{s['id']}", payload['integrity_generated_at'], {
            'check': 'study_data_quality_exposure', 'detection_method': 'lab.data_quality', 'severity': 'medium',
            'summary': (f"{s['id']} {s['title']}: {s['material_size_team_games']} of {s['team_games']} team-games "
                        f"({s['material_size_share']:.1%}) carry a material-size finding in metrics it relies on"
                        + (f"; sensitivity re-run without {sens['rows_excluded']} games: conclusion "
                           f"{'changed' if sens['conclusion_changed'] else 'unchanged'}, detail "
                           f"{'changed' if sens['finding_changed'] else 'unchanged'}" if sens else '; not yet run')),
            'affected_records': [f"cfa:study:{s['id']}"], 'affected_count': s['material_size_team_games'],
            'affected_metrics': s['metrics'], 'root_cause': 'historical data-quality findings: ' + ', '.join(s['checks']),
            'research_effect': s['reads'],
            'evidence': {'exposure': str(OUT.relative_to(D.ROOT)), **({'sensitivity': sens['file']} if sens else {})},
            'proposed_correction': 'keep the registered result; publish the sensitivity version beside it and state '
                                   'which measures depend on the affected records'},
            category='research', status='classify', note='automated exposure review; originals unchanged'))
    return out
