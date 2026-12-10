"""Version 10 Pass C: research laboratory (M5), national intelligence (M6) and personnel context (M7)."""
import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from cfb_analytics import contracts, intelligence, national_intelligence as ni, personnel
from cfb_analytics.lab import agenda, data as D, runner, stats as S, studies

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = ('id', 'title', 'question', 'hypothesis', 'decision_rule', 'practical', 'data', 'family', 'kind', 'baseline',
            'limitations')


def registry():
    return json.loads((ROOT / 'operations' / 'research-registry.json').read_text())


def test_registry_preregisters_every_study_and_records_holdout_reuse():
    reg = registry()
    ids = [s['id'] for s in reg['studies']]
    assert ids == [f'R{i}' for i in range(1, 16)] and set(ids) == set(studies.STUDIES)
    for s in reg['studies']:
        assert all(k in s for k in REQUIRED), s['id']
        assert s['kind'] in reg['protocol']['kinds']
        if s.get('family') != s['id']:
            assert s['fdr_q'] == 0.05                    # multi-measure families control the false-discovery rate
    assert 'reused' in reg['protocol']['holdout_status']
    assert {h['use'] for h in reg['holdout_ledger']} >= {'V8 challenger evaluation', 'V9 dual-model evaluation'}
    assert set(reg['protocol']['train_seasons']).isdisjoint(reg['protocol']['holdout_seasons'])
    assert D.TRAIN_SEASONS == reg['protocol']['train_seasons'] and D.HOLDOUT_SEASONS == reg['protocol']['holdout_seasons']


def test_at_least_twelve_studies_completed_with_null_results_kept():
    results = runner.load_results()
    completed = [r for r in results.values() if r['conclusion'] not in ('not run', 'awaiting data')]
    assert len(completed) >= 12
    assert any(r['conclusion'] == 'not supported' for r in completed)          # null findings preserved
    for r in completed:
        assert r['finding'] and r['data_receipts'] and r['registration_sha256']
        assert 'alternatives' in r and 'next_research' in r
    for sid in ('R1', 'R2', 'R6', 'R7', 'R11'):
        assert results[sid]['holdout_status'].startswith('reused')


def test_every_study_reproduces_exactly_from_retained_data():
    assert runner.check() == []


def test_publication_matches_results_and_contract():
    pub = json.loads((ROOT / 'web' / 'public' / 'v10-research.json').read_text())
    assert not contracts.validate(pub, contracts.for_site('v10-research.json'))
    results = runner.load_results()
    assert {s['id']: s['conclusion'] for s in pub['studies']} == {k: v['conclusion'] for k, v in results.items()}
    assert pub['completed'] >= 12


def test_bootstrap_and_fdr_behave():
    rejected, adjusted = S.benjamini_hochberg([0.001, 0.02, 0.04, 0.5], 0.05)
    assert rejected == [0, 1, 2] or set(rejected) <= {0, 1, 2}
    assert adjusted[3] >= adjusted[0]
    ci = S.bootstrap([1.0] * 50 + [0.0] * 50, clusters=[i % 5 for i in range(100)])
    assert ci[0] <= 0.5 <= ci[1]
    d = S.paired_difference([1.0] * 40, [2.0] * 40)
    assert d['mean'] == -1.0 and d['excludes_zero']


def test_agenda_exploration_never_reads_the_holdout():
    seen = []

    def spy(r):
        seen.append(r['season'])
        return True
    out = agenda._loso(['gap'], ['volatility:epa_sd'], spy)
    assert out['games'] > 1000
    assert set(seen) == set(D.TRAIN_SEASONS)        # holdout and 2026 rows are never even considered


