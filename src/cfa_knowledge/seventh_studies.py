"""Seventh-pass studies: publicly stated football principles tested against the retained team-season record.

Each study names the public principle (a public-knowledge entry or a library hypothesis) it tests, reuses the shared
2014-2025 context (season ratings, capped game margins, team-season tables) and reports effect sizes with bootstrap
intervals and a two-halves replication. Results inform; they never change a public entry's status or the frozen
prediction engine. Team-level aggregates only; no player is named or evaluated.
"""
from __future__ import annotations

import random
import statistics
from collections import defaultdict

from .investigations import SEED, _ci, _corr, canonical
from .sixth_studies import _halves, _inputs, _magnitude, _ols, _protocol, _r2, _supported, context

PRINCIPLES = {
    "efficiency-vs-explosiveness": {"entry": "pk/success-rate", "concept": "hypothesis/explosives-and-wins",
                                    "principle": "Efficiency (success rate) and explosiveness both drive results; public analysts "
                                                 "rank efficiency first among the 'five factors'."},
    "havoc-vs-defensive-efficiency": {"entry": "pk/havoc", "concept": "metric/havoc",
                                      "principle": "Defenses that create more disruptive plays (havoc) allow less per play."},
    "tempo-defense-interaction": {"entry": "pk/new/plays-per-game", "concept": "interaction/tempo-vs-substitution",
                                  "principle": "A fast offense adds plays to both sides of the ball, so its own defense looks worse "
                                               "per game than per play."},
    "finishing-drives": {"entry": None, "concept": "metric/points-per-drive",
                         "principle": "Turning scoring opportunities into touchdowns (points per opportunity) matters beyond "
                                      "play-by-play efficiency."},
    "blue-chip-ratio-threshold": {"entry": "pk/blue-chip-ratio", "concept": "hypothesis/recruiting-and-wins",
                                  "principle": "National champions sign at least half of their four most recent classes as "
                                               "four- or five-star recruits (blue-chip ratio of 50% or more)."},
}


def _unit(r):
    a = r["payload"]["advanced"]
    return a.get("offense") or {}, a.get("defense") or {}


def _team_rows(ctx):
    """Team seasons with advanced unit measures and a capped average game margin."""
    rows, used = [], []
    for (t, s), r in ctx.tables["derived_metric"].items():
        margins = ctx.raw_margin.get((t, s))
        if not margins or len(margins) < 6:
            continue
        off, de = _unit(r)
        rows.append({"team": t, "season": s, "margin": statistics.fmean(margins), "off": off, "def": de, "games": len(margins)})
        used.append(r)
    return rows, used


def _std(values):
    m, sd = statistics.fmean(values), statistics.pstdev(values)
    return [(v - m) / sd if sd else 0.0 for v in values]


def _boot(rows, stat, n=400):
    rows = canonical(rows)
    rng = random.Random(SEED)
    draws = sorted(stat([rows[rng.randrange(len(rows))] for _ in rows]) for _ in range(n))
    return [round(draws[int(0.025 * n)], 4), round(draws[int(0.975 * n) - 1], 4)]


def efficiency_vs_explosiveness(catalog):
    ctx = context(catalog)
    rows, used = _team_rows(ctx)
    rows = [r for r in rows if None not in (r["off"].get("successRate"), r["def"].get("successRate"),
                                            r["off"].get("explosiveness"), r["def"].get("explosiveness"))]
    for r in rows:
        r["eff"] = r["off"]["successRate"] - r["def"]["successRate"]
        r["exp"] = r["off"]["explosiveness"] - r["def"]["explosiveness"]

    def betas(part):
        e, x, y = _std([r["eff"] for r in part]), _std([r["exp"] for r in part]), [r["margin"] for r in part]
        b = _ols([(yy, [ee, xx]) for yy, ee, xx in zip(y, e, x)])
        return b[1], b[2]

    b_eff, b_exp = betas(rows)
    diff = lambda part: (lambda b: b[0] - b[1])(betas(part))
    ci = _boot(rows, diff)
    halves = _halves(rows, lambda r: r["season"], diff)
    r_eff = _corr([(r["eff"], r["margin"]) for r in rows])
    r_exp = _corr([(r["exp"], r["margin"]) for r in rows])
    both = _r2([(r["margin"], [r["eff"], r["exp"]]) for r in rows])
    return {
        "key": "efficiency-vs-explosiveness", "principle": PRINCIPLES["efficiency-vs-explosiveness"],
        "inputs": _inputs(catalog, ctx, used).summary(),
        "question": "Does the success-rate differential explain more of a team's average margin than the explosiveness differential?",
        "method": "Team seasons 2014-2025 with provider unit measures. Average capped game margin regressed on standardized "
                  "success-rate differential (offense minus defense allowed) and explosiveness differential; the effect is the "
                  "difference between the two standardized coefficients (points of margin per standard deviation).",
        "protocol": _protocol("confirmatory", data="Advanced unit measures (team level) and FBS game results.",
                              control="Both differentials in one regression.", uncertainty="Bootstrap over team seasons.",
                              validation="Two halves (2014-2020, 2021-2025).",
                              leakage="Descriptive, same-season; not a forecast."),
        "result": {"team_seasons": len(rows), "points_per_sd_success_rate": round(b_eff, 3),
                   "points_per_sd_explosiveness": round(b_exp, 3), "difference": round(b_eff - b_exp, 3),
                   "interval_95": ci, "replication": halves, "r_success_rate": round(r_eff, 4),
                   "r_explosiveness": round(r_exp, 4), "r2_both": round(both, 4),
                   **_magnitude(f"One standard deviation of success-rate differential is worth {b_eff:.1f} points of average margin, "
                                f"against {b_exp:.1f} for explosiveness.")},
        "supported": _supported(b_eff - b_exp, ci, halves),
        "contradictions": [],
        "limitations": ["Provider explosiveness is the average value of successful plays, not a count of long gains.",
                        "Same-season description: both measures and the margin come from the same games."],
    }


