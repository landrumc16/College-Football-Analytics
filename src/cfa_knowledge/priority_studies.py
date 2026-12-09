"""Fifth-pass institutional research: the owner's eight priority topics as reproducible protocols.

Each executable study reads current catalog records, states a complete protocol (question, relation to earlier studies,
data, control, uncertainty, historical validation, leakage guard, causal statement, limitations) and returns a result in
the shape `investigations.file_all` files: question -> study run -> finding / null result. Two topics are not executable
because the catalog does not hold the data they need; they are filed as blocked questions with the exact data
requirement, never estimated from a substitute.

Team strength used as a control is an ordinary least-squares point-margin rating fitted here for research only (margins
capped at 28, a small ridge penalty). It is not the protected prediction engine and does not change or replace it.
"""
from __future__ import annotations

import random
import statistics
from collections import defaultdict

from .investigations import EARLY, LATE, RESAMPLES, SEED, Inputs, _ci, _corr, _residual, _split, _verdict, _win_pct

CAP = 28            # margin cap for ratings (reduces the weight of blowouts)
RIDGE = 1.0         # shrinks ratings of teams with few games toward average
ITERATIONS = 80
SEASONS = range(2016, 2026)
NOT_CAUSAL = "Association only. No causal claim is made, and nothing here changes the protected prediction methodology."


# ---------------------------------------------------------------- shared inputs
def _fbs_games(catalog, inp, seasons=SEASONS):
    """Completed regular- and post-season FBS-vs-FBS games with scores, ordered by date."""
    out = []
    for g in catalog.current(["game"]):
        p = g["payload"]
        if (p.get("completed") and p.get("home_division") == "FBS" and p.get("away_division") == "FBS"
                and p.get("season") in seasons and p.get("home_score") is not None and p.get("away_score") is not None
                and p.get("home_id") and p.get("away_id")):
            inp.take(g)
            out.append({"season": p["season"], "week": p.get("week") or 0, "type": p.get("season_type"),
                        "date": p.get("start_date") or "", "home": p["home_id"], "away": p["away_id"],
                        "neutral": bool(p.get("neutral_site")), "margin": p["home_score"] - p["away_score"]})
    return sorted(out, key=lambda g: (g["date"], g["home"]))


def fit_ratings(games, home_field=True):
    """Least-squares margin ratings: capped margin = h * (not neutral) + r_home - r_away. Gauss-Seidel with a ridge
    penalty; ratings are centred on zero. Returns (ratings, h)."""
    teams = sorted({g["home"] for g in games} | {g["away"] for g in games})
    r = dict.fromkeys(teams, 0.0)
    by_team = defaultdict(list)
    for g in games:
        m = max(-CAP, min(CAP, g["margin"]))
        by_team[g["home"]].append((m, g["away"], 1, g["neutral"]))
        by_team[g["away"]].append((-m, g["home"], -1, g["neutral"]))
    h = 0.0
    sited = [g for g in games if not g["neutral"]]
    for _ in range(ITERATIONS):
        if home_field and sited:
            h = statistics.fmean(max(-CAP, min(CAP, g["margin"])) - r[g["home"]] + r[g["away"]] for g in sited)
        for t in teams:
            rows = by_team[t]
            r[t] = sum(m - side * (0 if neutral else h) + r[opp] for m, opp, side, neutral in rows) / (len(rows) + RIDGE)
        mean = statistics.fmean(r.values())
        for t in teams:
            r[t] -= mean
    return r, h


def _protocol(**kw):
    kw.setdefault("causal_statement", NOT_CAUSAL)
    return kw


