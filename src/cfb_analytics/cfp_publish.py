"""Publish CFP committee rankings independently: authoritative first, then independent confirmation (CFBD optional).

  python -m cfb_analytics.cfp_publish     # run by refresh-polls.yml after poll_refresh

For the newest due release (Tuesday 17:00 Central; Selection Sunday 10:00), poll_sources.acquire('cfp') reads:
1. the committee's dated official release (collegefootballplayoff.com/news/YYYY/MM/DD/rankings), which must state that
   date and parse to ranks 1-25 of known FBS programs whose win-loss records match the published results; then
2. NCAA.com's CFP rankings, an independent publisher, for confirmation of the same release.

The official release is published at once ("independent confirmation pending" until NCAA.com lists it identically,
then two-publisher verified). If the official page is unavailable, NCAA.com's matching release is published pending
confirmation. Two publishers listing the same release differently publish nothing. CFBD, when it has calls, is only a
reconciliation check: it is never required. Each publication writes an evidence file.
"""
import hashlib
import html as htmllib
import json
import os
import re
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request
from .quota_client import urlopen
from zoneinfo import ZoneInfo

from .poll_refresh import CFP_DATES

SNAPSHOT = Path("data/poll-2026-snapshot.json")
EVIDENCE_DIR = Path("docs/evidence")
REPORT = Path("data/season-2026-report.json")
SEASON = 2026
ALIASES = {"Miami": "Miami (FL)", "Southern California": "USC", "App State": "Appalachian State", "Sam Houston": "Sam Houston State", "UL Monroe": "ULM"}
ROW = re.compile(r"(?<!\d)(\d{1,2}) (?:--|–|—|-|NEW|▲ ?\d{1,2}|▼ ?\d{1,2}) (?:\d{1,2}|NR) (.+?) (\d{1,2}-\d{1,2})(?=\s|$)")


class NotPublishable(Exception):
    pass


def release_dates(season=SEASON):
    return sorted(date(season, m, d) for m, d in CFP_DATES)


def official_url(day):
    return f"https://collegefootballplayoff.com/news/{day.year}/{day.month:02d}/{day.day:02d}/rankings"


# The committee's standing rankings page. Since December 2026 the dated release URL above can redirect to itself, so the
# official release is also read here: its first week tab names the release (e.g. "Dec. 6"), then "Full Rankings".
CURRENT_URL = "https://collegefootballplayoff.com/rankings"
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
_MON = "|".join(MONTHS)
# The week tabs follow the season selector directly ("... 2015 2014 Dec. 6 Dec. 1 ..."); the first tab is the newest.
TAB = re.compile(r"(?:\b20\d\d ){2,}(" + _MON + r")\. (\d{1,2}) (?:" + _MON + r")\. \d{1,2}\b")


def official_urls(day):
    """Official pages that can carry the `day` release, dated release first."""
    return [official_url(day), CURRENT_URL]


def _parse_rankings_page(text, day, known_teams):
    """[{rank, team, record}] from the standing rankings page, or NotPublishable."""
    tab = TAB.search(text)
    if not tab or (MONTHS.index(tab.group(1)) + 1, int(tab.group(2))) != (day.month, day.day) or str(day.year) not in tab.group(0):
        raise NotPublishable(f"official page does not state the {day.isoformat()} release date")
    start = text.find("Full Rankings", tab.end())
    if start < 0:
        raise NotPublishable("official rankings table not found")
    rows, pos = [], start
    for rank in range(1, 26):
        m = re.compile(rf"(?<!\d){rank} (.+?) (\d{{1,2}}-\d{{1,2}})(?=\s|$)").search(text, pos)
        if not m:
            break
        rows.append({"rank": rank, "team": canonical(m.group(1)), "record": m.group(2)})
        pos = m.end()
    return rows


def due_release(now, published, season=SEASON):
    """Latest release whose announcement time (17:00 Central; 10:00 on selection Sunday) has passed and that is newer
    than the published one."""
    local = now.astimezone(ZoneInfo("America/Chicago"))
    due = [d for d in release_dates(season)
           if (local.date(), local.hour) >= (d, 10 if d.weekday() == 6 else 17)]
    latest = due[-1] if due else None
    return latest if latest and (published is None or latest > published) else None


def page_text(html):
    text = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", html)
    return re.sub(r"\s+", " ", htmllib.unescape(re.sub(r"<[^>]+>", " ", text))).strip()


