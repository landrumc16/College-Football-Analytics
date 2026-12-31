"""Research dossiers: the verified, citable evidence a Journal article may use, drawn from the Master Knowledge Library.

Each source carries what a footnote needs: the originating institution, a title, the date of the underlying event or
release, a public URL, a locator (the record or JSON path within the published file), the Library record identifier
and the exact values it supports. An article may cite only sources in its dossier, and every number in its prose must
be one of the values of a source cited in the same paragraph (``gates.py``).

Inputs are published or Library-filed records only; nothing here fetches from the network or computes new
predictions. The season recaps' recalculated expectations keep their own provenance labels.
"""
from __future__ import annotations

import gzip
import json
from pathlib import Path

from cfa_knowledge.identity import cfa_id

ROOT = Path(__file__).resolve().parents[2]
SITE = "https://landrumc16.github.io/College-Football-Analytics"
REPO = "https://github.com/landrumc16/College-Football-Analytics/blob/main"
CFBD = "CollegeFootballData.com (game data), filed in the Institute's Master Knowledge Library"
INSTITUTE = "College Football Analytics Institute"
ALIASES = {"Miami": "Miami (FL)"}          # season-recap and Library display names


def _games(season):
    path = ROOT / f"research/v8/team-games/{season}.json.gz"
    return json.loads(gzip.open(path).read())["rows"] if path.exists() else []


def game_source(row, school, season):
    """A completed game from the Library's team-game archive (one row per team per game)."""
    gid = str(row["game_id"])
    us, them = row.get("pf"), row.get("pa")
    result = "W" if us is not None and them is not None and us > them else "L"
    where = {"home": "home", "away": "away", "neutral": "neutral site"}.get(row.get("site"), row.get("site"))
    return {"id": f"game-{gid}-{school}", "kind": "game", "institution": CFBD,
            "title": f"FBS game record, {season}: {school} {us}, {row['opp']} {them}",
            "date": row["date"][:10], "url": f"{REPO}/research/v8/team-games/{season}.json.gz",
            "locator": f"rows[game_id={gid}, team={school}]", "record_id": cfa_id("game", f"cfbd-game/{gid}"),
            "values": [us, them, season, abs(us - them)], "facts": {"opponent": row["opp"], "result": result, "site": where, "week": row.get("week"),
                                                   "season_type": row.get("season_type"),
                                                   "points_for": us, "points_against": them}}


def result_institution(game):
    """Who stated the result a Library game record carries: CFBD, or the official athletics calendar the Institute
    verified it from before CFBD had it (result_source). A citation never credits CFBD for a result CFBD did not give."""
    source = game.get("result_source") or ""
    if source and "collegefootballdata.com" not in source:
        host = source.split("/")[2] if "//" in source else source
        return (f"Official athletics calendar ({host}), verified independently by the Institute; filed in the "
                "Institute's Master Knowledge Library")
    return CFBD


def library_game_source(game, school):
    """A 2026 game record from the Library's published generation (knowledge/facts.json), with its versioned ref."""
    home = game["home"] == school
    us, them = (game["home_score"], game["away_score"]) if home else (game["away_score"], game["home_score"])
    opp = game["away"] if home else game["home"]
    label = game.get("display_label") or game.get("label") or game.get("season_type")
    return {"id": f"library-{game['id'].rsplit(':', 1)[-1]}-{school}", "kind": "game",
            "institution": result_institution(game),
            **({"result_source": game["result_source"]} if game.get("result_source") else {}),
            "title": f"Game record, {game['start_date'][:10]}: {game['away']} {game['away_score']}, "
                     f"{game['home']} {game['home_score']} ({label})",
            "date": game["start_date"][:10], "url": f"{SITE}/knowledge/facts.json",
            "locator": f"games[id={game['id']}]", "record_id": game.get("ref") or game["id"],
            "values": [v for v in (us, them, int(game["start_date"][:4]), abs(us - them), game.get("home_seed"),
                                   game.get("away_seed")) if v is not None],
            "facts": {"opponent": opp, "result": "W" if us > them else "L", "label": label,
                      "round": game.get("round"), "seeds": {"home": game.get("home_seed"), "away": game.get("away_seed")},
                      "site": "neutral site" if game.get("neutral_site") else ("home" if home else "away"),
                      "points_for": us, "points_against": them}}


def _forms(x):
    """The representations a writer may print for a measured value (rates as percentages, rounded forms)."""
    if not isinstance(x, (int, float)):
        return []
    out = {x, round(x, 1), round(x, 2), round(x)}
    if 0 <= abs(x) <= 1:
        out |= {round(100 * x), round(100 * x, 1)}
    return sorted(out)


