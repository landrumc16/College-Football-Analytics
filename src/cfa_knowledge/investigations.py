"""Institutional research: reproducible investigations that read records from several cabinets and file every part of
the study back into the Research cabinet (RS): the question, the study run (method, inputs by cabinet, an input digest),
and the result as a finding or a null result, with contradictions, limitations and possible predictive implications.

Deterministic: inputs are current catalog versions, resampling uses a fixed seed, and the same catalog files the same
records. Associations only; nothing here is causal, and no protected prediction methodology is changed or used.

    PYTHONPATH=src python -m cfa_knowledge.investigations --root build/knowledge   (prints results; filing happens in populate)
"""
from __future__ import annotations

import hashlib
import json
import random
import statistics
from collections import defaultdict

from .identity import cfa_id

SEED = 2026
RESAMPLES = 2000
IMPLICATION = ("Possible input for a future registered challenger study only. The protected prediction engine is not changed, "
               "and this association is not evidence that the factor causes the outcome.")


def _win_pct(entry):
    games = entry["wins"] + entry["losses"] + entry.get("ties", 0)
    return entry["wins"] / games if games else None


def _ci(values, stat, seed=SEED):
    rng = random.Random(seed)
    n = len(values)
    draws = sorted(stat([values[rng.randrange(n)] for _ in range(n)]) for _ in range(RESAMPLES))
    return [round(draws[int(0.025 * RESAMPLES)], 4), round(draws[int(0.975 * RESAMPLES) - 1], 4)]


def _corr(pairs):
    xs, ys = [p[0] for p in pairs], [p[1] for p in pairs]
    if len(set(xs)) < 2 or len(set(ys)) < 2:
        return 0.0
    return statistics.correlation(xs, ys)


def _residual(pairs):
    """Residuals of y after a least-squares fit on x (used to remove regression toward the mean)."""
    xs, ys = [p[0] for p in pairs], [p[1] for p in pairs]
    slope, intercept = statistics.linear_regression(xs, ys)
    return [y - (slope * x + intercept) for x, y in pairs]


class Inputs:
    """Current records keyed by (program, season), with the exact versions each study used."""

    def __init__(self, catalog):
        self.catalog = catalog
        self.used = defaultdict(set)

    def by_team_season(self, kind, key="program_id"):
        out = {}
        for r in self.catalog.current([kind]):
            p = r["payload"]
            out[(p.get(key) or p.get("team_id"), int(p["season"]))] = r
        return out

    def take(self, record):
        self.used[record["cabinet"]].add(f"{record['record_id']}@{record['version']}")
        return record["payload"]

    def summary(self):
        refs = sorted(r for refs in self.used.values() for r in refs)
        return {"by_cabinet": {c: len(v) for c, v in sorted(self.used.items())}, "records": len(refs),
                "input_digest": hashlib.sha256("\n".join(refs).encode()).hexdigest()}


def _records_table(inp):
    return {k: r for k, r in inp.by_team_season("historical_record", "team_id").items()}


def coaching_continuity(catalog):
    """Do programs that changed their dominant head coach change their win percentage differently, after accounting for
    regression toward the mean? Cabinets: CO (coaching measures), HI (season records)."""
    inp = Inputs(catalog)
    coaching, records = inp.by_team_season("coaching_measure"), _records_table(inp)
    rows = []
    for (team, season), c in coaching.items():
        cur, prev = records.get((team, season)), records.get((team, season - 1))
        cm = c["payload"]["coaching"]
        if not (cur and prev and cm.get("unambiguous_dominant_coach")) or cm.get("same_dominant_coach_as_prior_season") is None:
            continue
        a, b = _win_pct(inp.take(cur)["entry"]), _win_pct(inp.take(prev)["entry"])
        inp.take(c)
        if a is not None and b is not None:
            rows.append((b, a - b, not cm["same_dominant_coach_as_prior_season"]))
    resid = _residual([(b, d) for b, d, _ in rows])
    data = [(r, changed) for r, (_, _, changed) in zip(resid, rows)]

    def diff(sample):
        ch = [r for r, c in sample if c]
        st = [r for r, c in sample if not c]
        return statistics.fmean(ch) - statistics.fmean(st) if ch and st else 0.0

    effect, ci = diff(data), _ci(data, diff)
    changed = [b for b, _, c in rows if c]
    raw_change = statistics.fmean(d for _, d, c in rows if c) - statistics.fmean(d for _, d, c in rows if not c)
    contra = ([f"Unadjusted, coach-change seasons differ by {raw_change:+.4f} in win-percentage change; the sign differs from the "
               "adjusted comparison because programs that change coaches had weaker prior seasons and tend to rebound."]
              if (raw_change > 0) != (effect > 0) else [])
    return {
        "key": "coaching-continuity-vs-win-change", "inputs": inp.summary(),
        "question": "After a change of dominant head coach, does a program's win percentage change differently from programs "
                    "that kept their coach, once regression toward the mean is removed?",
        "method": "Season pairs t-1 -> t for programs with an unambiguous dominant coach in season t (CO coaching measures) and FBS "
                  "season records in both seasons (HI). Win-percentage change is regressed on prior win percentage; the residuals "
                  f"of coach-change and continuity seasons are compared. 95% interval from {RESAMPLES} bootstrap resamples (seed {SEED}).",
        "result": {"pairs": len(rows), "coach_change_seasons": len(changed), "continuity_seasons": len(rows) - len(changed),
                   "unadjusted_difference_change_minus_continuity": round(raw_change, 4),
                   "mean_prior_win_pct_coach_change": round(statistics.fmean(changed), 4) if changed else None,
                   "mean_prior_win_pct_continuity": round(statistics.fmean([b for b, _, c in rows if not c]), 4),
                   "residual_difference_change_minus_continuity": round(effect, 4), "interval_95": ci},
        "supported": not (ci[0] <= 0 <= ci[1]),
        "contradictions": contra,
        "limitations": ["Dominant-coach attribution per season, not hire dates; mid-season changes are folded into one season.",
                        "Coach identities are held privately; individual coaches are not named or evaluated.",
                        "2020 seasons were irregular (schedules and opt-outs) and are included."],
    }