# ---------------------------------------------------------------- 1. opponent-adjusted home-field advantage
def home_field_adjusted(catalog):
    inp = Inputs(catalog)
    games = _fbs_games(catalog, inp)
    per = {}
    for s in SEASONS:
        gs = [g for g in games if g["season"] == s]
        if len(gs) < 200:
            continue
        _, h = fit_ratings(gs)
        sited = [g for g in gs if not g["neutral"]]
        per[s] = {"games": len(gs), "sited_games": len(sited), "adjusted_home_points": round(h, 3),
                  "raw_mean_home_margin": round(statistics.fmean(g["margin"] for g in sited), 3)}
    values = [v["adjusted_home_points"] for v in per.values()]
    non2020 = [v["adjusted_home_points"] for s, v in per.items() if s != 2020]
    effect, ci = statistics.fmean(values), _ci(values, statistics.fmean)
    raw = statistics.fmean(v["raw_mean_home_margin"] for v in per.values())
    halves = {label: {"n": sum(1 for s in per if s in years),
                      "estimate": round(statistics.fmean(per[s]["adjusted_home_points"] for s in per if s in years), 4)}
              for label, years in (("2016-2020", EARLY), ("2021-2025", LATE))}
    covid = per.get(2020, {}).get("adjusted_home_points")
    return {
        "key": "home-field-opponent-adjusted", "inputs": inp.summary(), "relation": "extension of home-field-margin",
        "question": "How many points is home field worth between FBS teams once both teams' strength in that season is accounted for?",
        "method": "Per season 2016-2025, a least-squares margin rating for every FBS team with a home term, fitted on completed "
                  f"FBS-vs-FBS games (GE), margins capped at {CAP}, ridge {RIDGE}; neutral-site games carry no home term. The "
                  "estimate is the mean of the ten seasonal home terms; the 95% interval resamples seasons "
                  f"({RESAMPLES} resamples, seed {SEED}). Replication: the mean on 2016-2020 and on 2021-2025.",
        "protocol": _protocol(
            data="GE games 2016-2025, FBS vs FBS, completed, with scores and neutral-site flags.",
            control="Opponent strength: both teams' season ratings are fitted jointly with the home term, so scheduling "
                    "(stronger teams hosting weaker ones) is removed from the home estimate.",
            uncertainty="Seasons are the resampling unit (ten independent fits), which is conservative.",
            validation="Independent replication on two halves of the archive; per-season estimates published.",
            leakage="Descriptive within-season fit; no forecast is made, so future information cannot leak into a prediction."),
        "result": {"seasons": len(per), "adjusted_home_points": round(effect, 3), "interval_95": ci,
                   "raw_mean_home_margin": round(raw, 3), "adjustment_removed_points": round(raw - effect, 3),
                   "season_2020_adjusted": covid, "other_seasons_adjusted_mean": round(statistics.fmean(non2020), 3),
                   "replication": halves, "by_season": per},
        "supported": _verdict(effect, ci, halves),
        "contradictions": ([f"2020 (limited crowds) is {covid:+.2f} adjusted points against {statistics.fmean(non2020):+.2f} in "
                            "other seasons; a single season cannot separate crowds from 2020's irregular schedules."]
                           if covid is not None else []),
        "limitations": ["Margins are capped at 28, so the estimate describes competitive margins rather than blowouts.",
                        "Travel distance, rest and altitude are not separated from the home term.",
                        "The incumbent engine's home-field setting is neither re-estimated nor changed."],
    }


