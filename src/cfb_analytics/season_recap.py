"""Season recaps: every FBS school's season measured against four kinds of expectation.

1. Preseason expectation: expected regular-season wins and margin from the model's preseason ratings.
2. In-season expectation: projected regular-season wins after every week, from the ratings available at that point.
3. Program history: the school's own regular-season win rate over the previous five seasons (2020 excluded, as in
   the published historical results).
4. Actual performance: regular-season and postseason results (kept apart), scoring margin, the change in model rating
   and schedule strength.

Everything uses the incumbent's own rating and prediction functions (``ratings.calculate_ratings``, ``predictions.predict``,
default ``ModelSettings``); no model, weight or setting is changed or fitted here. Each expectation carries its
provenance. Recalculated expectations are never labelled as archived forecasts. Authentic archived pregame forecasts
appear only where they exist: the report's results-versus-forecast for 2026, and the dated publication ledger from
December 24, 2026 onward.

A perspective's verdict comes from its own probability distribution, not from a grading weight. For the preseason
it is the distribution of wins implied by the game probabilities; for history, a binomial at the school's past win
rate. A season is "above" an expectation when a record at least this good had at most a 16% chance (about one standard
deviation), "below" when a record at least this poor had at most a 16% chance, and "in line" otherwise. There is no
composite score.

Context (head-coach continuity, in-season head-coach changes, roster retention, returning production and transfers)
comes from the verified team-level personnel records. It is shown as context and never as the cause of a result.
Injuries and availability are not recorded and stay unknown.

Reserved validation sample: 2025 weeks 6-14 (R-2025-W6-14) are never rated or predicted here. The 2025 recap shows
results and program history only.

Archive: a completed season is published once to ``web/public/season-recaps/<season>.json`` with ``archived_at`` and is
never rebuilt. The season in progress is rebuilt on every refresh (an unchanged rebuild leaves the file untouched), and
each new day's published projections are appended to ``data/season-recaps/ledger-<season>.jsonl``.
"""
from __future__ import annotations

import argparse
import gzip
import json
import math
from datetime import datetime, timezone
from pathlib import Path

from .model import ModelSettings
from .predictions import predict
from .ratings import Game, Team, calculate_ratings

ROOT = Path(__file__).resolve().parents[2]
HISTORY_GAMES = ROOT / "research" / "v8" / "team-games"
MEMBERSHIP = ROOT / "research" / "v8" / "fbs-membership.json"
PERSONNEL = ROOT / "research" / "v10" / "personnel"
LEDGER = ROOT / "data" / "season-recaps"
PUBLIC = ROOT / "web" / "public" / "season-recaps"     # also the archive of completed seasons
HISTORY_SEASONS = range(2016, 2026)
FIRST_RECAP = 2017                        # 2016 is the carry-over burn-in season: it has no preseason rating
RESERVED = {2025: 5}                      # R-2025-W6-14: no model calculation reads 2025 after week 5
EXCLUDED_FROM_HISTORY = {2020}            # as in the published historical results
HISTORY_WINDOW, HISTORY_MINIMUM = 5, 3
TAIL = 0.16                               # about one standard deviation, one-sided
PRIOR_INTERCEPT, PRIOR_WEIGHT = 0.9847, 0.4569   # the carry-over prior of the historical walk-forward replay
ALIASES = {"Miami": "Miami (FL)", "App State": "Appalachian State", "Sam Houston": "Sam Houston State",
           "UL Monroe": "ULM"}
S = ModelSettings()
PROVENANCE = {
    "current_preseason": "Calculated from the model's preseason ratings (the published season's priors) with the unchanged "
                         "prediction function. It was not archived as a forecast before the season.",
    "history_preseason": "Retrospective: preseason rating = 0.9847 + 0.4569 x the previous season's final rating, the "
                         "carry-over prior of the historical walk-forward replay. Talent, returning-production and "
                         "coaching terms were not part of that replay. No forecast was published for this season.",
    "in_season": "Recalculated after each week from the results available at that point, with the unchanged rating and "
                 "prediction functions. These are not archived forecasts.",
}


# ----------------------------------------------------------------------------------------------------------- inputs
def _history_rows(season):
    return json.loads(gzip.decompress((HISTORY_GAMES / f"{season}.json.gz").read_bytes()))["rows"]


