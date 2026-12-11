"""Sixth-pass institutional research: eleven registered studies (26 in total with the earlier fifteen).

Requirements answered: D-09 (national proxy trends), D-11 (coaching change against matched programs), E-05 (trajectory
labels with intervals, backtested), F-04 (performance against recruiting, team level), H-09 topics 15 and 19, the
trajectory-methodology review, and three studies on the owner-approved acquisition (returning production, special teams,
transfer-portal counts) plus twelve-season strength persistence on the 2014-2015 backfill.

Each study states its registration (confirmatory or exploratory, question fixed before it runs), protocol, uncertainty,
replication on two halves where the data allow it, and limitations. Statistical significance is reported but is not
treated as practical importance: each result carries a plain-language magnitude. Ratings are the research-only
least-squares margin ratings of priority_studies.fit_ratings; the protected prediction engine is not used or changed.
"""
from __future__ import annotations

import random
import statistics
from collections import defaultdict

from .investigations import RESAMPLES, SEED, Inputs, _ci, _corr, _residual, canonical
from .priority_studies import CAP, NOT_CAUSAL, fit_ratings

SEASONS = range(2014, 2026)
T95 = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262, 10: 2.228}
_CACHE = {}


# ------------------------------------------------------------------------------------------------ shared context
class Context:
    """Season ratings 2014-2025 and team-season tables, computed once per catalog state and shared by every study."""

    def __init__(self, catalog):
        self.games, self.game_records = [], []
        for g in catalog.current(["game"]):
            p = g["payload"]
            if (p.get("completed") and p.get("home_division") == "FBS" and p.get("away_division") == "FBS" and p.get("season") in SEASONS
                    and p.get("home_score") is not None and p.get("away_score") is not None and p.get("home_id") and p.get("away_id")):
                self.game_records.append(g)
                self.games.append({"season": p["season"], "home": p["home_id"], "away": p["away_id"], "neutral": bool(p.get("neutral_site")),
                                   "margin": p["home_score"] - p["away_score"], "week": p.get("week") or 0})
        by = defaultdict(list)
        for g in self.games:
            by[g["season"]].append(g)
        self.ratings, self.home = {}, {}
        for s, gs in sorted(by.items()):
            if len(gs) >= 200:
                self.ratings[s], self.home[s] = fit_ratings(gs)
        self.games_played = defaultdict(int)
        self.raw_margin = defaultdict(list)
        for g in self.games:
            self.games_played[(g["home"], g["season"])] += 1
            self.games_played[(g["away"], g["season"])] += 1
            m = max(-CAP, min(CAP, g["margin"]))
            self.raw_margin[(g["home"], g["season"])].append(m)
            self.raw_margin[(g["away"], g["season"])].append(-m)
        self.tables = {}
        for kind, key in (("membership", "team_id"), ("coaching_measure", "program_id"), ("recruiting_class_snapshot", "program_id"),
                          ("historical_record", "team_id"), ("development_measure", "program_id"), ("special_teams_stat", "program_id"),
                          ("derived_metric", "program_id"), ("retention_cohort", "program_id"), ("season_stat", "program_id")):
            t = {}
            for r in catalog.current([kind]):
                p = r["payload"]
                tid = p.get(key)
                if tid and isinstance(p.get("season"), int):
                    if kind == "membership" and p.get("level") != "FBS":
                        continue
                    if kind == "derived_metric" and "advanced" not in p:
                        continue
                    t[(tid, p["season"])] = r
            self.tables[kind] = t

    def rating(self, t, s):
        return self.ratings.get(s, {}).get(t)

    def talent(self, t, s):
        """Four-class weighted mean publisher grade (classes s-3..s), as in recruiting-talent-vs-future-wins."""
        rec = self.tables["recruiting_class_snapshot"]
        rows = [rec.get((t, y)) for y in range(s - 3, s + 1)]
        if any(r is None for r in rows):
            return None, []
        grades = [(r["payload"]["recruiting"].get("mean_publisher_grade"), r["payload"]["recruiting"].get("players") or 0) for r in rows]
        if any(g is None or n == 0 for g, n in grades):
            return None, []
        return sum(g * n for g, n in grades) / sum(n for _, n in grades), rows


DEPENDS = ("game", "membership", "coaching_measure", "recruiting_class_snapshot", "historical_record", "development_measure",
           "special_teams_stat", "derived_metric", "retention_cohort", "season_stat")


def _marker(catalog):
    """Changes whenever a record version of a kind the context reads is filed (cheap: one aggregate query)."""
    with catalog.connect() as c:
        row = c.execute("SELECT count(*), sum(v.version) FROM versions v JOIN records r ON r.id=v.record_id WHERE r.kind IN ("
                        + ",".join("?" for _ in DEPENDS) + ")", DEPENDS).fetchone()
    return tuple(row)


def context(catalog):
    key = id(catalog)
    marker = _marker(catalog)
    hit = _CACHE.get(key)
    if hit and hit[0] == marker:
        return hit[1]
    ctx = Context(catalog)
    _CACHE.clear()
    _CACHE[key] = (marker, ctx)
    return ctx


def _inputs(catalog, ctx, extra=()):
    inp = Inputs(catalog)
    for g in ctx.game_records:
        inp.take(g)
    for r in extra:
        if r:
            inp.take(r)
    return inp


def _ols(rows):
    """Least squares y ~ b0 + b1*x1 + ... (rows: (y, [x...])). Pure Python normal equations (few predictors)."""
    k = len(rows[0][1]) + 1
    xtx = [[0.0] * k for _ in range(k)]
    xty = [0.0] * k
    for y, xs in rows:
        v = [1.0, *xs]
        for i in range(k):
            xty[i] += v[i] * y
            for j in range(k):
                xtx[i][j] += v[i] * v[j]
    # Gauss-Jordan elimination
    m = [row[:] + [xty[i]] for i, row in enumerate(xtx)]
    for c in range(k):
        p = max(range(c, k), key=lambda r: abs(m[r][c]))
        m[c], m[p] = m[p], m[c]
        if abs(m[c][c]) < 1e-12:
            return [0.0] * k
        for r in range(k):
            if r != c:
                f = m[r][c] / m[c][c]
                m[r] = [a - f * b for a, b in zip(m[r], m[c])]
    return [m[i][k] / m[i][i] for i in range(k)]


def _resid(rows):
    b = _ols(rows)
    return [y - (b[0] + sum(bi * xi for bi, xi in zip(b[1:], xs))) for y, xs in rows]


