"""Score confirmation by two independent official publishers (owner direction, 2026-12-30).

A provisional final seen on one official calendar is re-read until a second independent official publisher states the
same score. That confirms the score only: the status stays provisional, statistics wait for CFBD and model ingestion
is unchanged. A disagreement never replaces the shown score."""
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


def test_second_official_publisher_confirms_the_score_only():
    state, attempts = single_source_state()
    later = FIRST + timedelta(hours=4)
    assert [g['game_id'] for g in ar.corroboration_due(SCHEDULE, state, later, attempts)] == [GAME['game_id']]
    rows, ledger, attempts = ar.research_round(SCHEDULE, state, researcher(official(DUKE, 24, 14), official(ACC, 24, 14)),
                                               later, attempts=attempts, adapter='official_feeds')
    assert [(d['decision'], d['tier'], d['corroboration']) for d in ledger] == [('publish', 'two_source', True)]
    assert attempts['corroborate:' + str(GAME['game_id'])]['count'] == 1
    state = publish(state, rows)
    event = state['events'][0]
    assert event['status'] == 'provisional' and event['model_ingestion_allowed'] is False
    assert event['score_confirmation'] == {'tier': 'two_official_sources', 'publishers': ['goduke.com', 'theacc.com'],
                                           'confirmed_at': later.isoformat()}
    public = public_snapshot(state, SCHEDULE)
    shown = public['events'][0]
    assert shown['display']['label'] == 'Final — Score Confirmed by Two Official Sources'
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
    state = transition(state, cfbd, SCHEDULE, {cfbd['source']: 'cfbd'}, authoritative=True)
    event = state['events'][0]
    assert event['status'] == 'confirmed' and event['model_ingestion_allowed'] is True and 'score_confirmation' not in event


def test_feed_status_contract_is_unchanged_for_confirmed_scores():
    state, attempts = single_source_state()
    later = FIRST + timedelta(hours=4)
    rows, _, _ = ar.research_round(SCHEDULE, state, researcher(official(DUKE, 24, 14), official(ACC, 24, 14)), later,
                                   attempts=attempts, adapter='official_feeds')
    public = public_snapshot(publish(state, rows), SCHEDULE)
    assert json.loads(json.dumps(public))['events'][0]['status'] == 'provisional'     # unchanged contract for older clients