def roster_retention(catalog):
    """Is a higher share of the prior roster returning associated with a better change in win percentage?
    Cabinets: PL (roster continuity measures), HI (season records)."""
    inp = Inputs(catalog)
    continuity, records = inp.by_team_season("continuity_measure"), _records_table(inp)
    rows = []
    for (team, season), c in continuity.items():
        share = c["payload"].get("roster", {}).get("retained_share_of_prior_roster")
        cur, prev = records.get((team, season)), records.get((team, season - 1))
        if share is None or not (cur and prev):
            continue
        inp.take(c)
        a, b = _win_pct(inp.take(cur)["entry"]), _win_pct(inp.take(prev)["entry"])
        if a is not None and b is not None:
            rows.append((share, b, a - b))
    resid = _residual([(b, d) for _, b, d in rows])
    data = list(zip([s for s, _, _ in rows], resid))
    effect, ci = _corr(data), _ci(data, _corr)
    return {
        "key": "roster-retention-vs-win-change", "inputs": inp.summary(),
        "question": "Is the share of last season's roster that returns associated with the change in win percentage, after "
                    "removing regression toward the mean?",
        "method": "Correlation between the retained share of the prior roster (PL continuity measures) and the residual "
                  "win-percentage change after regressing it on prior win percentage (HI season records). "
                  f"95% interval from {RESAMPLES} bootstrap resamples (seed {SEED}).",
        "result": {"pairs": len(rows), "correlation": round(effect, 4), "interval_95": ci,
                   "mean_retained_share": round(statistics.fmean(s for s, _, _ in rows), 4)},
        "supported": not (ci[0] <= 0 <= ci[1]),
        "contradictions": [],
        "limitations": ["Roster membership, not snaps or returning production; a returning backup counts like a returning starter.",
                        "Experience measures were excluded at source for backfill risk and are not used."],
    }


def recruiting_strength(catalog):
    """Do programs with stronger recruiting measures win more in the same season? Cabinets: RE (recruiting), HI (records)."""
    inp = Inputs(catalog)
    recruiting, records = inp.by_team_season("recruiting_class_snapshot"), _records_table(inp)
    rows = []
    for key, r in recruiting.items():
        grade = r["payload"].get("recruiting", {}).get("mean_publisher_grade")
        rec = records.get(key)
        if grade is None or not rec:
            continue
        inp.take(r)
        w = _win_pct(inp.take(rec)["entry"])
        if w is not None:
            rows.append((grade, w))
    effect, ci = _corr(rows), _ci(rows, _corr)
    return {
        "key": "recruiting-grade-vs-win-pct", "inputs": inp.summary(),
        "question": "Is a program's mean recruiting grade associated with its win percentage in the same season?",
        "method": "Correlation between the mean publisher grade of the program's recruiting measures (RE) and the same season's "
                  f"FBS win percentage (HI). 95% interval from {RESAMPLES} bootstrap resamples (seed {SEED}).",
        "result": {"pairs": len(rows), "correlation": round(effect, 4), "interval_95": ci},
        "supported": not (ci[0] <= 0 <= ci[1]),
        "contradictions": [],
        "limitations": ["Recruiting grades originate with an upstream publisher; individual ratings are not published here and the "
                        "rights question is open (see the permission register).",
                        "Same-season association; schedule strength and conference are not controlled."],
    }


