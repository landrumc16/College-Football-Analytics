"""Issue #230: bowl and CFP finals are acquired from official calendars and published with zero CFBD quota.

End to end without network access: retained postseason calendar -> official-feed research -> verification ->
rapid publisher (identity, stale, duplicate and phantom protection) -> postseason file (finals, preserved pregame
forecasts, bracket advancement, conditioned later-round chances). Any CFBD request fails the test.
"""
import copy
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from cfb_analytics import ai_research as ar, official_feeds as of, postseason as ps, rapid_results, rapid_results_cli
from cfb_analytics import playoff_paths, integrity_audit, quota_client

import tempfile

import scenario

# The December 2026 postseason, frozen (tests/scenario.py): every file this module reads comes from the repository
# except the postseason inputs, which stay as they were before CFBD confirmed the games these tests replay.
ROOT = scenario.overlay(Path(tempfile.mkdtemp(prefix='scenario-')) / 'root')
REPORT = json.loads((ROOT / 'data/season-2026-report.json').read_text())
FBS = ps.fbs_teams(REPORT)
REGISTRY = json.loads((ROOT / 'operations/rapid-sources.json').read_text())
FEEDS = of.load_feeds()
# A synthetic later-round game (not in any calendar), dated in the recent past because the publisher refuses any
# timestamp later than the real clock; only its order after the first round matters here.
QUARTERFINAL = {'game_id': 990000001, 'season': 2026, 'week': 1, 'home': 'Georgia', 'away': 'BYU', 'completed': False,
                'home_score': None, 'away_score': None, 'neutral_site': True, 'start_date': '2026-12-19T12:00:00.000Z',
                'label': 'Peach Bowl - CFP Quarterfinal'}


@pytest.fixture(autouse=True)
def zero_cfbd_quota(monkeypatch):
    """CFBD remaining = 0: every CFBD request is refused; nothing in this path may make one."""
    def refused(*args, **kwargs):
        raise AssertionError('CFBD request attempted with zero quota')
    monkeypatch.setattr(quota_client, 'urlopen', refused)
    monkeypatch.setattr(ps, 'urlopen', refused)
    monkeypatch.setattr(ps, 'fetch', refused)
    monkeypatch.delenv('CFBD_API_KEY', raising=False)


def pristine():
    """The published postseason file as it was before any rapid final was applied. The rapid publication job runs these
    tests after applying real finals to the live file, so the tests must not depend on what has been recovered."""
    doc = json.loads((ROOT / 'web/public/postseason-2026.json').read_text())
    games = [{k: v for k, v in dict(g, completed=False, home_score=None, away_score=None).items() if k != 'result'}
             if g.get('result') else g for g in doc['games']]
    return {k: v for k, v in dict(doc, games=games).items() if k != 'cfp_advancement'}


def calendar():
    snap = json.loads((ROOT / 'data/cfbd-2026-postseason.json').read_text())
    return dict(snap, games=snap['games'] + [QUARTERFINAL])


def ics(team_view, start, summary):
    return ('BEGIN:VCALENDAR\r\nBEGIN:VEVENT\r\nDTSTART:' + start + '\r\nSUMMARY:' + summary + '\r\nDESCRIPTION:'
            + summary + '\\n' + team_view + '\\nTV: ESPN\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n')


# The schools' own calendars after each game (each school's view of its result line).
PAGES = {
    'https://iuhoosiers.com/calendar.ashx/calendar.ics?sport_id=3':
        ics('L 21-31', '20261219T010000Z', '[L] Indiana Football at BYU'),                 # CFP first round
    'https://rolltide.com/calendar.ashx/calendar.ics?sport_id=3':
        ics('W 37-27', '20261218T193000Z', '[W] Alabama Football vs Cincinnati'),          # Gasparilla Bowl
    'https://georgiadogs.com/calendar.ashx/calendar.ics?sport_id=4':
        ics('W 30-20', '20261219T120000Z', '[W] Georgia Football vs BYU'),                  # CFP quarterfinal
}


def fetch(url):
    if url not in PAGES:
        raise TimeoutError('no feed in this fixture')
    return PAGES[url]


