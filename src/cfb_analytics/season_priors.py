"""Season roster and preseason priors for any season, with the unchanged 2026 formula (owner decision D1).

The 2026 priors were produced by the workbook formula (CFB Ranks 09.09.2026, Model Settings B17:B22):
    prior = 0.9847 + 0.4569 * last_rating + 4.0926 * talent_z + 1.5987 * returning_z - 2.9411 * new_head_coach
with two workbook rules for teams with no FBS season the year before: last_rating = -12 and, where the team has no
returning-production value, returning_z = 0 and new_head_coach = 0. It reproduces every production 2026 prior in
tests/fixtures (checked to 1e-6 in tests/test_season_priors.py). Nothing here changes the formula or the settings.

`build(inputs)` turns dated, sourced inputs (data/prior-inputs-<season>.json) into the season roster
(data/season-<season>-teams.json: team, conference, prior) that report.py reads in place of the frozen 2026 baseline.
It writes a roster only when every input is present for every FBS team of the season. Unknown stays unknown:
a missing value is never filled, and an incomplete roster is reported, not published.
Inputs, each with source and retrieved_at:
- universe: the season's FBS teams and conferences;
- last_ratings: the previous season's end-of-season engine ratings (the published report; computed, not acquired);
- talent: the 247 talent composite per team (z-scored here across the season's FBS teams);
- returning: returning production (returning PPA) per team (z-scored the same way);
- head_coaches: whether each team's head coach changed since last season (true/false).
The z-score convention (population standard deviation over the season's FBS teams) and the exact returning-production
field must be confirmed against the 2026 workbook z-values before a roster is used (`definitions_verified`).
"""
from __future__ import annotations

import argparse
import json
import statistics
from datetime import datetime, timezone
from pathlib import Path

from .v34_workbook_prior import (DEFAULT_LAST_RATING, INTERCEPT, LAST_RATING_WEIGHT, NEW_HEAD_COACH_WEIGHT,
                                 RETURNING_Z_WEIGHT, TALENT_Z_WEIGHT)

ROOT = Path(__file__).resolve().parents[2]
BASELINE_SEASON = 2026
INPUTS = ("universe", "last_ratings", "talent", "returning", "head_coaches")


def prior(last_rating, talent_z, returning_z, new_head_coach):
    return (INTERCEPT + LAST_RATING_WEIGHT * last_rating + TALENT_Z_WEIGHT * talent_z
            + RETURNING_Z_WEIGHT * returning_z + NEW_HEAD_COACH_WEIGHT * int(new_head_coach))


def zscores(values: dict) -> dict:
    mean, sd = statistics.fmean(values.values()), statistics.pstdev(values.values())
    if not sd:
        raise ValueError("cannot standardize identical values")
    return {k: (v - mean) / sd for k, v in values.items()}


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and v == v


def build(inputs: dict) -> dict:
    """Roster with priors, or a not-ready result listing exactly what is missing."""
    season = inputs.get("season")
    missing, problems = [], []
    for name in INPUTS:
        block = inputs.get(name)
        if not block or not block.get("source") or not block.get("retrieved_at") or not block.get("teams"):
            missing.append(f"{name}: not yet available")
    if missing:
        return {"season": season, "ready": False, "missing": missing}
    universe = inputs["universe"]["teams"]                       # [{team, conference}]
    names = [t["team"] for t in universe]
    last = inputs["last_ratings"]["teams"]
    talent = {n: inputs["talent"]["teams"].get(n) for n in names}
    returning = inputs["returning"]["teams"]
    coaches = inputs["head_coaches"]["teams"]
    for n in names:
        new_to_fbs = n not in last
        if not _num(talent[n]):
            missing.append(f"{n}: talent")
        if not new_to_fbs and not _num(returning.get(n)):
            missing.append(f"{n}: returning production")
        if not new_to_fbs and not isinstance(coaches.get(n), bool):
            missing.append(f"{n}: head coach change")
    if not inputs.get("definitions_verified"):
        problems.append("z-score convention and returning-production field not yet confirmed against the 2026 workbook")
    if missing or problems:
        return {"season": season, "ready": False, "missing": missing, "problems": problems}
    tz = zscores(talent)
    with_returning = {n: returning[n] for n in names if _num(returning.get(n))}
    rz = zscores(with_returning)
    teams = []
    for t in universe:
        n = t["team"]
        new_to_fbs = n not in last
        teams.append({"name": n, "conference": t["conference"],
                      "prior": prior(DEFAULT_LAST_RATING if new_to_fbs else last[n], tz[n], rz.get(n, 0.0),
                                     False if new_to_fbs else coaches[n]),
                      "new_to_fbs": new_to_fbs})
    provenance = {k: {"source": inputs[k]["source"], "retrieved_at": inputs[k]["retrieved_at"]} for k in INPUTS}
    return {"season": season, "ready": True, "teams": teams, "provenance": provenance,
            "built_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}


def last_ratings_from_report(report: dict) -> dict:
    """The previous season's end-of-season engine ratings, from its published report."""
    return {"source": f"data/season-{report['season']}-report.json", "retrieved_at": report.get("generated_at"),
            "teams": {r["team"]: r["rating"] for r in report["rankings"]}}


def roster_path(season, root=ROOT) -> Path:
    return Path(root) / "data" / f"season-{season}-teams.json"


def load_roster(season, root=ROOT) -> list[dict]:
    """The season's teams with priors. 2026 is the frozen baseline; later seasons need a ready built roster."""
    if season == BASELINE_SEASON:
        from .parity import load_baseline
        return load_baseline()[0]
    path = roster_path(season, root)
    if not path.exists():
        raise FileNotFoundError(f"No {season} roster: its preseason inputs are not all available yet ({path.name})")
    built = json.loads(path.read_text())
    if not built.get("ready") or built.get("season") != season:
        raise ValueError(f"The {season} roster is not ready: {built.get('missing') or built.get('problems')}")
    return built["teams"]


def main(argv=None):
    p = argparse.ArgumentParser(description="Build a season roster with priors from dated inputs")
    p.add_argument("--season", type=int, required=True)
    p.add_argument("--inputs", type=Path)
    a = p.parse_args(argv)
    path = a.inputs or ROOT / "data" / f"prior-inputs-{a.season}.json"
    inputs = json.loads(path.read_text()) if path.exists() else {"season": a.season}
    previous = ROOT / "data" / f"season-{a.season - 1}-report.json"
    if not inputs.get("last_ratings") and previous.exists():
        inputs["last_ratings"] = last_ratings_from_report(json.loads(previous.read_text()))
    result = build(inputs)
    if result["ready"]:
        roster_path(a.season).write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({k: result[k] for k in ("season", "ready")} | {"missing": len(result.get("missing", [])),
                                                                   "problems": result.get("problems", [])}))
    for m in result.get("missing", [])[:20]:
        print(f"  missing {m}")


if __name__ == "__main__":
    main()