def _r2(rows):
    ys = [y for y, _ in rows]
    mean = statistics.fmean(ys)
    tot = sum((y - mean) ** 2 for y in ys)
    return 1 - sum(e * e for e in _resid(rows)) / tot if tot else 0.0


def _slope_interval(points):
    xs, ys = [a for a, _ in points], [b for _, b in points]
    fit = statistics.linear_regression(xs, ys)
    n = len(xs)
    if n < 3:
        return fit.slope, None
    mx = statistics.fmean(xs)
    resid = sum((y - fit.intercept - fit.slope * x) ** 2 for x, y in zip(xs, ys))
    se = (resid / (n - 2) / sum((x - mx) ** 2 for x in xs)) ** 0.5
    t = T95[n - 2]
    return fit.slope, [fit.slope - t * se, fit.slope + t * se]


def _theil_sen(points):
    slopes = [(y2 - y1) / (x2 - x1) for i, (x1, y1) in enumerate(points) for x2, y2 in points[i + 1:] if x2 != x1]
    return statistics.median(slopes) if slopes else None


def _halves(rows, season_of, stat, early=range(2014, 2021), late=range(2021, 2026)):
    out = {}
    for label, years in ((f"{early[0]}-{early[-1]}", early), (f"{late[0]}-{late[-1]}", late)):
        part = [r for r in rows if season_of(r) in years]
        out[label] = {"n": len(part), "estimate": round(stat(part), 4) if len(part) > 10 else None}
    return out


def _supported(effect, ci, halves=None):
    excl = not (ci[0] <= 0 <= ci[1])
    if halves is None:
        return excl
    return excl and all(h["estimate"] is not None and (h["estimate"] > 0) == (effect > 0) for h in halves.values())


def _protocol(registration, **kw):
    kw.setdefault("causal_statement", NOT_CAUSAL)
    kw["registration"] = {"type": registration, "question_fixed_before_run": True,
                          "note": "Confirmatory: tests a hypothesis stated in the requirement assessment before this run. "
                                  "Exploratory: a first look; any result needs a confirmatory replication on new seasons."
                          if registration in ("confirmatory", "exploratory") else registration}
    return kw


def _magnitude(text):
    return {"practical_importance": text,
            "note": "Statistical evidence (an interval excluding zero) is not by itself evidence of practical importance."}


# ------------------------------------------------------------------------------------------------ D-09 national proxy trends
def national_proxy_trends(catalog):
    inp = Inputs(catalog)
    acc = defaultdict(lambda: defaultdict(float))
    for r in catalog.current(["team_game_stat"]):
        e = r["payload"]["entry"]
        if e.get("season") in range(2016, 2026) and e.get("team_fbs") and e.get("opp_fbs") and e.get("has_plays") and (e.get("off") or {}).get("plays"):
            inp.take(r)
            a = acc[e["season"]]
            a["team_games"] += 1
            for f in ("plays", "succ", "expl", "rush", "db"):
                a[f] += e["off"].get(f) or 0
    seasons = sorted(acc)
    series = {"plays_per_team_game": {s: acc[s]["plays"] / acc[s]["team_games"] for s in seasons},
              "success_rate": {s: acc[s]["succ"] / acc[s]["plays"] for s in seasons},
              "explosive_rate": {s: acc[s]["expl"] / acc[s]["plays"] for s in seasons},
              "dropback_share": {s: acc[s]["db"] / acc[s]["plays"] for s in seasons}}
    out, supported_any = {}, False
    for name, ser in series.items():
        pts = sorted(ser.items())
        slope, ci = _slope_interval(pts)
        # Breakpoint: the year that best splits the series into two separate levels, against a single straight line.
        full = sum((y - statistics.fmean(v for _, v in pts)) ** 2 for _, y in pts)
        line_rss = sum((y - (statistics.linear_regression([a for a, _ in pts], [b for _, b in pts]).intercept
                             + slope * x)) ** 2 for x, y in pts)
        best = None
        for b in range(2018, 2024):
            left, right = [y for x, y in pts if x < b], [y for x, y in pts if x >= b]
            rss = sum((y - statistics.fmean(left)) ** 2 for y in left) + sum((y - statistics.fmean(right)) ** 2 for y in right)
            if best is None or rss < best[1]:
                best = (b, rss, statistics.fmean(right) - statistics.fmean(left))
        early = _slope_interval([p for p in pts if p[0] <= 2020])[0]
        late = _slope_interval([p for p in pts if p[0] >= 2021])[0]
        ok = ci is not None and not (ci[0] <= 0 <= ci[1]) and (early > 0) == (late > 0) == (slope > 0)
        supported_any |= ok
        out[name] = {"by_season": {s: round(v, 4) for s, v in pts}, "slope_per_season": round(slope, 5),
                     "interval_95": [round(ci[0], 5), round(ci[1], 5)], "half_slopes": {"2016-2020": round(early, 5), "2021-2025": round(late, 5)},
                     "best_level_break": {"first_season_after": best[0], "level_change": round(best[2], 5),
                                          "rss_two_levels": round(best[1], 6), "rss_straight_line": round(line_rss, 6), "rss_flat": round(full, 6)},
                     "trend_supported": ok, "label": "proxy (team-game aggregates), not a tactical classification"}
    return {
        "key": "national-proxy-trends", "inputs": inp.summary(), "relation": "requirement D-09",
        "question": "Have national per-game play volume, success rate, explosive-play rate and dropback share changed in a sustained way "
                    "across 2016-2025 FBS games?",
        "method": "National season means of four team-game aggregates (FBS vs FBS, plays counted). For each: an ordinary least-squares "
                  "slope with a t-based 95% interval over the ten seasons, a best single level break (2018-2023) compared with a straight "
                  "line, and the slope re-estimated on each half (2016-2020, 2021-2025).",
        "protocol": _protocol("confirmatory", data="ST team-game statistics 2016-2025 (FBS vs FBS, plays counted).",
                              control="None beyond the national aggregation; season composition (realignment, FCS opponents excluded) is constant in definition.",
                              uncertainty="t-interval on ten seasonal means (8 degrees of freedom).",
                              validation="Slopes on each half must share the full-period sign.",
                              leakage="Descriptive; no forecast is made."),
        "result": {"measures": out, **_magnitude("A trend of a few tenths of a percentage point per season is small against game-to-game "
                                                  "variation; the 2023 clock-rule change appears as a level shift in plays, not a trend.")},
        "supported": supported_any,
        "contradictions": [],
        "limitations": ["Labelled proxies only: shares of dropbacks or explosive plays do not identify formations, schemes or tactics.",
                        "Ten seasonal points give wide intervals; a level break and a trend cannot be fully separated."],
    }


