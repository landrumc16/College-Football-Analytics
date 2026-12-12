"""Tenth-pass studies: sustainability, continuity, opponent adjustment, tactical-statistical interaction, and a controlled
challenger experiment.

1. Coaching tenure: is a program's rating change related to how long its dominant head coach has been in place (first,
   second, third, fourth-plus season), after prior rating and recruiting talent? Extends coaching-change-matched from a
   yes/no change to a dose-response on tenure.
2. Balanced versus lopsided teams: does a team whose offense and defense are similarly strong sustain its rating better
   than an equally rated team that depends on one unit? Also: which unit's efficiency persists more?
3. Opponent adjustment: offensive success rate corrected for the defenses faced, compared with the raw rate as a
   predictor of next season's rating.
4. Havoc matchups: in single games, does the difference in disruption (a defense's havoc against the opposing offense's
   havoc allowed) explain margin beyond the two teams' season ratings?
5. Preseason challenger experiment: baseline (prior rating only) against challengers adding recruiting talent and
   returning production, each fitted walk-forward on earlier seasons with an identical information cutoff (nothing
   from the season being forecast), evaluated on season ratings and on early-season game margins. No model is promoted.

Team-level aggregates only. Associations are not causal claims. The frozen prediction engines are not used or changed.
"""
from __future__ import annotations

import random
import statistics

from . import expertise
from .eighth_studies import _boot_diff, _returning
from .investigations import SEED, _ci, _corr, canonical
from .ninth_studies import MIN_ROWS, TACTICAL_LIMIT, _fbs_seasons, _r, _values
from .sixth_studies import _halves, _inputs, _magnitude, _ols, _protocol, _resid, _supported, context

CHALLENGER_LIMIT = ("Controlled research experiment only. No challenger is promoted, and the production prediction engines "
                    "are neither used nor changed.")


def _base(key, question, method, protocol, result, supported, limitations, inputs, relation, contradictions=()):
    return {"key": key, "inputs": inputs, "relation": relation, "question": question, "method": method, "protocol": protocol,
            "result": result, "supported": supported, "contradictions": list(contradictions), "limitations": limitations}


# ------------------------------------------------------------------------------------------------ 1. coaching tenure
def _tenure(coach, t, s):
    """Seasons (1, 2, 3 or 4 meaning 4+) the dominant coach of season s has held the job, or None when unknown."""
    for k in range(4):
        c = coach.get((t, s - k))
        cm = (c or {}).get("payload", {}).get("coaching", {})
        if not c or not cm.get("unambiguous_dominant_coach") or cm.get("same_dominant_coach_as_prior_season") is None:
            return 4 if k == 3 else None          # seasons s..s-k+1 continued; tenure is at least k + 1
        if not cm["same_dominant_coach_as_prior_season"]:
            return k + 1
    return 4


