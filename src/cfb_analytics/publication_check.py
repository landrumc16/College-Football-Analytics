"""Confirm that verified scores are actually live, measure the 5-minute objective, retry and alert (owner, 2026-12-24).

A successful collection, commit or test is not publication. For one rapid batch this module:
1. ``confirm``: polls the live site until every final in the batch appears, with the same score, in the scores file the
   application displays (fast-results.json) and in the Records Room library (knowledge/facts.json). If the scores are
   not live in time it requests one site redeployment (a recoverable failure) and polls again.
2. ``record``: writes the exact live times into operations/latency-ledger.json (``batches_live``; a game's
   ``published_at`` is set when the ledger has none), with each game's latency from the earliest evidence that the
   final was available (``available_after``, else detection) and whether it met the 5-minute objective.
3. ``alert``: on an unresolved failure, adds a critical ``publication:<batch>`` alert to the single freshness alert issue;
   a later successful confirmation of that batch removes it. The freshness monitor keeps these alerts (it cannot
   evaluate them), so only this check opens or clears them.
Reads only public site files and the GitHub API for this repository; no provider requests.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

SITE = "https://landrumc16.github.io/College-Football-Analytics/"
OBJECTIVE_MINUTES = 5.0
ROOT = Path(__file__).resolve().parents[2]
LEDGER = ROOT / "operations/latency-ledger.json"
PREFIX = "publication:"


def _t(value):
    try:
        t = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return t.astimezone(timezone.utc) if t.tzinfo else None


def batch_games(inbox_path) -> list[dict]:
    """The finals a rapid batch asserts: id, teams, score and when they were detected."""
    out = []
    for item in json.loads(Path(inbox_path).read_text()).get("observations", []):
        ob = item.get("observation", item)
        if ob.get("kind") == "game_final" and isinstance(ob.get("home_score"), int):
            out.append({k: ob.get(k) for k in ("game_id", "home", "away", "home_score", "away_score")}
                       | {"detected_at": ob.get("observed_at")})
    return out


def _get(url):
    req = Request(f"{url}?check={int(time.time())}", headers={"Cache-Control": "no-cache", "User-Agent": "cfb-analytics-publication-check"})
    with urlopen(req, timeout=30) as r:
        return json.loads(r.read())


def live_state(fetch=_get, site=SITE) -> dict:
    """Scores the application displays, and scores the library holds, by game id."""
    state = {"app": {}, "library": {}}
    try:
        for e in fetch(site + "fast-results.json").get("events", []):
            state["app"][str(e.get("game_id"))] = (e.get("home_score"), e.get("away_score"))
    except Exception as error:                                     # an unreachable file counts as not live
        state["app_error"] = str(error)[:160]
    try:
        for g in fetch(site + "knowledge/facts.json").get("games", []):
            if g.get("completed") and g.get("provider_game_id") is not None:
                state["library"][str(g["provider_game_id"])] = (g.get("home_score"), g.get("away_score"))
    except Exception as error:
        state["library_error"] = str(error)[:160]
    return state


def missing(games, state) -> list[str]:
    """'<game id> app' / '<game id> library' for every final not yet live with its score."""
    gaps = []
    for g in games:
        score = (g["home_score"], g["away_score"])
        for where in ("app", "library"):
            if state[where].get(str(g["game_id"])) != score:
                gaps.append(f"{g['game_id']} {where}")
    return gaps


def confirm(games, *, fetch=_get, clock=lambda: datetime.now(timezone.utc), sleep=time.sleep,
            timeout=600, interval=20, redeploy=None, log=print) -> dict:
    """Poll until live; one redeployment on timeout, then poll again. Returns the first-seen live times per place."""
    seen = {}                                                       # '<id> app' -> first time it was live
    want = {f"{g['game_id']} {w}" for g in games for w in ("app", "library")}
    for attempt in (1, 2):
        deadline = clock().timestamp() + timeout
        while True:
            now = clock()
            for key in want - set(missing(games, live_state(fetch))) - set(seen):
                seen[key] = now.isoformat()
            if set(seen) >= want or now.timestamp() >= deadline:
                break
            sleep(interval)
        if set(seen) >= want or attempt == 2 or redeploy is None:
            break
        log(f"::warning::Verified scores not live after {timeout // 60} minutes ({sorted(want - set(seen))}); redeploying the site once")
        redeploy()
    return {"seen": seen, "missing": sorted(want - set(seen)), "checked_at": clock().isoformat()}


def latency(games, result, ledger) -> list[dict]:
    rows = []
    for g in games:
        app = result["seen"].get(f"{g['game_id']} app")
        item = (ledger.get("items") or {}).get(f"game:{g['game_id']}", {})
        start = item.get("available_after") or item.get("detected_at") or g.get("detected_at")
        minutes = round((_t(app) - _t(start)).total_seconds() / 60, 1) if app and _t(start) else None
        rows.append({"game_id": g["game_id"], "game": f"{g['away']} at {g['home']}", "available_after": item.get("available_after"),
                     "detected_at": item.get("detected_at") or g.get("detected_at"), "app_live_at": app,
                     "library_live_at": result["seen"].get(f"{g['game_id']} library"), "minutes_to_app": minutes,
                     "within_objective": minutes is not None and minutes <= OBJECTIVE_MINUTES})
    return rows


def record(ledger, batch, games, result) -> dict:
    """Fold one confirmation into the ledger (idempotent: the first confirmed live time is kept)."""
    rows = latency(games, result, ledger)
    live = ledger.setdefault("batches_live", {})
    live.setdefault(batch, {"confirmed_at": result["checked_at"], "missing": result["missing"], "games": rows})
    for row in rows:
        item = ledger.setdefault("items", {}).get(f"game:{row['game_id']}")
        if item is not None and row["app_live_at"] and not item.get("published_at"):
            item["published_at"] = row["app_live_at"]
            item["published_by"] = "publication_check"
    return ledger


def _github(path, method="GET", body=None):
    repo, token = os.environ["GITHUB_REPOSITORY"], os.environ["GH_TOKEN"]
    req = Request(f"https://api.github.com/repos/{repo}/{path}", method=method,
                  data=json.dumps(body).encode() if body is not None else None,
                  headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
                           "X-GitHub-Api-Version": "2022-11-28", "Content-Type": "application/json"})
    with urlopen(req, timeout=30) as r:
        raw = r.read()
        return json.loads(raw) if raw else None


def set_alert(github, batch, text=None, now=None):
    """Add (text given) or clear (text None) this batch's alert, keeping every other alert in the issue."""
    from . import freshness_monitor as fm
    now = now or datetime.now(timezone.utc)
    others = [a for a in fm.issue_alerts(fm.open_issue(github)) if a["key"] != PREFIX + batch]
    alerts = others + ([fm._alert(PREFIX + batch, "Score publication", "critical", text)] if text else [])
    return fm.sync_issue(github, alerts, now)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("command", choices=("confirm", "record", "alert"))
    p.add_argument("--batch", required=True)
    p.add_argument("--result", type=Path, default=Path("/tmp/publication-check.json"))
    p.add_argument("--timeout", type=int, default=600)
    p.add_argument("--text", default="")
    a = p.parse_args(argv)
    games = batch_games(ROOT / "operations/rapid-inbox" / f"{a.batch}.json")
    if a.command == "confirm":
        redeploy = (lambda: _github("actions/workflows/dashboard.yml/dispatches", "POST", {"ref": "main"})) if os.getenv("GH_TOKEN") else None
        result = confirm(games, timeout=a.timeout, redeploy=redeploy)
        a.result.write_text(json.dumps(result, indent=2))
        rows = latency(games, result, json.loads(LEDGER.read_text()) if LEDGER.exists() else {})
        for r in rows:
            print(f"{r['game']}: app live {r['app_live_at']}, library live {r['library_live_at']}, "
                  f"{r['minutes_to_app']} min from available (objective {OBJECTIVE_MINUTES:g}): {'met' if r['within_objective'] else 'NOT met'}")
        if result["missing"]:
            print(f"::error::Verified scores still not live after one redeployment: {result['missing']}")
            sys.exit(1)
        if os.getenv("GH_TOKEN"):
            set_alert(_github, a.batch)                              # clears an earlier alert for this batch
    elif a.command == "record":
        ledger = json.loads(LEDGER.read_text()) if LEDGER.exists() else {}
        LEDGER.write_text(json.dumps(record(ledger, a.batch, games, json.loads(a.result.read_text())), indent=2) + "\n")
    else:
        set_alert(_github, a.batch, a.text or f"Verified scores in batch {a.batch} were not published after an automatic retry")


if __name__ == "__main__":
    main()
