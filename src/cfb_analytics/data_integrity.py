"""Automated integrity checks of the historical game records (owner direction, 2026-12-30).

Neither source is assumed universally correct. Each finding is classified:
- ``source_inconsistency``: a record contradicts itself or its counterpart (CFBD drive points above the final score,
  implausible possession totals, a game without play-by-play or drives, the two teams' rows disagreeing on the score);
- ``definition``: a documented difference in how a statistic is defined, not an error (docs/BOX-SCORE-SOURCES.md);
- ``conflict``: two sources disagree about the same fact (an independently verified official final against CFBD).
Each check also states whether the field is a ratings input. The ratings read final scores only, so only score findings
can affect prediction accuracy; the others affect the research metrics derived from plays and drives.

  python -m cfb_analytics.data_integrity [--seasons 2016-2026] [--cache PRIVATE_STORE] [--output research/retrospective/data-integrity.json]
"""
from __future__ import annotations

import argparse
import gzip
import json
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

GAMES = Path("research/v8/team-games")
RESULTS = Path("web/public/fast-results.json")
MIN_POSSESSION_SECONDS = 45 * 60            # both offenses' drive time in a regulation game (60 min less stoppages)

CHECKS = {
    "score_pair_mismatch": ("source_inconsistency", True,
                            "the two teams' rows of one game disagree on the score"),
    "drive_points_exceed_score": ("source_inconsistency", False,
                                  "CFBD drive score deltas add up to more points than the team's final score"),
    "possession_implausible": ("source_inconsistency", False,
                               "both offenses' drive time totals under 45 minutes: drive timing data incomplete"),
    "no_play_by_play": ("source_inconsistency", False, "no play-by-play for the game"),
    "no_drives": ("source_inconsistency", False, "no drive data for the game"),
    "epa_missing": ("source_inconsistency", False, "plays without CFBD expected-points values"),
    "play_by_play_gap": ("source_inconsistency", False,
                         "CFBD's raw play-by-play has at least 5 fewer scrimmage plays than its own drive records "
                         "(checked from the private store, garbage time included)"),
    "independent_final_conflict": ("conflict", True,
                                   "CFBD's final score differs from an independently verified official final"),
}
DEFINITIONS = {
    "rushing_attempts": "Official box scores count sacks as rushes (NCAA rule); the derived 'rush' count excludes them.",
    "sacks": "Official box scores list sacks made by a team's defense; the derived 'sacks' are sacks taken by its offense.",
    "plays": "The derived 'plays' count excludes garbage time (GARBAGE margins in v8_sources) and plays without a down "
             "(penalties, two-point tries); CFBD drive play counts and official totals include them.",
    "red_zone": "Official 'scores - chances' counts touchdowns and field goals; the derived count reports touchdowns.",
}


def season_rows(season: int, root: Path = GAMES) -> list:
    path = root / f"{season}.json.gz"
    return json.loads(gzip.decompress(path.read_bytes()))["rows"] if path.exists() else []


def check_rows(rows: list) -> list:
    findings = []
    by = {(r["game_id"], r["team"]): r for r in rows}
    for r in rows:
        o = r.get("off") or {}
        ref = {"season": r.get("season"), "game_id": r["game_id"], "team": r["team"], "opponent": r.get("opp"),
               "season_type": r.get("season_type"), "week": r.get("week")}
        opp = by.get((r["game_id"], r.get("opp")))
        if opp is not None and (opp.get("pa"), opp.get("pf")) != (r.get("pf"), r.get("pa")):
            findings.append(dict(ref, check="score_pair_mismatch", detail={"row": [r.get("pf"), r.get("pa")],
                                                                            "opponent_row": [opp.get("pa"), opp.get("pf")]}))
        if not r.get("has_plays"):
            findings.append(dict(ref, check="no_play_by_play"))
        if not r.get("has_drives"):
            findings.append(dict(ref, check="no_drives"))
        if r.get("has_drives") and isinstance(o.get("drive_pts"), int) and isinstance(r.get("pf"), int) and o["drive_pts"] > r["pf"]:
            findings.append(dict(ref, check="drive_points_exceed_score", detail={"final": r["pf"], "drive_points": o["drive_pts"]}))
        if (r.get("has_plays") and isinstance(o.get("plays"), int) and isinstance(o.get("ppa_n"), int)
                and o["ppa_n"] < o["plays"]):
            findings.append(dict(ref, check="epa_missing", detail={"plays": o["plays"], "with_epa": o["ppa_n"]}))
        # Once per game (the alphabetically first team), so a game is not counted twice.
        if (opp is not None and r["team"] < r.get("opp", "") and r.get("has_drives") and opp.get("has_drives")
                and isinstance(o.get("drive_secs"), int) and isinstance((opp.get("off") or {}).get("drive_secs"), int)):
            total = o["drive_secs"] + opp["off"]["drive_secs"]
            if total < MIN_POSSESSION_SECONDS:
                findings.append(dict(ref, check="possession_implausible", detail={"both_offenses_seconds": total}))
    return findings