def coaching_tenure_dose(catalog):
    ctx = context(catalog)
    coach = ctx.tables["coaching_measure"]
    rows, used = [], []
    for (t, s), c in coach.items():
        ten = _tenure(coach, t, s)
        a, b = ctx.rating(t, s - 1), ctx.rating(t, s)
        tal, trows = ctx.talent(t, s)
        if None in (ten, a, b, tal):
            continue
        used += [c, *trows]
        rows.append({"season": s, "tenure": min(ten, 4), "prior": a, "change": b - a, "talent": tal})
    resid = _resid([(r["change"], [r["prior"], r["talent"]]) for r in rows])
    for r, e in zip(rows, resid):
        r["resid"] = e
    groups = {}
    for k in (1, 2, 3, 4):
        vals = [r["resid"] for r in rows if r["tenure"] == k]
        groups[str(k) if k < 4 else "4+"] = ({"seasons": len(vals), "mean_residual_points": round(statistics.fmean(vals), 3),
                                              "interval_95": _ci(vals, statistics.fmean)} if len(vals) >= 20 else {"seasons": len(vals)})
    pts = [(r["tenure"], r["resid"]) for r in rows]
    slope = lambda p: statistics.linear_regression([x for x, _ in p], [y for _, y in p]).slope
    effect, ci = slope(pts), _ci(pts, slope)
    halves = _halves([(r["tenure"], r["resid"], r["season"]) for r in rows], lambda x: x[2],
                     lambda p: slope([(a, b) for a, b, _ in p]))
    first, later = [r["resid"] for r in rows if r["tenure"] == 1], [r["resid"] for r in rows if r["tenure"] >= 2]
    result = {"team_seasons": len(rows), "by_tenure": groups, "slope_points_per_tenure_year": round(effect, 3), "interval_95": ci,
              "replication": halves,
              "second_plus_minus_first_points": round(statistics.fmean(later) - statistics.fmean(first), 3) if first and later else None,
              "second_plus_minus_first_interval": _boot_diff(later, first) if first and later else None,
              **_magnitude(f"Each further season of tenure goes with {effect:+.2f} rating points of change beyond what prior rating "
                           f"and talent predict; a typical season-to-season change has a standard deviation of "
                           f"{statistics.pstdev([r['change'] for r in rows]):.1f} points.")}
    return _base("coaching-tenure-dose",
                 "Does a program's rating change relate to how long its dominant head coach has been in place, given prior "
                 "rating and recruiting talent?",
                 "Tenure counted from consecutive seasons with the same unambiguous dominant coach (1, 2, 3, 4+). Rating change "
                 "is residualized on prior rating and four-class talent; residual means by tenure, a linear slope on tenure, "
                 "bootstrap intervals and halves 2015-2020 / 2021-2025.",
                 _protocol("confirmatory", data="CO coaching measures; research ratings 2014-2025; RE recruiting.",
                           control="Prior rating (regression toward the mean) and four-class talent.",
                           uncertainty="Bootstrap over team seasons.", validation="Two halves.", leakage="Completed seasons only."),
                 result, _supported(effect, ci, halves),
                 ["Association only; never a measure of any coach. Coaches are not named.",
                  "Programs that keep coaches differ in ways the controls do not capture (survivorship: struggling coaches leave).",
                  "Dominant-coach attribution is per season; tenure before the archive's first seasons is capped."],
                 _inputs(catalog, ctx, used).summary(), "extends coaching-change-matched (D-11) to tenure length")


