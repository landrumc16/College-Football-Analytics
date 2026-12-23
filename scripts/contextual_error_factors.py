"""Contextual factors known before kickoff that may explain prediction errors (research only; owner priority 5).

Baseline: the historical walk-forward replay (scripts/historical_walkforward_replay.py, carry_over variant, 2017-2025;
regular season only; 2025 weeks 6-14 reserved and excluded). Every factor below uses only information available before
the game (dates, schedule, conferences, the replay's own pregame prediction and earlier results). Turnovers and other
in-game facts are never used.

Preregistered before any result was computed (2026-12-23):
- Discovery seasons 2017-2021; confirmation seasons 2022-2025. The direction of each factor is stated below; a factor is
  "replicated" only if its mean signed error has the stated sign with a 95% interval excluding zero in BOTH samples.
- Signed error = actual margin minus predicted margin, from the side named in each factor. MAE is in points.
- Factors:
  F1 rest edge: one team had 13+ days since its previous game, the other 8 or fewer. Expected: the rested side beats
     the prediction (> 0).
  F2 early season: either team had played 3 or fewer games. Expected: larger absolute error than later games.
  F3 conference game: both teams in the same conference. Expected: the favourite does worse than predicted (< 0).
  F4 large predicted margin: 21+ points. Expected: the favourite does worse than predicted (< 0).
  F5 neutral site: expected: no bias for the listed home team (interval includes 0).
  F6 after a big surprise: a team beat its previous prediction by 17+ points. Expected: it does worse than predicted next
     game (< 0).
- A replicated factor is a candidate for a preregistered validation (DR-9) only. Nothing here changes the model.
"""
from __future__ import annotations

import json
import statistics
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
import historical_walkforward_replay as hw  # noqa: E402

DISCOVERY, CONFIRMATION = range(2017, 2022), range(2022, 2026)
OUT = ROOT / "research/retrospective/contextual-error-factors-2017-2025"
LABEL = ("RETROSPECTIVE RESEARCH on replayed predictions, not pregame forecasts; factors use only pre-kickoff "
         "information; no model change")


def _day(iso):
    return datetime.fromisoformat(iso.replace("Z", "+00:00"))


def context(membership):
    """Per game id: kickoff date, and each team's days since its previous game (any opponent) that season."""
    rest, dates = {}, {}
    for season in hw.SEASONS:
        games, _ = hw.load_season(season)
        last = {}
        for g in sorted(games, key=lambda g: g["date"]):
            day = _day(g["date"])
            dates[g["game_id"]] = day
            rest[g["game_id"]] = {t: ((day - last[t]).days if t in last else None) for t in (g["home"], g["away"])}
            for t in (g["home"], g["away"]):
                last[t] = day
    return rest, dates


def ci(values):
    n = len(values)
    if n < 2:
        return {"n": n, "mean": round(values[0], 3) if values else None, "low": None, "high": None}
    m, se = statistics.fmean(values), statistics.stdev(values) / n ** 0.5
    return {"n": n, "mean": round(m, 3), "low": round(m - 1.96 * se, 3), "high": round(m + 1.96 * se, 3)}


def factor_rows(rows, membership, rest):
    """Each factor's signed errors (from its named side) per row; F2 uses absolute errors."""
    out = defaultdict(list)
    previous_surprise = {}
    for r in sorted(rows, key=lambda r: (r["season"], r["week"], r["game_id"])):
        err = r["actual_home_margin"] - r["home_margin"]          # home side
        h, a = r["home"], r["away"]
        days = rest.get(r["game_id"], {})
        rh, ra = days.get(h), days.get(a)
        if rh is not None and ra is not None:
            if rh >= 13 and ra <= 8:
                out["F1"].append((r, err))
            elif ra >= 13 and rh <= 8:
                out["F1"].append((r, -err))
        out["F2_early" if r["games_before"] <= 3 else "F2_later"].append((r, abs(err)))
        fav = 1 if r["home_margin"] >= 0 else -1                 # signed error from the favourite's side
        c = membership.get(str(r["season"]), {})
        if h in c and a in c and c[h] == c[a] and c[h] not in ("FBS Independents", "Independent"):
            out["F3"].append((r, fav * err))
        if abs(r["home_margin"]) >= 21:
            out["F4"].append((r, fav * err))
        if r["neutral"]:
            out["F5"].append((r, err))
        for team, side in ((h, 1), (a, -1)):
            key = (r["season"], team)
            if previous_surprise.get(key):
                out["F6"].append((r, side * err))
            previous_surprise[key] = side * err >= 17
    return out


