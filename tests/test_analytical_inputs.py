"""The results the ratings read when sources disagree or a result is missing (owner decisions, 2026-12-30).

The complete lifecycle is tested before activation:
- a final is verified independently;
- CFBD disagrees and the final is reviewed;
- the ratings read the verified score, and the outputs are disclosed as provisional;
- either resolution closes the review;
- the recalculation then reads the agreed score.
Missing games follow the same pattern. Forecasts already issued are never rewritten.
"""
import copy
import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from cfb_analytics import analytical_inputs as ai
from cfb_analytics import independent_results as ir
from cfb_analytics import official_results as off
from cfb_analytics.forecast_ledger import archive_pending
from cfb_analytics.rapid_results import public_snapshot, transition

ROOT = Path(__file__).resolve().parents[1]
CFBD_URL = 'https://api.collegefootballdata.com/games'
DUKE = 'https://goduke.com/calendar.ashx/calendar.ics?sport_id=5'
ACC = 'https://theacc.com/calendar.ashx/calendar.ics?sport_id=3'
KICKOFF = datetime(2026, 9, 5, 23, tzinfo=timezone.utc)
GAME = {'game_id': 7, 'home': 'Arizona', 'away': 'Duke', 'completed': False, 'home_score': None, 'away_score': None,
        'start_date': KICKOFF.isoformat().replace('+00:00', 'Z')}
SOURCES = {DUKE: 'official_feed', ACC: 'official_feed', CFBD_URL: 'cfbd'}


def official_row(at, home=24, away=14, publishers=('arizonawildcats.com', 'goduke.com')):
    return {'kind': 'game_final', 'status': 'final', 'game_id': 7, 'home': 'Arizona', 'away': 'Duke', 'home_score': home,
            'away_score': away, 'source': DUKE, 'observed_at': at.isoformat(), 'published_at': at.isoformat(),
            'confirmation_tier': 'two_source' if len(publishers) > 1 else 'official', 'conflicts': [],
            'evidence': [{'family': f, 'official_final': True, 'vetted': True} for f in publishers]}


def cfbd_row(at, home=24, away=14):
    return {'kind': 'game_final', 'status': 'final', 'game_id': 7, 'home': 'Arizona', 'away': 'Duke', 'home_score': home,
            'away_score': away, 'source': CFBD_URL, 'observed_at': at.isoformat(), 'published_at': at.isoformat()}


def snapshot(home=27, away=14, completed=True):
    return {'season': 2026, 'retrieved_at': (KICKOFF + timedelta(days=1)).isoformat(),
            'games': [dict(GAME, completed=completed, home_score=home if completed else None, away_score=away if completed else None)]}


def verified():
    return transition(None, official_row(KICKOFF + timedelta(hours=4)), [GAME], SOURCES)


def test_the_ratings_read_the_verified_score_while_cfbd_disagrees_and_the_agreed_score_after():
    state = verified()
    assert state['events'][0]['verified_by'] == 'two_official_sources'
    # CFBD reports 27-14: the final goes under review, and the ratings read the verified 24-14 provisionally.
    review = transition(state, cfbd_row(KICKOFF + timedelta(days=1), 27), [GAME], SOURCES, authoritative=True)
    published = public_snapshot(review, [GAME])
    out = ai.apply_reviews(snapshot(27), published)
    g = out['games'][0]
    assert (g['home_score'], g['away_score']) == (24, 14)
    inputs = out['analytical_inputs']
    assert inputs['provisional'] is True and inputs['unresolved_conflicts'] == []
    assert inputs['disputed_scores'] == [{'game_id': 7, 'home': 'Arizona', 'away': 'Duke', 'cfbd': [27, 14], 'used': [24, 14],
                                          'verified_at': (KICKOFF + timedelta(hours=4)).isoformat(),
                                          'publishers': ['arizonawildcats.com', 'goduke.com'],
                                          'reason': 'cfbd_disagrees_with_independent_verification'}]
    assert snapshot(27)['games'][0]['home_score'] == 27                     # the CFBD snapshot itself is not modified
    # Resolution A: CFBD revises to 24-14. Nothing is overridden; the ratings read the agreed score.
    revised = transition(review, cfbd_row(KICKOFF + timedelta(days=2)), [GAME], SOURCES, authoritative=True)
    assert revised['events'][0]['reconciliation']['status'] == 'cfbd_revised_to_independent'
    out = ai.apply_reviews(snapshot(24), public_snapshot(revised, [GAME]))
    assert out['games'][0]['home_score'] == 24 and out['analytical_inputs']['provisional'] is False
    # Resolution B: two official publishers revise to CFBD's 27-14. The ratings read 27-14, the CFBD score.
    completed = [dict(GAME, completed=True, home_score=27, away_score=14)]
    agreed = transition(review, official_row(KICKOFF + timedelta(days=2), 27), completed, SOURCES)
    assert agreed['events'][0]['reconciliation']['status'] == 'official_sources_agree_with_cfbd'
    out = ai.apply_reviews(snapshot(27), public_snapshot(agreed, completed))
    assert out['games'][0]['home_score'] == 27 and out['analytical_inputs']['disputed_scores'] == []


