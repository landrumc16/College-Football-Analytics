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
# Selection Sunday (the last CFP date) carries the last weekly AP and Coaches release of the season; the next poll is
# the final one after the national championship. Games kicked off after it (Army-Navy week, FCS and the postseason)
# produce no weekly poll, so they never make a poll due: from Dec 13 a "week 16" poll that cannot exist kept the
# refresh and the monitor looking for it (critical alerts, repeated source and CFBD requests).
FINAL_WEEKLY_POLL = datetime(2026, *max(CFP_DATES), RELEASE_HOUR_CT, tzinfo=ZoneInfo("America/Chicago"))


# The quiet period ends with that postseason: a later season's games make polls due again even before its own CFP dates
# are configured, so monitoring is never silenced by a stale cut-off.
QUIET_UNTIL = datetime(FINAL_WEEKLY_POLL.year + 1, 7, 1, tzinfo=ZoneInfo("America/Chicago"))


def produces_weekly_poll(kickoff):
    """Whether a game kicked off at `kickoff` is covered by a weekly AP/Coaches poll: anything except this season's games
    after Selection Sunday (Army-Navy week, FCS and the postseason)."""
    return not (FINAL_WEEKLY_POLL <= kickoff < QUIET_UNTIL)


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
            if kickoff <= now and produces_weekly_poll(kickoff):
                last[g["week"]] = max(last.get(g["week"], kickoff), kickoff)
    released = [week for week, kickoff in last.items() if poll_due_at(kickoff) <= now]
    return max(released) + 1 if released else None


def poll_check_needed(now, snapshot, games):
    """Whether any AP/Coaches poll is behind the newest released week, on any day: a poll missed on Sunday (quota
    exhausted, a source down, a temporary failure) stays due until it is acquired. CFP runs only need cfp_publish."""
    expected = expected_poll_week(now, games)
    published = (snapshot or {}).get("poll_weeks", {})
    if any((snapshot or {}).get(f"{system}_verification") in PENDING for system in POLLS):
        return True               # a published poll still awaits independent confirmation or CFBD reconciliation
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
PENDING = ("authoritative_secondary_pending", "alternate_source_pending", "disputed")
AP_PENDING = PENDING
POLLS = {"ap": ("ap_top25", "AP Top 25"), "coaches": ("coaches_top25", "Coaches Poll")}


def source_text(status, publisher=None, confirmed_by=()):
    """How the site states a free-published poll's source and verification."""
    if publisher in (None, "NCAA.com") and not confirmed_by and status in AP_SOURCE:
        return AP_SOURCE[status]
    if status == "two_publisher_verified":
        names = " and ".join([publisher, *confirmed_by]) if publisher else "Two publishers"
        return f"{names} (two publishers agree on all 25 positions)"
    return {"authoritative_secondary_pending": f"{publisher} (authoritative; independent confirmation pending)",
            "alternate_source_pending": f"{publisher} (republication of the official poll, checked against published "
                                        "results; independent confirmation pending)",
            "disputed": f"{publisher} (another publisher lists this release differently; CFBD reconciliation pending)",
            "cfbd_reconciled": AP_SOURCE["cfbd_reconciled"]}[status]


def describe(output):
    weeks = output.get("poll_weeks") or {}
    parts = []
    for prefix, (key, label) in POLLS.items():
        if not weeks.get(key):
            continue
        if output.get(f"{prefix}_verification") or output.get(f"{prefix}_source"):
            output[f"{prefix}_source"] = output.get(f"{prefix}_source") or source_text(output[f"{prefix}_verification"])
            parts.append(f"{label} week {weeks[key]}: {output[f'{prefix}_source']}")
        else:
            parts.append(f"{label} week {weeks[key]}: CFBD rankings endpoint")
    output["source"] = "; ".join(parts)
    return output


