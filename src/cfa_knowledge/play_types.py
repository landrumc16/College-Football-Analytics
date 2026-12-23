"""Special-teams play types (DR-3): team-season counts from the already-permitted private play snapshot.

Owner decision DR-3 (seventh pass) approved extracting and filing special-teams play types from the private CFBD play
snapshot that the V8 pipeline already holds under CollegeFootballData's terms. No API call is made. The output is
team-season *counts* only (attempts, makes, distance bands, punt yards, touchbacks, return touchdowns, blocks): no play
rows, no play text, no player names and no game-level detail leave the private snapshot.

Conventions verified on the snapshot (2016-2025): on kickoff, punt and field-goal plays CFBD's `offense` is the kicking
team; a field goal's `yardsGained` is the kick distance; gross punt yards and touchbacks appear only in the play text,
which is parsed privately for the number and never copied. Predicted points added is empty on these plays, so every
measure is a count or a rate.

Owner decision D4 (2026-12-23): the counts are regenerated from regular-season games only, so research fitting on them
never touches the reserved postseason sample (R-POST: bowls and the CFP), and 2026 is added.

  PYTHONPATH=src python -m cfa_knowledge.play_types --store <private snapshot>/v8-cfbd [--seasons 2016-2026]
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import re
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data/knowledge/acquired"
SCHEMA = "cfa-special-teams-plays/1"

FG_GOOD = {"Field Goal Good"}
FG_MISS = {"Field Goal Missed", "Missed Field Goal Return", "Missed Field Goal Return Touchdown"}
FG_BLOCK = {"Blocked Field Goal", "Blocked Field Goal Touchdown"}
PUNT = {"Punt", "Punt Return", "Punt Return Touchdown", "Blocked Punt", "Blocked Punt Touchdown"}
PUNT_BLOCK = {"Blocked Punt", "Blocked Punt Touchdown"}
PUNT_RETURN_TD = {"Punt Return Touchdown", "Blocked Punt Touchdown"}
KICKOFF = {"Kickoff", "Kickoff Return (Offense)", "Kickoff Return Touchdown"}
KICKOFF_RETURN_TD = {"Kickoff Return Touchdown"}
FG_BLOCK_TD = {"Blocked Field Goal Touchdown", "Missed Field Goal Return Touchdown"}
BANDS = (("under_30", 0, 29), ("30_39", 30, 39), ("40_49", 40, 49), ("50_plus", 50, 99))
# Both provider text formats: "punt for 44 yds" (2016-2024) and "punt 44 yards to the ..." (2025 onward).
_PUNT_YARDS = re.compile(r"\bpunt (?:for )?(-?\d+) ya?r?ds?\b", re.I)
# The provider often types a return touchdown as a plain "Punt" or "Kickoff" play; the text records it. A fumbled return
# is left out (who scored is ambiguous without the play detail).
_RETURN_TD = re.compile(r"\breturns?\b.*\b(touchdown|TD)\b", re.I)


def return_td(kind, text, typed):
    return kind in typed or (bool(_RETURN_TD.search(text)) and "fumble" not in text.lower())


def empty():
    return {"fg_att": 0, "fg_made": 0, "fg_blocked": 0, **{f"fg_att_{b}": 0 for b, _, _ in BANDS}, **{f"fg_made_{b}": 0 for b, _, _ in BANDS},
            "fg_distance_unknown": 0, "punts": 0, "punts_with_yards": 0, "punt_gross_yards": 0, "punts_blocked": 0,
            "punt_return_td_allowed": 0, "kickoffs": 0, "touchbacks": 0, "kickoff_return_td_allowed": 0,
            "punt_return_td": 0, "kickoff_return_td": 0, "blocks_made": 0, "fg_block_td_allowed": 0}


def band(distance):
    for name, lo, hi in BANDS:
        if lo <= distance <= hi:
            return name
    return None


def count_play(rows, play, teams):
    """Add one play to the kicking team's and the receiving team's counts (FBS teams only)."""
    kind, kick, recv = play.get("playType") or "", play.get("offense"), play.get("defense")
    text = play.get("playText") or ""
    k = rows[kick] if kick in teams else None
    r = rows[recv] if recv in teams else None
    if kind in FG_GOOD | FG_MISS | FG_BLOCK:
        if k is not None:
            k["fg_att"] += 1
            k["fg_made"] += kind in FG_GOOD
            k["fg_blocked"] += kind in FG_BLOCK
            k["fg_block_td_allowed"] += kind in FG_BLOCK_TD
            d = play.get("yardsGained")
            if kind in FG_BLOCK or not isinstance(d, (int, float)) or d < 18:
                ytg = play.get("yardsToGoal")
                d = ytg + 17 if isinstance(ytg, (int, float)) else None
            b = band(int(d)) if d is not None else None
            if b:
                k[f"fg_att_{b}"] += 1
                k[f"fg_made_{b}"] += kind in FG_GOOD
            else:
                k["fg_distance_unknown"] += 1
        if r is not None:
            r["blocks_made"] += kind in FG_BLOCK
    elif kind in PUNT:
        if k is not None:
            k["punts"] += 1
            k["punts_blocked"] += kind in PUNT_BLOCK
            k["punt_return_td_allowed"] += return_td(kind, text, PUNT_RETURN_TD)
            m = _PUNT_YARDS.search(text)
            if m and kind not in PUNT_BLOCK:
                k["punts_with_yards"] += 1
                k["punt_gross_yards"] += int(m.group(1))
        if r is not None:
            r["punt_return_td"] += return_td(kind, text, PUNT_RETURN_TD)
            r["blocks_made"] += kind in PUNT_BLOCK
    elif kind in KICKOFF:
        if k is not None:
            k["kickoffs"] += 1
            k["touchbacks"] += "touchback" in text.lower()
            k["kickoff_return_td_allowed"] += return_td(kind, text, KICKOFF_RETURN_TD)
        if r is not None:
            r["kickoff_return_td"] += return_td(kind, text, KICKOFF_RETURN_TD)


def derive(plays, teams):
    rows = defaultdict(empty)
    seen = set()
    for p in plays:
        pid = p.get("id")
        if pid in seen:  # a play listed twice (overlapping weekly pulls) is counted once
            continue
        seen.add(pid)
        count_play(rows, p, teams)
    for t in teams:
        rows[t]  # every FBS team appears, with zero counts if it had no special-teams plays
    return {t: dict(rows[t]) for t in sorted(teams)}


def _sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


SEASON_TYPES = ("regular",)   # D4: regular season only; postseason play files are never read
# Reserved validation sample R-2025-W6-14: 2025 weeks 6-14 are held out for reconstruction validation, so their plays
# are not counted either; the 2025 file says which weeks it covers.
RESERVED_WEEKS = {2025: range(6, 15)}
_WEEK = re.compile(r"-week(\d+)-")


def _included(path, season):
    m = _WEEK.search(path.name)
    return not (m and int(m.group(1)) in RESERVED_WEEKS.get(season, ()))


def extract(store: Path, seasons, out: Path = OUT, snapshot_commit: str | None = None):
    store = Path(store)
    inputs, written = {}, {}
    for season in seasons:
        team_file = store / f"teams-fbs-year{season}.json.gz"
        play_files = sorted(f for kind in SEASON_TYPES for f in store.glob(f"plays-seasonType{kind}-*year{season}.json.gz")
                            if _included(f, season))
        if not team_file.exists() or not play_files:
            written[str(season)] = {"status": "not in snapshot"}
            continue
        teams = {t.get("school") for t in json.loads(gzip.open(team_file).read()) if t.get("school")}
        plays = [p for f in play_files for p in json.loads(gzip.open(f).read())]
        data = derive(plays, teams)
        for f in [team_file, *play_files]:
            inputs[f.name] = _sha(f)
        doc = {"schema": SCHEMA, "kind": "special_teams_plays", "season": season,
               "scope": "team-season counts (FBS), regular-season games only (no bowl or CFP games)", "season_types": list(SEASON_TYPES),
               "weeks_included": sorted(int(_WEEK.search(f.name).group(1)) for f in play_files if _WEEK.search(f.name)),
               **({"reserved_weeks_excluded": [min(RESERVED_WEEKS[season]), max(RESERVED_WEEKS[season])],
                   "reserved_note": "Weeks 6-14 are the reserved validation sample R-2025-W6-14 and are not counted."}
                  if season in RESERVED_WEEKS else {}),
               "fields_note": "Counts only. fg_* by kick distance; punt_gross_yards over punts_with_yards; touchbacks over kickoffs; "
                              "*_allowed are returns against the kicking team; blocks_made counts blocked punts and field goals.",
               "data": data}
        path = out / f"special_teams_plays-{season}.json"
        path.write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n")
        written[str(season)] = {"status": "ok", "teams": len(data), "plays_read": len(plays), "file": path.name, "sha256": _sha(path)}
    receipt = {"schema": SCHEMA, "kind": "special_teams_plays_receipt", "approval": {
                   "decision": "DR-3", "approved_by": "owner", "approved_on": "2026-12-09",
                   "text": "Approve extraction and filing of special-teams play types from the existing permitted private play snapshot.",
                   "regeneration": {"decision": "D4", "approved_by": "owner", "approved_on": "2026-12-23",
                                    "text": "Regenerating special-teams research data from regular-season games only."}},
               "season_types": list(SEASON_TYPES),
               "source": "CollegeFootballData play snapshot held privately by the V8 pipeline (existing terms); no API call made",
               "snapshot_commit": snapshot_commit, "extracted_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
               "raw_retained": "Raw plays stay in the private snapshot repository; public outputs hold team-season counts only.",
               "inputs_sha256": inputs, "outputs": written, "person_level_records_filed": False}
    (out / "special_teams_plays-receipt.json").write_text(json.dumps(receipt, indent=1, sort_keys=True) + "\n")
    return receipt


NON_SCRIMMAGE = ("Kickoff", "Punt", "Field Goal", "Extra Point", "Timeout", "End Period", "End of Half", "End of Game", "Penalty",
                 "Two Point", "Uncategorized", "Defensive 2pt", "Blocked")


def plays_per_game(store: Path, seasons, out: Path = OUT):
    """Mean plays per FBS-vs-FBS regular-season game by season: all play rows and scrimmage plays (aggregates only)."""
    store, rows = Path(store), {}
    for season in seasons:
        team_file = store / f"teams-fbs-year{season}.json.gz"
        files = sorted(store.glob(f"plays-seasonTyperegular-week*-year{season}.json.gz"))
        if not team_file.exists() or not files:
            continue
        teams = {t.get("school") for t in json.loads(gzip.open(team_file).read()) if t.get("school")}
        total, scrimmage, pair, seen = defaultdict(int), defaultdict(int), {}, set()
        for f in files:
            for p in json.loads(gzip.open(f).read()):
                if p.get("id") in seen:
                    continue
                seen.add(p.get("id"))
                g = p.get("gameId")
                pair[g] = (p.get("offense"), p.get("defense"))
                total[g] += 1
                kind = p.get("playType") or ""
                scrimmage[g] += bool(kind) and not any(kind.startswith(x) or x in kind for x in NON_SCRIMMAGE)
        games = [g for g, (o, d) in pair.items() if o in teams and d in teams]
        sc = [scrimmage[g] for g in games]
        mean = sum(sc) / len(sc)
        rows[str(season)] = {"games": len(games), "all_rows_mean": round(sum(total[g] for g in games) / len(games), 2),
                             "scrimmage_mean": round(mean, 2),
                             "scrimmage_sd": round((sum((x - mean) ** 2 for x in sc) / (len(sc) - 1)) ** 0.5, 2)}
    doc = {"schema": "cfa-plays-per-game/1", "scope": "FBS-vs-FBS regular-season games; season means only",
           "definition": "all_rows counts every play row; scrimmage excludes kicks, tries, penalties, timeouts and period markers",
           "data": rows}
    (out / "plays_per_game.json").write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n")
    return doc


def home_field(store: Path, seasons, out: Path = OUT):
    """Home results in completed, non-neutral FBS-vs-FBS regular-season games by season (aggregates only)."""
    store, rows = Path(store), {}
    for season in seasons:
        f = store / f"games-seasonTyperegular-year{season}.json.gz"
        if not f.exists():
            continue
        games = [g for g in json.loads(gzip.open(f).read()) if g.get("completed") and not g.get("neutralSite")
                 and g.get("homeClassification") == "fbs" and g.get("awayClassification") == "fbs"
                 and g.get("homePoints") is not None and g.get("awayPoints") is not None]
        margins = [g["homePoints"] - g["awayPoints"] for g in games]
        n, mean = len(margins), sum(margins) / len(margins)
        rows[str(season)] = {"games": n, "home_win_share": round(sum(m > 0 for m in margins) / n, 4), "home_margin_mean": round(mean, 3),
                             "home_margin_sd": round((sum((m - mean) ** 2 for m in margins) / (n - 1)) ** 0.5, 3)}
    doc = {"schema": "cfa-home-field/1", "scope": "completed non-neutral FBS-vs-FBS regular-season games; season aggregates only",
           "data": rows}
    (out / "home_field.json").write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n")
    return doc


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--store", required=True, type=Path)
    ap.add_argument("--seasons", default="2016-2026")
    ap.add_argument("--snapshot-commit")
    ap.add_argument("--special-teams-only", action="store_true", help="regenerate only the special-teams counts (D4)")
    a = ap.parse_args(argv)
    lo, hi = (int(x) for x in a.seasons.split("-"))
    r = extract(a.store, range(lo, hi + 1), snapshot_commit=a.snapshot_commit)
    if not a.special_teams_only:
        plays_per_game(a.store, range(lo, hi + 1))
        home_field(a.store, range(lo, hi + 1))
    print(json.dumps({k: r[k] for k in ("outputs", "snapshot_commit")}, indent=1))


if __name__ == "__main__":
    main()