# ------------------------------------------------------------------------------------------------ 2. balanced vs lopsided
def balanced_vs_lopsided_sustainability(catalog):
    ctx = context(catalog)
    vals, used = _values(ctx, ("off_ppa", "def_ppa"))
    pct = {}
    for s, teams in _fbs_seasons(ctx).items():
        off = {t: vals[(t, s)]["off_ppa"] for t in teams if (t, s) in vals}
        de = {t: vals[(t, s)]["def_ppa"] for t in teams if (t, s) in vals}
        for t in off:
            po = expertise.percentile(off, t, True)
            pd = expertise.percentile(de, t, False)
            if po is not None and pd is not None:
                pct[(t, s)] = (po, pd)
    rows = []
    for (t, s), (po, pd) in pct.items():
        a, b = ctx.rating(t, s), ctx.rating(t, s + 1)
        if a is not None and b is not None:
            rows.append({"season": s, "imbalance": abs(po - pd), "rating": a, "next": b, "change": b - a})
    resid = _resid([(r["change"], [r["rating"]]) for r in rows])
    for r, e in zip(rows, resid):
        r["resid"] = e
    pts = [(r["imbalance"], r["resid"]) for r in rows]
    slope = lambda p: statistics.linear_regression([x for x, _ in p], [y for _, y in p]).slope
    effect, ci = slope(pts), _ci(pts, slope)
    halves = _halves([(r["imbalance"], r["resid"], r["season"]) for r in rows], lambda x: x[2],
                     lambda p: slope([(a, b) for a, b, _ in p]))
    off_p, def_p = (_r([(v[k], vals[(t, s + 1)][k]) for (t, s), v in vals.items() if (t, s + 1) in vals]) for k in ("off_ppa", "def_ppa"))
    pairs = [(v["off_ppa"], vals[(t, s + 1)]["off_ppa"], v["def_ppa"], vals[(t, s + 1)]["def_ppa"])
             for (t, s), v in vals.items() if (t, s + 1) in vals]
    pairs = canonical(pairs)
    rng = random.Random(SEED)
    diffs = sorted(_corr([(a, b) for a, b, _, _ in d]) - _corr([(c, e) for _, _, c, e in d])
                   for d in ([pairs[rng.randrange(len(pairs))] for _ in pairs] for _ in range(400)))
    result = {"team_seasons": len(rows), "slope_points_per_percentile_gap": round(effect, 4), "interval_95": ci, "replication": halves,
              "per_50_point_gap": round(effect * 50, 2),
              "persistence": {"offense_ppa": off_p, "defense_ppa": def_p,
                              "offense_minus_defense_r_interval_95": [round(diffs[10], 3), round(diffs[389], 3)]},
              **_magnitude(f"A 50-percentile gap between units goes with {effect * 50:+.2f} rating points of next-season change "
                           f"beyond what the current rating predicts. Offensive efficiency persists at r = {off_p['r']:.2f}, "
                           f"defensive at r = {def_p['r']:.2f}.")}
    return _base("balanced-vs-lopsided-sustainability",
                 "Does a team whose offense and defense are similarly strong hold its rating better the next season than an "
                 "equally rated team that depends on one unit, and which unit's efficiency persists more?",
                 "Imbalance = absolute gap between offensive and defensive EPA-per-play national percentiles. Next-season rating "
                 "change residualized on the current rating, regressed on imbalance; year-to-year persistence of each unit with a "
                 "bootstrap interval on the difference.",
                 _protocol("exploratory", data="Advanced unit measures; research ratings.", control="Current rating.",
                           uncertainty="Bootstrap over team seasons.", validation="Two halves.",
                           leakage="Season-s measures predict season s+1 only."),
                 result, _supported(effect, ci, halves),
                 ["Unit efficiency is a team-level aggregate; the reasons for imbalance (scheme, personnel, injuries) are not observed.",
                  TACTICAL_LIMIT], _inputs(catalog, ctx, used).summary(), "new; complements indicator-persistence (ninth pass)")