def test_a_disagreement_is_used_even_before_the_review_is_recorded():
    # The refresh reads the CFBD snapshot before it reconciles the published results: a verified final awaiting
    # CFBD that CFBD now contradicts is already protected.
    out = ai.apply_reviews(snapshot(27), public_snapshot(verified(), [GAME]))
    assert out['games'][0]['home_score'] == 24 and out['analytical_inputs']['disputed_scores'][0]['cfbd'] == [27, 14]


def test_a_disputed_independent_verification_is_not_used_and_is_disclosed():
    state = verified()
    review = transition(state, cfbd_row(KICKOFF + timedelta(days=1), 27), [GAME], SOURCES, authoritative=True)
    completed = [dict(GAME, completed=True, home_score=27, away_score=14)]
    # A lone official report of a third score: the independent verification is now itself disputed.
    lone = transition(review, official_row(KICKOFF + timedelta(days=2), 30, publishers=('goduke.com',)), completed, SOURCES)
    out = ai.apply_reviews(snapshot(27), public_snapshot(lone, completed))
    assert out['games'][0]['home_score'] == 27
    assert out['analytical_inputs']['unresolved_conflicts'][0]['reason'] == 'independent_verification_disputed'
    assert out['analytical_inputs']['provisional'] is True


def test_events_that_were_never_independently_verified_change_nothing():
    single = transition(None, official_row(KICKOFF + timedelta(hours=4), publishers=('goduke.com',)), [GAME], SOURCES)
    out = ai.apply_reviews(snapshot(27), public_snapshot(single, [GAME]))
    assert out['games'][0]['home_score'] == 27 and out['analytical_inputs']['provisional'] is False


NOW = datetime(2027, 9, 6, 12, tzinfo=timezone.utc)
FBS = {'Texas Tech', 'Utah', 'Kansas', 'Miami (FL)'}


def sched(gid, home, away, kickoff, completed=False, hs=None, as_=None):
    return {'game_id': gid, 'season': 2027, 'week': 1, 'home': home, 'away': away, 'completed': completed,
            'home_score': hs, 'away_score': as_, 'neutral_site': False, 'start_date': kickoff}


SNAP = {'season': 2027, 'retrieved_at': '2027-09-01T00:00:00+00:00',
        'games': [sched(1, 'Texas Tech', 'Utah', '2027-09-05T23:00:00Z'), sched(2, 'Kansas', 'Miami', '2027-09-05T20:00:00Z'),
                  sched(3, 'Kansas', 'Texas Tech', '2027-09-12T23:00:00Z')]}


def test_one_unreported_game_no_longer_blocks_the_recalculation_and_is_named():
    final = {1: {'home': 'Texas Tech', 'away': 'Utah', 'home_score': 31, 'away_score': 28, 'confirmation_tier': 'two_source',
                 'observed_at': '2027-09-06T03:00:00+00:00', 'evidence': []}}
    blocked = off.apply(SNAP, final, FBS, now=NOW)
    assert blocked['official_results']['ready'] is False                      # unchanged without activation
    out = off.apply(SNAP, final, FBS, now=NOW, allow_missing=True)
    r = out['official_results']
    assert r['ready'] is True and r['status'] == 'provisional_missing_games' and r['verified_at'] == NOW.isoformat()
    assert r['missing_games'] == [{'game_id': 2, 'home': 'Kansas', 'away': 'Miami', 'start_date': '2027-09-05T20:00:00Z'}]
    assert out['analytical_inputs'] == {'missing_games': r['missing_games'], 'provisional': True}
    assert next(g for g in out['games'] if g['game_id'] == 1)['completed'] is True
    assert next(g for g in out['games'] if g['game_id'] == 2)['completed'] is False   # left out, never invented
    # When the result arrives the input is complete again and nothing is provisional.
    final[2] = {'home': 'Kansas', 'away': 'Miami', 'home_score': 20, 'away_score': 24, 'confirmation_tier': 'official',
                'observed_at': '2027-09-06T02:00:00+00:00', 'evidence': []}
    after = off.apply(SNAP, final, FBS, now=NOW, allow_missing=True)
    assert after['official_results']['status'] == 'current' and 'analytical_inputs' not in after