def history_games(season):
    """Unique games of one archived season: (regular, postseason) lists of game dicts."""
    regular, post, seen = [], [], set()
    for r in _history_rows(season):
        if r["game_id"] in seen:
            continue
        seen.add(r["game_id"])
        home, away, hs, as_ = (r["opp"], r["team"], r["pa"], r["pf"]) if r["site"] == "away" else (r["team"], r["opp"], r["pf"], r["pa"])
        home, away = ALIASES.get(home, home), ALIASES.get(away, away)
        g = {"game_id": r["game_id"], "week": r["week"], "date": r["date"], "home": home, "away": away, "home_score": hs,
             "away_score": as_, "neutral": r["site"] == "neutral", "completed": hs is not None and as_ is not None, "label": None}
        if not g["completed"]:
            continue                      # an archived season is complete: a game without a score was not played
        (regular if r["season_type"] == "regular" else post).append(g)
    key = lambda g: (g["week"], g["date"] or "", g["game_id"])
    return sorted(regular, key=key), sorted(post, key=key)


def current_games(snapshot, postseason):
    regular = [{"game_id": g["game_id"], "week": g["week"], "date": g.get("start_date"), "home": ALIASES.get(g["home"], g["home"]),
                "away": ALIASES.get(g["away"], g["away"]), "home_score": g.get("home_score"), "away_score": g.get("away_score"),
                "neutral": bool(g.get("neutral_site")), "completed": bool(g.get("completed")), "label": None}
               for g in snapshot["games"]]
    post = [{"game_id": g["game_id"], "week": g.get("week"), "date": g.get("start_date"), "home": ALIASES.get(g["home"], g["home"]),
             "away": ALIASES.get(g["away"], g["away"]), "home_score": g.get("home_score"), "away_score": g.get("away_score"),
             "neutral": bool(g.get("neutral_site")), "completed": bool(g.get("completed")), "label": g.get("label")}
            for g in (postseason or {}).get("games", [])]
    key = lambda g: (g["week"] or 0, g["date"] or "", str(g["game_id"]))
    return sorted(regular, key=key), sorted(post, key=key)


def membership():
    """FBS membership by season with the app's verified school names."""
    raw = json.loads(MEMBERSHIP.read_text())
    return {s: {ALIASES.get(t, t): c for t, c in teams.items()} for s, teams in raw.items()}


def personnel_context(season):
    """Verified team-level context for one season; a missing record stays None."""
    from . import personnel
    try:
        base = {ALIASES.get(t, t): v for t, v in personnel.team_context(season).items()}
    except (OSError, ValueError, KeyError):
        base = {}
    def derived(kind):
        p = PERSONNEL / f"derived-{kind}-{season}.json"
        return {ALIASES.get(t, t): v for t, v in json.loads(p.read_text())["teams"].items()} if p.exists() else {}
    coaches, returning, portal = derived("coaches"), derived("returning"), derived("portal")
    teams = set(base) | set(coaches) | set(returning) | set(portal)
    out = {}
    for t in teams:
        b, c, r, p = base.get(t, {}), coaches.get(t, {}), returning.get(t, {}), portal.get(t, {})
        out[t] = {"head_coach": b.get("head_coach", "unknown"), "head_coaches_in_season": c.get("head_coaches"),
                  "roster_retention": b.get("roster_retention"), "returning_production": r.get("percentPPA"),
                  "transfers_in": p.get("transfers_in"), "transfers_out": p.get("transfers_out")}
    return out


# ------------------------------------------------------------------------------------------------------ statistics
def win_distribution(probabilities):
    """Exact distribution of wins for independent games with these win probabilities."""
    dist = [1.0]
    for p in probabilities:
        nxt = [0.0] * (len(dist) + 1)
        for k, v in enumerate(dist):
            nxt[k] += v * (1 - p)
            nxt[k + 1] += v * p
        dist = nxt
    return dist


def verdict(dist, actual):
    """'above', 'below' or 'in_line', with both tail probabilities (no weights, no composite score)."""
    at_least, at_most = sum(dist[actual:]), sum(dist[:actual + 1])
    v = "above" if at_least <= TAIL else "below" if at_most <= TAIL else "in_line"
    return v, round(at_least, 4), round(at_most, 4)


