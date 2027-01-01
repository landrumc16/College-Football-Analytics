"""Independent final-score authority (owner direction, 2026-12-30): CFBD is not a mandatory dependency for verified
final scores. Two independent official publishers make a final authoritative; records, ratings and the watcher stop
waiting for CFBD; CFBD later supplies the statistics and reconciles the score."""
import json
import sys
from datetime import timedelta
from pathlib import Path

import pytest

from cfb_analytics import independent_results as ir
from cfb_analytics import refresh
from cfb_analytics.rapid_results import INDEPENDENT

sys.path.insert(0, str(Path(__file__).parent))
from test_event_driven import T0, finals_of, game, setup  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def event(gid, status='confirmed', **extra):
    return {'game_id': gid, 'home': f'H{gid}', 'away': f'A{gid}', 'home_score': 21, 'away_score': 14, 'status': status,
            **extra}


def test_cfbd_withheld_refresh_makes_no_request_and_completes_the_retained_snapshot(monkeypatch, tmp_path):
    out = tmp_path / 'cfbd-2026-games.json'
    out.write_text('{"games": []}\n')
    outputs = tmp_path / 'github-output'
    monkeypatch.setenv('GITHUB_OUTPUT', str(outputs))
    monkeypatch.setenv('CFBD_WITHHOLD', 'true')
    monkeypatch.setattr(refresh, 'refresh', lambda *a, **k: pytest.fail('CFBD must not be called'))
    monkeypatch.setattr(sys, 'argv', ['refresh', '--season', '2026', '--output', str(out)])
    refresh.main()
    assert outputs.read_text() == 'retained=true\n' and out.read_text() == '{"games": []}\n'
    out.unlink()
    with pytest.raises(SystemExit):
        refresh.main()


def test_workflow_recalculates_from_independent_finals_without_cfbd():
    wf = (ROOT / '.github/workflows/refresh-data.yml').read_text()
    assert "CFBD_WITHHOLD: ${{ inputs.independent_results == true && 'true' || '' }}" in wf
    assert '-f independent_results=true -f essential_only=true -f skip_postseason=true' in wf
    assert 'python -m cfb_analytics.independent_results due' in wf
    # The ratings step still recalculates only from a complete official snapshot (the approved fallback rule).
    assert "steps.snapshot.outputs.retained != 'true' || steps.official.outputs.ready == 'true'" in wf


def test_recalculation_is_due_only_for_new_independent_regular_season_finals():
    batch = {'observations': [{'observation': {'game_id': 1}}, {'observation': {'game_id': 2}}, {'observation': {'game_id': 3}}]}
    results = {'events': [event(1, verified_by=INDEPENDENT), event(2, 'provisional'), event(3, verified_by=INDEPENDENT)]}
    snapshot = {'games': [{'game_id': 1, 'completed': False}, {'game_id': 2, 'completed': False},
                          {'game_id': 3, 'completed': True}]}
    assert ir.recalculation_due(batch, results, snapshot) == ['1']
    assert ir.recalculation_due({'observations': []}, results, snapshot) == []


def test_lifecycle_stages_distinguish_score_verification_from_statistics():
    results = {'events': [
        event(1, 'provisional'),
        event(2, verified_by=INDEPENDENT, reconciliation={'status': 'awaiting_cfbd_statistics'}),
        event(3, reconciliation={'status': 'cfbd_agreed'}, independent_verification={}),
        event(4, 'corrected', reconciliation={'status': 'cfbd_corrected'}),
        event(5, 'disputed'), event(6),
        event(7, 'disputed', verified_by=INDEPENDENT, reconciliation={'status': 'cfbd_disagrees_under_review'}),
        event(8, verified_by=INDEPENDENT, reconciliation={'status': 'cfbd_revised_to_independent'}),
        event(9, 'corrected', verified_by=INDEPENDENT, reconciliation={'status': 'official_sources_agree_with_cfbd'})]}
    assert ir.summary(results) == {'awaiting_second_official_source': 1, 'cfbd_corrected': 1, 'cfbd_verified': 1,
                                   'cfbd_disagreement_under_review': 1, 'disputed': 1,
                                   'independently_verified_awaiting_cfbd_statistics': 1,
                                   'independently_verified_cfbd_agreed': 1,
                                   'review_closed_cfbd_revised_to_independent': 1,
                                   'review_closed_official_sources_agree_with_cfbd': 1}


def test_watcher_spends_no_cfbd_calls_detecting_an_independently_verified_final():
    kickoff = T0 - timedelta(hours=3, minutes=30)
    clock, providers, w = setup([game(1, kickoff)])
    assert w.adopt_independent_finals([event(1, verified_by=INDEPENDENT)]) == [1]
    for _ in range(10):
        w.step()
        clock.sleep(120)
    assert providers.cfbd_calls == 0 and not finals_of(w)          # nothing left to detect through CFBD
    # Provisional, wrong-identity or non-independent events are never adopted.
    clock, providers, w = setup([game(1, kickoff)])
    assert w.adopt_independent_finals([event(1, 'provisional'), dict(event(1, verified_by=INDEPENDENT), home='X'),
                                       event(1)]) == []