PLAY_GAP = 5


def check_raw(season: int, cache: Path) -> list:
    """Raw CFBD rows (private store): scrimmage plays per team-game against the plays CFBD's drives record.

    Every scrimmage play of a down is counted, garbage time included, so the derived-count definitions do not apply.
    Drive play counts include plays nullified by penalty, so only a gap of PLAY_GAP or more is reported."""
    from .v8_sources import FUMBLE, PASS, RUSH, pick
    load = lambda f: json.loads(gzip.decompress(f.read_bytes()))
    plays, drives = Counter(), Counter()
    for f in sorted(cache.glob(f"plays-*year{season}*.json.gz")):
        for p in load(f):
            if pick(p, "playType", "play_type", default="") in RUSH | PASS | FUMBLE and pick(p, "down") in (1, 2, 3, 4):
                plays[(str(pick(p, "gameId", "game_id")), pick(p, "offense"))] += 1
    for f in sorted(cache.glob(f"drives-*year{season}*.json.gz")):
        for d in load(f):
            drives[(str(pick(d, "gameId", "game_id")), pick(d, "offense"))] += pick(d, "plays", default=0) or 0
    out = []
    for key, recorded in drives.items():
        if key in plays and recorded - plays[key] >= PLAY_GAP:
            out.append({"season": season, "game_id": key[0], "team": key[1], "check": "play_by_play_gap",
                        "detail": {"drive_plays": recorded, "play_by_play_scrimmage_plays": plays[key]}})
    return out


def check_conflicts(results: dict) -> list:
    """Official-versus-CFBD final-score conflicts recorded in the published results (rapid_results.review)."""
    out = []
    for e in results.get("events", []):
        cfbd = [x for x in e.get("competing_evidence") or [] if x.get("source") == "cfbd"]
        independent = e.get("independent_verification")
        if not cfbd or not independent:
            continue
        out.append({"game_id": e["game_id"], "team": e.get("home"), "opponent": e.get("away"), "check": "independent_final_conflict",
                    "detail": {"independent": [independent.get("home_score"), independent.get("away_score")],
                               "cfbd": [cfbd[-1]["home_score"], cfbd[-1]["away_score"]],
                               "status": (e.get("reconciliation") or {}).get("status")}})
    return out


def report(seasons, root: Path = GAMES, results: dict | None = None, cache: Path | None = None) -> dict:
    findings, rows_by_season = [], {}
    for season in seasons:
        rows = season_rows(season, root)
        rows_by_season[season] = len(rows)
        findings += check_rows(rows)
        if cache is not None:
            findings += check_raw(season, cache)
    findings += check_conflicts(results or {})
    counts = defaultdict(Counter)
    for f in findings:
        counts[f["check"]][str(f.get("season", "current"))] += 1
    summary = {}
    for name, (kind, ratings_input, meaning) in CHECKS.items():
        by_season = dict(sorted(counts[name].items()))
        summary[name] = {"classification": kind, "ratings_input": ratings_input, "meaning": meaning,
                         "findings": sum(by_season.values()), "by_season": by_season}
    affects = [n for n, s in summary.items() if s["ratings_input"] and s["findings"]]
    return {"generated_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
            "scope": {"seasons": list(seasons), "team_game_rows": rows_by_season, "raw_play_by_play_checked": cache is not None,
                      "source": "research/v8/team-games (counts derived from CFBD /plays and /drives) and the published results"},
            "summary": summary, "definitions": DEFINITIONS,
            "prediction_effect": ("No finding affects a ratings input." if not affects else
                                  f"Ratings-input findings to review: {', '.join(affects)}."),
            "findings": findings}


# What each check can distort, and the correction priority that follows (owner direction, 2026-12-31): ratings inputs
# first, then findings that change research conclusions across many games, then narrow ones. A finding is a recorded
# discrepancy to investigate, not a judgement that the source record is wrong.
EFFECTS = {
    "score_pair_mismatch": (1, "ratings inputs and every score-based study", ["results"]),
    "independent_final_conflict": (1, "ratings inputs while the dispute is open", ["results"]),
    "no_play_by_play": (2, "every play-level study of the game is missing it", ["plays", "epa", "success_rate", "tempo"]),
    "no_drives": (2, "every drive-level study of the game is missing it", ["points_per_drive", "red_zone", "possession", "tempo"]),
    "play_by_play_gap": (2, "play-level counts and rates are understated", ["plays", "epa", "success_rate", "tempo"]),
    "drive_points_exceed_score": (3, "points per drive and red-zone scoring are overstated", ["points_per_drive", "red_zone"]),
    "possession_implausible": (3, "possession and tempo figures are understated", ["possession", "tempo"]),
    "epa_missing": (4, "EPA and success-rate averages rest on fewer plays", ["epa", "success_rate"]),
}