def _rate(ratings, team):
    return ratings[team].adaptive_rating if team in ratings else S.fcs_opponent_rating


def _probability(ratings, team, g):
    p = predict(g["home"], g["away"], _rate(ratings, g["home"]), _rate(ratings, g["away"]), neutral=g["neutral"],
                home_field_advantage=S.home_field_advantage, model_scale=S.win_probability_scale)
    home_p, margin = p.model_home_probability, p.home_margin
    return (home_p, margin) if g["home"] == team else (1 - home_p, -margin)


def _rank(ratings, members):
    order = sorted(members, key=lambda t: (-ratings[t].adaptive_rating, t))
    return {t: i + 1 for i, t in enumerate(order)}


def _won(team, g):
    mine, theirs = (g["home_score"], g["away_score"]) if g["home"] == team else (g["away_score"], g["home_score"])
    return mine > theirs, mine - theirs


def _team_games(games, team):
    return [g for g in games if team in (g["home"], g["away"])]


# --------------------------------------------------------------------------------------------------------- builder
def build_season(season, members, regular, post, priors, *, provenance_key, context, history_rates, archived=None,
                 last_model_week=None, ledger=None, now=None):
    """Recaps for every school in ``members`` ({team: conference}). ``priors`` None withholds the model perspectives."""
    model_regular = [g for g in regular if last_model_week is None or g["week"] <= last_model_week]
    completed = [g for g in model_regular if g["completed"] and g["home_score"] != g["away_score"]]
    weeks = sorted({g["week"] for g in completed})
    snapshots = {}
    if priors is not None:
        teams = [Team(t, c, priors[t]) for t, c in sorted(members.items())]
        played = []
        snapshots[0] = calculate_ratings(teams, [], S)
        for w in weeks:
            played += [Game(g["home"], g["away"], g["home_score"], g["away_score"], g["week"]) for g in completed if g["week"] == w]
            snapshots[w] = calculate_ratings(teams, played, S)
    ranks = {w: _rank(r, members) for w, r in snapshots.items()}
    final = (snapshots[weeks[-1]] if weeks else snapshots[0]) if snapshots else None
    final_rank = _rank(final, members) if final else {}
    pre_rank = _rank(snapshots[0], members) if priors is not None else {}
    opponent_strength = {}
    if final:
        for t in members:
            opps = [_rate(final, g["away"] if g["home"] == t else g["home"]) for g in _team_games(model_regular, t)]
            opponent_strength[t] = sum(opps) / len(opps) if opps else None
        known = sorted((v, t) for t, v in opponent_strength.items() if v is not None)
        sos_rank = {t: len(known) - i for i, (v, t) in enumerate(known)}   # 1 = hardest schedule
    out = {}
    for team, conference in sorted(members.items()):
        mine = _team_games(regular, team)
        done = [g for g in mine if g["completed"] and g["home_score"] is not None]
        results = [_won(team, g) for g in done]
        wins = sum(1 for w, m in results if w and m != 0)
        losses = sum(1 for w, m in results if not w and m != 0)
        scheduled = len(mine)
        recap = {"team": team, "season": season, "conference": conference,
                 "regular_season": {"wins": wins, "losses": losses, "games": len(done), "scheduled": scheduled,
                                    "points_for": sum((g["home_score"] if g["home"] == team else g["away_score"]) for g in done),
                                    "points_against": sum((g["away_score"] if g["home"] == team else g["home_score"]) for g in done),
                                    "average_margin": round(sum(m for _, m in results) / len(results), 1) if results else None}}
        pgames = []
        for g in _team_games(post, team):
            entry = {"label": g["label"], "opponent": g["away"] if g["home"] == team else g["home"], "date": g["date"]}
            if g["completed"] and g["home_score"] is not None:
                won, margin = _won(team, g)
                mine_pts = g["home_score"] if g["home"] == team else g["away_score"]
                entry.update(result="W" if won else "L", score=f"{mine_pts}-{mine_pts - margin}")
            else:
                entry["result"] = None
            pgames.append(entry)
        recap["postseason"] = {"wins": sum(1 for p in pgames if p["result"] == "W"),
                               "losses": sum(1 for p in pgames if p["result"] == "L"),
                               "pending": sum(1 for p in pgames if p["result"] is None), "games": pgames}
        # 1. preseason
        if priors is None:
            recap["preseason"] = {"withheld": True}
        else:
            probs = [_probability(snapshots[0], team, g) for g in mine]
            dist = win_distribution([p for p, _ in probs])
            v, at_least, at_most = verdict(dist, wins) if len(done) == scheduled else (None, None, None)
            recap["preseason"] = {"provenance": provenance_key, "rating": round(snapshots[0][team].adaptive_rating, 2),
                                  "rating_rank": pre_rank[team], "expected_wins": round(sum(p for p, _ in probs), 2),
                                  "expected_wins_sd": round(math.sqrt(sum(p * (1 - p) for p, _ in probs)), 2),
                                  "expected_margin": round(sum(m for _, m in probs) / len(probs), 1) if probs else None,
                                  "chance_at_least_actual": at_least, "chance_at_most_actual": at_most, "verdict": v}
        # 2. in season (recalculated); archived and ledger evidence beside it
        if priors is not None:
            points = []
            for w in [0] + weeks:
                r = snapshots[w]
                so_far = [g for g in done if g["week"] <= w]
                left = [g for g in mine if g["week"] > w or not g["completed"]]
                proj = sum(1 for g in so_far if _won(team, g)[0] and _won(team, g)[1] != 0) + sum(_probability(r, team, g)[0] for g in left)
                points.append([w, round(proj, 2), round(r[team].adaptive_rating, 2), ranks[w][team]])
            recap["in_season"] = {"provenance": "in_season", "points": points}
        else:
            recap["in_season"] = {"withheld": True}
        if archived and team in archived:
            recap.setdefault("in_season", {})["archived_forecasts"] = archived[team]
        if ledger:
            recap.setdefault("in_season", {})["published"] = [[e["date"], *e["teams"][team]] for e in ledger if team in e["teams"]]
        # 3. program history
        rate = history_rates.get(team)
        if rate and len(done) == scheduled and done:
            dist = win_distribution([rate["win_pct"]] * len(done))
            v, at_least, at_most = verdict(dist, wins)
            recap["history"] = {**rate, "expected_wins": round(rate["win_pct"] * len(done), 2), "verdict": v,
                                "chance_at_least_actual": at_least, "chance_at_most_actual": at_most}
        else:
            recap["history"] = {**(rate or {}), "verdict": None, "available": bool(rate)}
        # 4. quality and schedule
        if priors is not None and final:
            recap["quality"] = {"preseason_rating": round(snapshots[0][team].adaptive_rating, 2),
                                "final_rating": round(final[team].adaptive_rating, 2),
                                "change": round(final[team].adaptive_rating - snapshots[0][team].adaptive_rating, 2),
                                "preseason_rank": pre_rank[team], "final_rank": final_rank[team], "teams": len(members)}
            recap["schedule"] = {"average_opponent_rating": round(opponent_strength[team], 2) if opponent_strength.get(team) is not None else None,
                                 "difficulty_rank": sos_rank.get(team), "teams": len(sos_rank)}
        recap["context"] = context.get(team) or {"head_coach": "unknown"}
        recap["summary"], recap["context_notes"] = explain(recap)
        recap["headline"] = headline(recap)
        out[team] = recap
    return out