EXPECT = {"F1": ">0", "F3": "<0", "F4": "<0", "F5": "0", "F6": "<0"}


def verdict(expect, d, c):
    def holds(s, expect=expect):
        if s["low"] is None:
            return False
        if expect == ">0":
            return s["low"] > 0
        if expect == "<0":
            return s["high"] < 0
        return s["low"] <= 0 <= s["high"]
    if holds(d) and holds(c):
        return "replicated"
    # Reported, never relabelled as support: the stated direction failed and its opposite held in both samples.
    flip = {">0": "<0", "<0": ">0"}.get(expect)
    if flip and holds(d, flip) and holds(c, flip):
        return "not supported; opposite direction replicated"
    return "discovery only" if holds(d) else "not supported"


def analyse(rows, membership):
    rest, _ = context(membership)
    by = factor_rows(rows, membership, rest)
    split = lambda key, seasons: [v for r, v in by[key] if r["season"] in seasons]
    result = {}
    for key, expect in EXPECT.items():
        d, c = ci(split(key, DISCOVERY)), ci(split(key, CONFIRMATION))
        result[key] = {"expected": expect, "discovery": d, "confirmation": c, "verdict": verdict(expect, d, c)}
        if result[key]["verdict"] == "replicated" and expect != "0":
            # What a discovery-estimated correction would have done to confirmation MAE (illustration, not a model).
            shift = d["mean"]
            conf = [v for r, v in by[key] if r["season"] in CONFIRMATION]
            result[key]["confirmation_mae_before_after"] = [round(statistics.fmean(abs(v) for v in conf), 3),
                                                            round(statistics.fmean(abs(v - shift) for v in conf), 3)]
    for name, seasons in (("discovery", DISCOVERY), ("confirmation", CONFIRMATION)):
        e, l = split("F2_early", seasons), split("F2_later", seasons)
        diff = statistics.fmean(e) - statistics.fmean(l)
        se = (statistics.pvariance(e) / len(e) + statistics.pvariance(l) / len(l)) ** 0.5
        result.setdefault("F2", {"expected": "early MAE > later MAE"})[name] = {
            "early_n": len(e), "early_mae": round(statistics.fmean(e), 3), "later_n": len(l),
            "later_mae": round(statistics.fmean(l), 3), "difference": round(diff, 3),
            "low": round(diff - 1.96 * se, 3), "high": round(diff + 1.96 * se, 3)}
    # Descriptive (not preregistered): the favourite's signed error over all games, for reading F3, F4 and F6 together.
    fav = lambda seasons: [(1 if r["home_margin"] >= 0 else -1) * (r["actual_home_margin"] - r["home_margin"])
                           for r in rows if r["season"] in seasons and r["home_margin"] != 0]
    result["favourite_all_games"] = {"note": "descriptive, not preregistered", "discovery": ci(fav(DISCOVERY)),
                                     "confirmation": ci(fav(CONFIRMATION))}
    f2 = result["F2"]
    f2["verdict"] = "replicated" if f2["discovery"]["low"] > 0 and f2["confirmation"]["low"] > 0 else "not supported"
    return result


NAMES = {"F1": "Rest edge (13+ days vs 8 or fewer), rested side", "F2": "Early season (3 or fewer games played)",
         "F3": "Conference game, favourite", "F4": "Predicted margin 21+, favourite",
         "F5": "Neutral site, listed home team", "F6": "After beating its prediction by 17+, that team"}


