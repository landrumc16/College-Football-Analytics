"""Postseason games (conference championships filed as postseason, bowls, CFP) for event-driven publication.

  python -m cfb_analytics.postseason     # run by refresh-data.yml after the season report is rebuilt

Writes data/cfbd-2026-postseason.json (normalised CFBD rows, the watcher's calendar) and
web/public/postseason-2026.json (what the site shows). Predictions apply the existing official formula to the
published ratings: home rating - away rating + home edge (none at neutral sites), probability from the same
workbook logistic and scale (`model.model_home_margin`, `model.win_probability_from_rating_gap`). Postseason results
are published as results only and are not fed back into the ratings, so every model output is unchanged.

CFBD quota: CFBD lists no postseason games until bowls are announced, so the call is skipped before December unless
postseason games are already known. A failed call keeps the last good files.
"""
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request
from .quota_client import urlopen

from .ingestion import normalize_cfbd_games
from .model import model_home_margin, win_probability_from_rating_gap

SEASON = 2026
DATA = Path(f"data/cfbd-{SEASON}-postseason.json")
PUBLIC = Path(f"web/public/postseason-{SEASON}.json")
REPORT = Path(f"data/season-{SEASON}-report.json")
ALIASES = {"Miami": "Miami (FL)", "App State": "Appalachian State", "Sam Houston": "Sam Houston State", "UL Monroe": "ULM"}


def rapid_schedule(snap, fbs):
    """Postseason games eligible for rapid finals: FBS against FBS only (FCS, Division II and III championships and the
    Celebration Bowl are not published), in the identity shape the rapid publisher validates. Needs no CFBD call: the
    retained calendar already lists every announced bowl and CFP game with its kickoff."""
    fbs = set(fbs)
    return [{"game_id": g["game_id"], "week": g.get("week"), "home": g["home"], "away": g["away"],
             "neutral_site": g.get("neutral_site"), "completed": bool(g.get("completed")), "home_score": g.get("home_score"),
             "away_score": g.get("away_score"), "start_date": g.get("start_date"), "season_type": "postseason"}
            for g in (snap or {}).get("games", []) if g.get("home") in fbs and g.get("away") in fbs]


def fbs_teams(report):
    return {r["team"] for r in (report or {}).get("rankings", [])}


def fetch(season, key):
    req = Request(f"https://api.collegefootballdata.com/games?year={season}&seasonType=postseason",
                  headers={"Authorization": f"Bearer {key}", "Accept": "application/json"})
    with urlopen(req, timeout=45) as r:
        return json.load(r)


def should_fetch(now, existing):
    return now.month == 12 or now.month == 1 or bool(existing.get("games"))


def snapshot(raw, season, retrieved_at):
    notes = {int(r["id"]): (r.get("notes") or r.get("name") or "") for r in raw if isinstance(r, dict) and r.get("id") is not None}
    games = []
    for g in normalize_cfbd_games(raw, season):
        games.append({"game_id": int(g.game_id), "season": season, "week": g.week, "home": ALIASES.get(g.home, g.home),
                      "away": ALIASES.get(g.away, g.away), "completed": g.completed, "home_score": g.home_score,
                      "away_score": g.away_score, "neutral_site": g.neutral_site, "start_date": g.start_date,
                      "label": notes.get(int(g.game_id), "")})
    games.sort(key=lambda g: (g["start_date"] or "", g["game_id"]))
    return {"season": season, "season_type": "postseason", "source": "collegefootballdata.com/games?seasonType=postseason",
            "retrieved_at": retrieved_at, "games": games}


