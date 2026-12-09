"""Data-quality reconciliation for filed acquisitions (seventh pass).

Returning production: the provider's team share of last season's predicted points added (percentPPA) is outside 0-1
for 28 of 1,555 filed team seasons (2014-2025). The sixth-pass report called this 6 values; the study's sensitivity check
excluded 23. This module derives every count from the filed files, classifies each value by its arithmetic cause, and
files one reconciliation record plus a correction of the earlier count. Values stay filed exactly as the provider gave
them; nothing is clipped or guessed.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ACQUIRED = ROOT / "data/knowledge/acquired"
STUDY_SEASONS = range(2015, 2026)
COMPONENTS = ("percentPassingPPA", "percentRushingPPA", "percentReceivingPPA")
CAUSES = {
    "departed_negative": "Share just above 1 (at most 1.10): the players who left had net negative predicted points added, so "
                         "the returning players' total exceeds the team total.",
    "small_prior_total": "Share well above 1: last season's team total was small, so the ratio is unstable.",
    "negative_returning": "Negative share: the returning players' combined predicted points added was negative.",
}


def _cause(share):
    if share < 0:
        return "negative_returning"
    return "departed_negative" if share <= 1.10 else "small_prior_total"


def returning_anomalies(acquired=ACQUIRED):
    rows, components, seasons = [], 0, 0
    for f in sorted(Path(acquired).glob("returning-*.json")):
        d = json.loads(f.read_bytes())
        for team, v in d["data"].items():
            seasons += 1
            components += sum(1 for k in COMPONENTS if isinstance(v.get(k), (int, float)) and not 0 <= v[k] <= 1)
            share = v.get("percentPPA")
            if share is not None and not 0 <= share <= 1:
                prior = v["totalPPA"] / share if share and v.get("totalPPA") is not None else None
                rows.append({"season": d["season"], "team": team, "share": share, "returning_total": v.get("totalPPA"),
                             "implied_prior_total": round(prior, 1) if prior is not None else None, "cause": _cause(share)})
    return {"team_seasons": seasons, "out_of_range": rows, "component_shares_out_of_range": components}


def study_membership(catalog, rows):
    """Which out-of-range values the returning-production study can use (season 2015-2025 with ratings for s-1 and s)."""
    from .sixth_studies import context
    ctx = context(catalog)
    teams = {}
    for (t, s), r in ctx.tables["development_measure"].items():
        teams[(r["payload"].get("team"), s)] = t
    out = []
    for row in rows:
        t = teams.get((row["team"], row["season"]))
        rated = t is not None and ctx.rating(t, row["season"] - 1) is not None and ctx.rating(t, row["season"]) is not None
        out.append({**row, "in_study": row["season"] in STUDY_SEASONS and rated,
                    "excluded_because": None if row["season"] in STUDY_SEASONS and rated else
                    ("2014 has no prior-season rating in the study window" if row["season"] not in STUDY_SEASONS else
                     "no research rating for the prior or current season" if t else "team not filed as a development measure")})
    return out


def reconcile(catalog=None, acquired=ACQUIRED):
    base = returning_anomalies(acquired)
    rows = study_membership(catalog, base["out_of_range"]) if catalog is not None else base["out_of_range"]
    by_cause = {c: sum(1 for r in rows if r["cause"] == c) for c in CAUSES}
    in_window = sum(1 for r in rows if r["season"] in STUDY_SEASONS)
    unrated = sum(1 for r in rows if r["season"] in STUDY_SEASONS and not r.get("in_study")) if catalog is not None else "some"
    report = {
        "measure": "returning production share (percentPPA)", "team_seasons_filed": base["team_seasons"],
        "out_of_range_filed": len(rows), "in_study_window_2015_2025": in_window,
        "used_by_study": sum(1 for r in rows if r.get("in_study")) if catalog is not None else None,
        "by_cause": by_cause, "causes": CAUSES, "values": rows,
        "component_shares_out_of_range": base["component_shares_out_of_range"],
        "component_note": "Passing, rushing and receiving shares fall outside 0-1 far more often for the same reasons; no study "
                          "uses them, and they stay filed as given.",
        "earlier_statements": [
            {"where": "sixth-pass report", "said": "6 shares outside 0-1", "status": "incorrect",
             "correct": f"{len(rows)} filed shares outside 0-1"},
            {"where": "returning-production study sensitivity", "said": "23 excluded", "status": "correct for the study",
             "why_different": f"{len(rows) - in_window} of the {len(rows)} are 2014 values (no prior-season rating in the study "
                              f"window); {unrated} more lack a research rating for the prior or current season"
                              + (f" ({', '.join(r['team'] + ' ' + str(r['season']) for r in rows if r['season'] in STUDY_SEASONS and not r.get('in_study'))})"
                                 if catalog is not None and unrated else "") + "."},
            {"where": "learning workflow anomaly rule", "said": "near-zero or negative prior total", "status": "incomplete",
             "correct": f"{by_cause['departed_negative']} of {len(rows)} are shares just above 1 with a large prior total "
                        "(departed players had net negative value)"},
        ],
        "resolution": "Kept as given, flagged, and reported with and without them; the study's conclusion does not change.",
    }
    return report


def file(imp, catalog=None):
    """File the reconciliation (evaluation) and the correction of the earlier count."""
    from .identity import cfa_id
    from .research_cycle import _put
    report = reconcile(catalog if catalog is not None else imp.catalog)
    ev = imp.evidence(ACQUIRED / "receipt.json", "Approved team-level acquisition receipt")
    rid = cfa_id("evaluation", "data-quality/returning-production-shares")
    _put(imp, {"record_id": rid, "kind": "evaluation", "title": "Returning-production shares outside 0-1: reconciliation",
               "source_ids": ["cfa-research"], "payload": report,
               "facets": {"subject": ["data quality", "returning production", "reconciliation"],
                          "discipline": ["Statistical Data Research"]},
               "epistemic": "analytical_conclusion", "verification": "verified", "provenance": "derived",
               "links": [imp.link("documents", ev)]})
    _put(imp, {"record_id": cfa_id("correction", "data-quality/sixth-pass-returning-count"), "kind": "correction",
               "title": "Correction: returning-production shares outside 0-1 number 28, not 6",
               "source_ids": ["cfa-research"],
               "payload": {"corrects": "sixth-pass report statement '6 shares outside 0-1'",
                           "correct_value": report["out_of_range_filed"], "used_by_study": report["used_by_study"],
                           "explanation": report["earlier_statements"][1]["why_different"]},
               "facets": {"subject": ["data quality", "correction", "returning production"]},
               "verification": "verified", "provenance": "derived", "links": [imp.link("derived_from", rid)]})
    return {k: report[k] for k in ("out_of_range_filed", "in_study_window_2015_2025", "used_by_study", "by_cause",
                                   "component_shares_out_of_range")}
