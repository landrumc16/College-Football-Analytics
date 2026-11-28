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
    d = ar.verify(GAME, researcher([GAME], NOW)[str(GAME['game_id'])], set(), official=official)
    assert (d['decision'], d['tier']) == ('publish', 'official')
    pages['https://ballstatesports.com/calendar.ashx/calendar.ics?sport_id=4'] = ics('vs Central Michigan\\nL 10-24',
                                                                                    summary='[L] Ball State Football vs Central Michigan')
    assert ar.verify(GAME, researcher([GAME], NOW)[str(GAME['game_id'])], set(), official=official)['decision'] == 'conflict'


def test_feed_failures_and_missing_feeds_never_raise():
    def broken(url):
        raise TimeoutError('slow site')
    out = of.OfficialFeedResearcher({'Central Michigan': {'site': 'https://x.edu', 'ics': '/c.ics'}}, fetch=broken)([GAME], NOW)
    assert out[str(GAME['game_id'])] == {'status': 'unknown', 'claims': []}
    assert of.OfficialFeedResearcher({}, fetch=broken)([GAME], NOW)[str(GAME['game_id'])]['claims'] == []
