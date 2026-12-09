"""Owner-approved bounded team-level acquisition (sixth pass, approved 2026-12-09).

  python -m cfa_knowledge.team_acquisition plan                     # list the approved calls (no network)
  CFBD_API_KEY=... python -m cfa_knowledge.team_acquisition acquire --out data/knowledge/acquired [--store <private dir>]

Scope (data/knowledge/acquisition-request.json is the approval record):
- 2014-2015 historical backfill: games, FBS membership, season records, weekly polls, team season statistics.
- Team-level returning production 2014-2025.
- Team-level special-teams statistics 2014-2025 (season statistics and advanced field-position measures).
- Transfer-portal counts per team 2021-2026 (counts only; no player identities leave the private store).

Rules: CollegeFootballData API under the existing key (the one source the inventory classifies as permitted by its
terms); every call goes through the shared quota ledger (cfb_analytics.quota_client) at the supplemental level, so
production publication keeps its protected reserve; the run refuses to start below MIN_REMAINING calls. Raw responses
go only to a private store outside this repository (the repository is public); the repository receives derived
team-level files plus a receipt with each raw response's SHA-256, row count and retrieval time.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
API = "https://api.collegefootballdata.com"
REQUEST = ROOT / "data/knowledge/acquisition-request.json"
MIN_REMAINING = 300          # leave production ample headroom in the monthly free quota
BACKFILL = (2014, 2015)
TEAM_SEASONS = range(2014, 2026)
PORTAL = range(2021, 2027)
SPECIAL_TEAMS_STATS = ("kickReturns", "kickReturnYards", "kickReturnTDs", "puntReturns", "puntReturnYards", "puntReturnTDs")


def plan():
    """Every approved call as (kind, season, path). One call each; about 54 in total."""
    calls = []
    for y in BACKFILL:
        calls += [("games", y, f"/games?year={y}&seasonType=regular"), ("games_post", y, f"/games?year={y}&seasonType=postseason"),
                  ("fbs_teams", y, f"/teams/fbs?year={y}"), ("records", y, f"/records?year={y}"),
                  ("rankings", y, f"/rankings?year={y}&seasonType=regular"), ("rankings_post", y, f"/rankings?year={y}&seasonType=postseason")]
    for y in TEAM_SEASONS:
        calls += [("season_stats", y, f"/stats/season?year={y}"), ("advanced_stats", y, f"/stats/season/advanced?year={y}"),
                  ("returning", y, f"/player/returning?year={y}")]
    calls += [("portal", y, f"/player/portal?year={y}") for y in PORTAL]
    return calls


def _g(row, *names):
    for n in names:
        if n in row and row[n] is not None:
            return row[n]
    return None


# ---------------------------------------------------------------------------------------------------- derivations
def derive_games(rows, season_type):
    out = []
    for r in rows or []:
        out.append({"provider_game_id": _g(r, "id"), "season": _g(r, "season"), "week": _g(r, "week"), "season_type": season_type,
                    "start_date": _g(r, "startDate", "start_date"), "neutral_site": bool(_g(r, "neutralSite", "neutral_site")),
                    "conference_game": bool(_g(r, "conferenceGame", "conference_game")),
                    "home": _g(r, "homeTeam", "home_team"), "away": _g(r, "awayTeam", "away_team"),
                    "home_conference": _g(r, "homeConference", "home_conference"), "away_conference": _g(r, "awayConference", "away_conference"),
                    "home_division": _g(r, "homeClassification", "home_division"), "away_division": _g(r, "awayClassification", "away_division"),
                    "home_score": _g(r, "homePoints", "home_points"), "away_score": _g(r, "awayPoints", "away_points"),
                    "completed": bool(_g(r, "completed"))})
    return sorted(out, key=lambda g: (str(g["start_date"]), str(g["provider_game_id"])))


def derive_fbs(rows):
    return sorted(({"team": _g(r, "school"), "conference": _g(r, "conference")} for r in rows or [] if _g(r, "school")),
                  key=lambda t: t["team"])


def derive_records(rows):
    out = []
    for r in rows or []:
        total = r.get("total") or {}
        conf = r.get("conferenceGames") or r.get("conference_games") or {}
        out.append({"team": _g(r, "team"), "conference": _g(r, "conference"), "division": _g(r, "classification", "division"),
                    "wins": total.get("wins"), "losses": total.get("losses"), "ties": total.get("ties"),
                    "conference_wins": conf.get("wins"), "conference_losses": conf.get("losses")})
    return sorted((o for o in out if o["team"]), key=lambda t: t["team"])


def derive_rankings(rows):
    out = []
    for r in rows or []:
        for poll in r.get("polls") or []:
            ranks = [{"rank": _g(x, "rank"), "team": _g(x, "school", "team")} for x in poll.get("ranks") or []]
            out.append({"season": _g(r, "season"), "season_type": _g(r, "seasonType", "season_type"), "week": _g(r, "week"),
                        "poll": poll.get("poll"), "ranks": sorted(ranks, key=lambda x: (x["rank"] or 999, str(x["team"])))})
    return sorted(out, key=lambda p: (str(p["season_type"]), p["week"] or 0, str(p["poll"])))


def derive_season_stats(rows):
    teams = defaultdict(dict)
    for r in rows or []:
        team, name = _g(r, "team"), _g(r, "statName", "stat_name")
        if team and name:
            teams[team][name] = _g(r, "statValue", "stat_value")
    return {t: dict(sorted(v.items())) for t, v in sorted(teams.items())}


def derive_advanced(rows):
    keep = ("plays", "ppa", "successRate", "explosiveness", "fieldPosition", "havoc", "pointsPerOpportunity")
    out = {}
    for r in rows or []:
        team = _g(r, "team")
        if team:
            out[team] = {side: {k: (r.get(side) or {}).get(k) for k in keep} for side in ("offense", "defense")}
    return dict(sorted(out.items()))


def derive_returning(rows):
    out = {}
    for r in rows or []:
        team = _g(r, "team")
        if team:
            out[team] = {k: v for k, v in sorted(r.items()) if k not in ("team", "season") and not isinstance(v, (dict, list))}
    return dict(sorted(out.items()))


def derive_portal(rows):
    """Counts only. Player names, positions and ratings stay in the private store."""
    out = defaultdict(lambda: {"transfers_in": 0, "transfers_out": 0})
    for r in rows or []:
        origin, dest = _g(r, "origin"), _g(r, "destination")
        if origin:
            out[origin]["transfers_out"] += 1
        if dest:
            out[dest]["transfers_in"] += 1
    return {t: dict(v, net=v["transfers_in"] - v["transfers_out"]) for t, v in sorted(out.items())}


def special_teams(stats, advanced):
    """Team-level special-teams view: return totals and per-return averages, plus advanced field position."""
    out = {}
    for team in sorted(set(stats) | set(advanced)):
        s = stats.get(team, {})
        row = {k: s.get(k) for k in SPECIAL_TEAMS_STATS}
        for kind in ("kickReturn", "puntReturn"):
            n, yds = s.get(f"{kind}s"), s.get(f"{kind}Yards")
            row[f"{kind}_average"] = round(yds / n, 2) if isinstance(n, (int, float)) and n and isinstance(yds, (int, float)) else None
        fp = (advanced.get(team) or {})
        row["offense_average_start"] = ((fp.get("offense") or {}).get("fieldPosition") or {}).get("averageStart")
        row["defense_average_start"] = ((fp.get("defense") or {}).get("fieldPosition") or {}).get("averageStart")
        out[team] = row
    return out


DERIVE = {"games": lambda rows: derive_games(rows, "regular"), "games_post": lambda rows: derive_games(rows, "postseason"),
          "fbs_teams": derive_fbs, "records": derive_records, "rankings": derive_rankings, "rankings_post": derive_rankings,
          "season_stats": derive_season_stats, "advanced_stats": derive_advanced, "returning": derive_returning, "portal": derive_portal}


# ---------------------------------------------------------------------------------------------------- acquisition
def acquire(fetch, out_dir, store=None, now=None):
    """Fetch every approved call. Raw responses go to `store` (must be outside this repository) or are discarded after
    hashing; derived files and the receipt go to `out_dir`. A failed call is recorded and the run continues."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    if store:
        store = Path(store).resolve()
        if store == ROOT or ROOT in store.parents:
            raise ValueError("raw responses must be stored outside the repository (private snapshot store)")
        store.mkdir(parents=True, exist_ok=True)
    receipt = {"schema": "cfa-team-acquisition/1", "approval": json.loads(REQUEST.read_text()) if REQUEST.exists() else None,
               "source": "CollegeFootballData API (api.collegefootballdata.com)", "started_at": (now or datetime.now(timezone.utc)).isoformat(timespec="seconds"),
               "raw_retained": "private snapshot store" if store else "not retained (hash only)", "calls": []}
    derived = defaultdict(dict)
    for kind, season, path in plan():
        entry = {"kind": kind, "season": season, "endpoint": path.split("?")[0], "query": path.split("?")[1]}
        try:
            rows = fetch(path)
        except Exception as error:  # noqa: BLE001 - record and continue; a failed call is never estimated
            entry.update(status="failed", error=f"{type(error).__name__}: {str(error)[:160]}")
            receipt["calls"].append(entry)
            continue
        raw = json.dumps(rows, sort_keys=True).encode()
        entry.update(status="ok", rows=len(rows) if isinstance(rows, list) else None, raw_sha256=hashlib.sha256(raw).hexdigest(),
                     retrieved_at=datetime.now(timezone.utc).isoformat(timespec="seconds"))
        if store:
            (store / f"{kind}-{season}.json.gz").write_bytes(gzip.compress(raw, mtime=0))
        derived[kind][season] = DERIVE[kind](rows)
        receipt["calls"].append(entry)
    files = []
    for kind, seasons in derived.items():
        for season, data in seasons.items():
            name = f"{kind}-{season}.json"
            (out_dir / name).write_text(json.dumps({"kind": kind, "season": season, "scope": "team-level derived", "data": data},
                                                   indent=1, sort_keys=True) + "\n")
            files.append(name)
    for season in TEAM_SEASONS:
        if season in derived.get("season_stats", {}) or season in derived.get("advanced_stats", {}):
            data = special_teams(derived["season_stats"].get(season, {}), derived["advanced_stats"].get(season, {}))
            name = f"special_teams-{season}.json"
            (out_dir / name).write_text(json.dumps({"kind": "special_teams", "season": season, "scope": "team-level derived", "data": data},
                                                   indent=1, sort_keys=True) + "\n")
            files.append(name)
    receipt["files"] = sorted(files)
    receipt["ok_calls"] = sum(c["status"] == "ok" for c in receipt["calls"])
    receipt["failed_calls"] = sum(c["status"] == "failed" for c in receipt["calls"])
    (out_dir / "receipt.json").write_text(json.dumps(receipt, indent=1, sort_keys=True) + "\n")
    return receipt