# ------------------------------------------------------------------------------------------------ D-11 coaching change, matched
def coaching_change_matched(catalog):
    ctx = context(catalog)
    coach = ctx.tables["coaching_measure"]
    used, rows = [], []
    for (t, s), c in coach.items():
        cm = c["payload"]["coaching"]
        if not cm.get("unambiguous_dominant_coach") or cm.get("same_dominant_coach_as_prior_season") is None:
            continue
        a, b = ctx.rating(t, s - 1), ctx.rating(t, s)
        if a is None or b is None:
            continue
        tal, trows = ctx.talent(t, s)
        used += [c, *trows]
        rows.append({"team": t, "season": s, "prior": a, "change": b - a, "talent": tal, "new_coach": not cm["same_dominant_coach_as_prior_season"]})
    inp = _inputs(catalog, ctx, used)
    with_t = [r for r in rows if r["talent"] is not None]
    resid = _resid([(r["change"], [r["prior"], r["talent"]]) for r in with_t])
    for r, e in zip(with_t, resid):
        r["resid"] = e
    # Matched comparison: each coach-change season against the continuity season of the same year with the nearest prior rating.
    pairs = []
    for r in with_t:
        if not r["new_coach"]:
            continue
        pool = [x for x in with_t if not x["new_coach"] and x["season"] == r["season"]]
        if pool:
            m = min(pool, key=lambda x: (abs(x["prior"] - r["prior"]) + abs(x["talent"] - r["talent"]) / 10, x["team"]))
            pairs.append((r["change"] - m["change"], r["season"]))
    diffs = [d for d, _ in pairs]
    effect, ci = statistics.fmean(diffs), _ci(diffs, statistics.fmean)
    halves = _halves(pairs, lambda x: x[1], lambda p: statistics.fmean(d for d, _ in p))
    ch = [r["resid"] for r in with_t if r["new_coach"]]
    st = [r["resid"] for r in with_t if not r["new_coach"]]
    raw = statistics.fmean(r["change"] for r in rows if r["new_coach"]) - statistics.fmean(r["change"] for r in rows if not r["new_coach"])
    return {
        "key": "coaching-change-matched", "inputs": inp.summary(), "relation": "requirement D-11; extends coaching-continuity-vs-win-change",
        "question": "After a change of dominant head coach, does a program's research rating change differently from a matched program "
                    "that kept its coach, given prior rating and recruiting talent?",
        "method": "Season pairs t-1 -> t with an unambiguous dominant coach in t. Rating change is (1) regressed on prior rating and "
                  "four-class recruiting talent, with residual means compared, and (2) compared pairwise with the continuity program of the "
                  "same season nearest in prior rating and talent. 95% interval: bootstrap over matched pairs "
                  f"({RESAMPLES} resamples, seed {SEED}); halves 2015-2020 and 2021-2025.",
        "protocol": _protocol("confirmatory", data="CO coaching measures 2016-2025; research ratings 2015-2025 (2015 from the approved backfill); RE recruiting.",
                              control="Prior rating (regression toward the mean) and four-class recruiting talent; same-season matching.",
                              uncertainty="Bootstrap over matched pairs.", validation="Two halves.",
                              leakage="Only completed seasons; no forecast."),
        "result": {"pairs": len(rows), "with_talent": len(with_t), "coach_change_seasons": len(ch), "continuity_seasons": len(st),
                   "unadjusted_difference_points": round(raw, 3),
                   "regression_residual_difference_points": round(statistics.fmean(ch) - statistics.fmean(st), 3) if ch and st else None,
                   "matched_difference_points": round(effect, 3), "interval_95": ci, "replication": halves,
                   **_magnitude(f"A matched difference of {effect:+.1f} rating points; a typical season-to-season rating change has a "
                                f"standard deviation of {statistics.pstdev([r['change'] for r in rows]):.1f} points.")},
        "supported": _supported(effect, ci, halves),
        "contradictions": ([f"Unadjusted, coach-change programs change by {raw:+.2f} points relative to continuity programs; matching on "
                            "prior rating and talent gives a different picture because programs that change coaches start lower."]
                           if (raw > 0) != (effect > 0) else []),
        "limitations": ["Association only. It is never a measure of any coach's effectiveness; coaches are not named.",
                        "Dominant-coach attribution per season, not hire dates; interim seasons are folded into one season.",
                        "Matching uses observed prior rating and talent only; other differences between programs remain."],
    }


# ------------------------------------------------------------------------------------------------ E-05 trajectory label backtest
def _label(points, rule):
    slope, ci = _slope_interval(points)
    if rule == "interval":
        return None if ci is None else ("rising" if ci[0] > 0 else "falling" if ci[1] < 0 else "steady"), slope
    return ("rising" if slope > 1 else "falling" if slope < -1 else "steady"), slope


