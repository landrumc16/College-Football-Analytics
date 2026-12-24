"""Verified official finals as the engine's results input when CFBD is unavailable (official_results.py, report.py)."""
import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from cfb_analytics import official_results as off

NOW = datetime(2027, 9, 6, 12, tzinfo=timezone.utc)
FBS = {'Texas Tech', 'Utah', 'Kansas', 'Miami (FL)'}


def game(gid, home, away, kickoff, completed=False, hs=None, as_=None):
    return {'game_id': gid, 'season': 2027, 'week': 1, 'home': home, 'away': away, 'completed': completed,
            'home_score': hs, 'away_score': as_, 'neutral_site': False, 'start_date': kickoff}


def final(gid, home, away, hs, as_, observed='2027-09-06T03:00:00+00:00', tier='two_source', conflicts=()):
    return {'kind': 'game_final', 'status': 'final', 'game_id': gid, 'home': home, 'away': away, 'home_score': hs,
            'away_score': as_, 'observed_at': observed, 'confirmation_tier': tier, 'conflicts': list(conflicts),
            'evidence': [{'family': 'texastech.com', 'official_final': True}, {'family': 'big12sports.com', 'official_final': True}]}


def inbox(tmp_path, *observations):
    d = tmp_path / 'inbox'
    d.mkdir(exist_ok=True)
    for i, ob in enumerate(observations):
        (d / f'b{i}.json').write_text(json.dumps({'batch_id': f'b{i}', 'observations': [{'observation': ob}]}))
    return d


SNAP = {'season': 2027, 'retrieved_at': '2027-09-01T00:00:00+00:00', 'source': 'collegefootballdata.com/games',
        'summary': {'scheduled': 3, 'completed': 1, 'pending': 2},
        'games': [game(1, 'Texas Tech', 'Utah', '2027-09-05T23:00:00Z'),
                  game(2, 'Kansas', 'Miami', '2027-09-05T20:00:00Z', True, 20, 24),
                  game(3, 'Kansas', 'Texas Tech', '2027-09-12T23:00:00Z')]}


def test_a_verified_official_final_completes_a_pending_game_and_the_input_is_ready(tmp_path):
    finals, disputed = off.eligible_finals(inbox(tmp_path, final(1, 'Texas Tech', 'Utah', 31, 28)))
    out = off.apply(SNAP, finals, FBS, now=NOW, disputed=disputed)
    g = next(g for g in out['games'] if g['game_id'] == 1)
    assert (g['completed'], g['home_score'], g['away_score']) == (True, 31, 28)
    r = out['official_results']
    assert r['ready'] and r['verified_at'] == NOW.isoformat() and r['overdue_fbs_games'] == []
    assert r['status'] == 'current' and r['schedule_current'] and not r['season_complete'] and r['reasons'] == []
    assert r['applied'][0]['tier'] == 'two_source' and r['applied'][0]['publishers'] == ['big12sports.com', 'texastech.com']
    assert out['retrieved_at'] == SNAP['retrieved_at'] and r['cfbd_retrieved_at'] == SNAP['retrieved_at']
    assert out['summary']['completed'] == 2 and SNAP['games'][0]['completed'] is False   # the input is not modified


def test_an_fbs_game_still_without_a_result_keeps_the_input_from_being_ready(tmp_path):
    out = off.apply(SNAP, {}, FBS, now=NOW)
    assert out['official_results']['overdue_fbs_games'] == [1]
    assert out['official_results']['ready'] is False and out['official_results']['verified_at'] is None
    # A game that has not kicked off (or is within five hours of kickoff) is not overdue.
    early = off.apply(SNAP, {}, FBS, now=datetime(2027, 9, 6, 3, tzinfo=timezone.utc))
    assert early['official_results']['ready'] is True


def test_unverified_conflicting_or_disputed_finals_are_never_applied(tmp_path):
    finals, disputed = off.eligible_finals(inbox(
        tmp_path,
        final(1, 'Texas Tech', 'Utah', 31, 28, tier='provisional'),
        final(3, 'Kansas', 'Texas Tech', 10, 3, conflicts=['kusports.example']),
    ))
    assert finals == {} and disputed == []
    finals, disputed = off.eligible_finals(inbox(tmp_path, final(1, 'Texas Tech', 'Utah', 31, 28),
                                                 final(1, 'Texas Tech', 'Utah', 28, 31, observed='2027-09-06T04:00:00+00:00')))
    assert finals == {} and disputed == [1]


def test_cfbd_results_are_never_changed_and_a_disagreement_blocks_readiness(tmp_path):
    finals, _ = off.eligible_finals(inbox(tmp_path, final(1, 'Texas Tech', 'Utah', 31, 28), final(2, 'Kansas', 'Miami (FL)', 21, 24)))
    out = off.apply(SNAP, finals, FBS, now=NOW)
    g = next(g for g in out['games'] if g['game_id'] == 2)
    r = out['official_results']
    assert (g['home_score'], g['away_score']) == (20, 24) and r['cfbd_disagreements'] == [2]
    assert r['ready'] is False and r['status'] == 'incomplete' and any('disagree with CFBD' in x for x in r['reasons'])