def history_rates(season, records):
    """Previous-five-season regular-season win rate (2020 excluded), from ``records`` {season: {team: (w, l)}}."""
    window = [s for s in sorted(records, reverse=True) if s < season and s not in EXCLUDED_FROM_HISTORY][:HISTORY_WINDOW]
    out = {}
    for team in {t for s in window for t in records[s]}:
        seasons = [s for s in window if team in records[s]]
        w = sum(records[s][team][0] for s in seasons)
        n = sum(sum(records[s][team]) for s in seasons)
        if len(seasons) >= HISTORY_MINIMUM and n:
            out[team] = {"seasons": sorted(seasons), "win_pct": round(w / n, 4), "wins": w, "losses": n - w}
    return out


def regular_records(season, members):
    regular, _ = history_games(season)
    rec = {}
    for t in members:
        res = [_won(t, g) for g in regular if t in (g["home"], g["away"]) and g["completed"]]
        rec[t] = (sum(1 for w, m in res if w and m), sum(1 for w, m in res if not w and m))
    return rec


# ----------------------------------------------------------------------------------------------------- explanation
WORDS = {"above": "better than", "below": "worse than", "in_line": "in line with"}


def explain(r):
    """Plain statistical sentences, then contextual notes (never stated as causes)."""
    rs, s = r["regular_season"], []
    record = f"{rs['wins']}-{rs['losses']}"
    pre, hist = r.get("preseason", {}), r.get("history", {})
    if pre.get("verdict"):
        s.append(f"The {record} regular season was {WORDS[pre['verdict']]} the preseason expectation of "
                 f"{pre['expected_wins']:.1f} wins (rated No. {pre['rating_rank']} before the season).")
    elif pre.get("expected_wins") is not None:
        s.append(f"Preseason expectation: {pre['expected_wins']:.1f} regular-season wins (rated No. {pre['rating_rank']}); "
                 f"{rs['games']} of {rs['scheduled']} regular-season games are complete.")
    if hist.get("verdict"):
        s.append(f"Against the program's previous {len(hist['seasons'])} seasons ({hist['win_pct']:.0%} of regular-season "
                 f"games won), the record was {WORDS[hist['verdict']]} its recent standard of {hist['expected_wins']:.1f} wins.")
    q = r.get("quality")
    if q:
        # Ranks, not raw ratings: the rating scale widens as results accumulate, so only the relative position compares.
        a, b = q["preseason_rank"], q["final_rank"]
        direction = "improved" if b < a else "declined" if b > a else "was unchanged"
        s.append(f"Relative team quality {direction}: No. {a} of {q['teams']} by model rating before the season, "
                 f"No. {b} {'at the end of the regular season' if rs['games'] == rs['scheduled'] else 'now'}.")
    sched = r.get("schedule") or {}
    if sched.get("difficulty_rank"):
        s.append(f"Schedule difficulty: No. {sched['difficulty_rank']} of {sched['teams']} by average opponent rating.")
    p = r["postseason"]
    if p["games"]:
        decided = [g for g in p["games"] if g["result"]]
        names = "; ".join(f"{g['result']} {g['score']} vs. {g['opponent']}" + (f" ({g['label']})" if g["label"] else "") for g in decided)
        s.append(f"Postseason, counted separately: {p['wins']}-{p['losses']}" + (f" ({names})" if names else "")
                 + (f", {p['pending']} game{'s' if p['pending'] != 1 else ''} still to play" if p["pending"] else "") + ".")
    c, notes = r.get("context") or {}, []
    if c.get("head_coach") == "new":
        notes.append("First season under a new head coach (verified continuity record).")
    elif c.get("head_coach") == "continuing":
        notes.append("The same head coach as the previous season (verified continuity record).")
    if (c.get("head_coaches_in_season") or 0) > 1:
        notes.append(f"{c['head_coaches_in_season']} head coaches are recorded for this season (an in-season change or interim).")
    if c.get("returning_production") is not None:
        notes.append(f"Returning production: {c['returning_production']:.0%} of the previous season's (PPA share).")
    if c.get("transfers_in") is not None:
        notes.append(f"Transfer portal: {c['transfers_in']} in, {c['transfers_out']} out.")
    if notes:
        notes.append("These are context, not causes: no study here attributes the result to them. Injuries and "
                     "availability are not recorded.")
    return s, notes


