"""Eighth-pass validation studies: what the earlier findings do and do not show.

1. Talent-adjusted performance versus development. "Outperforming recruiting" is a residual (research rating minus what
   four-class recruiting talent predicts). It is not by itself evidence that players were developed: experience
   (returning production) and transfers also move it. This study measures how much of the residual those team-level
   factors explain and tests a team-level development signature: when most production returns, does the residual rise?
   Player development itself needs person-level progression records, which the catalog does not hold.
2. Steady versus inconclusive trajectories. A 2021-2025 slope whose interval includes zero was labelled 'steady'. That
   conflates a program that demonstrably did not move with one whose seasons are too noisy to say. An equivalence margin
   separates the two, and earlier windows check whether the distinction predicts later stability.
3. Out-of-sample robustness of the estimated contributions (success rate, explosiveness, finishing drives): fitted on
   2014-2020 and tested on 2021-2025, plus a forward check (this season's measures against next season's margin).

Team-level aggregates only; nothing here changes the frozen prediction engine or any public entry's status.
"""
from __future__ import annotations

import random
import statistics

from .investigations import SEED, _ci, _corr, canonical
from .seventh_studies import _team_rows
from .sixth_studies import T95, _inputs, _magnitude, _ols, _protocol, _r2, _resid, context

EQUIVALENCE_MARGIN = 1.5          # rating points per season; fixed before the run, with sensitivity at 1.0 and 2.0
MARGINS = (1.0, 1.5, 2.0)
MIN_GROUP = 20                    # a validation group smaller than this cannot support a conclusion


def _boot_diff(a, b, n=1000):
    """Bootstrap interval for mean(a) - mean(b)."""
    a, b = canonical(a), canonical(b)
    rng = random.Random(SEED)
    draws = sorted(statistics.fmean([a[rng.randrange(len(a))] for _ in a]) - statistics.fmean([b[rng.randrange(len(b))] for _ in b])
                   for _ in range(n))
    return [round(draws[int(0.025 * n)], 3), round(draws[int(0.975 * n) - 1], 3)]


# ------------------------------------------------------------------------------------------------ 1. talent vs development
def _returning(ctx, t, s):
    r = ctx.tables["development_measure"].get((t, s))
    v = ((r or {}).get("payload") or {}).get("returning_production", {}).get("percentPPA")
    return (v, r) if isinstance(v, (int, float)) and 0 <= v <= 1 else (None, r)   # out-of-range shares are reconciliation cases


def _portal_net(ctx, t, s):
    r = ctx.tables["retention_cohort"].get((t, s))
    v = ((r or {}).get("payload") or {}).get("portal_counts", {}).get("net")
    return (v, r) if isinstance(v, (int, float)) else (None, r)


