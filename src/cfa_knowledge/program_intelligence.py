"""Program intelligence: one structured file per active FBS program, assembled only from catalog records.

Reusable for every program in the current season's FBS membership. Each element is labelled with what kind of knowledge
it is (fact, derived statistic, research finding, hypothesis or evidence gap) and cites the catalog records it came
from, so nothing is a generic description. No scheme labels, player evaluations or named people are produced: the
catalog holds team-level coaching, recruiting and roster measures only.

    PYTHONPATH=src python -m cfa_knowledge.program_intelligence --root build/knowledge --team "Texas Tech"
"""
from __future__ import annotations

import json
import statistics
from collections import defaultdict

from .eighth_studies import EQUIVALENCE_MARGIN, classify_trajectory
from .identity import cfa_id
from .priority_studies import CAP, fit_ratings

HISTORY = range(2014, 2026)  # 2014-2015 from the owner-approved backfill (sixth pass)
STAT_KEYS = {  # offense measure: (numerator, denominator, higher is better for the offense)
    "points_per_drive": ("drive_pts", "drives", True), "success_rate": ("succ", "plays", True),
    "explosive_rate": ("expl", "plays", True), "yards_per_play": ("yards", "plays", True),
    "red_zone_td_rate": ("rz_td", "rz_trips", True), "third_down_rate": ("third_conv", "third", True),
    "sack_rate": ("sacks", "db", False),
}
LABELS = {"points_per_drive": "Points per drive", "success_rate": "Success rate", "explosive_rate": "Explosive-play rate",
          "yards_per_play": "Yards per play", "red_zone_td_rate": "Red-zone touchdown rate",
          "third_down_rate": "Third-down conversion rate", "sack_rate": "Sack rate (per dropback)"}
SCOPE = ("Team-level records only. No scheme labels, player evaluations or named people: the catalog holds no permitted "
         "charting, film or name rights. Research ratings are least-squares margin ratings for research, not the protected "
         "prediction engine.")


def _rank(values, key, higher=True):
    order = sorted(values, key=lambda k: values[k], reverse=higher)
    return {k: i + 1 for i, k in enumerate(order)}.get(key), len(order)