def publish_free(system, snapshot_path, games_path, acquire=None, evidence_dir=Path("docs/evidence/polls"), now=None,
                 results_path=Path("web/public/fast-results.json")):
    """Publish the newest independently acquired AP or Coaches poll (no CFBD call). Returns True when the snapshot
    changed.

    A newer complete, consistent release is published at once from the most authoritative publisher that has it
    (marked pending until a second publisher confirms it); the same week is upgraded to two-publisher verified,
    corrected to the agreed rows, or marked disputed as soon as another publisher posts that release. Each poll keeps
    its own week (poll_weeks), source and verification."""
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from scripts.reconcile_v5_historical_sources import canonical
    from . import poll_sources
    key, label = POLLS[system]
    now = now or datetime.now(timezone.utc)
    existing = json.loads(snapshot_path.read_text()) if snapshot_path.exists() else {}
    games = json.loads(games_path.read_text()).get("games", []) if games_path.exists() else []
    results = json.loads(results_path.read_text()).get("events", []) if results_path.exists() else []
    known = {g[side] for g in games for side in ("home", "away")}
    report = Path("data/season-2026-report.json")
    # The report's own team names are the site's convention and win over CFBD spellings of the same school.
    preferred = {t["team"] for t in json.loads(report.read_text()).get("rankings", [])} if report.exists() else set()
    current = (existing.get("poll_weeks") or {}).get(key)
    status = existing.get(f"{system}_verification", "two_publisher_verified" if existing.get(f"{system}_source") else None)
    resolve = poll_sources.resolver(canonical, known, preferred)
    try:
        if acquire:
            found = acquire(games, resolve)
        else:
            found = poll_sources.acquire(system, games, resolve, expected=expected_poll_week(now, {"games": games}),
                                         results=results, now=now)
    except poll_sources.Disputed as error:
        print(f"::warning::{label} publishers disagree on the same release: {str(error)[:200]}")
        if isinstance(current, int) and status in ("authoritative_secondary_pending", "alternate_source_pending"):
            out = dict(existing, **{f"{system}_verification": "disputed"})
            out[f"{system}_source"] = source_text("disputed", existing.get(f"{system}_publisher", "NCAA.com"))
            snapshot_path.write_text(json.dumps(describe(out), indent=2) + "\n")
            return True
        return False
    except Exception as error:
        print(f"Free {label} sources not verified: {str(error)[:300]}")
        return False
    newer = not isinstance(current, int) or found["week"] > current
    upgrade = found["week"] == current and status in PENDING and found["verification"] == "two_publisher_verified"
    if not (newer or upgrade):
        print(f"Free {label} sources show week {found['week']} ({found['verification']}); published week is {current} ({status})")
        return False
    if upgrade and found["rows"] != existing.get(key):
        print(f"::warning::{label} week {current} corrected to the rows both publishers agree on")
    publisher = found.get("publisher", "NCAA.com")
    output = dict(existing, season=2026, **{key: found["rows"], f"{system}_verification": found["verification"]},
                  poll_weeks=dict(existing.get("poll_weeks") or {}, **{key: found["week"]}))
    output[f"{system}_publisher"] = publisher
    output[f"{system}_source"] = source_text(found["verification"], publisher, found.get("confirmed_by", ()))
    if system == "ap":
        output["week"] = found["week"]
    output[f"{system}_published_at"] = (found["released"] or (existing.get(f"{system}_published_at") if upgrade else None)
                                        or now.date().isoformat())
    if newer:
        output[f"{system}_retrieved_at"] = now.isoformat(timespec="seconds")
    output = describe(clear_pending(output))
    evidence_dir.mkdir(parents=True, exist_ok=True)
    suffix = {"two_publisher_verified": "", "authoritative_secondary_pending": "-authoritative"}.get(found["verification"], "-alternate")
    (evidence_dir / f"{system}-2026-week{found['week']:02d}{suffix}.json").write_text(json.dumps(found["evidence"], indent=2) + "\n")
    snapshot_path.write_text(json.dumps(output, indent=2) + "\n")
    print(f"{label} week {found['week']} {'published' if newer else 'confirmed'} ({found['verification']}, {publisher})")
    return True


def publish_free_ap(snapshot_path, games_path, acquire=None, evidence_dir=Path("docs/evidence/polls"), now=None):
    return publish_free("ap", snapshot_path, games_path, acquire=acquire, evidence_dir=evidence_dir, now=now)


