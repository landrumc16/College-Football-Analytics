"""Source independence counts original entries, not websites (owner direction, 2026-12-31).

Production evidence: a Sidearm conference calendar republishes each member school's own schedule entry, written from
that school's side. A school's calendar and its conference's copy are one entry; independence needs both schools' own
entries (or another independent official publisher)."""
import copy
from datetime import datetime, timedelta, timezone

from cfb_analytics import official_feeds as of
from cfb_analytics import source_independence as si

WHERE = {'schools': {'gocards.com': 'Louisville', 'auburntigers.com': 'Auburn', 'texastech.com': 'Texas Tech'},
         'conferences': {'theacc.com': 'ACC', 'big12sports.com': 'Big 12', 'secsports.com': 'SEC'},
         'members': {'ACC': {'Louisville', 'Miami (FL)'}, 'Big 12': {'Texas Tech'}, 'SEC': {'Auburn'}}}
GAME = {'game_id': 1, 'home': 'Auburn', 'away': 'Louisville'}
NOW = '2026-12-31T04:00:00+00:00'


def ev(family, upstream=None):
    return {'family': family, 'official_final': True, 'vetted': True, **({'upstream': upstream} if upstream else {})}


def state(evidence, event_extra, home=61, away=17, tier='two_source'):
    row = {'game_id': 1, 'home': 'Auburn', 'away': 'Louisville', 'home_score': home, 'away_score': away,
           'observed_at': '2026-12-30T20:46:17+00:00', 'confirmation_tier': tier, 'conflicts': [], 'evidence': evidence}
    event = {'game_id': 1, 'home': 'Auburn', 'away': 'Louisville', 'home_score': 61, 'away_score': 17,
             'observed_at': row['observed_at'], **event_extra}
    return {'revision': 4, 'events': [event], 'history': [{'id': 'h', 'observation': row, 'authoritative': False, 'result': copy.deepcopy(event)}]}


VERIFIED = {'status': 'confirmed', 'verified_by': 'two_official_sources', 'model_ingestion_allowed': True,
            'verified_at': '2026-12-30T20:46:17+00:00', 'reconciliation': {'status': 'awaiting_cfbd_statistics'},
            'score_confirmation': {'tier': 'two_official_sources', 'publishers': ['gocards.com', 'theacc.com']}}
PROVISIONAL = {'status': 'provisional', 'model_ingestion_allowed': False, 'verified_at': None}


def test_entries_follow_the_original_school_entry():
    assert si.entry_of(ev('gocards.com'), GAME, WHERE) == 'entry:Louisville'
    assert si.entry_of(ev('theacc.com'), GAME, WHERE) == 'entry:Louisville'          # the ACC copies its member's entry
    assert si.entry_of(ev('anything.com', 'Auburn'), GAME, WHERE) == 'entry:Auburn'   # stated by the adapter
    both = {'game_id': 2, 'home': 'Miami (FL)', 'away': 'Louisville'}
    assert si.entry_of(ev('theacc.com'), both, WHERE) is None                         # either member: never counted
    assert si.entry_of(ev('apnews.com'), GAME, WHERE) == 'apnews.com'


def test_a_verification_on_one_entry_is_withdrawn_and_logged_without_touching_history():
    before = state([ev('gocards.com'), ev('theacc.com')], VERIFIED)
    after = si.review(before, [GAME], WHERE, NOW)
    event = after['events'][0]
    assert event['status'] == 'provisional' and event['model_ingestion_allowed'] is False
    assert 'verified_by' not in event and 'score_confirmation' not in event and event['verified_at'] is None
    assert event['independence_review']['decision'] == 'withdrawn' and event['independence_review']['entries'] == ['entry:Louisville']
    assert after['independence_reviews'] == [event['independence_review']] and after['revision'] == 5
    assert after['history'] == before['history']                                     # the archive is never rewritten
    assert si.review(after, [GAME], WHERE, NOW) == after                              # idempotent


def test_a_provisional_final_with_both_schools_reports_is_verified_from_stored_evidence():
    before = state([ev('gocards.com'), ev('theacc.com'), ev('auburntigers.com')], PROVISIONAL)
    event = si.review(before, [GAME], WHERE, NOW)['events'][0]
    assert event['status'] == 'confirmed' and event['verified_by'] == 'two_official_sources'
    assert event['verified_at'] == '2026-12-30T20:46:17+00:00'                       # when both reports were observed
    assert event['score_confirmation']['basis'] == 'stored_evidence' and event['score_confirmation']['applied_at'] == NOW
    assert event['score_confirmation']['entries'] == ['entry:Auburn', 'entry:Louisville']
    assert event['statistics_verified'] is False and event['reconciliation'] == {'status': 'awaiting_cfbd_statistics'}


def test_nothing_is_verified_from_disagreeing_conflicting_or_single_entry_evidence():
    for evidence, extra in (([ev('gocards.com'), ev('theacc.com')], {}),
                            ([ev('gocards.com'), ev('auburntigers.com')], {'conflicts': [{'families': ['x']}]})):
        s = state(evidence, PROVISIONAL)
        s['history'][0]['observation'].update(extra)
        assert si.review(s, [GAME], WHERE, NOW)['events'][0]['status'] == 'provisional'
    other_score = state([ev('gocards.com'), ev('auburntigers.com')], PROVISIONAL, home=60)
    assert si.review(other_score, [GAME], WHERE, NOW)['events'][0]['status'] == 'provisional'


def test_a_cfbd_reconciled_final_is_left_as_cfbd_confirmed_it():
    agreed = dict(VERIFIED, reconciliation={'status': 'cfbd_agreed'})
    s = state([ev('gocards.com'), ev('theacc.com')], agreed)
    assert si.review(s, [GAME], WHERE, NOW) == s


def test_official_claims_name_their_upstream_entry():
    kickoff = datetime(2026, 12, 30, 16, 30, tzinfo=timezone.utc)
    game = {'game_id': 1, 'home': 'Auburn', 'away': 'Louisville', 'start_date': kickoff.isoformat()}
    ics = ('BEGIN:VCALENDAR\nBEGIN:VEVENT\nDTSTART:20261230T163000Z\nSUMMARY:[L] Football Louisville vs  Auburn\n'
           'DESCRIPTION:[L] Football Louisville vs  Auburn\\nL 17-61\\nRadio: 93.9 The Ville\nEND:VEVENT\nEND:VCALENDAR\n')
    found = of.conference_result(ics, game, ['Auburn'], ['Louisville'])
    assert (found['home_score'], found['away_score'], found['member']) == (61, 17, 'Louisville')
    research = of.OfficialFeedResearcher(feeds={'Louisville': {'site': 'https://gocards.com', 'ics': '/c.ics'}},
                                         conferences={'ACC': {'site': 'https://theacc.com', 'ics': '/c.ics'}},
                                         members={'ACC': ['Louisville']}, fetch=lambda url: ics.replace('[L] Football Louisville vs  Auburn', '[L] Football vs Auburn') if 'gocards' in url else ics)
    claims = research([game], kickoff + timedelta(hours=4))['1']['claims']
    assert sorted(c['upstream'] for c in claims) == ['Louisville', 'Louisville']