def home_field(catalog):
    """How large is the home margin between FBS teams, and was 2020 (limited crowds) different? Cabinet: GE (games);
    the result is compared with the engine-input home-field setting only in words, never re-estimated."""
    inp = Inputs(catalog)
    margins = defaultdict(list)
    for g in catalog.current(["game"]):
        p = g["payload"]
        if (p.get("completed") and not p.get("neutral_site") and p.get("home_division") == "FBS" and p.get("away_division") == "FBS"
                and isinstance(p.get("season"), int) and p["season"] <= 2025):
            inp.take(g)
            margins[p["season"]].append(p["home_score"] - p["away_score"])
    by_season = {s: {"games": len(v), "mean_home_margin": round(statistics.fmean(v), 2),
                     "home_win_share": round(sum(1 for m in v if m > 0) / len(v), 4)} for s, v in sorted(margins.items())}
    other = [m for s, v in margins.items() if s != 2020 for m in v]
    covid = margins.get(2020, [])
    data = [(m, s == 2020) for s, v in margins.items() for m in v]

    def diff(sample):
        a = [m for m, c in sample if c]
        b = [m for m, c in sample if not c]
        return statistics.fmean(a) - statistics.fmean(b) if a and b else 0.0

    overall = [m for v in margins.values() for m in v]
    effect, ci = diff(data), _ci(data, diff)
    overall_ci = _ci(overall, statistics.fmean)
    return {
        "key": "home-field-margin", "inputs": inp.summary(),
        "question": "How many points is home field worth between FBS teams in 2016-2025, and was 2020 different?",
        "method": "Completed, non-neutral games between two FBS teams (GE). Mean home margin per season and overall; 2020 is "
                  f"compared with the other seasons. 95% intervals from {RESAMPLES} bootstrap resamples (seed {SEED}).",
        "result": {"games": len(overall), "mean_home_margin": round(statistics.fmean(overall), 3), "interval_95": overall_ci,
                   "home_win_share": round(sum(1 for m in overall if m > 0) / len(overall), 4),
                   "season_2020_minus_others": round(effect, 3), "season_2020_interval_95": ci, "by_season": by_season},
        "supported": not (overall_ci[0] <= 0 <= overall_ci[1]),
        "contradictions": ([] if ci[0] <= 0 <= ci[1] else
                           ["2020's home margin differs from other seasons; crowd size is one explanation, but schedules were also irregular."])
                          + (["The 2020 difference is not distinguishable from zero, so this data does not show a crowd effect."]
                             if ci[0] <= 0 <= ci[1] else []),
        "limitations": ["Home teams are often the stronger team (scheduling), so the raw margin overstates home advantage.",
                        "No team-strength adjustment is applied; the incumbent engine's home-field value is not changed or re-estimated here."],
    }


STUDIES = [coaching_continuity, roster_retention, recruiting_strength, home_field]


def file_all(imp):
    """Run every study on the importer's catalog and file question -> study run -> finding / null result."""
    protocol = cfa_id("protocol", "v10-research/protocol")
    filed = []
    for study in STUDIES:
        r = study(imp.catalog)
        base = "investigations/" + r["key"]
        q = cfa_id("question", base)
        imp.file({"record_id": q, "kind": "question", "title": r["question"][:140], "source_ids": ["cfa-research"],
                  "payload": {"question": r["question"], "status": "investigated", "origin": "cross-cabinet investigation"},
                  "facets": {"subject": ["research", "investigation"], "discipline": ["Institutional Research"]},
                  "epistemic": "unresolved_question", "verification": "registered", "provenance": "derived"})
        run = cfa_id("study_run", base)
        imp.file({"record_id": run, "kind": "study_run", "title": f"Investigation run: {r['key'].replace('-', ' ')}",
                  "source_ids": ["cfa-research"],
                  "payload": {"method": r["method"], "inputs": r["inputs"], "seed": SEED, "resamples": RESAMPLES,
                              "reproduce": "PYTHONPATH=src python -m cfa_knowledge.investigations --root <catalog>"},
                  "facets": {"subject": ["research", "investigation"], "discipline": ["Institutional Research"]},
                  "epistemic": "derived_statistic", "verification": "registered", "provenance": "derived",
                  "links": [imp.link("derived_from", q), imp.link("uses_methodology", protocol)]})
        kind = "finding" if r["supported"] else "null_result"
        result_id = cfa_id(kind, base)
        imp.file({"record_id": result_id, "kind": kind,
                  "title": ("Finding: " if r["supported"] else "Null result: ") + r["key"].replace("-", " "),
                  "source_ids": ["cfa-research"],
                  "payload": {"question": r["question"], "result": r["result"], "conclusion": "supported" if r["supported"] else "not supported",
                              "contradictions": r["contradictions"], "limitations": r["limitations"],
                              "predictive_implication": IMPLICATION, "inputs": r["inputs"]},
                  "facets": {"subject": ["research", "investigation"], "discipline": ["Institutional Research"]},
                  "epistemic": "analytical_conclusion", "verification": "registered", "provenance": "derived",
                  "links": [imp.link("derived_from", run)]})
        filed.append({"key": r["key"], "kind": kind, "result": r["result"], "inputs": r["inputs"]["by_cabinet"]})
    return filed


def main(argv=None):
    import argparse
    from .__main__ import open_catalog
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default="build/knowledge")
    a = ap.parse_args(argv)
    catalog = open_catalog(a.root)
    for study in STUDIES:
        r = study(catalog)
        print(json.dumps({"key": r["key"], "supported": r["supported"], "inputs": r["inputs"]["by_cabinet"],
                          "result": {k: v for k, v in r["result"].items() if k != "by_season"}}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