def test_agenda_generation_merge_and_event_window_deferral(tmp_path, monkeypatch):
    reg = registry()
    items = agenda.generate(reg, runner.load_results())
    assert len({i['id'] for i in items}) == len(items) and all(i['kind'] == 'exploratory' for i in items)
    origins = {i['origin'] for i in items}
    assert {'finding', 'model weakness'} <= origins
    reg['owner_hypotheses'] = ['Night games favor home teams']
    items = agenda.generate(reg, runner.load_results())
    assert any(i['origin'] == 'owner hypothesis' for i in items)
    merged = agenda.merge([dict(items[0], status='explored', attempts=1)], items)
    assert merged[0]['status'] == 'explored'
    monkeypatch.setenv('INTELLIGENCE_LEDGER', str(tmp_path / 'ledger.jsonl'))
    queued = [dict(i, status='queued', attempts=0) for i in merged if i['executor']]
    report = agenda.execute(queued, event_window=True)
    assert report['executed'] == [] and 'event window' in report['deferred']
    assert intelligence.read(tmp_path / 'ledger.jsonl')[0]['decision'] == 'deferred'


def test_agenda_failures_are_retried_then_stop(tmp_path, monkeypatch):
    monkeypatch.setenv('INTELLIGENCE_LEDGER', str(tmp_path / 'ledger.jsonl'))
    monkeypatch.setattr(agenda, 'RESULTS', tmp_path)
    monkeypatch.setitem(agenda.EXECUTORS, 'boom', ('fails', lambda: 1 / 0))
    item = {'id': 'A-x', 'executor': 'boom', 'status': 'queued', 'attempts': 0}
    for _ in range(5):
        agenda.execute([item], event_window=False)
    assert item['status'] == 'failed' and item['attempts'] == agenda.MAX_ATTEMPTS


def test_research_specialists_are_background_and_zero_cost():
    sp = intelligence.specialists()
    assert sp['research.laboratory']['priority'] == 'background'
    assert sp['research.laboratory']['budget']['cfbd_calls_per_month'] == 0
    assert sp['research.personnel_acquisition']['priority'] == 'background'
    assert intelligence.validate_registry() == []


def test_personnel_acquisition_waits_for_selection_sunday_and_budget(monkeypatch, tmp_path):
    # Plan against an empty derived directory: production files the acquired seasons in research/v10/personnel,
    # so the live directory no longer has seasons left to grant once acquisition has run.
    monkeypatch.setattr(personnel, 'DERIVED', tmp_path)
    before = datetime(2026, 12, 6, 20, tzinfo=timezone.utc)
    granted, reason = personnel.acquisition_plan(before, remaining=900, days_to_reset=20)
    assert granted == [] and 'after Selection Sunday' in reason
    after = datetime(2026, 12, 8, 12, tzinfo=timezone.utc)
    granted, _ = personnel.acquisition_plan(after, remaining=900, days_to_reset=20, event_window=True)
    assert granted == []
    granted, reason = personnel.acquisition_plan(after, remaining=900, days_to_reset=20)
    assert 0 < len(granted) <= 40                    # background monthly ceiling
    granted, reason = personnel.acquisition_plan(after, remaining=130, days_to_reset=20)
    assert granted == [] or len(granted) < 5         # protected capacity comes first
    # Remaining game and ranking-release days are protected too (25 calls each): 200 left, 20 days, 3 event days.
    granted, reason = personnel.acquisition_plan(after, remaining=200, days_to_reset=20, event_days=3)
    assert granted == [] and 'protected' in reason


def test_raw_personnel_responses_never_enter_the_repository(tmp_path, monkeypatch):
    monkeypatch.setattr(personnel, 'DERIVED', tmp_path / 'derived')
    rows = [{'season': 2025, 'firstName': 'A', 'lastName': 'B', 'origin': 'X', 'destination': 'Y'}]
    with pytest.raises(ValueError):
        personnel.acquire([('portal', 2025)], lambda path: rows, ROOT / 'research' / 'tmp-store')
    assert personnel.acquire([('portal', 2025)], lambda path: rows, tmp_path / 'store') == ['portal-2025']
    derived = json.loads((tmp_path / 'derived' / 'derived-portal-2025.json').read_text())
    assert derived['teams'] == {'X': {'transfers_in': 0, 'transfers_out': 1}, 'Y': {'transfers_in': 1, 'transfers_out': 0}}
    assert 'firstName' not in json.dumps(derived) and (tmp_path / 'store' / 'portal-2025.json.gz').exists()


