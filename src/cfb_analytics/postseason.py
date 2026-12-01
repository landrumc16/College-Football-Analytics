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


def _scheduled():
    return [(g["home"], g["away"]) for g in _load(REGULAR).get("games", [])]


def write_public_with_official(selections, now=None):
    report = _load(REPORT)
    doc = _load(PUBLIC) or {"season": SEASON, "retrieved_at": (now or datetime.now(timezone.utc)).isoformat(), "games": []}
    doc = dict(doc, games=[g for g in doc.get("games", []) if not str(g.get("game_id")).startswith("calendar-")])
    doc = merge_official(doc, selections, report)
    PUBLIC.write_text(json.dumps(merge_announced(doc, _load(ANNOUNCED), report, _scheduled()), separators=(",", ":")) + "\n")


def main():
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
    doc = merge_official(public(snap, report), official(), report)
    PUBLIC.write_text(json.dumps(merge_announced(doc, _load(ANNOUNCED), report, _scheduled()), separators=(",", ":")) + "\n")
    print(f"postseason: {len(snap['games'])} games, {sum(g['completed'] for g in snap['games'])} final")


if __name__ == "__main__":
    main()