def havoc_vs_defensive_efficiency(catalog):
    ctx = context(catalog)
    rows, used = _team_rows(ctx)
    rows = [r for r in rows if (r["def"].get("havoc") or {}).get("total") is not None and r["def"].get("ppa") is not None]
    pairs = [((r["def"]["havoc"]["total"]), r["def"]["ppa"], r["season"]) for r in rows]
    stat = lambda p: _corr([(a, b) for a, b, _ in p])
    effect, ci = stat(pairs), _ci(pairs, stat)
    halves = _halves(pairs, lambda p: p[2], stat)
    by = {(r["team"], r["season"]): r["def"]["havoc"]["total"] for r in rows}
    persist = [(v, by[(t, s + 1)]) for (t, s), v in by.items() if (t, s + 1) in by]
    slope = statistics.linear_regression([a for a, *_ in pairs], [b for _, b, _ in pairs]).slope
    return {
        "key": "havoc-vs-defensive-efficiency", "principle": PRINCIPLES["havoc-vs-defensive-efficiency"],
        "inputs": _inputs(catalog, ctx, used).summary(),
        "question": "Do defenses with a higher havoc rate allow fewer expected points per play?",
        "method": "Correlation of a defense's total havoc rate with its predicted points added allowed per play, team seasons "
                  "2014-2025; bootstrap interval; two halves; year-to-year persistence of havoc rate.",
        "protocol": _protocol("confirmatory", data="Advanced unit measures (team level).", control="None (descriptive association).",
                              uncertainty="Bootstrap over team seasons.", validation="Two halves.", leakage="Same-season description."),
        "result": {"team_seasons": len(pairs), "r": round(effect, 4), "interval_95": ci, "replication": halves,
                   "ppa_allowed_per_1pt_havoc": round(slope / 100, 4), "havoc_year_to_year_r": round(_corr(persist), 4),
                   "havoc_pairs": len(persist),
                   **_magnitude(f"Each additional percentage point of havoc goes with {slope / 100:+.3f} expected points per play allowed.")},
        # Expected direction is negative: more havoc, less allowed.
        "supported": _supported(-effect, [-ci[1], -ci[0]], {k: {**v, "estimate": -v["estimate"] if v["estimate"] is not None else None}
                                                            for k, v in halves.items()}),
        "contradictions": [],
        "limitations": ["Havoc includes takeaways and sacks, which also lower expected points allowed directly; the association is "
                        "partly definitional."],
    }