def test_other_blockers_still_block_even_with_incremental_recalculation():
    # A conflict between verified finals is not a missing result: still not ready.
    out = off.apply(SNAP, {}, FBS, now=NOW, disputed=[2], allow_missing=True)
    assert out['official_results']['ready'] is False
    stale = dict(SNAP, retrieved_at='2027-08-01T00:00:00+00:00')
    assert off.apply(stale, {}, FBS, now=NOW, allow_missing=True)['official_results']['ready'] is False


def test_the_disputed_inputs_flow_into_a_combined_receipt():
    out = off.apply(SNAP, {}, FBS, now=NOW, allow_missing=True)
    events = {'events': [{'game_id': 2, 'home': 'Kansas', 'away': 'Miami', 'verified_by': 'two_official_sources',
                          'status': 'disputed', 'home_score': 20, 'away_score': 24,
                          'reconciliation': {'status': 'cfbd_disagrees_under_review'}, 'competing_evidence': []}]}
    combined = ai.apply_reviews(out, events)
    assert combined['analytical_inputs']['missing_games'] and combined['analytical_inputs']['provisional'] is True


def test_the_recalculation_is_dispatched_when_a_review_opens_or_closes_or_a_missing_game_arrives():
    batch = {'observations': [{'observation': {'game_id': g}} for g in (1, 2, 3, 4)]}
    snap = {'games': [{'game_id': 1, 'completed': True}, {'game_id': 2, 'completed': True},
                      {'game_id': 3, 'completed': False}, {'game_id': 4, 'completed': True}]}
    results = {'events': [
        {'game_id': 1, 'status': 'disputed', 'reconciliation': {'status': 'cfbd_disagrees_under_review'}},
        {'game_id': 2, 'status': 'corrected', 'reconciliation': {'status': 'official_sources_agree_with_cfbd'}},
        {'game_id': 3, 'status': 'provisional'},
        {'game_id': 4, 'status': 'confirmed'}]}
    report = {'data_freshness': {'missing_games': [{'game_id': 3}]}}
    assert ir.recalculation_due(batch, results, snap, report) == ['1', '2', '3']
    assert ir.recalculation_due(batch, results, snap) == ['1', '2']


def test_forecasts_from_provisional_inputs_are_kept_and_marked():
    kickoff = datetime.now(timezone.utc) + timedelta(days=2)
    snap = {'games': [{'game_id': 9, 'home': 'Kansas', 'away': 'Utah', 'completed': False, 'start_date': kickoff.isoformat()}]}
    now = datetime.now(timezone.utc)
    report = {'generated_at': now.isoformat(), 'retrieved_at': (now - timedelta(minutes=5)).isoformat(),
              'model_metadata': {'model_id': 'm'}, 'data_freshness': {'ratings_inputs_provisional': True},
              'predictions': [{'game_id': 9, 'home': 'Kansas', 'away': 'Utah', 'home_win_probability': 0.6}]}
    history = archive_pending({}, report, snap)
    assert history['9']['ratings_inputs_provisional'] is True
    later = copy.deepcopy(report)
    later['predictions'][0]['home_win_probability'] = 0.7
    later['data_freshness'] = {}
    assert archive_pending(history, later, snap)['9']['home_win_probability'] == 0.6   # the first forecast is kept


def test_activation_is_recorded_with_its_validation():
    cfg = ai.config(ROOT / 'operations/analytical-inputs.json')
    assert cfg['disputed_scores']['enabled'] is True and cfg['incremental_recalculation']['enabled'] is True
    evidence = json.loads((ROOT / 'research/retrospective/incremental-recalculation-2017-2025.json').read_text())
    assert evidence['passed'] is True and all(evidence['criteria'].values()) and evidence['results']['cases'] >= 500
    assert not any(c['season'] == 2025 and c['week'] >= 5 for c in evidence['cases'])     # R-2025-W6-14 untouched
    flow = (ROOT / '.github/workflows/refresh-data.yml').read_text()
    assert 'python -m cfb_analytics.analytical_inputs --snapshot' in flow and '--report data/season-2026-report.json' in flow