def public(snap, report):
    ratings = {r["team"]: r["rating"] for r in report["rankings"]}
    meta = report.get("model_metadata", {})
    edge, scale = meta.get("home_field_advantage", 3.0), meta.get("prediction_scale", 18.0)
    out = []
    for g in snap["games"]:
        row = {k: g[k] for k in ("game_id", "week", "home", "away", "neutral_site", "start_date", "label", "completed", "home_score", "away_score")}
        if not g["completed"] and g["home"] in ratings and g["away"] in ratings:
            margin = model_home_margin(ratings[g["home"]], ratings[g["away"]], neutral=g["neutral_site"], home_field_advantage=edge)
            p = win_probability_from_rating_gap(margin, scale)
            row["prediction"] = {"home_margin": round(margin, 2), "home_win_probability": round(p, 4),
                                 "predicted_winner": g["home"] if margin >= 0 else g["away"]}
        out.append(row)
    return {"season": snap["season"], "retrieved_at": snap["retrieved_at"], "ratings_from": report.get("retrieved_at"),
            "model_id": meta.get("model_id"), "games": out}


def merge_official(doc, selections, report):
    """Add the official CFP first-round matchups (cfp_selections) to the public postseason file, with the same model
    picks, unless CFBD already lists that game. Official selections need no CFBD call."""
    if not selections:
        return doc
    ratings = {r["team"]: r["rating"] for r in report.get("rankings", [])}
    meta = report.get("model_metadata", {})
    edge, scale = meta.get("home_field_advantage", 3.0), meta.get("prediction_scale", 18.0)
    games = list(doc.get("games", []))
    listed = {frozenset((g["home"], g["away"])) for g in games}
    for m in selections["first_round"]:
        if frozenset((m["home"], m["away"])) in listed:
            continue
        row = {"game_id": f"cfp-{SEASON}-first-round-{m['home_seed']}-{m['away_seed']}", "week": None, "home": m["home"],
               "away": m["away"], "neutral_site": False, "start_date": None, "completed": False, "home_score": None,
               "away_score": None, "label": f"CFP First Round (official) · No. {m['away_seed']} at No. {m['home_seed']}"}
        if m["home"] in ratings and m["away"] in ratings:
            margin = model_home_margin(ratings[m["home"]], ratings[m["away"]], neutral=False, home_field_advantage=edge)
            prob = win_probability_from_rating_gap(margin, scale)
            row["prediction"] = {"home_margin": round(margin, 2), "home_win_probability": round(prob, 4),
                                 "predicted_winner": m["home"] if margin >= 0 else m["away"]}
        games.append(row)
    return dict(doc, games=games)


ANNOUNCED = Path(f"data/postseason-announced-{SEASON}.json")
REGULAR = Path(f"data/cfbd-{SEASON}-games.json")


def _load(path):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return {}


def merge_announced(doc, announced, report, scheduled=()):
    """Add postseason games verified by two official calendars (postseason_feeds) that the site does not list yet,
    with the same model picks. A pairing already listed (CFBD, the official CFP first round) or already on the
    regular-season schedule (`scheduled`, e.g. Army-Navy) is left alone, so CFBD's row replaces ours once it lists it."""
    rows = [g for g in (announced or {}).get("games", []) if g.get("status") == "verified"]
    if not rows:
        return doc
    ratings = {r["team"]: r["rating"] for r in report.get("rankings", [])}
    meta = report.get("model_metadata", {})
    edge, scale = meta.get("home_field_advantage", 3.0), meta.get("prediction_scale", 18.0)
    games = list(doc.get("games", []))
    listed = {frozenset((g["home"], g["away"])) for g in games} | {frozenset(p) for p in scheduled}
    for g in rows:
        if frozenset((g["home"], g["away"])) in listed:
            continue
        label = " · ".join(x for x in (g.get("label"), g.get("venue")) if x)
        row = {"game_id": f"calendar-{SEASON}-{g['away']}-{g['home']}-{g['start_date'][:10]}".replace(" ", "-"),
               "week": None, "home": g["home"], "away": g["away"], "neutral_site": g["neutral_site"],
               "start_date": g["start_date"], "completed": False, "home_score": None, "away_score": None,
               "label": (label + " (official school calendars)").strip()}
        if g["home"] in ratings and g["away"] in ratings:
            margin = model_home_margin(ratings[g["home"]], ratings[g["away"]], neutral=g["neutral_site"],
                                       home_field_advantage=edge)
            prob = win_probability_from_rating_gap(margin, scale)
            row["prediction"] = {"home_margin": round(margin, 2), "home_win_probability": round(prob, 4),
                                 "predicted_winner": g["home"] if margin >= 0 else g["away"]}
        games.append(row)
    games.sort(key=lambda g: (g.get("start_date") or "9999", str(g["game_id"])))
    return dict(doc, games=games)


