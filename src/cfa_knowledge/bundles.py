"""Shared retrieval for the five application destinations, and the one shared next-game selector.

Pages never pick games, seeds or rankings themselves. They ask for a bundle, and every bundle uses the
same selector and the same canonical records, so Home, Teams and Playoffs cannot disagree.
"""
from __future__ import annotations

from .catalog import timestamp

PAGE_CONTRACTS = {
    "Home": {"game", "ranking_release", "selection", "coach_appointment", "appointment", "forecast"},
    "Rankings": {"ranking_release", "selection", "championship", "statistics", "season_stat"},
    "Teams": {"identity", "organization", "game", "statistics", "season_stat", "player_roster", "transfer",
              "coach_appointment", "appointment", "forecast", "professional_outcome", "membership"},
    "Playoffs": {"competition", "ranking_release", "selection", "game", "forecast", "postseason_slot", "format_version"},
    "Research": {"study", "finding", "null_result", "contradiction", "historical_record", "scheme", "media_reference",
                 "evidence", "methodology", "protocol", "question"},
}
INACTIVE_STATUSES = {"canceled", "cancelled", "postponed", "suspended"}


def _kickoff(payload):
    return payload.get("start_date") or payload.get("kickoff_at")


def schedule_key(record):
    """Ordering basis: an explicit authority-backed schedule_order, else known kickoff, else unknown (last).

    A generic observation/revision sequence is never a schedule ordinal, and unknown kickoff is never
    treated as midnight or as earlier than a known game.
    """
    payload = record["payload"]
    order = payload.get("schedule_order")
    kickoff = _kickoff(payload)
    if type(order) is int:
        return (0, order, record["record_id"])
    return (1 if kickoff else 2, timestamp(kickoff) if kickoff else "", record["record_id"])


def upcoming(games):
    return [g for g in games if g["payload"].get("completed") is False
            and g["payload"].get("status") not in INACTIVE_STATUSES and g["payload"].get("canceled") is not True]


def next_game(games, school=None):
    """The shared next-game policy (Application-Retrieval-Guide.md, Favorite and Matchup Selection).

    Returns {'game': record|None, 'label': 'Next Game'|'Next Known Game'|None, 'unscheduled': [...]}.
    In-progress games come first; then the earliest known kickoff; scheduled games with unknown kickoff are
    kept as separate candidates and turn the label into 'Next Known Game' when one could come first.
    """
    pool = [g for g in upcoming(games)
            if school is None or school in (g["payload"].get("home_id"), g["payload"].get("away_id"))]
    live = [g for g in pool if g["payload"].get("status") == "in_progress"]
    if live:
        return {"game": sorted(live, key=schedule_key)[0], "label": "Live Game", "unscheduled": []}
    ordered = sorted(pool, key=schedule_key)
    unscheduled = [g for g in ordered if schedule_key(g)[0] == 2]
    timed = [g for g in ordered if schedule_key(g)[0] < 2]
    if timed:
        return {"game": timed[0], "label": "Next Known Game" if unscheduled else "Next Game", "unscheduled": unscheduled}
    if unscheduled:
        # Order cannot be established among undated games; return the candidates, not a guess.
        return {"game": unscheduled[0] if len(unscheduled) == 1 else None,
                "label": "Next Game · Time TBA" if len(unscheduled) == 1 else None, "unscheduled": unscheduled}
    return {"game": None, "label": None, "unscheduled": []}


def proof_bundle(catalog, page, school=None, season=None, audience="internal"):
    """ChatGPT Work's cfa-page/1 bundle contract, unchanged in meaning."""
    if page not in PAGE_CONTRACTS:
        raise ValueError("unknown application destination")
    filters = {"information_type": sorted(PAGE_CONTRACTS[page])}
    if school and page == "Research":
        filters["school"] = [school]
    if season:
        filters["season"] = [str(season)]
    result = catalog.query(filters, audience=audience)
    if school and page in {"Home", "Teams", "Playoffs"}:
        result["records"] = [r for r in result["records"]
                             if r["kind"] in {"ranking_release", "selection", "championship", "competition"}
                             or school in r["facets"].get("school", [])]
        result["returned"] = len(result["records"])
    result["school_identity"] = catalog.resolve(school, audience=audience) if school else None
    result.update({"page": page, "retrieval_contract": "cfa-page/1", "school": school, "season": season,
                   "prediction_methodology_changed": False})
    games = [r for r in result["records"] if r["kind"] == "game"]
    selection = next_game(games)
    result["next_game"] = selection["game"]
    result["next_game_label"] = selection["label"]
    result["facts_ahead_of_analytics"] = any(r["stale_dependencies"] for r in result["records"] if r["cabinet"] in {"AN", "ST", "RS"})
    return result