def headline(r):
    """The season in one phrase, from the regular-season verdicts alone (no weights): every available verdict above or
    in line with at least one above is "successful"; below with none above is "disappointing"; both directions is
    "mixed"; all in line is "as expected". The postseason is described separately and never changes this phrase."""
    rs = r["regular_season"]
    if rs["games"] < rs["scheduled"] or not rs["scheduled"]:
        return {"verdict": "in_progress", "text": f"Season in progress: {rs['wins']}-{rs['losses']} so far."}
    found = {k: r[k]["verdict"] for k in ("preseason", "history") if (r.get(k) or {}).get("verdict")}
    if not found:
        return {"verdict": None, "text": "No expectation is available to compare this season with."}
    ups, downs = [k for k, v in found.items() if v == "above"], [k for k, v in found.items() if v == "below"]
    name = {"preseason": "the preseason expectation", "history": "the program's recent standard"}
    if ups and downs:
        return {"verdict": "mixed", "basis": found, "text": f"Mixed: better than {name[ups[0]]}, worse than {name[downs[0]]}."}
    if ups:
        return {"verdict": "successful", "basis": found,
                "text": "Successful: better than " + " and ".join(name[k] for k in ups) + "."}
    if downs:
        return {"verdict": "disappointing", "basis": found,
                "text": "Disappointing: worse than " + " and ".join(name[k] for k in downs) + "."}
    return {"verdict": "as_expected", "basis": found, "text": "As expected: in line with " + " and ".join(name[k] for k in found) + "."}