def research(schedule, state, now):
    researcher = of.OfficialFeedResearcher(FEEDS, fetch=fetch, conferences={})
    rows, ledger, _ = ar.research_round(schedule, state, researcher, now, adapter='official_feeds', max_games=80)
    kept, dropped = ar.prevalidate(rows, schedule, state, REGISTRY)
    return kept, dropped, ledger


def publish(tmp_path, rows, name):
    """The rapid_publication job: immutable batch -> rapid_results_cli with the postseason calendar -> fast results."""
    inbox = tmp_path / f'{name}.json'
    inbox.write_text(json.dumps({'batch_id': name, 'observations': [{'observation': r} for r in rows]}))
    (tmp_path / 'post.json').write_text(json.dumps(calendar()))
    argv = ['rapid_results_cli', '--inbox', str(inbox), '--schedule', str(ROOT / 'data/season-2026-report.json'),
            '--postseason', str(tmp_path / 'post.json'), '--sources', str(ROOT / 'operations/rapid-sources.json'),
            '--state', str(tmp_path / 'state.json'), '--output', str(tmp_path / 'fast.json'), '--archive', str(tmp_path / 'archive')]
    old = sys.argv
    sys.argv = argv
    try:
        rapid_results_cli.main()
    finally:
        sys.argv = old
    return json.loads((tmp_path / 'fast.json').read_text())


def schedule():
    return ar.research_schedule(REPORT['schedule'], [], ps.rapid_schedule(calendar(), FBS))


def test_postseason_rows_are_fbs_only_unique_and_kept_in_their_research_window():
    rows = ps.rapid_schedule(calendar(), FBS)
    ids = [r['game_id'] for r in rows]
    assert len(ids) == len(set(ids)) and 401874295 in ids and 990000001 in ids
    labels = {g['game_id']: g['label'] for g in calendar()['games']}
    assert not any('Division' in labels[i] or 'FCS' in labels[i] or 'Celebration' in labels[i] for i in ids)
    full = schedule()
    assert len(full) == len(REPORT['schedule']) + len(rows)
    assert len({str(g['game_id']) for g in full}) == len(full)              # no duplicate identities
    byu = next(g for g in rows if g['game_id'] == 401874295)
    kickoff = datetime(2026, 12, 19, 1, tzinfo=timezone.utc)
    assert ar.due_games([byu], None, kickoff + timedelta(days=5)) == [byu]  # a missed final is still recovered
    assert ar.due_games([byu], None, kickoff + timedelta(days=8)) == []
    regular = dict(byu, season_type=None)
    assert ar.due_games([regular], None, kickoff + timedelta(hours=13)) == []   # regular-season window unchanged


