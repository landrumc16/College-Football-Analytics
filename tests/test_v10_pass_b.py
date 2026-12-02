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


def test_comparison_uses_identical_games_only():
    retained = _comparison(10, 0)
    retained = [r for r in retained if not (r['model'] == 'momentum' and r['game_id'] in {'0', '1'})]
    comparison, common, _ = ma.compare(retained)
    assert comparison['common_games'] == 8 and set(common) == {str(i) for i in range(2, 10)}
    assert all(m['games'] == 8 for m in comparison['models'].values())


def test_published_accountability_satisfies_its_contract_and_labels_the_retrospective(tmp_path):
    out = tmp_path / 'acc.json'
    assert ma.main(['--output', str(out)]) == 0
    doc = json.loads(out.read_text())
    assert contracts.validate(doc, contracts.for_site('v10-model-accountability.json')) == []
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
    return to.build(_report(), _stats(), generated_at='2026-12-02T00:00:00+00:00')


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
            assert set(labels.values()) <= {'steady'}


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
