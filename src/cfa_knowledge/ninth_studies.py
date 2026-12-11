"""Ninth-pass studies: connecting football concepts to the statistics that can and cannot reflect them.

1. Run-defense indicators: how front-seven disruption, defensive success rate and rushing yards allowed relate, and
   whether each persists from one season to the next.
2. Pass-protection patterns: sacks allowed against disruption allowed and passing efficiency.
3. Offensive efficiency and defensive workload: does an efficient offense reduce the snaps its defense must play, and
   does that workload relate to defensive efficiency once the defense's own quality is held fixed?
4. Indicator persistence and predictive value: every catalog indicator's year-to-year correlation and its correlation
   with next season's average margin (which measures are stable traits and which are noise).
5. Returning production by unit: do passing, rushing and receiving shares predict the change in the matching unit?
6. Blue-chip ratio versus the internal four-class measure: how closely do the two talent measures agree, and which
   predicts season ratings better?

Team-level aggregates only. Statistical indicators are associations; they are never presented as verified tactical
observations, and nothing here changes the frozen prediction engine.
"""
from __future__ import annotations

import random
import statistics

from . import expertise
from .investigations import SEED, _corr, canonical
from .seventh_studies import _team_rows
from .sixth_studies import _inputs, _magnitude, _ols, _protocol, _r2, context

BOOT = 400
MIN_ROWS = 60
TACTICAL_LIMIT = ("These are team-season statistical indicators. They are consistent with, but do not show, the schemes, "
                  "techniques or decisions described in the expertise departments; those would need charting or film.")


def _boot_r(pairs, n=BOOT):
    pairs = canonical(pairs)
    rng = random.Random(SEED)
    m = len(pairs)
    draws = sorted(_corr([pairs[rng.randrange(m)] for _ in range(m)]) for _ in range(n))
    return [round(draws[int(0.025 * n)], 3), round(draws[int(0.975 * n) - 1], 3)]


def _r(pairs):
    return {"r": round(_corr(pairs), 3), "interval_95": _boot_r(pairs), "pairs": len(pairs)} if len(pairs) >= MIN_ROWS else None


def _fbs_seasons(ctx):
    by = {}
    for (t, s) in ctx.tables["membership"]:
        by.setdefault(s, set()).add(t)
    return by


def _values(ctx, keys):
    """{(team, season): {key: value}} for FBS team seasons that have every requested indicator."""
    out, used = {}, []
    for s, teams in _fbs_seasons(ctx).items():
        for t in teams:
            vals = {k: expertise.indicator(ctx, k, t, s) for k in keys}
            if all(v is not None for v in vals.values()):
                out[(t, s)] = vals
                for table in {expertise.INDICATORS[k]["table"] for k in keys}:
                    if table != "recruiting_class_snapshot" and ctx.tables[table].get((t, s)):
                        used.append(ctx.tables[table][(t, s)])
    return out, used


def _persistence(vals, key):
    return _r([(v[key], vals[(t, s + 1)][key]) for (t, s), v in vals.items() if (t, s + 1) in vals])


def _base(key, question, method, data, control, result, supported, limitations, inputs, contradictions=()):
    return {"key": key, "inputs": inputs, "question": question, "method": method,
            "protocol": _protocol("exploratory", data=data, control=control,
                                  uncertainty="Bootstrap intervals over team seasons (400 resamples).",
                                  validation="Year-to-year pairs use consecutive seasons of the same program.",
                                  leakage="Same-season measures describe the season; only next-season pairs are predictive."),
            "result": result, "supported": supported, "contradictions": list(contradictions),
            "limitations": [*limitations, TACTICAL_LIMIT]}


