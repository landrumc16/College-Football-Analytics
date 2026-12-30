"""Generate a complete season report from a refreshed CFBD snapshot.

Until season-specific roster/prior ingestion is implemented, only the frozen
2026 baseline is supported. Refuse other seasons rather than silently
using incorrect priors.
"""
import argparse
import json
from pathlib import Path
from .parity import load_baseline
from .pipeline import run_snapshot
from .forecast_ledger import archive_pending, aware_utc
import os
import tempfile


from datetime import datetime, timezone


def parse_utc(value):
    """Return an aware UTC timestamp or None; never guess a missing timezone."""
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed.astimezone(timezone.utc) if parsed.tzinfo else None
    except ValueError:
        return None


def verified_pregame(publication_time, kickoff_time):
    published = parse_utc(publication_time)
    kickoff = parse_utc(kickoff_time)
    return published is not None and kickoff is not None and published < kickoff


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--season", type=int, required=True)
    parser.add_argument("--snapshot", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.season != 2026:
        parser.error("Only 2026 is supported until season-specific priors are available")
    snapshot = args.snapshot or Path("data") / f"cfbd-{args.season}-games.json"
    output = args.output or Path("data") / f"season-{args.season}-report.json"
    roster, _ = load_baseline()
    # Preserve published forecasts across refreshes. Never reconstruct an old
    # forecast using a rating calculated after the game was played.
    history_path = output.with_name(f"pregame-{args.season}-history.json")
    history = json.loads(history_path.read_text()) if history_path.exists() else {}
    previous = json.loads(output.read_text()) if output.exists() else {}
    snapshot_data = json.loads(snapshot.read_text())
    completed_games = {g["game_id"]: g for g in snapshot_data["games"] if g["completed"]}
    previous_retrieved = previous.get("retrieved_at")
    previous_generated = previous.get("generated_at")
    # Published predictions are the authoritative set of games forecast while pending.
    # The school schedule is FBS-filtered and can omit otherwise valid forecasts.
    # Never promote a report with missing or future-dated source provenance.
    retrieved = aware_utc(snapshot_data.get("retrieved_at"))
    # A retained CFBD snapshot completed with verified official finals (official_results.py) is current as of the
    # time every FBS game due a result was checked to have one; it is never written without that check passing.
    official = snapshot_data.get("official_results")
    if official is not None:
        if not official.get("ready"):
            raise RuntimeError("Official results input is incomplete: FBS games are still awaiting verified finals")
        retrieved = aware_utc(official.get("verified_at"))
    now = datetime.now(timezone.utc)
    if retrieved is None or retrieved > now or (now - retrieved).total_seconds() > 72 * 3600:
        raise RuntimeError("Snapshot retrieval timestamp missing, future-dated, or older than 72 hours")
    eligible_fbs = {team["name"] for team in roster}
    aliases = {"Miami": "Miami (FL)", "App State": "Appalachian State",
               "Sam Houston": "Sam Houston State", "UL Monroe": "ULM"}
    for prediction in previous.get("predictions", []):
        key = str(prediction["game_id"])
        if (prediction["game_id"] in completed_games and key not in history
                and prediction.get("home") in eligible_fbs
                and prediction.get("away") in eligible_fbs):
            game = completed_games[prediction["game_id"]]
            if not verified_pregame(previous_retrieved, game.get("start_date")):
                continue
            # A snapshot's retrieval time does not prove when its forecast
            # was computed. Only archive reports with an explicit generation
            # timestamp strictly preceding kickoff.
            if not verified_pregame(previous_generated, game.get("start_date")):
                continue
            if not verified_pregame(previous_retrieved, previous_generated):
                continue
            if (prediction["home"] != aliases.get(game["home"], game["home"]) or
                    prediction["away"] != aliases.get(game["away"], game["away"])):
                continue
            history[key] = {**prediction, "forecast_recorded_at": previous_generated,
                            "source_retrieved_at": previous_retrieved,
                            "source": "previously_published_forecast"}

    if len(roster) != 138:
        raise RuntimeError("Expected 138 frozen 2026 roster entries")
    roster_path = output.with_suffix(".roster.tmp.json")
    try:
        roster_path.parent.mkdir(parents=True, exist_ok=True)
        roster_path.write_text(json.dumps(roster), encoding="utf-8")
        staging_path = output.with_suffix(".staging.json")
        result = run_snapshot(snapshot, roster_path, staging_path)
        from .pipeline import build_performance_against_expectations, build_prediction_accuracy
        result["generated_at"] = datetime.now(timezone.utc).isoformat()
        result["data_freshness"] = {"status": "current", "retrieved_at": snapshot_data["retrieved_at"],
                                    "data_changed_at": snapshot_data.get("data_changed_at")}
        if official is not None:
            # Two separate dates: the ratings inputs (results) were verified at verified_at; the comprehensive
            # statistics stay as of the CFBD retrieval (retrieved_at above, unchanged).
            result["data_freshness"].update(source="cfbd_retained_with_official_finals",
                                            ratings_inputs_verified_at=official["verified_at"],
                                            ratings_inputs_status=official.get("status"),
                                            official_finals_applied=len(official.get("applied", [])))
        inputs = snapshot_data.get("analytical_inputs")
        if inputs and inputs.get("provisional"):
            # Owner decisions (2026-12-30, analytical_inputs.py): the ratings read verified official scores where CFBD
            # disagrees, and may leave out an unreported game. Both are disclosed and the outputs marked provisional.
            result["data_freshness"].update(
                ratings_inputs_provisional=True,
                missing_games=[{k: g.get(k) for k in ("game_id", "home", "away")} for g in inputs.get("missing_games", [])],
                disputed_scores=[{k: g.get(k) for k in ("game_id", "home", "away", "cfbd", "used")} for g in inputs.get("disputed_scores", [])],
                unresolved_conflicts=[{k: g.get(k) for k in ("game_id", "home", "away")} for g in inputs.get("unresolved_conflicts", [])])
        history = archive_pending(history, result, snapshot_data)
        result["performance"] = build_performance_against_expectations(
            snapshot_data, roster, history)
        # Measure the FBS model only on games between schools in its rating universe.
        # Preserve other archived forecasts, but never present their results as FBS accuracy.
        fbs_teams = {team['name'] for team in roster}
        result["prediction_accuracy"] = build_prediction_accuracy(
            snapshot_data, history, eligible_teams=fbs_teams)
        # Persist the ledger first: a crash must not lose the first pregame forecast.
        def atomic_json(path, value):
            fd, name = tempfile.mkstemp(prefix=".v31-", suffix=".json", dir=path.parent)
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as stream:
                    json.dump(value, stream, indent=2, allow_nan=False)
                    stream.write("\n")
                    stream.flush()
                    os.fsync(stream.fileno())
                os.replace(name, path)
            finally:
                if os.path.exists(name):
                    os.unlink(name)
        atomic_json(history_path, history)
        # Official CFP selections replace the model's projected bracket once announced; the projection is kept
        # alongside (archived_projected_bracket) for accountability. No change before Selection Sunday.
        from . import cfp_selections
        result = cfp_selections.apply(result)
        # ... and from then on the playoff probabilities are simulated on that official bracket.
        result = cfp_selections.official_bracket_odds(result, snapshot_data)
        atomic_json(output, result)
    finally:
        roster_path.unlink(missing_ok=True)
        output.with_suffix(".staging.json").unlink(missing_ok=True)
    print(json.dumps({"output": str(output), "summary": result["summary"]}))


if __name__ == "__main__":
    main()