def limitations(metric: str, doc: dict) -> dict:
    """Known-affected games for one research metric, so a study can exclude or flag them and say so."""
    checks = [c for c, (_, _, metrics) in EFFECTS.items() if metric in metrics]
    games = sorted({(f.get("season"), str(f["game_id"]), f.get("team")) for f in doc.get("findings", []) if f["check"] in checks},
                   key=lambda g: (g[0] or 0, g[1], g[2] or ""))
    return {"metric": metric, "checks": checks, "team_games": [{"season": s, "game_id": g, "team": t} for s, g, t in games],
            "note": "Recorded discrepancies, not proven errors: exclude or flag these team-games and state the limitation."}


LIBRARY_ID = "LAF-integrity-{}"


def register(doc: dict, ledger_path: Path) -> dict:
    """File the findings in the Master Knowledge Library's findings ledger, one finding per check, updated in place.

    Each enters the permanent lifecycle classified (Detect -> Investigate -> Classify) and waits there for a correction
    that is supported by evidence; definition differences are recorded as conditions and closed. History is kept."""
    from cfa_knowledge.library import STAGES
    ledger = json.loads(ledger_path.read_text())
    by_id = {f["id"]: f for f in ledger["findings"]}
    at = doc["generated_at"]
    for check, entry in doc["summary"].items():
        if not entry["findings"] or check not in EFFECTS:
            continue
        priority, effect, metrics = EFFECTS[check]
        records = sorted({f"cfa:game:{f.get('season', 'current')}:{f['game_id']}" for f in doc["findings"] if f["check"] == check})
        fid = LIBRARY_ID.format(check)
        found = by_id.get(fid)
        if found is None:
            found = {"id": fid, "category": "source", "check": check, "detection_method": "data_integrity",
                     "detected_at": at, "deterministic": True, "responsible_function": "Research Librarian",
                     "correction_history": [], "verification": None, "prevention": None, "status": "classify",
                     "history": [{"stage": "detect", "at": at, "by": "Independent Library Auditor"},
                                 {"stage": "investigate", "at": at, "by": "Research Librarian",
                                  "note": "automated check of the CFBD-derived historical game records; neither source is assumed correct"},
                                 {"stage": "classify", "at": at, "by": "Research Librarian"}]}
            ledger["findings"].append(found)
            by_id[fid] = found
        found.update(severity="high" if entry["ratings_input"] else "medium", affected_records=records,
                     affected_count=len(records), summary=f"{entry['findings']} team-game findings: {entry['meaning']}",
                     root_cause=f"{entry['classification']}: {entry['meaning']}", correction_priority=priority,
                     research_effect=effect, affected_metrics=metrics, last_detected_at=at,
                     evidence={"report": "research/retrospective/data-integrity.json", "by_season": entry["by_season"]},
                     proposed_correction=("compare with an independent official record (box score) before any correction; "
                                          "until then studies exclude or flag the affected games (data_integrity.limitations)"))
    for name, text in doc.get("definitions", {}).items():
        fid = LIBRARY_ID.format("definition-" + name)
        if fid in by_id:
            continue
        ledger["findings"].append({
            "id": fid, "category": "knowledge", "check": "definition_difference", "detection_method": "data_integrity",
            "detected_at": at, "deterministic": True, "responsible_function": "Research Librarian", "severity": "info",
            "summary": f"Definition difference ({name}): {text}", "affected_records": [], "affected_count": 0,
            "root_cause": "definition difference, not an error", "proposed_correction": None, "correction_history": [],
            "verification": None, "prevention": None, "evidence": {"report": "docs/BOX-SCORE-SOURCES.md"}, "status": "close",
            "history": [{"stage": "detect", "at": at, "by": "Independent Library Auditor"},
                        {"stage": "close", "at": at, "by": "Chief Librarian", "note": "recorded condition, no correction required"}]})
    ledger["summary"] = {"by_status": {stage: sum(f["status"] == stage for f in ledger["findings"]) for stage in STAGES},
                         "findings": len(ledger["findings"])}
    ledger_path.write_text(json.dumps(ledger, indent=1, sort_keys=True) + "\n")
    return ledger


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seasons", default="2016-2026")
    parser.add_argument("--games", type=Path, default=GAMES)
    parser.add_argument("--results", type=Path, default=RESULTS)
    parser.add_argument("--cache", type=Path, help="private CFBD store (raw plays and drives), when available")
    parser.add_argument("--output", type=Path, default=Path("research/retrospective/data-integrity.json"))
    parser.add_argument("--library", type=Path, help="Master Knowledge Library findings ledger to register the findings in")
    args = parser.parse_args(argv)
    first, last = (int(x) for x in args.seasons.split("-"))
    results = json.loads(args.results.read_text()) if args.results.exists() else {}
    cache = args.cache if args.cache and args.cache.exists() else None
    doc = report(range(first, last + 1), args.games, results, cache)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(doc, indent=1) + "\n")
    if args.library:
        register(doc, args.library)
    print(json.dumps({k: v["findings"] for k, v in doc["summary"].items()} | {"prediction_effect": doc["prediction_effect"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