# ------------------------------------------------------------------------------------------------ 1. run defense
def run_defense_indicators(catalog):
    ctx = context(catalog)
    keys = ("def_havoc_front_seven", "def_success_rate", "rush_ypc_allowed", "tfl_per_game")
    vals, used = _values(ctx, keys)
    rows = list(vals.values())
    pair = lambda a, b: _r([(v[a], v[b]) for v in rows])
    result = {"team_seasons": len(rows),
              "front_seven_havoc_vs_rush_ypc_allowed": pair("def_havoc_front_seven", "rush_ypc_allowed"),
              "front_seven_havoc_vs_defensive_success_rate": pair("def_havoc_front_seven", "def_success_rate"),
              "tfl_per_game_vs_rush_ypc_allowed": pair("tfl_per_game", "rush_ypc_allowed"),
              "defensive_success_rate_vs_rush_ypc_allowed": pair("def_success_rate", "rush_ypc_allowed"),
              "persistence": {k: _persistence(vals, k) for k in keys}}
    h = result["front_seven_havoc_vs_rush_ypc_allowed"]
    supported = bool(h) and h["interval_95"][1] < 0
    p = result["persistence"]
    result.update(_magnitude(
        f"Front-seven havoc correlates {h['r']:+.2f} with rushing yards per carry allowed; year to year, rushing yards per carry "
        f"allowed persists at r = {p['rush_ypc_allowed']['r']:.2f} and front-seven havoc at r = {p['def_havoc_front_seven']['r']:.2f}."))
    return _base("run-defense-indicators",
                 "Do defenses that disrupt more in the front seven allow fewer rushing yards per carry, and which run-defense "
                 "indicators persist from season to season?",
                 "Pearson correlations across FBS team seasons between front-seven havoc rate, tackles for loss per game, "
                 "defensive success rate allowed and rushing yards per carry allowed; year-to-year correlation of each.",
                 "Advanced unit measures and team season statistics.", "None (bivariate associations).", result, supported,
                 ["Rushing yards per carry includes sacks under college statistics rules, which ties it to pass rush.",
                  "Havoc counts tackles for loss and forced fumbles together; run fits and gap discipline are not observed."],
                 _inputs(catalog, ctx, used).summary())


# ------------------------------------------------------------------------------------------------ 2. pass protection
def pass_protection_patterns(catalog):
    ctx = context(catalog)
    keys = ("sack_rate_allowed", "off_havoc_allowed", "pass_ypa", "interception_rate_thrown", "off_success_rate")
    vals, used = _values(ctx, keys)
    rows = list(vals.values())
    pair = lambda a, b: _r([(v[a], v[b]) for v in rows])
    result = {"team_seasons": len(rows),
              "sack_rate_allowed_vs_havoc_allowed": pair("sack_rate_allowed", "off_havoc_allowed"),
              "sack_rate_allowed_vs_pass_ypa": pair("sack_rate_allowed", "pass_ypa"),
              "sack_rate_allowed_vs_interception_rate": pair("sack_rate_allowed", "interception_rate_thrown"),
              "sack_rate_allowed_vs_offensive_success_rate": pair("sack_rate_allowed", "off_success_rate"),
              "persistence": {k: _persistence(vals, k) for k in keys}}
    a, b = result["sack_rate_allowed_vs_pass_ypa"], result["persistence"]["sack_rate_allowed"]
    supported = bool(a) and a["interval_95"][1] < 0
    result.update(_magnitude(f"Sack rate allowed correlates {a['r']:+.2f} with net yards per pass attempt and persists year to "
                             f"year at r = {b['r']:.2f}."))
    return _base("pass-protection-patterns",
                 "Do offenses that allow more sacks also allow more disruption and pass less efficiently, and is sack rate a "
                 "stable offensive trait?",
                 "Correlations across FBS team seasons between sacks allowed per pass attempt, havoc allowed, net yards per "
                 "attempt, interception rate and offensive success rate; year-to-year persistence.",
                 "Team season statistics and advanced unit measures.", "None (bivariate associations).", result, supported,
                 ["Net passing yards subtract sack yardage, which builds part of the association in.",
                  "Sacks reflect the quarterback's time to throw and receivers' separation as much as the offensive line; "
                  "pressure rate and time to throw are not in the catalog."],
                 _inputs(catalog, ctx, used).summary())