def test_first_round_and_bowl_finals_are_recovered_and_published_with_zero_quota(tmp_path):
    now = datetime(2026, 12, 19, 10, 0, tzinfo=timezone.utc)
    kept, dropped, ledger = research(schedule(), None, now)
    assert dropped == []
    finals = {r['game_id']: (r['away'], r['away_score'], r['home'], r['home_score']) for r in kept}
    assert finals[401874295] == ('Indiana', 21, 'BYU', 31)               # CFP first round
    assert finals[401874406] == ('Cincinnati', 27, 'Alabama', 37)       # bowl
    assert 990000001 not in finals                                       # quarterfinal not yet played
    fast = publish(tmp_path, kept, 'batch-1')
    events = {e['game_id']: e for e in fast['events']}
    assert events[401874295]['status'] == 'provisional' and events[401874295]['model_ingestion_allowed'] is False
    assert fast['records']['BYU']['postseason_wins'] == 1 and fast['records']['Indiana']['postseason_losses'] == 1
    byu, indiana = fast['records']['BYU'], fast['records']['Indiana']
    regular = {r['team']: r for r in REPORT['rankings']}
    assert (byu['wins'], byu['losses']) == (regular['BYU']['wins'] + 1, regular['BYU']['losses'])
    assert (indiana['wins'], indiana['losses']) == (regular['Indiana']['wins'], regular['Indiana']['losses'] + 1)
    assert 'postseason 1–0' in ' '.join(events[401874295]['display']['lines'])

    # Published once on the postseason games: finals shown, pregame forecasts kept, bracket advanced.
    before = pristine()
    doc = ps.apply_rapid(before, fast)
    games = {g['game_id']: g for g in doc['games']}
    assert len(doc['games']) == len(before['games'])                     # no phantom games
    game = games[401874295]
    assert (game['completed'], game['away_score'], game['home_score']) == (True, 21, 31)
    assert game['prediction'] == next(g for g in before['games'] if g['game_id'] == 401874295)['prediction']
    assert game['result']['status'] == 'provisional' and game['result']['verified'] is False
    assert games[401874406]['completed'] and games[401874406]['prediction']['home_margin'] == 21.11
    adv = doc['cfp_advancement']
    assert adv['results_applied'] == 1
    assert adv['teams']['Indiana'] == dict(adv['teams']['Indiana'], status='eliminated', quarterfinal=0.0, semifinal=0.0,
                                           final=0.0, national_title=0.0)
    assert adv['teams']['BYU']['quarterfinal'] == 1.0 and adv['teams']['BYU']['status'] == 'alive'
    from cfb_analytics.model import win_probability_from_rating_gap
    rating = {r['team']: r['rating'] for r in REPORT['rankings']}
    assert adv['teams']['Georgia']['semifinal'] == round(win_probability_from_rating_gap(rating['Georgia'] - rating['BYU'], 18.0), 4)
    assert all(abs(sum(t[k] for t in adv['teams'].values()) - n) < 1e-3
               for k, n in (('quarterfinal', 8), ('semifinal', 4), ('final', 2), ('national_title', 1)))

    # Playoffs bracket: result shown, the bye team now awaits the known winner.
    official = REPORT['official_cfp_selections']
    paths = playoff_paths.bracket(REPORT, official, {r['team']: r for r in REPORT['rankings']}, {}, {}, doc)
    match = next(m for m in paths['matchups'] if m['home'] == 'BYU')
    assert match['result']['winner'] == 'BYU'
    bye = next(b for b in paths['byes'] if b['team'] == 'Georgia')
    assert list(bye['quarterfinal_win_probability']) == ['BYU'] and bye['awaits'].startswith('No. 8 BYU')

    # A later round, played after the first round, is recovered the same way.
    later = datetime(2026, 12, 19, 16, 0, tzinfo=timezone.utc)
    state = json.loads((tmp_path / 'state.json').read_text())
    kept2, dropped2, _ = research(schedule(), state, later)
    assert [r['game_id'] for r in kept2] == [990000001] and dropped2 == []
    fast2 = publish(tmp_path, kept2, 'batch-2')
    assert {e['game_id'] for e in fast2['events']} >= {401874295, 401874406, 990000001}
    doc2 = ps.apply_rapid(dict(doc, games=doc['games'] + [dict(QUARTERFINAL, prediction={'home_margin': 9.0, 'home_win_probability': 0.76, 'predicted_winner': 'Georgia'})]), fast2)
    qf = next(g for g in doc2['games'] if g['game_id'] == 990000001)
    assert (qf['home_score'], qf['away_score'], qf['prediction']['home_margin']) == (30, 20, 9.0)
    assert doc2['cfp_advancement']['results_applied'] == 2
    assert doc2['cfp_advancement']['teams']['BYU']['status'] == 'eliminated'
    assert doc2['cfp_advancement']['teams']['Georgia']['semifinal'] == 1.0