# ---------------------------------------------------------------- 2. early-season versus late-season performance
def early_vs_late(catalog):
    inp = Inputs(catalog)
    games = _fbs_games(catalog, inp)
    rows = []
    for s in range(2017, 2026):
        early = [g for g in games if g["season"] == s and g["type"] == "regular" and 1 <= g["week"] <= 6]
        late = [g for g in games if g["season"] == s and g["week"] >= 8]
        prior = [g for g in games if g["season"] == s - 1]
        if len(early) < 150 or len(late) < 150 or len(prior) < 200:
            continue
        re_, he = fit_ratings(early)
        rp, hp = fit_ratings(prior)
        count = defaultdict(int)
        for g in early:
            count[g["home"]] += 1; count[g["away"]] += 1
        for g in late:
            if min(count[g["home"]], count[g["away"]]) >= 2 and g["home"] in rp and g["away"] in rp:
                site = 0 if g["neutral"] else 1
                pe = site * he + re_[g["home"]] - re_[g["away"]]
                pp = site * hp + rp[g["home"]] - rp[g["away"]]
                rows.append((pe, pp, max(-CAP, min(CAP, g["margin"])), s))

    def gap(sample):
        return _corr([(x[0], x[2]) for x in sample]) - _corr([(x[1], x[2]) for x in sample])
    r_early, r_prior = _corr([(x[0], x[2]) for x in rows]), _corr([(x[1], x[2]) for x in rows])
    r_blend = _corr([((x[0] + x[1]) / 2, x[2]) for x in rows])
    effect, ci = gap(rows), _ci(rows, gap)
    halves = _split(rows, lambda x: x[3], gap)
    mae = lambda i: round(statistics.fmean(abs(x[i] - x[2]) for x in rows), 3)
    return {
        "key": "early-season-vs-prior-season-signal", "inputs": inp.summary(), "relation": "new investigation",
        "question": "For games from week 8 onward, is a rating built only from that season's first six weeks more closely "
                    "associated with the result than the previous season's full rating?",
        "method": "Seasons 2017-2025. Early rating: FBS-vs-FBS regular-season games in weeks 1-6 of the season. Prior rating: "
                  "every FBS-vs-FBS game of the previous season. Both are least-squares margin ratings with a home term (margins "
                  f"capped at {CAP}). Evaluated on games in week 8 or later where each team played at least two early games. The "
                  "estimate is the correlation of the early-rating margin with the result minus that of the prior-season margin; "
                  f"paired bootstrap ({RESAMPLES} resamples, seed {SEED}); replication on 2017-2020 and 2021-2025.",
        "protocol": _protocol(
            data="GE games 2016-2025 (2016 supplies only prior ratings).",
            control="The comparison is paired on the same late-season games, so schedule and season effects are shared.",
            uncertainty="Paired bootstrap over late-season games.",
            validation="Out-of-sample by construction (ratings never see the games they are scored on); two-halves replication.",
            leakage="Early ratings use weeks 1-6 only and prior ratings the previous season only; week 7 is a buffer and no "
                    "evaluation game informs either rating."),
        "result": {"late_games": len(rows), "early_rating_correlation": round(r_early, 4),
                   "prior_season_correlation": round(r_prior, 4), "blended_correlation": round(r_blend, 4),
                   "difference_early_minus_prior": round(effect, 4), "interval_95": ci,
                   "mean_absolute_error": {"early": mae(0), "prior": mae(1)}, "replication": halves},
        "supported": _verdict(effect, ci, halves),
        "contradictions": ([] if r_blend >= max(r_early, r_prior) else
                           ["Averaging the two ratings did not improve on the better single rating."]),
        "limitations": ["Six weeks of games give few FBS-vs-FBS results per team, so early ratings are noisy by construction.",
                        "The prior rating ignores roster turnover and coaching changes between seasons.",
                        "This compares two simple research ratings; it says nothing about the protected engine's own blend."],
    }


# ---------------------------------------------------------------- 3. cross-conference strength
def _conferences(catalog, inp):
    out = {}
    for r in catalog.current(["membership"]):
        p = r["payload"]
        if p.get("level") == "FBS" and p.get("team_id") and isinstance(p.get("season"), int):
            inp.take(r)
            out[(p["team_id"], p["season"])] = p.get("conference")
    return out