FAST = Path("web/public/fast-results.json")
CFP_ROUND = re.compile(r"\b(CFP|College Football Playoff) (First Round|Quarterfinal|Semifinal|National Championship)\b", re.I)


def _pairing(g):
    """A game's identity across identifiers: the two teams and the kickoff day (UTC)."""
    day = str(g.get("start_date") or "")[:10]
    return frozenset((g.get("home"), g.get("away"))), day


def keep_pregame(doc, previous):
    """A completed game keeps the forecast published before it was played. `public` computes forecasts only for games
    not yet completed, so without this a final would erase its own archived pregame prediction (issue #230).

    The forecast follows the game across identifiers: a game first published from an official calendar
    ("calendar-2026-Utah-Miami-(FL)-2026-12-31") and later under its provider ID keeps the calendar row's forecast.
    Invariants (independent review, 2027-01-01):
      * identity must be unique across every plausible row, with or without a forecast, in the earlier and the current
        file: the same two teams within one day of the same kickoff. Any ambiguity abstains;
      * the forecast belongs to a team, not to a position: when the rows list the teams in the opposite home/away order,
        the home-relative fields are transformed (margin negated, probability complemented) and the predicted winner is
        unchanged. The earlier row's own forecast is never modified, and the carried forecast names its origin;
      * a move of more than one day is never carried automatically (no evidence that it is the same game)."""
    earlier = list((previous or {}).get("games", []))
    current = list(doc.get("games", []))
    before = {str(g["game_id"]): g for g in earlier}

    def plausible(rows, g):
        teams, day = _pairing(g)
        if not day:
            return []
        near = {day, *(str(d) for d in _adjacent_days(day))}
        return [p for p in rows if str(p["game_id"]) != str(g["game_id"]) and _pairing(p)[0] == teams and _pairing(p)[1] in near]

    def carried(g):
        same = before.get(str(g["game_id"]))
        if same is not None:
            if not same.get("prediction"):
                return None
            if (same.get("home"), same.get("away")) == (g.get("away"), g.get("home")) and g.get("home") and g.get("home") != g.get("away"):
                return _oriented(same, g)   # the same identifier listed in the opposite order
            return {"prediction": same["prediction"]}
        matches = plausible(earlier, g)
        if len(matches) != 1 or plausible(current, g) or not matches[0].get("prediction"):
            return None                     # no, several, or a competing current row: identity is not unique
        source = matches[0]
        if [x for x in plausible(current, source) if str(x["game_id"]) != str(g["game_id"])]:
            return None                     # the earlier row could belong to another current row
        return _oriented(source, g)

    games = []
    for g in current:
        if g.get("completed") and not g.get("prediction"):
            forecast = carried(g)
            if forecast:
                g = dict(g, **forecast)
        games.append(g)
    return dict(doc, games=games)


def _oriented(source, g):
    """The source row's forecast for game g, in g's home/away orientation, with its origin."""
    p = source["prediction"]
    if (source.get("home"), source.get("away")) == (g.get("home"), g.get("away")):
        prediction, reversed_ = dict(p), False
    elif (source.get("home"), source.get("away")) == (g.get("away"), g.get("home")):
        prediction = dict(p, home_margin=round(-p["home_margin"], 2), home_win_probability=round(1 - p["home_win_probability"], 4))
        reversed_ = True
    else:
        return None
    return {"prediction": prediction, "prediction_carried_from": {"game_id": source["game_id"], "orientation_reversed": reversed_}}