def talent_adjusted_vs_development(catalog):
    ctx = context(catalog)
    resid, used = {}, []
    for s in sorted(ctx.ratings):
        part = []
        for t in ctx.ratings[s]:
            tal, recs = ctx.talent(t, s)
            if tal is not None:
                part.append((t, ctx.rating(t, s), tal))
                used += recs
        if len(part) > 30:
            for (t, _, _), e in zip(part, _resid([(r, [x]) for _, r, x in part])):
                resid[(t, s)] = e
    rows = []
    for (t, s), e in resid.items():
        rp, r1 = _returning(ctx, t, s)
        net, r2 = _portal_net(ctx, t, s)
        if rp is None:
            continue
        used += [r1, r2]
        rows.append({"team": t, "season": s, "resid": e, "rp": rp, "net": net, "prev": resid.get((t, s - 1))})
    # (a) How much of the residual do experience and transfers explain?
    a = [(r["resid"], [r["rp"]]) for r in rows]
    portal_rows = [r for r in rows if r["net"] is not None and r["season"] >= 2021]
    b = [(r["resid"], [r["rp"], r["net"]]) for r in portal_rows]
    coef_rp = _ols(a)[1]
    rp_ci = _ci(rows, lambda p: _ols([(r["resid"], [r["rp"]]) for r in p])[1])
    coef_b = _ols(b) if len(b) > 30 else None
    # (b) Team-level development signature: residual change from s-1 to s, high versus low returning production.
    change = [r for r in rows if r["prev"] is not None]
    cut = sorted(r["rp"] for r in change)
    lo_cut, hi_cut = cut[len(cut) // 3], cut[2 * len(cut) // 3]
    high = [r["resid"] - r["prev"] for r in change if r["rp"] >= hi_cut]
    low = [r["resid"] - r["prev"] for r in change if r["rp"] < lo_cut]
    diff = statistics.fmean(high) - statistics.fmean(low)
    diff_ci = _boot_diff(high, low)
    early = [r for r in change if r["season"] <= 2020]
    late = [r for r in change if r["season"] >= 2021]

    def split_diff(part):
        h = [r["resid"] - r["prev"] for r in part if r["rp"] >= hi_cut]
        lw = [r["resid"] - r["prev"] for r in part if r["rp"] < lo_cut]
        return round(statistics.fmean(h) - statistics.fmean(lw), 3) if len(h) > 10 and len(lw) > 10 else None
    # Regression to the mean check: residual on prior residual and returning production together.
    ctl = lambda part: _ols([(r["resid"], [r["prev"], r["rp"]]) for r in part])[2]
    ctl_coef, ctl_ci = ctl(change), _ci(change, ctl)
    signature = diff_ci[0] > 0 and ctl_ci[0] > 0 and all((split_diff(p) or 0) > 0 for p in (early, late))
    return {
        "key": "talent-adjusted-vs-development",
        "inputs": _inputs(catalog, ctx, used).summary(),
        "question": "Is outperforming recruiting talent evidence of development, or do experience and transfers explain it?",
        "method": "Per season, research rating regressed on four-class recruiting talent; the residual is talent-adjusted performance. "
                  "(a) Residual regressed on returning production share (all seasons) and on returning production plus net portal "
                  "transfers (2021-2025, when portal counts exist). (b) Development signature: the change in residual from the prior "
                  "season for teams in the top third of returning production minus the bottom third (the same players a year older "
                  "versus a largely new group).",
        "protocol": _protocol("confirmatory", data="Research ratings, recruiting class snapshots, team-level returning production "
                                                   "and portal counts.",
                              control="Recruiting talent (residual); prior-season residual (signature).",
                              uncertainty="Bootstrap over team seasons.", validation="Signature checked separately in 2015-2020 and "
                                                                                     "2021-2025.",
                              leakage="Completed seasons; returning production is known before the season."),
        "result": {
            "team_seasons": len(rows),
            "residual_on_returning_production": {"points_per_full_share": round(coef_rp, 2), "interval_95": rp_ci,
                                                 "r2": round(_r2(a), 4)},
            "residual_on_returning_and_portal_2021_2025": None if coef_b is None else {
                "team_seasons": len(b), "points_per_full_share": round(coef_b[1], 2), "points_per_net_transfer": round(coef_b[2], 3),
                "r2": round(_r2(b), 4)},
            "share_unexplained": round(1 - _r2(a), 4),
            "development_signature": {"pairs": len(change), "high_returning_change": round(statistics.fmean(high), 3),
                                      "low_returning_change": round(statistics.fmean(low), 3), "difference": round(diff, 3),
                                      "interval_95": diff_ci, "replication": {"2015-2020": split_diff(early),
                                                                              "2021-2025": split_diff(late)},
                                      "controlling_prior_residual": {"points_per_full_share": round(ctl_coef, 2),
                                                                     "interval_95": ctl_ci}},
            "classification": {
                "talent_adjusted_performance": "measured (the residual)",
                "team_level_development_signature": "supported" if signature else "not supported",
                "player_development": "not measurable: needs person-level progression records the catalog does not hold"},
            **_magnitude(f"Returning production explains {_r2(a) * 100:.0f}% of talent-adjusted performance; teams returning the "
                         f"most production changed their residual by {diff:+.1f} points relative to teams returning the least."),
        },
        "supported": signature,
        "contradictions": [],
        "limitations": ["Returning production is the provider's share of predicted points added; out-of-range shares are excluded.",
                        "Portal counts exist from 2021 only; transfers are absent from the recruiting talent measure.",
                        "A residual that rises with returning production fits development but also fits continuity of scheme and "
                        "coaching; the study cannot separate them."],
    }


# ------------------------------------------------------------------------------------------------ 2. steady vs inconclusive
def _slope(points):
    xs, ys = [a for a, _ in points], [b for _, b in points]
    fit = statistics.linear_regression(xs, ys)
    mx = statistics.fmean(xs)
    resid = sum((y - fit.intercept - fit.slope * x) ** 2 for x, y in zip(xs, ys))
    se = (resid / (len(xs) - 2) / sum((x - mx) ** 2 for x in xs)) ** 0.5
    t = T95[len(xs) - 2]
    return fit.slope, [fit.slope - t * se, fit.slope + t * se]


def classify_trajectory(interval, margin=EQUIVALENCE_MARGIN):
    """rising/falling when the 95% slope interval excludes zero; 'steady' only when the whole interval sits inside the
    equivalence margin (the program demonstrably did not move by more than `margin` points a season); otherwise
    'inconclusive' (the seasons are too noisy to tell steady from moving)."""
    if interval is None:
        return None
    lo, hi = interval
    if lo > 0:
        return "rising"
    if hi < 0:
        return "falling"
    return "steady" if -margin <= lo and hi <= margin else "inconclusive"


def _fbs(ctx, s):
    return {t for (t, y) in ctx.tables["membership"] if y == s}


def trajectory_steadiness(catalog):
    ctx = context(catalog)
    current = []
    for t in _fbs(ctx, 2025):
        pts = [(y, ctx.rating(t, y)) for y in range(2021, 2026)]
        if all(v is not None for _, v in pts):
            slope, ci = _slope(pts)
            current.append({"team": t, "slope": slope, "interval": ci, "width": ci[1] - ci[0]})
    counts = {m: {} for m in MARGINS}
    for m in MARGINS:
        for c in current:
            k = classify_trajectory(c["interval"], m)
            counts[m][k] = counts[m].get(k, 0) + 1
    old_steady = sum(1 for c in current if c["interval"][0] <= 0 <= c["interval"][1])
    # Validation on earlier windows: label on seasons s-4..s, outcome = absolute change from that window's mean to the
    # mean of s+1..s+3. Genuinely steady programs should move less afterwards than inconclusive ones.
    later = {"steady": [], "inconclusive": [], "moving": []}
    for s in range(2018, 2023):
        for t in _fbs(ctx, s):
            pts = [(y, ctx.rating(t, y)) for y in range(s - 4, s + 1)]
            nxt = [ctx.rating(t, y) for y in range(s + 1, s + 4)]
            if any(v is None for _, v in pts) or any(v is None for v in nxt):
                continue
            k = classify_trajectory(_slope(pts)[1])
            move = abs(statistics.fmean(nxt) - statistics.fmean(v for _, v in pts))
            later["moving" if k in ("rising", "falling") else k].append(move)
    means = {k: round(statistics.fmean(v), 2) if v else None for k, v in later.items()}
    diff_ci = _boot_diff(later["inconclusive"], later["steady"]) if later["steady"] and later["inconclusive"] else None
    validated = bool(diff_ci) and diff_ci[0] > 0 and len(later["steady"]) >= MIN_GROUP
    return {
        "key": "trajectory-steadiness",
        "inputs": _inputs(catalog, ctx).summary(),
        "question": "Which 'steady' programs are demonstrably steady, and which are only statistically inconclusive?",
        "method": f"2021-2025 research-rating slope per FBS program with a 95% interval. Steady = the whole interval inside "
                  f"+/-{EQUIVALENCE_MARGIN} points per season (fixed before the run; 1.0 and 2.0 reported as sensitivity); "
                  "inconclusive = includes zero but extends beyond the margin. Validation: the same labels on five-season windows "
                  "ending 2018-2022, compared by the absolute change in mean rating over the next three seasons.",
        "protocol": _protocol("confirmatory", data="Research ratings 2014-2025 (FBS).", control="None (classification).",
                              uncertainty="Slope intervals (t, n-2 df); bootstrap for the validation difference.",
                              validation="Earlier windows with later outcomes.", leakage="Labels use only seasons up to the window end."),
        "result": {"programs": len(current), "previously_labelled_steady": old_steady,
                   "by_margin": {str(m): counts[m] for m in MARGINS},
                   "median_interval_width": round(statistics.median(c["width"] for c in current), 2) if current else None,
                   "validation": {"windows": "2014-2018 .. 2018-2022", "mean_later_change": means,
                                  "counts": {k: len(v) for k, v in later.items()},
                                  "inconclusive_minus_steady": diff_ci and round(
                                      statistics.fmean(later["inconclusive"]) - statistics.fmean(later["steady"]), 2),
                                  "interval_95": diff_ci,
                                  "sufficient": len(later["steady"]) >= MIN_GROUP,
                                  "note": f"Validation needs at least {MIN_GROUP} demonstrably steady windows; with fewer, the "
                                          "direction is reported but not treated as support."},
                   **_magnitude(f"Of {old_steady} programs previously labelled steady, "
                                f"{counts[EQUIVALENCE_MARGIN].get('steady', 0)} are demonstrably steady at +/-{EQUIVALENCE_MARGIN} "
                                f"points a season; {counts[EQUIVALENCE_MARGIN].get('inconclusive', 0)} are inconclusive.")},
        "supported": validated,
        "contradictions": [],
        "limitations": ["Five seasons give wide slope intervals; most programs cannot be shown steady at any practical margin.",
                        "The margin is a judgement about what change matters, reported with sensitivity."],
    }


# ------------------------------------------------------------------------------------------------ 3. out-of-sample contributions
def _features(r):
    o, d = r["off"], r["def"]
    need = (o.get("successRate"), d.get("successRate"), o.get("explosiveness"), d.get("explosiveness"),
            o.get("pointsPerOpportunity"), d.get("pointsPerOpportunity"))
    if None in need:
        return None
    return {"eff": o["successRate"] - d["successRate"], "exp": o["explosiveness"] - d["explosiveness"],
            "fin": o["pointsPerOpportunity"] - d["pointsPerOpportunity"]}


def _oos_r2(train, test, keys):
    b = _ols([(r["margin"], [r[k] for k in keys]) for r in train])
    pred = [b[0] + sum(bi * r[k] for bi, k in zip(b[1:], keys)) for r in test]
    ys = [r["margin"] for r in test]
    mean = statistics.fmean(r["margin"] for r in train)
    sse = sum((y - p) ** 2 for y, p in zip(ys, pred))
    sst = sum((y - mean) ** 2 for y in ys)
    return round(1 - sse / sst, 4) if sst else None, [round(x, 3) for x in b[1:]]


def out_of_sample_contributions(catalog):
    ctx = context(catalog)
    base, used = _team_rows(ctx)
    rows = []
    for r in base:
        f = _features(r)
        if f:
            rows.append({**r, **f})
    train = [r for r in rows if r["season"] <= 2020]
    test = [r for r in rows if r["season"] >= 2021]
    models = {"success_rate": ["eff"], "explosiveness": ["exp"], "both": ["eff", "exp"], "both_plus_finishing": ["eff", "exp", "fin"]}
    oos = {}
    for name, keys in models.items():
        r2, coef_train = _oos_r2(train, test, keys)
        coef_test = [round(x, 3) for x in _ols([(r["margin"], [r[k] for k in keys]) for r in test])[1:]]
        oos[name] = {"out_of_sample_r2": r2, "coefficients_2014_2020": coef_train, "coefficients_2021_2025": coef_test}
    # Standardised contribution ranking in each period (does efficiency stay ahead of explosiveness?).
    def std_betas(part):
        def z(vals):
            m, sd = statistics.fmean(vals), statistics.pstdev(vals)
            return [(v - m) / sd for v in vals]
        e, x, f = z([r["eff"] for r in part]), z([r["exp"] for r in part]), z([r["fin"] for r in part])
        b = _ols([(r["margin"], [a, c, d]) for r, a, c, d in zip(part, e, x, f)])
        return {"success_rate": round(b[1], 2), "explosiveness": round(b[2], 2), "finishing": round(b[3], 2)}
    ranking = {"2014-2020": std_betas(train), "2021-2025": std_betas(test)}
    # Forward: this season's measures against next season's margin.
    by = {(r["team"], r["season"]): r for r in rows}
    fwd = [(r, by[(r["team"], r["season"] + 1)]["margin"]) for r in rows if (r["team"], r["season"] + 1) in by]
    forward = {k: round(_corr([(r[k], m) for r, m in fwd]), 4) for k in ("eff", "exp", "fin")}
    forward["margin"] = round(_corr([(r["margin"], m) for r, m in fwd]), 4)
    keep_order = all(p["success_rate"] > p["explosiveness"] for p in ranking.values())
    holds = oos["both"]["out_of_sample_r2"] is not None and oos["both"]["out_of_sample_r2"] > 0.5 and keep_order
    return {
        "key": "out-of-sample-contributions",
        "inputs": _inputs(catalog, ctx, used).summary(),
        "question": "Do the estimated contributions of efficiency, explosiveness and finishing hold on seasons they were not fitted on?",
        "method": "Average capped margin regressed on success-rate, explosiveness and points-per-opportunity differentials fitted on "
                  "2014-2020 and scored on 2021-2025 (out-of-sample R-squared against the training mean); coefficients refitted on "
                  "2021-2025 for comparison; standardised coefficients in each period; and each measure's correlation with the "
                  "next season's margin.",
        "protocol": _protocol("confirmatory", data="Advanced unit measures (team level) and FBS results.",
                              control="All three differentials in one model.", uncertainty="Period split; forward correlations.",
                              validation="Train 2014-2020, test 2021-2025.",
                              leakage="Test seasons are not used in fitting; the forward check uses only the prior season."),
        "result": {"team_seasons": len(rows), "train": len(train), "test": len(test), "models": oos,
                   "standardised_points_per_sd": ranking, "next_season_r": forward,
                   **_magnitude(f"Fitted on 2014-2020, efficiency and explosiveness explain "
                                f"{(oos['both']['out_of_sample_r2'] or 0) * 100:.0f}% of 2021-2025 margins; success rate stays the "
                                f"larger contributor: {keep_order}. Next season, success-rate differential correlates "
                                f"{forward['eff']:.2f} with margin against {forward['exp']:.2f} for explosiveness.")},
        "supported": holds,
        "contradictions": [],
        "limitations": ["Same-season measures describe the season they come from; only the forward check is predictive.",
                        "The 2020 season is in the training period with its uneven schedules."],
    }


STUDIES = [talent_adjusted_vs_development, trajectory_steadiness, out_of_sample_contributions]