def test_duplicate_stale_phantom_and_conflicting_results_are_refused(tmp_path):
    now = datetime(2026, 12, 19, 10, 0, tzinfo=timezone.utc)
    kept, _, _ = research(schedule(), None, now)
    fast = publish(tmp_path, kept, 'batch-1')
    revision = fast['revision']
    # The same batch again: recorded once, no new revision.
    again = publish(tmp_path, kept, 'batch-1')
    assert again['revision'] == revision and len(again['events']) == len(fast['events'])
    sched = schedule()
    state = json.loads((tmp_path / 'state.json').read_text())
    sources = ar.authorized_sources(REGISTRY, kept)
    row = next(r for r in kept if r['game_id'] == 401874295)
    with pytest.raises(ValueError, match='stale'):                       # an older observation never overwrites
        rapid_results.transition(state, dict(row, observed_at=(now - timedelta(hours=3)).isoformat(),
                                             published_at=(now - timedelta(hours=3)).isoformat()), sched, sources)
    with pytest.raises(ValueError, match='identity'):                    # an unknown game is never created
        rapid_results.transition(state, dict(row, game_id=123), sched, sources)
    with pytest.raises(ValueError, match='identity'):                    # teams must match the calendar
        rapid_results.transition(state, dict(row, home='Indiana', away='BYU'), sched, sources)
    # The postseason file never attaches a result to a mismatched game, and a CFBD final keeps its score.
    doc = {'season': 2026, 'games': [dict(g) for g in pristine()['games']]}
    already = {g['game_id'] for g in doc['games'] if g['completed']}
    swapped = copy.deepcopy(fast)
    for e in swapped['events']:
        e['home'], e['away'] = e['away'], e['home']
    assert {g['game_id'] for g in ps.apply_rapid(doc, swapped)['games'] if g['completed']} == already
    for g in doc['games']:
        if g['game_id'] == 401874295:
            g.update(completed=True, home_score=31, away_score=21)
    conflicting = copy.deepcopy(fast)
    next(e for e in conflicting['events'] if e['game_id'] == 401874295).update(home_score=10, away_score=3)
    assert next(g for g in ps.apply_rapid(doc, conflicting)['games'] if g['game_id'] == 401874295)['home_score'] == 31


def test_cfbd_refresh_keeps_the_pregame_forecast_on_a_completed_game():
    previous = {'games': [{'game_id': 1, 'completed': False, 'prediction': {'home_margin': 3.0}}]}
    doc = {'games': [{'game_id': 1, 'completed': True}, {'game_id': 2, 'completed': True}]}
    out = ps.keep_pregame(doc, previous)
    assert out['games'][0]['prediction'] == {'home_margin': 3.0} and 'prediction' not in out['games'][1]


def test_the_pregame_forecast_follows_a_game_from_its_calendar_identity_to_its_provider_identity():
    """The review's Miami-Utah reconstruction: the quarterfinal was forecast under its official-calendar ID; once the
    provider lists it as 401874299 and it is final, the public row must keep that forecast."""
    import scenario
    previous = scenario.load('web/public/postseason-2026.json')
    cal = next(g for g in previous['games'] if g['game_id'] == 'calendar-2026-Utah-Miami-(FL)-2026-12-31')
    assert cal['prediction']
    numeric = {'game_id': 401874299, 'home': cal['home'], 'away': cal['away'], 'start_date': '2026-12-31T00:30:00.000Z',
               'completed': True, 'home_score': 18, 'away_score': 35}
    out = ps.keep_pregame({'games': [numeric]}, previous)
    assert out['games'][0]['prediction'] == cal['prediction']
    # Ambiguity is never resolved by guessing: two earlier rows for the same pairing carry nothing.
    twice = {'games': previous['games'] + [dict(cal, game_id='calendar-duplicate', start_date='2027-01-01T00:30:00Z')]}
    assert 'prediction' not in ps.keep_pregame({'games': [numeric]}, twice)['games'][0]
    # Another pairing, or the same pairing a week away, is not this game.
    assert 'prediction' not in ps.keep_pregame({'games': [dict(numeric, away='Texas')]}, previous)['games'][0]
    assert 'prediction' not in ps.keep_pregame({'games': [dict(numeric, start_date='2027-01-09T00:30:00Z')]}, previous)['games'][0]


def test_apply_rapid_command_needs_no_cfbd_and_audit_accepts_postseason_results(tmp_path, monkeypatch):
    public = tmp_path / 'postseason.json'
    public.write_text(json.dumps(pristine()))
    fast = tmp_path / 'fast.json'
    event = {'game_id': 401874295, 'home': 'BYU', 'away': 'Indiana', 'home_score': 31, 'away_score': 21, 'status': 'provisional',
             'source': 'https://iuhoosiers.com/calendar.ashx/calendar.ics?sport_id=3', 'observed_at': '2026-12-19T05:00:00+00:00',
             'model_ingestion_allowed': False, 'display': {'label': 'Provisional Final'}}
    fast.write_text(json.dumps({'events': [event]}))
    monkeypatch.setattr(ps, 'PUBLIC', public)
    monkeypatch.setattr(ps, 'FAST', fast)
    ps.main(['--apply-rapid'])
    doc = json.loads(public.read_text())
    assert next(g for g in doc['games'] if g['game_id'] == 401874295)['completed'] is True
    assert ps.publish_rapid() is False                                   # idempotent
    known = {int(g['game_id']) for g in calendar()['games']}
    assert integrity_audit.rapid_problems({'events': [event]}, known) == []