def tempo_defense_interaction(catalog):
    ctx = context(catalog)
    rows, used = _team_rows(ctx)
    stats = ctx.tables["season_stat"]
    out = []
    for r in rows:
        st = stats.get((r["team"], r["season"]))
        if not st:
            continue
        s = st["payload"]["statistics"]
        games, op, dp = s.get("games"), r["off"].get("plays"), r["def"].get("plays")
        if not games or not op or not dp or s.get("totalYardsOpponent") is None:
            continue
        used.append(st)
        out.append({"season": r["season"], "off_ppg": op / games, "def_ppg": dp / games,
                    "def_ypg": s["totalYardsOpponent"] / games, "def_ypp": s["totalYardsOpponent"] / dp, "def_ppa": r["def"].get("ppa")})
    stat_g = lambda p: _corr([(x["off_ppg"], x["def_ypg"]) for x in p])
    stat_p = lambda p: _corr([(x["off_ppg"], x["def_ypp"]) for x in p])
    per_game, per_play = stat_g(out), stat_p(out)
    gap = lambda p: stat_g(p) - stat_p(p)
    ci = _ci(out, gap)
    halves = _halves(out, lambda x: x["season"], gap)
    return {
        "key": "tempo-defense-interaction", "principle": PRINCIPLES["tempo-defense-interaction"],
        "inputs": _inputs(catalog, ctx, used).summary(),
        "question": "Does a faster offense make its own defense look worse per game than per play?",
        "method": "Offensive plays per game against the same team's defensive plays per game, yards allowed per game and yards "
                  "allowed per play (team seasons 2014-2025). The effect is the per-game correlation minus the per-play "
                  "correlation; bootstrap interval; two halves.",
        "protocol": _protocol("confirmatory", data="Advanced unit measures and season statistics (team level).",
                              control="Per-play normalization.", uncertainty="Bootstrap over team seasons.", validation="Two halves.",
                              leakage="Same-season description."),
        "result": {"team_seasons": len(out), "r_offense_plays_vs_defense_plays": round(_corr([(x["off_ppg"], x["def_ppg"]) for x in out]), 4),
                   "r_offense_plays_vs_yards_allowed_per_game": round(per_game, 4),
                   "r_offense_plays_vs_yards_allowed_per_play": round(per_play, 4),
                   "difference": round(per_game - per_play, 4), "interval_95": ci, "replication": halves,
                   **_magnitude(f"Offensive pace correlates {per_game:+.2f} with yards allowed per game but {per_play:+.2f} per play.")},
        "supported": _supported(per_game - per_play, ci, halves),
        "contradictions": [],
        "limitations": ["Plays per game also rise with the opponent's pace and with game script (trailing teams pass more).",
                        "Season statistics count all plays, including garbage time."],
    }


def finishing_drives(catalog):
    ctx = context(catalog)
    rows, used = _team_rows(ctx)
    rows = [r for r in rows if None not in (r["off"].get("successRate"), r["def"].get("successRate"),
                                            r["off"].get("pointsPerOpportunity"), r["def"].get("pointsPerOpportunity"))]
    for r in rows:
        r["eff"] = r["off"]["successRate"] - r["def"]["successRate"]
        r["fin"] = r["off"]["pointsPerOpportunity"] - r["def"]["pointsPerOpportunity"]
    base = [(r["margin"], [r["eff"]]) for r in rows]
    full = [(r["margin"], [r["eff"], r["fin"]]) for r in rows]
    gain = _r2(full) - _r2(base)
    coef = lambda part: _ols([(r["margin"], [r["eff"], r["fin"]]) for r in part])[2]
    effect = coef(rows)
    ci = _boot(rows, coef)
    halves = _halves(rows, lambda r: r["season"], coef)
    return {
        "key": "finishing-drives", "principle": PRINCIPLES["finishing-drives"], "inputs": _inputs(catalog, ctx, used).summary(),
        "question": "Does the points-per-opportunity differential add to average margin beyond the success-rate differential?",
        "method": "Average capped margin regressed on success-rate differential, then with points-per-opportunity differential "
                  "(points per trip inside the opponent's 40) added; coefficient with bootstrap interval, added R-squared, two halves.",
        "protocol": _protocol("confirmatory", data="Advanced unit measures (team level).", control="Success-rate differential.",
                              uncertainty="Bootstrap over team seasons.", validation="Two halves.", leakage="Same-season description."),
        "result": {"team_seasons": len(rows), "points_per_1pt_per_opportunity": round(effect, 3), "interval_95": ci,
                   "replication": halves, "r2_success_only": round(_r2(base), 4), "r2_added": round(gain, 4),
                   **_magnitude(f"One more point per scoring opportunity (net) goes with {effect:.1f} points of average margin at "
                                "equal success rate.")},
        "supported": _supported(effect, ci, halves),
        "contradictions": [],
        "limitations": ["Finishing and efficiency share plays; the split is descriptive, not causal."],
    }