def main(argv=None):
    ap = argparse.ArgumentParser(prog="cfa_knowledge.team_acquisition")
    ap.add_argument("command", choices=["plan", "acquire"])
    ap.add_argument("--out", default="data/knowledge/acquired")
    ap.add_argument("--store")
    a = ap.parse_args(argv)
    if a.command == "plan":
        print(json.dumps({"calls": len(plan()), "plan": plan()}, indent=1))
        return 0
    key = os.environ.get("CFBD_API_KEY")
    if not key:
        print("CFBD_API_KEY is not configured; nothing acquired")
        return 1
    from urllib.request import Request
    from cfb_analytics import quota_client
    headers = {"Authorization": f"Bearer {key}", "Accept": "application/json"}
    info = quota_client.read_info(headers)
    remaining = info.get("remainingCalls")
    print(json.dumps({"remaining_before": remaining, "reset_at": info.get("resetAt"), "planned_calls": len(plan())}))
    if not isinstance(remaining, int) or remaining < MIN_REMAINING + len(plan()):
        print(f"withheld: remaining quota {remaining} is below the reserve {MIN_REMAINING} plus {len(plan())} planned calls")
        return 1

    def fetch(path):
        with quota_client.urlopen(Request(API + path, headers=headers), timeout=90) as resp:
            return json.loads(resp.read())
    receipt = acquire(fetch, a.out, a.store)
    print(json.dumps({k: receipt[k] for k in ("ok_calls", "failed_calls")}))
    return 0 if receipt["ok_calls"] else 1


if __name__ == "__main__":
    sys.exit(main())
