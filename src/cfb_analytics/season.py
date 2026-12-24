"""Which season is current, and its published dates (operations/season-calendar.json).

A college football season runs from late August into January: dates in January and February belong to the previous
season. The active season moves to a new year automatically once that season has a CFBD schedule snapshot and a
ready roster with priors (season_priors.py); until then the previous season stays active, so the site keeps showing
complete, verified information rather than an empty or invented new season.
"""
from __future__ import annotations

import json
from datetime import date, datetime, timezone
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CALENDAR = ROOT / "operations" / "season-calendar.json"


def calendar_season(day: date) -> int:
    return day.year if day.month >= 3 else day.year - 1


@lru_cache(maxsize=None)
def _calendar(path=CALENDAR):
    return json.loads(Path(path).read_text())["seasons"]


def info(season: int) -> dict:
    return _calendar().get(str(season), {})


def cfp_release_dates(season: int) -> list[date]:
    """Official CFP ranking release dates; empty when not yet published."""
    return [date.fromisoformat(d) for d in info(season).get("cfp_release_dates") or []]


def cfp_dates(season: int) -> set[tuple[int, int]]:
    """(month, day) of the season's CFP releases (all fall in the season's own calendar year)."""
    return {(d.month, d.day) for d in cfp_release_dates(season)}


def is_cfp_release_day(day: date) -> bool:
    return day in cfp_release_dates(calendar_season(day))


def ready(season: int, root=ROOT) -> bool:
    from .season_priors import BASELINE_SEASON, roster_path
    data = Path(root) / "data"
    if not (data / f"cfbd-{season}-games.json").exists():
        return False
    if season == BASELINE_SEASON:
        return True
    try:
        return bool(json.loads(roster_path(season, root).read_text()).get("ready"))
    except (OSError, ValueError):
        return False


def active_season(now: datetime | None = None, root=ROOT) -> int:
    """The calendar season if it is ready, else the latest earlier season that is."""
    now = now or datetime.now(timezone.utc)
    season = calendar_season(now.date())
    from .season_priors import BASELINE_SEASON
    while season > BASELINE_SEASON and not ready(season, root):
        season -= 1
    return max(season, BASELINE_SEASON)


if __name__ == "__main__":
    print(active_season())