def test_official_calendars_are_read_every_two_minutes_after_three_hours():
    # Issue #230 latency: the official-feed adapter reads calendars directly, so no search back-off. Measured finals
    # appeared 212-272 minutes after kickoff; each 6-23 minute detection delay came from the back-off.
    kickoff = datetime(2026, 12, 23, 0, 0, tzinfo=timezone.utc)
    game = {'game_id': 9, 'start_date': kickoff.isoformat(), 'season_type': 'postseason', 'completed': False}
    official = dict(settle=ar.OFFICIAL_SETTLE, retry=ar.official_retry)
    assert ar.due_games([game], None, kickoff + timedelta(minutes=179), **official) == []
    assert ar.due_games([game], None, kickoff + timedelta(minutes=180), **official) == [game]
    assert ar.due_games([game], None, kickoff + timedelta(minutes=180)) == []          # the search adapter keeps 210
    for count in (1, 5, 30, ar.OFFICIAL_FAST_ATTEMPTS):
        seen = {'9': {'last': (kickoff + timedelta(minutes=230)).isoformat(), 'count': count}}
        assert ar.due_games([game], None, kickoff + timedelta(minutes=231), seen, **official) == []
        assert ar.due_games([game], None, kickoff + timedelta(minutes=232), seen, **official) == [game]
    later = {'9': {'last': (kickoff + timedelta(minutes=400)).isoformat(), 'count': ar.OFFICIAL_FAST_ATTEMPTS + 1}}
    assert ar.due_games([game], None, kickoff + timedelta(minutes=410), later, **official) == []   # then back off
    # The search adapter's adaptive interval is unchanged (6, 12, 20 ... minutes).
    assert [ar.retry_after(c) for c in (1, 2, 3, 4)] == [timedelta(minutes=m) for m in (6, 12, 20, 20)]


def test_official_research_step_uses_the_official_timing():
    source = Path('src/cfb_analytics/event_watcher.py').read_text()
    block = source[source.index('official_feeds.OfficialFeedResearcher('):source.index('elif os.environ.get("AI_RESEARCH_ENABLED")')]
    assert 'interval=ai_research.OFFICIAL_FAST_RETRY' in block and 'settle=ai_research.OFFICIAL_SETTLE' in block
    assert 'retry=ai_research.official_retry' in block
    paid = source[source.index('elif os.environ.get("AI_RESEARCH_ENABLED")'):]
    assert 'official_retry' not in paid[:1500]                                         # paid AI search unchanged


def test_retry_interval_never_overflows_for_a_long_missed_final():
    assert ar.retry_after(500) == ar.ADAPTIVE_MAX_RETRY and ar.official_retry(500) == ar.ADAPTIVE_MAX_RETRY


def test_a_rapid_result_applied_earlier_follows_its_later_verification():
    game = {'game_id': 7, 'home': 'Tulsa', 'away': 'Kennesaw State', 'completed': False}
    provisional = {'game_id': 7, 'home': 'Tulsa', 'away': 'Kennesaw State', 'home_score': 29, 'away_score': 23,
                   'status': 'provisional', 'source': 'https://conferenceusa.com/c.ics', 'observed_at': '2026-12-20T00:00:00+00:00',
                   'model_ingestion_allowed': False, 'display': {'label': 'Provisional Final'}}
    first = ps.apply_rapid({'games': [game]}, {'events': [provisional]})
    assert first['games'][0]['result']['status'] == 'provisional'
    verified = dict(provisional, status='confirmed', verified_by='two_official_sources', model_ingestion_allowed=True,
                    display={'label': 'Verified Final — Two Official Sources'})
    second = ps.apply_rapid(first, {'events': [verified]})
    r = second['games'][0]['result']
    assert (r['status'], r['verified'], r['verified_by']) == ('confirmed', True, 'two_official_sources')
    assert r['label'] == 'Verified Final — Two Official Sources' and second['games'][0]['home_score'] == 29
    # A final from the retained CFBD calendar (no rapid result) is never replaced by a rapid event.
    cfbd = {'games': [dict(game, completed=True, home_score=30, away_score=23)]}
    assert ps.apply_rapid(cfbd, {'events': [verified]})['games'][0] == cfbd['games'][0]