def test_production_lifecycle_through_the_report_builder(tmp_path):
    """Production data: a disputed final changes the ratings input and is disclosed; once resolved to CFBD's score the
    published ratings are reproduced exactly."""
    report = ROOT / 'data/season-2026-report.json'
    if not report.exists():
        pytest.skip('no committed report')
    for name in ('season-2026-report.json', 'pregame-2026-history.json'):
        (tmp_path / name).write_bytes((ROOT / 'data' / name).read_bytes())
    snap = json.loads((ROOT / 'data/cfbd-2026-games.json').read_text())
    from cfb_analytics.parity import load_baseline
    finals, disputed = off.eligible_finals(ROOT / 'operations/rapid-inbox')
    base = off.apply(snap, finals, {t['name'] for t in load_baseline()[0]}, disputed=disputed)
    game = next(g for g in base['games'] if g['completed'] and g['home'] == 'Texas Tech')
    # A verified home score 7 points above the away score: differs from CFBD's unless that was the real score.
    verified_home = game['away_score'] + 7 if game['home_score'] != game['away_score'] + 7 else game['away_score'] + 10
    event = {'game_id': game['game_id'], 'home': game['home'], 'away': game['away'], 'status': 'disputed',
             'verified_by': 'two_official_sources', 'home_score': verified_home,
             'away_score': game['away_score'], 'reconciliation': {'status': 'cfbd_disagrees_under_review'},
             'independent_verification': {'home_score': verified_home, 'away_score': game['away_score'],
                                          'verified_at': '2026-11-29T05:00:00+00:00', 'publishers': ['a.com', 'b.com']},
             'competing_evidence': [{'source': 'cfbd', 'home_score': game['home_score'], 'away_score': game['away_score']}]}
    run = lambda path: subprocess.run([sys.executable, '-m', 'cfb_analytics.report', '--season', '2026', '--snapshot', str(path),
                                       '--output', str(tmp_path / 'season-2026-report.json')], cwd=ROOT, capture_output=True,
                                      text=True, timeout=900)
    disputed_input = ai.apply_reviews(base, {'events': [event]})
    assert disputed_input['analytical_inputs']['disputed_scores'][0]['used'] == [verified_home, game['away_score']]
    path = tmp_path / 'inputs.json'
    path.write_text(json.dumps(disputed_input))
    done = run(path)
    assert done.returncode == 0, done.stderr[-2000:]
    rebuilt, published = json.loads((tmp_path / 'season-2026-report.json').read_text()), json.loads(report.read_text())
    fresh = rebuilt['data_freshness']
    assert fresh['ratings_inputs_provisional'] is True and fresh['disputed_scores'][0]['game_id'] == game['game_id']
    rating = lambda r: {t['team']: round(t['rating'], 9) for t in r['rankings']}
    assert rating(rebuilt) != rating(published)                            # the verified score was really used
    # Resolved in CFBD's favour: the input is CFBD's again and the published ratings are reproduced exactly.
    for name in ('season-2026-report.json', 'pregame-2026-history.json'):
        (tmp_path / name).write_bytes((ROOT / 'data' / name).read_bytes())
    event['reconciliation'] = {'status': 'official_sources_agree_with_cfbd'}
    path.write_text(json.dumps(ai.apply_reviews(base, {'events': [event]})))
    done = run(path)
    assert done.returncode == 0, done.stderr[-2000:]
    rebuilt = json.loads((tmp_path / 'season-2026-report.json').read_text())
    assert rating(rebuilt) == rating(published) and 'ratings_inputs_provisional' not in rebuilt['data_freshness']


def test_the_build_reads_a_rewritten_input_only_when_a_review_applies(tmp_path, monkeypatch):
    """Without a disputed score or an unresolved conflict the build keeps its usual input, byte for byte."""
    review = transition(verified(), cfbd_row(KICKOFF + timedelta(days=1), 27), [GAME], SOURCES, authoritative=True)
    for results, expect in (({'events': []}, ''), (public_snapshot(review, [GAME]), 'snapshot=')):
        snap, res, out, gh = (tmp_path / n for n in ('snap.json', 'res.json', 'out.json', 'gh.txt'))
        snap.write_text(json.dumps(snapshot(27)))
        res.write_text(json.dumps(results))
        gh.write_text('')
        monkeypatch.setenv('GITHUB_OUTPUT', str(gh))
        monkeypatch.setattr(sys, 'argv', ['x', '--snapshot', str(snap), '--results', str(res), '--output', str(out)])
        ai.main()
        assert gh.read_text().startswith(expect) and (expect or gh.read_text() == '')