def cross_conference(catalog):
    inp = Inputs(catalog)
    games, conf = _fbs_games(catalog, inp), _conferences(catalog, inp)
    means, team_r, nonconf = {}, {}, {}
    for s in SEASONS:
        gs = [g for g in games if g["season"] == s]
        if len(gs) < 200:
            continue
        r, _ = fit_ratings(gs)
        team_r[s] = r
        by = defaultdict(list)
        for t, v in r.items():
            c = conf.get((t, s))
            if c and c != "FBS Independents":
                by[c].append(v)
        means[s] = {c: round(statistics.fmean(v), 3) for c, v in by.items() if len(v) >= 6}
        nonconf[s] = sum(1 for g in gs if conf.get((g["home"], s)) and conf.get((g["away"], s))
                         and conf[(g["home"], s)] != conf[(g["away"], s)])
    pairs = [(means[s - 1][c], means[s][c], s) for s in means if s - 1 in means for c in means[s] if c in means[s - 1]]
    team_pairs = [(team_r[s - 1][t], team_r[s][t], s) for s in team_r if s - 1 in team_r for t in team_r[s] if t in team_r[s - 1]]
    stat = lambda part: _corr([(x[0], x[1]) for x in part])
    effect, ci = stat(pairs), _ci(pairs, stat)
    team_persistence = stat(team_pairs)
    halves = _split(pairs, lambda x: x[2], stat)
    # Out-of-sample check: does last season's conference gap line up with this season's cross-conference results?
    oos = []
    for g in games:
        s = g["season"]
        ch, ca = conf.get((g["home"], s)), conf.get((g["away"], s))
        if s - 1 in means and ch and ca and ch != ca and ch in means[s - 1] and ca in means[s - 1]:
            oos.append((means[s - 1][ch] - means[s - 1][ca], max(-CAP, min(CAP, g["margin"]))))
    latest = max(means)
    return {
        "key": "conference-strength-persistence", "inputs": inp.summary(), "relation": "new investigation",
        "question": "How persistent is the measured strength of each FBS conference from one season to the next, and does "
                    "last season's conference gap line up with this season's cross-conference results?",
        "method": "Per season 2016-2025, least-squares margin ratings for every FBS team (GE games, margins capped at "
                  f"{CAP}); conference strength is the mean rating of its FBS members that season (SE memberships, conferences "
                  "with six or more members, independents excluded). The estimate is the year-to-year correlation of conference "
                  f"strength ({RESAMPLES} bootstrap resamples, seed {SEED}); the comparison is team-level persistence; the "
                  "out-of-sample check correlates the prior-season conference gap with cross-conference game margins.",
        "protocol": _protocol(
            data="GE games and SE memberships, 2016-2025; conference membership as of each season (realignment respected).",
            control="Team-level rating persistence over the same seasons is the benchmark for conference persistence.",
            uncertainty="Bootstrap over conference-season pairs (small n; interval reported).",
            validation="Two-halves replication; out-of-sample check on next-season cross-conference games.",
            leakage="Out-of-sample check uses only the previous season's ratings."),
        "result": {"conference_season_pairs": len(pairs), "conference_year_to_year_r": round(effect, 4), "interval_95": ci,
                   "team_year_to_year_r": round(team_persistence, 4),
                   "prior_gap_vs_cross_conference_margin_r": round(_corr(oos), 4), "cross_conference_games": len(oos),
                   "nonconference_fbs_games_by_season": nonconf, "replication": halves,
                   "latest_season": latest,
                   "latest_conference_strength": dict(sorted(means[latest].items(), key=lambda kv: -kv[1]))},
        "supported": _verdict(effect, ci, halves),
        "contradictions": ([] if effect >= team_persistence else
                           ["Conference strength was less persistent than team strength, contrary to the averaging expectation."]),
        "limitations": ["Conference strength is identified only through cross-conference games, which are mostly early-season.",
                        "Membership changes (2024 realignment) change what a conference name measures across seasons.",
                        "Ratings are research ratings, not the protected engine's."],
    }


# ---------------------------------------------------------------- shared team-season statistics
def _stat_games(catalog, inp):
    games = defaultdict(list)
    for r in catalog.current(["team_game_stat"]):
        e = r["payload"]["entry"]
        if (e.get("season") in SEASONS and e.get("team_fbs") and e.get("opp_fbs") and e.get("has_plays")
                and e.get("pf") is not None and (e.get("off") or {}).get("plays")):
            games[e["game_id"]].append((r, e))
    out = []
    for gid, pair in games.items():
        if len(pair) == 2:
            for r, _ in pair:
                inp.take(r)
            a, b = pair[0][1], pair[1][1]
            out.append((a, b))
            out.append((b, a))
    return out  # (team entry, opponent entry), each game twice


def _season_sums(rows, keyfn):
    acc = defaultdict(lambda: defaultdict(float))
    for me, them in rows:
        k = keyfn(me)
        if k is None:
            continue
        t = acc[k]
        t["games"] += 1
        for f in ("plays", "expl", "succ", "turnovers", "yards", "rz_td", "rz_trips", "drive_pts", "drives"):
            t["o_" + f] += me["off"][f]
            t["d_" + f] += them["off"][f]
        t["pf"] += me["pf"]; t["pa"] += me["pa"]
    return acc