def trajectory_backtest(catalog):
    ctx = context(catalog)
    inp = _inputs(catalog, ctx)
    rows = []
    teams = set(ctx.ratings.get(2020, {})) & set(ctx.ratings.get(2025, {}))
    for t in sorted(teams):
        early = [(s, ctx.rating(t, s)) for s in range(2016, 2021) if ctx.rating(t, s) is not None]
        later = [ctx.rating(t, s) for s in range(2021, 2026) if ctx.rating(t, s) is not None]
        if len(early) < 5 or len(later) < 4:
            continue
        lab_i, slope = _label(early, "interval")
        lab_f, _ = _label(early, "fixed")
        last, mean5 = early[-1][1], statistics.fmean(v for _, v in early)
        target = statistics.fmean(later)
        rows.append({"team": t, "label_interval": lab_i, "label_fixed": lab_f, "slope": slope, "target": target,
                     "trend": last + slope * 3, "no_change_last": last, "no_change_mean": mean5,
                     "direction": target - mean5})
    err = lambda key: [abs(r[key] - r["target"]) for r in rows]
    trend, nc = err("trend"), err("no_change_mean")
    diff = [a - b for a, b in zip(trend, nc)]
    effect, ci = statistics.fmean(diff), _ci(diff, statistics.fmean)
    labelled = [r for r in rows if r["label_interval"] in ("rising", "falling")]
    hits = sum((r["direction"] > 0) == (r["label_interval"] == "rising") for r in labelled)
    fixed = [r for r in rows if r["label_fixed"] in ("rising", "falling")]
    fixed_hits = sum((r["direction"] > 0) == (r["label_fixed"] == "rising") for r in fixed)
    # Regression toward the mean: shrink the five-season mean toward zero by the observed slope of later on earlier.
    b = statistics.linear_regression([r["no_change_mean"] for r in rows], [r["target"] for r in rows])
    shrink = [abs(b.intercept + b.slope * r["no_change_mean"] - r["target"]) for r in rows]
    return {
        "key": "trajectory-label-backtest", "inputs": inp.summary(), "relation": "requirement E-05",
        "question": "Do trajectory labels from 2016-2020 (rising or falling only when the slope's 95% interval excludes zero) predict "
                    "2021-2025 strength better than assuming no change?",
        "method": "For each FBS program with ratings in every season 2016-2020 and at least four of 2021-2025: the 2016-2020 slope and t-based "
                  "interval give a label; the trend forecast extends the 2020 rating by three seasons of slope; the no-change forecast is the "
                  "2016-2020 mean. Target: the 2021-2025 mean rating. Effect: mean absolute error of the trend forecast minus that of the "
                  f"no-change forecast (negative favours the trend), bootstrap interval over programs ({RESAMPLES} resamples).",
        "protocol": _protocol("confirmatory", data="Research ratings 2016-2025 from filed games.",
                              control="No-change and regression-toward-the-mean baselines.", uncertainty="Bootstrap over programs.",
                              validation="Out of sample by construction: labels use 2016-2020 only; outcomes are 2021-2025.",
                              leakage="No 2021-2025 information enters a label."),
        "result": {"programs": len(rows), "interval_labelled": len(labelled), "interval_label_direction_hits": hits,
                   "fixed_rule_labelled": len(fixed), "fixed_rule_direction_hits": fixed_hits,
                   "mae_trend": round(statistics.fmean(trend), 3), "mae_no_change": round(statistics.fmean(nc), 3),
                   "mae_regression_to_mean": round(statistics.fmean(shrink), 3), "persistence_slope_later_on_earlier": round(b.slope, 3),
                   "trend_minus_no_change_mae": round(effect, 3), "interval_95": ci,
                   **_magnitude("Labels are kept as descriptions of the past; the backtest decides whether they should carry predictive weight.")},
        "supported": ci[1] < 0,
        "contradictions": ([f"Only {hits} of {len(labelled)} interval-based labels pointed the right way in 2021-2025."]
                           if labelled and hits < len(labelled) / 2 else []),
        "limitations": ["One historical split; conference realignment and the 2020 season fall inside the windows.",
                        "Five seasons per label give wide intervals, so few programs are labelled at all."],
    }


# ------------------------------------------------------------------------------------------------ trajectory methodology review
def trajectory_methodology(catalog):
    ctx = context(catalog)
    coach = ctx.tables["coaching_measure"]
    inp = _inputs(catalog, ctx, coach.values())
    teams = sorted(set(ctx.ratings.get(2025, {})) & set(ctx.ratings.get(2021, {})))

    def series(t, start, end, measure="rating"):
        out = []
        for s in range(start, end + 1):
            if measure == "rating":
                v = ctx.rating(t, s)
            else:
                m = ctx.raw_margin.get((t, s))
                v = statistics.fmean(m) if m else None
            if v is not None:
                out.append((s, v))
        return out

    def label(points, kind="ols_fixed"):
        if len(points) < 3:
            return None
        if kind == "theil_sen":
            sl = _theil_sen(points)
            return "rising" if sl > 1 else "falling" if sl < -1 else "steady"
        if kind == "endpoints":
            k = 2 if len(points) >= 4 else 1
            d = (statistics.fmean(v for _, v in points[-k:]) - statistics.fmean(v for _, v in points[:k])) / (points[-1][0] - points[0][0])
            return "rising" if d > 1 else "falling" if d < -1 else "steady"
        return _label(points, "interval" if kind == "ols_interval" else "fixed")[0]

    base = {t: label(series(t, 2021, 2025)) for t in teams}
    variants = {
        "window_3_seasons": {t: label(series(t, 2023, 2025)) for t in teams},
        "window_4_seasons": {t: label(series(t, 2022, 2025)) for t in teams},
        "window_6_seasons": {t: label(series(t, 2020, 2025)) for t in teams},
        "window_8_seasons": {t: label(series(t, 2018, 2025)) for t in teams},
        "unadjusted_margin": {t: label(series(t, 2021, 2025, "raw")) for t in teams},
        "theil_sen_slope": {t: label(series(t, 2021, 2025), "theil_sen") for t in teams},
        "endpoint_difference": {t: label(series(t, 2021, 2025), "endpoints") for t in teams},
        "interval_rule": {t: label(series(t, 2021, 2025), "ols_interval") for t in teams},
    }
    # Coaching change: restart the window at the latest dominant-coach change within 2021-2025 (when 3+ seasons remain).
    cc = {}
    for t in teams:
        start = 2021
        for s in range(2022, 2026):
            c = coach.get((t, s))
            if c and c["payload"]["coaching"].get("same_dominant_coach_as_prior_season") is False:
                start = s
        pts = series(t, start, 2025)
        cc[t] = label(pts) if len(pts) >= 3 else base[t]
    variants["since_latest_coach_change"] = cc
    agreement = {}
    for name, v in variants.items():
        both = [t for t in teams if base[t] and v.get(t)]
        agreement[name] = {"programs": len(both), "agree_with_current_label": round(sum(base[t] == v[t] for t in both) / len(both), 3),
                           "rising": sum(v[t] == "rising" for t in both), "falling": sum(v[t] == "falling" for t in both)}
    # Out-of-sample usefulness: labels on 2018-2022 against the 2023-2025 mean minus the 2022 rating.
    oos = {}
    for name, (a, b) in {"3": (2020, 2022), "5": (2018, 2022), "8": (2015, 2022)}.items():
        hits = n = 0
        for t in teams:
            pts = series(t, a, b)
            later = [ctx.rating(t, s) for s in (2023, 2024, 2025) if ctx.rating(t, s) is not None]
            lab = label(pts)
            if lab in ("rising", "falling") and later and pts:
                n += 1
                hits += (statistics.fmean(later) - pts[-1][1] > 0) == (lab == "rising")
        oos[f"window_{name}_seasons_to_2022"] = {"labelled": n, "direction_hits_2023_2025": hits,
                                                 "hit_rate": round(hits / n, 3) if n else None}
    worst = min(a["agree_with_current_label"] for a in agreement.values())
    return {
        "key": "trajectory-methodology-sensitivity", "inputs": inp.summary(), "relation": "owner Priority 7; extends trajectory-label-backtest",
        "question": "How sensitive is the program-trajectory label to the historical window, opponent adjustment, coaching changes and the "
                    "choice of trend measure?",
        "method": "The current label (2021-2025 OLS slope of research ratings, beyond +/-1 point per season) is recomputed under nine "
                  "variants: 3/4/6/8-season windows; unadjusted capped scoring margin instead of the opponent-adjusted rating; Theil-Sen "
                  "slope; endpoint difference; the interval rule (label only if the 95% interval excludes zero); and a window restarted at "
                  "the latest dominant-coach change. Agreement with the current label is reported per variant, and labels made through 2022 "
                  "are checked against 2023-2025 results.",
        "protocol": _protocol("exploratory", data="Research ratings 2014-2025 (2014-2015 from the approved backfill); CO coaching measures.",
                              control="Each variant changes one choice at a time.", uncertainty="Agreement rates over about 130 programs; "
                              "out-of-sample hit rates with their counts.", validation="Out-of-sample check through 2022.",
                              leakage="Out-of-sample labels use seasons through 2022 only."),
        "result": {"programs": len(teams), "current_label_counts": {k: sum(v == k for v in base.values()) for k in ("rising", "steady", "falling")},
                   "agreement": agreement, "lowest_agreement": worst, "out_of_sample": oos,
                   **_magnitude("If labels change with reasonable choices, they describe the chosen window rather than a durable property.")},
        "supported": worst >= 0.8,
        "contradictions": [f"{k}: agreement {v['agree_with_current_label']}" for k, v in agreement.items() if v["agree_with_current_label"] < 0.7],
        "limitations": ["Agreement measures stability, not correctness; the backtest study addresses correctness.",
                        "Unadjusted margins mix schedule strength into the trend; that is the point of the comparison."],
    }