def markdown(result, n):
    lines = [f"# Contextual factors and prediction errors, 2017–2025", "", f"_{LABEL}._", "",
             f"Baseline: the historical walk-forward replay (carry-over priors), {n:,} games (regular season; 2025 weeks 6–14 "
             "reserved and excluded). Factors, directions and the replication rule were fixed before computing results "
             "(see the script). Discovery 2017–2021, confirmation 2022–2025. Signed error = actual minus predicted "
             "margin from the named side; intervals are 95%.", "",
             "| Factor | Expected | Discovery mean (95% interval), games | Confirmation mean (95% interval), games | Verdict |",
             "|---|---|---|---|---|"]
    for key in ("F1", "F3", "F4", "F5", "F6"):
        r = result[key]
        cell = lambda s: f"{s['mean']:+.2f} ({s['low']:+.2f} to {s['high']:+.2f}), {s['n']:,}"
        lines.append(f"| {NAMES[key]} | {r['expected']} | {cell(r['discovery'])} | {cell(r['confirmation'])} | {r['verdict']} |")
    f2 = result["F2"]
    for name in ("discovery", "confirmation"):
        s = f2[name]
        lines.append(f"| {NAMES['F2']} ({name}) | early MAE higher | early {s['early_mae']:.2f} ({s['early_n']:,}) vs later "
                     f"{s['later_mae']:.2f} ({s['later_n']:,}) | difference {s['difference']:+.2f} ({s['low']:+.2f} to "
                     f"{s['high']:+.2f}) | {f2['verdict'] if name == 'confirmation' else ''} |")
    lines += ["", "## Reading", ""]
    for key in ("F1", "F3", "F4", "F5", "F6"):
        r = result[key]
        extra = ""
        if "confirmation_mae_before_after" in r:
            b, a = r["confirmation_mae_before_after"]
            extra = f" Shifting these games by the discovery mean would have changed their confirmation MAE from {b:.2f} to {a:.2f}."
        lines.append(f"- **{NAMES[key]}:** {r['verdict']}.{extra}")
    lines.append(f"- **{NAMES['F2']}:** {f2['verdict']}.")
    lines.append("- Rest and byes were already examined in the V10 context study (C1–C6) on overlapping seasons, so F1 is not "
                 "an independent test of that question (research/v10/SAMPLE-LEDGER.md).")
    fa = result["favourite_all_games"]
    lines += ["", "## Descriptive context (not preregistered)", "",
              f"- The favourite's signed error over all games: discovery {fa['discovery']['mean']:+.2f} "
              f"({fa['discovery']['low']:+.2f} to {fa['discovery']['high']:+.2f}, {fa['discovery']['n']:,} games), confirmation "
              f"{fa['confirmation']['mean']:+.2f} ({fa['confirmation']['low']:+.2f} to {fa['confirmation']['high']:+.2f}, "
              f"{fa['confirmation']['n']:,} games).",
              "- Read together, the reversed F3, F4 and F6 results are consistent with replayed margins that are too small: "
              "favourites, especially large ones, and teams that just beat their prediction keep doing better than "
              "predicted. This is a hypothesis for a preregistered test (margin scale or rating responsiveness) on data "
              "not used here, not a finding about the published model's 2026 forecasts. Those used the workbook's own "
              "preseason priors, not this replay's carry-over prior."]
    lines += ["", "Nothing here changes the incumbent model. A replicated factor is only a candidate for a preregistered "
              "validation (DR-9) on data not used here, including the reserved 2025 weeks 6–14 and the 2027 season.", ""]
    return "\n".join(lines)


def main():
    membership = json.loads((ROOT / "research/v8/fbs-membership.json").read_text())
    membership = membership.get("seasons", membership)
    rows = hw.replay("carry_over", membership)
    result = analyse(rows, membership)
    doc = {"label": LABEL, "kind": "retrospective_research", "authentic_pregame": False, "baseline": "historical-walkforward carry_over",
           "games": len(rows), "discovery_seasons": [min(DISCOVERY), max(DISCOVERY)],
           "confirmation_seasons": [min(CONFIRMATION), max(CONFIRMATION)], "reserved_excluded": "R-2025-W6-14",
           "factors": result}
    OUT.with_suffix(".json").write_text(json.dumps(doc, indent=2) + "\n")
    OUT.with_suffix(".md").write_text(markdown(result, len(rows)))
    print(json.dumps({k: v["verdict"] for k, v in result.items() if "verdict" in v}))


if __name__ == "__main__":
    main()
