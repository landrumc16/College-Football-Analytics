"""Free, permitted AP Top 25 acquisition: two publishers must agree, robots.txt is honoured, CFBD is not needed."""
import json
import sys
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.reconcile_v5_historical_sources import canonical  # noqa: E402
from cfb_analytics import poll_refresh, poll_sources as ps  # noqa: E402

FIX = ROOT / 'tests/fixtures/polls_free_sources'
NCAA = (FIX / 'ncaa-ap-2026-week13.html').read_text()
CPA = (FIX / 'cpa-ap-2026-11-22.html').read_text()
KNOWN = {t['team'] for t in json.loads((ROOT / 'data/season-2026-report.json').read_text())['rankings']}
RESOLVE = ps.resolver(canonical, KNOWN)
GAMES = json.loads((ROOT / 'data/cfbd-2026-games.json').read_text())['games']


def test_real_pages_parse_into_complete_dated_polls():
    ncaa, cpa = ps.parse_ncaa(NCAA), ps.parse_cpa(CPA)
    assert ncaa['through'] == date(2026, 11, 21) and len(ncaa['rows']) == 25
    assert cpa['released'] == date(2026, 11, 22) and len(cpa['rows']) == 25
    assert ncaa['rows'][0] == (1, 'Georgia', 1711) and cpa['rows'][0] == (1, 'Georgia', 1711)
    assert cpa['polls'][-1] == ('1280', 'November 22')


def test_two_free_publishers_reproduce_the_cfbd_published_week_13_poll_exactly():
    rows = ps.verify(ps.parse_ncaa(NCAA), ps.parse_cpa(CPA), RESOLVE)
    cfbd = json.loads((FIX / 'cfbd-ap-2026-week13.json').read_text())['rows']
    assert sorted((r['rank'], r['team']) for r in rows) == sorted((r['rank'], RESOLVE(r['team'])) for r in cfbd)
    assert {r['team'] for r in rows} <= KNOWN                     # the site's own team names (e.g. "Miami (FL)", "USC")
    assert ps.poll_week(GAMES, date(2026, 11, 21)) == 13


def test_any_disagreement_or_incomplete_poll_publishes_nothing():
    ncaa, cpa = ps.parse_ncaa(NCAA), ps.parse_cpa(CPA)
    swapped = dict(cpa, rows=[(r, 'Utah' if t == 'Georgia' else 'Georgia' if t == 'Utah' else t, p) for r, t, p in cpa['rows']])
    with pytest.raises(ValueError, match='disagree'):
        ps.verify(ncaa, swapped, RESOLVE)
    with pytest.raises(ValueError, match='complete Top 25'):
        ps.verify(dict(ncaa, rows=ncaa['rows'][:24]), cpa, RESOLVE)
    with pytest.raises(ValueError, match='does not follow'):
        ps.verify(ncaa, dict(cpa, released=date(2026, 11, 15)), RESOLVE)
    with pytest.raises(ValueError, match='Unrecognised'):
        ps.resolver(canonical, KNOWN)('Not A School')


def test_fetcher_refuses_what_robots_txt_disallows(monkeypatch):
    class Robots:
        def __init__(self, url): pass
        def read(self): pass
        def can_fetch(self, agent, url): return False
        def crawl_delay(self, agent): return None
    monkeypatch.setattr(ps.urllib.robotparser, 'RobotFileParser', Robots)
    monkeypatch.setattr(ps, 'urlopen', lambda *a, **k: pytest.fail('fetched despite robots.txt'))
    with pytest.raises(PermissionError):
        ps.Fetcher(pause=0).get(ps.NCAA_AP)


def test_acquire_reads_three_pages_and_records_evidence():
    pages = {ps.NCAA_AP: NCAA, ps.CPA_AP + '?seasonid=2026': CPA, ps.CPA_AP + '?appollid=1280': CPA}
    calls = []
    found = ps.acquire_ap(GAMES, RESOLVE, fetch=lambda url: calls.append(url) or pages[url])
    assert calls == list(pages) and found['week'] == 13 and found['released'] == '2026-11-22'
    assert [s['publisher'] for s in found['evidence']['sources']] == ['NCAA.com', 'College Poll Archive']
    assert found['evidence']['rows'][0] == {'team': 'Georgia', 'rank': 1, 'points': 1711}


def snapshot(tmp_path):
    path = tmp_path / 'poll.json'
    path.write_text(json.dumps({'season': 2026, 'week': 13, 'poll_weeks': {'ap_top25': 13, 'coaches_top25': 13},
                                'ap_top25': [{'team': 'Old', 'rank': 1}], 'coaches_top25': [{'team': 'Coach', 'rank': 1}],
                                'source': 'CFBD rankings endpoint (2026 regular season)'}))
    return path