# ------------------------------------------------------------------------------------------------ F-04 performance against recruiting
def recruiting_residual_persistence(catalog):
    ctx = context(catalog)
    rows, used = [], []
    for s in range(2016, 2025):
        for t in ctx.ratings.get(s, {}):
            a, b = ctx.rating(t, s), ctx.rating(t, s + 1)
            ta, ra = ctx.talent(t, s)
            tb, rb = ctx.talent(t, s + 1)
            if None in (a, b, ta, tb):
                continue
            used += ra + rb
            rows.append({"team": t, "season": s, "r0": a, "r1": b, "t0": ta, "t1": tb})
    inp = _inputs(catalog, ctx, used)
    by = defaultdict(list)
    for r in rows:
        by[r["season"]].append(r)
    data = []
    for s, part in by.items():
        e0 = _resid([(r["r0"], [r["t0"]]) for r in part])
        e1 = _resid([(r["r1"], [r["t1"]]) for r in part])
        data += [(x, y, s) for x, y in zip(e0, e1)]
    stat = lambda p: _corr([(x, y) for x, y, _ in p])
    effect, ci = stat(data), _ci(data, stat)
    halves = _halves(data, lambda x: x[2], stat, range(2016, 2021), range(2021, 2025))
    # Beyond simple persistence: does the residual add to next season's rating given this rating and next season's talent?
    b = _ols([(r["r1"], [r["r0"], r["t1"]]) for r in rows])
    part = _corr([(x, e) for (x, _, _), e in zip(data, _resid([(r["r1"], [r["r0"], r["t1"]]) for r in rows]))]) if rows else 0
    return {
        "key": "recruiting-residual-persistence", "inputs": inp.summary(), "relation": "requirement F-04 (team-level development proxy)",
        "question": "Does a program's performance above or below what its recruiting predicts repeat in the next season?",
        "method": "Per season, research rating regressed on four-class recruiting talent; the residual (performance against recruiting) in "
                  "season s is correlated with the residual in s+1. A second check asks whether the season-s residual still relates to the "
                  "s+1 rating after this season's rating and next season's talent. Bootstrap interval; halves 2016-2020 and 2021-2024.",
        "protocol": _protocol("confirmatory", data="Research ratings 2016-2025; RE recruiting class measures.",
                              control="Recruiting talent in each season; current rating in the second check.",
                              uncertainty="Bootstrap over team-season pairs.", validation="Two halves.", leakage="Completed seasons only."),
        "result": {"pairs": len(data), "residual_year_to_year_r": round(effect, 4), "interval_95": ci, "replication": halves,
                   "next_rating_on_rating_and_talent": {"intercept": round(b[0], 3), "rating": round(b[1], 3), "talent": round(b[2], 3)},
                   "residual_vs_unexplained_next_r": round(part, 4),
                   **_magnitude("Residuals repeat largely because team strength persists; the second check isolates what is left.")},
        "supported": _supported(effect, ci, halves),
        "contradictions": [],
        "limitations": ["Team level only. It is not player development, which needs longitudinal person records (not held).",
                        "Recruiting grades come from an upstream publisher; transfers are not in the talent measure before 2021."],
    }


