"""Poll release polling: publish only complete, newly released verified rankings."""
import json
import os
from datetime import date, datetime, timedelta, timezone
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


RELEASE_HOUR_CT = 11   # AP and Coaches polls are released on the Sunday after each week's games, early afternoon ET


def poll_due_at(kickoff):
    """When the poll covering a game kicked off at `kickoff` can first exist: the following Sunday, 11:00 Central."""
    local = kickoff.astimezone(ZoneInfo("America/Chicago"))
    sunday = local.date() + timedelta(days=(6 - local.weekday()) % 7)
    due = datetime(sunday.year, sunday.month, sunday.day, RELEASE_HOUR_CT, tzinfo=ZoneInfo("America/Chicago"))
    return max(due, kickoff + timedelta(hours=4))


def expected_poll_week(now, games):
    """The newest poll week that should already be released (CFBD numbering: after week N's games comes week N + 1).

    A week counts only once the Sunday release after its last kickoff has passed, so Thursday-Saturday runs never
    look for a poll that cannot exist yet, while a released poll stays due on any later day until it is acquired."""
    last = {}
    for g in games.get("games", []):
        if isinstance(g.get("week"), int) and g.get("start_date"):
            kickoff = datetime.fromisoformat(str(g["start_date"]).replace("Z", "+00:00"))
            if kickoff <= now:
                last[g["week"]] = max(last.get(g["week"], kickoff), kickoff)
    released = [week for week, kickoff in last.items() if poll_due_at(kickoff) <= now]
    return max(released) + 1 if released else None


def poll_check_needed(now, snapshot, games):
    """Whether any AP/Coaches poll is behind the newest released week, on any day: a poll missed on Sunday (quota
    exhausted, a source down, a temporary failure) stays due until it is acquired. CFP runs only need cfp_publish."""
    expected = expected_poll_week(now, games)
    published = (snapshot or {}).get("poll_weeks", {})
    if (snapshot or {}).get("ap_verification") in AP_PENDING:
        return True               # a published AP release still awaits independent confirmation or CFBD reconciliation
    return expected is not None and any((published.get(k) or 0) < expected for k in ("ap_top25", "coaches_top25"))


def record_pending(snapshot_path, expected, reason, now=None):
    """Keep each due-but-unacquired poll as a pending acquisition event in the snapshot (once per poll week, so
    retries do not create commits). Never a ranking: the published rows stay the last verified ones."""
    if not snapshot_path.exists() or not isinstance(expected, int):
        return False
    snapshot = json.loads(snapshot_path.read_text())
    weeks, pending = snapshot.get("poll_weeks") or {}, dict(snapshot.get("pending_polls") or {})
    changed = False
    for key in ("ap_top25", "coaches_top25"):
        if (weeks.get(key) or 0) < expected and (pending.get(key) or {}).get("week") != expected:
            pending[key] = {"week": expected, "since": (now or datetime.now(timezone.utc)).isoformat(timespec="seconds"),
                            "reason": reason[:160]}
            changed = True
    if changed:
        snapshot["pending_polls"] = pending
        snapshot_path.write_text(json.dumps(snapshot, indent=2) + "\n")
        print(f"::warning::Poll acquisition pending: {json.dumps(pending)}")
    return changed


def clear_pending(snapshot):
    """Drop pending events that a published poll week now satisfies."""
    weeks = snapshot.get("poll_weeks") or {}
    pending = {k: v for k, v in (snapshot.get("pending_polls") or {}).items() if (weeks.get(k) or 0) < v.get("week", 0)}
    if pending:
        snapshot["pending_polls"] = pending
    else:
        snapshot.pop("pending_polls", None)
    return snapshot


def site_names(rows):
    """Publish poll rows under the site's own team names (CFBD writes "Miami"; the site uses "Miami (FL)")."""
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from scripts.reconcile_v5_historical_sources import canonical
    from . import poll_sources
    report = Path("data/season-2026-report.json")
    known = {t["team"] for t in json.loads(report.read_text()).get("rankings", [])} if report.exists() else set()
    resolve = poll_sources.resolver(canonical, known)
    def name(team):
        try:
            return resolve(team)
        except ValueError:
            return team          # unknown to the report: keep the provider's spelling rather than guess
    return [dict(r, team=name(r["team"])) for r in rows]


