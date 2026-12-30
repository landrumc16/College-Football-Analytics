"""Score confirmation by two independent official publishers (owner direction, 2026-12-30).

A provisional final seen on one official calendar is re-read until a second independent official publisher states the
same score. That makes it an authoritative final without CFBD (owner correction, 2026-12-30): status confirmed, team
records final, statistics pending until CFBD supplies them and reconciles the score. A disagreement never replaces the
shown score, and a CFBD correction keeps the independent record."""
import json
from datetime import datetime, timedelta, timezone

from cfb_analytics import ai_research as ar
from cfb_analytics.rapid_results import public_snapshot, transition

KICKOFF = datetime(2026, 12, 27, 1, 0, tzinfo=timezone.utc)
GAME = {'game_id': 401874430, 'home': 'Arizona', 'away': 'Duke', 'completed': False, 'home_score': None,
        'away_score': None, 'start_date': KICKOFF.isoformat().replace('+00:00', 'Z'), 'season_type': 'postseason'}
SCHEDULE = [GAME]
FIRST = KICKOFF + timedelta(hours=4)


def official(url, home, away):
    return {'url': url, 'publisher': '/'.join(url.split('/')[:3]), 'home_score': home, 'away_score': away,
            'published_at': None, 'attribution': None, 'overtime': False, 'final_stated': True, 'game_date': '2026-12-26'}


DUKE = 'https://goduke.com/calendar.ashx/calendar.ics?sport_id=5'
ACC = 'https://theacc.com/calendar.ashx/calendar.ics?sport_id=3'


def researcher(*claims):
    return lambda games, now: {str(GAME['game_id']): {'status': 'final', 'claims': list(claims)}}


def publish(state, rows):
    sources = ar.authorized_sources({'enabled': True, 'adapters': {'official_feeds': True}}, rows)
    for row in rows:
        state = transition(state, row, SCHEDULE, sources)
    return state


def single_source_state():
    rows, ledger, attempts = ar.research_round(SCHEDULE, None, researcher(official(DUKE, 24, 14)), FIRST,
                                               adapter='official_feeds')
    assert [(d['decision'], d['tier']) for d in ledger] == [('publish', 'official')]
    state = publish(None, rows)
    event = state['events'][0]
    assert event['status'] == 'provisional' and 'score_confirmation' not in event
    return state, attempts


def test_second_official_publisher_makes_the_final_authoritative_without_cfbd():
    state, attempts = single_source_state()
    later = FIRST + timedelta(hours=4)
    assert [g['game_id'] for g in ar.corroboration_due(SCHEDULE, state, later, attempts)] == [GAME['game_id']]
    rows, ledger, attempts = ar.research_round(SCHEDULE, state, researcher(official(DUKE, 24, 14), official(ACC, 24, 14)),
                                               later, attempts=attempts, adapter='official_feeds')
    assert [(d['decision'], d['tier'], d['corroboration']) for d in ledger] == [('publish', 'two_source', True)]
    assert attempts['corroborate:' + str(GAME['game_id'])]['count'] == 1
    state = publish(state, rows)
    event = state['events'][0]
    assert event['status'] == 'confirmed' and event['model_ingestion_allowed'] is True
    assert event['verified_by'] == 'two_official_sources' and event['verified_at'] == later.isoformat()
    assert event['statistics_verified'] is False and event['statistics_pending'] is True
    assert event['reconciliation'] == {'status': 'awaiting_cfbd_statistics'}
    assert event['score_confirmation'] == {'tier': 'two_official_sources', 'publishers': ['goduke.com', 'theacc.com'],
                                           'confirmed_at': later.isoformat()}
    public = public_snapshot(state, SCHEDULE)
    shown = public['events'][0]
    assert shown['display']['label'] == 'Verified Final — Two Official Sources'
    assert shown['display']['note'].startswith('Statistics await CFBD')
    assert public['records']['Duke']['provisional_games'] == 0
    # Once confirmed, it is not re-read again.
    assert ar.corroboration_due(SCHEDULE, state, later + timedelta(hours=6), attempts) == []


def test_a_disagreeing_or_lone_second_report_never_replaces_the_shown_score():
    state, attempts = single_source_state()
    later = FIRST + timedelta(hours=4)
    rows, ledger, _ = ar.research_round(SCHEDULE, state, researcher(official(DUKE, 24, 14), official(ACC, 24, 17)), later,
                                        attempts=attempts, adapter='official_feeds')
    assert rows == [] and ledger[0]['decision'] == 'conflict'
    rows, ledger, _ = ar.research_round(SCHEDULE, state, researcher(official(DUKE, 24, 14)), later, attempts=attempts,
                                        adapter='official_feeds')
    assert rows == [] and ledger[0]['decision'] == 'corroboration_pending'
    # Two non-official news reports are not two official publishers.
    news = [dict(official('https://apnews.com/x', 24, 14), final_stated=False),
            dict(official('https://www.local10.com/x', 24, 14), final_stated=False)]
    rows, ledger, _ = ar.research_round(SCHEDULE, state, researcher(*news), later, attempts=attempts,
                                        adapter='official_feeds')
    assert rows == [] and ledger[0]['decision'] == 'corroboration_pending'


