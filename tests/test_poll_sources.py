"""Free, permitted AP Top 25 acquisition: two publishers must agree, robots.txt is honoured, CFBD is not needed."""
import json
import sys
from datetime import date, datetime, timezone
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
    found = ps.acquire_ap(GAMES, RESOLVE, fetch=lambda url: calls.append(url) or pages[url], now=datetime(2026, 11, 22, 20, tzinfo=timezone.utc))
    assert calls == list(pages) and found['week'] == 13 and found['released'] == '2026-11-22'
    assert found['verification'] == 'two_publisher_verified'
    assert [s['publisher'] for s in found['evidence']['sources']] == ['NCAA.com', 'College Poll Archive']
    assert found['evidence']['rows'][0] == {'team': 'Georgia', 'rank': 1, 'points': 1711, 'record': '10-1'}


def snapshot(tmp_path):
    path = tmp_path / 'poll.json'
    path.write_text(json.dumps({'season': 2026, 'week': 13, 'poll_weeks': {'ap_top25': 13, 'coaches_top25': 13},
                                'ap_top25': [{'team': 'Old', 'rank': 1}], 'coaches_top25': [{'team': 'Coach', 'rank': 1}],
                                'source': 'CFBD rankings endpoint (2026 regular season)'}))
    return path


def test_publish_free_ap_advances_only_the_ap_poll_and_keeps_coaches(tmp_path):
    path = snapshot(tmp_path)
    found = {'week': 14, 'rows': [{'team': 'Georgia', 'rank': 1}], 'released': '2026-11-29', 'evidence': {'week': 14},
             'verification': 'two_publisher_verified'}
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


# Authoritative first, then independent reconciliation (owner direction, Nov 29: AP week 14 waited ~3 hours for the
# slower secondary publisher although NCAA.com had the complete release).
NOW13 = datetime(2026, 11, 22, 20, tzinfo=timezone.utc)
LAGGING_CPA = CPA.replace('November 22, 2026 AP Football Poll', 'November 16, 2026 AP Football Poll')


def _pages(cpa):
    return {ps.NCAA_AP: NCAA, ps.CPA_AP + '?seasonid=2026': cpa, ps.CPA_AP + '?appollid=1280': cpa}


def test_complete_authoritative_release_publishes_before_the_secondary_publisher_updates():
    found = ps.acquire_ap(GAMES, RESOLVE, fetch=_pages(LAGGING_CPA).__getitem__, now=NOW13)
    assert found['verification'] == 'authoritative_secondary_pending' and found['week'] == 13 and found['released'] is None
    assert [s['role'] for s in found['evidence']['sources']] == ['authoritative', 'secondary']


def test_incomplete_or_inconsistent_authoritative_release_is_never_published_alone():
    ncaa = ps.parse_ncaa(NCAA)
    with pytest.raises(ValueError, match='complete Top 25'):
        ps.validate_authoritative(dict(ncaa, rows=ncaa['rows'][:24]), RESOLVE)
    swapped = list(ncaa['rows']); swapped[0], swapped[1] = (1, swapped[0][1], swapped[1][2]), (2, swapped[1][1], swapped[0][2])
    with pytest.raises(ValueError, match='point totals'):
        ps.validate_authoritative(dict(ncaa, rows=swapped), RESOLVE)
    with pytest.raises(ValueError, match='twice'):
        ps.validate_authoritative(dict(ncaa, rows=[*ncaa['rows'][:24], (25, 'Georgia', 1)]), RESOLVE)
    with pytest.raises(ValueError, match='not a current release'):
        ps.acquire_ap(GAMES, RESOLVE, fetch=_pages(CPA).__getitem__, now=datetime(2026, 12, 15, tzinfo=timezone.utc))


def test_secondary_disagreement_on_the_same_release_is_a_dispute():
    disagreeing = CPA.replace('>1711<', '>1700<')
    with pytest.raises(ps.Disputed):
        ps.acquire_ap(GAMES, RESOLVE, fetch=_pages(disagreeing).__getitem__, now=NOW13)


def test_lifecycle_publish_pending_then_confirm_or_dispute(tmp_path):
    games = ROOT / 'data/cfbd-2026-games.json'
    path = snapshot(tmp_path)
    path.write_text(json.dumps(dict(json.loads(path.read_text()), poll_weeks={'ap_top25': 12, 'coaches_top25': 12})))
    pending = lambda g, r: ps.acquire_ap(GAMES, r, fetch=_pages(LAGGING_CPA).__getitem__, now=NOW13)
    assert poll_refresh.publish_free_ap(path, games, acquire=pending, evidence_dir=tmp_path / 'ev', now=NOW13)
    out = json.loads(path.read_text())
    assert out['poll_weeks']['ap_top25'] == 13 and out['ap_verification'] == 'authoritative_secondary_pending'
    assert 'confirmation pending' in out['source'] and out['ap_published_at'] == '2026-11-22'
    assert poll_refresh.poll_check_needed(NOW13, out, {'games': []})       # keeps checking until confirmed
    # Same release posted by the secondary publisher, identical: upgraded, rows unchanged.
    confirmed = lambda g, r: ps.acquire_ap(GAMES, r, fetch=_pages(CPA).__getitem__, now=NOW13)
    assert poll_refresh.publish_free_ap(path, games, acquire=confirmed, evidence_dir=tmp_path / 'ev', now=NOW13)
    up = json.loads(path.read_text())
    assert up['ap_verification'] == 'two_publisher_verified' and up['ap_top25'] == out['ap_top25']
    assert up['ap_published_at'] == '2026-11-22' and 'two publishers agree' in up['source']
    assert (tmp_path / 'ev/ap-2026-week13.json').exists() and (tmp_path / 'ev/ap-2026-week13-authoritative.json').exists()
    # A dispute on a pending release is recorded, never silently kept as confirmed.
    path.write_text(json.dumps(out))
    def disputed(g, r): raise ps.Disputed('Publishers disagree')
    assert poll_refresh.publish_free_ap(path, games, acquire=disputed, evidence_dir=tmp_path / 'ev', now=NOW13)
    assert json.loads(path.read_text())['ap_verification'] == 'disputed'