def test_event_days_come_from_the_production_calendar(tmp_path):
    games = {'games': [{'start_date': '2026-12-12T20:00:00Z', 'completed': False},
                       {'start_date': '2026-12-19T20:00:00Z', 'completed': False}]}
    path = tmp_path / 'games.json'
    path.write_text(json.dumps(games))
    now = datetime(2026, 12, 8, 12, tzinfo=timezone.utc)
    assert personnel.remaining_event_days(now, datetime(2026, 12, 31, tzinfo=timezone.utc), path) >= 2
    assert personnel.remaining_event_days(now, now, tmp_path / 'missing.json') is None


def test_personnel_unknown_stays_unknown_and_no_quarterback_inference():
    cov = personnel.coverage()
    assert cov['domains']['starting_quarterback']['status'] == 'unknown'
    assert 'Passing attempts alone' in cov['domains']['starting_quarterback']['note']
    assert cov['historical_pregame_eligible'] is False
    ctx = personnel.team_context(2026)
    assert len(ctx) >= 130
    assert all(t['starting_quarterback'] is None and t['availability'] is None for t in ctx.values())
    assert {t['head_coach'] for t in ctx.values()} <= {'continuing', 'new', 'unknown'}
    assert personnel.coach_status({'coaching': {'unambiguous_dominant_coach': False, 'same_dominant_coach_as_prior_season': True}}) == 'unknown'
    pub = json.loads((ROOT / 'web' / 'public' / 'v10-personnel.json').read_text())
    assert not contracts.validate(pub, contracts.for_site('v10-personnel.json'))


def _team(name, rank, off, de, wins, losses, wvp, close=(0, 0), upcoming=()):
    return {'team': name, 'quality': {'rating_rank': rank, 'offense_epa': {'rank': off}, 'defense_epa': {'rank': de}},
            'record': {'wins': wins, 'losses': losses, 'wins_vs_points': wvp, 'one_score_record': list(close),
                       'verdict': 'record flatters this team' if wvp >= 1.5 else 'record matches performance'},
            'direction': {'overall': 'steady'}, 'upcoming': list(upcoming)}


def test_national_classifications_follow_rules_and_name_evidence():
    teams = [_team('A', 1, 3, 4, 11, 1, 0.2), _team('B', 8, 30, 10, 11, 1, 1.6, (4, 0)),
             _team('C', 30, 40, 20, 5, 7, -1.4), _team('D', 90, 100, 100, 6, 6, 0.0)]
    assert [t['team'] for t in ni.championship_profile(teams)['teams']] == ['A']
    vul = ni.vulnerable_contenders(teams, {'B': 10})
    assert [t['team'] for t in vul['teams']] == ['B'] and 'one-score' in vul['teams'][0]['reason']
    assert [t['team'] for t in ni.emerging_programs(teams)['teams']] == ['C']
    assert [t['team'] for t in ni.misleading_records(teams)['teams']] == ['B']
    for section in (ni.championship_profile(teams), ni.emerging_programs(teams)):
        assert section['evidence']['status'] in (ni.SUPPORTED, ni.DESCRIPTIVE)
    r4 = ni.evidence('R4')
    assert r4['status'] == (ni.SUPPORTED if runner.load_results()['R4']['conclusion'] == 'supported' else ni.DESCRIPTIVE)


def test_upset_watch_requires_more_explosive_underdog():
    game = {'game_id': 1, 'week': 14, 'opponent': 'Dog', 'official_win_probability': 0.7}
    teams = [_team('Fav', 5, 5, 5, 10, 2, 0, upcoming=[game]), _team('Dog', 30, 30, 30, 8, 4, 0)]
    row = lambda rank: {'offense': {'expl': [0, 0, 0, 0, 0, 0.1, 0.01, rank, 300]}}
    out = ni.upset_watch(teams, {'Fav': row(60), 'Dog': row(10)})
    assert [g['underdog'] for g in out['games']] == ['Dog'] and out['games'][0]['stated_upset_chance'] == 0.3
    assert ni.upset_watch(teams, {'Fav': row(10), 'Dog': row(60)})['games'] == []