def test_publish_free_ap_advances_only_the_ap_poll_and_keeps_coaches(tmp_path):
    path = snapshot(tmp_path)
    found = {'week': 14, 'rows': [{'team': 'Georgia', 'rank': 1}], 'released': '2026-11-29', 'evidence': {'week': 14}}
    games = ROOT / 'data/cfbd-2026-games.json'
    assert poll_refresh.publish_free_ap(path, games, acquire=lambda g, r: found, evidence_dir=tmp_path / 'ev') is True
    out = json.loads(path.read_text())
    assert out['poll_weeks'] == {'ap_top25': 14, 'coaches_top25': 13} and out['ap_published_at'] == '2026-11-29'
    assert out['coaches_top25'] == [{'team': 'Coach', 'rank': 1}] and 'Coaches Poll week 13' in out['source']
    assert json.loads((tmp_path / 'ev/ap-2026-week14.json').read_text()) == {'week': 14}
    # Not newer than the published AP week: nothing changes.
    before = path.read_text()
    assert poll_refresh.publish_free_ap(path, games, acquire=lambda g, r: found, evidence_dir=tmp_path / 'ev') is False
    assert path.read_text() == before


def test_unverifiable_free_sources_change_nothing(tmp_path):
    path = snapshot(tmp_path)
    before = path.read_text()
    def fail(g, r): raise ValueError('Publishers disagree')
    assert poll_refresh.publish_free_ap(path, ROOT / 'data/cfbd-2026-games.json', acquire=fail, evidence_dir=tmp_path / 'ev') is False
    assert path.read_text() == before and not (tmp_path / 'ev').exists()


def test_cfbd_failure_records_a_pending_event_and_lets_the_workflow_commit(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'data').mkdir()
    (tmp_path / 'data/cfbd-2026-games.json').write_text((ROOT / 'data/cfbd-2026-games.json').read_text())
    snap = tmp_path / 'data/poll-2026-snapshot.json'
    snap.write_text(json.dumps({'season': 2026, 'poll_weeks': {'ap_top25': 14, 'coaches_top25': 13},
                                'ap_top25': [{'team': 'A', 'rank': 1}], 'coaches_top25': [{'team': 'C', 'rank': 1}]}))
    monkeypatch.delenv('GITHUB_EVENT_NAME', raising=False)
    monkeypatch.setenv('CFBD_API_KEY', 'dummy')
    monkeypatch.setattr(poll_refresh, 'publish_free_ap', lambda *a, **k: False)
    monkeypatch.setattr(poll_refresh, 'expected_poll_week', lambda now, games: 14)
    def quota(*a, **k): raise RuntimeError('core acquisition withheld: remaining=0')
    monkeypatch.setattr(poll_refresh, 'urlopen', quota)
    poll_refresh.main()                                       # no exception: the workflow commits the pending record
    out = json.loads(snap.read_text())
    assert out['coaches_top25'] == [{'team': 'C', 'rank': 1}] and out['poll_weeks']['coaches_top25'] == 13   # nothing invented
    assert out['pending_polls']['coaches_top25']['week'] == 14 and 'ap_top25' not in out['pending_polls']
    before = snap.read_text()
    poll_refresh.main()                                       # retries do not rewrite the record (no commit churn)
    assert snap.read_text() == before


def test_pending_event_clears_once_the_poll_week_is_published():
    snap = {'poll_weeks': {'ap_top25': 14, 'coaches_top25': 14}, 'pending_polls': {'coaches_top25': {'week': 14}}}
    assert 'pending_polls' not in poll_refresh.clear_pending(snap)
    snap = {'poll_weeks': {'ap_top25': 14, 'coaches_top25': 13}, 'pending_polls': {'coaches_top25': {'week': 14}}}
    assert poll_refresh.clear_pending(snap)['pending_polls'] == {'coaches_top25': {'week': 14}}


def test_poll_due_only_after_the_sunday_release():
    from datetime import datetime, timezone
    games = {'games': [{'week': 13, 'start_date': '2026-11-28T03:00:00Z'}, {'week': 13, 'start_date': '2026-11-26T17:00:00Z'}]}
    assert poll_refresh.expected_poll_week(datetime(2026, 11, 29, 12, 0, tzinfo=timezone.utc), games) is None   # before 11:00 CT
    assert poll_refresh.expected_poll_week(datetime(2026, 11, 29, 18, 0, tzinfo=timezone.utc), games) == 14
    assert poll_refresh.expected_poll_week(datetime(2026, 12, 1, 0, 30, tzinfo=timezone.utc), games) == 14     # quota reset


def test_published_poll_snapshot_uses_the_sites_team_names():
    """Nov 29: 'Miami' (CFBD) in the poll snapshot did not match the site's 'Miami (FL)' on program pages."""
    snap = json.loads((ROOT / 'data/poll-2026-snapshot.json').read_text())
    for key in ('ap_top25', 'coaches_top25', 'cfp_top25'):
        assert {r['team'] for r in snap.get(key, [])} <= KNOWN, key