# ------------------------------------------------------------------------------------------------------ publication
def _write(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload, separators=(",", ":"), sort_keys=True) + "\n", encoding="utf-8")
    tmp.replace(path)


def build_history(seasons=None):
    """Complete archived seasons (2017-2025) from the research archive; 2025 without model perspectives."""
    members_by = membership()
    records = {s: regular_records(s, members_by[str(s)]) for s in HISTORY_SEASONS}
    previous, out = {}, {}
    for season in HISTORY_SEASONS:
        members = members_by[str(season)]
        regular, post = history_games(season)
        reserved = season in RESERVED
        priors = None if reserved else {t: PRIOR_INTERCEPT + PRIOR_WEIGHT * previous.get(t, S.new_team_rating) for t in members}
        if not reserved:
            teams = [Team(t, c, priors[t]) for t, c in sorted(members.items())]
            final = calculate_ratings(teams, [Game(g["home"], g["away"], g["home_score"], g["away_score"], g["week"])
                                              for g in regular if g["completed"] and g["home_score"] != g["away_score"]], S)
            previous = {t: r.adaptive_rating for t, r in final.items()}
        if season < FIRST_RECAP or (seasons and season not in seasons):
            continue
        recaps = build_season(season, members, regular, post, priors, provenance_key="history_preseason",
                              context=personnel_context(season), history_rates=history_rates(season, records),
                              last_model_week=RESERVED.get(season))
        out[season] = payload(season, recaps, "final", withheld=("2025 weeks 6-14 are a reserved validation sample: model "
                                                                 "expectations for 2025 are withheld." if reserved else None))
    return out


def payload(season, recaps, status, *, withheld=None, generated_at=None, archived_at=None):
    return {"schema_version": 1, "season": season, "status": status,
            "generated_at": generated_at or datetime.now(timezone.utc).isoformat(), "archived_at": archived_at,
            "method": __doc__.strip().split("\n\n")[0], "provenance": PROVENANCE, "tail_probability": TAIL,
            "withheld": withheld, "schools": recaps}


def season_complete(post):
    return any(g["completed"] and "National Championship" in (g["label"] or "") for g in post)


def build_current(season, report, snapshot, postseason, roster, history_records, *, ledger=None):
    members = {t["name"]: t["conference"] for t in roster}
    priors = {t["name"]: t["prior"] for t in roster}
    regular, post = current_games(snapshot, postseason)
    perf = report.get("performance") or {}
    archived = {t: {"games": v["games_with_forecasts"], "expected_wins": round(v["expected_wins"], 2), "actual_wins": v["actual_wins"]}
                for t, v in perf.items() if v.get("games_with_forecasts")}
    recaps = build_season(season, members, regular, post, priors, provenance_key="current_preseason",
                          context=personnel_context(season), history_rates=history_rates(season, history_records),
                          archived=archived, ledger=ledger)
    return payload(season, recaps, "final" if season_complete(post) else "in_progress")


def ledger_entry(report):
    day = (report.get("generated_at") or "")[:10]
    return {"date": day, "report_generated_at": report.get("generated_at"),
            "teams": {r["team"]: [round(r["projected_wins"], 2), round(r["rating"], 2), r["rank"]] for r in report["rankings"]}}


def append_ledger(path, report):
    """Append today's published projections once; earlier lines are never rewritten."""
    lines = [json.loads(l) for l in path.read_text().splitlines() if l.strip()] if path.exists() else []
    entry = ledger_entry(report)
    if entry["date"] and all(l["date"] != entry["date"] for l in lines):
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry, separators=(",", ":"), sort_keys=True) + "\n")
        lines.append(entry)
    return lines


