"""Owner-approved bounded NFL draft acquisition (Stage 2 directive item 24, approved 2026-12-11).

  python -m cfa_knowledge.draft_acquisition plan                       # list the approved calls (no network)
  CFBD_API_KEY=... python -m cfa_knowledge.draft_acquisition acquire --out data/knowledge/acquired/draft [--store DIR]

Scope (data/knowledge/draft-request.json is the approval record): CollegeFootballData /draft/picks for draft years
2014-2026 (13 calls) plus /draft/positions (1 call): 14 calls, within the approved "about 15".

Permissions (CFBD Terms of Use, effective 2026-08-12, read 2026-12-11): private caching, storage and retention of API
responses is permitted (section 4); independently created analyses and other Derived Outputs may be published
(section 4); API Data may not be redistributed as a dataset, feed or mirror (section 5); no rights to player names or
likenesses are granted (section 8). Therefore raw responses (which name players) go only to the private snapshot
store outside this public repository, or are hashed and discarded; the repository receives program-level aggregate
counts only. No player name, athlete identifier, hometown, measurement or individual grade leaves this module.

Small-cell rule: per-draft-year counts are published by round band only (round 1, rounds 2-3, rounds 4-7); position
groups are published only as totals over the whole 2014-2026 window, so a published cell describes a program's
output, not one person's draft outcome.

Interpretation limit: draft counts measure professional selection, which reflects recruiting, roster size, scheme,
exposure and opportunity as well as development. They are not evidence of individual player development
effectiveness and are filed with that limitation.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
API = "https://api.collegefootballdata.com"
REQUEST = ROOT / "data/knowledge/draft-request.json"
MIN_REMAINING = 300
DRAFT_YEARS = range(2014, 2027)
LIMITATION = ("Program-level counts of NFL draft selections. Selection reflects recruiting, roster size, scheme, "
              "exposure and opportunity as well as development; counts are not evidence of individual player "
              "development effectiveness, and no individual player record is published.")
# Fields a derived file may contain; anything person-level is excluded by construction (allow-list, not deny-list).
ROUND_BANDS = (("round_1", 1, 1), ("rounds_2_3", 2, 3), ("rounds_4_7", 4, 7))
POSITION_GROUPS = {
    "QB": "quarterback", "RB": "running back", "FB": "running back", "WR": "receiver", "TE": "tight end",
    "OT": "offensive line", "T": "offensive line", "OG": "offensive line", "G": "offensive line", "C": "offensive line",
    "OL": "offensive line", "IOL": "offensive line",
    "DE": "defensive line", "DT": "defensive line", "DL": "defensive line", "NT": "defensive line", "EDGE": "defensive line",
    "LB": "linebacker", "ILB": "linebacker", "OLB": "linebacker", "MLB": "linebacker",
    "CB": "defensive back", "S": "defensive back", "FS": "defensive back", "SS": "defensive back", "DB": "defensive back",
    "SAF": "defensive back", "K": "specialist", "P": "specialist", "LS": "specialist", "PK": "specialist",
}


def plan():
    return [("picks", y, f"/draft/picks?year={y}") for y in DRAFT_YEARS] + [("positions", None, "/draft/positions")]


def _group(position):
    return POSITION_GROUPS.get(str(position or "").upper().strip(), "other or unlisted")


def _band(rnd):
    for name, lo, hi in ROUND_BANDS:
        if isinstance(rnd, int) and lo <= rnd <= hi:
            return name
    return None


def derive_year(rows):
    """{college: {"total", "round_1", "rounds_2_3", "rounds_4_7", "conference"}} for one draft year."""
    out = defaultdict(lambda: {"total": 0, **{b[0]: 0 for b in ROUND_BANDS}, "conference": None})
    for r in rows or []:
        college = r.get("collegeTeam")
        if not college:
            continue
        row = out[college]
        row["total"] += 1
        band = _band(r.get("round"))
        if band:
            row[band] += 1
        row["conference"] = row["conference"] or r.get("collegeConference")
    return {k: v for k, v in sorted(out.items())}


def derive_positions(by_year_rows):
    """{college: {position group: count}} over the whole window (small-cell rule)."""
    out = defaultdict(Counter)
    for rows in by_year_rows.values():
        for r in rows or []:
            if r.get("collegeTeam"):
                out[r["collegeTeam"]][_group(r.get("position"))] += 1
    return {k: dict(sorted(v.items())) for k, v in sorted(out.items())}


def acquire(fetch, out_dir, store=None, now=None):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    if store:
        store = Path(store).resolve()
        if store == ROOT or ROOT in store.parents:
            raise ValueError("raw responses must be stored outside the repository (private snapshot store)")
        store.mkdir(parents=True, exist_ok=True)
    receipt = {"schema": "cfa-draft-acquisition/1", "approval": json.loads(REQUEST.read_text()) if REQUEST.exists() else None,
               "source": "CollegeFootballData API (api.collegefootballdata.com)",
               "terms": "CFBD Terms of Use effective 2026-08-12: sections 4 (private retention, derived outputs), 5, 8",
               "started_at": (now or datetime.now(timezone.utc)).isoformat(timespec="seconds"),
               "raw_retained": "private snapshot store" if store else "not retained (hash only)", "calls": []}
    rows_by_year = {}
    for kind, year, path in plan():
        entry = {"kind": kind, "year": year, "endpoint": path.split("?")[0], "query": path.partition("?")[2]}
        try:
            rows = fetch(path)
        except Exception as error:  # noqa: BLE001 - recorded, never estimated
            entry.update(status="failed", error=f"{type(error).__name__}: {str(error)[:160]}")
            receipt["calls"].append(entry)
            continue
        raw = json.dumps(rows, sort_keys=True).encode()
        entry.update(status="ok", rows=len(rows) if isinstance(rows, list) else None,
                     raw_sha256=hashlib.sha256(raw).hexdigest(),
                     retrieved_at=datetime.now(timezone.utc).isoformat(timespec="seconds"))
        if store:
            (store / f"draft-{kind}-{year or 'all'}.json.gz").write_bytes(gzip.compress(raw, mtime=0))
        if kind == "picks":
            rows_by_year[year] = rows
        receipt["calls"].append(entry)
    files = []
    for year, rows in sorted(rows_by_year.items()):
        name = f"draft-{year}.json"
        doc = {"kind": "draft_production", "draft_year": year, "scope": "program-level aggregate counts",
               "limitation": LIMITATION, "picks": sum(1 for r in rows or [] if r.get("collegeTeam")),
               "programs": derive_year(rows)}
        (out_dir / name).write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n")
        files.append(name)
    if rows_by_year:
        doc = {"kind": "draft_position_groups", "draft_years": sorted(rows_by_year), "limitation": LIMITATION,
               "scope": "program-level position-group totals over the whole window", "programs": derive_positions(rows_by_year)}
        (out_dir / "draft-position-groups.json").write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n")
        files.append("draft-position-groups.json")
    receipt["files"] = sorted(files)
    receipt["ok_calls"] = sum(c["status"] == "ok" for c in receipt["calls"])
    receipt["failed_calls"] = sum(c["status"] == "failed" for c in receipt["calls"])
    (out_dir / "receipt.json").write_text(json.dumps(receipt, indent=1, sort_keys=True) + "\n")
    return receipt


def program_study(folder, early=range(2014, 2020), late=range(2020, 2027)):
    """Aggregate professional-outcome study over the acquired files: per program, selections per draft year in an early
    and a late window, round-1 share, and the change between windows. Descriptive only (see LIMITATION)."""
    folder = Path(folder)
    years = {}
    for path in sorted(folder.glob("draft-20*.json")):
        doc = json.loads(path.read_text())
        years[doc["draft_year"]] = doc["programs"]
    if not years:
        return {"status": "not acquired", "limitation": LIMITATION}
    programs = sorted({p for rows in years.values() for p in rows})
    out = {}
    for p in programs:
        def per_year(window):
            have = [y for y in window if y in years]
            return round(sum(years[y].get(p, {}).get("total", 0) for y in have) / len(have), 2) if have else None
        total = sum(rows.get(p, {}).get("total", 0) for rows in years.values())
        first = sum(rows.get(p, {}).get("round_1", 0) for rows in years.values())
        e, l = per_year(early), per_year(late)
        out[p] = {"selections": total, "round_1": first, "round_1_share": round(first / total, 3) if total else None,
                  "per_year_early": e, "per_year_late": l,
                  "change_per_year": round(l - e, 2) if e is not None and l is not None else None}
    missing = [y for y in DRAFT_YEARS if y not in years]
    return {"status": "computed", "draft_years": sorted(years), "missing_years": missing,
            "windows": {"early": [early.start, early.stop - 1], "late": [late.start, late.stop - 1]},
            "programs": out, "limitation": LIMITATION,
            "design": "descriptive program-level counts; no adjustment for recruiting, roster size or opportunity, so no "
                      "causal or development-effectiveness conclusion is drawn"}


def main(argv=None):
    ap = argparse.ArgumentParser(prog="cfa_knowledge.draft_acquisition")
    ap.add_argument("command", choices=["plan", "acquire"])
    ap.add_argument("--out", default="data/knowledge/acquired/draft")
    ap.add_argument("--store")
    a = ap.parse_args(argv)
    if a.command == "plan":
        print(json.dumps({"calls": len(plan()), "plan": plan()}, indent=1))
        return 0
    key = os.environ.get("CFBD_API_KEY")
    if not key:
        print("CFBD_API_KEY is not configured; nothing acquired")
        return 1
    from urllib.request import Request
    from cfb_analytics import quota_client
    headers = {"Authorization": f"Bearer {key}", "Accept": "application/json"}
    info = quota_client.read_info(headers)
    remaining = info.get("remainingCalls")
    print(json.dumps({"remaining_before": remaining, "reset_at": info.get("resetAt"), "planned_calls": len(plan())}))
    if not isinstance(remaining, int) or remaining < MIN_REMAINING + len(plan()):
        print(f"withheld: remaining quota {remaining} is below the reserve {MIN_REMAINING} plus {len(plan())} planned calls")
        return 1

    def fetch(path):
        with quota_client.urlopen(Request(API + path, headers=headers), timeout=90) as resp:
            return json.loads(resp.read())
    receipt = acquire(fetch, a.out, a.store)
    print(json.dumps({k: receipt[k] for k in ("ok_calls", "failed_calls")}))
    return 0 if receipt["ok_calls"] else 1


if __name__ == "__main__":
    sys.exit(main())