def canonical(name):
    return ALIASES.get(name.strip(), name.strip())


def parse_official(html, day, known_teams):
    """[{rank, team, record}] for ranks 1-25 from the official page, or NotPublishable."""
    text = page_text(html)
    if "Full Rankings" in text and "TEAM OVERALL RECORD" not in text:
        rows = _parse_rankings_page(text, day, known_teams)
    else:
        if f"{day.month}/{day.day}/{day.year}" not in text and f"{day.month:02d}/{day.day:02d}/{day.year}" not in text:
            raise NotPublishable(f"official page does not state the {day.isoformat()} release date")
        start = text.find("TEAM OVERALL RECORD")
        if start < 0:
            raise NotPublishable("official rankings table not found")
        rows, expected = [], 1
        for m in ROW.finditer(text, start):
            rank = int(m.group(1))
            if rank != expected:
                if rows:
                    break
                continue
            rows.append({"rank": rank, "team": canonical(m.group(2)), "record": m.group(3)})
            expected += 1
            if expected > 25:
                break
    if [r["rank"] for r in rows] != list(range(1, 26)):
        raise NotPublishable(f"official page parsed {len(rows)} of 25 ranks")
    teams = [r["team"] for r in rows]
    if len(set(teams)) != 25:
        raise NotPublishable("official page lists a team twice")
    unknown = [t for t in teams if t not in known_teams]
    if unknown:
        raise NotPublishable(f"official teams not recognised as FBS programs: {unknown}")
    return rows


def cfbd_committee(weeks):
    """(week, [team, ...]) for CFBD's newest complete Playoff Committee Rankings."""
    best = None
    for entry in weeks or []:
        for poll in entry.get("polls", []):
            if "playoff" not in str(poll.get("poll", "")).lower():
                continue
            ranks = sorted(poll.get("ranks", []), key=lambda r: r.get("rank", 99))
            if [r.get("rank") for r in ranks] != list(range(1, 26)):
                continue
            if best is None or entry.get("week", 0) > best[0]:
                best = (entry.get("week"), [canonical(str(r.get("school", ""))) for r in ranks])
    if best is None:
        raise NotPublishable("CFBD has no complete Playoff Committee Rankings to confirm against")
    return best


def verify(official_rows, cfbd_week_teams, published_week):
    week, teams = cfbd_week_teams
    if published_week is not None and week <= published_week:
        raise NotPublishable(f"CFBD's newest committee week ({week}) is not newer than the published week ({published_week})")
    mismatches = [(r["rank"], r["team"], c) for r, c in zip(official_rows, teams) if r["team"] != c]
    if mismatches:
        raise NotPublishable(f"official page and CFBD disagree at {len(mismatches)} positions, e.g. {mismatches[:3]}")
    return week


def publish(snapshot, rows, week, day, url, title):
    """Updated snapshot and evidence record (same shape as the reviewed November 10 evidence)."""
    pairs = "\n".join(f"{r['rank']}|{r['team']}" for r in rows)
    updated = {**snapshot, "cfp_top25": [{"team": r["team"], "rank": r["rank"]} for r in rows],
               "cfp_published_at": day.isoformat(), "cfp_week": week, "cfp_source": url}
    evidence = {"kind": "official_current_cfp_publication", "season": SEASON, "week": week, "published_at": day.isoformat(),
                "source_url": url, "source_title": title,
                "verification": "Automatically published: the dated official release parsed to ranks 1-25 of known FBS "
                                "programs and matched CFBD's Playoff Committee Rankings for the same week at every position.",
                "verified_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "canonical_rank_team_sha256": hashlib.sha256(pairs.encode()).hexdigest(),
                "rankings": [{"team": r["team"], "rank": r["rank"], "record": r["record"]} for r in rows],
                "unchanged": ["AP poll", "Coaches poll", "model rankings"]}
    return updated, evidence


def fetch_page(url):
    try:
        with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; cfb-analytics-verifier)"}), timeout=30) as r:
            return r.read().decode("utf-8", "replace")
    except HTTPError as error:
        if error.code == 404:
            return None
        raise


def fetch_rankings(key):
    req = Request(f"https://api.collegefootballdata.com/rankings?year={SEASON}&seasonType=regular",
                  headers={"Authorization": f"Bearer {key}", "Accept": "application/json"})
    with urlopen(req, timeout=45) as r:
        return json.load(r)


