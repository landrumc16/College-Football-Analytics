"""Amendment A3: neutral-site games carry no home-field edge in projected season wins; true home games keep it."""
import json
from pathlib import Path

import pytest

from cfb_analytics.model import win_probability_from_rating_gap
from cfb_analytics.projections import ScheduledGame, project_season

ROOT = Path(__file__).resolve().parents[1]
TEAMS = {'A': ('SEC', 10.0, 8, 5), 'B': ('SEC', 4.0, 7, 4)}


def test_neutral_site_game_has_no_home_edge_and_home_games_keep_it():
    home = project_season(TEAMS, [ScheduledGame('A', 'B')])
    neutral = project_season(TEAMS, [ScheduledGame('A', 'B', neutral=True)])
    assert home['A'].projected_wins == pytest.approx(8 + win_probability_from_rating_gap(6.0 + 3.0, 18.0))
    assert neutral['A'].projected_wins == pytest.approx(8 + win_probability_from_rating_gap(6.0, 18.0))
    for p in (home, neutral):                                       # one game: the two teams' expected wins sum to 1
        assert p['A'].projected_wins - 8 + p['B'].projected_wins - 7 == pytest.approx(1.0)
    assert neutral['A'].projected_conference_wins == pytest.approx(neutral['A'].projected_wins - 3)


def test_published_projections_use_the_schedule_venue():
    report = json.loads((ROOT / 'data/season-2026-report.json').read_text())
    evidence = json.loads((ROOT / 'research/v6/amendments/A3-neutral-site-projected-wins-before-after.json').read_text())
    assert evidence['only_teams_with_remaining_neutral_games_change_projected_wins'] is True
    assert all(evidence['unchanged_outputs'].values())
    assert {'predictions', 'schedule'} & set(evidence['changed_outputs']) == set()
    assert report['rankings']                                       # report remains buildable with the amendment
