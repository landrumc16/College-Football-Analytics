"""Version 10 M8 (V10-8.1): clinch and elimination proven over every remaining outcome under the official 2026 rules;
committee discretion stated wherever it prevents a deterministic conclusion; a simulated 0 is never elimination."""
import json
from pathlib import Path

import pytest

from cfb_analytics import playoff_paths, qualification
from cfb_analytics.parity import load_baseline
from cfb_analytics.pipeline import build_season_report

ROOT = Path(__file__).resolve().parents[1]
# Pre-championship inputs, frozen from main at daa1e9f1 (CFBD snapshot retrieved 2026-12-04T19:46Z, every
# regular-season game final, no title game played). These tests state facts about that point in the season (title
# games still to be played, no official selections); the production refresh rewrites data/ before running pytest, so
# reading data/ here made the gate fail as soon as real title-game results arrived. Live data is still checked
# elsewhere (explain_publish, v7_validation, contracts, integrity audit).
FROZEN = ROOT / 'tests' / 'fixtures' / 'pre-championship-2026'
SNAPSHOT = json.loads((FROZEN / 'cfbd-2026-games.json').read_text())
POLLS = json.loads((FROZEN / 'poll-2026-snapshot.json').read_text())
POWER = ('ACC', 'Big 12', 'Big Ten', 'SEC')


@pytest.fixture(scope='module')
def report():
    return build_season_report(SNAPSHOT, load_baseline(ROOT / 'tests' / 'fixtures')[0])


@pytest.fixture(scope='module')
def verified(report):
    order = [r['team'] for r in sorted(POLLS.get('cfp_top25', []), key=lambda r: r['rank'])]
    return qualification.verify(report, playoff_paths.title_games(report), order)


def test_every_remaining_outcome_is_enumerated_and_agrees_with_the_simulation(report, verified):
    titles = playoff_paths.title_games(report)
    summary = verified['summary']
    open_games = qualification.remaining_games(report, titles)
    assert summary['enumerated'] and summary['outcomes'] == 2 ** len(open_games)
    assert summary['simulation_cross_check'] == {'contradictions': [], 'passed': True}
    rows = {r['team']: r for r in report['cfp']['teams']}
    for team, status in verified['teams'].items():
        # Before the official selections no team is ever called out of the field, however small its simulated chance.
        assert status['field'] in ('clinched', 'committee decision')
        conf = rows[team]['conference']
        game = titles.get(conf)
        if status['conference_title'] == 'eliminated':
            assert rows[team]['conference_title'] == 0 and team not in (game['home'], game['away'])
        if conf in POWER and game and not game['winner']:
            if team in (game['home'], game['away']):
                assert status['automatic_bid'] == 'possible' and 'Championship against' in status['automatic_bid_condition']
                assert status['outcomes_with_conference_title'] == summary['outcomes'] // 2
            else:
                assert status['automatic_bid'] == 'eliminated'      # proven: no outcome makes it a Power Four champion
    zero = [t for t, r in rows.items() if r['cfp_field'] == 0]
    assert zero and all(verified['teams'][t]['field'] == 'committee decision' for t in zero)
    assert 'committee' in summary['committee_limit']


def test_fixed_committee_order_is_labelled_an_assumption_and_follows_the_rules(verified):
    summary = verified['summary']
    assert 'assumption' in summary['fixed_committee_order'].lower()
    fixed = {t: s['fixed_committee_order'] for t, s in verified['teams'].items() if s.get('fixed_committee_order')}
    assert fixed
    order = [r['team'] for r in sorted(POLLS['cfp_top25'], key=lambda r: r['rank'])]
    n = summary['outcomes']
    # The committee's top four (straight seeding) keep byes in every outcome when the order is held fixed.
    for team in order[:4]:
        if team in fixed:
            assert fixed[team]['first_round_bye'] == n and fixed[team]['in_field'] == n


def _synthetic(titles_final=False, sim_field=1.0, extra_games=0):
    teams = [('A', 'SEC'), ('B', 'SEC'), ('C', 'ACC'), ('D', 'ACC'), ('E', 'Big Ten'), ('F', 'Big Ten'), ('G', 'Big 12'),
             ('H', 'Big 12'), ('I', 'Sun Belt'), ('J', 'Sun Belt'), ('Notre Dame', 'Independent'), ('K', 'SEC'),
             ('L', 'Big Ten'), ('M', 'ACC'), ('N', 'Big 12')]
    titles, schedule = {}, []
    for i, conf in enumerate(('SEC', 'ACC', 'Big Ten', 'Big 12', 'Sun Belt')):
        home, away = teams[2 * i][0], teams[2 * i + 1][0]
        titles[conf] = {'game_id': 100 + i, 'home': home, 'away': away, 'winner': home if titles_final else None}
        schedule.append({'game_id': 100 + i, 'week': 14, 'home': home, 'away': away, 'completed': titles_final})
    for j in range(extra_games):
        schedule.append({'game_id': 900 + j, 'week': 14, 'home': 'K', 'away': 'L', 'completed': False})
    rows = [{'team': t, 'conference': c, 'conference_title': 0.5, 'cfp_field': 0.5, 'first_round_bye': 0.1} for t, c in teams]
    for r in rows:
        if r['team'] in ('K', 'L', 'M', 'N', 'Notre Dame'):
            r['conference_title'] = 0 if r['conference'] != 'Independent' else None
            r['cfp_field'] = 0.0
        if titles_final and r['team'] in ('A', 'C', 'E', 'G', 'I'):
            r['conference_title'], r['cfp_field'] = 1, sim_field
        if titles_final and r['team'] in ('B', 'D', 'F', 'H', 'J'):
            r['conference_title'] = 0
    return {'cfp': {'teams': rows, 'game_impacts': {'games': []}}, 'schedule': schedule}, titles


