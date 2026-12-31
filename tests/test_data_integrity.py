"""Automated integrity checks of the historical game records (owner direction, 2026-12-30)."""
import gzip
import json
from pathlib import Path

from cfb_analytics import data_integrity as di

ROOT = Path(__file__).resolve().parents[1]


def row(gid, team, opp, pf, pa, **off):
    base = {'plays': 60, 'ppa_n': 60, 'drive_pts': pf, 'drive_secs': 1800, 'drive_plays': 62}
    return {'season': 2026, 'game_id': gid, 'team': team, 'opp': opp, 'pf': pf, 'pa': pa, 'season_type': 'regular', 'week': 1,
            'has_plays': True, 'has_drives': True, 'off': {**base, **off}}


def checks(findings):
    return sorted((f['check'], f['team']) for f in findings)


def test_clean_rows_have_no_findings():
    assert di.check_rows([row('1', 'A', 'B', 21, 14), row('1', 'B', 'A', 14, 21)]) == []


def test_each_inconsistency_is_found_and_classified():
    rows = [row('1', 'A', 'B', 21, 14, drive_pts=28), row('1', 'B', 'A', 17, 21, ppa_n=50),
            row('2', 'C', 'D', 10, 3, drive_secs=900), row('2', 'D', 'C', 3, 10, drive_secs=900)]
    rows.append(dict(row('3', 'E', 'F', 7, 0), has_plays=False, has_drives=False))
    found = di.check_rows(rows)
    assert checks(found) == [('drive_points_exceed_score', 'A'), ('epa_missing', 'B'), ('no_drives', 'E'),
                             ('no_play_by_play', 'E'), ('possession_implausible', 'C'),
                             ('score_pair_mismatch', 'A'), ('score_pair_mismatch', 'B')]
    pair = next(f for f in found if f['check'] == 'score_pair_mismatch' and f['team'] == 'A')
    assert pair['detail'] == {'row': [21, 14], 'opponent_row': [21, 17]}
    assert di.CHECKS['score_pair_mismatch'][1] is True and di.CHECKS['drive_points_exceed_score'][1] is False


def test_raw_play_by_play_gaps_are_found_from_the_private_store(tmp_path):
    plays = [{'gameId': 9, 'offense': 'Air Force', 'playType': 'Rush', 'down': 1}] * 64 + \
            [{'gameId': 9, 'offense': 'New Mexico', 'playType': 'Pass Reception', 'down': 2}] * 55 + \
            [{'gameId': 9, 'offense': 'Air Force', 'playType': 'Penalty', 'down': 1}] * 3
    drives = [{'gameId': 9, 'offense': 'Air Force', 'plays': 76}, {'gameId': 9, 'offense': 'New Mexico', 'plays': 56}]
    (tmp_path / 'plays-seasonTyperegular-week13-year2026.json.gz').write_bytes(gzip.compress(json.dumps(plays).encode()))
    (tmp_path / 'drives-seasonTyperegular-year2026.json.gz').write_bytes(gzip.compress(json.dumps(drives).encode()))
    found = di.check_raw(2026, tmp_path)
    assert found == [{'season': 2026, 'game_id': '9', 'team': 'Air Force', 'check': 'play_by_play_gap',
                      'detail': {'drive_plays': 76, 'play_by_play_scrimmage_plays': 64}}]


def test_official_and_cfbd_conflicts_are_reported_with_their_status():
    results = {'events': [{'game_id': 7, 'home': 'Arizona', 'away': 'Duke', 'reconciliation': {'status': 'cfbd_disagrees_under_review'},
                           'independent_verification': {'home_score': 24, 'away_score': 14},
                           'competing_evidence': [{'source': 'cfbd', 'home_score': 27, 'away_score': 14}]},
                          {'game_id': 8, 'home': 'X', 'away': 'Y'}]}
    found = di.check_conflicts(results)
    assert found == [{'game_id': 7, 'team': 'Arizona', 'opponent': 'Duke', 'check': 'independent_final_conflict',
                      'detail': {'independent': [24, 14], 'cfbd': [27, 14], 'status': 'cfbd_disagrees_under_review'}}]
    doc = di.report([2026], ROOT / 'research/v8/team-games', results)
    assert doc['prediction_effect'].startswith('Ratings-input findings to review: independent_final_conflict')


def test_the_committed_historical_records_have_no_score_inconsistency():
    doc = di.report(range(2016, 2027), ROOT / 'research/v8/team-games', {})
    assert doc['summary']['score_pair_mismatch']['findings'] == 0
    assert doc['prediction_effect'] == 'No finding affects a ratings input.'
    assert set(doc['definitions']) == {'rushing_attempts', 'sacks', 'plays', 'red_zone'}
    committed = json.loads((ROOT / 'research/retrospective/data-integrity.json').read_text())
    assert {k: v['findings'] for k, v in committed['summary'].items() if k != 'independent_final_conflict'} == \
           {k: v['findings'] for k, v in doc['summary'].items() if k != 'independent_final_conflict'}


def test_findings_are_registered_in_the_library_once_per_check_and_updated_in_place(tmp_path):
    ledger = tmp_path / 'findings.json'
    ledger.write_text(json.dumps({'findings': [], 'summary': {}, 'schema': 'cfa-library-findings/1'}))
    rows = [row('1', 'A', 'B', 21, 14, drive_pts=28), row('1', 'B', 'A', 14, 21)]
    doc = {'generated_at': '2026-12-31T05:00:00+00:00', 'findings': di.check_rows(rows), 'definitions': di.DEFINITIONS,
           'summary': {c: {'classification': k, 'ratings_input': r, 'meaning': m,
                           'findings': sum(f['check'] == c for f in di.check_rows(rows)), 'by_season': {}}
                       for c, (k, r, m) in di.CHECKS.items()}}
    first = di.register(doc, ledger)
    found = {f['id']: f for f in first['findings']}
    drive = found['LAF-integrity-drive_points_exceed_score']
    assert drive['status'] == 'classify' and drive['affected_records'] == ['cfa:game:2026:1']
    assert [h['stage'] for h in drive['history']] == ['detect', 'investigate', 'classify']
    assert drive['correction_priority'] == 3 and 'points_per_drive' in drive['affected_metrics']
    assert found['LAF-integrity-definition-sacks']['status'] == 'close'
    assert first['summary']['findings'] == len(first['findings']) == 5
    again = di.register(dict(doc, generated_at='2026-12-31T06:00:00+00:00'), ledger)
    assert len(again['findings']) == 5 and {f['id']: f for f in again['findings']}['LAF-integrity-drive_points_exceed_score']['history'] == drive['history']


def test_studies_can_look_up_the_known_limitations_of_a_metric():
    doc = {'findings': [{'season': 2019, 'game_id': '9', 'team': 'A', 'check': 'possession_implausible'},
                        {'season': 2019, 'game_id': '8', 'team': 'B', 'check': 'epa_missing'}]}
    out = di.limitations('possession', doc)
    assert out['team_games'] == [{'season': 2019, 'game_id': '9', 'team': 'A'}] and 'not proven errors' in out['note']
    assert [g['game_id'] for g in di.limitations('epa', doc)['team_games']] == ['8']
