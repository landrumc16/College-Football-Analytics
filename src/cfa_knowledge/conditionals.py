"""Conditional playoff listings are resolved by the librarian as soon as the game they depend on has a verified result.

A school calendar can list a playoff game before its participant is known ("Texas Tech must win the CFP First Round
game"). Once that first-round game has a verified, decided result:

- the condition held: the listing gets a new version with the condition removed (participation "confirmed");
- the condition failed: the listing is withdrawn (its versions and history stay in the catalog), and the actual
  pairing is filed as a derived game: the same slot, date and venue, with the first-round winner in the loser's place.
  The pairing follows from the official bracket rule the listing was classified by; nothing else is inferred.

A derived pairing is withdrawn when an observed listing of the same two teams on the same day exists, so the observed
record is the only one. Every run is idempotent.
"""
from __future__ import annotations

import json

from .filing import FilingService
from .identity import cfa_id

DERIVED_NOTE = ("pairing derived from the verified first-round result and the official bracket; date and venue are those "
                "of the listed slot")


def _decided(p):
    return (p.get("completed") and isinstance(p.get("home_score"), int) and isinstance(p.get("away_score"), int)
            and p["home_score"] != p["away_score"])


def _winner(p):
    return ("home" if p["home_score"] > p["away_score"] else "away")


def _day(p):
    return (p.get("start_date") or "")[:10]


def _filing_fields(catalog, rec):
    """Sources, provenance and links of a record's current version (current() describes payload and facets only)."""
    with catalog.connect() as c:
        v = c.execute("SELECT sources, provenance FROM versions WHERE record_id=? AND version=?",
                      (rec["record_id"], rec["version"])).fetchone()
        links = [{"predicate": e[0], "target": e[1], "version": e[2], "dependency": bool(e[3])} for e in c.execute(
            "SELECT predicate, target, target_version, dependency FROM edges WHERE record_id=? AND version=?",
            (rec["record_id"], rec["version"]))]
    return {**rec, "source_ids": json.loads(v[0]), "provenance": v[1], "links": links}


def resolve(catalog, season=2026):
    """One resolution pass. Returns what it did; changes nothing for an undecided game."""
    filing, comp = FilingService(catalog), f"cfp-{season}"
    games = [g for g in catalog.current(["game"]) if g["payload"].get("competition") == comp]
    first = [g for g in games if g["payload"].get("round") == "first_round" and _decided(g["payload"])]
    report = {"confirmed": [], "withdrawn": [], "derived": [], "derived_superseded": [], "rejected": []}

    def file(env):
        out = filing.file(env)
        if out["outcome"] == "review_required":
            report["rejected"].append({"record_id": env["record_id"], "error": out["receipt"]["error"]})
            return None
        return out["result"]

    for listing in games:
        p = listing["payload"]
        if p.get("participation") != "conditional" or p.get("completed"):
            continue
        listing = _filing_fields(catalog, listing)
        sides = {"home": p["home_id"], "away": p["away_id"]}
        game = next((f for f in first if set(sides.values()) & {f["payload"]["home_id"], f["payload"]["away_id"]}), None)
        if not game:
            continue
        game, fp = _filing_fields(catalog, game), game["payload"]
        win_side = _winner(fp)
        winner = {"id": fp[f"{win_side}_id"], "name": fp[win_side], "seed": fp.get(f"{win_side}_seed")}
        conditional_side = next(s for s, i in sides.items() if i in (fp["home_id"], fp["away_id"]))
        result = f"{fp['away']} {fp['away_score']}, {fp['home']} {fp['home_score']}"
        link = {"predicate": "derived_from", "target": game["record_id"], "version": game["version"], "dependency": False}
        if sides[conditional_side] == winner["id"]:
            new = {**p, "participation": "confirmed", "condition": None, "resolution": f"condition met: {result}"}
            if file({"record_id": listing["record_id"], "kind": "game", "title": listing["title"], "payload": new,
                     "source_ids": listing["source_ids"], "facets": listing["facets"],
                     "links": [l for l in listing["links"] if l["target"] != game["record_id"]] + [link],
                     "verification": listing["verification"], "provenance": listing["provenance"],
                     "observed_at": listing.get("observed_at"), "event_at": listing.get("event_at"),
                     "expected_version": listing["version"]}):
                report["confirmed"].append(listing["record_id"])
            continue
        # The condition failed: retire the listing, keep its history, and file the pairing the bracket now fixes.
        loser_name = p[conditional_side]
        catalog.withdraw(listing["record_id"], f"condition failed: {loser_name} lost the CFP First Round game ({result})")
        report["withdrawn"].append(listing["record_id"])
        other = "away" if conditional_side == "home" else "home"
        rid = cfa_id("game", f"cfp-bracket/{season}/{p.get('round') or 'playoff'}/{p[other]}/{_day(p)}")
        with catalog.connect() as c:
            known = c.execute("SELECT 1 FROM records WHERE id=?", (rid,)).fetchone()
        observed = any(g["record_id"] != listing["record_id"] and {g["payload"]["home_id"], g["payload"]["away_id"]}
                       == {winner["id"], p[f"{other}_id"]} and _day(g["payload"]) == _day(p) for g in catalog.current(["game"]))
        if known or observed:  # filed before (current or retired), or an official listing already names the pairing
            continue
        payload = {**p, f"{conditional_side}_id": winner["id"], conditional_side: winner["name"],
                   f"{conditional_side}_seed": winner["seed"], "participation": "determined", "condition": None,
                   "resolution": f"{winner['name']} advanced: {result}", "derivation": DERIVED_NOTE}
        title = (f"{payload['away']} vs. {payload['home']}" + (f" ({p['label']})" if p.get("label") else ""))
        facets = {**listing["facets"], "school": [payload["home_id"], payload["away_id"]], "game": [rid]}
        if file({"record_id": rid, "kind": "game", "title": title, "payload": payload,
                 "source_ids": sorted(set(listing["source_ids"]) | set(game["source_ids"])), "facets": facets,
                 "links": [link, {"predicate": "supersedes", "target": listing["record_id"], "version": listing["version"],
                                  "dependency": False}],
                 "verification": "verified", "provenance": "derived", "observed_at": game.get("observed_at"),
                 "event_at": p.get("start_date"), "expected_version": 0}):
            report["derived"].append(rid)

    # An observed listing of a derived pairing supersedes it, so each game appears once.
    current = catalog.current(["game"])
    derived = [_filing_fields(catalog, g) for g in current if g["payload"].get("competition") == comp
               and g["payload"].get("participation") == "determined"]
    for d in (g for g in derived if g["provenance"] == "derived"):
        dp = d["payload"]
        if any(o["record_id"] != d["record_id"] and o["payload"].get("participation") != "determined"
               and {o["payload"]["home_id"], o["payload"]["away_id"]} == {dp["home_id"], dp["away_id"]}
               and _day(o["payload"]) == _day(dp) for o in current):
            catalog.withdraw(d["record_id"], "superseded by an observed listing of the same game")
            report["derived_superseded"].append(d["record_id"])
    return report
