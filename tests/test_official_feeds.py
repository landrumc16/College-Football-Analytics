"""Free deterministic official-feed acquisition (issue #74). Fixtures copy the calendar format observed on
2026-11-28 from a school's public ICS feed; no network access."""
from datetime import datetime, timezone
from cfb_analytics import official_feeds as of, ai_research as ar

GAME = {'game_id': 401866474, 'home': 'Ball State', 'away': 'Central Michigan', 'completed': False,
        'start_date': '2026-11-28T17:00:00Z', 'home_score': None, 'away_score': None}
NOW = datetime(2026, 11, 28, 21, 30, tzinfo=timezone.utc)


def ics(desc, start='20261128T170000Z', summary='[W] Central Michigan University Football at Ball State'):
    return ('BEGIN:VCALENDAR\r\nBEGIN:VEVENT\r\nUID:vcal_1-admin.example\r\nDTSTART:' + start + '\r\n'
            'SUMMARY:' + summary + '\r\nDESCRIPTION:' + desc + '\r\nEND:VEVENT\r\n'
            'BEGIN:VEVENT\r\nDTSTART:20261119T003000Z\r\nSUMMARY:[L] Central Michigan University Football at Buffalo\r\n'
            'DESCRIPTION:[L] Central Michigan University Football at Buffalo\\nL 21-40\\nTV: ESPNU\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n')


def test_result_line_is_oriented_to_the_schedule_and_old_games_are_ignored():
    away_view = ics('[W] Central Michigan University Football at Ball State\\nW 17-10\\nTV: CBSSN')
    r = of.result_from_ics(away_view, GAME, 'Central Michigan', ['Ball State'])
    assert (r['status'], r['home_score'], r['away_score'], r['game_date']) == ('final', 10, 17, '2026-11-28')
    home_view = ics('Ball State Football vs Central Michigan\\nL 10-17 (OT)', summary='[L] Ball State Football vs Central Michigan')
    r = of.result_from_ics(home_view, GAME, 'Ball State', ['Central Michigan'])
    assert (r['home_score'], r['away_score'], r['overtime']) == (10, 17, True)
    assert of.result_from_ics(ics('Central Michigan at Ball State\\nTV: CBSSN'), GAME, 'Central Michigan', ['Ball State']) == {'status': 'no_result_yet'}
    assert of.result_from_ics(ics('W 17-10', start='20261121T170000Z'), GAME, 'Central Michigan', ['Ball State']) is None


def test_folded_lines_are_unfolded():
    folded = ics('[W] Central Michigan University Football at Ba\r\n ll State\\nW 17-10')
    assert of.result_from_ics(folded, GAME, 'Central Michigan', ['Ball State'])['away_score'] == 17


def test_both_schools_official_feeds_confirm_independently_and_one_publishes_on_the_official_tier():
    feeds = {'Central Michigan': {'site': 'https://cmuchippewas.com', 'ics': '/calendar.ashx/calendar.ics?sport_id=3'},
             'Ball State': {'site': 'https://ballstatesports.com', 'ics': '/calendar.ashx/calendar.ics?sport_id=4'}}
    pages = {'https://cmuchippewas.com/calendar.ashx/calendar.ics?sport_id=3': ics('at Ball State\\nW 17-10'),
             'https://ballstatesports.com/calendar.ashx/calendar.ics?sport_id=4':
                 ics('Ball State vs Central Michigan\\nL 10-17', summary='[L] Ball State Football vs Central Michigan')}
    researcher = of.OfficialFeedResearcher(feeds, fetch=pages.__getitem__)
    report = researcher([GAME], NOW)[str(GAME['game_id'])]
    official = {'cmuchippewas.com', 'ballstatesports.com'}
    d = ar.verify(GAME, report, set(), official=official)
    assert (d['decision'], d['tier'], d['home_score'], d['away_score']) == ('publish', 'two_source', 10, 17)
    pages['https://ballstatesports.com/calendar.ashx/calendar.ics?sport_id=4'] = ics('vs Central Michigan\\nTV')
    researcher = of.OfficialFeedResearcher(feeds, fetch=pages.__getitem__)    # a new research round re-reads calendars
    d = ar.verify(GAME, researcher([GAME], NOW)[str(GAME['game_id'])], set(), official=official)
    assert (d['decision'], d['tier']) == ('publish', 'official')
    pages['https://ballstatesports.com/calendar.ashx/calendar.ics?sport_id=4'] = ics('vs Central Michigan\\nL 10-24',
                                                                                    summary='[L] Ball State Football vs Central Michigan')
    researcher = of.OfficialFeedResearcher(feeds, fetch=pages.__getitem__)
    assert ar.verify(GAME, researcher([GAME], NOW)[str(GAME['game_id'])], set(), official=official)['decision'] == 'conflict'


