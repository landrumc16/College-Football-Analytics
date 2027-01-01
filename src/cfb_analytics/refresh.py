"""Fetch CFBD season games and publish an atomic validated JSON snapshot.

Usage: CFBD_API_KEY=... python -m cfb_analytics.refresh --season 2026
"""
import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request
from .quota_client import QuotaUnavailable, urlopen
from .ingestion import normalize_cfbd_games, snapshot_summary


def fetch_cfbd_games(season: int, api_key: str):
    if not api_key:
        raise ValueError("CFBD_API_KEY is required")
    url = f"https://api.collegefootballdata.com/games?year={season}&seasonType=regular"
    req = Request(url, headers={"Authorization": f"Bearer {api_key}", "Accept": "application/json"})
    with urlopen(req, timeout=45) as response:
        return json.load(response)


def fetch_cfbd_lines(season: int, season_type: str, api_key: str):
    """Raw CFBD /lines rows for one season and season type (V7 market archive)."""
    if not api_key:
        raise ValueError("CFBD_API_KEY is required")
    if season_type not in ("regular", "postseason"):
        raise ValueError("season_type must be regular or postseason")
    url = f"https://api.collegefootballdata.com/lines?year={season}&seasonType={season_type}"
    req = Request(url, headers={"Authorization": f"Bearer {api_key}", "Accept": "application/json"})
    with urlopen(req, timeout=45) as response:
        return json.load(response)


def refresh(season: int, output: Path, api_key: str):
    raw = fetch_cfbd_games(season, api_key)
    if not isinstance(raw, list):
        raise RuntimeError("Unexpected CFBD response: expected a list of games")
    games = normalize_cfbd_games(raw, season)
    summary = snapshot_summary(games)
    if any(row.get("season") != season for row in raw):
        raise RuntimeError("Unexpected cross-season records in CFBD response")
    eligible_ids = {row.get("id") for row in raw
                    if row.get("homeTeam", row.get("home_team"))
                    and row.get("awayTeam", row.get("away_team"))}
    if len(eligible_ids) != summary["scheduled"]:
        raise RuntimeError("Unexpected games with known participants omitted during normalization")
    if summary["scheduled"] == 0:
        from collections import Counter
        keys = Counter(key for row in raw if isinstance(row, dict) for key in row)
        missing_home = sum(not row.get("home_team") for row in raw if isinstance(row, dict))
        missing_away = sum(not row.get("away_team") for row in raw if isinstance(row, dict))
        raise RuntimeError(
            f"Refusing to publish an empty season snapshot: records={len(raw)}, "
            f"missing_home_team={missing_home}, missing_away_team={missing_away}, "
            f"response_fields={sorted(keys)}"
        )
    payload = {
        "season": season,
        "retrieved_at": datetime.now(timezone.utc).isoformat(),
        "source": "collegefootballdata.com/games",
        "summary": summary,
        "games": [g.__dict__ for g in games],
    }
    # Record both the last successful check and the last actual data change.
    if output.exists():
        try:
            existing = json.loads(output.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            existing = None
        comparable = ({key: value for key, value in existing.items() if key not in ("retrieved_at", "data_changed_at")}
                      if isinstance(existing, dict) else None)
        incoming = {key: value for key, value in payload.items() if key != "retrieved_at"}
        if comparable == incoming:
            payload["data_changed_at"] = existing.get("data_changed_at", existing.get("retrieved_at", payload["retrieved_at"]))
        else:
            payload["data_changed_at"] = payload["retrieved_at"]
    else:
        payload["data_changed_at"] = payload["retrieved_at"]
    output.parent.mkdir(parents=True, exist_ok=True)
    temp = output.with_suffix(output.suffix + ".tmp")
    try:
        temp.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        temp.replace(output)
    finally:
        temp.unlink(missing_ok=True)
    return summary


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--season", type=int, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    output = args.output or Path("data") / f"cfbd-{args.season}-games.json"
    if os.getenv("CFBD_WITHHOLD") == "true":
        # Independent results (owner direction, 2026-12-30): recalculate from independently verified official finals
        # applied to the retained snapshot, with no CFBD request. CFBD's statistics come with the daily baseline.
        if not output.exists():
            raise SystemExit("No retained CFBD snapshot to complete with independently verified finals")
        print(json.dumps({"retained": str(output), "reason": "independent_results"}))
        if os.getenv("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"], "a") as out:
                out.write("retained=true\n")
        return
    try:
        print(json.dumps(refresh(args.season, output, os.getenv("CFBD_API_KEY", ""))))
    except QuotaUnavailable as error:
        # Issue #207: with the CFBD quota withheld, the refresh keeps the retained validated snapshot (nothing was
        # written) so recalculation, the postseason, verified rapid finals and publication still run, as the postseason
        # refresh already does. Only an explicit workflow setting allows this; any other failure still fails the run.
        if os.getenv("CFBD_RETAIN_ON_QUOTA") != "true" or not output.exists():
            raise
        print(f"::warning::CFBD acquisition withheld, keeping the retained validated snapshot: {str(error)[:200]}")
        print(json.dumps({"retained": str(output), "reason": "quota_withheld"}))
        # The workflow then keeps the published report (the same data would only rebuild the same ratings; the report
        # builder rightly refuses a snapshot older than 72 hours) and runs every later step.
        if os.getenv("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"], "a") as out:
                out.write("retained=true\n")


if __name__ == "__main__":
    main()