def test_corroboration_is_bounded_and_skips_settled_games():
    state, attempts = single_source_state()
    later = FIRST + timedelta(hours=4)
    key = 'corroborate:' + str(GAME['game_id'])
    assert ar.corroboration_due(SCHEDULE, state, later, {key: {'last': later.isoformat(), 'count': 1}}) == []
    stale = (later - ar.CORROBORATION_INTERVAL).isoformat()
    assert ar.corroboration_due(SCHEDULE, state, later, {key: {'last': stale, 'count': ar.CORROBORATION_MAX_ATTEMPTS}}) == []
    assert ar.corroboration_due(SCHEDULE, state, KICKOFF + ar.CORROBORATION_WINDOW + timedelta(minutes=1), attempts) == []
    queued = {'events': state['events'] + [{'game_id': GAME['game_id']}]}
    assert ar.corroboration_due(SCHEDULE, queued, later, attempts) == []
    assert ar.corroboration_due([dict(GAME, completed=True)], state, later, attempts) == []


def test_cfbd_reconciliation_supersedes_the_official_confirmation():
    state, attempts = single_source_state()
    later = FIRST + timedelta(hours=4)
    rows, _, _ = ar.research_round(SCHEDULE, state, researcher(official(DUKE, 24, 14), official(ACC, 24, 14)), later,
                                   attempts=attempts, adapter='official_feeds')
    state = publish(state, rows)
    cfbd = {'kind': 'game_final', 'status': 'final', 'game_id': GAME['game_id'], 'home': 'Arizona', 'away': 'Duke',
            'home_score': 24, 'away_score': 14, 'source': 'https://api.collegefootballdata.com/games',
            'observed_at': (later + timedelta(days=1)).isoformat(), 'published_at': (later + timedelta(days=1)).isoformat()}
    agreed = transition(state, cfbd, SCHEDULE, {cfbd['source']: 'cfbd'}, authoritative=True)
    event = agreed['events'][0]
    assert event['status'] == 'confirmed' and event['model_ingestion_allowed'] is True and 'score_confirmation' not in event
    assert event['reconciliation'] == {'status': 'cfbd_agreed', 'reconciled_at': cfbd['observed_at']}
    assert event['independent_verification'] == {'home_score': 24, 'away_score': 14, 'verified_at': later.isoformat(),
                                                 'source': DUKE, 'publishers': ['goduke.com', 'theacc.com']}
    # A CFBD score that differs is a discrepancy: CFBD's score is shown as corrected and the independent one is kept.
    corrected = transition(state, dict(cfbd, home_score=27), SCHEDULE, {cfbd['source']: 'cfbd'}, authoritative=True)
    event = corrected['events'][0]
    assert (event['status'], event['home_score'], event['reconciliation']['status']) == ('corrected', 27, 'cfbd_corrected')
    assert event['independent_verification']['home_score'] == 24
    assert any(h['result'].get('verified_by') == 'two_official_sources' for h in corrected['history'])   # kept forever


def test_a_later_disagreeing_official_report_disputes_but_never_replaces_a_verified_final():
    state, attempts = single_source_state()
    later = FIRST + timedelta(hours=4)
    rows, _, _ = ar.research_round(SCHEDULE, state, researcher(official(DUKE, 24, 14), official(ACC, 24, 14)), later,
                                   attempts=attempts, adapter='official_feeds')
    state = publish(state, rows)
    other = dict(rows[0], home_score=24, away_score=17, observed_at=(later + timedelta(hours=1)).isoformat())
    state = publish(state, [other])
    event = state['events'][0]
    assert (event['status'], event['away_score']) == ('disputed', 14)


def test_feed_contract_accepts_the_independently_verified_final():
    """The page's fail-closed parser accepts 'confirmed' only with a verification time; the event carries one."""
    state, attempts = single_source_state()
    later = FIRST + timedelta(hours=4)
    rows, _, _ = ar.research_round(SCHEDULE, state, researcher(official(DUKE, 24, 14), official(ACC, 24, 14)), later,
                                   attempts=attempts, adapter='official_feeds')
    shown = json.loads(json.dumps(public_snapshot(publish(state, rows), SCHEDULE)))['events'][0]
    assert shown['status'] == 'confirmed' and shown['verified_at'] and shown['model_ingestion_allowed'] is True
    assert isinstance(shown['statistics_pending'], bool)
