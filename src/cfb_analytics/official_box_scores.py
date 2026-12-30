"""Official box-score statistics (owner-approved development, 2026-12-30). Disabled until permissions are established.

Owner decisions:
1. Team statistics from official box scores are approved for development. Research and commercial permissions are
   established separately, and nothing is collected or published until the applicable permission is recorded.
2. Individual player statistics are approved for future inclusion in the Master Knowledge Library, subject to source
   permissions, privacy safeguards and separate research and commercial eligibility.

What this module does:
- ``eligibility(purpose)`` reads the source register (``operations/source-rights.json``, entry "Official conference
  box scores") and answers separately for ``research`` and ``commercial`` use, and separately again for individual
  statistics. With the register as it stands (class ``unresolved``, terms unread) every answer is no.
- ``acquire`` refuses before any network request unless the purpose is eligible. A permitted read then uses the
  declared crawler, requires a readable robots.txt that allows the page (fail closed), honours its crawl delay, and
  never retries an HTTP 403.
- ``parse`` keeps the official labels and raw values exactly as published (the original evidence). It adds a small
  normalized set, each field naming its official definition (``DEFINITIONS``), so differences from CFBD's derived
  counts are never mistaken for errors. Individual rows are parsed only on request, with names kept as published and
  no other personal attribute.
"""
from __future__ import annotations

import hashlib
import html
import json
import re
import time
import urllib.robotparser
from pathlib import Path
from urllib.request import Request, urlopen

from .official_feeds import USER_AGENT

RIGHTS = Path("operations/source-rights.json")
ENTRY = "Official conference box scores"
PURPOSES = ("research", "commercial")
# Classes under which each use is permitted (source-rights.json "classes"); a read terms record is required too.
PERMITTED = {"research": {"research_only", "commercially_authorized"}, "commercial": {"commercially_authorized"}}

DEFINITIONS = {
    "points": "Final score.",
    "first_downs": "First downs by rushing, passing and penalty (official scorer).",
    "rushing_attempts": "NCAA rule: sacks count as rushing attempts and their yards as rushing losses.",
    "rushing_yards": "Net rushing yards, sack losses included (NCAA rule).",
    "pass_completions": "Completions.",
    "pass_attempts": "Pass attempts; sacks excluded (NCAA rule).",
    "interceptions_thrown": "Interceptions thrown.",
    "passing_yards": "Net passing yards (sack yards are charged to rushing).",
    "total_plays": "Rushing attempts plus pass attempts (NCAA total offense).",
    "total_yards": "Net rushing plus net passing yards.",
    "fumbles_lost": "Fumbles lost.",
    "turnovers": "Interceptions thrown plus fumbles lost.",
    "penalties": "Accepted penalties.",
    "penalty_yards": "Accepted penalty yards.",
    "third_down_conversions": "Third-down conversions.",
    "third_down_attempts": "Third-down attempts.",
    "fourth_down_conversions": "Fourth-down conversions.",
    "fourth_down_attempts": "Fourth-down attempts.",
    "red_zone_scores": "Touchdowns and field goals on red-zone possessions.",
    "red_zone_chances": "Possessions reaching the opponent's 20.",
    "sacks_made": "Sacks made by this team's defense (not sacks taken).",
    "possession_seconds": "Time of possession.",
}


def eligibility(purpose: str, *, individual: bool = False, rights_path: Path = RIGHTS) -> dict:
    """Whether box-score statistics may be used for this purpose, with the reason."""
    if purpose not in PURPOSES:
        raise ValueError(f"purpose must be one of {PURPOSES}")
    entry = (json.loads(rights_path.read_text()).get("publishers") or {}).get(ENTRY)
    if not entry:
        return {"eligible": False, "reason": "no source-register entry"}
    if entry.get("terms", {}).get("status") != "read":
        return {"eligible": False, "reason": f"terms {entry.get('terms', {}).get('status', 'unknown')}: not established"}
    if entry.get("class") not in PERMITTED[purpose]:
        return {"eligible": False, "reason": f"class {entry.get('class')} does not permit {purpose} use"}
    if individual:
        allowed = (entry.get("individual_statistics") or {}).get(purpose) is True
        if not allowed:
            return {"eligible": False, "reason": f"individual statistics not approved for {purpose} use"}
    return {"eligible": True, "reason": f"class {entry['class']}, terms read"}


