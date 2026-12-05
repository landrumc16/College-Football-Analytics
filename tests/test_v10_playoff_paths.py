"""Version 10 M8: championship and playoff paths built only from the published simulation, the verified title-game
registry, official rules and official selections (no competing calculation)."""
import json
from copy import deepcopy
from pathlib import Path

import pytest

from cfb_analytics import cfp_selections, contracts, playoff_paths
from cfb_analytics.cfp import IMPACT_MIN_CHANGE
from cfb_analytics.model import model_home_margin, win_probability_from_rating_gap
from cfb_analytics.parity import load_baseline
from cfb_analytics.pipeline import build_season_report

ROOT = Path(__file__).resolve().parents[1]
# Pre-championship inputs, frozen from main at daa1e9f1 (CFBD snapshot retrieved 2026-12-04T19:46Z, every
# regular-season game final, no title game played). These tests state facts about that point in the season (title
# games still to be played, no official selections); the production refresh rewrites data/ before running pytest, so
# reading data/ here made the gate fail as soon as real title-game results arrived. Live data is still checked by the
# reproduction tests below and elsewhere (explain_publish, v7_validation, contracts, integrity audit).
FROZEN = ROOT / 'tests' / 'fixtures' / 'pre-championship-2026'
SNAPSHOT = json.loads((FROZEN / 'cfbd-2026-games.json').read_text())
POLLS = json.loads((FROZEN / 'poll-2026-snapshot.json').read_text())
LIVE_POLLS = json.loads((ROOT / 'data/poll-2026-snapshot.json').read_text())     # what the fast lane reads from the repository


@pytest.fixture(scope='module')
def report():
    return build_season_report(SNAPSHOT, load_baseline(ROOT / 'tests' / 'fixtures')[0])


@pytest.fixture(scope='module')
def paths(report):
    return playoff_paths.build(report, POLLS)


def by_team(doc):
    return {t['team']: t for t in doc['teams']}


def impact(report, a, b):
    return next(g for g in report['cfp']['game_impacts']['games'] if {g['home'], g['away']} == {a, b})


def test_conditional_shares_reconcile_with_the_published_odds(report):
    """Recorded from the same simulated seasons: each team's published field chance is exactly the share-weighted mix of
    its two conditional chances (law of total probability, up to rounding)."""
    teams = {t['team']: t for t in report['cfp']['teams']}
    checked = 0
    for g in report['cfp']['game_impacts']['games']:
        for e in g['effects']:
            for key in ('cfp_field', 'first_round_bye'):
                mixed = g['home_win_share'] * e[f'{key}_if_home_wins'] + g['away_win_share'] * e[f'{key}_if_away_wins']
                assert mixed == pytest.approx(teams[e['team']][key], abs=2e-4)
                checked += 1
    assert checked > 40


def test_impacts_follow_the_official_rules_and_list_no_noise(report):
    # A Power Four champion always qualifies (rule), whichever way the game goes.
    big_ten = impact(report, 'Indiana', 'UCLA')
    ucla = next(e for e in big_ten['effects'] if e['team'] == 'UCLA')
    assert ucla['cfp_field_if_away_wins'] == 1.0
    # Every listed non-participant effect is material; Army-Navy changes nobody's chances beyond noise.
    for g in report['cfp']['game_impacts']['games']:
        for e in g['effects']:
            if e['team'] not in (g['home'], g['away']):
                assert max(abs(e[f'{k}_if_home_wins'] - e[f'{k}_if_away_wins']) for k in ('cfp_field', 'first_round_bye')) >= IMPACT_MIN_CHANGE
    assert {e['team'] for e in impact(report, 'Army', 'Navy')['effects']} == {'Army', 'Navy'}


