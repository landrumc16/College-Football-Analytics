"""Version 10 Pass B: prediction accountability (M3) and team and matchup intelligence (M4)."""
import json
import math
from pathlib import Path

import pytest

from cfb_analytics import contracts, model_accountability as ma, team_outlook as to
from cfb_analytics.pipeline import build_prediction_accuracy
from cfb_analytics.parity import load_baseline

ROOT = Path(__file__).resolve().parents[1]


# ---- M3: accountability ------------------------------------------------------------------------------------------
def _rows(ps, wins, start='2026-11-01T00:00:00Z'):
    return [{'p': p, 'won': w, 'margin': (p - .5) * 20, 'actual': 7 if w else -7, 'kickoff': f'2026-11-{1 + i // 10:02d}T{i % 10:02d}:00:00Z',
             'week': 10 + i // 50, 'home': 'A', 'away': 'B'} for i, (p, w) in enumerate(zip(ps, wins))]


def test_metrics_match_hand_calculation():
    rows = _rows([.8, .3, .6, .5], [True, False, False, True])
    m = ma.metrics(rows)
    assert m['games'] == 4
    assert m['brier'] == round(((.2) ** 2 + .3 ** 2 + .6 ** 2 + .5 ** 2) / 4, 5)
    assert m['winner_accuracy'] == .75   # 0.5 picks the home team, like the season report
    expected_loss = -(math.log(.8) + math.log(.7) + math.log(.4) + math.log(.5)) / 4
    assert abs(m['log_loss'] - expected_loss) < 1e-5


def test_calibration_slope_recovers_known_relationship():
    import random
    rng = random.Random(1)
    rows = []
    for i in range(4000):
        p = rng.uniform(.05, .95)
        true = 1 / (1 + math.exp(-.5 * math.log(p / (1 - p))))   # outcomes half as extreme as stated
        rows.append({'p': p, 'won': rng.random() < true})
    a, b = ma.logistic_fit(rows)
    assert 0.4 < b < 0.6 and abs(a) < 0.1


def test_baseline_reproduces_the_season_report_exactly():
    """The incumbent baseline is the season report's own population and numbers, never a second definition."""
    snapshot = json.loads((ROOT / 'data/cfbd-2026-games.json').read_text())
    history = json.loads((ROOT / 'data/pregame-2026-history.json').read_text())
    roster, _ = load_baseline()
    fbs = {t['name'] for t in roster}
    rows, eligible = ma.ledger_rows(history, snapshot, fbs)
    report = build_prediction_accuracy(snapshot, history, eligible_teams=fbs)
    m = ma.metrics(rows)
    assert (m['games'], eligible) == (report['games_evaluated'], report['eligible_completed_games'])
    assert round(m['winner_accuracy'], 4) == report['winner_accuracy']
    assert abs(m['brier'] - report['brier_score']) <= 1e-4
    assert round(m['margin_mae'], 3) == report['margin_mae']


def test_ledger_never_scores_forecasts_recorded_at_or_after_kickoff():
    snapshot = {'games': [{'game_id': 1, 'home': 'A', 'away': 'B', 'completed': True, 'home_score': 20, 'away_score': 10,
                           'start_date': '2026-11-01T18:00:00Z', 'week': 10}]}
    late = {'1': {'home': 'A', 'away': 'B', 'home_win_probability': .7, 'forecast_recorded_at': '2026-11-01T18:00:00+00:00'}}
    early = {'1': {**late['1'], 'forecast_recorded_at': '2026-11-01T17:59:00+00:00'}}
    assert ma.ledger_rows(late, snapshot, {'A', 'B'})[0] == []
    assert len(ma.ledger_rows(early, snapshot, {'A', 'B'})[0]) == 1


def test_bootstrap_is_paired_reproducible_and_reports_needed_games():
    inc = _rows([.6] * 100, [True] * 60 + [False] * 40)
    better = [dict(r, p=.62 if r['won'] else .58) for r in inc]
    pairs = list(zip(inc, better))
    one, two = ma.bootstrap_difference(pairs, ma.brier_one), ma.bootstrap_difference(pairs, ma.brier_one)
    assert one == two and one['mean_difference'] < 0 and one['games'] == 100
    assert ma.bootstrap_difference(list(zip(inc, inc)), ma.brier_one)['games_needed_at_this_effect'] is None


def test_cusum_false_alarm_rate_is_below_five_percent_per_season():
    """Monitoring must not cry wolf: well-calibrated 300-game seasons rarely alarm; a large sustained bias does."""
    import random

    def season(seed, shift=0.0):
        rng = random.Random(seed)
        rows = []
        for i in range(300):
            p = rng.uniform(.2, .9)
            rows.append({'p': p, 'won': rng.random() < p - shift, 'kickoff': f'{i:05d}'})
        return ma.cusum(rows, **ma.RULES['drift_cusum'])['drift_detected']
    assert sum(season(s) for s in range(200)) / 200 <= 0.05
    assert sum(season(s, .2) for s in range(50)) / 50 >= 0.8
    drifting = [dict(r, won=False) for r in _rows([.7] * 40, [False] * 40)]
    out = ma.cusum(drifting)
    assert out['drift_detected'] and out['alarms'][0]['direction'] == 'home teams won less often than forecast'


def _comparison(n, challenger_gain):
    retained = []
    for i in range(n):
        won = i % 3 != 0
        for model, p in (('official', .6), ('standard', .6 + (challenger_gain if won else -challenger_gain)), ('momentum', .6)):
            retained.append({'game_id': str(i), 'model': model, 'p': p, 'won': won, 'home': 'A', 'away': 'B',
                             'kickoff': '2026-11-01T00:00:00Z', 'week': 10})
    return retained


def test_recommendation_is_no_change_below_the_preregistered_sample():
    comparison, common, by = ma.compare(_comparison(62, .1))
    quiet = {'drift_detected': False}
    rec = ma.recommend({'games': 62, 'calibration_slope': 1.0}, comparison, quiet, by, common, {})
    assert comparison['differences_vs_official']['standard']['brier']['excludes_zero']
    assert rec['decision'] == 'no_change' and 'Preliminary evidence' in ' '.join(rec['reasons'])
    assert 'requires explicit owner approval' in rec['production_change']


def test_recommendation_escalates_only_to_owner_review_never_to_a_change():
    comparison, common, by = ma.compare(_comparison(400, .1))
    rec = ma.recommend({'games': 400, 'calibration_slope': 1.0}, comparison, {'drift_detected': False}, by, common, {})
    assert rec['decision'] == 'owner_review'
    assert set(ma.recommend.__code__.co_consts) & {'adopt', 'promote', 'switch'} == set()


def test_segment_guard_compares_each_segment_with_official_on_the_same_games():
    """A challenger better overall but significantly worse than Official in a guarded segment (40+ games) is not put
    forward; a challenger better everywhere is, even if some segments are harder than average."""
    def rows(harm_power):
        out = []
        for i in range(400):
            won, power = i % 3 != 0, i < 100
            gain = -.15 if (power and harm_power) else .1
            for model, p in (('official', .6), ('standard', .6 + (gain if won else -gain)), ('momentum', .6)):
                out.append({'game_id': str(i), 'model': model, 'p': p, 'won': won, 'kickoff': '2026-11-01T00:00:00Z',
                            'week': 10, 'home': 'P1' if power else 'G1', 'away': 'P2' if power else 'G2', 'margin': 2})
        return out
    conferences = {'P1': 'SEC', 'P2': 'SEC', 'G1': 'MAC', 'G2': 'MAC'}
    for harm, expected in ((True, 'no_change'), (False, 'owner_review')):
        comparison, common, by = ma.compare(rows(harm))
        assert comparison['differences_vs_official']['standard']['brier']['mean_difference'] < 0
        rec = ma.recommend({'games': 400, 'calibration_slope': 1.0}, comparison, {'drift_detected': False}, by, common, conferences)
        assert rec['decision'] == expected, rec['reasons']
    harmed = ma.segment_harm(by, common, 'standard', conferences)
    assert harmed == []


def test_calibration_fit_never_aborts_the_build():
    flat = [{'p': p, 'won': w, 'margin': 0, 'actual': 1} for p in (.9, .1) for w in [True] * 5 + [False] * 5]
    a, b = ma.logistic_fit(flat)
    assert b is None or abs(b) < 0.05                       # true slope is zero
    separated = [{'p': .6, 'won': True}] * 10 + [{'p': .4, 'won': False}] * 10
    assert ma.logistic_fit(separated) == (None, None)        # perfect separation: no finite fit, reported unavailable
    assert ma.metrics(separated + [{'p': .5, 'won': True}])['brier'] is not None


def test_comparison_uses_identical_games_only():
    retained = _comparison(10, 0)
    retained = [r for r in retained if not (r['model'] == 'momentum' and r['game_id'] in {'0', '1'})]
    comparison, common, _ = ma.compare(retained)
    assert comparison['common_games'] == 8 and set(common) == {str(i) for i in range(2, 10)}
    assert all(m['games'] == 8 for m in comparison['models'].values())


def test_decision_cohort_requires_the_same_data_snapshot_for_all_three_models():
    rows = [{'game_id': g, 'model': m, 'source_retrieved_at': t} for g, stamps in
            {'1': ('a', 'a', 'a'), '2': ('a', 'b', 'a'), '3': ('a', 'a', None)}.items() for m, t in zip(ma.MODELS, stamps)]
    assert {r['game_id'] for r in ma.matched(rows)} == {'1'}


def _real_inputs():
    snapshot = json.loads((ROOT / 'data/cfbd-2026-games.json').read_text())
    history = json.loads((ROOT / 'data/pregame-2026-history.json').read_text())
    return snapshot, history, {t['name'] for t in load_baseline()[0]}


def test_every_forecast_and_every_eligible_game_is_accounted_for():
    snapshot, history, fbs = _real_inputs()
    rows, eligible = ma.ledger_rows(history, snapshot, fbs)
    r = ma.reconcile(history, snapshot, fbs, {x['game_id'] for x in rows})
    assert sum(r['forecasts_by_outcome'].values()) == r['retained_official_forecasts'] == len(history)
    assert r['forecasts_by_outcome']['evaluated'] == len(rows) == r['evaluated']
    assert r['evaluated'] + sum(r['eligible_without_evaluation'].values()) == r['eligible_completed_games'] == eligible
    assert sum(w['eligible'] for w in r['by_week']) == eligible


def test_a_newly_completed_game_is_evaluated_automatically():
    """No manual step: when a forecast game completes, the next build scores it (and only with its pregame forecast)."""
    snapshot, history, fbs = _real_inputs()
    # Season-phase fact (an upcoming game exists): read the frozen pre-championship inputs, because the production refresh
    # runs this suite on live data, which has no upcoming game once the regular season ends (Army-Navy, Dec 12).
    snapshot = json.loads((ROOT / 'tests/fixtures/pre-championship-2026/cfbd-2026-games.json').read_text())
    before, eligible = ma.ledger_rows(history, snapshot, fbs)
    from cfb_analytics.forecast_ledger import ALIASES
    pending = next(g for g in snapshot['games'] if not g.get('completed') and str(g['game_id']) in history
                   and all(ALIASES.get(t, t) in fbs for t in (g['home'], g['away'])))
    finished = {**snapshot, 'games': [dict(g, completed=True, home_score=31, away_score=24) if g is pending else g
                                      for g in snapshot['games']]}
    after, eligible_after = ma.ledger_rows(history, finished, fbs)
    assert (len(after), eligible_after) == (len(before) + 1, eligible + 1)
    assert any(r['game_id'] == str(pending['game_id']) and r['won'] for r in after)


def test_published_accountability_satisfies_its_contract_and_labels_the_retrospective(tmp_path):
    out = tmp_path / 'acc.json'
    assert ma.main(['--output', str(out)]) == 0
    doc = json.loads(out.read_text())
    assert contracts.validate(doc, contracts.for_site('v10-model-accountability.json')) == []
    rec = doc['coverage_reconciliation']
    assert rec['evaluated'] == doc['incumbent_baseline']['games']
    assert doc['model_comparison']['common_games'] <= doc['model_comparison']['as_retained']['common_games']
    assert doc['model_comparison']['status'] == ('preliminary' if doc['model_comparison']['common_games'] < 300 else 'sufficient')
    assert doc['recommendation']['decision'] in {'no_change', 'investigate', 'owner_review'}
    if doc['retrospective']:
        assert doc['retrospective']['label'].startswith('retrospective replay')


# ---- M4: team outlook -------------------------------------------------------------------------------------------
def _report():
    return json.loads((ROOT / 'data/season-2026-report.json').read_text())


def _stats():
    return json.loads((ROOT / 'web/public/v8-team-stats.json').read_text())


def _stats_by_roster_name():
    from cfb_analytics.forecast_ledger import ALIASES
    return {ALIASES.get(k, k): v for k, v in _stats()['teams'].items()}


@pytest.fixture(scope='module')
def outlook():
    roster, _ = load_baseline()
    pregame = to.pregame_probabilities(json.loads((ROOT / 'data/cfbd-2026-games.json').read_text()), roster,
                                       json.loads((ROOT / 'data/pregame-2026-history.json').read_text()))
    return to.build(_report(), _stats(), generated_at='2026-12-02T00:00:00+00:00', pregame=pregame)


def test_every_supported_program_has_an_answer_to_each_fan_question(outlook):
    report = _report()
    assert {t['team'] for t in outlook['teams']} == {r['team'] for r in report['rankings']}
    for t in outlook['teams']:
        for key in ('how_good', 'direction', 'record', 'strengths', 'weaknesses', 'outlook'):
            assert t['answers'][key], (t['team'], key)
        assert ('next_matchup' in t['answers']) == bool(t['upcoming'])
    assert contracts.validate(outlook, contracts.for_site('v10-team-outlook.json')) == []
    # Provider spellings (Miami, App State, Sam Houston, UL Monroe) still join their statistics.
    for team in ('Miami (FL)', 'Appalachian State', 'Sam Houston State', 'ULM'):
        assert next(t for t in outlook['teams'] if t['team'] == team)['quality']['offense_epa'] is not None


def test_record_check_uses_the_models_own_probability_function():
    from cfb_analytics.model import model_home_margin, win_probability_from_rating_gap
    schedule = [{'home': 'A', 'away': 'B', 'completed': True, 'home_score': 21, 'away_score': 20, 'neutral_site': False},
                {'home': 'C', 'away': 'A', 'completed': True, 'home_score': 10, 'away_score': 3, 'neutral_site': True},
                {'home': 'A', 'away': 'FCS U', 'completed': True, 'home_score': 50, 'away_score': 0}]
    ratings = {'A': 10.0, 'B': 0.0, 'C': 20.0}
    r = to.record_check('A', schedule, ratings)
    p1 = win_probability_from_rating_gap(model_home_margin(10, 0))
    p2 = 1 - win_probability_from_rating_gap(model_home_margin(20, 10, neutral=True))
    assert r['rating_expected_wins'] == round(p1 + p2 + 1, 2)      # FCS counted at its actual result, never imputed
    assert (r['wins'], r['losses'], r['one_score_record']) == (2, 1, [1, 1])
    assert r['unrated_games_at_actual_result'] == 1


def test_misleading_record_thresholds():
    unbeaten_lucky = [{'home': 'A', 'away': f'T{i}', 'completed': True, 'home_score': 21, 'away_score': 20} for i in range(6)]
    ratings = {'A': 0.0, **{f'T{i}': 10.0 for i in range(6)}}
    assert to.record_check('A', unbeaten_lucky, ratings)['verdict'] == 'record flatters this team'
    unlucky = [dict(g, home_score=20, away_score=21) for g in unbeaten_lucky]
    assert to.record_check('A', unlucky, {'A': 10.0, **{f'T{i}': 0.0 for i in range(6)}})['verdict'] == 'record undersells this team'


def test_pregame_expectations_never_use_later_results():
    """Archived Official forecasts are used when recorded before kickoff; otherwise the Official method is replayed
    with only earlier weeks. Changing a later result must not change an earlier game's expectation."""
    roster = [{'name': n, 'conference': 'X', 'prior': p} for n, p in (('A', 5.0), ('B', 0.0), ('C', 0.0))]
    games = [{'game_id': 1, 'home': 'A', 'away': 'B', 'completed': True, 'home_score': 10, 'away_score': 30, 'week': 1,
              'start_date': '2026-09-05T18:00:00Z'},
             {'game_id': 2, 'home': 'B', 'away': 'C', 'completed': True, 'home_score': 20, 'away_score': 10, 'week': 2,
              'start_date': '2026-09-12T18:00:00Z'},
             {'game_id': 3, 'home': 'C', 'away': 'A', 'completed': True, 'home_score': 7, 'away_score': 28, 'week': 3,
              'start_date': '2026-09-19T18:00:00Z'}]
    archived = {'3': {'home': 'C', 'away': 'A', 'home_win_probability': .2, 'forecast_recorded_at': '2026-09-19T17:00:00+00:00'}}
    p = to.pregame_probabilities({'games': games}, roster, archived)
    assert p['3'] == (.2, 'archived') and p['1'][1] == p['2'][1] == 'point_in_time'
    assert p['1'][0] > .5                                    # week 1 knows only priors: A favored at home
    later = [dict(g, home_score=40) if g['game_id'] == 2 else g for g in games]
    assert to.pregame_probabilities({'games': later}, roster, archived)['1'] == p['1']
    late = {'3': {**archived['3'], 'forecast_recorded_at': '2026-09-19T18:00:00+00:00'}}
    assert to.pregame_probabilities({'games': games}, roster, late)['3'][1] == 'point_in_time'


def test_pregame_performance_is_separate_from_the_misleading_record_verdict():
    schedule = [{'game_id': i, 'home': 'A', 'away': f'T{i}', 'completed': True, 'home_score': 35, 'away_score': 10} for i in range(6)]
    r = to.record_check('A', schedule, {}, pregame={str(i): (.3, 'archived') for i in range(6)})
    assert r['pregame_expected_wins'] == 1.8 and r['performance'] == 'exceeded pregame expectations'
    assert r['verdict'] == 'record matches performance'      # dominant scores: the 6-0 record is not misleading
    assert r['pregame_basis'] == {'archived': 6, 'point_in_time': 0, 'unavailable': 0}


def test_momentum_requires_practical_as_well_as_statistical_significance():
    spread = {'offense_epa': 0.1}
    small = {'trend': {'offense_epa': {'label': 'improving', 'change': 0.03, 'se': 0.01, 'season': 0, 'recent': 0.03, 'games': 4}}}
    big = {'trend': {'offense_epa': {'label': 'improving', 'change': 0.08, 'se': 0.02, 'season': 0, 'recent': 0.08, 'games': 4}}}
    noisy = {'trend': {'offense_epa': {'label': 'steady', 'change': 0.2, 'se': 0.2, 'season': 0, 'recent': 0.2, 'games': 4}}}
    assert to.direction(small, spread)['overall'] == 'steady' and to.direction(small, spread)['small_detectable'] == ['offense_epa']
    assert to.direction(big, spread)['overall'] == 'improving'
    assert to.direction(noisy, spread)['assessment']['offense_epa'] == 'large but uncertain'
    assert to.direction(noisy, spread)['overall'] == 'steady'


@pytest.fixture(scope='module')
def frozen_outlook():
    # Season-phase fact (an upcoming game exists): read the frozen pre-championship inputs, because the production refresh
    # runs this suite on live data, which has no upcoming game once the regular season ends (Army-Navy, Dec 12).
    frozen = ROOT / 'tests/fixtures/pre-championship-2026'
    roster, _ = load_baseline()
    pregame = to.pregame_probabilities(json.loads((frozen / 'cfbd-2026-games.json').read_text()), roster,
                                       json.loads((ROOT / 'data/pregame-2026-history.json').read_text()))
    return to.build(json.loads((frozen / 'season-2026-report.json').read_text()),
                    json.loads((frozen / 'v8-team-stats.json').read_text()), generated_at='2026-12-02T00:00:00+00:00', pregame=pregame)


def test_matchup_edges_carry_sample_sizes_and_are_clear_only_beyond_uncertainty(frozen_outlook):
    outlook = frozen_outlook
    edges = [e for t in outlook['teams'] for g in t['upcoming'] for e in g['advantages'] + g['concerns']]
    assert edges
    for e in edges:
        assert e['team_n'] and e['opponent_n']
        lo, hi = e['team_rank_range']
        assert lo <= e['team_rank'] <= hi
        if e['clear']:
            assert (e['team_rank_range'][1] < e['opponent_rank_range'][0]) if e['edge'] > 0 else (e['opponent_rank_range'][1] < e['team_rank_range'][0])
    for t in outlook['teams']:
        for g in t['upcoming']:
            assert g['opponent_rating_rank'] is None or g['opponent_record'] is not None


def test_all_138_programs_have_valid_records_or_documented_unavailable_fields(outlook):
    assert len(outlook['teams']) == 138 == len(load_baseline()[0])
    for t in outlook['teams']:
        r = t['record']
        assert r['wins'] + r['losses'] > 0 and r['points_expected_wins'] is not None
        for field, value in (('offense_epa', t['quality']['offense_epa']), ('defense_epa', t['quality']['defense_epa']),
                             ('schedule_rank', t['quality']['schedule_rank'])):
            assert value is not None or field in t['unavailable'], (t['team'], field)


def test_statistics_that_disagree_with_results_are_flagged_not_silently_used():
    # A consistent pair frozen at the same refresh: live statistics legitimately lag newly final games (and are then
    # flagged, which is this test's subject), so the live pair cannot serve as the "everything matches" baseline.
    frozen = ROOT / 'tests' / 'fixtures' / 'pre-championship-2026'
    report = json.loads((frozen / 'season-2026-report.json').read_text())
    stats = json.loads((frozen / 'v8-team-stats.json').read_text())
    first = report['rankings'][0]['team']
    from cfb_analytics.forecast_ledger import ALIASES
    provider = next(k for k in stats['teams'] if ALIASES.get(k, k) == first)
    stale = {**stats, 'teams': {**stats['teams'], provider: {**stats['teams'][provider], 'games': stats['teams'][provider]['games'] - 1}}}
    doc = to.build(report, stale, generated_at='x')
    assert doc['consistency']['statistics_match_results'] is False
    assert [m['team'] for m in doc['consistency']['mismatched_teams']] == [first]
    assert 'statistics_current' in next(t for t in doc['teams'] if t['team'] == first)['unavailable']
    assert to.build(report, stats, generated_at='x')['consistency']['statistics_match_results'] is True


def test_strengths_and_weaknesses_respect_rank_orientation(outlook):
    stats = _stats_by_roster_name()
    for t in outlook['teams']:
        for s in t['strengths']:
            assert s['rank'] <= to.RULES['strength_rank']
            assert stats[t['team']][s['side']][s['metric']][7] == s['rank']
        for w in t['weaknesses']:
            assert w['rank'] >= len(outlook['teams']) - to.RULES['weakness_rank_from_bottom'] + 1
    labels = {(s['side'], s['metric']): s['label'] for t in outlook['teams'] for s in t['strengths'] + t['weaknesses']}
    assert all(v != 'run stuffs' for (side, m), v in labels.items() if side == 'offense')


def test_direction_comes_only_from_significant_v8_trends(outlook):
    stats = _stats_by_roster_name()
    for t in outlook['teams']:
        labels = {k: v['label'] for k, v in (stats[t['team']].get('trend') or {}).items()}
        if t['direction']['overall'] == 'improving':
            assert 'improving' in labels.values() and 'declining' not in labels.values()
        if t['direction']['overall'] == 'steady':
            assert set(labels.values()) <= {'steady'} or t['direction']['small_detectable']


def test_matchups_use_official_forecasts_from_each_teams_side(outlook):
    report = _report()
    forecasts = {p['game_id']: p for p in report['predictions']}
    by = {t['team']: t for t in outlook['teams']}
    for g in report['schedule']:
        if g['completed'] or g['home'] not in by or g['away'] not in by:
            continue
        p = forecasts[g['game_id']]['home_win_probability']
        home = next(u for u in by[g['home']]['upcoming'] if u['game_id'] == g['game_id'])
        away = next(u for u in by[g['away']]['upcoming'] if u['game_id'] == g['game_id'])
        assert home['official_win_probability'] == round(p, 4) and abs(home['official_win_probability'] + away['official_win_probability'] - 1) < 1e-3
        # One team's advantage is the other's concern.
        assert [e['edge'] for e in home['advantages']] == [-e['edge'] for e in away['concerns']]


def test_outlook_never_changes_a_forecast(outlook):
    """Team intelligence is descriptive: projected wins are the report's own."""
    report = {r['team']: r for r in _report()['rankings']}
    for t in outlook['teams']:
        assert t['projected_wins'] == round(report[t['team']]['projected_wins'], 2)


def test_dashboard_publishes_v10_evidence_without_blocking_core_publication():
    workflow = (ROOT / '.github/workflows/dashboard.yml').read_text()
    step = workflow.split('Publish V10 prediction accountability and team outlook')[1].split('- name:')[0]
    assert 'model_accountability' in step and 'team_outlook' in step and 'contracts.validate' in step
    assert 'rm -f web/dist/v10-model-accountability.json web/dist/v10-team-outlook.json' in step
    assert '::warning::' in step and 'exit 1' not in step
