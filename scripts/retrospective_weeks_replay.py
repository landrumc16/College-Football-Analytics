"""Labelled retrospective replay of the incumbent engine for 2026 weeks 1-4 (owner authorization, 2026-12-23).

These are NOT pregame forecasts. No forecast was retained before week 9 (data/pregame-2026-history.json). This replay
runs the unchanged incumbent (pipeline.build_season_report with the frozen preseason roster priors) as of each week:
for week N, week N's games are treated as not yet played and later weeks are left out, so the ratings use only results
from earlier weeks. Its week-N predictions are then compared with the actual results. The code and inputs are today's, so the
replay shows what the incumbent's method gives with only earlier results, not what was published at the time.

  PYTHONPATH=src python scripts/retrospective_weeks_replay.py
"""
from __future__ import annotations

import copy
import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path

from cfb_analytics.parity import load_baseline
from cfb_analytics.pipeline import build_season_report

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / "data/cfbd-2026-games.json"
OUT = ROOT / "research/retrospective/2026-weeks-1-4-replay.json"
ENGINE = ("src/cfb_analytics/model.py", "src/cfb_analytics/pipeline.py", "src/cfb_analytics/predictions.py")
LABEL = ("RETROSPECTIVE REPLAY, not a pregame forecast: computed on 2026-12-23 with the unchanged incumbent engine "
         "using only results from earlier weeks; no forecast was published or retained for these weeks at the time")
ALIASES = {"Miami": "Miami (FL)", "App State": "Appalachian State", "Sam Houston": "Sam Houston State", "UL Monroe": "ULM"}


def as_of(snapshot, week):
    """Results before week N, week N's games unplayed, later games left out (ratings use only completed games, and a
    later conference title rematch would otherwise duplicate a remaining matchup in the playoff simulation). The source
    label is changed so the live-schedule completeness check, which needs every school's games, does not apply."""
    snap = copy.deepcopy(snapshot)
    snap["games"] = [g for g in snap["games"] if g["week"] <= week]
    for g in snap["games"]:
        if g["week"] == week:
            g.update(completed=False, home_score=None, away_score=None)
    snap["source"] = "retrospective replay of collegefootballdata.com/games"
    return snap


def summarize(rows):
    if not rows:
        return {"games": 0}
    brier = sum((r["home_win_probability"] - r["home_won"]) ** 2 for r in rows) / len(rows)
    eps = 1e-9
    logloss = -sum(math.log(max(eps, r["home_win_probability"] if r["home_won"] else 1 - r["home_win_probability"])) for r in rows) / len(rows)
    return {"games": len(rows), "winner_accuracy": round(sum(r["correct"] for r in rows) / len(rows), 4),
            "brier_score": round(brier, 4), "log_loss": round(logloss, 4),
            "margin_mae": round(sum(abs(r["home_margin"] - r["actual_home_margin"]) for r in rows) / len(rows), 2)}


def replay(weeks=range(1, 5)):
    snapshot = json.loads(SNAPSHOT.read_text())
    roster, _ = load_baseline()
    fbs = {t["name"] for t in roster}
    actual = {g["game_id"]: g for g in snapshot["games"] if g["completed"]}
    out_weeks, all_rows = {}, []
    for week in weeks:
        report = build_season_report(as_of(snapshot, week), roster)
        rows = []
        for p in report["predictions"]:
            g = actual.get(p["game_id"])
            if p["week"] != week or not g or g["home_score"] == g["away_score"]:
                continue
            home_won = g["home_score"] > g["away_score"]
            rows.append({"game_id": p["game_id"], "week": week, "home": p["home"], "away": p["away"],
                         "neutral_site": p.get("neutral_site", False), "predicted_winner": p["predicted_winner"],
                         "home_margin": p["home_margin"], "home_win_probability": p["home_win_probability"],
                         "actual_home_score": g["home_score"], "actual_away_score": g["away_score"],
                         "actual_home_margin": g["home_score"] - g["away_score"], "home_won": home_won,
                         "correct": (p["home_win_probability"] >= 0.5) == home_won,
                         "fbs_vs_fbs": p["home"] in fbs and p["away"] in fbs})
        out_weeks[str(week)] = {"all": summarize(rows), "fbs_vs_fbs": summarize([r for r in rows if r["fbs_vs_fbs"]]),
                                "results_used_through_week": week - 1}
        all_rows += rows
    sha = lambda p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
    return {"label": LABEL, "kind": "retrospective_replay", "authentic_pregame": False, "season": 2026,
            "generated_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
            "method": ("For each week N, week-N games are marked unplayed, later weeks are left out, and pipeline.build_season_report is run "
                       "with the frozen preseason roster priors; week-N predictions are scored against final results. "
                       "Ties excluded. Week 1 uses priors only."),
            "inputs": {"snapshot": str(SNAPSHOT.relative_to(ROOT)), "snapshot_retrieved_at": snapshot.get("retrieved_at"),
                       "snapshot_sha256": sha(SNAPSHOT.relative_to(ROOT)), "engine_sha256": {p: sha(p) for p in ENGINE}},
            "limitations": ["Not an original forecast: produced after the season with today's code and today's snapshot.",
                            "Results later corrected by the provider are used as corrected.",
                            "Covers 2026 weeks 1-4 only; reserved samples (R-2025-W6-14, R-2027, R-POST) are not touched."],
            "weeks": out_weeks, "overall": {"all": summarize(all_rows), "fbs_vs_fbs": summarize([r for r in all_rows if r["fbs_vs_fbs"]])},
            "games": all_rows}


def main():
    doc = replay()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(doc, indent=1) + "\n")
    print(json.dumps({"weeks": doc["weeks"], "overall": doc["overall"]}, indent=1))


if __name__ == "__main__":
    main()