# ------------------------------------------------------------------------------------------------ 3. opponent adjustment
def opponent_adjusted_success_rate(catalog):
    ctx = context(catalog)
    vals, used = _values(ctx, ("off_success_rate", "def_success_rate"))
    opps = {}
    for g in ctx.games:
        opps.setdefault((g["home"], g["season"]), []).append(g["away"])
        opps.setdefault((g["away"], g["season"]), []).append(g["home"])
    nat = {}
    for (t, s), v in vals.items():
        nat.setdefault(s, []).append(v["def_success_rate"])
    nat = {s: statistics.fmean(x) for s, x in nat.items()}
    rows = []
    for (t, s), v in vals.items():
        faced = [vals[(o, s)]["def_success_rate"] for o in opps.get((t, s), []) if (o, s) in vals]
        nxt = ctx.rating(t, s + 1)
        if len(faced) >= 6 and nxt is not None and ctx.rating(t, s) is not None:
            schedule = statistics.fmean(faced) - nat[s]
            rows.append({"season": s, "raw": v["off_success_rate"], "adj": v["off_success_rate"] - schedule, "schedule": schedule,
                         "next": nxt})
    r_raw = _corr([(r["raw"], r["next"]) for r in rows])
    r_adj = _corr([(r["adj"], r["next"]) for r in rows])
    rows = canonical(rows)
    rng = random.Random(SEED)
    diffs = sorted(_corr([(r["adj"], r["next"]) for r in d]) - _corr([(r["raw"], r["next"]) for r in d])
                   for d in ([rows[rng.randrange(len(rows))] for _ in rows] for _ in range(400)))
    ci = [round(diffs[10], 4), round(diffs[389], 4)]
    halves = _halves(rows, lambda r: r["season"],
                     lambda p: _corr([(r["adj"], r["next"]) for r in p]) - _corr([(r["raw"], r["next"]) for r in p]),
                     range(2014, 2020), range(2020, 2025))
    sched_sd = statistics.pstdev([r["schedule"] for r in rows])
    result = {"team_seasons": len(rows), "r_raw_with_next_rating": round(r_raw, 4), "r_adjusted_with_next_rating": round(r_adj, 4),
              "adjusted_minus_raw": round(r_adj - r_raw, 4), "interval_95": ci, "replication": halves,
              "schedule_effect_sd_success_rate": round(sched_sd, 4),
              **_magnitude(f"The schedule moves a team's success rate by about {sched_sd * 100:.1f} percentage points (one standard "
                           f"deviation); adjusting changes the correlation with next season's rating by {r_adj - r_raw:+.3f}.")}
    return _base("opponent-adjusted-success-rate",
                 "Does correcting offensive success rate for the defenses faced make it a better predictor of next season's "
                 "rating than the raw rate?",
                 "Adjusted rate = raw offensive success rate minus the mean defensive success rate allowed by the season's FBS "
                 "opponents (relative to the national mean). Correlations of raw and adjusted rates with next season's rating; "
                 "bootstrap interval on the difference; halves 2014-2019 / 2020-2024.",
                 _protocol("confirmatory", data="Advanced unit measures; FBS game schedules; research ratings.",
                           control="Opponent defensive quality (first-order schedule correction).",
                           uncertainty="Bootstrap over team seasons.", validation="Two halves.",
                           leakage="Season-s measures predict season s+1 only."),
                 result, _supported(r_adj - r_raw, ci, halves),
                 ["A first-order correction: opponents' defensive rates are themselves affected by their own schedules.",
                  "FCS opponents are excluded from the correction."], _inputs(catalog, ctx, used).summary(),
                 "new; tests the opponent-adjustment principle behind the indicator profiles")


# ------------------------------------------------------------------------------------------------ 4. havoc matchups
def havoc_matchup_residual(catalog):
    ctx = context(catalog)
    vals, used = _values(ctx, ("def_havoc", "off_havoc_allowed"))
    z = {}
    for s in {s for _, s in vals}:
        for k in ("def_havoc", "off_havoc_allowed"):
            xs = [v[k] for (t, ss), v in vals.items() if ss == s]
            mu, sd = statistics.fmean(xs), statistics.pstdev(xs) or 1
            for (t, ss), v in vals.items():
                if ss == s:
                    z.setdefault((t, s), {})[k] = (v[k] - mu) / sd
    rows = []
    for g in ctx.games:
        s, h, a = g["season"], g["home"], g["away"]
        rh, ra = ctx.rating(h, s), ctx.rating(a, s)
        if None in (rh, ra) or (h, s) not in z or (a, s) not in z:
            continue
        expected = rh - ra + (0 if g["neutral"] else ctx.home.get(s, 0))
        mismatch = (z[(h, s)]["def_havoc"] + z[(a, s)]["off_havoc_allowed"]) - (z[(a, s)]["def_havoc"] + z[(h, s)]["off_havoc_allowed"])
        rows.append({"season": s, "resid": max(-45, min(45, g["margin"])) - expected, "mismatch": mismatch})
    pts = [(r["mismatch"], r["resid"]) for r in rows]
    slope = lambda p: statistics.linear_regression([x for x, _ in p], [y for _, y in p]).slope
    effect, ci = slope(pts), _ci(pts, slope)
    halves = _halves([(r["mismatch"], r["resid"], r["season"]) for r in rows], lambda x: x[2],
                     lambda p: slope([(a, b) for a, b, _ in p]))
    sd = statistics.pstdev([r["mismatch"] for r in rows])
    result = {"games": len(rows), "slope_points_per_mismatch_unit": round(effect, 3), "interval_95": ci, "replication": halves,
              "points_per_sd_of_mismatch": round(effect * sd, 2),
              **_magnitude(f"One standard deviation of havoc mismatch goes with {effect * sd:+.2f} points of margin beyond the "
                           "season ratings and home field.")}
    return _base("havoc-matchup-residual",
                 "In single games, does the disruption matchup (each defense's havoc rate against the opposing offense's havoc "
                 "allowed) explain margin beyond the two teams' season ratings?",
                 "Game margin (capped at 45) minus the season-rating difference and home field; regressed on the havoc mismatch "
                 "built from within-season z-scores. Bootstrap interval over games; halves.",
                 _protocol("exploratory", data="FBS games 2014-2025; advanced unit measures; research ratings.",
                           control="Season ratings of both teams and home field.", uncertainty="Bootstrap over games.",
                           validation="Two halves.",
                           leakage="Descriptive: season ratings and havoc rates include the game itself; not a forecast."),
                 result, _supported(effect, ci, halves),
                 ["Season ratings already absorb most of what havoc measures; a residual effect is a matchup interaction, not "
                  "a forecast.", TACTICAL_LIMIT], _inputs(catalog, ctx, used).summary(),
                 "new; tactical-statistical interaction extending havoc-vs-defensive-efficiency (seventh pass)")