class League:
    """League-wide tables computed once, so every program's file is ranked against the same population."""

    def __init__(self, catalog, season=2026):
        self.catalog, self.season = catalog, season
        current = lambda kind: catalog.current([kind])
        self.members = {}
        self.conference = defaultdict(dict)
        for r in current("membership"):
            p = r["payload"]
            if p.get("level") == "FBS" and p.get("team_id"):
                self.conference[p["team_id"]][p["season"]] = (p.get("conference"), r["record_id"])
                if p["season"] == season:
                    self.members[p["team_id"]] = p["team"]
        self.name = {}
        self.records = {}
        for r in current("historical_record"):
            p = r["payload"]
            self.records[(p["team_id"], p["season"])] = r
            self.name.setdefault(p["team_id"], p["entry"]["team"])
        self.name.update(self.members)
        by = lambda kind, key="program_id": {(r["payload"].get(key), r["payload"]["season"]): r for r in current(kind)}
        self.recruiting, self.coaching, self.continuity = by("recruiting_class_snapshot"), by("coaching_measure"), by("continuity_measure")
        self.staff = {r["payload"]["program_id"]: r for r in current("staff_context")}
        self.cohort = {r["payload"]["program_id"]: r for r in current("acquisition_cohort")}
        self.history = {r["payload"]["program_id"]: r for r in current("program_history")}
        self._ratings()
        self._stats()
        self._polls()
        self.findings = {r["payload"].get("question"): r for r in current("finding") + current("null_result")}
        self._acquired()

    def study(self, key):
        """The current verdict record of a registered study (finding or null result), or None."""
        for kind in ("finding", "null_result"):
            r = self.catalog.resolve(cfa_id(kind, "investigations/" + key))
            if r["available"] and r["payload"].get("status") != "superseded":
                return r
        return None

    def _acquired(self):
        """Team-season tables from the approved acquisition, plus league-wide ranks and recruiting residuals."""
        from .sixth_studies import context
        ctx = context(self.catalog)
        self.ctx = ctx
        from . import expertise
        self.expertise_entries = {e["id"]: (d, e) for d, e in expertise.entries()}
        fbs_of = lambda s: {t for t, by in self.conference.items() if s in by}
        self.adv, self.special, self.returning, self.portal = (ctx.tables[k] for k in
                                                                ("derived_metric", "special_teams_stat", "development_measure", "retention_cohort"))
        self.adv_pop, self.net_start, self.ret_pop, self.resid = defaultdict(dict), defaultdict(dict), defaultdict(dict), defaultdict(dict)
        for (t, s), r in self.adv.items():
            a = r["payload"]["advanced"]
            if t in fbs_of(s):
                for side in ("offense", "defense"):
                    for f in ("ppa", "successRate"):
                        v = (a.get(side) or {}).get(f)
                        if v is not None:
                            self.adv_pop[(s, side, f)][t] = v
        for (t, s), r in self.special.items():
            st = r["payload"]["special_teams"]
            if t in fbs_of(s) and st.get("offense_average_start") is not None and st.get("defense_average_start") is not None:
                self.net_start[s][t] = st["defense_average_start"] - st["offense_average_start"]
        for (t, s), r in self.returning.items():
            v = r["payload"]["returning_production"].get("percentPPA")
            if v is not None and t in fbs_of(s):
                self.ret_pop[s][t] = v
        # Recruiting effectiveness: residual of the research rating on four-class talent, fitted within each season.
        for s in HISTORY:
            rows = [(t, self.ratings[s][t], ctx.talent(t, s)[0]) for t in self.ratings.get(s, {})]
            rows = [x for x in rows if x[2] is not None]
            if len(rows) < 30:
                continue
            fit = statistics.linear_regression([x[2] for x in rows], [x[1] for x in rows])
            for t, y, x in rows:
                self.resid[s][t] = y - fit.intercept - fit.slope * x

    def _ratings(self):
        games = defaultdict(list)
        self.home = defaultdict(lambda: [0, 0])
        self.current_record = defaultdict(lambda: {"wins": 0, "losses": 0, "fbs_wins": 0, "fbs_losses": 0, "points_for": 0, "points_against": 0})
        fbs = lambda tid, s: s in self.conference.get(tid, {})
        for r in self.catalog.current(["game"]):
            p = r["payload"]
            if not (p.get("completed") and p.get("home_score") is not None and p.get("away_score") is not None
                    and p.get("home_id") and p.get("away_id")):
                continue
            s = p["season"]
            # Current-season games carry no division fields; FBS status then comes from that season's memberships.
            home_fbs = p.get("home_division") == "FBS" or (p.get("home_division") is None and fbs(p["home_id"], s))
            away_fbs = p.get("away_division") == "FBS" or (p.get("away_division") is None and fbs(p["away_id"], s))
            if s == self.season:
                for tid, pf, pa, opp_fbs, own in ((p["home_id"], p["home_score"], p["away_score"], away_fbs, home_fbs),
                                                  (p["away_id"], p["away_score"], p["home_score"], home_fbs, away_fbs)):
                    if own:
                        rec = self.current_record[tid]
                        won = pf > pa
                        rec["wins" if won else "losses"] += 1
                        if opp_fbs:
                            rec["fbs_wins" if won else "fbs_losses"] += 1
                        rec["points_for"] += pf; rec["points_against"] += pa
            if home_fbs and away_fbs:
                games[p["season"]].append({"home": p["home_id"], "away": p["away_id"], "neutral": bool(p.get("neutral_site")),
                                           "margin": p["home_score"] - p["away_score"]})
                if not p.get("neutral_site") and p["season"] in HISTORY:
                    rec = self.home[p["home_id"]]
                    rec[0 if p["home_score"] > p["away_score"] else 1] += 1
        self.ratings = {s: fit_ratings(g)[0] for s, g in games.items() if len(g) >= 150}
        self.rating_games = {s: len(g) for s, g in games.items()}

    def _stats(self):
        acc = defaultdict(lambda: defaultdict(float))
        pairs = defaultdict(list)
        for r in self.catalog.current(["team_game_stat"]):
            e = r["payload"]["entry"]
            if e.get("team_fbs") and e.get("opp_fbs") and e.get("has_plays") and (e.get("off") or {}).get("plays") and e.get("pf") is not None:
                pairs[e["game_id"]].append((r["payload"].get("team_id"), e))
        for pair in pairs.values():
            if len(pair) != 2:
                continue
            for (tid, me), (_, them) in (pair, pair[::-1]):
                t = acc[(tid, me["season"])]
                t["games"] += 1
                for f, v in me["off"].items():
                    if isinstance(v, (int, float)):
                        t["o_" + f] += v
                for f, v in them["off"].items():
                    if isinstance(v, (int, float)):
                        t["d_" + f] += v
        self.stats = {}
        for k, t in acc.items():
            if t["games"] < 3:
                continue
            row = {"games": int(t["games"]),
                   "turnover_margin_per_game": (t["d_turnovers"] - t["o_turnovers"]) / t["games"]}
            for name, (num, den, _) in STAT_KEYS.items():
                for side in ("o", "d"):
                    row[f"{side}_{name}"] = t[f"{side}_{num}"] / t[f"{side}_{den}"] if t[f"{side}_{den}"] else None
            self.stats[k] = row

    def _polls(self):
        self.polls = defaultdict(lambda: {"weeks": 0, "best": None, "final": None, "preseason": None, "releases": 0})
        self.poll_releases = defaultdict(int)
        for r in self.catalog.current(["historical_ranking_snapshot"]):
            p = r["payload"]
            if p.get("poll") != "AP" or "teams" not in p or "label" not in p:
                continue
            self.poll_releases[p["season"]] += 1
            for name, v in p["teams"].items():
                tid, rank = v.get("team_id"), v.get("rank")
                if not tid or not isinstance(rank, int):
                    continue
                x = self.polls[(tid, p["season"])]
                x["weeks"] += 1
                x["best"] = rank if x["best"] is None else min(x["best"], rank)
                if p["label"] == "Final":
                    x["final"] = rank
                if p["label"] == "Preseason":
                    x["preseason"] = rank