def _adjacent_days(day):
    from datetime import date, timedelta
    d = date.fromisoformat(day)
    return (d - timedelta(days=1)).isoformat(), (d + timedelta(days=1)).isoformat()


def apply_rapid(doc, fast):
    """Publish verified rapid finals (official school and conference calendars; web/public/fast-results.json) on the
    postseason games they belong to. Matching is by game ID with identical home and away teams, so a result can never
    create a game or attach to another one. A game the retained CFBD calendar already shows as final keeps that score
    (CFBD reconciles; a conflicting secondary result was already refused by the rapid publisher). Disputed results are
    not shown as finals. The pregame forecast stays on the game."""
    events = {str(e["game_id"]): e for e in (fast or {}).get("events", []) if isinstance(e, dict)}
    games = []
    for g in doc.get("games", []):
        e = events.get(str(g["game_id"]))
        # A result this step applied earlier ("result" present) follows its event: a provisional final that was
        # later verified must not stay provisional (2026-12-31: 23 verified bowl finals still read "Provisional
        # Final"). A final from the retained CFBD calendar (completed, no rapid result) is never replaced.
        if (e and (not g.get("completed") or "result" in g) and e.get("home") == g["home"] and e.get("away") == g["away"]
                and e.get("status") in ("provisional", "confirmed", "corrected")
                and isinstance(e.get("home_score"), int) and isinstance(e.get("away_score"), int)):
            g = dict(g, completed=True, home_score=e["home_score"], away_score=e["away_score"],
                     result={"status": e["status"], "label": (e.get("display") or {}).get("label"),
                             "source": e.get("source"), "observed_at": e.get("observed_at"),
                             "verified": bool(e.get("model_ingestion_allowed")),
                             "score_confirmation": e.get("score_confirmation"), "verified_by": e.get("verified_by"),
                             "statistics_pending": e.get("statistics_pending")})
        games.append(g)
    return dict(doc, games=games, cfp_advancement=cfp_advancement(games, _load(REPORT)))


def cfp_advancement(games, report):
    """Chances to reach each later round for the official 12-team field, conditioned on the verified CFP results.

    The incumbent bracket formula of the season simulation (cfp.simulate_cfp), computed exactly instead of sampled:
    rating gap plus the home edge at the higher seed's field in the first round under the 2026 rules, neutral later
    rounds, logistic scale; seeds 4/3/2/1 meet the 5-12/6-11/7-10/8-9 winners, and quarterfinal winners 1 and 4 and 2
    and 3 meet in the semifinals. A known result replaces its chance with certainty; nothing else changes. None until
    the official field is published."""
    official = (report or {}).get("official_cfp_selections") or {}
    seeds = {s["seed"]: s["team"] for s in official.get("seeds", [])}
    ratings = {r["team"]: r["rating"] for r in (report or {}).get("rankings", [])}
    if sorted(seeds) != list(range(1, 13)) or any(t not in ratings for t in seeds.values()):
        return None
    meta = report.get("model_metadata", {})
    edge, scale = meta.get("home_field_advantage", 3.0), meta.get("prediction_scale", 18.0)
    played = {}
    for g in games:
        if g.get("completed") and CFP_ROUND.search(g.get("label") or "") and g.get("home_score") is not None \
                and g.get("away_score") is not None and g["home_score"] != g["away_score"]:
            played[frozenset((g["home"], g["away"]))] = g["home"] if g["home_score"] > g["away_score"] else g["away"]
    p = lambda a, b, e=0.0: win_probability_from_rating_gap(ratings[a] - ratings[b] + e, scale)

    def meet(x, y, e=0.0):
        """Winner distribution of a game between the winners of two slots (team -> probability)."""
        out = {}
        for a, pa in x.items():
            for b, pb in y.items():
                known = played.get(frozenset((a, b)))
                win = 1.0 if known == a else 0.0 if known == b else p(a, b, e)
                out[a] = out.get(a, 0.0) + pa * pb * win
                out[b] = out.get(b, 0.0) + pa * pb * (1 - win)
        return out
    first = [meet({seeds[h]: 1.0}, {seeds[l]: 1.0}, edge) for h, l in ((5, 12), (6, 11), (7, 10), (8, 9))]
    quarter = [meet({seeds[b]: 1.0}, w) for b, w in zip((4, 3, 2, 1), first)]
    semis = [meet(quarter[0], quarter[3]), meet(quarter[1], quarter[2])]
    title = meet(*semis)
    reach = lambda slots, team: sum(s.get(team, 0.0) for s in slots)
    teams = {}
    for seed, team in sorted(seeds.items()):
        q = 1.0 if seed <= 4 else reach(first, team)
        row = {"seed": seed, "quarterfinal": q, "semifinal": reach(quarter, team), "final": reach(semis, team),
               "national_title": title.get(team, 0.0)}
        row = {k: (round(v, 4) if isinstance(v, float) else v) for k, v in row.items()}
        lost = any(team in pair and winner != team for pair, winner in played.items())
        teams[team] = dict(row, status="eliminated" if lost else "alive")
    return {"results_applied": len(played), "teams": teams,
            "basis": ("Exact chances from the incumbent bracket formula with the official field; verified CFP results are "
                      "fixed. Ratings do not change after results (postseason results are not fed into the ratings).")}


