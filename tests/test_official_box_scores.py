"""Official box-score statistics: parsing with official definitions, and permission gates that refuse before any request.

The page below is synthetic (the structure of a Sidearm box score); investigation samples stay outside the repository.
"""
import json
from pathlib import Path

import pytest

from cfb_analytics import official_box_scores as obs

ROOT = Path(__file__).resolve().parents[1]


def table(caption, rows):
    cells = ''.join('<tr>' + ''.join(f'<td>{c}</td>' for c in r) + '</tr>' for r in rows)
    return f'<table><caption>{caption}</caption>{cells}</table>'


PAGE = '<html><title>Home vs Away - Box Score</title>' + table('Scoring Summary', [
    ['Qtr', 'Time', 'Scoring Play', 'AWY', 'HOM'], ['1st', '10:13', 'HOM - 1 yd run (kick)', '0', '7'],
    ['4th', '01:58', 'AWY - 25 yd field goal', '3', '7']]) + table('Team Statistics', [
    ['Statistic', 'AWY', 'HOM'], ['First Downs'], ['Total', '14', '19'], ['Rushing'], ['Total (Net)', '59', '306'],
    ['Attempts', '20', '59'], ['Passing'], ['Total (Net)', '160', '40'], ['Comp.-Att.-Int.', '15-30-2', '3-6-0'],
    ['Total Offense'], ['Yards', '219', '346'], ['Plays', '50', '65'], ['Fumbles - Lost', '1-1', '2-0'],
    ['Penalties - Yds.', '7-64', '2-10'], ['Miscellaneous'], ['Poss. Time', '21:30', '38:30'],
    ['3rd. Down Conv.', '3 of 12', '9 of 15'], ['4th. Down Conversions', '0 of 1', '1 of 1'],
    ['Red-Zone: Scores - Chances', '1-2', '1-1'], ['Sacks: Total - Yds.', '0-0', '2-12']]) + table('AWY - Passing', [
    ['Player', 'C-A-I', 'Yds'], ['Doe,John', '15-30-2', '172'], ['Totals', '15-30-2', '172']]) + '</html>'


def rights(tmp_path, cls='unresolved', terms='unreadable', individual=None):
    doc = json.loads((ROOT / 'operations/source-rights.json').read_text())
    entry = doc['publishers'][obs.ENTRY]
    entry.update({'class': cls, 'terms': {'status': terms}})
    if individual is not None:
        entry['individual_statistics'] = individual
    path = tmp_path / 'rights.json'
    path.write_text(json.dumps(doc))
    return path


def test_team_statistics_keep_official_labels_and_definitions():
    d = obs.parse(PAGE)
    assert d['teams'] == ['AWY', 'HOM']
    assert d['team_statistics_official']['AWY']['Passing|Comp.-Att.-Int.'] == '15-30-2'      # original evidence
    away = d['team_statistics']['AWY']
    assert away == {'first_downs': 14, 'rushing_attempts': 20, 'rushing_yards': 59, 'passing_yards': 160,
                    'total_plays': 50, 'total_yards': 219, 'pass_completions': 15, 'pass_attempts': 30,
                    'interceptions_thrown': 2, 'fumbles_lost': 1, 'penalties': 7, 'penalty_yards': 64,
                    'third_down_conversions': 3, 'third_down_attempts': 12, 'fourth_down_conversions': 0,
                    'fourth_down_attempts': 1, 'red_zone_scores': 1, 'red_zone_chances': 2, 'sacks_made': 0,
                    'possession_seconds': 1290, 'turnovers': 3}
    assert 'sacks count as rushing attempts' in d['definitions']['rushing_attempts']
    assert d['definitions']['sacks_made'].startswith('Sacks made by this team')
    assert [s['Scoring Play'] for s in d['scoring_summary']] == ['HOM - 1 yd run (kick)', 'AWY - 25 yd field goal']
    assert 'individual_statistics' not in d and len(d['evidence_sha256']) == 64


def test_individual_rows_only_on_request_without_totals():
    d = obs.parse(PAGE, individual=True)
    assert d['individual_statistics'] == [{'table': 'AWY - Passing', 'name': 'Doe,John', 'values': {'C-A-I': '15-30-2', 'Yds': '172'}}]


def test_the_current_register_permits_nothing_and_acquisition_makes_no_request():
    for purpose in obs.PURPOSES:
        assert obs.eligibility(purpose)['eligible'] is False
        # Terms were read 2026-12-31 (no automated-access clause; noncommercial-use clauses); the class stays
        # unresolved pending the owner decision, so the class is what refuses.
        assert 'class unresolved' in obs.eligibility(purpose)['reason']
    def opener(*a, **k):
        raise AssertionError('no request may be made')
    with pytest.raises(PermissionError, match='not permitted for research'):
        obs.acquire('https://themw.com/boxscore.aspx?id=x', 'research', opener=opener)


def test_research_and_commercial_eligibility_are_separate(tmp_path):
    research_only = rights(tmp_path, 'research_only', 'read')
    assert obs.eligibility('research', rights_path=research_only)['eligible'] is True
    assert obs.eligibility('commercial', rights_path=research_only)['eligible'] is False
    authorized = rights(tmp_path, 'commercially_authorized', 'read')
    assert obs.eligibility('commercial', rights_path=authorized)['eligible'] is True
    # A class alone is not enough: the terms must have been read.
    assert obs.eligibility('research', rights_path=rights(tmp_path, 'research_only', 'unreadable'))['eligible'] is False


def test_individual_statistics_need_their_own_approval_per_purpose(tmp_path):
    path = rights(tmp_path, 'commercially_authorized', 'read')
    assert obs.eligibility('research', individual=True, rights_path=path)['eligible'] is False
    path = rights(tmp_path, 'commercially_authorized', 'read', {'research': True, 'commercial': False})
    assert obs.eligibility('research', individual=True, rights_path=path)['eligible'] is True
    assert obs.eligibility('commercial', individual=True, rights_path=path)['eligible'] is False


def test_an_unreadable_robots_file_is_not_permission(tmp_path, monkeypatch):
    path = rights(tmp_path, 'research_only', 'read')
    monkeypatch.setattr(obs, '_robots_allows', lambda url: (False, None))
    with pytest.raises(PermissionError, match='robots.txt'):
        obs.acquire('https://themw.com/boxscore.aspx?id=x', 'research', rights_path=path,
                    opener=lambda *a, **k: (_ for _ in ()).throw(AssertionError('no request')))