# ------------------------------------------------------------------------------------------------ 3. workload
def offense_efficiency_and_defensive_workload(catalog):
    ctx = context(catalog)
    keys = ("off_success_rate", "possession_share", "defensive_plays_per_game", "def_success_rate", "offensive_plays_per_game")
    vals, used = _values(ctx, keys)
    rows = list(vals.values())
    pair = lambda a, b: _r([(v[a], v[b]) for v in rows])
    # Holding defensive quality fixed: does workload add to explaining next season's defensive success rate? Same-season
    # partial association: defensive success rate on workload with offensive efficiency as a control.
    fit = _ols([(v["def_success_rate"], [v["defensive_plays_per_game"], v["off_success_rate"]]) for v in rows])
    nxt = [(v, vals[(t, s + 1)]) for (t, s), v in vals.items() if (t, s + 1) in vals]
    carry = _ols([(b["def_success_rate"], [a["def_success_rate"], a["defensive_plays_per_game"]]) for a, b in nxt]) if len(nxt) > MIN_ROWS else None
    result = {"team_seasons": len(rows),
              "offensive_success_vs_possession_share": pair("off_success_rate", "possession_share"),
              "offensive_success_vs_defensive_plays_per_game": pair("off_success_rate", "defensive_plays_per_game"),
              "offensive_tempo_vs_defensive_plays_per_game": pair("offensive_plays_per_game", "defensive_plays_per_game"),
              "defensive_plays_vs_defensive_success_rate": pair("defensive_plays_per_game", "def_success_rate"),
              "same_season_model": {"success_rate_per_extra_defensive_play": round(fit[1], 5),
                                    "controlling": "offensive success rate", "r2": round(_r2(
                                        [(v["def_success_rate"], [v["defensive_plays_per_game"], v["off_success_rate"]]) for v in rows]), 4)},
              "next_season_model": None if carry is None else {"pairs": len(nxt), "prior_defensive_success": round(carry[1], 4),
                                                              "per_prior_defensive_play": round(carry[2], 5)}}
    w = result["offensive_success_vs_defensive_plays_per_game"]
    # Practical threshold fixed before the run: an association weaker than |r| = 0.2 is reported as not supported.
    supported = bool(w) and w["interval_95"][1] < 0 and w["r"] <= -0.2
    result.update(_magnitude(f"Offensive success rate correlates {w['r']:+.2f} with the plays the defense faces per game; "
                             f"offensive tempo correlates {result['offensive_tempo_vs_defensive_plays_per_game']['r']:+.2f}."))
    return _base("offense-efficiency-and-defensive-workload",
                 "Do efficient offenses reduce the number of plays their defense faces, and does defensive workload relate to "
                 "defensive efficiency after offensive efficiency is held fixed?",
                 "Correlations across FBS team seasons; least squares of defensive success rate on defensive plays per game with "
                 "offensive success rate as a control; next-season defensive success on prior success and prior workload.",
                 "Advanced unit measures and team season statistics.", "Offensive success rate; prior defensive success rate.",
                 result, supported,
                 ["Plays per game mix pace, efficiency and turnovers; the catalog does not separate them.",
                  "A defense that allows long drives faces more plays, so workload is partly a result of defensive quality."],
                 _inputs(catalog, ctx, used).summary())