def _scheduled():
    return [(g["home"], g["away"]) for g in _load(REGULAR).get("games", [])]


def write_public_with_official(selections, now=None):
    report = _load(REPORT)
    doc = _load(PUBLIC) or {"season": SEASON, "retrieved_at": (now or datetime.now(timezone.utc)).isoformat(), "games": []}
    doc = dict(doc, games=[g for g in doc.get("games", []) if not str(g.get("game_id")).startswith("calendar-")])
    doc = merge_official(doc, selections, report)
    doc = apply_rapid(merge_announced(doc, _load(ANNOUNCED), report, _scheduled()), _load(FAST))
    PUBLIC.write_text(json.dumps(doc, separators=(",", ":")) + "\n")


def publish_rapid():
    """Apply the latest verified rapid finals to the published postseason file. No CFBD call (works at zero quota)."""
    previous = _load(PUBLIC)
    if not previous.get("games"):
        return False
    doc = apply_rapid(previous, _load(FAST))
    text = json.dumps(doc, separators=(",", ":")) + "\n"
    if PUBLIC.read_text() == text:
        return False
    PUBLIC.write_text(text)
    return True


def main(argv=None):
    import sys
    if "--apply-rapid" in (sys.argv[1:] if argv is None else argv):
        print("postseason: rapid finals applied" if publish_rapid() else "postseason: no change from rapid finals")
        return
    now = datetime.now(timezone.utc)
    existing = json.loads(DATA.read_text()) if DATA.exists() else {}
    if not should_fetch(now, existing):
        print("postseason not scheduled yet; skipped (no CFBD call)")
        return
    try:
        raw = fetch(SEASON, os.environ.get("CFBD_API_KEY", ""))
    except Exception as error:                       # keep the last good files; football results are unaffected
        print(f"::warning::postseason refresh failed, keeping last good data: {str(error)[:200]}")
        return
    snap = snapshot(raw, SEASON, now.isoformat())
    if existing.get("games") and not snap["games"]:
        print("::warning::CFBD returned no postseason games after games were known; keeping last good data")
        return
    DATA.write_text(json.dumps(snap, indent=1) + "\n")
    from .cfp_selections import official
    report = json.loads(REPORT.read_text())
    doc = keep_pregame(merge_official(public(snap, report), official(), report), _load(PUBLIC))
    doc = apply_rapid(merge_announced(doc, _load(ANNOUNCED), report, _scheduled()), _load(FAST))
    PUBLIC.write_text(json.dumps(doc, separators=(",", ":")) + "\n")
    print(f"postseason: {len(snap['games'])} games, {sum(g['completed'] for g in snap['games'])} final")


if __name__ == "__main__":
    main()