def _champions(ctx_catalog):
    """Winner of each season's last completed FBS-vs-FBS postseason game (the CFP final from 2014)."""
    last = {}
    for g in ctx_catalog.current(["game"]):
        p = g["payload"]
        if (p.get("season_type") == "postseason" and p.get("completed") and p.get("home_division") == "FBS"
                and p.get("away_division") == "FBS" and p.get("home_score") is not None and p.get("start_date")):
            if p["season"] not in last or p["start_date"] > last[p["season"]][0]["start_date"]:
                last[p["season"]] = (p, g)
    out = {}
    for s, (p, g) in last.items():
        win = p["home_id"] if p["home_score"] > p["away_score"] else p["away_id"]
        out[s] = {"team_id": win, "team": p["home"] if win == p["home_id"] else p["away"], "record": g}
    return out


# Published roster-based Blue-Chip Ratio figures for champions (247 Composite four- and five-star share of the roster, as the
# metric's author publishes it). Used only to check our class-based measure; a champion below 50% in our record counts as a
# confirmed contradiction only when the published figure is also below 50%.
PUBLIC_BLUE_CHIP = [
    {"team": "Michigan", "season": 2023, "public_ratio": 0.54, "publisher": "CBS Sports",
     "url": "https://www.cbssports.com/college-football/news/blue-chip-ratio-2024-these-16-college-football-teams-can-actually-win-the-national-championship",
     "note": "On3 puts the 2019-23 signing classes at 67 of 119 (56.3%)."},
    {"team": "Ohio State", "season": 2024, "public_ratio": 0.90, "publisher": "CBS Sports",
     "url": "https://www.cbssports.com/college-football/news/blue-chip-ratio-2025-these-18-college-football-teams-can-actually-win-the-national-championship",
     "note": "Described as the highest ratio in the metric's history."},
    {"team": "Indiana", "season": 2025, "public_ratio": 0.08, "publisher": "CBS Sports",
     "url": "https://picks-s1.cbssports.com/college-football/news/indiana-wins-national-championship-curt-cignetti-rule-college-football/",
     "note": "Reported widely as about 8%; the first champion far below the line."},
]


def _crosscheck(champ_rows):
    """Compare our class-based ratio with the published roster-based one and sort contradictions into confirmed,
    withdrawn (a measurement difference: the published figure meets the line) and unverified (no published figure)."""
    public = {(p["team"], p["season"]): p for p in PUBLIC_BLUE_CHIP}
    checks, confirmed, withdrawn, unverified = [], [], [], []
    for c in champ_rows:
        p = public.get((c["team"], c["season"]))
        if p:
            checks.append({"champion": c["team"], "season": c["season"], "ours": c["ratio"], "public": p["public_ratio"],
                           "gap": round(c["ratio"] - p["public_ratio"], 3), "source": p["url"]})
        if c["ratio"] >= 0.5:
            continue
        row = {"champion": c["team"], "season": c["season"], "ratio": c["ratio"]}
        if p is None:
            unverified.append(row)
        elif p["public_ratio"] < 0.5:
            confirmed.append({**row, "public_ratio": p["public_ratio"], "source": p["url"]})
        else:
            withdrawn.append({**row, "public_ratio": p["public_ratio"], "source": p["url"],
                              "reason": "The published roster ratio meets the line; our class-based figure is a measurement "
                                        "difference, not evidence against the rule."})
    return checks, confirmed, withdrawn, unverified