def test_a_power_four_champion_is_clinched_and_a_simulation_disagreement_is_reported():
    report, titles = _synthetic(titles_final=True)
    result = qualification.verify(report, titles)
    assert result['teams']['A']['field'] == 'clinched' and result['teams']['A']['conference_title'] == 'clinched'
    assert result['teams']['B']['automatic_bid'] == 'eliminated' and result['teams']['B']['field'] == 'committee decision'
    assert result['teams']['I']['automatic_bid'] == 'not applicable'     # group champion: committee ranking decides
    assert result['summary']['outcomes'] == 1 and result['summary']['simulation_cross_check']['passed']
    bad, titles = _synthetic(titles_final=True, sim_field=0.9)
    contradictions = qualification.verify(bad, titles)['summary']['simulation_cross_check']['contradictions']
    assert any('clinched an automatic bid' in c for c in contradictions)


def test_fixed_order_applies_every_bid_rule_including_an_unranked_group_bid():
    report, titles = _synthetic()
    # Ranked order without any group-conference team: one place is held for an unranked group team.
    order = ['A', 'B', 'Notre Dame', 'C', 'D', 'E', 'F', 'G', 'H', 'K', 'L', 'M', 'N']
    result = qualification.verify(report, titles, order)
    fixed = {t: s.get('fixed_committee_order') for t, s in result['teams'].items()}
    n = result['summary']['outcomes']
    assert n == 2 ** 5
    assert fixed['Notre Dame']['in_field'] == n                          # top 12: automatic (official rule)
    assert fixed['I'] is None and fixed['J'] is None                     # group bid identity unknown: no claim
    assert 'unranked' in result['summary']['fixed_committee_order'] or 'not ranked' in result['summary']['fixed_committee_order']
    # 4 champions + Notre Dame + 1 unranked group place leave 6 at-large places in committee order.
    assert fixed['A']['in_field'] == n and fixed['A']['first_round_bye'] == n
    assert fixed['M']['in_field'] == 0 and fixed['N']['in_field'] == 0


def test_official_selections_decide_and_large_enumerations_make_no_claims():
    report, titles = _synthetic()
    official = {'seeds': [{'seed': 1, 'team': 'A'}]}
    result = qualification.verify(report, titles, None, official)
    assert result['teams']['A']['field'] == 'selected' and result['teams']['K']['field'] == 'not selected'
    big, titles = _synthetic(extra_games=qualification.MAX_ENUMERATED_GAMES)
    result = qualification.verify(big, titles)
    assert not result['summary']['enumerated'] and 'exceed' in result['summary']['basis']
    assert all(s['conference_title'] in ('undetermined', 'not applicable') for s in result['teams'].values())


def test_total_probability_violations_are_reported():
    report, titles = _synthetic()
    report['cfp']['game_impacts']['games'] = [{'home': 'K', 'away': 'L', 'home_win_share': 0.5, 'away_win_share': 0.5,
                                               'effects': [{'team': 'A', 'cfp_field_if_home_wins': 0.9, 'cfp_field_if_away_wins': 0.9,
                                                            'first_round_bye_if_home_wins': 0.1, 'first_round_bye_if_away_wins': 0.1}]}]
    problems = qualification.verify(report, titles)['summary']['simulation_cross_check']['contradictions']
    assert any('conditionals imply' in p for p in problems)


def test_paths_publish_the_rules_check(report):
    doc = playoff_paths.build(report, POLLS)
    assert doc['qualification']['enumerated'] and doc['qualification']['simulation_cross_check']['passed']
    assert all(t['rules_check'] for t in doc['teams'])


def test_archived_season_replay_evidence_passed_without_look_ahead():
    """docs/evidence/v10/playoff-replay-2026.json (scripts/v10_playoff_replay.py; needs full git history, so CI checks
    the committed evidence): every replayed CFP ranking release used only information available then."""
    doc = json.loads((ROOT / 'docs/evidence/v10/playoff-replay-2026.json').read_text())
    replayed = [p for p in doc['points'] if p['status'] == 'replayed']
    assert doc['all_passed'] and len(replayed) >= 5
    for p in replayed:
        assert p['passed'] and p['checks']['no_completed_game_after_point'] and p['checks']['snapshot_retrieved_before_point']
        assert p['inputs']['cfbd_retrieved_at'] <= p['evaluated_at']
        assert p['inputs']['committee_ranking'] <= p['evaluated_at'][:10]
        assert p['checks']['zero_never_elimination'] and p['checks']['no_stated_elimination_contradicted_later']
    unavailable = [p for p in doc['points'] if p['status'] != 'replayed']
    assert all('no CFBD snapshot' in p['reason'] for p in unavailable)
    assert any(p['checks']['verified_title_games_used'] == 10 for p in replayed)