def reconcile_with_cfbd(output, existing, system, cfbd_week):
    """CFBD, the reconciliation source, settles a pending or disputed free-published poll of the same week: agreeing
    rows are kept (cfbd_reconciled); differing rows are replaced by CFBD's. Two-publisher verified rows are kept."""
    key, label = POLLS[system]
    if not existing.get(f"{system}_verification") or (existing.get("poll_weeks") or {}).get(key) != cfbd_week:
        for field in ("verification", "source", "publisher", "published_at", "retrieved_at"):
            output.pop(f"{system}_{field}", None)       # a newer CFBD week replaces the free publication entirely
        return output
    status = existing[f"{system}_verification"]
    agrees = sorted((r["rank"], r["team"]) for r in output[key]) == sorted((r["rank"], r["team"]) for r in existing[key])
    keep = ("published_at", "retrieved_at", "publisher")
    if status == "two_publisher_verified" or agrees:
        output.update({k: existing[k] for k in (key, *(f"{system}_{f}" for f in keep)) if k in existing})
        output[f"{system}_verification"] = status if status == "two_publisher_verified" else "cfbd_reconciled"
    else:
        print(f"::warning::{label} week {cfbd_week} corrected to CFBD (free publication was {status})")
        output.update({k: existing[k] for k in (f"{system}_{f}" for f in keep) if k in existing})
        output[f"{system}_verification"] = "cfbd_reconciled"
    output[f"{system}_source"] = (existing.get(f"{system}_source") if output[f"{system}_verification"] == "two_publisher_verified"
                                  else source_text("cfbd_reconciled"))
    return output


PRESEASON_ARCHIVE = Path("research/archive/polls/poll-2026-preseason.json")
PRESEASON_CFBD = Path("research/archive/polls/poll-2026-preseason-cfbd.json")
RANKINGS_URL = "https://api.collegefootballdata.com/rankings?year=2026&seasonType=regular"


def _competition_ranks(ranks):
    """25 rows ranked 1-25 with standard tie handling (two schools tied at 14 are followed by 16)."""
    ranks = sorted(ranks)
    return len(ranks) == 25 and all(r == ranks.index(r) + 1 for r in ranks)


def _week_one_polls(entries):
    """AP and Coaches top 25 of CFBD's week-1 records, allowing tied ranks (choose_polls requires 25 distinct ranks)."""
    found = {}
    for entry in entries:
        for poll in entry.get("polls", []):
            name = str(poll.get("poll", "")).lower()
            key = "ap_top25" if name in ("ap top 25", "ap") else "coaches_top25" if "coaches" in name else None
            rows = [{"team": r["school"].strip(), "rank": r["rank"]} for r in poll.get("ranks", [])
                    if isinstance(r.get("rank"), int) and isinstance(r.get("school"), str) and r["school"].strip()]
            if key and len(rows) == len(poll.get("ranks", [])) and _competition_ranks([r["rank"] for r in rows]):
                found[key] = (1, rows)
    return found