def test_conflicting_verified_finals_for_a_scheduled_fbs_game_block_readiness(tmp_path):
    finals, disputed = off.eligible_finals(inbox(tmp_path, final(1, 'Texas Tech', 'Utah', 31, 28),
                                                 final(1, 'Texas Tech', 'Utah', 28, 31, observed='2027-09-06T04:00:00+00:00')))
    early = datetime(2027, 9, 6, 3, tzinfo=timezone.utc)
    r = off.apply(SNAP, finals, FBS, now=early, disputed=disputed)['official_results']
    assert r['ready'] is False and any('conflicting verified finals' in x for x in r['reasons'])
    # A disputed game that is not on the schedule (e.g. a bowl) does not affect the ratings input.
    assert off.apply(SNAP, {}, FBS, now=early, disputed=[999])['official_results']['ready'] is True


def test_every_listed_game_having_a_result_is_not_enough_when_the_schedule_is_outdated(tmp_path):
    """Owner directive (2026-12-24): an outdated schedule can miss added or moved games, so completeness of its own
    list proves nothing. In season it must be at most seven days old; afterwards, retrieved after the last FBS game."""
    finals, _ = off.eligible_finals(inbox(tmp_path, final(1, 'Texas Tech', 'Utah', 31, 28),
                                          final(3, 'Kansas', 'Texas Tech', 10, 3, observed='2027-09-13T04:00:00+00:00')))
    later = datetime(2027, 9, 14, 12, tzinfo=timezone.utc)          # 13 days after retrieval; every listed game final
    r = off.apply(SNAP, finals, FBS, now=later)['official_results']
    assert r['overdue_fbs_games'] == [] and r['ready'] is False and not r['schedule_current'] and not r['season_complete']
    assert any('schedule not refreshed' in x for x in r['reasons'])
    final_schedule = {**SNAP, 'retrieved_at': '2027-12-15T00:00:00+00:00',
                      'games': [{**g, 'completed': True, 'home_score': 1, 'away_score': 0} for g in SNAP['games']]}
    r = off.apply(final_schedule, {}, FBS, now=datetime(2028, 1, 20, tzinfo=timezone.utc))['official_results']
    assert r['ready'] and r['season_complete'] and r['status'] == 'complete_regular_season'


def test_a_final_observed_before_kickoff_or_for_other_teams_is_not_applied(tmp_path):
    finals, _ = off.eligible_finals(inbox(tmp_path, final(1, 'Texas Tech', 'Utah', 31, 28, observed='2027-09-05T22:00:00+00:00')))
    assert off.apply(SNAP, finals, FBS, now=NOW)['official_results']['applied'] == []
    finals, _ = off.eligible_finals(inbox(tmp_path, final(1, 'Texas Tech', 'BYU', 31, 28)))
    assert off.apply(SNAP, finals, FBS, now=NOW)['official_results']['applied'] == []


def test_the_report_builder_uses_the_verification_time_and_refuses_an_incomplete_input(tmp_path):
    """Production data: the retained CFBD snapshot (2026 regular season complete) with the verified inbox reproduces the
    published ratings and forecasts; the report records the official input, and an incomplete input is refused."""
    root = Path(__file__).resolve().parents[1]
    report = root / 'data/season-2026-report.json'
    if not report.exists():
        pytest.skip('no committed report')
    for name in ('season-2026-report.json', 'pregame-2026-history.json'):
        (tmp_path / name).write_bytes((root / 'data' / name).read_bytes())
    snapshot = json.loads((root / 'data/cfbd-2026-games.json').read_text())
    from cfb_analytics.parity import load_baseline
    finals, disputed = off.eligible_finals(root / 'operations/rapid-inbox')
    official = off.apply(snapshot, finals, {t['name'] for t in load_baseline()[0]}, disputed=disputed)
    assert official['official_results']['ready'] and official['official_results']['overdue_fbs_games'] == []
    path = tmp_path / 'official.json'
    path.write_text(json.dumps(official))
    run = lambda: subprocess.run([sys.executable, '-m', 'cfb_analytics.report', '--season', '2026', '--snapshot', str(path),
                                  '--output', str(tmp_path / 'season-2026-report.json')], cwd=root, capture_output=True, text=True, timeout=900)
    done = run()
    assert done.returncode == 0, done.stderr[-2000:]
    rebuilt, published = json.loads((tmp_path / 'season-2026-report.json').read_text()), json.loads(report.read_text())
    fresh = rebuilt['data_freshness']
    assert fresh['source'] == 'cfbd_retained_with_official_finals'
    assert fresh['ratings_inputs_verified_at'] == official['official_results']['verified_at']
    assert fresh['ratings_inputs_status'] == 'complete_regular_season'       # 2026: retrieved after the last game
    # The detailed statistics keep the CFBD date: verified results never make them look current.
    assert fresh['retrieved_at'] == snapshot['retrieved_at'] and rebuilt['retrieved_at'] == snapshot['retrieved_at']
    rank = lambda r: {t['team']: (t['rank'], round(t['rating'], 9)) for t in r['rankings']}
    pick = lambda r: {p['game_id']: (round(p['home_margin'], 9), round(p['home_win_probability'], 9)) for p in r['predictions']}
    assert rank(rebuilt) == rank(published) and pick(rebuilt) == pick(published)
    official['official_results'].update(ready=False, verified_at=None)
    path.write_text(json.dumps(official))
    refused = run()
    assert refused.returncode != 0 and 'awaiting verified finals' in refused.stderr