def _forecast_rows():
    a_home = {'game_id': 'calendar-A-B', 'home': 'Alpha', 'away': 'Beta', 'start_date': '2026-12-31T00:30:00Z', 'completed': False,
              'prediction': {'home_margin': 7.0, 'home_win_probability': 0.7, 'predicted_winner': 'Alpha'}}
    final = {'game_id': 9, 'home': 'Beta', 'away': 'Alpha', 'start_date': '2027-01-01T00:30:00Z', 'completed': True,
             'home_score': 10, 'away_score': 20}
    return a_home, final


def test_a_carried_forecast_keeps_its_team_when_the_rows_list_the_teams_in_the_opposite_order():
    """Independent review counterexample: an Alpha-home forecast (+7, 0.70) copied to a Beta-home row the next day gave
    Alpha's forecast to Beta. The forecast belongs to Alpha: Beta's home margin is -7 and its probability 0.30."""
    a_home, final = _forecast_rows()
    out = ps.keep_pregame({'games': [final]}, {'games': [a_home]})['games'][0]
    assert out['prediction'] == {'home_margin': -7.0, 'home_win_probability': 0.3, 'predicted_winner': 'Alpha'}
    assert out['prediction_carried_from'] == {'game_id': 'calendar-A-B', 'orientation_reversed': True}
    assert a_home['prediction'] == {'home_margin': 7.0, 'home_win_probability': 0.7, 'predicted_winner': 'Alpha'}  # original kept
    same = ps.keep_pregame({'games': [dict(final, home='Alpha', away='Beta')]}, {'games': [a_home]})['games'][0]
    assert same['prediction'] == a_home['prediction'] and same['prediction_carried_from']['orientation_reversed'] is False
    # The same identifier listed in the opposite order is transformed the same way.
    flipped = ps.keep_pregame({'games': [dict(final, game_id='calendar-A-B')]}, {'games': [a_home]})['games'][0]
    assert flipped['prediction']['home_margin'] == -7.0 and flipped['prediction']['predicted_winner'] == 'Alpha'


def test_a_carried_forecast_abstains_on_any_plausible_competing_row():
    a_home, final = _forecast_rows()
    no_forecast = {**a_home, 'game_id': 'calendar-A-B-2', 'prediction': None}
    no_forecast.pop('prediction')
    # A second plausible earlier row without a forecast still makes the identity ambiguous.
    assert 'prediction' not in ps.keep_pregame({'games': [final]}, {'games': [a_home, no_forecast]})['games'][0]
    # A competing current row for the same pairing.
    other = dict(final, game_id=10)
    assert all('prediction' not in g for g in ps.keep_pregame({'games': [final, other]}, {'games': [a_home]})['games'])
    # The earlier row is within a day of another current row that is not this game's plausible match.
    # (Dec 30 and Jan 1 are two days apart, so neither row is the other's match, but the Dec 31 row matches both.)
    early = dict(final, start_date='2026-12-30T00:30:00Z')
    later = dict(final, game_id=11, start_date='2027-01-01T00:30:00Z', completed=False)
    assert 'prediction' not in ps.keep_pregame({'games': [early, later]}, {'games': [a_home]})['games'][0]
    # A two-day reschedule is not carried automatically; an earlier row with no forecast carries nothing.
    assert 'prediction' not in ps.keep_pregame({'games': [dict(final, start_date='2027-01-02T01:00:00Z')]}, {'games': [a_home]})['games'][0]
    assert 'prediction' not in ps.keep_pregame({'games': [final]}, {'games': [no_forecast]})['games'][0]