def _ref(record):
    return f"{record['record_id']}@{record['version']}"


def build_program(league: League, tid: str):
    name = league.name.get(tid, tid)
    refs = set()

    def take(r):
        if r:
            refs.add(_ref(r))
        return r
    seasons = []
    for s in list(HISTORY) + [league.season]:
        rec = take(league.records.get((tid, s)))
        e = rec["payload"]["entry"] if rec else (league.current_record.get(tid) if s == league.season else None)
        rating = league.ratings.get(s, {}).get(tid)
        rank = _rank(league.ratings[s], tid) if rating is not None else (None, None)
        poll = league.polls.get((tid, s))
        st = league.stats.get((tid, s))
        conf = league.conference.get(tid, {}).get(s)
        seasons.append({
            "season": s, "conference": conf[0] if conf else None,
            "record": {"wins": e["wins"], "losses": e["losses"], "ties": e.get("ties", 0), "fbs_wins": e.get("fbs_wins"),
                       "fbs_losses": e.get("fbs_losses"), "points_for": e.get("points_for"), "points_against": e.get("points_against")} if e else None,
            "research_rating": round(rating, 2) if rating is not None else None,
            "research_rating_rank": rank[0], "rated_programs": rank[1],
            "ap": {k: poll[k] for k in ("weeks", "best", "final", "preseason")} if poll else {"weeks": 0, "best": None, "final": None, "preseason": None},
            "ap_releases": league.poll_releases.get(s, 0),
            "partial_season": s == league.season,
            "stat_games": st["games"] if st else 0,
        })
    complete = [x for x in seasons if not x["partial_season"] and x["research_rating"] is not None]
    recent = [x["research_rating"] for x in complete if x["season"] >= 2023]
    prior = [x["research_rating"] for x in complete if 2019 <= x["season"] <= 2022 and x["season"] != 2020]
    slope = None
    last5 = [(x["season"], x["research_rating"]) for x in complete if x["season"] >= 2021]
    interval = None
    if len(last5) >= 4:
        xs, ys = [a for a, _ in last5], [b for _, b in last5]
        fit = statistics.linear_regression(xs, ys)
        slope = fit.slope
        # 95% interval for the slope from the residual spread (t with n-2 degrees of freedom; 4-5 seasons only, so wide).
        mx = statistics.fmean(xs)
        resid = sum((y - fit.intercept - fit.slope * x) ** 2 for x, y in zip(xs, ys))
        se = (resid / (len(xs) - 2) / sum((x - mx) ** 2 for x in xs)) ** 0.5
        t = {2: 4.303, 3: 3.182}[len(xs) - 2]
        interval = [round(slope - t * se, 2), round(slope + t * se, 2)]
    wins = [x["record"] for x in seasons if x["record"] and not x["partial_season"]]
    total_w, total_l = sum(r["wins"] for r in wins), sum(r["losses"] for r in wins)
    trajectory = {
        "kind": "derived_statistic",
        "recent_mean_rating_2023_2025": round(statistics.fmean(recent), 2) if recent else None,
        "prior_mean_rating_2019_2022_excl_2020": round(statistics.fmean(prior), 2) if prior else None,
        "change": round(statistics.fmean(recent) - statistics.fmean(prior), 2) if recent and prior else None,
        "slope_points_per_season_2021_2025": round(slope, 2) if slope is not None else None,
        "slope_95_interval": interval,
        "direction": classify_trajectory(interval),
        "equivalence_margin_points_per_season": EQUIVALENCE_MARGIN,
        "fixed_rule_direction": (None if slope is None else "rising" if slope > 1 else "falling" if slope < -1 else "steady"),
        "distinguishable_from_flat": None if interval is None else (interval[0] > 0 or interval[1] < 0),
        "definition": "Research rating = points better than an average FBS team on a neutral field (margins capped at "
                      f"{CAP}). 'Rising' or 'falling' is used only when the 95% interval of the 2021-2025 slope excludes zero. "
                      f"'Steady' means the whole interval lies within +/-{EQUIVALENCE_MARGIN} points per season (the program "
                      "demonstrably did not move); 'inconclusive' means the interval includes zero but is too wide to show "
                      "steadiness (five seasons are rarely enough). The earlier fixed rule "
                      "(a slope beyond one point per season) is kept for comparison. The trajectory backtest found that neither "
                      "label predicts the next three seasons better than no change, so the label describes the past only.",
    }
    tb = league.study("trajectory-label-backtest")
    if tb:
        take(tb)
        trajectory["backtest"] = {"verdict": tb["payload"]["conclusion"], "study": "trajectory-label-backtest",
                                  "mae_trend": tb["payload"]["result"].get("mae_trend"),
                                  "mae_no_change": tb["payload"]["result"].get("mae_no_change")}
    # Historical comparisons: the program against its own earlier era, and the programs whose earlier five-season
    # path most resembles its 2021-2025 path, with what followed for them (precedent, not a forecast).
    rating = lambda t, y: league.ratings.get(y, {}).get(t)
    own = [rating(tid, y) for y in range(2021, 2026)]
    comparisons = {"kind": "derived_statistic"}
    early = [v for v in (rating(tid, y) for y in range(2014, 2018)) if v is not None]
    late = [v for v in (rating(tid, y) for y in range(2022, 2026)) if v is not None]
    if early and late:
        comparisons["era_2014_2017_mean"] = round(statistics.fmean(early), 2)
        comparisons["era_2022_2025_mean"] = round(statistics.fmean(late), 2)
        comparisons["era_change"] = round(statistics.fmean(late) - statistics.fmean(early), 2)
    if None not in own:
        cands = []
        for other in league.conference:
            for start in range(2014, 2017):
                path = [rating(other, y) for y in range(start, start + 5)]
                after = rating(other, start + 5)
                if None in path or after is None or other == tid:
                    continue
                d = (sum((a - b) ** 2 for a, b in zip(path, own)) / 5) ** 0.5
                cands.append((d, other, start, path, after))
        cands.sort(key=lambda c: c[0])
        comparisons["analogs"] = [{"team": league.name.get(o, o), "seasons": f"{st}-{st + 4}", "distance_points": round(d, 2),
                                   "path": [round(v, 1) for v in path], "next_season": st + 5, "next_season_rating": round(after, 1),
                                   "next_season_change": round(after - path[-1], 1)} for d, o, st, path, after in cands[:3]]
        comparisons["analog_note"] = ("Closest earlier five-season rating paths (root-mean-square distance in rating points, 2014-2021 "
                                      "windows). What followed for them is precedent, not a forecast; three analogs are too few to "
                                      "estimate anything.")
    # Offense and defense development 2014-2025 (provider advanced measures), ranked among FBS programs each season.
    development = []
    for y in HISTORY:
        r = take(league.adv.get((tid, y)))
        if not r:
            continue
        a = r["payload"]["advanced"]
        row = {"season": y}
        for side, higher in (("offense", True), ("defense", False)):
            for f, label in (("ppa", "ppa"), ("successRate", "success_rate")):
                v = (a.get(side) or {}).get(f)
                pop = league.adv_pop.get((y, side, f), {})
                row[f"{side}_{label}"] = round(v, 4) if v is not None else None
                row[f"{side}_{label}_rank"] = _rank(pop, tid, higher)[0] if tid in pop else None
        row["of"] = len(league.adv_pop.get((y, "offense", "ppa"), {}))
        development.append(row)
    def unit_trend(field):
        pts = [(d["season"], d[field]) for d in development if d[field] is not None and d["season"] >= 2021]
        if len(pts) < 4:
            return None
        return round(statistics.linear_regression([a for a, _ in pts], [b for _, b in pts]).slope, 4)
    development_summary = {"offense_ppa_slope_2021_2025": unit_trend("offense_ppa"), "defense_ppa_slope_2021_2025": unit_trend("defense_ppa"),
                           "note": "Predicted points added per play (offense: higher is better; defense: lower allowed is better). "
                                   "Slopes are descriptive; unit trends were not backtested."}
    # Special teams: net starting field position (defense start minus offense start), FBS rank each season.
    special = []
    for y in HISTORY:
        r = take(league.special.get((tid, y)))
        if not r:
            continue
        st = r["payload"]["special_teams"]
        pop = league.net_start.get(y, {})
        special.append({"season": y, "net_start_yards": round(pop[tid], 2) if tid in pop else None,
                        "net_start_rank": _rank(pop, tid)[0] if tid in pop else None, "of": len(pop),
                        "kick_return_average": st.get("kickReturn_average"), "punt_return_average": st.get("puntReturn_average")})
    # Recruiting effectiveness: performance against four-class talent (team level).
    effectiveness = [{"season": y, "rating_minus_talent_expectation": round(league.resid[y][tid], 2),
                      "rank": _rank(league.resid[y], tid)[0], "of": len(league.resid[y])} for y in HISTORY if tid in league.resid.get(y, {})]
    eff_mean = round(statistics.fmean(e["rating_minus_talent_expectation"] for e in effectiveness), 2) if effectiveness else None
    # Roster development: returning production and transfer-portal counts (team level, counts only).
    roster = []
    for y in list(HISTORY) + [league.season]:
        rp = take(league.returning.get((tid, y)))
        pc = take(league.portal.get((tid, y)))
        if not (rp or pc):
            continue
        ret = rp["payload"]["returning_production"] if rp else {}
        pop = league.ret_pop.get(y, {})
        counts = (pc["payload"].get("portal_counts") or {}) if pc else {}
        roster.append({"season": y, "returning_ppa_share": round(ret["percentPPA"], 3) if ret.get("percentPPA") is not None else None,
                       "returning_rank": _rank(pop, tid)[0] if tid in pop else None, "of": len(pop),
                       "portal_in": counts.get("transfers_in"), "portal_out": counts.get("transfers_out"), "portal_net": counts.get("net")})
    # Offense and defense: latest complete season and current season, ranked among FBS programs.
    unit = {}
    for s in (2025, league.season):
        st = league.stats.get((tid, s))
        if not st:
            continue
        pop = {k[0]: v for k, v in league.stats.items() if k[1] == s and v["games"] >= 5}
        rows = []
        for key, (_, _, higher) in STAT_KEYS.items():
            for side, better_high in (("o", higher), ("d", not higher)):
                v = st.get(f"{side}_{key}")
                vals = {t: r[f"{side}_{key}"] for t, r in pop.items() if r.get(f"{side}_{key}") is not None}
                rk = _rank(vals, tid, better_high) if v is not None and tid in vals else (None, len(vals))
                rows.append({"unit": "offense" if side == "o" else "defense", "measure": LABELS[key],
                             "value": round(v, 4) if v is not None else None, "rank": rk[0], "of": rk[1]})
        tm = {t: r["turnover_margin_per_game"] for t, r in pop.items()}
        rows.append({"unit": "team", "measure": "Turnover margin per game", "value": round(st["turnover_margin_per_game"], 3),
                     "rank": _rank(tm, tid)[0] if tid in tm else None, "of": len(tm)})
        unit[str(s)] = {"kind": "derived_statistic", "games": st["games"], "partial_season": s == league.season, "measures": rows}
    # Coaching and roster continuity (team level).
    coaching = []
    for s in list(HISTORY) + [league.season]:
        c = take(league.coaching.get((tid, s)))
        r = take(league.continuity.get((tid, s)))
        if c or r:
            cm = c["payload"]["coaching"] if c else {}
            coaching.append({"season": s, "same_dominant_coach_as_prior": cm.get("same_dominant_coach_as_prior_season"),
                             "consecutive_observed_seasons": cm.get("consecutive_observed_seasons"),
                             "unambiguous": cm.get("unambiguous_dominant_coach"),
                             "roster_retained_share": round(r["payload"]["roster"]["retained_share_of_prior_roster"], 3)
                             if r and r["payload"].get("roster", {}).get("retained_share_of_prior_roster") is not None else None})
    staff = take(league.staff.get(tid))
    # Recruiting: class grades with national percentile among FBS programs that season.
    recruiting = []
    for s in list(HISTORY) + [league.season]:
        rr = take(league.recruiting.get((tid, s)))
        if not rr:
            continue
        g = rr["payload"]["recruiting"]
        pop = {k[0]: v["payload"]["recruiting"].get("mean_publisher_grade") for k, v in league.recruiting.items() if k[1] == s}
        pop = {k: v for k, v in pop.items() if v is not None}
        rk = _rank(pop, tid) if g.get("mean_publisher_grade") is not None else (None, len(pop))
        recruiting.append({"season": s, "signees": g.get("players"), "mean_stars": round(g["mean_stars"], 2) if g.get("mean_stars") else None,
                           "blue_chip_share": round(g["blue_chip_share"], 3) if g.get("blue_chip_share") is not None else None,
                           "mean_grade_rank": rk[0], "of": rk[1]})
    cohort = take(league.cohort.get(tid))
    hist = take(league.history.get(tid))
    # Research findings applied to this program (each states the program's own numbers next to the finding).
    findings = []
    h = league.home.get(tid)
    if h and sum(h):
        findings.append({"kind": "research_finding", "study": "home-field-opponent-adjusted",
                         "statement": f"Home record against FBS opponents 2014-2025: {h[0]}-{h[1]}. Across FBS, home field is worth about "
                                      "2.2 points once team strength is removed (raw home margin about 4.2), so raw home records "
                                      "overstate home advantage."})
    st25 = league.stats.get((tid, 2025))
    if st25:
        tm = st25["turnover_margin_per_game"]
        findings.append({"kind": "research_finding", "study": "turnover-margin-within-season",
                         "statement": f"2025 turnover margin {tm:+.2f} per game. Turnover margin repeats far less than yards-per-play "
                                      "margin (split-half r about 0.14 against 0.52), so an extreme margin is expected to move toward zero."})
    if recruiting:
        findings.append({"kind": "research_finding", "study": "recruiting-talent-vs-future-wins",
                         "statement": "Four-class recruiting grade is associated with win percentage over the next three seasons "
                                      "beyond recent results (partial r about 0.34); latest class grade rank: "
                                      f"{recruiting[-1]['mean_grade_rank']} of {recruiting[-1]['of']}."})
    if cohort:
        v = cohort["payload"]["average_wins_above_recruiting_baseline"]
        findings.append({"kind": "research_finding", "study": "recruiting residual cohort (research-only)",
                         "statement": f"Average {v:+.2f} wins per season relative to a recruiting-based baseline across "
                                      f"{cohort['payload']['heldout_seasons']} held-out seasons. Not a coaching or development ranking."})
    # Findings from the sixth-pass studies, each stated next to this program's own numbers.
    def verdict(key):
        r = take(league.study(key))
        return r["payload"] if r else None
    rp = verdict("returning-production-vs-improvement")
    latest_ret = next((x for x in reversed(roster) if x["returning_ppa_share"] is not None), None)
    if rp and latest_ret:
        findings.append({"kind": "research_finding", "study": "returning-production-vs-improvement",
                         "statement": f"{latest_ret['season']} returning production {latest_ret['returning_ppa_share'] * 100:.0f}% "
                                      f"(rank {latest_ret['returning_rank']} of {latest_ret['of']}). Nationally, each 10 percentage points of "
                                      f"returning production goes with about {rp['result']['points_per_10pct_returning']:+.2f} rating points of "
                                      "change after regression to the mean: a real but small association."})
    stc = verdict("special-teams-contribution")
    latest_st = next((x for x in reversed(special) if x["net_start_yards"] is not None), None)
    if stc and latest_st:
        findings.append({"kind": "research_finding", "study": "special-teams-contribution",
                         "statement": f"{latest_st['season']} net starting field position {latest_st['net_start_yards']:+.1f} yards "
                                      f"(rank {latest_st['net_start_rank']} of {latest_st['of']}). Nationally each yard goes with about "
                                      f"{stc['result']['points_per_yard_net_start']:+.2f} rating points beyond efficiency; return averages "
                                      f"barely repeat from year to year (r about {stc['result']['persistence']['kr']['year_to_year_r']:.2f} for kick returns)."})
    rr = verdict("recruiting-residual-persistence")
    if rr and effectiveness:
        findings.append({"kind": "research_finding", "study": "recruiting-residual-persistence",
                         "statement": f"Performance against recruiting talent averaged {eff_mean:+.1f} rating points per season across "
                                      f"{len(effectiveness)} seasons. Nationally the residual repeats (r about "
                                      f"{rr['result']['residual_year_to_year_r']:.2f}), mostly because team strength persists."})
    # Coaching: the matched national association (D-11), attached when this program changed head coach recently.
    coach = verdict("coaching-change-matched")
    recent_change = [c["season"] for c in coaching if c["same_dominant_coach_as_prior"] is False and c["season"] >= 2022]
    coaching_association = None
    if coach:
        res = coach["result"]
        coaching_association = {"kind": "research_finding", "study": "coaching-change-matched", "applies": bool(recent_change),
                                "change_seasons_since_2022": recent_change,
                                "matched_difference_points": res.get("matched_difference_points"), "interval_95": res.get("interval_95"),
                                "controls": "prior rating (regression to the mean) and four-class recruiting talent",
                                "statement": (f"Nationally, programs in the season after a head-coach change changed by about "
                                              f"{res.get('matched_difference_points'):+.1f} rating points relative to matched programs without one "
                                              f"(95% {res['interval_95'][0]:+.1f} to {res['interval_95'][1]:+.1f}). An association, not a measure "
                                              "of any coach.")}
    # Strengths and weaknesses: factual ranks in the top or bottom fifth of FBS in the latest complete season.
    strengths, weaknesses = [], []
    def place(label, rank, of, season):
        if rank and of:
            row = {"measure": label, "rank": rank, "of": of, "season": season}
            if rank <= of / 5:
                strengths.append(row)
            elif rank > of * 4 / 5:
                weaknesses.append(row)
    for m in (unit.get("2025") or {}).get("measures", []):
        place(("" if m["unit"] == "team" else m["unit"].capitalize() + ": ") + m["measure"], m["rank"], m["of"], 2025)
    if latest_st:
        place("Net starting field position", latest_st["net_start_rank"], latest_st["of"], latest_st["season"])
    if effectiveness:
        place("Performance against recruiting talent", effectiveness[-1]["rank"], effectiveness[-1]["of"], effectiveness[-1]["season"])
    # Predictive implications with uncertainty: research persistence only, never the protected prediction engine.
    implications = []
    sp = verdict("strength-persistence-2014-2025")
    base_season = max((y for y in league.ratings if tid in league.ratings[y]), default=None)
    if sp and sp.get("implication_basis") and base_season is not None:
        b = sp["implication_basis"]
        now_rating = league.ratings[base_season][tid]
        mid = b["intercept"] + b["slope"] * now_rating
        half = 1.96 * b["residual_sd"]
        implications.append({"kind": "derived_statistic", "study": "strength-persistence-2014-2025",
                             "from_season": base_season, "provisional": base_season == league.season,
                             "next_season_rating_range": [round(mid - half, 1), round(mid + half, 1)], "midpoint": round(mid, 1),
                             "statement": (f"From a {base_season} research rating of {now_rating:+.1f}, twelve seasons of persistence put the "
                                           f"next season around {mid:+.1f} (95% range {mid - half:+.1f} to {mid + half:+.1f}). The range is wide: "
                                           "a single season's rating leaves most of next season unknown. Research only; the protected "
                                           "prediction engine is unchanged.")})
    hypotheses = [{"kind": "hypothesis",
                   "statement": "Early-season results (weeks 1-6) carry more information about late-season games than the prior "
                                "season's rating (supported nationally); this program's 2026 early rating is not yet tested separately.",
                   "test": "Registered study: per-program out-of-sample error of early vs prior ratings."}]
    gaps = ["Special teams are team-season aggregates (returns and starting field position); kicking accuracy, punt distance and "
            "play-level special-teams outcomes are not in the catalog.",
            "Returning production and transfer-portal figures are team-level counts and shares; no player is named or evaluated, "
            "and transfer quality is not measured.",
            "Coaching continuity is team-level; coaches are not named (name decision and CFBD answer pending).",
            "No scheme, technique or player evaluation: requires permitted charting or film and expert review. Unit measures "
            "are statistical proxies, not tactical descriptions."]
    # Ninth pass: multi-department explanations of the latest complete season (indicators, evidence, football reading).
    from .demonstrations import explain
    exp_season = max((y for y in HISTORY if (tid, y) in league.adv), default=None)
    explanations = None if exp_season is None else {
        "season": exp_season,
        "lenses": explain(league.catalog, league.ctx, tid, exp_season,
                          {t for t, by in league.conference.items() if exp_season in by}, league.expertise_entries)}
    if any(x["record"] is None for x in seasons if not x["partial_season"]):
        gaps.append("Some 2014-2025 seasons have no FBS season record for this program (not FBS that season, or missing).")
    out = {
        "program_id": tid, "team": name, "season": league.season,
        "conference": league.conference.get(tid, {}).get(league.season, (None,))[0],
        "conference_history": sorted({(s, c[0]) for s, c in league.conference.get(tid, {}).items()}),
        "summary": {"kind": "fact", "seasons_2014_2025": len(wins), "wins": total_w, "losses": total_l,
                    "win_pct": round(total_w / (total_w + total_l), 4) if total_w + total_l else None,
                    "ap_final_appearances": sum(1 for x in seasons if x["ap"]["final"]),
                    "ap_weeks_ranked": sum(x["ap"]["weeks"] for x in seasons)},
        "seasons": seasons, "trajectory": trajectory, "units": unit,
        "coaching": {"kind": "derived_statistic", "by_season": coaching,
                     "current": {"continuity": staff["payload"].get("continuity"), "roster_retention": staff["payload"].get("roster_retention")}
                     if staff else None},
        "recruiting": {"kind": "derived_statistic", "by_season": recruiting},
        "report_card": {k: hist["payload"]["categories"][k] for k in hist["payload"].get("categories", {})} if hist else None,
        "comparisons": comparisons,
        "development": {"kind": "derived_statistic", "by_season": development, "summary": development_summary},
        "special_teams": {"kind": "derived_statistic", "by_season": special},
        "recruiting_effectiveness": {"kind": "derived_statistic", "by_season": effectiveness, "mean": eff_mean,
                                     "definition": "Research rating minus the rating expected from four-class recruiting talent, fitted "
                                                   "within each season among FBS programs. Team level; not player development."},
        "roster": {"kind": "derived_statistic", "by_season": roster,
                   "note": "Returning production: share of the prior season's predicted points added that returns (provider measure). "
                           "Portal: counts of transfers in and out for the transfer year; no identities."},
        "coaching_association": coaching_association,
        "strengths": strengths, "weaknesses": weaknesses,
        "strengths_definition": "Measures ranked in the top or bottom fifth of FBS in the latest complete season. Ranks, not "
                                "tactical judgments.",
        "implications": implications,
        "findings": findings, "hypotheses": hypotheses, "evidence_gaps": gaps, "scope": SCOPE, "expertise": explanations,
        "sources": sorted(refs),
    }
    # Tenth pass: the same contents sorted into the five evidence classes (facts, coaching statements, indicators,
    # tactical observations, interpretations), with the coaching-tenure association applied when the study is filed.
    from .coaching_intelligence import dossier
    tenure_study = verdict("coaching-tenure-dose")
    out["evidence_classes"] = dossier(out, tenure_study["result"] if tenure_study else None)
    return out


def build_all(catalog, season=2026):
    league = League(catalog, season)
    programs = [build_program(league, tid) for tid in sorted(league.members, key=lambda t: league.members[t])]
    return {"schema": "cfa-program-intelligence/1", "season": season, "programs": programs,
            "population": len(programs), "scope": SCOPE}


def main(argv=None):
    import argparse
    from .__main__ import open_catalog
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default="build/knowledge")
    ap.add_argument("--team", action="append")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    data = build_all(open_catalog(a.root))
    if a.team:
        data["programs"] = [p for p in data["programs"] if p["team"] in a.team]
    text = json.dumps(data, indent=1, default=list)
    if a.out:
        open(a.out, "w").write(text + "\n")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
