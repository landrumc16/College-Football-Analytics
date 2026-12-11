"""Answer substantial football questions for any FBS program by combining several departments of the catalog.

Each answer joins a program's own team-season record (offense, defense, special teams, recruiting, roster, coaching
continuity, ratings) with the national studies that tested public principles against twelve seasons of data, and with
the public-knowledge entries those studies relate to. Every number cites the catalog record it came from; anything the
catalog does not hold is listed as unknown instead of estimated. Team-level only: no player is named or evaluated, no
scheme is inferred, and research ratings are never the protected prediction engine.

    PYTHONPATH=src python -m cfa_knowledge.football_questions --root build/knowledge --team "Texas Tech"
"""
from __future__ import annotations

import argparse
import json
import statistics
from pathlib import Path

from .investigations import _corr
from .program_intelligence import League, _ref, build_program

COMPLETE = 2025  # latest complete season in the retained record
PUBLIC = {
    "offense-defense": ["pk/success-rate", "pk/epa", "pk/havoc", "pk/new/plays-per-game", "pk/defense-vs-spread"],
    "finishing": ["pk/success-rate", "pk/new/sp-plus"],
    "recruiting-development": ["pk/blue-chip-ratio", "pk/transfer-portal", "pk/redshirt", "pk/new/early-signing-share"],
    "trajectory": ["pk/new/preseason-priors", "pk/2024-twelve-team", "pk/transfer-portal"],
    "outlook": ["pk/new/preseason-priors", "pk/new/sp-plus", "pk/new/hfa-decline"],
    "success-factors": ["pk/success-rate", "pk/havoc", "pk/new/sp-plus"],
    "unit-interaction": ["pk/new/plays-per-game", "pk/havoc", "pk/c2/fire-zone"],
    "talent-outperformance": ["pk/blue-chip-ratio", "pk/c2/experience-first-portal", "pk/c2/strength-first-year"],
    "multi-season-development": ["pk/redshirt", "pk/c2/redshirt-four-games-purpose", "pk/c2/strength-first-year"],
    "exploitable-weaknesses": ["pk/c1/rpo-conflict-defender", "pk/c2/attacking-odd-stack", "pk/c2/two-high-shell-vs-coverage"],
    "sustainable-measures": ["pk/success-rate", "pk/havoc"],
    "future-changes": ["pk/transfer-portal", "pk/c2/roster-cap-final-rule", "pk/c2/experience-first-portal"],
}
QUESTIONS = {
    "offense-defense": "Where does this program's scoring margin come from (offense or defense, efficiency or explosive plays, "
                       "disruption), and does its pace distort how its defense looks?",
    "finishing": "Does this program turn its efficiency into points, and how much is finishing worth?",
    "recruiting-development": "Is this program getting more from its roster than its recruiting predicts, and what do roster "
                              "turnover and recruiting say about whether that can last?",
    "trajectory": "Is this program rising, and what happened next to programs that followed a similar path?",
    "outlook": "What does the research record imply for next season, and how uncertain is it?",
    "success-factors": "Why is this program succeeding or struggling: which parts of its game account for its margin?",
    "unit-interaction": "How do this program's offense and defense affect each other?",
    "talent-outperformance": "Does this program outperform its recruited talent, and is that evidence of development?",
    "multi-season-development": "Has this program shown improvement across seasons with the same roster core?",
    "exploitable-weaknesses": "Where is this program statistically vulnerable, and what could an opponent target?",
    "sustainable-measures": "Which of this program's strengths are likely to last, and which tend to move back toward average?",
    "future-changes": "What known changes may affect this program's future performance?",
}
# Measures with a direction (True: higher is better) used by the eighth-pass questions; (offense, defense, season totals).
MEASURES = {
    "Offense success rate": (lambda o, d, x: o["successRate"], True),
    "Defense success rate allowed": (lambda o, d, x: d["successRate"], False),
    "Offense explosiveness": (lambda o, d, x: o["explosiveness"], True),
    "Defense explosiveness allowed": (lambda o, d, x: d["explosiveness"], False),
    "Offense points per scoring opportunity": (lambda o, d, x: o["pointsPerOpportunity"], True),
    "Defense points per scoring opportunity allowed": (lambda o, d, x: d["pointsPerOpportunity"], False),
    "Defensive havoc rate": (lambda o, d, x: d["havoc"]["total"], True),
    "Turnover margin per game": (lambda o, d, x: (x["turnoversOpponent"] - x["turnovers"]) / x["games"], True),
    "Offense third-down conversion rate": (lambda o, d, x: x["thirdDownConversions"] / x["thirdDowns"], True),
    "Defense third-down conversion rate allowed": (lambda o, d, x: x["thirdDownConversionsOpponent"] / x["thirdDownsOpponent"], False),
    "Rushing yards per carry allowed": (lambda o, d, x: x["rushingYardsOpponent"] / x["rushingAttemptsOpponent"], False),
    "Passing yards per attempt allowed": (lambda o, d, x: x["netPassingYardsOpponent"] / x["passAttemptsOpponent"], False),
    "Sacks allowed per pass attempt": (lambda o, d, x: x["sacksOpponent"] / x["passAttempts"], False),
    "Offense rushing yards per carry": (lambda o, d, x: x["rushingYards"] / x["rushingAttempts"], True),
    "Offense passing yards per attempt": (lambda o, d, x: x["netPassingYards"] / x["passAttempts"], True),
}
STATISTICAL_ONLY = ("Statistical indicators from team-season records. The catalog holds no verified tactical observations "
                    "(charting, film or coaching accounts of this program), so nothing here describes its schemes.")


def _rank(pop, tid, higher=True):
    if tid not in pop:
        return None, len(pop)
    mine = pop[tid]  # competition ranking: tied values share a rank, independent of storage order
    return 1 + sum(1 for v in pop.values() if (v > mine if higher else v < mine)), len(pop)


def _place(rank, of):
    return f"{rank} of {of}" if rank else "not ranked"