def test_feed_failures_and_missing_feeds_never_raise():
    def broken(url):
        raise TimeoutError('slow site')
    out = of.OfficialFeedResearcher({'Central Michigan': {'site': 'https://x.edu', 'ics': '/c.ics'}}, fetch=broken)([GAME], NOW)
    assert out[str(GAME['game_id'])] == {'status': 'unknown', 'claims': []}
    assert of.OfficialFeedResearcher({}, fetch=broken)([GAME], NOW)[str(GAME['game_id'])]['claims'] == []


def test_official_feed_rows_publish_only_when_their_own_adapter_is_enabled():
    feeds = {'Central Michigan': {'site': 'https://cmuchippewas.com', 'ics': '/c.ics'},
             'Ball State': {'site': 'https://ballstatesports.com', 'ics': '/b.ics'}}
    pages = {'https://cmuchippewas.com/c.ics': ics('at Ball State\\nW 17-10'),
             'https://ballstatesports.com/b.ics': ics('vs Central Michigan\\nL 10-17', summary='[L] Ball State Football vs Central Michigan')}
    researcher = of.OfficialFeedResearcher(feeds, fetch=pages.__getitem__)
    rows, ledger, _ = ar.research_round([GAME], None, researcher, NOW, adapter='official_feeds')
    assert len(rows) == 1 and rows[0]['adapter'] == 'official_feeds' and rows[0]['source'].startswith('https://')
    only_ai = {'enabled': True, 'sources': {}, 'adapters': {'ai_research': True, 'official_feeds': False}}
    only_official = {'enabled': True, 'sources': {}, 'adapters': {'ai_research': False, 'official_feeds': True}}
    assert ar.authorized_sources(only_ai, rows) == {}
    assert list(ar.authorized_sources(only_official, rows).values()) == ['official_feeds']


def test_registry_enables_free_official_sources_and_keeps_paid_ai_research_disabled():
    # Owner-authorized activation (issue #74, 2026-11-29). The paid AI adapter must stay off.
    import json
    from pathlib import Path
    registry = json.loads(Path('operations/rapid-sources.json').read_text())
    assert registry['enabled'] is True and registry['adapters'] == {'official_feeds': True, 'ai_research': False}
    workflow = Path('.github/workflows/event-watcher.yml').read_text()
    assert "OFFICIAL_RESULTS_ENABLED: ${{ vars.OFFICIAL_RESULTS_ENABLED || 'true' }}" in workflow
    assert "AI_RESEARCH_ENABLED: ${{ vars.AI_RESEARCH_ENABLED || 'false' }}" in workflow


def test_opponent_names_match_whole_words_only():
    from cfb_analytics.official_feeds import names_opponent
    assert names_opponent('[W] SMU Football vs Cal', ['California', 'Cal'])
    assert not names_opponent('Radio: Local 1340 AM - Calendar', ['Cal'])
    assert names_opponent('[L] University of Texas at El Paso Football at NIU', ['Northern Illinois', 'NIU'])
    assert not names_opponent('UNIUS vs Somebody', ['NIU'])


def test_audited_aliases_cover_opponent_spellings_used_by_school_calendars():
    """2026-11-29 audit: schools abbreviate opponents (Jax State, ULM, NIU, JMU, Cal...). Each must resolve."""
    from cfb_analytics.official_feeds import load_feeds
    feeds = load_feeds()
    for team, alias in [('Jacksonville State', 'Jax State'), ('UL Monroe', 'ULM'), ('Northern Illinois', 'NIU'),
                        ('James Madison', 'JMU'), ('California', 'Cal'), ('South Florida', 'USF'), ('East Carolina', 'ECU'),
                        ('App State', 'Appalachian State'), ('North Dakota State', 'NDSU'), ('Miami (OH)', 'Miami')]:
        assert alias in feeds[team]['aliases'], team