def _rows(table: str) -> list:
    return [[re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", c))).strip()
             for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", r, re.S)] for r in re.findall(r"<tr[^>]*>(.*?)</tr>", table, re.S)]


def _table(page: str, caption: str) -> str | None:
    match = re.search(r"<caption[^>]*>\s*" + re.escape(caption) + r"\s*</caption>(.*?)</table>", page, re.S)
    return match.group(1) if match else None


def _pair(value: str, sep: str = "-") -> tuple[int, int] | None:
    parts = [p.strip() for p in value.replace(" of ", sep).split(sep)]
    return (int(parts[0]), int(parts[1])) if len(parts) >= 2 and parts[0].isdigit() and parts[1].isdigit() else None


def _int(value: str) -> int | None:
    return int(value) if re.fullmatch(r"-?\d+", value or "") else None


def normalize(raw: dict) -> dict:
    """The normalized fields of one team, from its official labels; a label that is absent stays absent."""
    get = raw.get
    out = {"first_downs": _int(get("First Downs|Total", "")), "rushing_attempts": _int(get("Rushing|Attempts", "")),
           "rushing_yards": _int(get("Rushing|Total (Net)", "")), "passing_yards": _int(get("Passing|Total (Net)", "")),
           "total_plays": _int(get("Total Offense|Plays", "")), "total_yards": _int(get("Total Offense|Yards", ""))}
    cai = (get("Passing|Comp.-Att.-Int.") or "").split("-")
    if len(cai) == 3 and all(x.isdigit() for x in cai):
        out.update(pass_completions=int(cai[0]), pass_attempts=int(cai[1]), interceptions_thrown=int(cai[2]))
    for label, keys in (("Total Offense|Fumbles - Lost", (None, "fumbles_lost")),
                        ("Total Offense|Penalties - Yds.", ("penalties", "penalty_yards")),
                        ("Miscellaneous|3rd. Down Conv.", ("third_down_conversions", "third_down_attempts")),
                        ("Miscellaneous|4th. Down Conversions", ("fourth_down_conversions", "fourth_down_attempts")),
                        ("Miscellaneous|Red-Zone: Scores - Chances", ("red_zone_scores", "red_zone_chances")),
                        ("Miscellaneous|Sacks: Total - Yds.", ("sacks_made", None))):
        pair = _pair(get(label, ""))
        if pair:
            for key, value in zip(keys, pair):
                if key:
                    out[key] = value
    possession = re.fullmatch(r"(\d+):(\d\d)", get("Miscellaneous|Poss. Time", ""))
    if possession:
        out["possession_seconds"] = int(possession.group(1)) * 60 + int(possession.group(2))
    if "interceptions_thrown" in out and "fumbles_lost" in out:
        out["turnovers"] = out["interceptions_thrown"] + out["fumbles_lost"]
    return {k: v for k, v in out.items() if v is not None}


def parse(page: str, *, individual: bool = False) -> dict:
    """Team statistics (official labels and normalized fields), the scoring summary and, on request, individual rows."""
    team_table = _table(page, "Team Statistics")
    if team_table is None:
        raise ValueError("no Team Statistics table")
    rows = _rows(team_table)
    teams, group, raw = rows[0][1:], "", {}
    raw = {t: {} for t in teams}
    for r in rows[1:]:
        if len(r) == 1:
            group = r[0]
            continue
        for team, value in zip(teams, r[1:]):
            raw[team][f"{group}|{r[0]}"] = value
    scoring = []
    summary = _table(page, "Scoring Summary")
    if summary is not None:
        srows = _rows(summary)
        header = srows[0] if srows else []
        for r in srows[1:]:
            if len(r) == len(header) and r[0]:
                scoring.append(dict(zip(header, r)))
    out = {"teams": teams, "team_statistics_official": raw,
           "team_statistics": {t: normalize(raw[t]) for t in teams}, "scoring_summary": scoring,
           "definitions": {k: DEFINITIONS[k] for k in sorted({f for t in teams for f in normalize(raw[t])})},
           "evidence_sha256": hashlib.sha256(page.encode()).hexdigest()}
    if individual:
        people = []
        for caption in re.findall(r"<caption[^>]*>\s*([^<]*?(?:Passing|Rushing|Receiving|Individual Defensive Statistics))\s*</caption>", page):
            if caption == "Team Statistics":
                continue
            prow = _rows(_table(page, caption) or "")
            if not prow:
                continue
            header = prow[0]
            for r in prow[1:]:
                if len(r) == len(header) and r[0] and r[0].lower() not in ("totals", "team"):
                    people.append({"table": caption, "name": r[0], "values": dict(zip(header[1:], r[1:]))})
        out["individual_statistics"] = people
    return out


def _robots_allows(url: str) -> tuple:
    site = "/".join(url.split("/")[:3])
    parser = urllib.robotparser.RobotFileParser(site + "/robots.txt")
    try:
        parser.read()
    except Exception:
        return False, None                             # fail closed: an unreadable robots.txt is not permission
    return parser.can_fetch(USER_AGENT, url), parser.crawl_delay(USER_AGENT)


def acquire(url: str, purpose: str, *, individual: bool = False, rights_path: Path = RIGHTS, opener=urlopen) -> dict:
    """Read and parse one official box score, only when the purpose is eligible. Never retries a refusal."""
    allowed = eligibility(purpose, individual=individual, rights_path=rights_path)
    if not allowed["eligible"]:
        raise PermissionError(f"box-score acquisition not permitted for {purpose}: {allowed['reason']}")
    check = _robots_allows(url)
    if not check[0]:
        raise PermissionError("robots.txt does not allow " + url)
    time.sleep(float(check[1] or 0))
    with opener(Request(url, headers={"User-Agent": USER_AGENT}), timeout=20) as response:   # HTTPError 403 propagates
        page = response.read(3_000_000).decode("utf-8", "replace")
    return dict(parse(page, individual=individual), url=url, purpose=purpose)