def run(now, snapshot, known_teams, fetch=None, games=None, results=None, resolve=None):
    """(updated snapshot, evidence, message); snapshot is None when nothing is published. No CFBD call."""
    from . import poll_sources
    published = date.fromisoformat(snapshot["cfp_published_at"]) if snapshot.get("cfp_published_at") else None
    pending = snapshot.get("cfp_verification") in ("authoritative_secondary_pending", "alternate_source_pending")
    day = due_release(now, published) or (published if pending else None)
    if day is None:
        return None, None, "no newer CFP release is due"
    games = games or []
    if resolve is None:                      # the site's own team names; unknown names fail closed
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
        from scripts.reconcile_v5_historical_sources import canonical as names
        resolve = poll_sources.resolver(names, set(known_teams), set(known_teams))
    expected = poll_sources.poll_week(games, day - timedelta(days=1))
    pages, read = {}, fetch or poll_sources.Fetcher().get
    def fetch_and_keep(url):
        pages[url] = read(url)
        return pages[url]
    try:
        found = poll_sources.acquire("cfp", games, resolve, fetch=fetch_and_keep,
                                     now=now, expected=expected, results=results,
                                     ctx={"cfp_day": day, "known_teams": known_teams})
    except poll_sources.Disputed as reason:
        return None, None, f"NOT PUBLISHED: {reason}"
    except ValueError as reason:
        return None, None, f"the {day.isoformat()} release is not available from a permitted source yet ({str(reason)[:240]})"
    if expected is not None and found["week"] != expected:
        return None, None, f"newest permitted release is week {found['week']}, not the {day.isoformat()} release (week {expected})"
    if day == published and not (found["verification"] == "two_publisher_verified"):
        return None, None, f"the {day.isoformat()} release still awaits independent confirmation"
    official = next((s for s in found["evidence"]["sources"] if s["publisher"] == "College Football Playoff"), None)
    url = official["url"] if official else found["evidence"]["sources"][0]["url"]
    records = {r["rank"]: r for r in found["evidence"]["rows"]}
    rows = [{"rank": r["rank"], "team": r["team"], "record": records.get(r["rank"], {}).get("record")} for r in found["rows"]]
    title = next(iter(re.findall(r"CFP Selection Committee [^|<]*?Rankings of \d{4}", page_text(pages.get(url) or ""))),
                 "CFP Selection Committee Rankings")
    updated, evidence = publish(snapshot, rows, found["week"], day, url, title)
    updated.update(cfp_verification=found["verification"], cfp_publisher=found["publisher"])
    evidence["verification"] = {
        "two_publisher_verified": "Automatically published: the committee's dated release and NCAA.com list the same 25 "
                                  "positions; complete, known FBS programs, records matching the published results.",
        "authoritative_secondary_pending": "Automatically published from the committee's dated official release (complete, "
                                           "known FBS programs, records matching the published results); NCAA.com "
                                           "confirmation pending.",
        "alternate_source_pending": "Published from NCAA.com while the official page was unavailable (complete, known FBS "
                                    "programs, records matching the published results); official confirmation pending."}[found["verification"]]
    evidence["acquisition"] = found["evidence"]
    verb = "confirmed" if day == published else "published"
    return updated, evidence, f"{verb} the {day.isoformat()} release (week {found['week']}, {found['verification']})"


def main():
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from scripts.reconcile_v5_historical_sources import canonical as names
    from . import poll_sources
    snapshot = json.loads(SNAPSHOT.read_text())
    known = {t["team"] for t in json.loads(REPORT.read_text())["rankings"]}
    games_path, results_path = Path(f"data/cfbd-{SEASON}-games.json"), Path("web/public/fast-results.json")
    games = json.loads(games_path.read_text()).get("games", []) if games_path.exists() else []
    results = json.loads(results_path.read_text()).get("events", []) if results_path.exists() else []
    resolve = poll_sources.resolver(names, {g[s] for g in games for s in ("home", "away")}, known)
    updated, evidence, message = run(datetime.now(timezone.utc), snapshot, known, games=games, results=results, resolve=resolve)
    print(message)
    if message.startswith("NOT PUBLISHED"):
        print(f"::warning::CFP {message}")
    if updated:
        SNAPSHOT.write_text(json.dumps(updated, indent=2) + "\n")
        (EVIDENCE_DIR / f"cfp-publication-{updated['cfp_published_at']}.json").write_text(json.dumps(evidence, indent=1) + "\n")


if __name__ == "__main__":
    main()