def test_utep_calendar_confirms_the_niu_final_with_the_alias():
    from cfb_analytics.official_feeds import load_feeds, result_from_ics
    ics = ("BEGIN:VCALENDAR\nBEGIN:VEVENT\nDTSTART:20261128T203000Z\nSUMMARY:[L] University of Texas at El Paso Football at NIU\n"
           "DESCRIPTION:[L] University of Texas at El Paso Football at NIU\\nL 24-31\\nRadio: 600 AM ESPN\\n\nEND:VEVENT\nEND:VCALENDAR")
    game = {'game_id': 1, 'home': 'Northern Illinois', 'away': 'UTEP', 'start_date': '2026-11-28T20:30:00.000Z'}
    names = ['Northern Illinois'] + load_feeds()['Northern Illinois']['aliases']
    assert result_from_ics(ics, game, 'UTEP', names) == {'status': 'final', 'home_score': 31, 'away_score': 24,
                                                         'overtime': False, 'game_date': '2026-11-28'}


def _conference_ics(*events):
    body = ''.join('BEGIN:VEVENT\nDTSTART:%s\nSUMMARY:%s\nDESCRIPTION:%s\\nTV: ESPN\\n\nEND:VEVENT\n' % e for e in events)
    return 'BEGIN:VCALENDAR\n' + body + 'END:VCALENDAR'


def test_conference_calendar_rows_are_oriented_from_either_members_view():
    from cfb_analytics.official_feeds import conference_result
    game = {'game_id': 1, 'home': 'TCU', 'away': 'Arizona', 'start_date': '2026-11-28T20:30:00.000Z'}
    ics = _conference_ics(('20261128T203000Z', '[W] Football Arizona vs  TCU', '[W] Football Arizona vs  TCU\\nW 29-28'),
                          ('20261128T203000Z', '[L] Football TCU at  Arizona', '[L] Football TCU at  Arizona\\nL 28-29'))
    found = conference_result(ics, game, ['TCU'], ['Arizona'])
    assert (found['home_score'], found['away_score'], found['status']) == (28, 29, 'final')
    other = {'game_id': 2, 'home': 'Utah', 'away': 'BYU', 'start_date': '2026-11-28T20:30:00.000Z'}
    assert conference_result(ics, other, ['Utah'], ['BYU']) is None


def test_conference_calendar_is_an_independent_official_family_and_fetched_once():
    from cfb_analytics import ai_research as ar
    from cfb_analytics.official_feeds import OfficialFeedResearcher
    games = [{'game_id': 1, 'home': 'TCU', 'away': 'Arizona', 'start_date': '2026-11-28T20:30:00.000Z'},
             {'game_id': 2, 'home': 'Baylor', 'away': 'Iowa State', 'start_date': '2026-11-28T20:30:00.000Z'}]
    ics = _conference_ics(('20261128T203000Z', '[W] Football Arizona vs  TCU', '[W] Football Arizona vs  TCU\\nW 29-28'),
                          ('20261128T203000Z', '[W] Football Baylor vs  Iowa State', '[W] Football Baylor vs  Iowa State\\nW 42-31'))
    calls = []
    conferences = {'Big 12': {'site': 'https://big12sports.com', 'ics': '/calendar.ashx/calendar.ics?sport_id=4'}}
    r = OfficialFeedResearcher({}, conferences=conferences, members={'Big 12': ['TCU', 'Arizona', 'Baylor', 'Iowa State']},
                               fetch=lambda url: calls.append(url) or ics, pause=0)
    reports = r(games, None)
    assert len(calls) == 1                                       # one request per calendar per research call
    claim = reports['2']['claims'][0]
    assert (claim['home_score'], claim['away_score']) == (42, 31)
    assert 'big12sports.com' in ar.load_official()               # official tier: a conference office