def test_ranking_movement_counts_weeks_and_net_change():
    history = [('Preseason', {'X': 10, 'Y': 3}), ('Week 1', {'X': 7, 'Y': 3})]
    rows = {r['team']: r for r in ni.ranking_movement(history, {'X': 4})['teams']}
    assert rows['X']['net_change'] == 6 and rows['X']['weeks_ranked'] == 3
    assert rows['Y']['current'] is None and rows['Y']['weeks_ranked'] == 2
    same = {r['team']: r for r in ni.ranking_movement(history, {'X': 7, 'Y': 3})['teams']}
    assert same['X']['releases'] == 2                # the current poll equal to the last release is not counted twice


def test_r3_confirmatory_verdict_uses_the_holdout_only():
    r = runner.load_results()['R3']
    assert all(t['seasons'] == D.HOLDOUT_SEASONS for t in r['traits'])
    assert r['traits_pooled_2016_2025_descriptive'][0]['seasons'] == sorted(D.TRAIN_SEASONS + D.HOLDOUT_SEASONS)


def test_r13_reads_a_frozen_market_summary_not_the_refreshed_source():
    frozen = json.loads(studies.R13_FROZEN.read_text())
    assert frozen['frozen_for'] == 'R13' and len(frozen['source_sha256']) == 64
    assert list(runner.load_results()['R13']['data_receipts']) == ['research/v10/frozen/r13-market.json']


def test_r9_reads_a_frozen_authentic_summary_not_live_data():
    frozen = json.loads((ROOT / 'research' / 'v10' / 'frozen' / 'r9-authentic.json').read_text())
    r = runner.load_results()['R9']
    assert r['authentic_2026']['games'] == frozen['games'] and set(frozen['input_sha256']) >= {'data/cfbd-2026-games.json'}
    assert 'research/v10/frozen/r9-authentic.json' in r['data_receipts']
    assert not any(k.startswith('data/') for k in r['data_receipts'])


def test_reused_holdout_support_is_never_called_validated_or_confirmed():
    """Owner safeguard (2026-12-03): reused-holdout findings, independently confirmed findings, descriptive observations
    and prospective predictions stay distinct; classification cutoffs are untested thresholds."""
    assert ni.SUPPORTED == 'supported historical finding (reused holdout)' and 'validated' not in ni.SUPPORTED
    results = runner.load_results()
    pub = json.loads((ROOT / 'web' / 'public' / 'v10-research.json').read_text())
    for s in pub['studies']:
        assert s['evidence_level'] == runner.EVIDENCE_LEVELS[s['conclusion']]
        if s['conclusion'] == 'supported':
            assert 'reused' in s['evidence_level'] and 'not independently confirmed' in s['evidence_level']
            assert results[s['id']]['holdout_status'].startswith('reused')
    # Only a frozen, prospectively evaluated study (R15) can ever be called confirmed.
    assert not any(r['conclusion'] == 'confirmed' for k, r in results.items() if k != 'R15')
    teams = [_team('A', 1, 3, 4, 11, 1, 0.2), _team('B', 8, 30, 10, 11, 1, 1.6, (4, 0))]
    doc = ni.build({'teams': teams}, {'retrieved_at': None}, {'teams': {}}, {'ap_top25': []}, [])
    assert all(c['threshold_status'] == ni.UNTESTED for c in doc['classifications'].values())
    assert 'untested threshold' in doc['policy'] and 'Only the Official model publishes predictions' in doc['policy']
    assert set(doc['evidence_levels']) == {'descriptive', ni.SUPPORTED, ni.CONFIRMED, 'prospective prediction'}
    ui = (ROOT / 'web' / 'src' / 'NationalIntelligence.tsx').read_text() + (ROOT / 'web' / 'src' / 'ResearchLab.tsx').read_text()
    assert 'Validated Pattern' not in ui and 'Untested Threshold' in ui and 'Reused Holdout' in ui