def season_tally_source(school, season):
    """Season record tallied from the Library's CFBD game rows (all opponents; regular season and postseason apart)."""
    rows = [r for r in _games(season) if r.get("team") == school and r.get("pf") is not None]
    if not rows:
        return None
    def tally(kind):
        sel = [r for r in rows if (r.get("season_type") == "postseason") == (kind == "postseason")]
        return sum(r["pf"] > r["pa"] for r in sel), sum(r["pf"] < r["pa"] for r in sel), sum(r["pf"] for r in sel), \
            sum(r["pa"] for r in sel)
    (w, l, pf, pa), (pw, pl, ppf, ppa) = tally("regular"), tally("postseason")
    return {"id": f"season-{season}-{school}", "kind": "season_tally", "institution": INSTITUTE + " (tally of CFBD game records)",
            "title": f"{season} season record from the Library's game records: {school}", "date": str(season),
            "url": f"{REPO}/research/v8/team-games/{season}.json.gz", "locator": f"rows[team={school}, season={season}]",
            "record_id": None, "derived_from": [cfa_id("game", f"cfbd-game/{r['game_id']}") for r in rows],
            "values": [season, w, l, pf, pa, pw, pl, w + pw, l + pl, len(rows)],
            "facts": {"regular": [w, l], "postseason": [pw, pl], "points": [pf, pa], "games": len(rows),
                      "conference": rows[0].get("team_conf")}}


def stats_source(school):
    doc = json.loads((ROOT / "web/public/v8-team-stats.json").read_text())
    team = doc["teams"].get(school) or doc["teams"].get(ALIASES.get(school, ""))
    if not team:
        return None
    fields, defs = doc["fields"], doc["definitions"]
    values, facts = [], {}
    for side in ("offense", "defense"):
        for key, row in (team.get(side) or {}).items():
            rec = dict(zip(fields, row))
            facts[f"{side}.{key}"] = {"label": defs.get(key, {}).get("label", key), "raw": rec.get("raw"),
                                      "rank": rec.get("raw_rank"), "adjusted_rank": rec.get("adjusted_rank"), "n": rec.get("n")}
            values += _forms(rec.get("raw")) + [rec.get("raw_rank"), rec.get("adjusted_rank"),
                                                int(rec["n"]) if rec.get("n") is not None else None]
    return {"id": f"stats-2026-{school}", "kind": "team_stats", "institution": INSTITUTE + " (from CFBD play data)",
            "title": f"2026 team statistics, regular season: {school}", "date": (doc.get("generated_at") or "")[:10],
            "url": f"{SITE}/v8-team-stats.json", "locator": f"teams[{school}]", "record_id": None,
            "derived_from": ["published dataset v8-team-stats.json (play-level CFBD data, private store)"],
            "values": sorted({v for v in values if v is not None} | {len(doc["teams"])}),
            "facts": {"metrics": facts, "fbs_teams": len(doc["teams"]), "method": doc.get("method")}}


def championship_sources(school):
    facts = json.loads((ROOT / "web/public/knowledge/facts.json").read_text())
    out = []
    for c in facts.get("championships", []):
        if c.get("champion") in {school, ALIASES.get(school, school)}:
            out.append({"id": f"championship-{c['season']}-{school}", "kind": "championship", "institution": CFBD,
                        "title": f"{c['season']} {c['conference']} championship: {c['champion']}", "date": str(c["season"]),
                        "url": f"{SITE}/knowledge/facts.json", "locator": f"championships[conference={c['conference']}]",
                        "record_id": c["ref"], "values": [c["season"]], "facts": c})
    return out


def recap_source(school, season=2026):
    path = ROOT / f"web/public/season-recaps/{season}.json"
    if not path.exists():
        return None
    doc = json.loads(path.read_text())
    rec = doc["schools"].get(school) or doc["schools"].get(ALIASES.get(school, ""))
    if not rec:
        return None
    rs, pre, hist, qual = rec["regular_season"], rec.get("preseason") or {}, rec.get("history") or {}, rec.get("quality") or {}
    values = [season, rs["wins"], rs["losses"], rs["points_for"], rs["points_against"], rs["average_margin"],
              pre.get("expected_wins"), pre.get("rating_rank"), hist.get("expected_wins"), hist.get("wins"),
              hist.get("losses"), round(100 * hist["win_pct"]) if hist.get("win_pct") is not None else None,
              qual.get("preseason_rank"), qual.get("final_rank"), qual.get("teams"),
              (rec.get("schedule") or {}).get("difficulty_rank"), len(hist.get("seasons") or [])]
    for chance in (pre.get("chance_at_least_actual"), pre.get("chance_at_most_actual"), hist.get("chance_at_least_actual"),
                   pre.get("expected_wins_sd"), pre.get("expected_margin"), pre.get("rating"), qual.get("final_rating")):
        values += _forms(chance)
    arch = (rec.get("in_season") or {}).get("archived_forecasts") or {}
    values += [arch.get("games"), arch.get("actual_wins"), arch.get("expected_wins")]
    ctx = rec.get("context") or {}
    values += [ctx.get("transfers_in"), ctx.get("transfers_out")]
    for share in (ctx.get("returning_production"), ctx.get("roster_retention")):
        values += _forms(share)
    return {"id": f"recap-{season}-{school}", "kind": "season_recap", "institution": INSTITUTE,
            "title": f"Season Recap {season}: {school}", "date": (doc.get("generated_at") or "")[:10],
            "url": f"{SITE}/season-recaps/{season}.json", "locator": f"schools[{rec.get('team', school)}]",
            "record_id": f"season-recap:{season}:{school}",
            "values": sorted({f for v in values if v is not None for f in _forms(v)}),
            "facts": {"summary": rec["summary"], "headline": rec["headline"]["text"],
                      "context": ctx, "provenance": {"preseason": pre.get("provenance"), "method": doc.get("provenance")},
                      "postseason": rec.get("postseason"), "context_notes": rec.get("context_notes")}}