# ---------------------------------------------------------------- 4. explosive-play persistence
def explosive_persistence(catalog):
    inp = Inputs(catalog)
    rows = _stat_games(catalog, inp)
    ts = {k: v for k, v in _season_sums(rows, lambda e: (e["team"], e["season"])).items() if v["games"] >= 6}
    rate = lambda v, side, f: v[f"{side}_{f}"] / v[f"{side}_plays"]
    data = [(rate(ts[(t, s - 1)], "o", "expl"), rate(v, "o", "expl"), rate(ts[(t, s - 1)], "o", "succ"), rate(v, "o", "succ"),
             rate(ts[(t, s - 1)], "d", "expl"), rate(v, "d", "expl"), s) for (t, s), v in ts.items() if (t, s - 1) in ts]

    def gap(sample):
        return _corr([(x[2], x[3]) for x in sample]) - _corr([(x[0], x[1]) for x in sample])
    effect, ci = gap(data), _ci(data, gap)
    halves = _split(data, lambda x: x[6], gap)
    # Within-season reliability: odd-week games against even-week games for the same team-season.
    odd = _season_sums(rows, lambda e: (e["team"], e["season"], e["week"] % 2))
    within = [(rate(odd[(t, s, 1)], "o", "expl"), rate(odd[(t, s, 0)], "o", "expl"),
               rate(odd[(t, s, 1)], "o", "succ"), rate(odd[(t, s, 0)], "o", "succ"))
              for (t, s) in ts if odd.get((t, s, 1), {}).get("games", 0) >= 3 and odd.get((t, s, 0), {}).get("games", 0) >= 3]
    return {
        "key": "explosive-rate-persistence", "inputs": inp.summary(), "relation": "extension of explosive-margin-vs-score-margin",
        "question": "Does an offense's explosive-play rate carry over from one season to the next less than its success rate?",
        "method": "FBS team-seasons 2016-2025 with 6+ FBS games (ST). Year-to-year correlation of offensive explosive-play rate "
                  "and, as the benchmark, of offensive success rate; the estimate is success-rate persistence minus explosive "
                  f"persistence ({RESAMPLES} paired bootstrap resamples, seed {SEED}). Also: defensive explosive-rate persistence "
                  "and within-season odd-week/even-week reliability. Explosive: runs of 10+ and passes of 20+ yards.",
        "protocol": _protocol(
            data="ST team-game statistics from the play pipeline, 2016-2025.",
            control="Success rate measured on the same plays is the persistence benchmark.",
            uncertainty="Paired bootstrap over consecutive team-season pairs.",
            validation="Two-halves replication and a within-season split-half check.",
            leakage="Each season pair compares completed seasons only; no forecast is produced."),
        "result": {"season_pairs": len(data),
                   "offense_explosive_year_to_year_r": round(_corr([(x[0], x[1]) for x in data]), 4),
                   "offense_success_year_to_year_r": round(_corr([(x[2], x[3]) for x in data]), 4),
                   "defense_explosive_year_to_year_r": round(_corr([(x[4], x[5]) for x in data]), 4),
                   "difference_success_minus_explosive": round(effect, 4), "interval_95": ci,
                   "within_season_team_seasons": len(within),
                   "within_season_explosive_r": round(_corr([(x[0], x[1]) for x in within]), 4),
                   "within_season_success_r": round(_corr([(x[2], x[3]) for x in within]), 4),
                   "replication": halves},
        "supported": _verdict(effect, ci, halves),
        "contradictions": [],
        "limitations": ["Explosive plays are rarer than successful plays, so part of the lower persistence is sampling noise "
                        "rather than a less stable skill; the within-season check shows how much.",
                        "Coaching and roster changes between seasons are not controlled.",
                        "Thresholds (10/20 yards) are one convention."],
    }