AP_SOURCE = {
    "two_publisher_verified": "NCAA.com and College Poll Archive (two publishers agree on all 25 positions)",
    "authoritative_secondary_pending": "NCAA.com (authoritative; College Poll Archive confirmation pending)",
    "disputed": "NCAA.com (College Poll Archive lists this release differently; CFBD reconciliation pending)",
    "cfbd_reconciled": "CFBD rankings endpoint (reconciled the free publishers)",
}
AP_PENDING = ("authoritative_secondary_pending", "disputed")


def describe(output):
    ap_week, coaches_week = (output.get("poll_weeks") or {}).get("ap_top25"), (output.get("poll_weeks") or {}).get("coaches_top25")
    status = output.get("ap_verification", "two_publisher_verified")
    output["ap_source"] = AP_SOURCE[status]
    output["source"] = (f"AP Top 25 week {ap_week}: {AP_SOURCE[status]}"
                        + (f"; Coaches Poll week {coaches_week}: CFBD rankings endpoint" if coaches_week else ""))
    return output


def publish_free_ap(snapshot_path, games_path, acquire=None, evidence_dir=Path("docs/evidence/polls"), now=None):
    """Authoritative-first AP Top 25 (no CFBD call). Returns True when the snapshot changed.

    A newer complete, consistent NCAA.com release is published at once ("secondary confirmation pending"); the same
    week is upgraded to two-publisher verified, corrected to the agreed rows, or marked disputed as soon as College
    Poll Archive posts that release. The Coaches Poll keeps its own verified week (poll_weeks, ap_published_at).
    """
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from scripts.reconcile_v5_historical_sources import canonical
    from . import poll_sources
    now = now or datetime.now(timezone.utc)
    existing = json.loads(snapshot_path.read_text()) if snapshot_path.exists() else {}
    games = json.loads(games_path.read_text()).get("games", []) if games_path.exists() else []
    known = {g[side] for g in games for side in ("home", "away")}
    report = Path("data/season-2026-report.json")
    # The report's own team names are the site's convention and win over CFBD spellings of the same school.
    preferred = {t["team"] for t in json.loads(report.read_text()).get("rankings", [])} if report.exists() else set()
    current = (existing.get("poll_weeks") or {}).get("ap_top25")
    status = existing.get("ap_verification", "two_publisher_verified" if existing.get("ap_source") else None)
    try:
        found = (acquire or poll_sources.acquire_ap)(games, poll_sources.resolver(canonical, known, preferred))
    except poll_sources.Disputed as error:
        print(f"::warning::AP publishers disagree on the same release: {str(error)[:200]}")
        if isinstance(current, int) and status == "authoritative_secondary_pending":
            snapshot_path.write_text(json.dumps(describe(dict(existing, ap_verification="disputed")), indent=2) + "\n")
            return True
        return False
    except Exception as error:
        print(f"Free AP sources not verified: {str(error)[:200]}")
        return False
    newer = not isinstance(current, int) or found["week"] > current
    upgrade = found["week"] == current and status in AP_PENDING and found["verification"] == "two_publisher_verified"
    if not (newer or upgrade):
        print(f"Free AP sources show week {found['week']} ({found['verification']}); published AP week is {current} ({status})")
        return False
    if upgrade and found["rows"] != existing.get("ap_top25"):
        print(f"::warning::AP week {current} corrected to the rows both publishers agree on")
    output = dict(existing, season=2026, ap_top25=found["rows"], ap_verification=found["verification"],
                  poll_weeks=dict(existing.get("poll_weeks") or {}, ap_top25=found["week"]), week=found["week"])
    output["ap_published_at"] = found["released"] or (existing.get("ap_published_at") if upgrade else None) or now.date().isoformat()
    if newer:
        output["ap_retrieved_at"] = now.isoformat(timespec="seconds")
    output = describe(clear_pending(output))
    evidence_dir.mkdir(parents=True, exist_ok=True)
    name = f"ap-2026-week{found['week']:02d}" + ("" if found["verification"] == "two_publisher_verified" else "-authoritative")
    (evidence_dir / f"{name}.json").write_text(json.dumps(found["evidence"], indent=2) + "\n")
    snapshot_path.write_text(json.dumps(output, indent=2) + "\n")
    print(f"AP Top 25 week {found['week']} {'published' if newer else 'confirmed'} ({found['verification']})")
    return True