# ------------------------------------------------------------------------------------------------ topic 15: 2020 residual
def covid_2020_residual(catalog):
    ctx = context(catalog)
    inp = _inputs(catalog, ctx)
    pairs = {}
    for s in range(2015, 2026):
        common = set(ctx.ratings.get(s - 1, {})) & set(ctx.ratings.get(s, {}))
        pairs[s] = [(ctx.rating(t, s - 1), ctx.rating(t, s)) for t in common]
    r = {s: _corr(p) for s, p in pairs.items() if len(p) > 50}
    typical = [v for s, v in r.items() if s not in (2020, 2021)]
    skip = [(ctx.rating(t, 2019), ctx.rating(t, 2021)) for t in set(ctx.ratings.get(2019, {})) & set(ctx.ratings.get(2021, {}))]
    skip_typ = [_corr([(ctx.rating(t, s - 2), ctx.rating(t, s)) for t in set(ctx.ratings.get(s - 2, {})) & set(ctx.ratings.get(s, {}))])
                for s in range(2016, 2026) if s not in (2020, 2021, 2022) and s - 2 in ctx.ratings]
    dev = []
    for t in set(ctx.ratings.get(2019, {})) & set(ctx.ratings.get(2020, {})) & set(ctx.ratings.get(2021, {})):
        d = ctx.rating(t, 2020) - (ctx.rating(t, 2019) + ctx.rating(t, 2021)) / 2
        dev.append((ctx.games_played[(t, 2020)], abs(d)))
    effect = r.get(2020, 0) - statistics.fmean(typical)
    boot = _ci(pairs[2020], _corr)
    corr_games, ci_games = _corr(dev), _ci(dev, _corr)
    return {
        "key": "covid-2020-residual", "inputs": inp.summary(), "relation": "proposed topic 15 (requirement H-09)",
        "question": "Was the year-to-year persistence of program strength weaker into and out of 2020, and were 2020 ratings noisier for "
                    "programs that played fewer games?",
        "method": "Correlation of research ratings in consecutive seasons for each season pair 2014-2025; the 2019->2020 and 2020->2021 "
                  "correlations are compared with the range of the other pairs (bootstrap interval for 2019->2020). The 2019->2021 "
                  "two-season correlation is compared with other two-season gaps. Within 2020, the size of each program's deviation from "
                  "the mean of its 2019 and 2021 ratings is correlated with its number of FBS games.",
        "protocol": _protocol("exploratory", data="Research ratings 2014-2025 (2014-2015 from the approved backfill).",
                              control="Other seasons' persistence as the reference range.", uncertainty="Bootstrap intervals.",
                              validation="Two-season gap compared separately.", leakage="Descriptive."),
        "result": {"persistence_r_by_season": {s: round(v, 4) for s, v in sorted(r.items())},
                   "typical_r_mean_excluding_2020_2021": round(statistics.fmean(typical), 4), "typical_r_range": [round(min(typical), 4), round(max(typical), 4)],
                   "r_2019_to_2020": round(r.get(2020, 0), 4), "interval_95_2019_to_2020": boot,
                   "r_2019_to_2021": round(_corr(skip), 4), "typical_two_season_r": round(statistics.fmean(skip_typ), 4) if skip_typ else None,
                   "deviation_vs_games_played_r": round(corr_games, 4), "deviation_vs_games_interval_95": ci_games,
                   "difference_2020_minus_typical": round(effect, 4), "interval_95": [round(boot[0] - statistics.fmean(typical), 4),
                                                                                       round(boot[1] - statistics.fmean(typical), 4)],
                   "interval_95_note": "interval_95 is the 2019->2020 interval minus the mean of typical seasons; the registered test "
                                       "compares the interval with the lowest typical season, which it overlaps.",
                   **_magnitude("If lower 2020 persistence were confirmed it would argue for less historical weight on 2020 ratings; this "
                                "study does not establish that, and no weighting change has been tested.")},
        "supported": boot[1] < min(typical),
        "contradictions": [],
        "limitations": ["2020 differed in many ways at once (schedules, opt-outs, crowds); the study cannot separate them.",
                        "Programs that did not play in 2020 have no rating that season and are excluded."],
    }


# ------------------------------------------------------------------------------------------------ topic 19: realignment
def realignment_trajectories(catalog):
    ctx = context(catalog)
    mem = ctx.tables["membership"]
    inp = _inputs(catalog, ctx, mem.values())
    conf_mean = {}
    for s, rs in ctx.ratings.items():
        by = defaultdict(list)
        for t, v in rs.items():
            c = mem.get((t, s))
            if c:
                by[c["payload"].get("conference")].append(v)
        conf_mean[s] = {c: statistics.fmean(v) for c, v in by.items() if len(v) >= 6}
    movers, stayers = [], []
    for (t, s), m in mem.items():
        prev = mem.get((t, s - 1))
        a, b = ctx.rating(t, s - 1), ctx.rating(t, s)
        if not prev or a is None or b is None:
            continue
        c0, c1 = prev["payload"].get("conference"), m["payload"].get("conference")
        row = {"team": t, "season": s, "prior": a, "change": b - a}
        if c0 != c1 and "Independents" not in f"{c0}{c1}":
            step = conf_mean.get(s - 1, {}).get(c1, 0) - conf_mean.get(s - 1, {}).get(c0, 0)
            movers.append({**row, "step_up": step})
        elif c0 == c1:
            stayers.append(row)
    diffs = []
    for r in movers:
        pool = [x for x in stayers if x["season"] == r["season"]]
        if pool:
            m = min(pool, key=lambda x: (abs(x["prior"] - r["prior"]), x["team"]))
            diffs.append((r["change"] - m["change"], r["step_up"], r["season"]))
    effect = statistics.fmean(d for d, _, _ in diffs) if diffs else 0.0
    ci = _ci([d for d, _, _ in diffs], statistics.fmean) if len(diffs) > 5 else [None, None]
    up = [d for d, s, _ in diffs if s > 0]
    down = [d for d, s, _ in diffs if s <= 0]
    return {
        "key": "realignment-trajectories", "inputs": inp.summary(), "relation": "proposed topic 19 (requirement H-09)",
        "question": "In the season a program changes FBS conference, does its research rating change differently from a program of similar "
                    "prior strength that stayed, and does it depend on moving to a stronger or weaker conference?",
        "method": "Programs whose FBS conference differs between seasons s-1 and s (independents excluded), 2015-2025, each matched with "
                  "the same-season non-mover nearest in prior rating. The difference in rating change is averaged (bootstrap interval) "
                  "and split by whether the new conference's prior-season mean rating was higher.",
        "protocol": _protocol("exploratory", data="SE memberships 2014-2025 (2014-2015 from the approved backfill); research ratings.",
                              control="Same-season match on prior rating.", uncertainty="Bootstrap over moves (few moves).",
                              validation="Split by direction of move.", leakage="Descriptive."),
        "result": {"moves": len(movers), "matched": len(diffs), "mean_difference_points": round(effect, 3), "interval_95": ci,
                   "to_stronger_conference": {"n": len(up), "mean": round(statistics.fmean(up), 3) if up else None},
                   "to_weaker_or_equal": {"n": len(down), "mean": round(statistics.fmean(down), 3) if down else None},
                   "moves_by_season": dict(sorted(defaultdict(int, {s: sum(1 for m in movers if m["season"] == s) for s in {m["season"] for m in movers}}).items())),
                   **_magnitude("Ratings are opponent-adjusted, so a tougher schedule alone should not lower a rating.")},
        "supported": ci[0] is not None and _supported(effect, ci),
        "contradictions": [],
        "limitations": ["Few moves, clustered in 2023-2024; programs moving up from FCS have no prior FBS rating and are excluded.",
                        "Moves are chosen by institutions, so movers differ from stayers in ways matching cannot remove."],
    }


