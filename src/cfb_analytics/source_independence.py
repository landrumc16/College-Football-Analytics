"""Source independence for official finals (owner direction, 2026-12-31): count original data entries, not websites.

Evidence (operations/source-rights.json, "independence"): a Sidearm conference calendar republishes each member
school's own schedule entry, written from that school's side ("[L] Football Louisville vs Auburn", "L 17-61", with
Louisville's radio network and ticket link). A school calendar and its conference's copy are therefore one entry,
entered once by that school. Two independent official reports of a final are the two schools' own entries, or one of
them plus another independent official publisher (NCAA).

``entry_of`` names the original entry behind one piece of evidence:
- a claim that carries ``upstream`` (official_feeds sets it: the school whose entry it is) -> ``entry:<school>``;
- older stored evidence without it: a school site -> that school; a conference site -> its member in this game when
  exactly one of the two teams is a member, otherwise unknown (never counted, so it cannot inflate independence);
- anything else keeps its publisher family (``ai_research.family``: syndicated AP and ESPN copies already count once).

``review`` applies the rule to finals already published, without network access, on every publication:
- an independent verification resting on a single entry is withdrawn (provisional again, not a ratings input);
- a provisional final whose stored official reports already come from two independent entries, agree, and conflict
  with nothing is verified from that stored evidence, dated when the reports were observed.
Every decision is logged in the state's ``independence_reviews``; history and the immutable archive are untouched.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path
from urllib.parse import urlparse

FEEDS = Path("operations/official-feeds.json")
REPORT = Path("data/season-2026-report.json")
INDEPENDENT = "two_official_sources"


def _domain(url_or_host: str) -> str:
    host = urlparse(url_or_host).hostname if "//" in url_or_host else url_or_host
    parts = (host or "").lower().split(".")
    return ".".join(parts[-2:]) if len(parts) >= 2 else (host or "")


def directory(feeds: dict | None = None, report: dict | None = None) -> dict:
    """Which school or conference each official domain belongs to, and each conference's members."""
    feeds = json.loads(FEEDS.read_text()) if feeds is None else feeds
    try:
        report = json.loads(REPORT.read_text()) if report is None else report
    except (OSError, ValueError):
        report = {}
    return {"schools": {_domain(v["site"]): team for team, v in (feeds.get("teams") or {}).items() if v.get("site")},
            "conferences": {_domain(v["site"]): name for name, v in (feeds.get("conferences") or {}).items() if v.get("site")},
            "members": {name: {t["team"] for t in rows} for name, rows in (report.get("conference_standings") or {}).items()}}


def entry_of(evidence: dict, game: dict, where: dict) -> str | None:
    if evidence.get("upstream"):
        return "entry:" + evidence["upstream"]
    family = evidence.get("family") or ""
    if family in where["schools"]:
        return "entry:" + where["schools"][family]
    if family in where["conferences"]:
        members = where["members"].get(where["conferences"][family], set())
        mine = [t for t in (game.get("home"), game.get("away")) if t in members]
        return "entry:" + mine[0] if len(mine) == 1 else None
    return family or None


def entries(row: dict, game: dict, where: dict) -> list:
    """Independent original entries among a row's vetted official final reports."""
    keys = {entry_of(e, game, where) for e in row.get("evidence") or []
            if isinstance(e, dict) and e.get("official_final") is True and e.get("vetted") is True}
    return sorted(k for k in keys if k)


def _latest_official(state: dict, game_id) -> dict | None:
    rows = [h["observation"] for h in state.get("history", [])
            if not h.get("authoritative") and str(h["observation"].get("game_id")) == str(game_id)]
    return rows[-1] if rows else None


def review(state: dict | None, schedule: list, where: dict, now: str) -> dict | None:
    if not state:
        return state
    out = copy.deepcopy(state)
    games = {str(g["game_id"]): g for g in schedule}
    log = []
    for event in out.get("events", []):
        gid = str(event.get("game_id"))
        game = games.get(gid, event)
        row = _latest_official(out, gid)
        if row is None:
            continue
        keys = entries(row, game, where)
        same = (row.get("home_score"), row.get("away_score")) == (event.get("home_score"), event.get("away_score"))
        awaiting = (event.get("reconciliation") or {}).get("status") == "awaiting_cfbd_statistics"
        if event.get("verified_by") == INDEPENDENT and awaiting and len(keys) < 2:
            record = {"game_id": event["game_id"], "decision": "withdrawn", "reviewed_at": now, "entries": keys,
                      "publishers": (event.get("score_confirmation") or {}).get("publishers", []),
                      "reason": "the publishers carry one original entry (a school and its conference's copy of it)"}
            for key in ("verified_by", "score_confirmation", "reconciliation"):
                event.pop(key, None)
            event.update(status="provisional", model_ingestion_allowed=False, verified_at=None,
                         independence_review=record)
        elif (event.get("status") == "provisional" and not event.get("model_ingestion_allowed")
              and not event.get("score_confirmation") and same and len(keys) >= 2
              and row.get("confirmation_tier") == "two_source" and not row.get("conflicts")
              and not (event.get("independence_review") or {}).get("decision") == "withdrawn"):
            record = {"game_id": event["game_id"], "decision": "verified_from_stored_evidence", "reviewed_at": now,
                      "entries": keys, "observed_at": row["observed_at"]}
            event.update(status="confirmed", verified_by=INDEPENDENT, verified_at=row["observed_at"],
                         model_ingestion_allowed=True, statistics_verified=False,
                         score_confirmation={"tier": INDEPENDENT, "entries": keys, "confirmed_at": row["observed_at"],
                                             "basis": "stored_evidence", "applied_at": now,
                                             "publishers": sorted({e.get("family") for e in row.get("evidence", [])
                                                                   if e.get("official_final")})},
                         reconciliation={"status": "awaiting_cfbd_statistics"}, independence_review=record)
        else:
            continue
        log.append(record)
    if log:
        out["independence_reviews"] = out.get("independence_reviews", []) + log
        out["revision"] = out.get("revision", 0) + 1
    return out