def test_conference_elimination_comes_only_from_the_verified_registry(paths, report):
    teams = by_team(paths)
    assert teams['Tennessee']['conference_path']['status'] == 'eliminated'
    assert 'Georgia vs Texas' in teams['Tennessee']['conference_path']['statement']
    assert teams['Georgia']['conference_path']['status'] == 'in championship game'
    assert teams['Notre Dame']['conference_path']['status'] == 'not applicable'
    # A regular-season meeting of the same two teams is never read as the championship result.
    assert teams['Miami (FL)']['conference_path']['status'] == 'in championship game'
    assert teams['Wake Forest']['conference_path']['status'] == 'in championship game'


def test_no_team_is_called_clinched_or_eliminated_from_the_cfp_before_official_facts(paths):
    for t in paths['teams']:
        assert t['cfp_path']['status'] == 'undecided'
        if t['cfp_field'] == 0:
            assert 'not mathematical elimination' in t['cfp_path']['statement']
    assert by_team(paths)['Iowa']['cfp_field'] == 0


def test_own_game_conditionals_and_helpful_results_state_their_assumptions(paths):
    teams = by_team(paths)
    ucla = teams['UCLA']['own_games'][0]
    assert ucla['opponent'] == 'Indiana' and ucla['win']['cfp_field'] == 1.0
    byu = teams['BYU']['other_results'][0]
    assert byu['helps'] == 'Indiana beats UCLA' and byu['if_helps'] > byu['if_hurts']
    assert 'every other remaining game is simulated' in paths['method']['assumptions']
    assert "not the committee's ranking" in paths['method']['assumptions']


def test_final_power_title_game_clinches_an_automatic_bid(report):
    final = deepcopy(report)
    final['cfp']['title_games']['Big Ten']['winner'] = 'UCLA'
    teams = by_team(playoff_paths.build(final, POLLS))
    assert teams['UCLA']['conference_path']['status'] == 'champion'
    assert teams['UCLA']['cfp_path']['status'] == 'clinched automatic bid'
    assert teams['Indiana']['conference_path']['status'] == 'runner-up'
    assert teams['Indiana']['cfp_path']['status'] == 'undecided'
    # A group champion has no guaranteed bid.
    final['cfp']['title_games']['Conference USA']['winner'] = 'Liberty'
    assert by_team(playoff_paths.build(final, POLLS))['Liberty']['cfp_path']['status'] == 'undecided'


def test_official_selections_decide_selection_and_accountability_scores_the_archive(report):
    seeds = [{'seed': s['seed'], 'team': s['team']} for s in report['projected_bracket']['seeds']]
    seeds[11] = {'seed': 12, 'team': 'Boise State'}
    official = {'status': 'official', 'seeds': seeds}
    pending = playoff_paths.build(report, POLLS)['accountability']
    assert pending['status'] == 'pending'
    archive = {'archived_at': '2026-12-06T16:00:00+00:00', 'projected_bracket': report['projected_bracket'],
               'cfp_odds': [{k: t.get(k) for k in ('team', 'cfp_field')} for t in report['cfp']['teams']]}
    doc = playoff_paths.build(report, POLLS, official=official, archive=archive)
    teams = by_team(doc)
    assert doc['status'] == 'official'
    assert teams['Boise State']['cfp_path']['status'] == 'selected'
    assert teams['Iowa']['cfp_path']['status'] == 'not selected'
    acc = doc['accountability']
    projected_12 = report['projected_bracket']['seeds'][11]['team']
    assert acc['status'] == 'scored' and acc['selected_not_projected'] == ['Boise State']
    assert acc['projected_not_selected'] == [projected_12]
    expected = sum((t['cfp_field'] - (t['team'] in {s['team'] for s in seeds})) ** 2 for t in report['cfp']['teams']) / len(report['cfp']['teams'])
    assert acc['field_brier_score'] == round(expected, 5)
    assert doc['bracket']['status'] == 'official'


