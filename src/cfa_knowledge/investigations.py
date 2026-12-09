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


# ---------------------------------------------------------------- fourth pass: game statistics (ST) studies
# Each study states a control, an alternative explanation, and an independent replication: the same estimate on the
# earlier (2016-2020) and later (2021-2025) halves of the archive. A result counts as supported only if the full-sample
# interval excludes zero AND both halves agree in sign.
EARLY, LATE = range(2016, 2021), range(2021, 2026)
DEFINITIONS = ("Team-game statistics from the V8 play pipeline (ST): success uses 50%/70%/100% of the yards needed on downs "
               "1/2/3-4; explosive plays are runs of 10+ and passes of 20+ yards; garbage-time plays are excluded upstream.")


def _games(catalog, inp, seasons=range(2016, 2026)):
    """Completed FBS-vs-FBS games with both teams' statistics: {game_id: (season, [entry, entry])}."""
    games = defaultdict(list)
    for r in catalog.current(["team_game_stat"]):
        e = r["payload"]["entry"]
        if e.get("season") in seasons and e.get("team_fbs") and e.get("opp_fbs") and e.get("has_plays") and e.get("pf") is not None:
            games[e["game_id"]].append((r, e))
    out = {}
    for gid, pair in games.items():
        # Games where either side has no counted plays (data gaps) are left out rather than imputed.
        if len(pair) == 2 and all(e["off"].get("plays") for _, e in pair):
            for r, _ in pair:
                inp.take(r)
            out[gid] = (pair[0][1]["season"], [pair[0][1], pair[1][1]])
    return out


def _team_seasons(games, min_games=6):
    """Per team-season sums of each side's statistics, keyed (team, season)."""
    acc = defaultdict(lambda: {"games": 0, "plays": 0, "pf": 0, "pa": 0, "drives": 0, "to_own": 0, "to_opp": 0,
                               "yards": 0, "opp_yards": 0, "opp_plays": 0})
    for season, (a, b) in games.values():
        for me, them in ((a, b), (b, a)):
            t = acc[(me["team"], season)]
            t["games"] += 1; t["plays"] += me["off"]["plays"]; t["pf"] += me["pf"]; t["pa"] += me["pa"]
            t["drives"] += me["off"]["drives"]; t["to_own"] += me["off"]["turnovers"]; t["to_opp"] += them["off"]["turnovers"]
            t["yards"] += me["off"]["yards"]; t["opp_yards"] += them["off"]["yards"]; t["opp_plays"] += them["off"]["plays"]
    return {k: v for k, v in acc.items() if v["games"] >= min_games and v["plays"] and v["opp_plays"] and v["drives"]}


def _split(rows, season_of, stat):
    """The statistic on the earlier and later halves of the archive (independent replication)."""
    out = {}
    for label, years in (("2016-2020", EARLY), ("2021-2025", LATE)):
        part = [r for r in rows if season_of(r) in years]
        out[label] = {"n": len(part), "estimate": round(stat(part), 4) if len(part) > 10 else None}
    return out


def _verdict(effect, ci, halves):
    agree = all(h["estimate"] is not None and (h["estimate"] > 0) == (effect > 0) for h in halves.values())
    return not (ci[0] <= 0 <= ci[1]) and agree