def main():
    now = datetime.now(timezone.utc)
    games_path, snapshot_path = Path("data/cfbd-2026-games.json"), Path("data/poll-2026-snapshot.json")
    games = json.loads(games_path.read_text()) if games_path.exists() else {"games": []}
    current = json.loads(snapshot_path.read_text()) if snapshot_path.exists() else {}
    expected = expected_poll_week(now, games)
    if os.getenv("GITHUB_EVENT_NAME") == "schedule" and snapshot_path.exists() and not poll_check_needed(now, current, games):
        print("AP and Coaches polls current for the newest released week; no request")
        return
    ap_week = (current.get("poll_weeks") or {}).get("ap_top25")
    # Three small permitted requests, made only while the published AP poll is behind the newest released week.
    ap_open = current.get("ap_verification") in AP_PENDING
    published_free = (ap_open or (expected is not None and (not isinstance(ap_week, int) or ap_week < expected))) and publish_free_ap(snapshot_path, games_path)
    api_key = os.environ["CFBD_API_KEY"]
    req = Request("https://api.collegefootballdata.com/rankings?year=2026&seasonType=regular",
                  headers={"Authorization": f"Bearer {api_key}", "Accept": "application/json"})
    try:
        with urlopen(req, timeout=45) as response:
            weeks = json.load(response)
    except Exception as error:
        # Quota exhausted, provider down or a temporary failure: keep what is verified, record the released but
        # unacquired poll as pending, and let the next scheduled run (any day, including the quota reset) recover it.
        print(f"CFBD rankings unavailable ({str(error)[:120]})" + ("; AP published from free sources" if published_free else ""))
        record_pending(snapshot_path, expected, f"CFBD rankings unavailable: {str(error)[:100]}")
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
    lagging = lambda why: record_pending(snapshot_path, expected, why)
    if not found:
        print("No complete polls available; retaining last valid snapshot")
        lagging("CFBD returned no complete AP or Coaches poll")
        return
    # A delayed or lagging provider must never roll back a verified newer poll.
    for key in ("ap_top25", "coaches_top25"):
        old_week = existing.get("poll_weeks", {}).get(key)
        new_week = found.get(key, (None,))[0]
        if isinstance(old_week, int) and (new_week is None or new_week < old_week):
            print(f"{key}: provider week {new_week} older than verified week {old_week}; retaining snapshot")
            lagging(f"CFBD {key} is at week {new_week}")
            return
    # Same weeks as the verified snapshot: keep its dated, sourced rows untouched.
    if all(found.get(key, (None,))[0] == existing.get("poll_weeks", {}).get(key)
           for key in ("ap_top25", "coaches_top25")):
        print("Verified AP and Coaches polls already current; retaining snapshot")
        lagging("CFBD has not published the newest released week")
        return
    ap_week = output["poll_weeks"].get("ap_top25")
    coaches_week = output["poll_weeks"].get("coaches_top25")
    if ap_week is None or ap_week != coaches_week:
        print("AP and Coaches poll weeks not aligned; waiting for both")
        lagging(f"CFBD poll weeks not aligned (AP {ap_week}, Coaches {coaches_week})")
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
    output.update({k: site_names(output[k]) for k in ("ap_top25", "coaches_top25") if k in output})
    # The same AP week published from the free publishers: CFBD is the authoritative reconciliation source.
    if existing.get("ap_source") and (existing.get("poll_weeks") or {}).get("ap_top25") == ap_week:
        status = existing.get("ap_verification", "two_publisher_verified")
        agrees = sorted((r["rank"], r["team"]) for r in output["ap_top25"]) == sorted((r["rank"], r["team"]) for r in existing["ap_top25"])
        if status == "two_publisher_verified" or agrees:
            output.update({k: existing[k] for k in ("ap_top25", "ap_published_at", "ap_retrieved_at") if k in existing})
            output["ap_verification"] = status if status == "two_publisher_verified" else "cfbd_reconciled"
        else:
            print(f"::warning::AP week {ap_week} corrected to CFBD (free publication was {status})")
            output["ap_verification"] = "cfbd_reconciled"
        output = describe(output)
    output = clear_pending(dict(output, pending_polls=existing.get("pending_polls") or {}))
    if output != existing:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(output, indent=2) + "\n")
        print("New poll snapshot:", output["poll_weeks"])
    else:
        print("Polls unchanged")

if __name__ == "__main__":
    main()
