"""Source coverage directory and study data-quality exposure (owner direction, 2026-12-31)."""
import json

from cfb_analytics import source_coverage as SC
from cfb_analytics.lab import data_quality as Q

FEEDS = {'teams': {'A': {'site': 'https://a.example', 'ics': '/cal.ics', 'rss': '/rss'},
                   'B': {'site': 'https://b.example', 'ics': '/cal.ics'}},
         'conferences': {'East': {'site': 'https://east.example', 'ics': '/cal.ics'},
                         'West': {'site': 'https://west.example', 'ics': '/cal.ics'}}}
REPORT = {'rankings': [{'team': t} for t in 'ABCDE'],
          'conference_standings': {'East': [{'team': 'A'}, {'team': 'C'}], 'West': [{'team': 'B'}, {'team': 'D'}],
                                   'None': [{'team': 'E'}]},
          'schedule': [{'home': 'A', 'away': 'B'}, {'home': 'A', 'away': 'C'}, {'home': 'C', 'away': 'D'},
                       {'home': 'D', 'away': 'E'}, {'home': 'A', 'away': 'FCS'}],
          'generated_at': '2026-12-31T00:00:00+00:00'}
STATE = {'events': [{'evidence': [{'url': 'https://east.example/cal.ics', 'upstream': 'C'}]}]}
RIGHTS = {'coverage': {'schools': {'E': {'technical': 'no calendar', 'permission': 'not reviewed', 'network': 'n/a'}}}}


def test_directory_separates_own_entries_copies_and_gaps():
    doc = SC.build(FEEDS, RIGHTS, STATE, REPORT)
    p = doc['programs']
    assert p['A']['own_entry'] == 'school calendar' and p['A']['school_rss'] == 'https://a.example/rss'
    assert p['C']['own_entry'] == 'conference copy (observed)'          # the East calendar produced claims
    assert p['D']['own_entry'] == 'conference copy (configured, not observed)'   # absence is not proof
    assert p['E']['own_entry'] is None and p['E']['technical'] == 'no calendar'   # limitations kept separately
    s = doc['summary']
    assert s['no_own_entry'] == ['E'] and s['conference_copy_not_observed'] == ['D']
    # FBS games only: A-B and A-C two entries; C-D one; D-E none (lower bound); FCS game ignored
    assert s['fbs_games_by_entries'] == {'two_independent': 2, 'one': 1, 'none': 1}
    assert s['fbs_games_by_entries_if_unobserved_copies_work'] == {'two_independent': 3, 'one': 1, 'none': 0}


def test_a_calendar_read_and_found_without_results_gives_no_entry():
    rights = dict(RIGHTS, coverage=dict(RIGHTS['coverage'], conferences={'West': {'calendar_check': {'results_present': False}}}))
    doc = SC.build(FEEDS, rights, STATE, REPORT)
    assert doc['programs']['D']['own_entry'] is None and doc['programs']['B']['own_entry'] == 'school calendar'
    s = doc['summary']
    assert s['conference_copy_not_observed'] == [] and s['no_own_entry'] == ['D', 'E']
    assert s['fbs_games_by_entries'] == s['fbs_games_by_entries_if_unobserved_copies_work']


def test_coverage_gap_is_filed_once_and_updated_in_place(tmp_path):
    ledger = tmp_path / 'findings.json'
    ledger.write_text(json.dumps({'findings': [], 'summary': {}}))
    doc = SC.build(FEEDS, RIGHTS, STATE, REPORT)
    SC.register(doc, ledger, '2026-12-31T00:00:00+00:00')
    SC.register(doc, ledger, '2027-01-07T00:00:00+00:00')
    out = json.loads(ledger.read_text())
    assert len(out['findings']) == 1
    f = out['findings'][0]
    assert f['id'] == 'LAF-coverage-own-entries' and f['status'] == 'investigate' and f['category'] == 'source'
    assert [h['stage'] for h in f['history']] == ['detect', 'investigate']
    assert f['last_detected_at'] == '2027-01-07T00:00:00+00:00' and out['summary']['by_status']['investigate'] == 1


def _finding(check, season=2022, team='A', week=3, **detail):
    return {'check': check, 'season': season, 'game_id': f'{season}{week}{team}', 'team': team, 'week': week,
            'season_type': 'regular', 'detail': detail or None}


def test_exposure_counts_only_material_size_findings_for_the_metrics_a_study_uses():
    registry = {'studies': [{'id': 'R2', 'title': 'Adjusted'}, {'id': 'R7', 'title': 'Records'}]}
    doc = {'findings': [_finding('epa_missing', plays=60, with_epa=59),           # one play: recorded, not material
                        _finding('epa_missing', team='B', plays=60, with_epa=50),   # 17%: material
                        _finding('drive_points_exceed_score', team='C', final=20, drive_points=23),
                        _finding('no_drives', team='D')]}
    totals = {s: 100 for s in Q.FEATURE_SEASONS}
    by = {s['id']: s for s in Q.exposure(registry, doc, totals)}
    assert by['R2']['affected_team_games'] == 4 and by['R2']['material_size_team_games'] == 2
    assert by['R2']['material_size_by_check'] == {'epa_missing': 1, 'no_drives': 1}
    assert 'plays' in by['R2']['definition_differences'] and not by['R2']['material']   # 2 of 1,100 < 1%
    assert by['R7']['affected_team_games'] == 0 and not by['R7']['material']           # records: no relevant finding


def test_committed_exposure_and_sensitivity_leave_original_results_untouched():
    payload = json.loads(Q.OUT.read_text())
    assert payload['material'] == Q.build()['material']                       # reproducible from committed files
    originals = {p.name: p.read_bytes() for p in (Q.D.ROOT / 'research' / 'v10' / 'studies').glob('R*.json')}
    for sid in payload['material']:
        path = Q.SENSITIVITY / f'{sid}-data-quality-1.json'
        if not path.exists():
            continue
        saved = json.loads(path.read_text())
        assert saved['original'] == f'research/v10/studies/{sid}.json' and saved['rows']['excluded'] > 0
        assert saved['original_conclusion'] == json.loads((Q.D.ROOT / saved['original']).read_text())['conclusion']
    assert originals == {p.name: p.read_bytes() for p in (Q.D.ROOT / 'research' / 'v10' / 'studies').glob('R*.json')}


def test_sensitivity_restores_the_feature_reader():
    before = Q.D.features
    Q.sensitivity('R2')
    assert Q.D.features is before