def test_cfbd_disagreement_with_an_independent_final_raises_a_correction():
    kickoff = T0 - timedelta(hours=3, minutes=30)
    clock, providers, w = setup([game(1, kickoff), game(2, kickoff)])
    w.adopt_independent_finals([event(1, verified_by=INDEPENDENT)])
    providers.finals[1] = (T0, 24, 14)      # CFBD later reports a different score for the independent final
    providers.finals[2] = (T0, 10, 7)       # and a final for the other game, which CFBD is still watching
    for _ in range(10):
        w.step()
        clock.sleep(120)
    assert [e.detail['to'] for e in finals_of(w, 'correction')] == [[24, 14]]
    assert [e.detail['game_id'] for e in finals_of(w)] == [2]


def test_metrics_are_measured_from_the_production_history_and_label_what_is_not_yet_observed():
    def item(gid, authoritative, home, away, at, verified=None):
        return {'authoritative': authoritative, 'observation': {'game_id': gid, 'home_score': home, 'away_score': away,
                                                                'observed_at': at}, 'result': {'verified_by': verified}}
    state = {'events': [event(1, verified_by=INDEPENDENT, reconciliation={'status': 'cfbd_agreed'})],
             'history': [item(1, False, 24, 14, '2026-12-27T05:00:00+00:00', INDEPENDENT),
                         item(1, True, 24, 14, '2026-12-27T17:00:00+00:00'),
                         item(2, False, 10, 3, '2026-12-27T05:00:00+00:00'), item(2, True, 13, 3, '2026-12-28T05:00:00+00:00'),
                         item(3, True, 7, 0, '2026-12-28T05:00:00+00:00')]}
    m = ir.metrics(state, {'schedule': []}, {'prediction_effect': 'none', 'summary': {'no_drives': {'findings': 2}}})
    assert m['discovery'] == {'status': 'measured', 'games_published': 3, 'first_reported_by_official_sources': 2,
                              'share_first_reported_independently': 0.6667, 'independently_verified_two_official_sources': 1}
    assert m['source_agreement'] == {'status': 'measured', 'games_with_official_and_cfbd_reports': 2, 'same_final_score': 1,
                                     'disagreement_rate': 0.5}
    assert m['independent_lead_over_cfbd_minutes'] == {'status': 'measured', 'games': 1, 'median': 720.0}
    assert m['verified_result_to_analytical_update']['status'] == 'not_yet_observed'
    assert m['historical_completeness']['no_drives'] == 2 and 'final_to_publication' not in m


def test_verification_speed_excludes_the_activation_backlog_and_withdrawn_verifications():
    def item(gid, at, verified=None):
        return {'authoritative': False, 'observation': {'game_id': gid, 'home_score': 1, 'away_score': 0, 'observed_at': at},
                'result': {'verified_by': verified}}
    state = {'events': [], 'history': [item(1, '2026-12-20T05:00:00+00:00'), item(1, '2026-12-30T21:00:00+00:00', INDEPENDENT),
                                       item(2, '2027-09-05T03:00:00+00:00'), item(2, '2027-09-05T03:06:00+00:00', INDEPENDENT),
                                       item(3, '2027-09-05T03:00:00+00:00', INDEPENDENT)],
             'independence_reviews': [{'game_id': 3, 'decision': 'withdrawn'}]}
    m = ir.metrics(state)['first_report_to_independent_verification_minutes']
    assert (m['games'], m['median'], m['within_10_minutes']) == (1, 6.0, 1)
    assert ir.metrics(state)['independence']['withdrawn_single_entry'] == 1


def test_a_repeated_withdrawal_counts_one_game_and_verification_counts_the_current_state():
    """A watcher still on pre-rule code can re-verify a single-entry final; publication withdraws it again."""
    reviews = [{'game_id': 7, 'decision': 'withdrawn'}, {'game_id': 7, 'decision': 'withdrawn'},
               {'game_id': 8, 'decision': 'verified_from_stored_evidence'}]
    item = lambda gid, verified: {'authoritative': False, 'result': {'verified_by': verified},
                                  'observation': {'game_id': gid, 'home_score': 1, 'away_score': 0,
                                                  'observed_at': '2026-12-31T04:00:00+00:00'}}
    state = {'events': [event(7), event(8, verified_by=INDEPENDENT)], 'independence_reviews': reviews,
             'history': [item(7, INDEPENDENT), item(8, None)]}
    m = ir.metrics(state)
    assert m['independence']['withdrawn_single_entry'] == 1 and m['independence']['review_decisions_logged'] == 3
    assert m['independence']['verified_now'] == 1
    assert m['discovery']['independently_verified_two_official_sources'] == 1     # game 8 now, not withdrawn game 7