class Analyst:
    """Question answering over one League (league-wide tables are computed once and reused for every program)."""

    def __init__(self, league: League, ledger=None):
        self.league, self.ctx = league, league.ctx
        self.ledger = {e["id"]: e for e in (ledger or {}).get("entries", [])}
        self.fbs = lambda s: {t for t, by in league.conference.items() if s in by}
        self.stat = self.ctx.tables["season_stat"]
        self._pooled = None

    # ------------------------------------------------------------ shared helpers
    def verdict(self, key, used):
        r = self.league.study(key)
        if r:
            used.add(_ref(r))
            return {"study": key, "kind": r["kind"], "supported": r["kind"] == "finding",
                    "conclusion": r["payload"].get("conclusion"), "result": r["payload"].get("result") or {},
                    "contradictions": r["payload"].get("contradictions") or []}
        return None

    def public(self, key):
        return [{"id": e["id"], "title": e["title"], "status": e["status"], "knowledge": e["knowledge"]}
                for i in PUBLIC[key] if (e := self.ledger.get(i))]

    def unit(self, tid, s, used):
        r = self.ctx.tables["derived_metric"].get((tid, s))
        st = self.stat.get((tid, s))
        if r:
            used.add(_ref(r))
        if st:
            used.add(_ref(st))
        a = r["payload"]["advanced"] if r else {}
        return a.get("offense") or {}, a.get("defense") or {}, (st["payload"]["statistics"] if st else {})

    def population(self, s, fn):
        out = {}
        for t in self.fbs(s):
            r = self.ctx.tables["derived_metric"].get((t, s))
            st = self.stat.get((t, s))
            if not r:
                continue
            a = r["payload"]["advanced"]
            try:
                v = fn(a.get("offense") or {}, a.get("defense") or {}, st["payload"]["statistics"] if st else {})
            except (KeyError, TypeError, ZeroDivisionError):
                v = None
            if v is not None:
                out[t] = v
        return out

    def pooled(self):
        """Pooled 2014-2025 mean and SD of the unit differentials (the scale the national studies were fitted on)."""
        if self._pooled is None:
            vals = {"sr": [], "exp": [], "ppo": []}
            for (t, s), r in self.ctx.tables["derived_metric"].items():
                o, d = (r["payload"]["advanced"].get(k) or {} for k in ("offense", "defense"))
                for k, f in (("sr", "successRate"), ("exp", "explosiveness"), ("ppo", "pointsPerOpportunity")):
                    if o.get(f) is not None and d.get(f) is not None:
                        vals[k].append(o[f] - d[f])
            self._pooled = {k: (statistics.fmean(v), statistics.pstdev(v)) for k, v in vals.items() if len(v) > 30}
        return self._pooled

    def season(self, tid):
        return max((s for (t, s) in self.ctx.tables["derived_metric"] if t == tid and s <= COMPLETE), default=None)

    # ------------------------------------------------------------ questions
    def offense_defense(self, tid, prog, used):
        s = self.season(tid)
        if s is None:
            return None
        o, d, st = self.unit(tid, s, used)
        ev, text, unknowns = [], [], []
        pop = lambda fn, hi=True: _rank(self.population(s, fn), tid, hi)
        ranks = {"offense success rate": pop(lambda o, d, x: o["successRate"]),
                 "defense success rate allowed": pop(lambda o, d, x: d["successRate"], False),
                 "offense explosiveness": pop(lambda o, d, x: o["explosiveness"]),
                 "defense explosiveness allowed": pop(lambda o, d, x: d["explosiveness"], False)}
        for k, (r, of) in ranks.items():
            ev.append({"kind": "derived_statistic", "season": s, "measure": k, "rank": r, "of": of})
        ee = self.verdict("efficiency-vs-explosiveness", used)
        p = self.pooled()
        if ee and "sr" in p and "exp" in p and None not in (o.get("successRate"), d.get("successRate"), o.get("explosiveness"), d.get("explosiveness")):
            res = ee["result"]
            z_sr = (o["successRate"] - d["successRate"] - p["sr"][0]) / p["sr"][1]
            z_ex = (o["explosiveness"] - d["explosiveness"] - p["exp"][0]) / p["exp"][1]
            pts_sr, pts_ex = res["points_per_sd_success_rate"] * z_sr, res["points_per_sd_explosiveness"] * z_ex
            ev.append({"kind": "derived_statistic", "season": s, "measure": "margin attributed to efficiency vs explosiveness",
                       "success_rate_points": round(pts_sr, 1), "explosiveness_points": round(pts_ex, 1)})
            source = "efficiency" if abs(pts_sr) >= abs(pts_ex) else "explosive plays"
            text.append(f"In {s}, the success-rate differential ({o['successRate'] - d['successRate']:+.3f}) is worth about "
                        f"{pts_sr:+.1f} points of average margin and the explosiveness differential about {pts_ex:+.1f}, using the "
                        f"national fit (each SD of success rate worth {res['points_per_sd_success_rate']:.1f} points against "
                        f"{res['points_per_sd_explosiveness']:.1f} for explosiveness). Most of this program's margin comes from {source}.")
        off_r, of = ranks["offense success rate"]
        def_r, _ = ranks["defense success rate allowed"]
        if off_r and def_r:
            side = "defense" if def_r < off_r else "offense" if off_r < def_r else "both units equally"
            text.append(f"By success rate the {side} is the stronger unit (offense {_place(off_r, of)}, defense {_place(def_r, of)}).")
        hv = self.verdict("havoc-vs-defensive-efficiency", used)
        h = (d.get("havoc") or {}).get("total")
        if hv and h is not None:
            hr, hof = pop(lambda o, d, x: d["havoc"]["total"])
            pr, _ = pop(lambda o, d, x: d["ppa"], False)
            ev.append({"kind": "derived_statistic", "season": s, "measure": "defensive havoc rate", "value": h, "rank": hr, "of": hof})
            res = hv["result"]
            agree = hr and pr and abs(hr - pr) <= hof / 5
            text.append(f"The defense's havoc rate ({h:.3f}, {_place(hr, hof)}) {'matches' if agree else 'does not match'} its "
                        f"expected points allowed per play ({_place(pr, hof)}). Nationally havoc goes with fewer points allowed "
                        f"(r {res['r']:+.2f}) and repeats moderately (year-to-year r {res['havoc_year_to_year_r']:.2f}), so "
                        f"{'the disruption looks like a real trait' if agree else 'one of the two is likely to move toward the other'}.")
        td = self.verdict("tempo-defense-interaction", used)
        games = st.get("games")
        if td and games and o.get("plays") and d.get("plays") and st.get("totalYardsOpponent") is not None:
            pace_r, pof = pop(lambda o, d, x: o["plays"] / x["games"])
            ypg_r, _ = pop(lambda o, d, x: x["totalYardsOpponent"] / x["games"], False)
            ypp_r, _ = pop(lambda o, d, x: x["totalYardsOpponent"] / d["plays"], False)
            gap = (ypg_r or 0) - (ypp_r or 0)
            ev.append({"kind": "derived_statistic", "season": s, "measure": "offensive plays per game", "value": round(o["plays"] / games, 1),
                       "rank": pace_r, "of": pof, "defense_yards_per_game_rank": ypg_r, "defense_yards_per_play_rank": ypp_r})
            text.append(f"The offense ran {o['plays'] / games:.1f} plays per game ({_place(pace_r, pof)} in volume). Its defense ranks "
                        f"{_place(ypg_r, pof)} in yards allowed per game and {_place(ypp_r, pof)} per play; "
                        + ("per-game totals make the defense look worse than it is, as the national tempo study predicts "
                           f"(offensive pace raises yards allowed per game more than per play by r {td['result']['difference']:+.2f})."
                           if gap > 5 else "per-game and per-play views agree, so pace is not distorting the defensive picture."))
        elif td is None:
            unknowns.append("Pace effect: the national tempo study has not been filed in this catalog.")
        else:
            unknowns.append("Pace effect: season totals or unit play counts are missing for this season.")
        for key, v in (("efficiency-vs-explosiveness", ee), ("havoc-vs-defensive-efficiency", hv)):
            if v is None:
                unknowns.append(f"National study {key} has not been filed in this catalog; its part of the answer is omitted.")
        unknowns.append("Scheme, personnel groupings and play calling are not in the catalog; unit measures are statistical "
                        "proxies, not tactical descriptions.")
        return {"season": s, "departments": ["offense", "defense", "research"], "answer": text, "evidence": ev,
                "national_findings": [v for v in (ee, hv, td) if v], "unknowns": unknowns}

    def finishing(self, tid, prog, used):
        s = self.season(tid)
        if s is None:
            return None
        o, d, _ = self.unit(tid, s, used)
        fd = self.verdict("finishing-drives", used)
        text, ev, unknowns = [], [], []
        if o.get("pointsPerOpportunity") is None:
            return None
        ppo_r, of = _rank(self.population(s, lambda o, d, x: o["pointsPerOpportunity"]), tid)
        sr_r, _ = _rank(self.population(s, lambda o, d, x: o["successRate"]), tid)
        dppo_r, _ = _rank(self.population(s, lambda o, d, x: d["pointsPerOpportunity"]), tid, False)
        ev += [{"kind": "derived_statistic", "season": s, "measure": "offense points per scoring opportunity",
                "value": round(o["pointsPerOpportunity"], 3), "rank": ppo_r, "of": of},
               {"kind": "derived_statistic", "season": s, "measure": "defense points per opportunity allowed", "rank": dppo_r, "of": of}]
        rz = next((m for m in (prog["units"].get(str(s)) or {}).get("measures", [])
                   if m["unit"] == "offense" and m["measure"] == "Red-zone touchdown rate"), None)
        lag = ppo_r and sr_r and ppo_r - sr_r
        text.append(f"In {s} the offense ranked {_place(sr_r, of)} in success rate and {_place(ppo_r, of)} in points per scoring "
                    "opportunity (trips inside the opponent's 40)"
                    + (f", and {_place(rz['rank'], rz['of'])} in red-zone touchdown rate" if rz else "") + ". "
                    + ("It finishes drives worse than it moves the ball." if lag and lag > of / 5 else
                       "It finishes drives better than its efficiency alone suggests." if lag and lag < -of / 5 else
                       "Overall, finishing is in line with its efficiency.")
                    + (" Inside the red zone, though, touchdowns lag, so more of its opportunities end in field goals or empty trips close to "
                       "the goal line." if rz and rz["rank"] > rz["of"] * 4 / 5 and ppo_r and ppo_r <= of * 4 / 5 else ""))
        p = self.pooled()
        if fd and "ppo" in p and d.get("pointsPerOpportunity") is not None:
            diff = o["pointsPerOpportunity"] - d["pointsPerOpportunity"]
            worth = fd["result"]["points_per_1pt_per_opportunity"] * (diff - p["ppo"][0])
            ev.append({"kind": "derived_statistic", "season": s, "measure": "margin attributed to finishing beyond efficiency",
                       "points": round(worth, 1)})
            text.append(f"Nationally each point per opportunity of differential adds about "
                        f"{fd['result']['points_per_1pt_per_opportunity']:.1f} points of margin beyond success rate "
                        f"(explaining {fd['result']['r2_added'] * 100:.0f}% more of the variation). This program's finishing "
                        f"differential ({diff:+.2f}) is worth about {worth:+.1f} points per game relative to an average team.")
        unknowns.append("Red-zone play calling, kicking accuracy and individual decisions are not in the catalog.")
        return {"season": s, "departments": ["offense", "defense", "special teams", "research"], "answer": text,
                "evidence": ev, "national_findings": [fd] if fd else [], "unknowns": unknowns}

    def blue_chip(self, tid, s):
        rec = self.ctx.tables["recruiting_class_snapshot"]
        rows = [rec.get((tid, y)) for y in range(s - 3, s + 1)]
        if any(r is None for r in rows):
            return None, rows
        parts = [(r["payload"]["recruiting"].get("blue_chip_share"), r["payload"]["recruiting"].get("star_rated") or 0) for r in rows]
        if any(b is None for b, _ in parts) or not sum(n for _, n in parts):
            return None, rows
        return sum(b * n for b, n in parts) / sum(n for _, n in parts), rows

    def recruiting_development(self, tid, prog, used):
        text, ev, unknowns = [], [], []
        s = max((y for (t, y) in self.ctx.tables["recruiting_class_snapshot"] if t == tid), default=None)
        ratio, rows = self.blue_chip(tid, s) if s else (None, [])
        bc = self.verdict("blue-chip-ratio-threshold", used)
        if ratio is not None:
            used.update(_ref(r) for r in rows)
            pop = {t: v for t in self.fbs(s) if (v := self.blue_chip(t, s)[0]) is not None}
            r, of = _rank(pop, tid)
            ev.append({"kind": "derived_statistic", "season": s, "measure": "four-class blue-chip ratio", "value": round(ratio, 3),
                       "rank": r, "of": of})
            line = f"The four classes through {s} were {ratio * 100:.0f}% blue-chip recruits ({_place(r, of)} in FBS)."
            if bc:
                res = bc["result"]
                cross = bc.get("crosscheck") or {}
                line += (" Our figure counts signed classes with the publisher's own stars, so it runs below the published "
                         "roster-based ratio and is best read as a ranking.")
                if bc["contradictions"]:
                    line += (" The public rule that champions need at least 50% failed for "
                             + ", ".join(f"{c['champion']} {c['season']} (published {c.get('public_ratio', c['ratio']) * 100:.0f}%)"
                                         for c in bc["contradictions"])
                             + ", so the line is a strong tendency, not a requirement.")
                if cross.get("withdrawn"):
                    line += (" " + ", ".join(f"{c['champion']} {c['season']}" for c in cross["withdrawn"])
                             + " looked like an exception in our record but met the line in the published figure.")
            text.append(line)
        else:
            unknowns.append("Four-class blue-chip ratio: one or more of the last four class records is missing.")
        eff = prog["recruiting_effectiveness"]
        rr = self.verdict("recruiting-residual-persistence", used)
        if eff["by_season"]:
            last = eff["by_season"][-1]
            text.append(f"Against the rating its recruiting talent predicts, the program averaged {eff['mean']:+.1f} points per season "
                        f"({len(eff['by_season'])} seasons) and was {last['rating_minus_talent_expectation']:+.1f} in {last['season']} "
                        f"({_place(last['rank'], last['of'])})."
                        + (f" That residual repeats nationally (year-to-year r {rr['result']['residual_year_to_year_r']:.2f}), mostly "
                           "because team strength persists, so outperformance is real but partly regresses." if rr else ""))
        dev = prog["development"]["by_season"]
        if len(dev) >= 4:
            a, b = dev[-4], dev[-1]
            text.append(f"Unit development (team level): offensive expected points per play moved from rank {a['offense_ppa_rank']} "
                        f"({a['season']}) to {b['offense_ppa_rank']} ({b['season']}); defensive from {a['defense_ppa_rank']} to "
                        f"{b['defense_ppa_rank']} (of {b['of']}).")
            ev.append({"kind": "derived_statistic", "measure": "unit expected-points ranks", "from": a, "to": b})
        roster = [x for x in prog["roster"]["by_season"] if x["returning_ppa_share"] is not None]
        rp = self.verdict("returning-production-vs-improvement", used)
        if roster:
            x = roster[-1]
            net = next((y["portal_net"] for y in reversed(prog["roster"]["by_season"]) if y["portal_net"] is not None), None)
            text.append(f"Returning production for {x['season']} is {x['returning_ppa_share'] * 100:.0f}% ({_place(x['returning_rank'], x['of'])})"
                        + (f", with a transfer-portal net of {net:+d} players" if net is not None else "") + "."
                        + (f" Nationally, 10 points of returning production is worth only about "
                           f"{rp['result']['points_per_10pct_returning']:+.2f} rating points after regression to the mean." if rp else ""))
        unknowns += ["Individual player development, transfer quality and NIL resources are not measured; figures are team level.",
                     "Recruiting stars are publisher ratings of signed classes, not evaluations by this platform."]
        return {"season": s, "departments": ["recruiting", "player development (team level)", "roster", "research"],
                "answer": text, "evidence": ev, "national_findings": [v for v in (bc, rr, rp) if v], "unknowns": unknowns}

    def trajectory(self, tid, prog, used):
        tr, comp = prog["trajectory"], prog["comparisons"]
        text, ev, unknowns = [], [tr], []
        if None in (tr.get("recent_mean_rating_2023_2025"), tr.get("prior_mean_rating_2019_2022_excl_2020"),
                    tr.get("slope_points_per_season_2021_2025")):
            unknowns.append("Trajectory: too few FBS seasons in the record (a recent FBS arrival) to compare eras or fit a slope.")
        else:
            text.append(f"The research rating averaged {tr['recent_mean_rating_2023_2025']:+.1f} in 2023-2025 against "
                        f"{tr['prior_mean_rating_2019_2022_excl_2020']:+.1f} in 2019-2022 (change {tr['change']:+.1f}). The 2021-2025 "
                        f"slope is {tr['slope_points_per_season_2021_2025']:+.1f} points per season (95% {tr['slope_95_interval'][0]:+.1f} "
                        f"to {tr['slope_95_interval'][1]:+.1f}); "
                        + {"rising": "the rise is distinguishable from flat.",
                           "falling": "the decline is distinguishable from flat.",
                           "steady": f"the whole interval lies within +/-{tr.get('equivalence_margin_points_per_season', 1.5)} points "
                                     "a season, so the program has demonstrably held its level.",
                           "inconclusive": "the interval includes zero but is too wide to call the program steady: five seasons "
                                           "cannot separate a flat program from a moving one here."}.get(tr["direction"], ""))
        analogs = [a for a in (comp or {}).get("analogs", []) if a.get("next_season_change") is not None]
        if analogs:
            ch = [a["next_season_change"] for a in analogs]
            ev.append({"kind": "derived_statistic", "measure": "historical analogs", "analogs": analogs})
            text.append(f"The {len(analogs)} closest historical paths ({', '.join(a['team'] + ' ' + a['seasons'] for a in analogs[:3])}) "
                        f"changed by {statistics.fmean(ch):+.1f} points on average the following season (range {min(ch):+.1f} to "
                        f"{max(ch):+.1f}): similar paths have led in both directions.")
        ca, cm = prog.get("coaching_association"), prog["coaching"]["by_season"]
        if cm:
            last = cm[-1]
            text.append(f"Coaching continuity: {last['consecutive_observed_seasons']} consecutive observed seasons with the same "
                        "dominant head coach" + ("" if not ca else
                                                 (". A recent change applies the national matched association "
                                                  f"({ca['matched_difference_points']:+.1f} points)." if ca["applies"]
                                                  else "; the national coaching-change association "
                                                       f"({ca['matched_difference_points']:+.1f} points the next season) does not apply.")))
        moves = [y for (y, c), (y0, c0) in zip(prog["conference_history"][1:], prog["conference_history"]) if c != c0]
        rl = self.verdict("realignment-trajectories", used)
        if moves and rl:
            text.append(f"Conference change in {', '.join(map(str, moves))}; nationally realignment moves showed no distinguishable "
                        f"rating change ({rl['result']['mean_difference_points']:+.1f} points, interval includes zero).")
        unknowns.append("Coaches are not named and coaching quality is not evaluated (team-level continuity only).")
        return {"season": COMPLETE, "departments": ["program history", "coaching (team level)", "research"], "answer": text,
                "evidence": ev, "national_findings": [v for v in (self.verdict("trajectory-methodology", used), rl) if v],
                "unknowns": unknowns}

    def outlook(self, tid, prog, used):
        text, ev, unknowns = [], [], []
        imp = prog["implications"]
        sp = self.verdict("strength-persistence-2014-2025", used)
        if imp:
            i = imp[0]
            ev.append(i)
            text.append(i["statement"])
        rp = self.verdict("returning-production-vs-improvement", used)
        roster = [x for x in prog["roster"]["by_season"] if x["returning_ppa_share"] is not None]
        if rp and roster:
            x = roster[-1]
            pop = [v for v in self.league.ret_pop.get(x["season"], {}).values()]
            if pop:
                adj = rp["result"]["points_per_10pct_returning"] * (x["returning_ppa_share"] - statistics.fmean(pop)) * 10
                ev.append({"kind": "derived_statistic", "measure": "returning-production adjustment", "points": round(adj, 2)})
                text.append(f"Returning production shifts that by about {adj:+.1f} points (its {x['season']} share against the FBS "
                            "average): small next to the range above.")
        rt = self.verdict("recruiting-talent-vs-future-wins", used)
        if rt:
            text.append(f"Recruiting talent adds information beyond recent results for the next three seasons (partial r "
                        f"{rt['result']['partial_correlation']:.2f}), so the talent rank in the recruiting answer matters for the "
                        "medium term more than for one season.")
        unknowns += ["Injuries, schedule, transfers after the latest record and coaching changes after it are unknown.",
                     "Research persistence only: the protected prediction engine and its forecasts are unchanged and separate."]
        return {"season": COMPLETE, "departments": ["prediction research", "roster", "recruiting"], "answer": text,
                "evidence": ev, "national_findings": [v for v in (sp, rp, rt) if v], "unknowns": unknowns}

    # ------------------------------------------------------------ eighth-pass questions
    def persistence(self):
        """National year-to-year correlation of each measure (team seasons 2014-2025): how much of it carries over."""
        if getattr(self, "_persist", None) is None:
            self._persist = {}
            for name, (fn, _) in MEASURES.items():
                pairs = []
                for s in range(2014, COMPLETE):
                    a, b = self.population(s, fn), self.population(s + 1, fn)
                    pairs += [(a[t], b[t]) for t in a.keys() & b.keys()]
                self._persist[name] = (round(_corr(pairs), 3), len(pairs)) if len(pairs) > 50 else (None, len(pairs))
        return self._persist

    def ranks(self, tid, s, used, names=None):
        self.unit(tid, s, used)
        out = []
        for name in names or MEASURES:
            fn, hi = MEASURES[name]
            pop = self.population(s, fn)
            if tid in pop:
                r, of = _rank(pop, tid, hi)
                out.append({"kind": "derived_statistic", "season": s, "measure": name, "value": round(pop[tid], 4),
                            "rank": r, "of": of, "percentile": round(1 - (r - 1) / of, 3)})
        return out

    def success_factors(self, tid, prog, used):
        s = self.season(tid)
        if s is None:
            return None
        o, d, _ = self.unit(tid, s, used)
        text, ev, unknowns = [], [], []
        oc = self.verdict("out-of-sample-contributions", used)
        p = self.pooled()
        rating = next((x["research_rating"] for x in prog["seasons"] if x["season"] == s), None)
        if oc and None not in (o.get("successRate"), d.get("successRate"), o.get("explosiveness"), d.get("explosiveness"),
                               o.get("pointsPerOpportunity"), d.get("pointsPerOpportunity")) and {"sr", "exp", "ppo"} <= set(p):
            per_sd = oc["result"]["standardised_points_per_sd"]["2021-2025"]
            parts = {"efficiency (success rate)": per_sd["success_rate"] * (o["successRate"] - d["successRate"] - p["sr"][0]) / p["sr"][1],
                     "explosive plays": per_sd["explosiveness"] * (o["explosiveness"] - d["explosiveness"] - p["exp"][0]) / p["exp"][1],
                     "finishing drives": per_sd["finishing"] * (o["pointsPerOpportunity"] - d["pointsPerOpportunity"] - p["ppo"][0]) / p["ppo"][1]}
            ev.append({"kind": "derived_statistic", "season": s, "measure": "margin by component (points)",
                       **{k: round(v, 1) for k, v in parts.items()}, "research_rating": rating})
            lead = max(parts, key=lambda k: abs(parts[k]))
            verb = "succeeding" if (rating or 0) > 0 else "struggling"
            text.append(f"In {s} the program is {verb} (research rating {rating:+.1f}). Using the national contributions that held "
                        "out of sample, " + ", ".join(f"{k} {v:+.1f}" for k, v in parts.items())
                        + f" points of margin; {lead} is the largest part.")
        else:
            unknowns.append("Component attribution: the out-of-sample contribution study is not filed or unit measures are missing.")
        rk = self.ranks(tid, s, used)
        top = sorted(rk, key=lambda r: r["rank"])[:3]
        low = sorted(rk, key=lambda r: -r["rank"])[:2]
        ev += top + low
        text.append("Best national ranks: " + "; ".join(f"{r['measure']} {_place(r['rank'], r['of'])}" for r in top)
                    + ". Weakest: " + "; ".join(f"{r['measure']} {_place(r['rank'], r['of'])}" for r in low) + ".")
        eff = prog["recruiting_effectiveness"]["by_season"]
        if eff and eff[-1]["season"] == s:
            e = eff[-1]["rating_minus_talent_expectation"]
            text.append(f"Against its recruiting talent the program was {e:+.1f} points in {s}: "
                        + ("results run ahead of the roster's recruiting profile." if e > 3 else
                           "results run behind the roster's recruiting profile." if e < -3 else "results are close to what recruiting predicts."))
        unknowns.append("Injuries, play calling and individual performances are not in the catalog.")
        return {"season": s, "departments": ["offense", "defense", "special teams", "recruiting", "research"], "answer": text,
                "evidence": ev, "national_findings": [v for v in (oc,) if v], "unknowns": unknowns}

    def unit_interaction(self, tid, prog, used):
        s = self.season(tid)
        if s is None:
            return None
        o, d, st = self.unit(tid, s, used)
        text, ev, unknowns = [], [], []
        def_plays = self.population(s, lambda o, d, x: d["plays"] / x["games"])
        off_sr = self.population(s, lambda o, d, x: o["successRate"])
        top = self.population(s, lambda o, d, x: x["possessionTime"] / x["games"])
        common = def_plays.keys() & off_sr.keys()
        r_sr_plays = _corr([(off_sr[t], def_plays[t]) for t in common]) if len(common) > 30 else None
        if tid in def_plays and r_sr_plays is not None:
            dr, of = _rank(def_plays, tid, False)
            sr, _ = _rank(off_sr, tid)
            ev.append({"kind": "derived_statistic", "season": s, "measure": "defensive plays faced per game",
                       "value": round(def_plays[tid], 1), "rank": dr, "of": of, "national_r_with_offense_success": round(r_sr_plays, 3)})
            text.append(f"The defense faced {def_plays[tid]:.1f} plays per game ({_place(dr, of)} fewest). Nationally in {s}, "
                        f"offensive success rate and defensive plays faced correlate r {r_sr_plays:+.2f}: an efficient offense "
                        f"keeps its own defense off the field. This offense ranks {_place(sr, of)} in success rate.")
        fo, fd = (o.get("fieldPosition") or {}).get("averageStart"), (d.get("fieldPosition") or {}).get("averageStart")
        takeaways = self.population(s, lambda o, d, x: x["turnoversOpponent"] / x["games"])
        starts = self.population(s, lambda o, d, x: o["fieldPosition"]["averageStart"])
        both = takeaways.keys() & starts.keys()
        if fo is not None and fd is not None and tid in takeaways and len(both) > 30:
            r_take = _corr([(takeaways[t], starts[t]) for t in both])
            tr, of = _rank(takeaways, tid)
            ev.append({"kind": "derived_statistic", "season": s, "measure": "average start (yards from the end zone)",
                       "offense": fo, "opponents": fd, "takeaways_per_game_rank": tr, "national_r_takeaways_vs_start": round(r_take, 3)})
            text.append(f"The offense started drives {fo:.0f} yards from the end zone on average and opponents {fd:.0f}. The defense "
                        f"ranks {_place(tr, of)} in takeaways per game; nationally takeaways and the offense's starting point "
                        f"correlate r {r_take:+.2f} (more takeaways, shorter fields).")
        if tid in top:
            pr, of = _rank(top, tid)
            text.append(f"Possession time: {top[tid] / 60:.1f} minutes per game ({_place(pr, of)}).")
        td = self.verdict("tempo-defense-interaction", used)
        if td:
            text.append(f"The national tempo study found pace raises yards allowed per game more than per play "
                        f"(r difference {td['result']['difference']:+.2f}); the offense-defense answer applies it to this program.")
        unknowns.append("Situational play calling (when to run clock, when to go for it) is not in the catalog.")
        return {"season": s, "departments": ["offense", "defense", "special teams", "research"], "answer": text, "evidence": ev,
                "national_findings": [v for v in (td,) if v], "unknowns": unknowns}

    def talent_outperformance(self, tid, prog, used):
        eff = prog["recruiting_effectiveness"]
        if not eff["by_season"]:
            return None
        text, ev, unknowns = [], [eff], []
        last = eff["by_season"][-1]
        ahead = sum(1 for x in eff["by_season"] if x["rating_minus_talent_expectation"] > 0)
        text.append(f"In {last['season']} the program was {last['rating_minus_talent_expectation']:+.1f} points against the rating its "
                    f"four-class recruiting predicts ({_place(last['rank'], last['of'])}); it was ahead in {ahead} of "
                    f"{len(eff['by_season'])} seasons (mean {eff['mean']:+.1f}).")
        tv = self.verdict("talent-adjusted-vs-development", used)
        if tv:
            res = tv["result"]
            sig = res["development_signature"]
            text.append("That residual is talent-adjusted performance, not proof of development. Nationally, returning production "
                        f"explains only {res['residual_on_returning_production']['r2'] * 100:.0f}% of it; teams returning the most "
                        f"production improved their residual by {sig['difference']:+.1f} points more than teams returning the least "
                        f"({'a team-level development signature that survives a regression-to-the-mean control' if tv['supported'] else 'not a reliable signature'}).")
            roster = {x["season"]: x for x in prog["roster"]["by_season"]}
            x = roster.get(last["season"])
            if x and x.get("returning_ppa_share") is not None:
                text.append(f"This program returned {x['returning_ppa_share'] * 100:.0f}% of its production into {last['season']}"
                            + (f" and had a net of {x['portal_net']:+d} portal transfers" if x.get("portal_net") is not None else "")
                            + ", which the national fit treats as experience and roster movement rather than development.")
        else:
            unknowns.append("The talent-versus-development study is not filed in this catalog.")
        unknowns.append("Player development (individual progression) is not measurable: the catalog holds no person-level records.")
        return {"season": COMPLETE, "departments": ["recruiting", "roster", "research"], "answer": text, "evidence": ev,
                "national_findings": [v for v in (tv,) if v], "unknowns": unknowns}

    def multi_season_development(self, tid, prog, used):
        eff = {x["season"]: x["rating_minus_talent_expectation"] for x in prog["recruiting_effectiveness"]["by_season"]}
        roster = {x["season"]: x for x in prog["roster"]["by_season"]}
        dev = prog["development"]
        if not eff:
            return None
        text, ev, unknowns = [], [], []
        steps = [(s, eff[s] - eff[s - 1], roster[s]["returning_ppa_share"]) for s in sorted(eff)
                 if s - 1 in eff and s in roster and roster[s].get("returning_ppa_share") is not None]
        high = [c for _, c, rp in steps if rp >= 0.6]
        if steps:
            ev.append({"kind": "derived_statistic", "measure": "residual change by season with returning production",
                       "steps": [{"season": s, "change": round(c, 2), "returning_share": rp} for s, c, rp in steps]})
            text.append(f"Across {len(steps)} season-to-season steps, the program's talent-adjusted residual rose in "
                        f"{sum(1 for _, c, _ in steps if c > 0)}. In the {len(high)} seasons that returned at least 60% of production "
                        + (f"it changed by {statistics.fmean(high):+.1f} points on average." if high else "there is nothing to average."))
        summ = dev.get("summary") or {}
        if summ.get("offense_ppa_slope_2021_2025") is not None:
            text.append(f"Unit trends 2021-2025: offense predicted points per play {summ['offense_ppa_slope_2021_2025']:+.3f} a season, "
                        f"defense allowed {summ['defense_ppa_slope_2021_2025']:+.3f} a season (descriptive slopes, not backtested).")
        tv = self.verdict("talent-adjusted-vs-development", used)
        if tv:
            text.append("Nationally the team-level development signature is "
                        + ("supported: returning cores tend to improve against their recruiting." if tv["supported"]
                           else "not supported."))
        unknowns.append("Which players improved, and by how much, is unknown: no person-level progression records are held.")
        return {"season": COMPLETE, "departments": ["roster", "player development (team level)", "research"], "answer": text,
                "evidence": ev, "national_findings": [v for v in (tv,) if v], "unknowns": unknowns}

    def exploitable_weaknesses(self, tid, prog, used):
        s = self.season(tid)
        if s is None:
            return None
        rk = self.ranks(tid, s, used)
        weak = [r for r in sorted(rk, key=lambda r: r["percentile"]) if r["percentile"] <= 0.4][:4]
        text, unknowns = [], []
        if weak:
            text.append("Lowest national standing in " + str(s) + ": " + "; ".join(
                f"{r['measure']} ({_place(r['rank'], r['of'])})" for r in weak) + ".")
            for r in weak:
                m = r["measure"]
                if "allowed" in m and ("Rushing" in m or "success" in m):
                    text.append("A run defense this far down the rankings invites a patient run game; whether it is a front, fit or "
                                "personnel problem cannot be told from the record.")
                elif "Passing" in m or "explosiveness allowed" in m:
                    text.append("Pass defense ranks low here; the record cannot say whether coverage, rush or alignment is the cause.")
                elif "Sacks allowed" in m:
                    text.append("Pass protection gives up sacks at a high rate: quick game and screens are the usual answer to "
                                "pressure, but the record cannot attribute the sacks.")
                elif "Turnover" in m:
                    text.append("Turnover margin is low; nationally it is among the least persistent measures (see the sustainability "
                                "answer).")
        else:
            text.append(f"No measure falls in the bottom 40% of FBS in {s}; the program has no clear statistical weak point.")
        unknowns += ["Opponent-specific matchups and play-level tendencies are not in the catalog; these are rankings, not a "
                     "scouting report."]
        return {"season": s, "departments": ["offense", "defense", "research"], "answer": text, "evidence": weak,
                "national_findings": [], "unknowns": unknowns}

    def sustainable_measures(self, tid, prog, used):
        s = self.season(tid)
        if s is None:
            return None
        per = self.persistence()
        rk = [r for r in self.ranks(tid, s, used) if r["percentile"] >= 0.75 or r["percentile"] <= 0.25]
        text, ev = [], []
        for r in sorted(rk, key=lambda r: -abs(r["percentile"] - 0.5))[:6]:
            pr, n = per[r["measure"]]
            if pr is None:
                continue
            ev.append({**r, "national_year_to_year_r": pr, "pairs": n})
            side = "strength" if r["percentile"] >= 0.75 else "weakness"
            text.append(f"{r['measure']} ({side}, {_place(r['rank'], r['of'])}): nationally it carries over at r {pr:.2f}, so "
                        + ("it is likely to persist." if pr >= 0.5 else "about half of it tends to carry over." if pr >= 0.3
                           else "it tends to move back toward average."))
        oc = self.verdict("out-of-sample-contributions", used)
        if oc:
            f = oc["result"]["next_season_r"]
            text.append(f"Out of sample, this season's success-rate differential predicts next season's margin at r {f['eff']:.2f}, "
                        f"finishing at {f['fin']:.2f}, explosiveness at {f['exp']:.2f}.")
        return {"season": s, "departments": ["offense", "defense", "research"], "answer": text, "evidence": ev,
                "national_findings": [v for v in (oc,) if v],
                "unknowns": ["Persistence is national; this program's own carry-over is not separately estimated."]}

    def future_changes(self, tid, prog, used):
        text, ev, unknowns = [], [], []
        roster = prog["roster"]["by_season"]
        if roster:
            x = roster[-1]
            if x.get("returning_ppa_share") is not None:
                text.append(f"Returning production into {x['season']}: {x['returning_ppa_share'] * 100:.0f}% "
                            f"({_place(x['returning_rank'], x['of'])}).")
            if x.get("portal_net") is not None:
                text.append(f"Transfer portal {x['season']}: {x['portal_in']} in, {x['portal_out']} out (net {x['portal_net']:+d}).")
            ev.append(x)
        coach = next((c for c in reversed(prog["coaching"]["by_season"]) if c.get("consecutive_observed_seasons") is not None), None)
        ca = prog.get("coaching_association")
        if coach:
            text.append(f"Coaching continuity: {coach['consecutive_observed_seasons']} consecutive observed seasons through "
                        f"{coach['season']} with the same dominant head coach" + (f"; nationally a change goes with {ca['matched_difference_points']:+.1f} points the "
                                                 "next season after controls." if ca else "."))
        rec = prog["recruiting"]["by_season"]
        if len(rec) >= 4:
            recent = statistics.fmean(r["mean_grade_rank"] for r in rec[-2:])
            older = statistics.fmean(r["mean_grade_rank"] for r in rec[-4:-2])
            text.append(f"Recruiting class rank averaged {recent:.0f} in the last two classes against {older:.0f} in the two before: "
                        + ("incoming talent is improving." if recent < older - 5 else "incoming talent is declining."
                           if recent > older + 5 else "incoming talent is roughly unchanged."))
        moves = [y for (y, c), (_, c0) in zip(prog["conference_history"][1:], prog["conference_history"]) if c != c0]
        if moves:
            text.append(f"Conference changes in {', '.join(map(str, moves))}.")
        if prog["implications"]:
            text.append(prog["implications"][0]["statement"])
        unknowns += ["Staff hires, injuries and portal moves after the latest filed record are unknown.",
                     "Rule changes (roster cap, eligibility) apply to every program; their program-specific effect is not estimated."]
        return {"season": COMPLETE, "departments": ["roster", "coaching (team level)", "recruiting", "research"], "answer": text,
                "evidence": ev, "national_findings": [], "unknowns": unknowns}

    # ------------------------------------------------------------ entry points
    def answer(self, tid, keys=None):
        prog = build_program(self.league, tid)
        out = []
        for key in keys or QUESTIONS:
            used = set()
            a = getattr(self, key.replace("-", "_"))(tid, prog, used)
            if a is None:
                out.append({"key": key, "question": QUESTIONS[key], "answer": [], "unknowns": [
                    "Not answerable: the catalog holds no unit measures for this program in a complete season."]})
                continue
            for f in a["national_findings"]:
                f["contradictions"] = f["contradictions"][:5]
            out.append({"key": key, "question": QUESTIONS[key], **a, "public_knowledge": self.public(key),
                        "evidence_basis": {"statistical_indicators": len(a["evidence"]), "verified_tactical_observations": 0,
                                           "note": STATISTICAL_ONLY},
                        "sources": sorted(used)})
        return {"schema": "cfa-football-answers/1", "program_id": tid, "team": prog["team"], "conference": prog["conference"],
                "answers": out, "scope": "Team-level catalog records and national research studies only. No player is named "
                "or evaluated, no scheme is inferred, and the protected prediction engine is not used."}