def blue_chip_ratio_threshold(catalog):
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

    champs = _champions(catalog)
    seasons = [s for s in sorted(champs) if s in ctx.ratings and ratio(champs[s]["team_id"], s) is not None]
    champ_rows = [{"season": s, "team": champs[s]["team"], "ratio": round(ratio(champs[s]["team_id"], s), 3)} for s in seasons]
    teams = []
    for s in seasons:
        ranked = sorted(ctx.ratings[s].items(), key=lambda kv: -kv[1])
        top4 = {t for t, _ in ranked[:4]}
        for t, _ in ranked:
            b = ratio(t, s)
            if b is not None:
                teams.append({"season": s, "ratio": b, "top4": t in top4})
    above = [t for t in teams if t["ratio"] >= 0.5]
    below = [t for t in teams if t["ratio"] < 0.5]
    rate = lambda part: sum(t["top4"] for t in part) / len(part) if part else None
    meeting = sum(1 for c in champ_rows if c["ratio"] >= 0.5)
    checks, confirmed, withdrawn, unverified = _crosscheck(champ_rows)
    gaps = [c["gap"] for c in checks if c["public"] >= 0.5]
    return {
        "key": "blue-chip-ratio-threshold", "principle": PRINCIPLES["blue-chip-ratio-threshold"],
        "inputs": _inputs(catalog, ctx, [champs[s]["record"] for s in seasons]).summary(),
        "question": "Did every national champion in our record meet a 50% four-class blue-chip ratio, and how much more often do "
                    "teams above the line finish in the top four of our season ratings?",
        "method": "Four-class blue-chip ratio = star-rated-weighted mean of each class's blue-chip share (classes s-3 to s, our "
                  "retained recruiting records). Champion = winner of the season's last FBS postseason game. Top four = our "
                  "research season ratings. Seasons where all four classes are filed.",
        "protocol": _protocol("confirmatory", data="Recruiting class snapshots (team level, publisher star ratings) and FBS results.",
                              control="None (threshold check).", uncertainty="Counts are reported in full; few seasons.",
                              validation="Every available season is listed.", leakage="Classes s-3..s are signed before season s."),
        "result": {"seasons": len(seasons), "champions": champ_rows, "champions_meeting_50pct": meeting,
                   "teams_at_or_above_50pct": len(above), "top4_rate_at_or_above": round(rate(above), 4) if above else None,
                   "top4_rate_below": round(rate(below), 4) if below else None,
                   **_magnitude(f"{meeting} of {len(champ_rows)} champions met the line; teams at or above it finished top four "
                                f"{(rate(above) or 0) * 100:.0f}% of the time against {(rate(below) or 0) * 100:.1f}% below it.")},
        "crosscheck": {"published": checks, "withdrawn": withdrawn, "unverified": unverified,
                       "median_gap_where_public_meets_line": round(statistics.median(gaps), 3) if gaps else None},
        "supported": bool(champ_rows) and not confirmed and not unverified,
        "contradictions": confirmed + unverified,
        "data_quality": ["Our class-based ratio runs below the published roster ratio for champions that meet the line ("
                         + ", ".join(f"{c['champion']} {c['season']} by {abs(c['gap']) * 100:.0f} points" for c in checks
                                     if c["public"] >= 0.5) + "): the retained recruiting records carry "
                         "247Sports' in-house stars rather than the 247 Composite, exclude unrated signees, weight signed "
                         "classes rather than players still on the roster, and omit transfers.",
                         "Treat our ratio as a relative ranking of recruiting talent, not as the public 50% line itself."],
        "limitations": ["Our recruiting records are publisher star ratings for signed classes, not the public calculation's exact "
                        "roster-based ratio (transfers in and out are not counted).",
                        "A necessary-condition pattern over few seasons; meeting the line is common among non-champions."],
    }


STUDIES = [efficiency_vs_explosiveness, havoc_vs_defensive_efficiency, tempo_defense_interaction, finishing_drives,
           blue_chip_ratio_threshold]


def link_principles(imp, rows):
    """File one evaluation per principle study connecting its verdict to the public entry and library concept it tests.

    The verdict informs the knowledge; it never changes the public entry's status (a public statement and our record can
    disagree, and both are kept)."""
    from .identity import cfa_id
    from .research_cycle import _put
    import json
    from pathlib import Path
    library = json.loads((Path(__file__).resolve().parents[2] / "data/knowledge/football-concepts.json").read_bytes())
    kinds = {c["id"]: c["kind"] for c in library["entries"]}
    done = {r["key"]: r for r in rows if r.get("kind") in ("finding", "null_result")}
    out = []
    for key, meta in PRINCIPLES.items():
        r = done.get(key)
        if not r:
            out.append({"key": key, "outcome": "not linked (no verdict this cycle)"})
            continue
        verdict = cfa_id(r["kind"], "investigations/" + key)
        links = [imp.link("evaluated_against", verdict)]
        if meta["entry"]:
            links.append(imp.link("evaluated_against", cfa_id("knowledge_claim", "public-knowledge/" + meta["entry"])))
        if meta["concept"] in kinds:
            links.append(imp.link("evaluated_against", cfa_id(kinds[meta["concept"]], "football-concepts/" + meta["concept"])))
        outcome, *_ = _put(imp, {"record_id": cfa_id("evaluation", "principle/" + key), "kind": "evaluation",
                                 "title": "Football principle tested against the record: " + meta["principle"][:90],
                                 "source_ids": ["cfa-research"],
                                 "payload": {"principle": meta["principle"], "study": key, "verdict_kind": r["kind"],
                                             "public_entry": meta["entry"], "concept": meta["concept"],
                                             "agreement": "consistent" if r["kind"] == "finding" else "not shown in our record",
                                             "rule": "Our record informs the public statement; it never changes the statement's status."},
                                 "facets": {"subject": ["football knowledge", "principle", "validation"],
                                            "discipline": ["Football Expertise", "Statistical Data Research"]},
                                 "epistemic": "analytical_conclusion", "verification": "registered", "provenance": "derived",
                                 "links": links})
        out.append({"key": key, "outcome": outcome, "verdict": r["kind"]})
    return out