# ---------------------------------------------------------------- 5. recruiting and multi-year success
def recruiting_multi_year(catalog):
    inp = Inputs(catalog)
    rec = inp.by_team_season("recruiting_class_snapshot")
    hist = inp.by_team_season("historical_record", "team_id")

    def wp(t, s):
        r = hist.get((t, s))
        return _win_pct(inp.take(r)["entry"]) if r else None
    rows = []
    for (t, s) in sorted({k for k in rec if 2019 <= k[1] <= 2022}):
        classes = [rec.get((t, y)) for y in range(s - 3, s + 1)]
        if any(c is None for c in classes):
            continue
        grades = [(inp.take(c)["recruiting"].get("mean_publisher_grade"), c["payload"]["recruiting"].get("players") or 0)
                  for c in classes]
        if any(g is None or n == 0 for g, n in grades):
            continue
        talent = sum(g * n for g, n in grades) / sum(n for _, n in grades)
        now, before = wp(t, s), wp(t, s - 1)
        future = [wp(t, y) for y in (s + 1, s + 2, s + 3)]
        if now is None or before is None or any(f is None for f in future):
            continue
        rows.append((talent, (now + before) / 2, statistics.fmean(future), s))
    resid_future = _residual([(x[1], x[2]) for x in rows])
    resid_talent = _residual([(x[1], x[0]) for x in rows])
    data = [(a, b, x[3]) for a, b, x in zip(resid_talent, resid_future, rows)]
    stat = lambda part: _corr([(x[0], x[1]) for x in part])
    effect, ci = stat(data), _ci(data, stat)
    raw = _corr([(x[0], x[2]) for x in rows])
    past = _corr([(x[1], x[2]) for x in rows])
    split = {}
    for label, years in (("2019-2020", (2019, 2020)), ("2021-2022", (2021, 2022))):
        part = [x for x in data if x[2] in years]
        split[label] = {"n": len(part), "estimate": round(stat(part), 4) if len(part) > 10 else None}
    return {
        "key": "recruiting-talent-vs-future-wins", "inputs": inp.summary(), "relation": "extension of recruiting-grade-vs-win-pct",
        "question": "Does a program's four-class recruiting grade at season s carry information about its win percentage in "
                    "seasons s+1 to s+3 beyond its win percentage in seasons s-1 and s?",
        "method": "Anchor seasons 2019-2022 (RE recruiting classes 2016-2022 and HI records 2018-2025). Talent: the player-weighted "
                  "mean publisher grade of classes s-3..s. Outcome: mean win percentage over s+1..s+3. Control: mean win "
                  "percentage of s-1 and s, removed from both talent and outcome (partial correlation). "
                  f"{RESAMPLES} bootstrap resamples (seed {SEED}); replication on anchor seasons 2019-2020 and 2021-2022.",
        "protocol": _protocol(
            data="RE recruiting class snapshots and HI season records.",
            control="Recent results (two seasons) are partialled out of both talent and future results.",
            uncertainty="Bootstrap over program-anchor rows (rows overlap across anchors, so the interval is optimistic).",
            validation="Replication on two non-overlapping groups of anchor seasons.",
            leakage="Every outcome season is after the last recruiting class used; grades are as retained today, and the "
                    "publisher may have revised them after signing (see limitations)."),
        "result": {"program_anchors": len(rows), "raw_talent_vs_future_r": round(raw, 4),
                   "recent_results_vs_future_r": round(past, 4), "partial_correlation": round(effect, 4), "interval_95": ci,
                   "replication": split},
        "supported": not (ci[0] <= 0 <= ci[1]) and all(v["estimate"] is not None and (v["estimate"] > 0) == (effect > 0)
                                                       for v in split.values()),
        "contradictions": [],
        "limitations": ["Recruiting grades come from an upstream publisher; the redistribution question is open (permission register).",
                        "Transfers are not in recruiting classes, and transfer volume rose sharply from 2021.",
                        "Anchor rows overlap (a program appears in up to four anchors), so the interval understates uncertainty.",
                        "Grades may have been revised after signing; this is not a strictly pregame data vintage."],
    }