def archive(season, data):
    """Write a completed season once. An existing archive is kept unchanged and returned."""
    path = PUBLIC / f"{season}.json"
    if path.exists():
        old = json.loads(path.read_text())
        if old.get("archived_at"):
            return old
    data = {**data, "archived_at": datetime.now(timezone.utc).isoformat()}
    _write(path, data)
    return data


def verified_current_snapshot(snapshot, roster, inbox, *, now=None):
    """Reuse the same official-results readiness gate as the season report, without provider calls."""
    from .official_results import apply, eligible_finals
    finals, disputed = eligible_finals(inbox)
    return apply(snapshot, finals, {t["name"] for t in roster}, now=now, disputed=disputed)


def publish_index(input_updates=None):
    # Keep the latest input-status receipt separately from the assessment: an incomplete
    # input must not rewrite an existing recap or advance its generated_at.
    index = PUBLIC / "index.json"
    prior = json.loads(index.read_text()) if index.exists() else {}
    statuses = {s["season"]: s["input_status"] for s in prior.get("seasons", []) if "input_status" in s}
    statuses.update(input_updates or {})
    seasons = []
    for p in sorted(PUBLIC.glob("[0-9][0-9][0-9][0-9].json")):
        d = json.loads(p.read_text())
        entry = {"season": d["season"], "status": d["status"], "archived_at": d.get("archived_at"),
                 "generated_at": d["generated_at"], "withheld": d.get("withheld")}
        if d["season"] in statuses:
            entry["input_status"] = statuses[d["season"]]
        seasons.append(entry)
    _write(PUBLIC / "index.json", {"schema_version": 1, "seasons": sorted(seasons, key=lambda s: -s["season"])})


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--history", action="store_true", help="archive the completed research seasons (2017-2025)")
    ap.add_argument("--season", type=int, help="rebuild the season in progress from the published files")
    a = ap.parse_args(argv)
    if a.history:
        for season, data in build_history().items():
            archive(season, data)
    input_updates = {}
    if a.season:
        season = a.season
        existing = PUBLIC / f"{season}.json"
        if existing.exists() and json.loads(existing.read_text()).get("archived_at"):
            data = json.loads(existing.read_text())
        else:
            from .parity import load_baseline
            report = json.loads((ROOT / "data" / f"season-{season}-report.json").read_text())
            snapshot = json.loads((ROOT / "data" / f"cfbd-{season}-games.json").read_text())
            post_path = ROOT / "web" / "public" / f"postseason-{season}.json"
            postseason = json.loads(post_path.read_text()) if post_path.exists() else None
            roster = load_baseline()[0]
            snapshot = verified_current_snapshot(snapshot, roster, ROOT / "operations" / "rapid-inbox")
            receipt = snapshot["official_results"]
            if not receipt["ready"]:
                print("::warning::Season recap retained: " + "; ".join(receipt["reasons"]))
                publish_index({season: {"state": "incomplete", "reasons": receipt["reasons"]}})
                return
            input_updates[season] = {"state": "verified"}
            members_by = membership()
            records = {s: regular_records(s, members_by[str(s)]) for s in HISTORY_SEASONS if s < season}
            ledger = append_ledger(LEDGER / f"ledger-{season}.jsonl", report)
            data = build_current(season, report, snapshot, postseason, roster, records, ledger=ledger)
            data["regular_season_inputs"] = {
                "cfbd_retrieved_at": receipt["cfbd_retrieved_at"],
                "official_finals": receipt["applied"],
            }
            if data["status"] == "final":
                data = archive(season, data)
        publish(season, data)
    publish_index(input_updates)


def publish(season, data):
    """Write the public copy; an unchanged rebuild keeps the existing file (and its timestamp), so no new commit."""
    path = PUBLIC / f"{season}.json"
    if path.exists():
        old = json.loads(path.read_text())
        if {k: v for k, v in old.items() if k != "generated_at"} == {k: v for k, v in data.items() if k != "generated_at"}:
            return old
    _write(path, data)
    return data


if __name__ == "__main__":
    main()
