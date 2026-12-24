"""Team-level recruiting by position group (CFBD /recruiting/groups), for authorized team-level research only.

The suspended research item C-20261222T1609Z-Q-003-S2 needs defensive-only recruiting per FBS team-season; the retained
foundation holds class totals only, and the position-level class files are person-level records from a host outside the
approved register (research/autonomous/ESCALATIONS.md, 2026-12-22). CFBD publishes the same grouping as team aggregates.
This module keeps only team aggregates: team, conference, class year, position group, commits, average and total
rating, average stars. It never requests, stores or derives anything about an individual recruit.

One call per class year (startYear = endYear = year), through the shared quota client: research calls are below the
reserve kept for score publication, and a withheld quota fails the run without writing anything. The output records
its retrieval time; retrieval does not establish when the figures were originally published, so the snapshot is not
pregame evidence (historical_asof_verified: false).
Usage (Actions, CFBD quota permitting): python -m cfb_analytics.recruiting_groups --start 2015 --end 2024
"""
from __future__ import annotations

import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request

from .quota_client import urlopen

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "research" / "v6" / "recruiting-position-groups.json"
FIELDS = {"team": str, "conference": (str, type(None)), "positionGroup": str, "averageRating": (int, float),
          "totalRating": (int, float), "commits": int, "averageStars": (int, float)}
DEFENSE = {"Defensive Back", "Defensive Line", "Linebacker"}


def fetch_year(year, api_key):
    if not api_key:
        raise ValueError("CFBD_API_KEY required")
    url = "https://api.collegefootballdata.com/recruiting/groups?" + urlencode({"startYear": year, "endYear": year})
    with urlopen(Request(url, headers={"Authorization": f"Bearer {api_key}", "Accept": "application/json"}), timeout=60) as r:
        data = json.load(r)
    if not isinstance(data, list):
        raise ValueError("Unexpected recruiting groups response")
    return data


def normalize(rows, year):
    """Team aggregates only; any row that is not a well-formed team aggregate is refused, never repaired."""
    out = []
    for row in rows:
        if not isinstance(row, dict) or any(not isinstance(row.get(k), t) for k, t in FIELDS.items()):
            raise ValueError(f"Malformed recruiting group row for {year}: {sorted(row) if isinstance(row, dict) else row!r}")
        out.append({"year": year, "team": row["team"], "conference": row["conference"], "position_group": row["positionGroup"],
                    "side": "defense" if row["positionGroup"] in DEFENSE else "other", "commits": row["commits"],
                    "average_rating": row["averageRating"], "total_rating": row["totalRating"],
                    "average_stars": row["averageStars"]})
    if not out:
        raise ValueError(f"Refusing an empty recruiting groups snapshot for {year}")
    return out


def refresh(start, end, api_key, output=OUTPUT, fetch=fetch_year):
    rows = []
    for year in range(start, end + 1):
        rows.extend(normalize(fetch(year, api_key), year))
    payload = {"source": "collegefootballdata.com/recruiting/groups", "retrieved_at": datetime.now(timezone.utc).isoformat(),
               "class_years": [start, end], "historical_asof_verified": False, "level": "team aggregates only",
               "rows": rows}
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_suffix(".tmp")
    temporary.write_text(json.dumps(payload, indent=1) + "\n")
    temporary.replace(output)
    return {"rows": len(rows), "years": end - start + 1}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--start", type=int, required=True)
    p.add_argument("--end", type=int, required=True)
    a = p.parse_args(argv)
    if not 2000 <= a.start <= a.end <= datetime.now(timezone.utc).year:
        p.error("class years out of range")
    print(json.dumps(refresh(a.start, a.end, os.getenv("CFBD_API_KEY", ""))))


if __name__ == "__main__":
    main()