# ---------------------------------------------------------------- 6. turnover predictability within a season
def turnover_within_season(catalog):
    inp = Inputs(catalog)
    rows = _stat_games(catalog, inp)
    by = defaultdict(list)
    for me, them in rows:
        by[(me["team"], me["season"])].append((me.get("date") or "", me, them))
    data = []
    for (t, s), gs in by.items():
        if len(gs) < 8:
            continue
        gs.sort(key=lambda x: x[0])
        half = len(gs) // 2

        def m(part):
            n = len(part)
            to = sum(them["off"]["turnovers"] - me["off"]["turnovers"] for _, me, them in part) / n
            ypp = (sum(me["off"]["yards"] for _, me, _ in part) / sum(me["off"]["plays"] for _, me, _ in part)
                   - sum(them["off"]["yards"] for _, _, them in part) / sum(them["off"]["plays"] for _, _, them in part))
            pts = sum(me["pf"] - me["pa"] for _, me, _ in part) / n
            return to, ypp, pts
        a, b = m(gs[:half]), m(gs[half:])
        data.append((a[0], b[0], a[1], b[1], a[2], b[2], s))

    def gap(sample):
        return _corr([(x[2], x[3]) for x in sample]) - _corr([(x[0], x[1]) for x in sample])
    effect, ci = gap(data), _ci(data, gap)
    halves = _split(data, lambda x: x[6], gap)
    # Does first-half turnover margin say anything about second-half scoring margin once first-half yards per play is known?
    resid_pts = _residual([(x[2], x[5]) for x in data])
    resid_to = _residual([(x[2], x[0]) for x in data])
    partial = _corr(list(zip(resid_to, resid_pts)))
    return {
        "key": "turnover-margin-within-season", "inputs": inp.summary(), "relation": "extension of turnover-margin-persistence",
        "question": "Within a season, does a team's turnover margin in its first half of FBS games predict its turnover margin in "
                    "the second half less well than yards-per-play margin predicts itself?",
        "method": "FBS team-seasons 2016-2025 with 8+ FBS games (ST), split by date into first and second halves. The estimate is "
                  "split-half correlation of yards-per-play margin minus that of turnover margin "
                  f"({RESAMPLES} paired bootstrap resamples, seed {SEED}); replication on 2016-2020 and 2021-2025. Secondary: "
                  "partial correlation of first-half turnover margin with second-half scoring margin after first-half yards per play.",
        "protocol": _protocol(
            data="ST team-game statistics, 2016-2025.",
            control="Yards-per-play margin on the same games is the benchmark; the secondary check partials it out.",
            uncertainty="Paired bootstrap over team-seasons.",
            validation="Two-halves replication; the earlier study's year-to-year result is the cross-check.",
            leakage="Second-half outcomes are never used to form first-half measures."),
        "result": {"team_seasons": len(data),
                   "turnover_split_half_r": round(_corr([(x[0], x[1]) for x in data]), 4),
                   "ypp_split_half_r": round(_corr([(x[2], x[3]) for x in data]), 4),
                   "difference_ypp_minus_turnover": round(effect, 4), "interval_95": ci,
                   "first_half_turnovers_vs_second_half_points_partial_r": round(partial, 4), "replication": halves},
        "supported": _verdict(effect, ci, halves),
        "contradictions": [],
        "limitations": ["Half-seasons contain four to seven games, so both measures are noisy.",
                        "Opponent strength differs between halves (conference play is later)."],
    }