def pace_and_scoring(catalog):
    """Does a faster pace go with more total points in a team's games, beyond scoring efficiency? Cabinet: ST."""
    inp = Inputs(catalog)
    ts = _team_seasons(_games(catalog, inp))
    rows = [(k[1], v["plays"] / v["games"], (v["pf"] + v["pa"]) / v["games"], v["pf"] / v["drives"]) for k, v in ts.items()]
    pace_pts = [(p, t) for _, p, t, _ in rows]
    effect, ci = _corr(pace_pts), _ci(pace_pts, _corr)
    # Control: remove points per drive (efficiency) from total points, then correlate pace with what remains.
    resid = _residual([(e, t) for _, _, t, e in rows])
    controlled = list(zip([p for _, p, _, _ in rows], resid))
    c_effect, c_ci = _corr(controlled), _ci(controlled, _corr)
    # Within-program change: season-to-season change in pace vs change in total points (removes stable program traits).
    by = {k: v for k, v in ts.items()}
    deltas = [((v["plays"] / v["games"]) - (by[(t, s - 1)]["plays"] / by[(t, s - 1)]["games"]),
               ((v["pf"] + v["pa"]) / v["games"]) - ((by[(t, s - 1)]["pf"] + by[(t, s - 1)]["pa"]) / by[(t, s - 1)]["games"]), s)
              for (t, s), v in by.items() if (t, s - 1) in by]
    d_effect = _corr([(a, b) for a, b, _ in deltas])
    halves = _split(rows, lambda r: r[0], lambda part: _corr([(r[1], _r) for r, _r in zip(part, _residual([(x[3], x[2]) for x in part]))]))
    supported = _verdict(c_effect, c_ci, halves)
    return {
        "key": "pace-vs-total-scoring", "inputs": inp.summary(),
        "question": "Do teams that run more offensive plays per game see more total points in their games, beyond what scoring "
                    "efficiency explains?",
        "method": "FBS team-seasons 2016-2025 with 6+ FBS games (ST team-game statistics). Correlation of offensive plays per game "
                  "with combined points per game; control: correlation after removing the team's points per drive; within-program "
                  "check: season-to-season changes; replication on 2016-2020 and 2021-2025 (controlled estimate). "
                  f"95% intervals from {RESAMPLES} bootstrap resamples (seed {SEED}). " + DEFINITIONS,
        "result": {"team_seasons": len(rows), "raw_correlation": round(effect, 4), "raw_interval_95": ci,
                   "controlled_correlation": round(c_effect, 4), "interval_95": c_ci,
                   "within_program_change_correlation": round(d_effect, 4), "within_program_pairs": len(deltas), "replication": halves},
        "supported": supported,
        "contradictions": ([] if (d_effect > 0) == (c_effect > 0) else
                           [f"Within programs, changes in pace and total points move in the opposite direction (r = {d_effect:+.3f})."]),
        "limitations": ["Plays per game reflect both tempo and how long drives last; seconds per play are not separated here.",
                        "Alternative explanation: teams that trail run more plays (comebacks), so pace may follow scoring rather than cause it; "
                        "garbage time is excluded upstream, which reduces but does not remove this.",
                        "2020 seasons were irregular and are included; the 2023 clock rule lowered plays in later seasons (see the clock-rule study)."],
    }


def turnover_persistence(catalog):
    """Is turnover margin less persistent from season to season than yards-per-play margin? Cabinet: ST."""
    inp = Inputs(catalog)
    ts = _team_seasons(_games(catalog, inp))

    def margins(v):
        return ((v["to_opp"] - v["to_own"]) / v["games"], v["yards"] / v["plays"] - v["opp_yards"] / v["opp_plays"])
    pairs = [(margins(ts[(t, s - 1)]), margins(v), s) for (t, s), v in ts.items() if (t, s - 1) in ts]
    data = [(a[0], b[0], a[1], b[1], s) for a, b, s in pairs]

    def gap(sample):
        return _corr([(x[2], x[3]) for x in sample]) - _corr([(x[0], x[1]) for x in sample])
    to_r, ypp_r = _corr([(x[0], x[1]) for x in data]), _corr([(x[2], x[3]) for x in data])
    effect, ci = gap(data), _ci(data, gap)
    halves = _split(data, lambda x: x[4], gap)
    return {
        "key": "turnover-margin-persistence", "inputs": inp.summary(),
        "question": "Does a team's turnover margin carry over from one season to the next less than its yards-per-play margin does?",
        "method": "Consecutive FBS team-seasons 2016-2025 (ST). Year-to-year correlation of turnover margin per game and, as the "
                  "comparison (control), of yards-per-play margin; the estimate is the difference (yards-per-play persistence minus "
                  f"turnover persistence). Replication on 2016-2020 and 2021-2025. 95% interval from {RESAMPLES} paired bootstrap "
                  f"resamples (seed {SEED}). " + DEFINITIONS,
        "result": {"season_pairs": len(data), "turnover_margin_year_to_year_r": round(to_r, 4),
                   "yards_per_play_margin_year_to_year_r": round(ypp_r, 4),
                   "difference_ypp_minus_turnover": round(effect, 4), "interval_95": ci, "replication": halves},
        "supported": _verdict(effect, ci, halves),
        "contradictions": [] if to_r < ypp_r else ["Turnover margin was at least as persistent as yards-per-play margin."],
        "limitations": ["Persistence also depends on roster continuity and coaching changes, which are not controlled here.",
                        "Turnovers include fumbles lost and interceptions as counted by the play pipeline; defensive and special-teams "
                        "touchdowns are not separated."],
    }


