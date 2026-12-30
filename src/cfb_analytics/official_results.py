"""Verified official finals as the engine's results input when CFBD is unavailable (owner priority, 2026-12-23).

The rating model reads one input: regular-season results (teams, scores, site, kickoff). CFBD supplies them while its
quota allows. When the refresh has to keep the retained CFBD snapshot, this module applies the official finals the
watcher has already verified (``operations/rapid-inbox``: school and conference calendars, checked by
``ai_research.verify``) to that snapshot's pending games, so ratings and forecasts can be recalculated without CFBD.

Rules:
- Only a ``game_final`` that passed verification is used: tier ``two_source`` (two independent vetted publishers) or
  ``official`` (an official publisher with no vetted disagreement), with no recorded conflict, final status, matching
  teams and an observation after kickoff. Each applied game keeps its tier and publishers.
- A game with two verified finals that disagree is not applied (disputed).
- A result CFBD already has is never changed; an official disagreement with it is listed, not applied.
- ``ready`` (recalculate) only when ALL of these hold; otherwise ``reasons`` says why and the published report is kept:
  1. no FBS game whose kickoff was over five hours ago is still without a result;
  2. the schedule itself can be trusted: it was retrieved after the regular season's last FBS game (a final schedule,
     ``complete_regular_season``), or, in season, it is at most seven days old. Every listed game having a result
     says nothing about games added or moved since the schedule was retrieved;
  3. no unresolved discrepancy: no official final disagrees with a CFBD result, and no scheduled FBS game has
     verified finals that disagree with each other.
  With ``allow_missing`` (``operations/analytical-inputs.json``), rule 1 alone no longer blocks: the unreported games
  are left out, listed in ``missing_games``, and the status is ``provisional_missing_games``.
  ``verified_at`` is then the time these checks passed. It dates the ratings inputs (results) only: the comprehensive
  statistics remain as of the CFBD retrieval, and the report keeps that date separately.
The methodology is unchanged; CFBD's next snapshot replaces this input entirely.
"""
from __future__ import annotations

import argparse
import copy
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

TIERS = ("two_source", "official")
OVERDUE_AFTER = timedelta(hours=5)
SCHEDULE_MAX_AGE = timedelta(days=7)        # in season: an older schedule may miss added or moved games
# The CFBD spellings of four FBS schools (as in report.py).
ALIASES = {"Miami": "Miami (FL)", "App State": "Appalachian State", "Sam Houston": "Sam Houston State", "UL Monroe": "ULM"}


def _time(value):
    if not isinstance(value, str):
        return None
    try:
        t = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return t.astimezone(timezone.utc) if t.tzinfo else None


def eligible_finals(inbox_dir) -> tuple[dict, list]:
    """Verified official finals by game id, and the ids whose verified finals disagree."""
    finals, disputed = {}, set()
    for path in sorted(Path(inbox_dir).glob("*.json")):
        batch = json.loads(path.read_text())
        for item in batch.get("observations", []):
            ob = item.get("observation", item)
            if (ob.get("kind") != "game_final" or ob.get("status") != "final" or ob.get("confirmation_tier") not in TIERS
                    or ob.get("conflicts") or not isinstance(ob.get("home_score"), int) or not isinstance(ob.get("away_score"), int)):
                continue
            gid = ob["game_id"]
            prior = finals.get(gid)
            if prior and (prior["home_score"], prior["away_score"]) != (ob["home_score"], ob["away_score"]):
                disputed.add(gid)
            if not prior or (_time(ob.get("observed_at")) or datetime.min.replace(tzinfo=timezone.utc)) >= (_time(prior.get("observed_at")) or datetime.min.replace(tzinfo=timezone.utc)):
                finals[gid] = ob
    for gid in disputed:
        finals.pop(gid, None)
    return finals, sorted(disputed, key=str)


