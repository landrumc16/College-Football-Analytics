"""Synchronized three-model pregame retention (V10, owner instruction 2026-12-03)."""
import json
from datetime import datetime, timezone

from cfb_analytics import forecast_sync as fs, model_accountability as ma

NOW = datetime(2026, 12, 2, 18, 0, tzinfo=timezone.utc)


def _inputs(retrieved='2026-12-02T17:55:00+00:00', dual_retrieved=None, kickoff='2026-12-05T01:00:00Z'):
    report = {'season': 2026, 'retrieved_at': retrieved, 'generated_at': '2026-12-02T17:55:30+00:00',
              'model_metadata': {'model_id': 'workbook_2026_baseline'},
              'predictions': [{'game_id': 1, 'home': 'Utah', 'away': 'Texas Tech', 'home_win_probability': .57, 'home_margin': 2.5}]}
    dual = {'data_retrieved_at': dual_retrieved or retrieved, 'generated_at': '2026-12-02T17:55:40+00:00',
            'games': [{'game_id': 1, 'home': 'Utah', 'away': 'Texas Tech',
                       'standard': {'home_win_probability': .55, 'home_margin': 1.8},
                       'momentum': {'home_win_probability': .52, 'home_margin': .9}}]}
    snapshot = {'games': [{'game_id': 1, 'home': 'Utah', 'away': 'Texas Tech', 'start_date': kickoff, 'completed': False}]}
    return report, dual, snapshot


def test_one_set_per_snapshot_is_appended_and_never_rewritten(tmp_path):
    report, dual, snapshot = _inputs()
    assert fs.retain(tmp_path, report, dual, snapshot, NOW) == 1
    first = (tmp_path / '2026-1.jsonl').read_bytes()
    assert fs.retain(tmp_path, report, dual, snapshot, NOW) == 0          # same snapshot: nothing added
    later, dual2, _ = _inputs(retrieved='2026-12-03T09:00:00+00:00')
    later['generated_at'], dual2['generated_at'] = '2026-12-03T09:00:10+00:00', '2026-12-03T09:00:20+00:00'
    assert fs.retain(tmp_path, later, dual2, snapshot, datetime(2026, 12, 3, 9, 1, tzinfo=timezone.utc)) == 1
    content = (tmp_path / '2026-1.jsonl').read_bytes()
    assert content.startswith(first) and len(content.splitlines()) == 2
    row = json.loads(content.splitlines()[0])
    assert set(row['models']) == {'official', 'standard', 'momentum'}


def test_nothing_is_retained_from_mixed_snapshots_or_after_kickoff(tmp_path):
    report, dual, snapshot = _inputs(dual_retrieved='2026-12-01T10:00:00+00:00')
    assert fs.sets(report, dual, snapshot, NOW) == []                      # stale dual refresh: no mixed set
    report, dual, snapshot = _inputs(kickoff='2026-12-02T17:59:00Z')
    assert fs.sets(report, dual, snapshot, NOW) == []                      # already kicked off


def test_decision_cohort_uses_the_last_synchronized_set_before_kickoff(tmp_path):
    report, dual, snapshot = _inputs()
    fs.retain(tmp_path, report, dual, snapshot, NOW)
    later, dual2, _ = _inputs(retrieved='2026-12-04T09:00:00+00:00')
    later['generated_at'], dual2['generated_at'] = '2026-12-04T09:00:10+00:00', '2026-12-04T09:00:20+00:00'
    later['predictions'][0]['home_win_probability'] = .61
    fs.retain(tmp_path, later, dual2, snapshot, datetime(2026, 12, 4, 9, 1, tzinfo=timezone.utc))
    games = {'1': {**snapshot['games'][0], 'completed': True, 'home_score': 24, 'away_score': 20, 'week': 15}}
    rows = ma.synchronized_rows(fs.load(tmp_path), games, {'Utah', 'Texas Tech'})
    assert {r['model'] for r in rows} == {'official', 'standard', 'momentum'}
    assert next(r for r in rows if r['model'] == 'official')['p'] == .61
    assert len({r['source_retrieved_at'] for r in rows}) == 1
    comparison, common, _ = ma.compare(rows)
    assert comparison['common_games'] == 1 and common == ['1']