# ------------------------------------------------------------------------------------------------ approved acquisition studies
def _change_rows(ctx, table, value, seasons):
    rows, used = [], []
    for (t, s), r in ctx.tables[table].items():
        if s not in seasons:
            continue
        v = value(r["payload"])
        a, b = ctx.rating(t, s - 1), ctx.rating(t, s)
        if v is None or a is None or b is None:
            continue
        used.append(r)
        rows.append({"team": t, "season": s, "x": v, "prior": a, "change": b - a})
    return rows, used


def returning_production(catalog):
    ctx = context(catalog)
    rows, used = _change_rows(ctx, "development_measure", lambda p: p["returning_production"].get("percentPPA"), range(2015, 2026))
    inp = _inputs(catalog, ctx, used)
    resid = _resid([(r["change"], [r["prior"]]) for r in rows]) if rows else []
    data = [(r["x"], e, r["season"]) for r, e in zip(rows, resid)]
    stat = lambda p: _corr([(x, y) for x, y, _ in p])
    if len(data) < 30:
        return _blocked("returning-production-vs-improvement", inp, "returning production records", len(data))
    effect, ci = stat(data), _ci(data, stat)
    halves = _halves(data, lambda x: x[2], stat, range(2015, 2021), range(2021, 2026))
    b = _ols([(r["change"], [r["prior"], r["x"]]) for r in rows])
    # Sensitivity: shares outside 0-1 come from a near-zero or negative prior total (an unstable ratio); repeat without them.
    stable = [d for d in data if 0 <= d[0] <= 1]
    sensitivity = {"excluded_unstable_ratios": len(data) - len(stable), "residual_r": round(stat(stable), 4),
                   "interval_95": _ci(stable, stat)}
    return {
        "key": "returning-production-vs-improvement", "inputs": inp.summary(),
        "relation": "previously blocked topic 1; answered with the approved team-level acquisition",
        "question": "Is the share of last season's production that returns associated with a program's change in strength, beyond "
                    "regression toward the mean?",
        "method": "Team-level returning production (share of the prior season's total predicted points added that returns, CollegeFootballData) "
                  "against the change in research rating from s-1 to s, after regressing the change on the prior rating. Bootstrap "
                  "interval; halves 2015-2020 and 2021-2025. A regression of change on prior rating and returning share gives the points "
                  "associated with a 10-percentage-point difference in returning production.",
        "protocol": _protocol("confirmatory", data="PL development measures (team-level returning production 2015-2025, approved acquisition); research ratings.",
                              control="Prior rating (regression toward the mean).", uncertainty="Bootstrap over team-seasons.",
                              validation="Two halves.", leakage="Returning production is known before season s; outcome is season s."),
        "result": {"team_seasons": len(data), "residual_r": round(effect, 4), "interval_95": ci, "replication": halves,
                   "points_per_10pct_returning": round(b[2] * 0.10, 3), "sensitivity_shares_within_0_1": sensitivity,
                   **_magnitude(f"About {b[2] * 0.10:+.2f} rating points per 10 percentage points of returning production.")},
        "supported": _supported(effect, ci, halves),
        "contradictions": [],
        "limitations": ["Team-level aggregate from the provider's player usage model; no player is named or evaluated.",
                        "Transfers are counted as departures from the old team, not as returning production at the new one."],
    }


def special_teams_contribution(catalog):
    ctx = context(catalog)
    rows, used = [], []
    for (t, s), r in ctx.tables["special_teams_stat"].items():
        st = r["payload"]["special_teams"]
        adv = ctx.tables["derived_metric"].get((t, s))
        rating = ctx.rating(t, s)
        if adv is None or rating is None or st.get("offense_average_start") is None or st.get("defense_average_start") is None:
            continue
        a = adv["payload"]["advanced"]
        off, de = (a.get("offense") or {}).get("ppa"), (a.get("defense") or {}).get("ppa")
        if off is None or de is None:
            continue
        used += [r, adv]
        # Field position: offense starts closer to the goal when averageStart is lower; defense benefits when it is higher.
        net = st["defense_average_start"] - st["offense_average_start"]
        rows.append({"team": t, "season": s, "rating": rating, "off": off, "def": de, "net_start": net,
                     "kr": st.get("kickReturn_average"), "pr": st.get("puntReturn_average")})
    inp = _inputs(catalog, ctx, used)
    if len(rows) < 100:
        return _blocked("special-teams-contribution", inp, "special-teams records", len(rows))
    base = [(r["rating"], [r["off"], r["def"]]) for r in rows]
    full = [(r["rating"], [r["off"], r["def"], r["net_start"]]) for r in rows]
    gain = _r2(full) - _r2(base)
    coef = lambda part: _ols([(r["rating"], [r["off"], r["def"], r["net_start"]]) for r in part])[3]
    effect = coef(rows)
    rows = canonical(rows)
    rng = random.Random(SEED)
    draws = sorted(coef([rows[rng.randrange(len(rows))] for _ in rows]) for _ in range(400))
    ci = [round(draws[10], 4), round(draws[389], 4)]
    halves = _halves(rows, lambda r: r["season"], coef)
    persist = {}
    for key in ("kr", "pr", "net_start"):
        by = {(r["team"], r["season"]): r[key] for r in rows if r[key] is not None}
        pairs = [(v, by[(t, s + 1)]) for (t, s), v in by.items() if (t, s + 1) in by]
        persist[key] = {"pairs": len(pairs), "year_to_year_r": round(_corr(pairs), 4)}
    return {
        "key": "special-teams-contribution", "inputs": inp.summary(), "relation": "previously blocked topic 8; answered with the approved acquisition",
        "question": "Beyond offensive and defensive efficiency, how much of a program's strength is associated with net starting field "
                    "position, and do return averages repeat from season to season?",
        "method": "Team-seasons 2014-2025: research rating regressed on offensive and defensive predicted points added per play, then with net "
                  "average starting field position added (defense start minus offense start, provider advanced measures). Reported: the gain "
                  "in explained variance and the points per yard of net field position (bootstrap interval, 400 resamples; halves). "
                  "Year-to-year correlations of kick- and punt-return averages and net field position.",
        "protocol": _protocol("confirmatory", data="ST special-teams and advanced unit measures 2014-2025 (approved acquisition); research ratings.",
                              control="Offensive and defensive efficiency.", uncertainty="Bootstrap over team-seasons.",
                              validation="Two halves; persistence check.", leakage="Same-season association; no forecast."),
        "result": {"team_seasons": len(rows), "r2_efficiency_only": round(_r2(base), 4), "r2_with_field_position": round(_r2(full), 4),
                   "r2_gain": round(gain, 4), "points_per_yard_net_start": round(effect, 4), "interval_95": ci, "replication": halves,
                   "persistence": persist,
                   **_magnitude(f"Each yard of net starting field position goes with about {effect:+.2f} rating points beyond efficiency; "
                                f"the explained variance rises by {gain * 100:.1f} percentage points.")},
        "supported": _supported(effect, ci, halves),
        "contradictions": [],
        "limitations": ["Field position also reflects turnovers and offensive or defensive failure, not only kicking and returns.",
                        "Kicking accuracy and punt distance are not in the acquired team statistics."],
    }


