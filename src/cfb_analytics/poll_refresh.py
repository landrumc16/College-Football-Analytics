"""Poll release polling: publish only complete, newly released verified rankings."""
import json
import os
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.request import Request
from .quota_client import urlopen
from zoneinfo import ZoneInfo

CFP_DATES = {(11, 10), (11, 17), (11, 24), (12, 1), (12, 6)}

def release_window(now):
    local = now.astimezone(ZoneInfo("America/Chicago"))
    hour = local.hour + local.minute / 60
    if local.weekday() in (6, 0) and 10.5 <= hour <= 17 and 8 <= local.month <= 12:
        return True
    if (local.month, local.day) in CFP_DATES and local.year == 2026:
        if local.weekday() == 6:
            return 10 <= hour <= 15
        return 17 <= hour <= 23
    return False

def choose_polls(weeks):
    # CFBD returns weekly records with polls, each containing ranked schools.
    candidates = {}
    for entry in weeks:
        if not isinstance(entry, dict) or entry.get("season") not in (None, 2026):
            continue
        week = entry.get("week")
        if not isinstance(week, int):
            continue
        for poll in entry.get("polls", []):
            name = str(poll.get("poll", "")).lower()
            key = ("ap_top25" if name in ("ap top 25", "ap") else
                   "coaches_top25" if "coaches" in name else
                   "cfp_top25" if "playoff" in name or name == "cfp" else None)
            if not key:
                continue
            rows = poll.get("ranks", [])
            if not isinstance(rows, list) or len(rows) != 25:
                continue
            cleaned = []
            for row in rows:
                rank, team = row.get("rank"), row.get("school")
                if not isinstance(rank, int) or not isinstance(team, str) or not team.strip():
                    break
                cleaned.append({"team": team.strip(), "rank": rank})
            if len(cleaned) != 25 or {r["rank"] for r in cleaned} != set(range(1, 26)):
                continue
            if key not in candidates or week > candidates[key][0]:
                candidates[key] = (week, cleaned)
    return candidates


def retained_verified_cfp(existing):
    """Retain a dated, sourced prior CFP publication; never date a new feed."""
    rows = existing.get("cfp_top25")
    try:
        published = date.fromisoformat(existing.get("cfp_published_at", ""))
    except (ValueError, TypeError):
        return {}
    if (published.year != 2026 or published > datetime.now(timezone.utc).date()
            or not str(existing.get("cfp_source", "")).startswith("https://")
            or not isinstance(rows, list) or len(rows) != 25
            or any(not isinstance(r, dict) or type(r.get("rank")) is not int
                   or not isinstance(r.get("team"), str) or not r["team"].strip() for r in rows)
            or {r["rank"] for r in rows} != set(range(1, 26))
            or len({r["team"] for r in rows}) != 25):
        return {}
    return {k: existing[k] for k in ("cfp_top25", "cfp_published_at", "cfp_source", "cfp_week") if k in existing}


def expected_poll_week(now, games):
    """The poll week that follows the latest week already kicked off (CFBD numbering)."""
    weeks = [g["week"] for g in games.get("games", []) if isinstance(g.get("week"), int) and g.get("start_date")
             and datetime.fromisoformat(str(g["start_date"]).replace("Z", "+00:00")) <= now]
    return max(weeks) + 1 if weeks else None


def poll_check_needed(now, snapshot, games):
    """Whether a scheduled run needs CFBD at all: AP/Coaches polls are released on Sunday (late ones on Monday), and
    only a poll week behind the week just played can change. CFP-evening runs only need cfp_publish."""
    if now.astimezone(ZoneInfo("America/Chicago")).weekday() not in (6, 0):
        return False
    expected = expected_poll_week(now, games)
    published = (snapshot or {}).get("poll_weeks", {})
    return expected is None or any((published.get(k) or 0) < expected for k in ("ap_top25", "coaches_top25"))


def publish_free_ap(snapshot_path, games_path, acquire=None, evidence_dir=Path("docs/evidence/polls")):
    """Publish a newer AP Top 25 verified by two free, permitted publishers (no CFBD call). Returns True if written.

    The Coaches Poll keeps its verified week until CFBD supplies a newer one; each poll carries its own week and
    publication date (poll_weeks, ap_published_at), which the site's freshness panel already shows separately.
    """
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from scripts.reconcile_v5_historical_sources import canonical
    from . import poll_sources
    existing = json.loads(snapshot_path.read_text()) if snapshot_path.exists() else {}
    games = json.loads(games_path.read_text()).get("games", []) if games_path.exists() else []
    known = {g[side] for g in games for side in ("home", "away")}
    report = Path("data/season-2026-report.json")
    if report.exists():   # the report's own team names are the site's convention
        known |= {t["team"] for t in json.loads(report.read_text()).get("rankings", [])}
    try:
        found = (acquire or poll_sources.acquire_ap)(games, poll_sources.resolver(canonical, known))
    except Exception as error:
        print(f"Free AP sources not verified: {str(error)[:200]}")
        return False
    current = (existing.get("poll_weeks") or {}).get("ap_top25")
    if isinstance(current, int) and found["week"] <= current:
        print(f"Free AP sources show week {found['week']}; published AP week is {current}")
        return False
    output = dict(existing, season=2026)
    output["ap_top25"] = found["rows"]
    output["poll_weeks"] = dict(existing.get("poll_weeks") or {}, ap_top25=found["week"])
    output["ap_published_at"] = found["released"]
    output["ap_source"] = "NCAA.com and College Poll Archive (two publishers agree on all 25 positions)"
    output["week"] = found["week"]
    coaches_week = output["poll_weeks"].get("coaches_top25")
    output["source"] = (f"AP Top 25 week {found['week']}: NCAA.com and College Poll Archive, two-publisher verified"
                        + (f"; Coaches Poll week {coaches_week}: CFBD rankings endpoint" if coaches_week else ""))
    evidence_dir.mkdir(parents=True, exist_ok=True)
    (evidence_dir / f"ap-2026-week{found['week']:02d}.json").write_text(json.dumps(found["evidence"], indent=2) + "\n")
    snapshot_path.write_text(json.dumps(output, indent=2) + "\n")
    print(f"AP Top 25 week {found['week']} published from free sources (released {found['released']})")
    return True