def apply(snapshot: dict, finals: dict, fbs: set, now: datetime | None = None, disputed=(), allow_missing=False) -> dict:
    """The snapshot with verified official finals on its pending games, and an ``official_results`` receipt."""
    now = now or datetime.now(timezone.utc)
    out = copy.deepcopy(snapshot)
    applied, disagreements, overdue = [], [], []
    is_fbs = lambda team: team in fbs or ALIASES.get(team) in fbs
    for game in out["games"]:
        ob = finals.get(game["game_id"])
        kickoff = _time(game.get("start_date"))
        if ob and (ob.get("home"), ob.get("away")) in ((game["home"], game["away"]), (ALIASES.get(game["home"], game["home"]), ALIASES.get(game["away"], game["away"]))):
            observed = _time(ob.get("observed_at"))
            if game.get("completed"):
                if (game.get("home_score"), game.get("away_score")) != (ob["home_score"], ob["away_score"]):
                    disagreements.append(game["game_id"])
            elif kickoff and observed and observed > kickoff:
                game.update(completed=True, home_score=ob["home_score"], away_score=ob["away_score"])
                applied.append({"game_id": game["game_id"], "home_score": ob["home_score"], "away_score": ob["away_score"],
                                "tier": ob["confirmation_tier"], "observed_at": ob.get("observed_at"),
                                "publishers": sorted({e.get("family") for e in ob.get("evidence", []) if e.get("family")})})
        if (not game.get("completed") and (is_fbs(game["home"]) or is_fbs(game["away"]))
                and kickoff and now - kickoff > OVERDUE_AFTER):
            overdue.append(game["game_id"])
    fbs_games = [g for g in out["games"] if is_fbs(g["home"]) or is_fbs(g["away"])]
    fbs_ids = {g["game_id"] for g in fbs_games}
    disputed_fbs = [gid for gid in disputed if gid in fbs_ids]
    retrieved = _time(snapshot.get("retrieved_at"))
    kickoffs = [k for k in (_time(g.get("start_date")) for g in fbs_games) if k]
    season_complete = bool(retrieved and kickoffs and retrieved > max(kickoffs) + OVERDUE_AFTER
                           and all(g.get("completed") for g in fbs_games))
    schedule_current = bool(retrieved and now - retrieved <= SCHEDULE_MAX_AGE)
    reasons = []
    if overdue:
        reasons.append(f"{len(overdue)} FBS game(s) past kickoff without a verified result")
    if not (season_complete or schedule_current):
        reasons.append("schedule not refreshed: retrieved more than 7 days ago during the season, so added or moved games could be missing")
    if disagreements:
        reasons.append(f"{len(disagreements)} official result(s) disagree with CFBD")
    if disputed_fbs:
        reasons.append(f"{len(disputed_fbs)} scheduled FBS game(s) with conflicting verified finals")
    ready = not reasons
    status = ("complete_regular_season" if season_complete else "current") if ready else "incomplete"
    missing = []
    if not ready and allow_missing and overdue and reasons == [f"{len(overdue)} FBS game(s) past kickoff without a verified result"]:
        # Owner decision (2026-12-30), validated in research/retrospective/incremental-recalculation-2017-2025.json:
        # the only blocker is unreported games, so recalculate without them, name them, and mark the outputs
        # provisional. Each arrives later as a verified final and the next refresh includes it.
        by_id = {g["game_id"]: g for g in out["games"]}
        missing = [{"game_id": gid, "home": by_id[gid]["home"], "away": by_id[gid]["away"],
                    "start_date": by_id[gid].get("start_date")} for gid in overdue]
        ready, status, reasons = True, "provisional_missing_games", []
    out["official_results"] = {
        "cfbd_retrieved_at": snapshot.get("retrieved_at"), "applied": applied, "disputed": list(disputed),
        "cfbd_disagreements": disagreements, "overdue_fbs_games": overdue, "schedule_current": schedule_current,
        "season_complete": season_complete, "status": status, "reasons": reasons, "ready": ready,
        "verified_at": now.isoformat() if ready else None, "missing_games": missing}
    if missing:
        out["analytical_inputs"] = {**out.get("analytical_inputs", {}), "missing_games": missing, "provisional": True}
    if applied:
        out["summary"] = {**out.get("summary", {}), "completed": sum(1 for g in out["games"] if g["completed"]),
                          "pending": sum(1 for g in out["games"] if not g["completed"])}
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--snapshot", type=Path, required=True)
    parser.add_argument("--inbox", type=Path, default=Path("operations/rapid-inbox"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    from .parity import load_baseline
    roster, _ = load_baseline()
    finals, disputed = eligible_finals(args.inbox)
    from .analytical_inputs import config
    allow = config().get("incremental_recalculation", {}).get("enabled") is True
    result = apply(json.loads(args.snapshot.read_text()), finals, {t["name"] for t in roster}, disputed=disputed,
                   allow_missing=allow)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    receipt = {k: (len(v) if isinstance(v, list) else v) for k, v in result["official_results"].items()}
    print(json.dumps(receipt))
    for reason in result["official_results"]["reasons"]:
        print(f"::warning::Ratings not recalculated from official finals: {reason}")
    if os.getenv("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as out:
            out.write(f"ready={'true' if result['official_results']['ready'] else 'false'}\nsnapshot={args.output}\n")


if __name__ == "__main__":
    main()
