"""Automatic season transition and season-calendar dates (2027 readiness; nothing invented)."""
import json
from datetime import date, datetime, timezone

from cfb_analytics import season


def test_january_and_february_belong_to_the_previous_season():
    assert season.calendar_season(date(2027, 1, 20)) == 2026
    assert season.calendar_season(date(2027, 2, 28)) == 2026
    assert season.calendar_season(date(2027, 3, 1)) == 2027


def test_cfp_release_dates_come_from_the_calendar_and_unpublished_dates_stay_unknown():
    assert season.cfp_dates(2026) == {(11, 10), (11, 17), (11, 24), (12, 1), (12, 6)}
    assert season.is_cfp_release_day(date(2026, 12, 6))
    assert season.cfp_release_dates(2027) == []                  # not yet published by the CFP
    assert not season.is_cfp_release_day(date(2027, 11, 9))
    assert season.info(2027)["playoff_field_size"] == 24 and season.info(2027)["selection_day"] is None


def test_the_active_season_moves_only_when_the_new_season_has_a_schedule_and_a_ready_roster(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    (data / "cfbd-2026-games.json").write_text("{}")
    august = datetime(2027, 8, 20, tzinfo=timezone.utc)
    assert season.active_season(august, tmp_path) == 2026              # nothing for 2027 yet
    (data / "cfbd-2027-games.json").write_text("{}")
    assert season.active_season(august, tmp_path) == 2026              # schedule but no roster with priors
    (data / "season-2027-teams.json").write_text(json.dumps({"season": 2027, "ready": False}))
    assert season.active_season(august, tmp_path) == 2026
    (data / "season-2027-teams.json").write_text(json.dumps({"season": 2027, "ready": True, "teams": []}))
    assert season.active_season(august, tmp_path) == 2027
    assert season.active_season(datetime(2027, 1, 10, tzinfo=timezone.utc), tmp_path) == 2026


def test_no_runtime_guard_is_pinned_to_2026():
    import re
    from pathlib import Path
    src = Path(__file__).resolve().parents[1] / "src" / "cfb_analytics"
    for name in ("event_watcher.py", "poll_refresh.py", "poll_sources.py", "report.py"):
        text = (src / name).read_text()
        assert not re.search(r"year\s*[!=]=\s*2026|seasonid=2026|Only 2026 is supported", text), name
    refresh = (src.parents[1] / ".github/workflows/refresh-data.yml").read_text()
    assert "Only the 2026 season is supported" not in refresh and "python -m cfb_analytics.season" in refresh
