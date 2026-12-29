"""Audience research: rank FBS football brands by English Wikipedia pageviews (Wikimedia Pageviews API, CC0).

Pageviews of each program's football article are a public, free, comparable measure of online interest. They are
an attention proxy, not a census of fans: they favour programs in the news, count readers worldwide, and exclude
interest that never reaches Wikipedia. Automated agents are excluded (agent=user).

  python -m cfb_journal.audience collect            fetch 12 months for every 2026 FBS program (network)
  python -m cfb_journal.audience rank FILE           print the ranking from a collected file

Run by the dispatch-only workflow journal-audience.yml (GitHub Actions; no schedule). One request per program.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import statistics
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TITLES = ROOT / "research/journal/audience/wikipedia-titles.json"
OUT = ROOT / "research/journal/audience/wikipedia-pageviews.json"
API = "https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/en.wikipedia/all-access/user/{}/monthly/{}/{}"
# Wikimedia's API policy asks for an identifying User-Agent; this names the public project, no person.
AGENT = "CollegeFootballAnalytics-Journal/1.0 (https://github.com/landrumc16/College-Football-Analytics)"
START, END = "2025120100", "2026113000"
IN_SEASON = ("202609", "202610", "202611")          # September-November
OFF_SEASON = ("202602", "202603", "202604", "202605", "202606")


def fetch(title, opener=urllib.request.urlopen):
    url = API.format(urllib.parse.quote(title.replace(" ", "_"), safe=""), START, END)
    request = urllib.request.Request(url, headers={"User-Agent": AGENT})
    try:
        with opener(request, timeout=30) as response:
            body = response.read()
    except urllib.error.HTTPError as error:
        return {"url": url, "status": error.code, "months": None}
    items = json.loads(body)["items"]
    return {"url": url, "status": 200, "sha256": hashlib.sha256(body).hexdigest(),
            "months": {i["timestamp"][:6]: i["views"] for i in items}}


def collect(opener=urllib.request.urlopen, pause=0.2):
    titles = json.loads(TITLES.read_text())["titles"]
    rows = {}
    for school, title in sorted(titles.items()):
        rows[school] = dict(fetch(title, opener), title=title)
        time.sleep(pause)
    return {"source": "Wikimedia Foundation, Pageviews API (en.wikipedia, all-access, agent=user, monthly), CC0",
            "window": [START[:8], END[:8]], "retrieved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "user_agent": AGENT, "programs": rows}


def rank(doc):
    """Programs by 12-month pageviews, with in-season and off-season shares. Missing data stays missing."""
    table = []
    for school, row in doc["programs"].items():
        months = row.get("months")
        if not months:
            table.append({"school": school, "total": None, "status": row.get("status")})
            continue
        season = sum(months.get(m, 0) for m in IN_SEASON)
        off = statistics.mean(months.get(m, 0) for m in OFF_SEASON)
        table.append({"school": school, "total": sum(months.values()), "in_season": season,
                      "offseason_monthly": round(off), "months": len(months)})
    known = sorted((r for r in table if r["total"] is not None), key=lambda r: -r["total"])
    for n, r in enumerate(known, 1):
        r["rank"] = n
    return known + [r for r in table if r["total"] is None]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=["collect", "rank"])
    ap.add_argument("file", nargs="?", type=Path, default=OUT)
    args = ap.parse_args(argv)
    if args.action == "collect":
        doc = collect()
        args.file.write_text(json.dumps(doc, indent=1) + "\n")
        missing = [s for s, r in doc["programs"].items() if not r["months"]]
        print(json.dumps({"programs": len(doc["programs"]), "missing": missing}))
        return 0
    for r in rank(json.loads(args.file.read_text())):
        print(f'{r.get("rank", "-")}\t{r["school"]}\t{r["total"]}\t{r.get("in_season")}\t{r.get("offseason_monthly")}')
    return 0


if __name__ == "__main__":
    sys.exit(main())
