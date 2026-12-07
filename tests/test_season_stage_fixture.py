"""The controlled browser-test season stage is exactly what the existing publishers derive from the frozen snapshot."""
import json
from pathlib import Path

from scripts.stage_season_fixture import STAGE, build

ROOT = Path(__file__).resolve().parents[1]


def test_controlled_stage_files_match_the_existing_publishers():
    for name, payload in build(ROOT / STAGE).items():
        committed = json.loads((ROOT / STAGE / name).read_text())
        assert committed == json.loads(json.dumps(payload)), f'{name}: regenerate with python -m scripts.stage_season_fixture'


def test_controlled_stage_is_championship_week_with_home_and_away_games_and_no_selections():
    report = json.loads((ROOT / STAGE / 'season-2026-report.json').read_text())
    fbs = {t['team'] for t in report['rankings']}
    pending = {g['game_id'] for g in report['schedule'] if not g['completed']}
    games = [p for p in report['predictions'] if p['game_id'] in pending and p['home'] in fbs and p['away'] in fbs]
    assert len(games) >= 4 and any(not g['neutral_site'] for g in games)
    assert 'official_cfp_selections' not in report and report['projected_bracket']['seeds']
