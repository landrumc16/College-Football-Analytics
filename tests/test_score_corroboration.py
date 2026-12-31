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


DUKE = 'https://goduke.com/calendar.ashx/calendar.ics?sport_id=5'
ACC = 'https://theacc.com/calendar.ashx/calendar.ics?sport_id=3'           # republishes Duke's own entry
ARIZONA = 'https://arizonawildcats.com/calendar.ashx/calendar.ics?sport_id=3'
# The original entry behind each calendar, as official_feeds records it (source_independence.py).
UPSTREAM = {DUKE: 'Duke', ACC: 'Duke', ARIZONA: 'Arizona'}


def official(url, home, away):
    return {'url': url, 'publisher': '/'.join(url.split('/')[:3]), 'home_score': home, 'away_score': away,
            'published_at': None, 'attribution': None, 'overtime': False, 'final_stated': True, 'game_date': '2026-12-26',
            **({'upstream': UPSTREAM[url]} if url in UPSTREAM else {})}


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
    rows, ledger, attempts = ar.research_round(SCHEDULE, state, researcher(official(DUKE, 24, 14), official(ARIZONA, 24, 14)),
                                               later, attempts=attempts, adapter='official_feeds')
    assert [(d['decision'], d['tier'], d['corroboration']) for d in ledger] == [('publish', 'two_source', True)]
    assert attempts['corroborate:' + str(GAME['game_id'])]['count'] == 1
    state = publish(state, rows)
    event = state['events'][0]
    assert event['status'] == 'confirmed' and event['model_ingestion_allowed'] is True
    assert event['verified_by'] == 'two_official_sources' and event['verified_at'] == later.isoformat()
    assert event['statistics_verified'] is False and event['statistics_pending'] is True
    assert event['reconciliation'] == {'status': 'awaiting_cfbd_statistics'}
    assert event['score_confirmation'] == {'tier': 'two_official_sources', 'publishers': ['arizonawildcats.com', 'goduke.com'],
                                           'entries': ['entry:Arizona', 'entry:Duke'], 'confirmed_at': later.isoformat()}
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
    rows, ledger, _ = ar.research_round(SCHEDULE, state, researcher(official(DUKE, 24, 14), official(ARIZONA, 24, 17)), later,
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
    rows, _, _ = ar.research_round(SCHEDULE, state, researcher(official(DUKE, 24, 14), official(ARIZONA, 24, 14)), later,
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
                                                 'source': ARIZONA, 'publishers': ['arizonawildcats.com', 'goduke.com']}
    assert event['verified_by'] == 'two_official_sources'           # so a later CFBD change is reviewed, not applied
    assert public_snapshot(agreed, SCHEDULE)['events'][0]['display']['label'] == 'Verified Final'


def verified_state():
    state, attempts = single_source_state()
    later = FIRST + timedelta(hours=4)
    rows, _, _ = ar.research_round(SCHEDULE, state, researcher(official(DUKE, 24, 14), official(ARIZONA, 24, 14)), later,
                                   attempts=attempts, adapter='official_feeds')
    return publish(state, rows), later


def cfbd_row(at, home=24, away=14):
    return {'kind': 'game_final', 'status': 'final', 'game_id': GAME['game_id'], 'home': 'Arizona', 'away': 'Duke',
            'home_score': home, 'away_score': away, 'source': 'https://api.collegefootballdata.com/games',
            'observed_at': at.isoformat(), 'published_at': at.isoformat()}


CFBD_SOURCES = {'https://api.collegefootballdata.com/games': 'cfbd'}


def test_cfbd_disagreement_is_reviewed_not_assumed_correct():
    state, later = verified_state()
    # CFBD reports 27-14 against the two official publishers' 24-14: the shown score does not change.
    review = transition(state, cfbd_row(later + timedelta(days=1), 27), SCHEDULE, CFBD_SOURCES, authoritative=True)
    event = review['events'][0]
    assert (event['status'], event['home_score'], event['away_score']) == ('disputed', 24, 14)
    assert event['model_ingestion_allowed'] is False and event['source'] == ARIZONA
    assert event['reconciliation']['status'] == 'cfbd_disagrees_under_review'
    assert [(e['source'], e['home_score']) for e in event['competing_evidence']] == [('cfbd', 27)]
    assert event['independent_verification']['publishers'] == ['arizonawildcats.com', 'goduke.com']
    public = public_snapshot(review, SCHEDULE)
    assert public['events'][0]['display']['label'] == 'Final Under Review — Sources Disagree'
    assert 'CFBD reports 14–27' in public['events'][0]['display']['note']
    assert public['records']['Duke']['provisional_games'] == 1          # the record is marked until the review closes
    # CFBD repeating its score is not new evidence: the review stays open, with both reports kept.
    again = transition(review, cfbd_row(later + timedelta(days=2), 27), SCHEDULE, CFBD_SOURCES, authoritative=True)
    assert again['events'][0]['status'] == 'disputed' and len(again['events'][0]['competing_evidence']) == 2
    # A lone official re-read is kept as evidence and settles nothing.
    lone = {**cfbd_row(later + timedelta(days=3), 27), 'source': ACC, 'confirmation_tier': 'official'}
    sources = {ACC: 'official_feed', **CFBD_SOURCES}
    lone_state = transition(again, lone, [dict(GAME, completed=True, home_score=27, away_score=14)], sources)
    assert lone_state['events'][0]['status'] == 'disputed' and lone_state['events'][0]['home_score'] == 24
    assert lone_state['events'][0]['competing_evidence'][-1]['source'] == 'official'


def test_review_closes_only_when_the_sources_agree():
    state, later = verified_state()
    review = transition(state, cfbd_row(later + timedelta(days=1), 27), SCHEDULE, CFBD_SOURCES, authoritative=True)
    # CFBD revises to the independently verified score.
    revised = transition(review, cfbd_row(later + timedelta(days=2)), SCHEDULE, CFBD_SOURCES, authoritative=True)
    event = revised['events'][0]
    assert (event['status'], event['home_score'], event['model_ingestion_allowed']) == ('confirmed', 24, True)
    assert event['reconciliation']['status'] == 'cfbd_revised_to_independent'
    assert [e['home_score'] for e in event['competing_evidence']] == [27, 24]
    # Or two official publishers revise to CFBD's score: CFBD's score becomes the authoritative correction.
    two = {**cfbd_row(later + timedelta(days=2), 27), 'source': ACC, 'confirmation_tier': 'two_source',
           'evidence': [{'family': f, 'official_final': True, 'vetted': True} for f in ('arizonawildcats.com', 'goduke.com')]}
    sources = {ACC: 'official_feed', **CFBD_SOURCES}
    corrected = transition(review, two, [dict(GAME, completed=True, home_score=27, away_score=14)], sources)
    event = corrected['events'][0]
    assert (event['status'], event['home_score'], event['model_ingestion_allowed']) == ('corrected', 27, True)
    assert event['reconciliation']['status'] == 'official_sources_agree_with_cfbd'
    assert event['independent_verification']['home_score'] == 24       # the original verification is kept
    assert all(h['result'].get('competing_evidence') is not None for h in corrected['history'][-2:])


def test_a_later_disagreeing_official_report_disputes_but_never_replaces_a_verified_final():
    state, attempts = single_source_state()
    later = FIRST + timedelta(hours=4)
    rows, _, _ = ar.research_round(SCHEDULE, state, researcher(official(DUKE, 24, 14), official(ARIZONA, 24, 14)), later,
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
    rows, _, _ = ar.research_round(SCHEDULE, state, researcher(official(DUKE, 24, 14), official(ARIZONA, 24, 14)), later,
                                   attempts=attempts, adapter='official_feeds')
    shown = json.loads(json.dumps(public_snapshot(publish(state, rows), SCHEDULE)))['events'][0]
    assert shown['status'] == 'confirmed' and shown['verified_at'] and shown['model_ingestion_allowed'] is True
    assert isinstance(shown['statistics_pending'], bool)


def test_a_final_under_cfbd_review_is_re_read_within_the_same_bounds():
    state, later = verified_state()
    review = transition(state, cfbd_row(later + timedelta(days=1), 27), SCHEDULE, CFBD_SOURCES, authoritative=True)
    completed = [dict(GAME, completed=True, home_score=27, away_score=14)]
    at = later + timedelta(days=1, hours=1)
    assert [g['game_id'] for g in ar.corroboration_due(completed, review, at)] == [GAME['game_id']]
    key = 'corroborate:' + str(GAME['game_id'])
    assert ar.corroboration_due(completed, review, at, {key: {'last': at.isoformat(), 'count': 1}}) == []
    assert ar.corroboration_due(completed, state, at) == []            # a verified final without a dispute is not


def test_under_review_two_official_publishers_revising_to_cfbd_are_published_as_evidence():
    state, later = verified_state()
    review = transition(state, cfbd_row(later + timedelta(days=1), 27), SCHEDULE, CFBD_SOURCES, authoritative=True)
    completed = [dict(GAME, completed=True, home_score=27, away_score=14)]
    at = later + timedelta(days=1, hours=1)
    rows, ledger, _ = ar.research_round(completed, review, researcher(official(DUKE, 27, 14), official(ARIZONA, 27, 14)), at,
                                        adapter='official_feeds')
    assert [(d['decision'], d['corroboration']) for d in ledger] == [('publish', True)]
    sources = {**ar.authorized_sources({'enabled': True, 'adapters': {'official_feeds': True}}, rows), **CFBD_SOURCES}
    event = transition(review, rows[0], completed, sources)['events'][0]
    assert (event['status'], event['home_score']) == ('corrected', 27)
    assert event['reconciliation']['status'] == 'official_sources_agree_with_cfbd'
    # A third score from the officials is neither the shown score nor CFBD's: not published.
    rows, ledger, _ = ar.research_round(completed, review, researcher(official(DUKE, 30, 14), official(ARIZONA, 30, 14)), at,
                                        adapter='official_feeds')
    assert rows == [] and ledger[0]['decision'] == 'corroboration_pending'


def test_a_conference_copy_of_the_same_schools_entry_is_not_a_second_source():
    """Production evidence (2026-12-31): the ACC calendar republishes each member's own entry ("[L] Football Louisville
    vs Auburn", "L 17-61", Louisville's radio and tickets). Duke's calendar and the ACC's copy are one entry."""
    state, attempts = single_source_state()
    later = FIRST + timedelta(hours=4)
    rows, ledger, attempts = ar.research_round(SCHEDULE, state, researcher(official(DUKE, 24, 14), official(ACC, 24, 14)),
                                               later, attempts=attempts, adapter='official_feeds')
    assert [(d['decision'], d['tier']) for d in ledger if d['decision'] != 'corroboration_pending'] in ([], [('publish', 'official')])
    state = publish(state, rows)
    assert state['events'][0]['status'] == 'provisional' and 'verified_by' not in state['events'][0]


def test_a_provisional_final_is_re_read_every_two_minutes_at_first_then_every_three_hours():
    state, attempts = single_source_state()
    gid = str(GAME['game_id'])
    soon = FIRST + timedelta(minutes=3)
    assert [g['game_id'] for g in ar.corroboration_due(SCHEDULE, state, soon, {'corroborate:' + gid: {'last': FIRST.isoformat(), 'count': 1}})]
    late = {'corroborate:' + gid: {'last': FIRST.isoformat(), 'count': ar.CORROBORATION_FAST_ATTEMPTS}}
    assert ar.corroboration_due(SCHEDULE, state, soon, late) == []
    assert ar.corroboration_due(SCHEDULE, state, FIRST + timedelta(hours=3, minutes=1), late)