# ------------------------------------------------------------------------------------------------ 4. persistence
def indicator_persistence(catalog):
    ctx = context(catalog)
    teams = _fbs_seasons(ctx)
    margin = {(t, s): statistics.fmean(m) for (t, s), m in ctx.raw_margin.items() if len(m) >= 6}
    table = []
    for key, spec in expertise.INDICATORS.items():
        vals = {}
        for s, ts in teams.items():
            for t in ts:
                v = expertise.indicator(ctx, key, t, s)
                if v is not None:
                    vals[(t, s)] = v
        yoy = [(v, vals[(t, s + 1)]) for (t, s), v in vals.items() if (t, s + 1) in vals]
        fwd = [(v, margin[(t, s + 1)]) for (t, s), v in vals.items() if (t, s + 1) in margin]
        same = [(v, margin[(t, s)]) for (t, s), v in vals.items() if (t, s) in margin]
        if len(yoy) < MIN_ROWS:
            table.append({"indicator": key, "label": spec["label"], "team_seasons": len(vals), "status": "too few pairs"})
            continue
        sign = 1 if spec["higher_is_better"] else -1
        table.append({"indicator": key, "label": spec["label"], "team_seasons": len(vals), "pairs": len(yoy),
                      "year_to_year_r": round(_corr(yoy), 3),
                      "same_season_margin_r": round(sign * _corr(same), 3) if len(same) >= MIN_ROWS else None,
                      "next_season_margin_r": round(sign * _corr(fwd), 3) if len(fwd) >= MIN_ROWS else None})
    for r in table:
        if r["indicator"] == "four_class_talent":
            r["caution"] = "Consecutive seasons share three of the four recruiting classes, so this persistence is mostly mechanical."
    ranked = [r for r in table if "year_to_year_r" in r]
    stable = sorted((r for r in ranked if r["year_to_year_r"] >= 0.5 and "caution" not in r), key=lambda r: -r["year_to_year_r"])
    noisy = sorted((r for r in ranked if r["year_to_year_r"] < 0.25), key=lambda r: r["year_to_year_r"])
    predictive = sorted((r for r in ranked if (r["next_season_margin_r"] or 0) >= 0.3), key=lambda r: -r["next_season_margin_r"])
    result = {"indicators": table, "stable_traits": [r["indicator"] for r in stable], "mostly_noise": [r["indicator"] for r in noisy],
              "predictive_of_next_margin": [r["indicator"] for r in predictive],
              **_magnitude(f"{len(stable)} of {len(ranked)} indicators persist at r >= 0.5 year to year; {len(noisy)} persist below "
                           f"0.25; {len(predictive)} correlate at 0.3 or more (oriented) with next season's margin.")}
    return _base("indicator-persistence",
                 "Which team-level indicators behave like stable traits and which like single-season noise, and which carry "
                 "information about next season's results?",
                 "For every indicator in the expertise registry: correlation between consecutive seasons of the same program, "
                 "and correlation (oriented so positive means good) with the same and the next season's capped average margin.",
                 "Every indicator the catalog holds.", "None.", result, bool(stable),
                 ["Persistence mixes program quality with roster continuity; coaching changes and transfers are not separated.",
                  "Correlations with margin are not causal and do not adjust for schedule."],
                 _inputs(catalog, ctx, []).summary())


# ------------------------------------------------------------------------------------------------ 5. returning production
def returning_production_by_unit(catalog):
    ctx = context(catalog)
    pairs = {"returning_passing": "pass_ypa", "returning_rushing": "rush_ypc", "returning_receiving": "pass_ypa",
             "returning_production": "off_success_rate"}
    out, used = {}, []
    for share, measure in pairs.items():
        rows = []
        for s, teams in _fbs_seasons(ctx).items():
            for t in teams:
                rp, now, before = (expertise.indicator(ctx, share, t, s), expertise.indicator(ctx, measure, t, s),
                                   expertise.indicator(ctx, measure, t, s - 1))
                if None not in (rp, now, before):
                    rows.append((rp, now - before, before))
                    rec = ctx.tables["development_measure"].get((t, s))
                    if rec:
                        used.append(rec)
        if len(rows) < MIN_ROWS:
            out[f"{share}->{measure}"] = None
            continue
        fit = _ols([(d, [rp, b]) for rp, d, b in rows])
        out[f"{share}->{measure}"] = {"team_seasons": len(rows), "change_r": _r([(rp, d) for rp, d, _ in rows]),
                                      "per_full_share_controlling_prior_level": round(fit[1], 4)}
    hits = [k for k, v in out.items() if v and v["change_r"]["interval_95"][0] > 0]
    result = {"pairs": out, "unit_shares_with_positive_interval": hits,
              **_magnitude(f"{len(hits)} of {len(out)} unit returning-production shares have a change correlation whose interval "
                           "excludes zero.")}
    return _base("returning-production-by-unit",
                 "Does returning passing, rushing or receiving production predict improvement in the matching unit's efficiency?",
                 "For each share, the change in the matching measure from the prior season, correlated with the share and fitted "
                 "with the prior level as a control (regression toward the mean).",
                 "Team-level returning production and season statistics.", "Prior-season level of the measure.", result,
                 bool(hits), ["Returning production is the provider's share of predicted points added; it does not identify "
                              "which players returned or how they developed."],
                 _inputs(catalog, ctx, used).summary())