def portal_net_vs_change(catalog):
    ctx = context(catalog)
    rows, used = _change_rows(ctx, "retention_cohort", lambda p: (p.get("portal_counts") or {}).get("net"), range(2021, 2026))
    inp = _inputs(catalog, ctx, used)
    if len(rows) < 30:
        return _blocked("transfer-portal-net-vs-change", inp, "portal count records", len(rows))
    resid = _resid([(r["change"], [r["prior"]]) for r in rows])
    data = [(r["x"], e, r["season"]) for r, e in zip(rows, resid)]
    stat = lambda p: _corr([(x, y) for x, y, _ in p])
    effect, ci = stat(data), _ci(data, stat)
    halves = _halves(data, lambda x: x[2], stat, range(2021, 2023), range(2023, 2026))
    b = _ols([(r["change"], [r["prior"], r["x"]]) for r in rows])
    return {
        "key": "transfer-portal-net-vs-change", "inputs": inp.summary(), "relation": "previously blocked topic 11; approved counts-only acquisition",
        "question": "Is a program's net transfer-portal count (arrivals minus departures) associated with its change in strength, beyond "
                    "regression toward the mean?",
        "method": "Net portal count for the transfer year s (CollegeFootballData, counts only) against the residual of the s-1 to s rating "
                  "change after regressing on prior rating, 2021-2025. Bootstrap interval; halves 2021-2022 and 2023-2025.",
        "protocol": _protocol("exploratory", data="PL retention cohorts (portal counts 2021-2025, approved); research ratings.",
                              control="Prior rating.", uncertainty="Bootstrap.", validation="Two halves.",
                              leakage="The transfer year precedes or overlaps season s; timing within the year is not resolved."),
        "result": {"team_seasons": len(data), "residual_r": round(effect, 4), "interval_95": ci, "replication": halves,
                   "points_per_net_transfer": round(b[2], 3),
                   **_magnitude(f"About {b[2] * 10:+.2f} rating points per ten net arrivals; counts ignore the quality of each transfer.")},
        "supported": _supported(effect, ci, halves),
        "contradictions": [],
        "limitations": ["Counts only: no player identities, positions or ratings are filed or used.",
                        "A portal entry without a recorded destination counts as a departure only."],
    }


def strength_persistence(catalog):
    ctx = context(catalog)
    inp = _inputs(catalog, ctx)
    pairs = [(ctx.rating(t, s - 1), ctx.rating(t, s), s) for s in range(2015, 2026)
             for t in set(ctx.ratings.get(s - 1, {})) & set(ctx.ratings.get(s, {}))]
    slope = lambda p: statistics.linear_regression([a for a, _, _ in p], [b for _, b, _ in p]).slope
    effect, ci = slope(pairs), _ci(pairs, slope)
    halves = _halves(pairs, lambda x: x[2], slope, range(2015, 2021), range(2021, 2026))
    fit = statistics.linear_regression([a for a, _, _ in pairs], [b for _, b, _ in pairs])
    resid_sd = statistics.pstdev([b - fit.intercept - fit.slope * a for a, b, _ in pairs])
    two = [(ctx.rating(t, s - 2), ctx.rating(t, s)) for s in range(2016, 2026) for t in set(ctx.ratings.get(s - 2, {})) & set(ctx.ratings.get(s, {}))]
    return {
        "key": "strength-persistence-2014-2025", "inputs": inp.summary(), "relation": "new; uses the 2014-2015 backfill",
        "question": "How much of a program's research rating carries into the next season, across twelve seasons?",
        "method": "Least-squares slope of the season-s rating on the season s-1 rating over all consecutive FBS team-season pairs 2014-2025 "
                  "(1 = full persistence, 0 = none), bootstrap interval, halves 2015-2020 and 2021-2025, the residual standard deviation, "
                  "and the two-season correlation.",
        "protocol": _protocol("confirmatory", data="Research ratings 2014-2025 (2014-2015 from the approved backfill).",
                              control="None (descriptive persistence).", uncertainty="Bootstrap over pairs.", validation="Two halves.",
                              leakage="Descriptive."),
        "result": {"pairs": len(pairs), "persistence_slope": round(effect, 4), "interval_95": ci, "replication": halves,
                   "intercept": round(fit.intercept, 3), "residual_sd_points": round(resid_sd, 3),
                   "year_to_year_r": round(_corr([(a, b) for a, b, _ in pairs]), 4), "two_season_r": round(_corr(two), 4),
                   **_magnitude(f"About {effect * 100:.0f}% of a rating's distance from average carries into the next season; a typical "
                                f"miss is {resid_sd:.1f} points either way.")},
        "supported": _supported(effect, ci, halves),
        "contradictions": [],
        "limitations": ["Ratings are fitted within each season; late-season injuries or coaching changes are not modelled.",
                        "Programs entering FBS have no prior-season rating and are not in the pairs."],
        "implication_basis": {"slope": round(effect, 4), "intercept": round(fit.intercept, 3), "residual_sd": round(resid_sd, 3)},
    }


def _blocked(key, inp, what, n):
    return {"key": key, "inputs": inp.summary(), "blocked": True,
            "question": f"(blocked) {key.replace('-', ' ')}", "method": f"Requires {what}; {n} usable rows in this catalog.",
            "result": {"usable_rows": n}, "supported": False, "contradictions": [], "limitations": [f"{what} are not in this catalog."]}


STUDIES = [national_proxy_trends, coaching_change_matched, trajectory_backtest, trajectory_methodology, recruiting_residual_persistence,
           covid_2020_residual, realignment_trajectories, returning_production, special_teams_contribution, portal_net_vs_change,
           strength_persistence]