def clock_rule_plays(catalog):
    """Did plays per game fall when the first-down clock rule took effect in 2023? Cabinet: ST."""
    inp = Inputs(catalog)
    games = _games(catalog, inp)
    per_game = [(s, a["off"]["plays"] + b["off"]["plays"]) for s, (a, b) in games.values()]
    by_season = {s: {"games": sum(1 for x, _ in per_game if x == s),
                     "plays_per_game": round(statistics.fmean(p for x, p in per_game if x == s), 2)} for s in sorted({s for s, _ in per_game})}
    before = [(p, False) for s, p in per_game if s in (2021, 2022)]
    after = [(p, True) for s, p in per_game if s in (2023, 2024, 2025)]

    def diff(sample):
        a = [p for p, c in sample if c]
        b = [p for p, c in sample if not c]
        return statistics.fmean(a) - statistics.fmean(b) if a and b else 0.0
    data = before + after
    effect, ci = diff(data), _ci(data, diff)
    # Placebo: the same comparison across two earlier periods with no such rule change (2016-2017 vs 2018-2019).
    placebo = [(p, s in (2018, 2019)) for s, p in per_game if s in (2016, 2017, 2018, 2019)]
    p_effect, p_ci = diff(placebo), _ci(placebo, diff)
    after_2023 = [(p, s == 2023) for s, p in per_game if s in (2022, 2023)]
    first_year = diff(after_2023)
    # Primary estimate: the change beyond the background trend (difference in differences), resampling both periods.
    rng = random.Random(SEED)
    draws = sorted(diff([data[rng.randrange(len(data))] for _ in data]) - diff([placebo[rng.randrange(len(placebo))] for _ in placebo])
                   for _ in range(RESAMPLES))
    did, did_ci = effect - p_effect, [round(draws[int(0.025 * RESAMPLES)], 4), round(draws[int(0.975 * RESAMPLES) - 1], 4)]
    return {
        "key": "clock-rule-plays-per-game", "inputs": inp.summary(),
        "question": "Did the number of offensive plays per FBS game fall after the 2023 rule that keeps the clock running after first downs?",
        "method": "Combined offensive plays in completed FBS-vs-FBS games (ST). 2023-2025 compared with 2021-2022 (2020 excluded as "
                  "irregular); placebo control: 2018-2019 compared with 2016-2017, a period without a comparable clock change; the "
                  f"first rule season alone (2023 vs 2022) as replication. The verdict uses the difference in differences (rule-period change "
                  f"minus placebo change). 95% intervals from {RESAMPLES} bootstrap resamples (seed {SEED}). "
                  "The rule's date is a pending-citation statement in the concept library. " + DEFINITIONS,
        "result": {"games_before": len(before), "games_after": len(after), "difference_plays_per_game": round(effect, 2),
                   "interval_95": ci, "placebo_difference": round(p_effect, 2), "placebo_interval_95": p_ci,
                   "first_rule_season_difference": round(first_year, 2),
                   "difference_beyond_trend": round(did, 2), "difference_beyond_trend_interval_95": did_ci, "by_season": by_season},
        "supported": not (did_ci[0] <= 0 <= did_ci[1]) and (first_year < 0) == (did < 0),
        "contradictions": ([] if p_ci[0] <= 0 <= p_ci[1] else
                           [f"The placebo period also changed ({p_effect:+.2f} plays per game), so a background decline exists; the "
                            "verdict rests on the change beyond it."]),
        "limitations": ["Counts are offensive plays from play-by-play after removing garbage time, not official play counts.",
                        "Alternative explanations: a 2024 two-minute timeout and other rule or tempo trends overlap the later seasons.",
                        "The rule's effective date is filed as pending citation; this study does not establish it."],
    }