APP_KEYS = ["success-factors", "unit-interaction", "talent-outperformance", "multi-season-development",
            "exploitable-weaknesses", "sustainable-measures", "future-changes"]


def for_app(answers):
    """The compact form published inside each program file: the readable answer, what it rests on and what stays unknown.
    Evidence rows are counted rather than embedded; every figure the reader sees is in the answer text."""
    return {"schema": "cfa-football-answers/1", "evidence_note": STATISTICAL_ONLY, "scope": answers["scope"],
            "answers": [{"key": a["key"], "question": a["question"], "answer": a["answer"], "unknowns": a.get("unknowns", []),
                         "national_findings": [{"study": f["study"], "supported": f["supported"]} for f in a.get("national_findings", [])],
                         "public_knowledge": [{"title": p["title"], "status": p["status"]} for p in a.get("public_knowledge", [])],
                         "statistical_indicators": (a.get("evidence_basis") or {}).get("statistical_indicators", 0),
                         "records_cited": len(a.get("sources", []))} for a in answers["answers"]]}


def to_markdown(result):
    """A readable rendering of one or more program answer sets (used for the committed demonstration)."""
    lines = []
    for prog in result["programs"]:
        lines += [f"## {prog['team']} ({prog['conference']})", ""]
        for a in prog["answers"]:
            lines += [f"### {a['question']}", ""]
            lines += [f"- {t}" for t in a["answer"]] or ["- Not answerable from the catalog."]
            if a.get("departments"):
                lines.append(f"- *Departments combined:* {', '.join(a['departments'])}")
            if a.get("national_findings"):
                lines.append("- *National studies used:* " + ", ".join(
                    f"{f['study']} ({'supported' if f['supported'] else 'not supported'})" for f in a["national_findings"]))
            if a.get("public_knowledge"):
                lines.append("- *Public knowledge:* " + ", ".join(f"{p['title']} [{p['status']}]" for p in a["public_knowledge"]))
            lines += [f"- *Unknown:* {u}" for u in a.get("unknowns", [])]
            if a.get("sources"):
                lines.append(f"- *Catalog records cited:* {len(a['sources'])}")
            lines.append("")
    return "\n".join(lines)


def analyst(catalog, season=2026):
    from . import public_knowledge as pk
    from .discovery import load_all
    from .importers import source
    return Analyst(League(catalog, season), load_all(source(pk.LEDGER)))


def main(argv=None):
    from .catalog import Catalog
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default="build/knowledge")
    ap.add_argument("--team", action="append", help="Program name (repeatable); omit for every FBS program")
    ap.add_argument("--out")
    ap.add_argument("--markdown", action="store_true", help="Write readable Markdown instead of JSON")
    args = ap.parse_args(argv)
    root = Path(args.root)
    a = analyst(Catalog(root / "catalog.sqlite", root / "objects"))
    names = {n: t for t, n in a.league.members.items()}
    teams = args.team or sorted(names)
    missing = [t for t in teams if t not in names]
    if missing:
        raise SystemExit(f"Not an FBS program this season: {', '.join(missing)}")
    result = {"programs": [a.answer(names[t]) for t in teams]}
    text = to_markdown(result) if args.markdown else json.dumps(result, indent=1, default=str)
    if args.out:
        Path(args.out).write_text(text)
    else:
        print(text)


if __name__ == "__main__":
    main()