def test_bracket_chances_use_the_incumbent_formula(report, paths):
    meta = report['model_metadata']
    ratings = {r['team']: r['rating'] for r in report['rankings']}
    for m in paths['bracket']['matchups']:
        margin = model_home_margin(ratings[m['home']], ratings[m['away']], neutral=False, home_field_advantage=meta['home_field_advantage'])
        assert m['home_win_probability'] == round(win_probability_from_rating_gap(margin, meta['prediction_scale']), 4)
    assert len(paths['bracket']['matchups']) == 4 and len(paths['bracket']['byes']) == 4


def test_bubble_resumes_are_completed_game_facts(paths, report):
    assert paths['bubble']['teams']
    for r in paths['bubble']['teams']:
        wins, losses = map(int, r['record'].split('-'))
        assert len(r['losses']) == losses
        assert r['wins_vs_committee_top25'] <= wins
    assert "committee's criteria are not modeled" in paths['bubble']['rule']


def test_published_file_meets_its_contract_and_is_built_with_the_other_v10_evidence(paths):
    assert contracts.validate(paths, contracts.for_site('v10-playoff-paths.json')) == []
    for workflow in ('dashboard.yml', 'v5-acceptance.yml'):
        text = (ROOT / '.github/workflows' / workflow).read_text()
        assert 'python -m cfb_analytics.playoff_paths' in text and 'v10-playoff-paths.json' in text


def _fast_site(tmp_path, report, stale_ranks):
    """A deployed artifact whose paths were built from an earlier committee ranking."""
    site = tmp_path / 'site'
    site.mkdir()
    (site / 'season-report.json').write_text(json.dumps(report))
    earlier = deepcopy(LIVE_POLLS)
    earlier['cfp_top25'] = [dict(r, rank=stale_ranks.get(r['team'], r['rank'])) for r in earlier.get('cfp_top25', [])]
    (site / 'v10-playoff-paths.json').write_text(json.dumps(playoff_paths.build(report, earlier)))
    return site


def test_fast_lane_ranking_publication_rebuilds_the_paths_from_the_new_snapshot(tmp_path, report):
    from cfb_analytics import fast_publish
    top = LIVE_POLLS['cfp_top25'][:2]
    site = _fast_site(tmp_path, report, {top[0]['team']: top[1]['rank'], top[1]['team']: top[0]['rank']})
    record = fast_publish.refresh_paths(site, ROOT, ['data/poll-2026-snapshot.json'])
    doc = json.loads((site / 'v10-playoff-paths.json').read_text())
    assert record['path'] == 'v10-playoff-paths.json' and record['bytes'] == len((site / 'v10-playoff-paths.json').read_bytes())
    ranks = {t['team']: t['committee_rank'] for t in doc['teams']}
    assert all(ranks.get(r['team'], r['rank']) == r['rank'] for r in top)            # the published ranking, not the old one
    assert doc['sources']['committee_rankings']['cfp_published_at'] == LIVE_POLLS.get('cfp_published_at')
    assert not contracts.validate(doc, contracts.for_site('v10-playoff-paths.json'))


def test_fast_lane_leaves_the_paths_alone_without_a_ranking_change(tmp_path, report):
    from cfb_analytics import fast_publish
    site = _fast_site(tmp_path, report, {})
    before = (site / 'v10-playoff-paths.json').read_bytes()
    assert fast_publish.refresh_paths(site, ROOT, ['web/public/fast-results.json']) is None
    assert (site / 'v10-playoff-paths.json').read_bytes() == before
    (site / 'v10-playoff-paths.json').unlink()                                       # an artifact without paths
    assert fast_publish.refresh_paths(site, ROOT, ['data/poll-2026-snapshot.json']) is None


def test_fast_lane_paths_rebuild_failure_raises_so_the_full_build_runs(tmp_path, report):
    from cfb_analytics import fast_publish
    site = _fast_site(tmp_path, report, {})
    (site / 'season-report.json').write_text('{"truncated": ')
    with pytest.raises(ValueError):
        fast_publish.refresh_paths(site, ROOT, ['data/poll-2026-snapshot.json'])