def capture_preseason(weeks, archive_path=PRESEASON_ARCHIVE, out_path=PRESEASON_CFBD, now=None):
    """Record CFBD's week-1 (preseason) AP and Coaches polls from a rankings response already retrieved, as a
    commercially authorized corroboration of the two-source preseason archive. No extra request; written once; the
    archive itself is never modified. A poll that differs from the archive is recorded as differing and never cited."""
    import hashlib
    import sys
    if out_path.exists() or not archive_path.exists():
        return None
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from scripts.reconcile_v5_historical_sources import canonical
    first = [e for e in weeks if isinstance(e, dict) and e.get("week") == 1 and e.get("season") in (None, 2026)
             and e.get("seasonType", "regular") == "regular"]
    found = _week_one_polls(first)
    if not {"ap_top25", "coaches_top25"} <= set(found):
        print("CFBD rankings response has no complete week-1 AP and Coaches polls; preseason corroboration not recorded")
        return None
    archive = json.loads(archive_path.read_text())
    polls = {}
    for label, key in (("AP", "ap_top25"), ("Coaches", "coaches_top25")):
        rows = site_names(found[key][1])
        held = {canonical(r["team"]): r["rank"] for r in archive["polls"][label]["rows"]}
        got = {canonical(r["team"]): r["rank"] for r in rows}
        differences = sorted({t for t in held.keys() | got.keys() if held.get(t) != got.get(t)})
        polls[label] = {"rows": sorted(rows, key=lambda r: r["rank"]), "agrees_with_archive": not differences,
                        "differences": differences}
    run = os.environ.get("GITHUB_RUN_ID")
    record = {"season": 2026, "phase": "preseason", "week": 1, "publisher": "CollegeFootballData",
              "source_url": RANKINGS_URL, "selection": "week 1 of the 2026 regular-season rankings response",
              "retrieved_at": (now or datetime.now(timezone.utc)).isoformat(timespec="seconds"),
              "response_sha256": hashlib.sha256(json.dumps(first, sort_keys=True).encode()).hexdigest(),
              "evidence_run": f"https://github.com/{os.environ.get('GITHUB_REPOSITORY')}/actions/runs/{run}" if run else None,
              "corroborates": str(archive_path), "polls": polls}
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(record, indent=2) + "\n")
    print("CFBD preseason corroboration recorded:", {k: v["agrees_with_archive"] for k, v in polls.items()})
    return record


def main():
    now = datetime.now(timezone.utc)
    games_path, snapshot_path = Path("data/cfbd-2026-games.json"), Path("data/poll-2026-snapshot.json")
    games = json.loads(games_path.read_text()) if games_path.exists() else {"games": []}
    current = json.loads(snapshot_path.read_text()) if snapshot_path.exists() else {}
    expected = expected_poll_week(now, games)
    if os.getenv("GITHUB_EVENT_NAME") == "schedule" and snapshot_path.exists() and not poll_check_needed(now, current, games):
        print("AP and Coaches polls current for the newest released week; no request")
        return
    # Independent acquisition first (a few small permitted requests, no CFBD call), for each poll that is behind the
    # newest released week or still awaiting confirmation.
    published_free = False
    for system, (key, _) in POLLS.items():
        week = (current.get("poll_weeks") or {}).get(key)
        open_ = current.get(f"{system}_verification") in PENDING
        if open_ or (expected is not None and (not isinstance(week, int) or week < expected)):
            published_free = (publish_free_ap(snapshot_path, games_path) if system == "ap"
                              else publish_free(system, snapshot_path, games_path)) or published_free
    current = json.loads(snapshot_path.read_text()) if snapshot_path.exists() else {}
    api_key = os.environ["CFBD_API_KEY"]
    req = Request(RANKINGS_URL,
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
    try:
        capture_preseason(weeks)
    except Exception as error:      # a corroboration record never interrupts poll publication
        print(f"Preseason corroboration not recorded ({str(error)[:120]})")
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
    # Same weeks as the verified snapshot: keep its dated, sourced rows, but let CFBD settle any free-published poll
    # still pending confirmation or disputed.
    if all(found.get(key, (None,))[0] == existing.get("poll_weeks", {}).get(key)
           for key in ("ap_top25", "coaches_top25")):
        settled = dict(existing)
        for system, (key, _) in POLLS.items():
            if existing.get(f"{system}_verification") in PENDING and key in found:
                settled = reconcile_with_cfbd(dict(settled, **{key: site_names(found[key][1])}), existing, system, found[key][0])
        if settled != existing:
            path.write_text(json.dumps(describe(settled), indent=2) + "\n")
            print("CFBD reconciled the pending free-published polls:", {s: settled.get(f"{s}_verification") for s in POLLS})
            return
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
    # Free-published polls: CFBD is the reconciliation source for the same week; a newer CFBD week replaces them.
    for system in POLLS:
        if existing.get(f"{system}_verification"):
            output = reconcile_with_cfbd(output, existing, system, output["poll_weeks"].get(POLLS[system][0]))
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
