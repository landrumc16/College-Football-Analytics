"""The results the ratings read, when sources disagree or a result is missing (owner decisions, 2026-12-30).

The rating model reads regular-season results only. This module decides which score it reads, without changing the
model, and says so in the snapshot's ``analytical_inputs`` receipt, which the report publishes in ``data_freshness``.

1. Conflicting final scores. CFBD does not decide the score when it disagrees with an independently verified official
   final (two independent official publishers, ``rapid_results.review``). While the disagreement is investigated, the
   ratings read the last undisputed independently verified score, and the game is listed as provisional. The review
   closes when the sources agree; the next refresh then reads the agreed score. An independent verification that is
   itself disputed (a later official report differs) is not used, and the game is listed as unresolved.
2. Missing results. One FBS game more than five hours past kickoff without a verified result no longer stops the
   ratings from updating (``official_results.apply(allow_missing=True)``). The game is left out, listed by name, and the
   outputs are marked provisional until it arrives; validated in
   ``research/retrospective/incremental-recalculation-2017-2025.json`` before activation.
Nothing here alters a pregame forecast already issued: the report archives forecasts before results change.
"""
from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path

INDEPENDENT = "two_official_sources"
UNDER_REVIEW = "cfbd_disagrees_under_review"
SETTLED_FOR_CFBD = "official_sources_agree_with_cfbd"
CONFIG = Path("operations/analytical-inputs.json")


def config(path: Path = CONFIG) -> dict:
    return json.loads(path.read_text()) if path.exists() else {}


def independent_score(event: dict) -> tuple[dict | None, str]:
    """The undisputed independently verified score of one published final, and why it is (not) usable."""
    if event.get("verified_by") != INDEPENDENT:
        return None, "not_independently_verified"
    reconciliation = (event.get("reconciliation") or {}).get("status")
    if reconciliation == SETTLED_FOR_CFBD:
        return None, "official_sources_agree_with_cfbd"
    record = event.get("independent_verification") or {k: event.get(k) for k in ("home_score", "away_score", "verified_at")}
    score = (record.get("home_score"), record.get("away_score"))
    if not all(isinstance(v, int) for v in score):
        return None, "incomplete"
    # Disputed independent verification: a later official report states a different score.
    if any(e.get("source") == "official" and (e.get("home_score"), e.get("away_score")) != score
           for e in event.get("competing_evidence") or []):
        return None, "independent_verification_disputed"
    if event.get("status") == "disputed" and reconciliation != UNDER_REVIEW:
        return None, "independent_verification_disputed"
    publishers = record.get("publishers") or (event.get("score_confirmation") or {}).get("publishers", [])
    return {"home_score": score[0], "away_score": score[1], "verified_at": record.get("verified_at"),
            "publishers": publishers}, "usable"


def apply_reviews(snapshot: dict, results: dict) -> dict:
    """The snapshot whose CFBD-completed games read the independently verified score where the two disagree."""
    out = copy.deepcopy(snapshot)
    events = {str(e.get("game_id")): e for e in results.get("events", [])}
    used, unresolved = [], []
    for game in out.get("games", []):
        event = events.get(str(game.get("game_id")))
        if not event or not game.get("completed") or (event.get("home"), event.get("away")) != (game.get("home"), game.get("away")):
            continue
        cfbd = (game.get("home_score"), game.get("away_score"))
        score, why = independent_score(event)
        if score is None:
            if why == "independent_verification_disputed":
                unresolved.append({"game_id": game["game_id"], "home": game["home"], "away": game["away"],
                                   "cfbd": list(cfbd), "reason": why})
            continue
        if (score["home_score"], score["away_score"]) == cfbd:
            continue
        game.update(home_score=score["home_score"], away_score=score["away_score"])
        used.append({"game_id": game["game_id"], "home": game["home"], "away": game["away"], "cfbd": list(cfbd),
                     "used": [score["home_score"], score["away_score"]], "verified_at": score["verified_at"],
                     "publishers": score["publishers"], "reason": "cfbd_disagrees_with_independent_verification"})
    receipt = dict(out.get("analytical_inputs") or {})
    receipt.update(disputed_scores=used, unresolved_conflicts=unresolved)
    receipt["provisional"] = bool(used or unresolved or receipt.get("missing_games"))
    out["analytical_inputs"] = receipt
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--snapshot", type=Path, required=True)
    parser.add_argument("--results", type=Path, default=Path("web/public/fast-results.json"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    snapshot = json.loads(args.snapshot.read_text())
    results = json.loads(args.results.read_text()) if args.results.exists() else {"events": []}
    enabled = config().get("disputed_scores", {}).get("enabled") is True
    out = apply_reviews(snapshot, results) if enabled else snapshot
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(out, indent=2) + "\n")
    receipt = out.get("analytical_inputs") or {}
    print(json.dumps({"enabled": enabled, "disputed_scores": len(receipt.get("disputed_scores", [])),
                      "unresolved_conflicts": len(receipt.get("unresolved_conflicts", [])),
                      "missing_games": len(receipt.get("missing_games", [])), "provisional": receipt.get("provisional", False)}))
    for item in receipt.get("disputed_scores", []):
        print(f"::notice::{item['away']} at {item['home']}: ratings read the independently verified score "
              f"{item['used'][1]}-{item['used'][0]}, not CFBD's {item['cfbd'][1]}-{item['cfbd'][0]}, while the disagreement is reviewed")
    # The build reads this input only when a review changed or qualified it; otherwise it keeps its usual input.
    if os.getenv("GITHUB_OUTPUT") and (receipt.get("disputed_scores") or receipt.get("unresolved_conflicts")):
        with open(os.environ["GITHUB_OUTPUT"], "a") as fh:
            fh.write(f"snapshot={args.output}\n")


if __name__ == "__main__":
    main()