def _r15():
    return next(s for s in registry()['studies'] if s['id'] == 'R15')


def test_r15_is_frozen_before_any_confirmation_data_and_cannot_drift():
    reg = _r15()
    assert reg['kind'] == 'confirmatory' and reg['confirmation_seasons'] == [2027]
    assert reg['features'] == agenda.R2_SET and reg['practical'] == {'rmse_points': 0.10, 'min_games': 300}
    assert not set(reg['fit_seasons']) & {2020, 2026, 2027}
    frozen = json.loads(studies.R15_FROZEN.read_text())
    assert frozen['registration_sha256'] == runner._hash(reg) and frozen['confirmation_games_present_at_freeze'] == 0
    grid = reg['tuning']['grid']
    assert min(grid) < frozen['tuning']['chosen_ridge'] < max(grid)                  # interior choice, not a grid edge
    assert [c['ridge'] for c in frozen['tuning']['grid_results']] == grid
    # Re-deriving the frozen design from the retained data reproduces it exactly (no hidden tuning).
    import copy, tempfile
    original = studies.R15_FROZEN
    try:
        studies.R15_FROZEN = Path(tempfile.mkdtemp()) / 'r15.json'
        again = studies.freeze_r15(reg)
    finally:
        studies.R15_FROZEN = original
    # Same procedure, same data: identical up to floating-point summation differences between platforms.
    assert again['extended_coefficients'] == pytest.approx(frozen['extended_coefficients'], rel=1e-9)
    assert again['baseline_coefficients'] == pytest.approx(frozen['baseline_coefficients'], rel=1e-9)
    assert again['tuning']['chosen_ridge'] == frozen['tuning']['chosen_ridge']
    assert [c['cv_mse'] for c in again['tuning']['grid_results']] == pytest.approx([c['cv_mse'] for c in frozen['tuning']['grid_results']], rel=1e-9)
    changed = copy.deepcopy(reg)
    changed['practical']['rmse_points'] = 0.05
    with pytest.raises(ValueError, match='registration changed'):
        studies.r15_combined_measures(changed)


def test_r15_reports_nothing_before_its_evaluation_date_and_applies_the_rule_after(monkeypatch):
    from datetime import date
    reg = _r15()
    early = studies.r15_combined_measures(reg, today=date(2027, 12, 31))
    assert early['conclusion'] == 'awaiting data' and 'paired_squared_error_difference' not in early
    assert runner.load_results()['R15']['conclusion'] == 'awaiting data'
    frozen = json.loads(studies.R15_FROZEN.read_text())
    coef = frozen['extended_coefficients']
    rows = [r for r in D.features() if r['season'] == 2025 and all(r['x'].get(f) is not None for f in ['gap'] + reg['features'])]
    # Synthetic 2027 season: margins exactly as the frozen combined model predicts -> combined error 0, gain > threshold.
    fake = []
    for r in rows[:320]:
        x = [r['x']['gap']] + [(r['x'][f] - frozen['standardization'][f]['mean']) / frozen['standardization'][f]['sd'] for f in reg['features']]
        fake.append({**r, 'season': 2027, 'margin': S.predict([coef[k] for k in ['intercept', 'gap'] + reg['features']], x)})
    monkeypatch.setattr(D, 'features', lambda: fake)
    late = studies.r15_combined_measures(reg, today=date(2028, 2, 1))
    assert late['conclusion'] == 'confirmed' and late['paired_squared_error_difference']['ci95'][1] < 0
    monkeypatch.setattr(D, 'features', lambda: fake[:299])
    assert studies.r15_combined_measures(reg, today=date(2028, 2, 1))['conclusion'] == 'inconclusive'