def membership_source(school):
    doc = json.loads((ROOT / "research/v8/fbs-membership.json").read_text())
    by_season = {int(s): m.get(school) for s, m in doc.items() if m.get(school)}
    return {"id": f"membership-{school}", "kind": "membership", "institution": CFBD,
            "title": f"FBS conference membership by season, 2016-2026: {school}", "date": "2026",
            "url": f"{REPO}/research/v8/fbs-membership.json", "locator": f"<season>[{school}]",
            "record_id": cfa_id("membership_series", f"fbs-membership/{school}"),
            "values": sorted(by_season), "facts": {"by_season": by_season}}


def build(school, seasons=range(2016, 2027)):
    """Every citable source for one school: season recaps, games 2016-2026, memberships."""
    sources = []
    for season in seasons:
        rec = recap_source(school, season)
        if rec:
            sources.append(rec)
        for row in _games(season):
            if row.get("team") == school and row.get("pf") is not None:
                sources.append(game_source(row, school, season))
        tally = season_tally_source(school, season)
        if tally:
            sources.append(tally)
    sources += [s for s in [stats_source(school)] if s] + championship_sources(school)
    archived = {s["record_id"].split("@")[0] for s in sources if s["kind"] == "game"}
    facts = json.loads((ROOT / "web/public/knowledge/facts.json").read_text())
    names = {school, ALIASES.get(school, school)}
    for game in facts["games"]:
        if (game["home"] in names or game["away"] in names) and game.get("completed") \
                and game["id"] not in archived and game.get("home_score") is not None:
            sources.append(library_game_source(game, game["home"] if game["home"] in names else game["away"]))
    sources.append(membership_source(school))
    return {"school": school, "sources": {s["id"]: s for s in sources}}


def series(school, opponent, seasons=range(2016, 2027)):
    """Head-to-head games between two schools from the Library archive, oldest first."""
    out = []
    for season in seasons:
        for row in _games(season):
            if row.get("team") == school and row.get("opp") == opponent and row.get("pf") is not None:
                out.append(game_source(row, school, season))
    return out


def series_source(school, opponent, seasons=range(2016, 2027)):
    """Every meeting between two schools in the Library's game archive, including the seasons with none."""
    games = series(school, opponent, seasons)
    met = sorted({int(g["date"][:4]) if g["facts"]["season_type"] != "postseason" else int(g["values"][2]) for g in games})
    wins = sum(g["facts"]["result"] == "W" for g in games)
    return {"id": f"series-{school}-{opponent}", "kind": "series", "institution": INSTITUTE + " (from CFBD game records)",
            "title": f"{school} vs. {opponent}: every meeting in the Library's game records, {seasons[0]}-{seasons[-1]}",
            "date": f"{seasons[0]}-{seasons[-1]}", "url": f"{REPO}/research/v8/team-games",
            "locator": f"rows[team={school}, opp={opponent}], seasons {seasons[0]}-{seasons[-1]}",
            "record_id": None, "derived_from": [g["record_id"] for g in games] or ["no meeting in the archive"],
            "values": [len(games), wins, len(games) - wins, seasons[0], seasons[-1]] + sorted(set(met))
                      + [g["values"][0] for g in games] + [g["values"][1] for g in games]
                      + [sum(g["values"][0] for g in games), sum(g["values"][1] for g in games)]
                      + [abs(g["values"][0] - g["values"][1]) for g in games]
                      + [y for y in seasons if y not in set(met)],
            "facts": {"meetings": [(g["date"], g["facts"]["points_for"], g["facts"]["points_against"], g["facts"]["site"])
                                   for g in games], "seasons_met": met,
                      "seasons_without": [y for y in seasons if y not in set(met)]}}


def build_with_series(school, opponents):
    d = build(school)
    for opp in opponents:
        src = series_source(school, opp)
        d["sources"][src["id"]] = src
    return d