def main():
    if os.getenv("GITHUB_EVENT_NAME") == "schedule" and not release_window(datetime.now(timezone.utc)):
        print("Outside verified announcement window")
        return
    games_path, snapshot_path = Path("data/cfbd-2026-games.json"), Path("data/poll-2026-snapshot.json")
    if (os.getenv("GITHUB_EVENT_NAME") == "schedule" and games_path.exists() and snapshot_path.exists()
            and not poll_check_needed(datetime.now(timezone.utc), json.loads(snapshot_path.read_text()), json.loads(games_path.read_text()))):
        print("AP and Coaches polls already current for the week played (or not a poll day); no CFBD call")
        return
    current = json.loads(snapshot_path.read_text()) if snapshot_path.exists() else {}
    expected = expected_poll_week(datetime.now(timezone.utc), json.loads(games_path.read_text())) if games_path.exists() else None
    ap_week = (current.get("poll_weeks") or {}).get("ap_top25")
    # Three small permitted requests, made only while the published AP poll is behind the week just played.
    published_free = (expected is None or not isinstance(ap_week, int) or ap_week < expected) and publish_free_ap(snapshot_path, games_path)
    api_key = os.environ["CFBD_API_KEY"]
    req = Request("https://api.collegefootballdata.com/rankings?year=2026&seasonType=regular",
                  headers={"Authorization": f"Bearer {api_key}", "Accept": "application/json"})
    try:
        with urlopen(req, timeout=45) as response:
            weeks = json.load(response)
    except Exception as error:
        if not published_free:
            raise
        # The free AP publication is already written; keep it (the commit step publishes it) and retry CFBD later.
        print(f"CFBD rankings unavailable ({str(error)[:120]}); AP published from free sources, Coaches unchanged")
        return
    if not isinstance(weeks, list):
        raise ValueError("Unexpected rankings response")
    found = choose_polls(weeks)
    path = Path("data/poll-2026-snapshot.json")
    existing = json.loads(path.read_text()) if path.exists() else {}
    output = {"season": 2026, "source": "CFBD rankings endpoint (2026 regular season)",
              "poll_weeks": {key: value[0] for key, value in found.items()}}
    for key, (week, rows) in found.items():
        output[key] = rows
    # Retain existing verified polls when the provider has not released the next poll.
    for key in ("ap_top25", "coaches_top25", "cfp_top25"):
        if key not in output and key in existing:
            output[key] = existing[key]
            output["poll_weeks"][key] = existing.get("poll_weeks", {}).get(key)
    if not found:
        print("No complete polls available; retaining last valid snapshot")
        return
    # A delayed or lagging provider must never roll back a verified newer poll.
    for key in ("ap_top25", "coaches_top25"):
        old_week = existing.get("poll_weeks", {}).get(key)
        new_week = found.get(key, (None,))[0]
        if isinstance(old_week, int) and (new_week is None or new_week < old_week):
            print(f"{key}: provider week {new_week} older than verified week {old_week}; retaining snapshot")
            return
    # Same weeks as the verified snapshot: keep its dated, sourced rows untouched.
    if all(found.get(key, (None,))[0] == existing.get("poll_weeks", {}).get(key)
           for key in ("ap_top25", "coaches_top25")):
        print("Verified AP and Coaches polls already current; retaining snapshot")
        return
    ap_week = output["poll_weeks"].get("ap_top25")
    coaches_week = output["poll_weeks"].get("coaches_top25")
    if ap_week is None or ap_week != coaches_week:
        print("AP and Coaches poll weeks not aligned; waiting for both")
        return
    output["week"] = ap_week
    # The feed gives no publication date; record when it was retrieved instead (never a guessed date).
    output["retrieved_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    # The CFBD weekly endpoint does not supply a verified CFP publication date.
    output.pop("cfp_top25", None)
    output["poll_weeks"].pop("cfp_top25", None)
    # CFBD's undated new CFP rows cannot replace an independently dated
    # publication. Keep its original date/week/source visibly intact.
    output.update(retained_verified_cfp(existing))
    if output != existing:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(output, indent=2) + "\n")
        print("New poll snapshot:", output["poll_weeks"])
    else:
        print("Polls unchanged")

if __name__ == "__main__":
    main()