# ------------------------------------------------------------------------------------------------ 6. blue chip vs four-class
def blue_chip_vs_four_class(catalog):
    ctx = context(catalog)
    rec = ctx.tables["recruiting_class_snapshot"]

    def ratio(t, s):
        rows = [rec.get((t, y)) for y in range(s - 3, s + 1)]
        if any(r is None for r in rows):
            return None
        parts = [(r["payload"]["recruiting"].get("blue_chip_share"), r["payload"]["recruiting"].get("star_rated") or 0) for r in rows]
        if any(b is None for b, _ in parts) or not sum(n for _, n in parts):
            return None
        return sum(b * n for b, n in parts) / sum(n for _, n in parts)

    rows, used = [], []
    for s in sorted(ctx.ratings):
        for t, rating in ctx.ratings[s].items():
            b, (tal, recs) = ratio(t, s), ctx.talent(t, s)
            if b is not None and tal is not None:
                rows.append({"team": t, "season": s, "ratio": b, "talent": tal, "rating": rating,
                             "next": ctx.rating(t, s + 1)})
                used += recs

    def ranks(xs):
        order = sorted(range(len(xs)), key=lambda i: xs[i])
        out = [0.0] * len(xs)
        for r, i in enumerate(order):
            out[i] = r
        return out
    rb, rt = ranks([r["ratio"] for r in rows]), ranks([r["talent"] for r in rows])
    nxt = [r for r in rows if r["next"] is not None]
    fit = lambda k, part, y: round(_r2([(r[y], [r[k]]) for r in part]), 4)
    both = round(_r2([(r["rating"], [r["ratio"], r["talent"]]) for r in rows]), 4)
    result = {"team_seasons": len(rows), "pearson": _r([(r["ratio"], r["talent"]) for r in rows]),
              "spearman": round(_corr(list(zip(rb, rt))), 3),
              "same_season_rating_r2": {"blue_chip_ratio": fit("ratio", rows, "rating"), "four_class_talent": fit("talent", rows, "rating"),
                                        "both": both},
              "next_season_rating_r2": {"blue_chip_ratio": fit("ratio", nxt, "next"), "four_class_talent": fit("talent", nxt, "next")},
              "above_50pct": sum(1 for r in rows if r["ratio"] >= 0.5),
              "published_reference": "The public Blue-Chip Ratio uses the 247 Composite on current rosters; this catalog holds "
                                     "247Sports in-house ratings for signed classes. The seventh-pass study lists the published "
                                     "figures checked for champions."}
    s2 = result["same_season_rating_r2"]
    result.update(_magnitude(f"The two measures agree at Spearman {result['spearman']:.2f}; four-class talent explains "
                             f"{s2['four_class_talent'] * 100:.0f}% of season ratings against {s2['blue_chip_ratio'] * 100:.0f}% for "
                             f"the blue-chip ratio, and {s2['both'] * 100:.0f}% together."))
    return _base("blue-chip-vs-four-class",
                 "How closely does the class-based blue-chip ratio agree with the internal four-class talent measure, and which "
                 "explains season ratings better?",
                 "Team seasons with all four classes filed: Pearson and rank correlation between the two measures; variance in "
                 "research season ratings (same and next season) explained by each and by both.",
                 "Recruiting class snapshots and research season ratings.", "Each measure alone, then both.", result,
                 result["spearman"] >= 0.8,
                 ["The blue-chip ratio is a threshold heuristic about elite concentration; the four-class measure averages every "
                  "rated signee, so they answer different questions.",
                  "Transfers are absent from both measures."],
                 _inputs(catalog, ctx, used).summary())


STUDIES = [run_defense_indicators, pass_protection_patterns, offense_efficiency_and_defensive_workload, indicator_persistence,
           returning_production_by_unit, blue_chip_vs_four_class]