def explosive_margin(catalog):
    """Beyond efficiency, is winning the explosive-play battle associated with the scoring margin? Cabinet: ST."""
    inp = Inputs(catalog)
    games = _games(catalog, inp)
    rows = []
    for season, (a, b) in games.values():
        # One row per game, from the side with the lower team name (deterministic orientation).
        me, them = (a, b) if a["team"] < b["team"] else (b, a)
        sr = me["off"]["succ"] / me["off"]["plays"] - them["off"]["succ"] / them["off"]["plays"]
        rows.append((season, me["off"]["expl"] - them["off"]["expl"], me["pf"] - me["pa"], sr))
    resid = _residual([(r[3], r[2]) for r in rows])
    data = [(r[1], e, r[0]) for r, e in zip(rows, resid)]
    stat = lambda part: _corr([(x[0], x[1]) for x in part])
    effect, ci = stat(data), _ci(data, stat)
    raw = _corr([(r[1], r[2]) for r in rows])
    halves = _split(data, lambda x: x[2], stat)
    wins = [(r[1] > 0, r[2] > 0) for r in rows if r[1] != 0 and r[2] != 0]
    return {
        "key": "explosive-margin-vs-score-margin", "inputs": inp.summary(),
        "question": "In FBS games, is the explosive-play margin associated with the scoring margin after accounting for the "
                    "success-rate margin (play-by-play efficiency)?",
        "method": "Completed FBS-vs-FBS games 2016-2025 (ST), one row per game. The scoring margin is regressed on the success-rate "
                  "margin (control); the residual is correlated with the explosive-play margin. Replication on 2016-2020 and "
                  f"2021-2025. 95% interval from {RESAMPLES} bootstrap resamples (seed {SEED}). " + DEFINITIONS,
        "result": {"games": len(rows), "raw_correlation": round(raw, 4), "controlled_correlation": round(effect, 4), "interval_95": ci,
                   "games_won_by_team_with_more_explosives": round(sum(1 for e, w in wins if e == w) / len(wins), 4) if wins else None,
                   "replication": halves},
        "supported": _verdict(effect, ci, halves),
        "contradictions": [],
        "limitations": ["Explosive plays partly cause the scoring margin directly (long touchdowns), so this is not evidence of a "
                        "tactical lever; it shows explosiveness carries information beyond success rate.",
                        "Thresholds (10/20 yards) are one convention; other thresholds were not tested."],
    }


STUDIES = [coaching_continuity, roster_retention, recruiting_strength, home_field, pace_and_scoring, turnover_persistence,
           clock_rule_plays, explosive_margin]


def file_all(imp):
    """Run every study on the importer's catalog and file question -> study run -> finding / null result."""
    from .priority_studies import BLOCKED, STUDIES as PRIORITY
    protocol = cfa_id("protocol", "v10-research/protocol")
    filed = []
    for study in STUDIES + PRIORITY:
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
                              "relation": r.get("relation", "original study"), "protocol": r.get("protocol"),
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
        filed.append({"key": r["key"], "kind": kind, "result": r["result"], "inputs": r["inputs"]["by_cabinet"],
                      "relation": r.get("relation", "original study")})
    # Topics whose data the catalog does not hold are filed as blocked questions, never estimated from a substitute.
    for b in BLOCKED:
        imp.file({"record_id": cfa_id("question", "investigations/" + b["key"]), "kind": "question",
                  "title": b["question"][:140], "source_ids": ["cfa-research"],
                  "payload": {"question": b["question"], "topic": b["topic"], "status": "blocked: required data not in the catalog",
                              "data_requirement": b["requirement"], "next_action": b["next_action"],
                              "origin": "owner priority topic (fifth pass)"},
                  "facets": {"subject": ["research", "investigation", "blocked"], "discipline": ["Institutional Research"]},
                  "epistemic": "unresolved_question", "verification": "registered", "provenance": "derived"})
        filed.append({"key": b["key"], "kind": "blocked", "requirement": b["requirement"]})
    # The independent report's twenty proposed topics, each with its availability measured in this catalog.
    from pathlib import Path
    from .priority_studies import review_topics
    review = json.loads((Path(__file__).resolve().parents[2] / "data/knowledge/research-topics-review.json").read_text())
    imp.topic_review = review_topics(imp.catalog, review)
    for t in imp.topic_review:
        imp.file({"record_id": cfa_id("research_queue", f"research-topics/{t['number']:02d}"), "kind": "research_queue",
                  "title": f"Proposed topic {t['number']}: {t['topic']}"[:140], "source_ids": ["cfa-research"],
                  "payload": {k: t[k] for k in ("number", "topic", "report_says", "relation", "status", "note", "availability",
                                                "data_available")} | {"origin": review["origin"]},
                  "facets": {"subject": ["research", "proposed topic"], "discipline": ["Institutional Research"]},
                  "epistemic": "unresolved_question", "verification": "registered", "provenance": "derived"})
    return filed


def main(argv=None):
    import argparse
    from .__main__ import open_catalog
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default="build/knowledge")
    a = ap.parse_args(argv)
    catalog = open_catalog(a.root)
    from .priority_studies import STUDIES as PRIORITY
    for study in STUDIES + PRIORITY:
        r = study(catalog)
        print(json.dumps({"key": r["key"], "supported": r["supported"], "inputs": r["inputs"]["by_cabinet"],
                          "result": {k: v for k, v in r["result"].items() if k != "by_season"}}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