# ------------------------------------------------------------------------------------------------ 5. challenger experiment
MODELS = {"baseline: prior rating": ("prior",), "challenger A: + recruiting talent": ("prior", "talent"),
          "challenger B: + talent + returning production": ("prior", "talent", "returning")}
TEST_SEASONS = range(2018, 2026)
EARLY_WEEKS = 4


def _features(ctx, t, s, used):
    """Information available before season s kicks off: last season's rating, the four classes signed by then, and the
    returning-production share published in the off-season."""
    prior, (tal, trows), (ret, rrec) = ctx.rating(t, s - 1), ctx.talent(t, s), _returning(ctx, t, s)
    if None in (prior, tal, ret):
        return None
    used += [*trows, rrec]
    return {"prior": prior, "talent": tal, "returning": ret}


def preseason_challenger_experiment(catalog):
    ctx = context(catalog)
    data, used = {}, []
    for s in ctx.ratings:
        for t in ctx.ratings[s]:
            f = _features(ctx, t, s, used)
            if f:
                data[(t, s)] = {**f, "actual": ctx.rating(t, s)}
    per_season, team_err, game_err = {}, {m: [] for m in MODELS}, {m: [] for m in MODELS}
    paired = []
    for s in TEST_SEASONS:
        train = [v for (t, ss), v in data.items() if ss < s]
        test = {t: v for (t, ss), v in data.items() if ss == s}
        if len(train) < 200 or len(test) < 50:
            continue
        hfa = statistics.fmean(ctx.home[x] for x in ctx.home if x < s)
        preds = {}
        for m, keys in MODELS.items():
            fit = _ols([(v["actual"], [v[k] for k in keys]) for v in train])
            preds[m] = {t: fit[0] + sum(b * v[k] for b, k in zip(fit[1:], keys)) for t, v in test.items()}
            team_err[m] += [(preds[m][t] - v["actual"]) ** 2 for t, v in test.items()]
        games = [g for g in ctx.games if g["season"] == s and 1 <= g["week"] <= EARLY_WEEKS and g["home"] in test and g["away"] in test]
        season = {"test_teams": len(test), "early_games": len(games)}
        for m in MODELS:
            errs, right = [], 0
            for g in games:
                p = preds[m][g["home"]] - preds[m][g["away"]] + (0 if g["neutral"] else hfa)
                errs.append(abs(p - max(-45, min(45, g["margin"]))))
                right += (p > 0) == (g["margin"] > 0)
            game_err[m] += errs
            season[m] = {"team_rmse": round(statistics.fmean((preds[m][t] - v["actual"]) ** 2 for t, v in test.items()) ** 0.5, 3),
                         "game_mae": round(statistics.fmean(errs), 3) if errs else None,
                         "winner_accuracy": round(right / len(games), 4) if games else None}
        names = list(MODELS)
        for g in games:
            a = [abs(preds[m][g["home"]] - preds[m][g["away"]] + (0 if g["neutral"] else hfa) - max(-45, min(45, g["margin"])))
                 for m in names]
            paired.append((a[0] - a[1], a[0] - a[2], s))
        per_season[str(s)] = season
    pooled = {m: {"team_rmse": round(statistics.fmean(team_err[m]) ** 0.5, 3),
                  "game_mae": round(statistics.fmean(game_err[m]), 3)} for m in MODELS}
    gain_b = [b for _, b, _ in paired]
    gain_a = [a for a, _, _ in paired]
    ci_b, ci_a = _ci(gain_b, statistics.fmean), _ci(gain_a, statistics.fmean)
    effect = statistics.fmean(gain_b)
    halves = _halves(paired, lambda x: x[2], lambda p: statistics.fmean(b for _, b, _ in p), range(2018, 2022), range(2022, 2026))
    seasons_better = sum(1 for v in per_season.values()
                         if v["challenger B: + talent + returning production"]["game_mae"] is not None
                         and v["challenger B: + talent + returning production"]["game_mae"] < v["baseline: prior rating"]["game_mae"])
    result = {"test_seasons": list(per_season), "per_season": per_season, "pooled": pooled, "early_games": len(paired),
              "game_mae_gain_challenger_a": round(statistics.fmean(gain_a), 3), "interval_95_challenger_a": ci_a,
              "game_mae_gain_challenger_b": round(effect, 3), "interval_95": ci_b, "replication": halves,
              "seasons_challenger_b_better": seasons_better, "promotion": "none (not authorized)",
              **_magnitude(f"Point estimate: Challenger B's early-season absolute margin error is {effect:+.2f} points per game "
                           f"better on average (positive is better), ahead in {seasons_better} of {len(per_season)} test seasons. "
                           f"Whether this meets the registered test is stated by the study outcome, not by this estimate.")}
    return _base("preseason-challenger-experiment",
                 "Before a season starts, do recruiting talent and returning production improve a prior-rating forecast of "
                 "team strength and of early-season game margins, under an identical information cutoff?",
                 "Walk-forward over 2018-2025: for each test season, every model is fitted by least squares on all earlier "
                 "seasons only, using information available before kickoff (prior season rating; four signing classes through "
                 "the current one; off-season returning-production share). Evaluated on that season's final ratings (RMSE) and "
                 f"on weeks 1-{EARLY_WEEKS} game margins (MAE, winner accuracy) with home field from earlier seasons. Paired "
                 "bootstrap interval on the per-game error difference; halves 2018-2021 / 2022-2025.",
                 _protocol("confirmatory", data="Research ratings 2014-2025; RE recruiting; returning production; FBS games.",
                           control="Identical training seasons, test games, home-field value and information cutoff for every model.",
                           uncertainty="Paired bootstrap over test games.", validation="Walk-forward; two halves of test seasons.",
                           leakage="Features exclude anything observed in the test season; final ratings are outcomes only."),
                 result, _supported(effect, ci_b, halves),
                 [CHALLENGER_LIMIT, "Research ratings are this project's season-end strength measure, not the production engine's.",
                  f"Returning production first allows a test season in {min(per_season) if per_season else 'none'}; the replication "
                  "halves were fixed before the run, so the first half holds fewer test seasons.",
                  "Returning production is a provider aggregate; transfers arriving after its publication are not included."],
                 _inputs(catalog, ctx, used).summary(),
                 "new; challenger-framework experiment (identical cutoffs, walk-forward); no promotion")


STUDIES = [coaching_tenure_dose, balanced_vs_lopsided_sustainability, opponent_adjusted_success_rate, havoc_matchup_residual,
           preseason_challenger_experiment]