def test_cfbd_reconciles_a_pending_or_disputed_free_release(tmp_path, monkeypatch):
    import io
    base = json.loads((ROOT / 'tests/fixtures/poll-2026-snapshot-week13.json').read_text())
    ap13 = [dict(r, team=RESOLVE(r['team'])) for r in base['ap_top25']]
    disputed = dict(base, poll_weeks={'ap_top25': 14, 'coaches_top25': 13}, ap_top25=ap13, ap_verification='disputed',
                    ap_source='x', ap_published_at='2026-11-29')
    def run(existing, ap_rows):
        (tmp_path / 'data').mkdir(exist_ok=True)
        target = tmp_path / 'data/poll-2026-snapshot.json'
        target.write_text(json.dumps(existing))
        feed = [{'season': 2026, 'week': 14, 'polls': [
            {'poll': 'AP Top 25', 'ranks': [{'school': r['team'], 'rank': r['rank']} for r in ap_rows]},
            {'poll': 'Coaches Poll', 'ranks': [{'school': r['team'], 'rank': r['rank']} for r in base['coaches_top25']]}]}]
        monkeypatch.chdir(tmp_path)
        monkeypatch.setenv('CFBD_API_KEY', 'test-only')
        monkeypatch.setenv('GITHUB_EVENT_NAME', 'workflow_dispatch')
        monkeypatch.setattr(poll_refresh, 'publish_free_ap', lambda *a, **k: False)
        monkeypatch.setattr(poll_refresh, 'site_names', lambda rows: [dict(r, team=RESOLVE(r['team'])) for r in rows])
        monkeypatch.setattr(poll_refresh, 'urlopen', lambda *a, **k: io.BytesIO(json.dumps(feed).encode()))
        poll_refresh.main()
        return json.loads(target.read_text())
    cfbd_rows = [dict(r) for r in ap13]
    cfbd_rows[0]['team'], cfbd_rows[1]['team'] = cfbd_rows[1]['team'], cfbd_rows[0]['team']
    out = run(disputed, cfbd_rows)                                           # CFBD decides a dispute
    assert out['ap_verification'] == 'cfbd_reconciled' and out['ap_top25'][0]['team'] == ap13[1]['team']
    assert out['poll_weeks'] == {'ap_top25': 14, 'coaches_top25': 14} and 'CFBD rankings endpoint (reconciled' in out['source']
    out = run(dict(disputed, ap_verification='authoritative_secondary_pending'), ap13)   # CFBD agrees: rows kept
    assert out['ap_verification'] == 'cfbd_reconciled' and out['ap_top25'] == ap13 and out['ap_published_at'] == '2026-11-29'


def test_site_team_names_win_over_cfbd_spellings():
    """Nov 29 production: the AP poll published 'Miami' (CFBD) instead of the site's 'Miami (FL)'."""
    resolve = ps.resolver(canonical, {'Miami', 'Georgia'}, preferred={'Miami (FL)'})
    assert resolve('Miami (FL)') == 'Miami (FL)' and resolve('Miami') == 'Miami (FL)' and resolve('Georgia') == 'Georgia'
def test_published_poll_snapshot_uses_the_sites_team_names():
    """Nov 29: 'Miami' (CFBD) in the poll snapshot did not match the site's 'Miami (FL)' on program pages."""
    snap = json.loads((ROOT / 'data/poll-2026-snapshot.json').read_text())
    for key in ('ap_top25', 'coaches_top25', 'cfp_top25'):
        assert {r['team'] for r in snap.get(key, [])} <= KNOWN, key


def test_no_regular_season_poll_after_cfp_selection_day():
    """Dec 13, 2026: the monitor expected a week-16 AP/Coaches poll after the Army-Navy week. CFBD records show none
    exists (2014 and 2015 polls end with the selection-day release); the selection-day poll stays required."""
    from datetime import datetime, timezone
    from cfb_analytics import event_calendar as cal
    games = {'games': [{'week': 14, 'start_date': '2026-12-05T20:00:00Z'}, {'week': 14, 'start_date': '2026-12-06T01:00:00Z'},
                       {'week': 15, 'start_date': '2026-12-12T20:00:00Z'}]}
    selection_afternoon = datetime(2026, 12, 6, 18, 0, tzinfo=timezone.utc)
    after_army_navy = datetime(2026, 12, 13, 22, 40, tzinfo=timezone.utc)
    assert poll_refresh.expected_poll_week(selection_afternoon, games) == 15        # selection-day poll still due
    assert poll_refresh.expected_poll_week(after_army_navy, games) == 15            # no week-16 poll
    assert cal.expected_poll_week(games, selection_afternoon) == 15
    assert cal.expected_poll_week(games, after_army_navy) == 15
    assert not poll_refresh.poll_check_needed(after_army_navy, {'poll_weeks': {'ap_top25': 15, 'coaches_top25': 15}}, games)
    assert poll_refresh.poll_check_needed(after_army_navy, {'poll_weeks': {'ap_top25': 14, 'coaches_top25': 15}}, games)
    # A season without a recorded selection day keeps the plain weekly expectation.
    later = {'games': [{'week': 15, 'start_date': '2027-12-11T20:00:00Z'}]}
    assert poll_refresh.expected_poll_week(datetime(2027, 12, 12, 22, 0, tzinfo=timezone.utc), later) == 16
