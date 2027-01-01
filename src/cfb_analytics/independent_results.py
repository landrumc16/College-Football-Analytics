"""Independent final-score authority: the result lifecycle without CFBD as a mandatory dependency (owner, 2026-12-30).

1. Monitor: the event watcher reads the authorized free school, conference and NCAA calendars (official_feeds.py).
2. Verify: ``ai_research.verify`` matches the game identity (retained schedule ID, home and away, kickoff) and the score
   across publishers; corroboration re-reads a single-publisher final until a second independent publisher agrees.
3. Publish: two independent official publishers stating the same final, with no conflict, make the final
   authoritative (``rapid_results.transition``: status ``confirmed``, ``verified_by: two_official_sources``).
4. Update: team records move at once; regular-season ratings and forecasts are recalculated from the verified finals
   applied to the retained snapshot (``official_results.py``) by a refresh that makes no CFBD request (``due`` below
   decides when one is needed).
5. Statistics: CFBD's comprehensive statistics are retrieved with the daily baseline refresh, not per game.
6. Reconcile: CFBD's score is compared with the independent one; agreement is recorded (``cfbd_agreed``), a
   difference is shown as ``corrected`` with both scores kept, and both records are archived permanently.

Score verification and statistical completeness are separate: an independently verified final carries
``statistics_pending: true`` until CFBD supplies the statistics. Pregame forecasts are never changed by a result.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .rapid_results import INDEPENDENT


def stage(event: dict) -> str:
    """Where one published final is in the lifecycle."""
    status = event.get("status")
    reconciliation = (event.get("reconciliation") or {}).get("status")
    if reconciliation == "cfbd_disagrees_under_review":
        return "cfbd_disagreement_under_review"
    if status == "disputed":
        return "disputed"
    if status == "provisional":
        return "awaiting_second_official_source"
    if reconciliation == "awaiting_cfbd_statistics":
        return "independently_verified_awaiting_cfbd_statistics"
    if reconciliation == "official_sources_agree_with_cfbd":
        return "review_closed_official_sources_agree_with_cfbd"
    if reconciliation == "cfbd_revised_to_independent":
        return "review_closed_cfbd_revised_to_independent"
    if reconciliation == "cfbd_corrected" or status == "corrected":
        return "cfbd_corrected"
    if reconciliation == "cfbd_agreed":
        return "independently_verified_cfbd_agreed"
    return "cfbd_verified"


def summary(results: dict) -> dict:
    counts: dict[str, int] = {}
    for event in results.get("events", []):
        key = stage(event)
        counts[key] = counts.get(key, 0) + 1
    return dict(sorted(counts.items()))


REVIEW_STAGES = ("cfbd_disagrees_under_review", "cfbd_revised_to_independent", "official_sources_agree_with_cfbd")


def recalculation_due(batch: dict, results: dict, snapshot: dict, report: dict | None = None) -> list:
    """Regular-season games in this batch whose arrival should recalculate the ratings without CFBD:
    - a new independently verified final CFBD does not have yet;
    - a game whose CFBD disagreement opened or closed (the ratings read the verified or the agreed score);
    - a game the published ratings left out as missing (``data_freshness.missing_games``) that now has a verified final.
    """
    batch_ids = {str((o.get("observation") or o).get("game_id")) for o in batch.get("observations", [])}
    regular = {str(g["game_id"]) for g in snapshot.get("games", [])}
    pending = {str(g["game_id"]) for g in snapshot.get("games", []) if not g.get("completed")}
    missing = {str(g.get("game_id")) for g in ((report or {}).get("data_freshness") or {}).get("missing_games", [])}
    due = set()
    for e in results.get("events", []):
        gid = str(e.get("game_id"))
        if gid not in batch_ids or gid not in regular:
            continue
        review = (e.get("reconciliation") or {}).get("status") in REVIEW_STAGES
        new = gid in pending and e.get("verified_by") == INDEPENDENT and e.get("status") == "confirmed"
        arrived = gid in missing and e.get("status") in ("provisional", "confirmed", "corrected")
        if new or review or arrived:
            due.add(gid)
    return sorted(due)


def _t(value):
    from datetime import datetime
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None


# Independent verification went live with PR #296 (deploy completed 2026-12-30 20:40 UTC); games first reported before
# then were verified on activation, which measures the backlog, not verification speed.
VERIFICATION_ACTIVATED = _t("2026-12-30T20:40:00+00:00")


def metrics(state: dict, report: dict | None = None, integrity: dict | None = None, latency: dict | None = None) -> dict:
    """Operational measurements from production records, each labelled ``measured`` or ``not_yet_observed``.

    state: operations/rapid-state.json (append-only history of every published observation);
    report: the published season report; integrity: research/retrospective/data-integrity.json;
    latency: latency_ledger.window_report() (final whistle and release to publication)."""
    import statistics
    history = state.get("history", [])
    by_game: dict[str, list] = {}
    for item in history:
        by_game.setdefault(str(item["observation"].get("game_id")), []).append(item)
    games = len(by_game)
    first_official = [g for g, items in by_game.items() if not items[0]["authoritative"]]
    # Current state, not history: the independence review can verify from stored evidence (no new observation) or
    # withdraw a verification an observation once carried (source_independence.py).
    two_source = [str(e.get("game_id")) for e in state.get("events", []) if e.get("verified_by") == INDEPENDENT]
    # Agreement: games with an official observation and a later CFBD observation of the same game.
    compared = agreed = 0
    for items in by_game.values():
        official = [i for i in items if not i["authoritative"]]
        cfbd = [i for i in items if i["authoritative"]]
        if official and cfbd:
            compared += 1
            score = lambda i: (i["observation"]["home_score"], i["observation"]["away_score"])
            agreed += score(official[0]) == score(cfbd[0])
    # Independent verification ahead of CFBD: minutes from independent verification to CFBD's first observation.
    lead = []
    for items in by_game.values():
        verified = next((i for i in items if (i.get("result") or {}).get("verified_by") == INDEPENDENT
                         and not i["authoritative"]), None)
        cfbd = next((i for i in items if i["authoritative"]), None)
        if verified and cfbd and _t(verified["observation"]["observed_at"]) and _t(cfbd["observation"]["observed_at"]):
            lead.append((_t(cfbd["observation"]["observed_at"]) - _t(verified["observation"]["observed_at"])).total_seconds() / 60)
    # First official report to independent verification (live re-reads only; stored-evidence verifications excluded).
    second = []
    withdrawn = {str(r["game_id"]) for r in state.get("independence_reviews", []) if r["decision"] == "withdrawn"}
    for gid, items in by_game.items():
        if gid in withdrawn:
            continue
        first = next((i for i in items if not i["authoritative"]), None)
        verified = next((i for i in items if not i["authoritative"] and (i.get("result") or {}).get("verified_by") == INDEPENDENT), None)
        if (first and verified and _t(first["observation"]["observed_at"]) and _t(verified["observation"]["observed_at"])
                and _t(first["observation"]["observed_at"]) >= VERIFICATION_ACTIVATED):
            second.append((_t(verified["observation"]["observed_at"]) - _t(first["observation"]["observed_at"])).total_seconds() / 60)
    reviews = state.get("independence_reviews", [])
    fresh = (report or {}).get("data_freshness") or {}
    regular_independent = [e for e in state.get("events", []) if e.get("verified_by") == INDEPENDENT
                           and e.get("game_id") in {g.get("game_id") for g in (report or {}).get("schedule", [])}]
    out = {
        "discovery": {"status": "measured", "games_published": games,
                      "first_reported_by_official_sources": len(first_official),
                      "share_first_reported_independently": round(len(first_official) / games, 4) if games else None,
                      "independently_verified_two_official_sources": len(two_source)},
        "source_agreement": {"status": "measured" if compared else "not_yet_observed",
                             "games_with_official_and_cfbd_reports": compared, "same_final_score": agreed,
                             "disagreement_rate": round(1 - agreed / compared, 4) if compared else None},
        "independent_lead_over_cfbd_minutes": {"status": "measured" if lead else "not_yet_observed", "games": len(lead),
                                                "median": round(statistics.median(lead), 1) if lead else None},
        "verified_result_to_analytical_update": {
            "status": "measured" if regular_independent and fresh.get("ratings_inputs_verified_at") else "not_yet_observed",
            "regular_season_independent_finals": len(regular_independent),
            "note": "Measured once a regular-season final is verified independently (the 2026 regular season ended before activation)."},
        "independence": {"status": "measured", "rule": "two original entries (each school's own; a conference copy is its member's)",
                         "verified_now": sum(e.get("verified_by") == INDEPENDENT for e in state.get("events", [])),
                         # Distinct games: a watcher still running pre-rule code can re-verify a single-entry final,
                         # which the review withdraws again in the same publication (logged each time).
                         "verified_from_stored_evidence": len({r["game_id"] for r in reviews if r["decision"] == "verified_from_stored_evidence"}),
                         "withdrawn_single_entry": len({r["game_id"] for r in reviews if r["decision"] == "withdrawn"}),
                         "review_decisions_logged": len(reviews)},
        "first_report_to_independent_verification_minutes": {
            "status": "measured" if second else "not_yet_observed", "games": len(second),
            "median": round(statistics.median(second), 1) if second else None,
            "within_10_minutes": sum(m <= 10 for m in second)},
        "lifecycle": summary({"events": state.get("events", [])}),
    }
    if latency is not None:
        out["final_to_publication"] = {"status": "measured", **{k: latency.get(k) for k in
                                       ("window_days", "denominator", "counts", "within_share", "target_seconds", "outages", "objective_status")}}
    if integrity is not None:
        out["historical_completeness"] = {"status": "measured", "prediction_effect": integrity.get("prediction_effect"),
                                          **{k: v["findings"] for k, v in integrity.get("summary", {}).items()}}
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    due = sub.add_parser("due", help="exit 0 when a CFBD-free recalculation is due for this batch")
    due.add_argument("--inbox", type=Path, required=True)
    due.add_argument("--results", type=Path, required=True)
    due.add_argument("--snapshot", type=Path, required=True)
    due.add_argument("--report", type=Path, help="the published season report (its missing games)")
    status = sub.add_parser("status", help="lifecycle stage counts of the published finals")
    status.add_argument("--results", type=Path, default=Path("web/public/fast-results.json"))
    measure = sub.add_parser("metrics", help="operational measurements from production records")
    measure.add_argument("--state", type=Path, default=Path("operations/rapid-state.json"))
    measure.add_argument("--report", type=Path, default=Path("data/season-2026-report.json"))
    measure.add_argument("--integrity", type=Path, default=Path("research/retrospective/data-integrity.json"))
    measure.add_argument("--latency-days", type=int, default=14)
    args = parser.parse_args(argv)
    if args.command == "metrics":
        read = lambda p: json.loads(p.read_text()) if p.exists() else None
        try:
            from .latency_ledger import window_report
            latency = window_report(args.latency_days)
        except Exception as error:  # the measurement must never fail for a missing input
            latency = {"error": str(error)[:200]}
        print(json.dumps(metrics(read(args.state) or {}, read(args.report), read(args.integrity), latency), indent=2))
        return 0
    results = json.loads(args.results.read_text()) if args.results.exists() else {}
    if args.command == "status":
        print(json.dumps(summary(results), indent=2))
        return 0
    report = json.loads(args.report.read_text()) if args.report and args.report.exists() else None
    games = recalculation_due(json.loads(args.inbox.read_text()), results, json.loads(args.snapshot.read_text()), report)
    print(json.dumps({"recalculation_due_for": games}))
    return 0 if games else 1


if __name__ == "__main__":
    sys.exit(main())
