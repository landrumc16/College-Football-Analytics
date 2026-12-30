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


def recalculation_due(batch: dict, results: dict, snapshot: dict) -> list:
    """Regular-season games in this batch that became independently verified finals CFBD does not have yet."""
    batch_ids = {str((o.get("observation") or o).get("game_id")) for o in batch.get("observations", [])}
    pending = {str(g["game_id"]) for g in snapshot.get("games", []) if not g.get("completed")}
    return sorted(str(e["game_id"]) for e in results.get("events", [])
                  if str(e.get("game_id")) in batch_ids & pending and e.get("verified_by") == INDEPENDENT
                  and e.get("status") == "confirmed")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    due = sub.add_parser("due", help="exit 0 when a CFBD-free recalculation is due for this batch")
    due.add_argument("--inbox", type=Path, required=True)
    due.add_argument("--results", type=Path, required=True)
    due.add_argument("--snapshot", type=Path, required=True)
    status = sub.add_parser("status", help="lifecycle stage counts of the published finals")
    status.add_argument("--results", type=Path, default=Path("web/public/fast-results.json"))
    args = parser.parse_args(argv)
    results = json.loads(args.results.read_text()) if args.results.exists() else {}
    if args.command == "status":
        print(json.dumps(summary(results), indent=2))
        return 0
    games = recalculation_due(json.loads(args.inbox.read_text()), results, json.loads(args.snapshot.read_text()))
    print(json.dumps({"independently_verified_regular_season_finals": games}))
    return 0 if games else 1


if __name__ == "__main__":
    sys.exit(main())
