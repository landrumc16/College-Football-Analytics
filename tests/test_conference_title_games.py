"""Scheduled conference championship games decide conference titles in the CFP simulation (Dec 3 defect: the
simulation staged its own title game between the two conference-win leaders, giving Iowa a 31.6% Big Ten title and
CFP chance although the Big Ten title game is UCLA at Indiana)."""
import json
from datetime import date
from pathlib import Path

import pytest

from cfb_analytics import cfp_selections
from cfb_analytics.cfp import SELECTION_DAYS, conference_title_games, simulate_cfp
from cfb_analytics.model import win_probability_from_rating_gap
from cfb_analytics.v6_scenarios import ScenarioRandom, scenario_input

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / 'research' / 'v6' / 'scenario-title-games-fixture.json'


def packet(with_titles=True):
    report = json.loads((ROOT / 'data/season-2026-report.json').read_text())
    if with_titles:
        report['cfp']['methodology'] = 'Scheduled conference championship games decide those titles.'
    return scenario_input(report, json.loads((ROOT / 'data/cfbd-2026-games.json').read_text()))


def test_selection_day_matches_the_official_selection_module():
    assert SELECTION_DAYS[2026] == cfp_selections.SELECTION_DAY


def test_detects_one_scheduled_title_game_per_conference_and_ignores_later_games():
    titles = packet()['title_games']
    assert len(titles) == 10 and 'Independent' not in titles
    assert {(t['away'], t['home']) for t in titles.values()} >= {('UCLA', 'Indiana'), ('San Diego State', 'Boise State'),
                                                                  ('Texas Tech', 'Utah'), ('Texas', 'Georgia')}
    assert all(t['winner'] is None for t in titles.values())
    assert 'Army' not in {t['home'] for t in titles.values()} | {t['away'] for t in titles.values()}   # Dec 12


def test_final_title_game_fixes_the_champion_and_ambiguity_is_left_alone():
    conf = {'A': 'X', 'B': 'X', 'C': 'X', 'D': 'Y', 'E': 'Y'}
    day = date(2026, 12, 6)
    games = [{'game_id': 1, 'home': 'A', 'away': 'B', 'start_date': '2026-12-05T20:00:00Z', 'completed': True,
              'home_score': 20, 'away_score': 27},
             {'game_id': 2, 'home': 'D', 'away': 'E', 'start_date': '2026-12-05T20:00:00Z', 'completed': False},
             {'game_id': 3, 'home': 'E', 'away': 'D', 'start_date': '2026-12-04T20:00:00Z', 'completed': False},
             {'game_id': 4, 'home': 'A', 'away': 'C', 'start_date': '2026-11-28T20:00:00Z', 'completed': False}]
    found = conference_title_games(games, conf, day)
    assert found == {'X': {'game_id': 1, 'home': 'A', 'away': 'B', 'winner': 'B'}}      # Y: two candidates -> none


def test_only_title_game_participants_can_win_and_titles_follow_the_game_probability():
    data = packet()
    kw = dict(simulations=4000, seed=2026, scale=data['scale'], home_edge=data['home_edge'], fcs_rating=data['fcs_rating'])
    out = {t['team']: t for t in simulate_cfp(data['teams'], data['games'], title_games=data['title_games'], **kw)['teams']}
    for conf, tg in data['title_games'].items():
        members = [n for n, t in data['teams'].items() if t['conference'] == conf]
        assert all(out[n]['conference_title'] == 0 for n in members if n not in (tg['home'], tg['away'])), conf
        assert out[tg['home']]['conference_title'] + out[tg['away']]['conference_title'] == pytest.approx(1, abs=2e-4)
        game = next(g for g in data['games'] if {g['home'], g['away']} == {tg['home'], tg['away']})
        home = game['home']
        gap = data['teams'][home]['rating'] - data['teams'][game['away']]['rating'] + (0 if game['neutral_site'] else data['home_edge'])
        if home != tg['home']:
            gap = -gap
        assert out[tg['home']]['conference_title'] == pytest.approx(win_probability_from_rating_gap(gap, data['scale']), abs=0.03)
    assert out['Iowa']['conference_title'] == 0 and out['Texas State']['conference_title'] == 0
    assert abs(sum(t['cfp_field'] for t in out.values()) - 12) < 0.003      # per-team rounding to 4 places


def test_completed_title_game_champion_is_fixed():
    data = packet()
    titles = {**data['title_games'], 'Big Ten': {**data['title_games']['Big Ten'], 'winner': 'UCLA'}}
    games = [g for g in data['games'] if {g['home'], g['away']} != {'UCLA', 'Indiana'}]
    out = {t['team']: t for t in simulate_cfp(data['teams'], games, simulations=500, title_games=titles,
                                              scale=data['scale'], home_edge=data['home_edge'])['teams']}
    assert out['UCLA']['conference_title'] == 1 and out['Indiana']['conference_title'] == 0


def test_invalid_or_missing_title_games_are_rejected():
    data = packet()
    bad = {**data['title_games'], 'SEC': {**data['title_games']['SEC'], 'winner': 'Alabama'}}
    with pytest.raises(ValueError):
        simulate_cfp(data['teams'], data['games'], simulations=10, title_games=bad)
    games = [g for g in data['games'] if {g['home'], g['away']} != {'Texas', 'Georgia'}]
    with pytest.raises(ValueError, match='missing'):
        simulate_cfp(data['teams'], games, simulations=10, title_games=data['title_games'])


def test_default_rule_is_unchanged_and_packets_follow_their_report():
    old = packet(with_titles=False)
    assert old['title_games'] == {}                                   # a report built before the rule keeps it
    report = json.loads((ROOT / 'data/season-2026-report.json').read_text())
    tg = old['title_games'] or None
    assert simulate_cfp(old['teams'], old['games'], scale=old['scale'], home_edge=old['home_edge'],
                        fcs_rating=old['fcs_rating'], title_games=tg) == report['cfp']


def test_browser_parity_fixture_matches_python():
    fixture = json.loads(FIXTURE.read_text())
    data = fixture['input']
    for case in fixture['cases']:
        out = simulate_cfp(data['teams'], data['games'], simulations=data['draws'], seed=data['seed'], scale=data['scale'],
                           home_edge=data['home_edge'], fcs_rating=data['fcs_rating'], winner_overrides=case['overrides'],
                           random_source=ScenarioRandom(data['seed']), title_games=data['title_games'])
        assert [{k: t[k] for k in ('team', 'conference_title', 'cfp_field', 'national_title')}
                for t in sorted(out['teams'], key=lambda t: t['team'])] == case['teams']