# ---------------------------------------------------------------- 7. red-zone efficiency
def red_zone_persistence(catalog):
    inp = Inputs(catalog)
    rows = _stat_games(catalog, inp)
    ts = {k: v for k, v in _season_sums(rows, lambda e: (e["team"], e["season"])).items()
          if v["games"] >= 6 and v["o_rz_trips"] >= 15 and v["o_drives"]}
    rz = lambda v: v["o_rz_td"] / v["o_rz_trips"]
    ppd = lambda v: v["o_drive_pts"] / v["o_drives"]
    data = [(rz(ts[(t, s - 1)]), rz(v), ppd(ts[(t, s - 1)]), ppd(v), s) for (t, s), v in ts.items() if (t, s - 1) in ts]

    def gap(sample):
        return _corr([(x[2], x[3]) for x in sample]) - _corr([(x[0], x[1]) for x in sample])
    effect, ci = gap(data), _ci(data, gap)
    halves = _split(data, lambda x: x[4], gap)
    # Beyond overall efficiency: does last season's red-zone rate say anything about this season's points per drive?
    partial = _corr(list(zip(_residual([(x[2], x[0]) for x in data]), _residual([(x[2], x[3]) for x in data]))))
    return {
        "key": "red-zone-td-rate-persistence", "inputs": inp.summary(), "relation": "new investigation (proposed topic 9)",
        "question": "Does an offense's red-zone touchdown rate carry over from one season to the next less than its points per drive?",
        "method": "FBS team-seasons 2016-2025 with 6+ FBS games and 15+ red-zone trips (ST). Year-to-year correlation of red-zone "
                  "touchdown rate and, as the benchmark, of points per drive; the estimate is points-per-drive persistence minus "
                  f"red-zone persistence ({RESAMPLES} paired bootstrap resamples, seed {SEED}); replication on 2016-2020 and "
                  "2021-2025. Secondary: partial correlation of last season's red-zone rate with this season's points per drive "
                  "after last season's points per drive.",
        "protocol": _protocol(
            data="ST team-game statistics (red-zone trips and touchdowns, drives and drive points), 2016-2025.",
            control="Points per drive on the same team-seasons is the persistence benchmark and the partial-correlation control.",
            uncertainty="Paired bootstrap over consecutive team-season pairs.",
            validation="Two-halves replication.",
            leakage="Only completed seasons are compared; no forecast is produced."),
        "result": {"season_pairs": len(data), "red_zone_td_rate_year_to_year_r": round(_corr([(x[0], x[1]) for x in data]), 4),
                   "points_per_drive_year_to_year_r": round(_corr([(x[2], x[3]) for x in data]), 4),
                   "difference_ppd_minus_red_zone": round(effect, 4), "interval_95": ci,
                   "prior_red_zone_vs_next_ppd_partial_r": round(partial, 4), "replication": halves},
        "supported": _verdict(effect, ci, halves),
        "contradictions": [],
        "limitations": ["Red-zone trips are few per season (often 30-60), so the rate is noisy.",
                        "Red-zone trips come from the play pipeline's drive data; field-goal decisions are not separated."],
    }


# ---------------------------------------------------------------- blocked topics (data not in the catalog)
BLOCKED = [
    {"key": "returning-production-vs-improvement", "topic": "Returning production",
     "question": "Is the share of last season's production (snaps, yards, tackles) that returns associated with improvement?",
     "requirement": "Player-level returning production (snaps or usage shares) by season. The catalog holds only observed roster "
                    "membership (PL continuity measures), which is not production; the earlier roster-retention study already "
                    "covers that proxy and is not repeated here.",
     "next_action": "Identify a permitted source of player usage or returning-production aggregates; register it in the source "
                    "register with its terms before any acquisition."},
    {"key": "special-teams-contribution", "topic": "Special teams contributions",
     "question": "How much of the scoring margin is associated with special-teams play (field goals, punts, returns)?",
     "requirement": "Kicking, punting and return outcomes per game. The ST team-game statistics hold offensive plays, drives, "
                    "red zone, third down, sacks and turnovers only; special-teams plays are not retained.",
     "next_action": "Extend the existing play pipeline's aggregation to special-teams play types from the already-permitted play "
                    "source, then register the new statistic definitions."},
]

STUDIES = [home_field_adjusted, early_vs_late, cross_conference, explosive_persistence, recruiting_multi_year,
           turnover_within_season, red_zone_persistence]


# ---------------------------------------------------------------- availability check for proposed topics
def check_availability(catalog, requirement):
    """How many current records of the kind exist, and how many carry the field (dotted path into the payload)."""
    records = catalog.current([requirement["kind"]])
    field = requirement.get("field")
    if not field:
        return {"kind": requirement["kind"], "records": len(records), "with_field": len(records)}

    def has(payload):
        node = payload
        for part in field.split("."):
            if not isinstance(node, dict) or part not in node:
                return False
            node = node[part]
        return node is not None
    return {"kind": requirement["kind"], "field": field, "records": len(records),
            "with_field": sum(1 for r in records if has(r["payload"]))}


def review_topics(catalog, review):
    """Each proposed topic with its availability measured in this catalog; a topic marked runnable must have data."""
    out = []
    for topic in review["topics"]:
        checks = [check_availability(catalog, r) for r in topic["requires"]]
        available = all(c["with_field"] > 0 for c in checks)
        out.append({**topic, "availability": checks, "data_available": available,
                    "consistent": available or topic["status"] == "blocked"})
    return out
