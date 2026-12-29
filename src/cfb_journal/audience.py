"""Audience research: rank FBS football brands by English Wikipedia pageviews (Wikimedia Pageviews API, CC0).

Pageviews of each program's football article are a public, free, comparable measure of online interest. They are
an attention proxy, not a census of fans: they favour programs in the news, count readers worldwide, and exclude
interest that never reaches Wikipedia. Automated agents are excluded (agent=user).

  python -m cfb_journal.audience collect            fetch 12 months for every 2026 FBS program (network)
  python -m cfb_journal.audience rank FILE           print the ranking from a collected file
  python -m cfb_journal.audience history             fetch monthly pageviews (2015-07 on) and article edits by
                                                     registered and anonymous users (2016 on) for every program
  python -m cfb_journal.audience durability FILE     sustained-versus-temporary analysis of a history file
  python -m cfb_journal.audience clickstream MONTHS  search-engine arrivals and reader paths from the Wikimedia
                                                     clickstream dumps (e.g. 2026-11,2026-06)

History separates a standing audience from a passing one: a brand whose yearly rank holds for a decade is not the same
asset as one whose views arrived with a single postseason. Article edits measure a different thing, the size of the
community that keeps a program's record up to date, which is the closest free, permitted proxy for fan engagement.
Both come from the same Wikimedia metrics API as the pageviews (CC0, no account).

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


HISTORY_OUT = ROOT / "research/journal/audience/wikipedia-history.json"
EDITS_API = "https://wikimedia.org/api/rest_v1/metrics/edits/per-page/en.wikipedia/{}/{}/monthly/{}/{}"
HISTORY_START, HISTORY_END = "2015070100", "2026113000"     # pageview data begins July 2015
YEARS = tuple(str(y) for y in range(2016, 2026))           # complete calendar years


def _get(url, opener, attempts=4, backoff=5.0):
    """One GET; rate-limited (429) and server errors are retried with growing pauses, others returned as-is."""
    request = urllib.request.Request(url, headers={"User-Agent": AGENT})
    for attempt in range(attempts):
        try:
            with opener(request, timeout=30) as response:
                return 200, response.read()
        except urllib.error.HTTPError as error:
            if error.code != 429 and error.code < 500 or attempt == attempts - 1:
                return error.code, None
            time.sleep(backoff * (attempt + 1))
    return None, None


def fetch(title, opener=urllib.request.urlopen, start=START, end=END):
    url = API.format(urllib.parse.quote(title.replace(" ", "_"), safe=""), start, end)
    request = urllib.request.Request(url, headers={"User-Agent": AGENT})
    try:
        with opener(request, timeout=30) as response:
            body = response.read()
    except urllib.error.HTTPError as error:
        return {"url": url, "status": error.code, "months": None}
    items = json.loads(body)["items"]
    return {"url": url, "status": 200, "sha256": hashlib.sha256(body).hexdigest(),
            "months": {i["timestamp"][:6]: i["views"] for i in items}}


def fetch_edits(title, opener=urllib.request.urlopen):
    """Monthly edits to the article by non-bot editors (registered users and anonymous), 2016 on."""
    page = urllib.parse.quote(title.replace(" ", "_"), safe="")
    months = {}
    for editor in ("user", "anonymous"):
        status, body = _get(EDITS_API.format(page, editor, "2016010100", HISTORY_END), opener)
        if status != 200:
            print(f"edits {title} {editor}: HTTP {status}", file=sys.stderr)
            return {"status": status, "months": None}
        for result in json.loads(body)["items"][0]["results"]:
            key = result["timestamp"][:7].replace("-", "")
            months[key] = months.get(key, 0) + result["edits"]
    return {"status": 200, "months": months}


def history(opener=urllib.request.urlopen, pause=0.2):
    titles = json.loads(TITLES.read_text())["titles"]
    rows = {}
    for school, title in sorted(titles.items()):
        views = fetch(title, opener, HISTORY_START, HISTORY_END)
        rows[school] = {"title": title, "views": views, "edits": fetch_edits(title, opener)}
        time.sleep(pause * 5)
    return {"source": "Wikimedia Foundation, Pageviews API and Edits API (en.wikipedia; pageviews all-access, "
                      "agent=user; edits by registered and anonymous editors, bots excluded), CC0",
            "window": [HISTORY_START[:8], HISTORY_END[:8]],
            "retrieved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "user_agent": AGENT,
            "caveat": "An article renamed during the window may count only views under its current title.",
            "programs": rows}


CLICKSTREAM = "https://dumps.wikimedia.org/other/clickstream/{m}/clickstream-enwiki-{m}.tsv.gz"


def clickstream_counts(lines, titles):
    """From clickstream rows (prev, curr, type, n), per program article: arrivals by referrer class and the articles
    readers go to next. Wikimedia publishes only pairs seen more than ten times in the month, so small flows are absent.

    other-search is arrivals from external search engines: the only free, permitted measure of search demand found."""
    wanted = {t.replace(" ", "_"): s for s, t in titles.items()}
    out = {s: {"arrivals": {}, "next": {}, "from": {}} for s in titles}
    for line in lines:
        parts = line.rstrip("\n").split("\t")
        if len(parts) != 4:
            continue
        prev, curr, kind, n = parts
        n = int(n)
        if curr in wanted:
            row = out[wanted[curr]]
            key = prev if prev.startswith("other-") else "wikipedia-link"
            row["arrivals"][key] = row["arrivals"].get(key, 0) + n
            if not prev.startswith("other-"):
                row["from"][prev] = n
        if prev in wanted and kind == "link":
            out[wanted[prev]]["next"][curr] = n
    for row in out.values():
        row["arrivals_total"] = sum(row["arrivals"].values())
        row["search_share"] = round(row["arrivals"].get("other-search", 0) / row["arrivals_total"], 3) if row["arrivals_total"] else None
        row["next"] = dict(sorted(row["next"].items(), key=lambda kv: -kv[1])[:15])
        row["from"] = dict(sorted(row["from"].items(), key=lambda kv: -kv[1])[:8])
    return out


def clickstream(months, opener=urllib.request.urlopen):
    import gzip
    import io
    titles = json.loads(TITLES.read_text())["titles"]
    result = {}
    for month in months:
        url = CLICKSTREAM.format(m=month)
        request = urllib.request.Request(url, headers={"User-Agent": AGENT})
        try:
            with opener(request, timeout=120) as response:
                lines = io.TextIOWrapper(gzip.GzipFile(fileobj=response), encoding="utf-8", errors="replace")
                result[month] = {"url": url, "status": 200, "programs": clickstream_counts(lines, titles)}
        except urllib.error.HTTPError as error:
            result[month] = {"url": url, "status": error.code, "programs": None}
    return {"source": "Wikimedia Foundation, English Wikipedia clickstream (monthly, pairs with more than 10 "
                      "transitions), CC0", "retrieved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "months": result}


def _ranks(values):
    known = sorted((s for s, v in values.items() if v is not None), key=lambda s: -values[s])
    return {s: n for n, s in enumerate(known, 1)}


def durability(doc, membership=None):
    """Sustained versus temporary audience, from ten complete years (2016-2025) plus 2026 to date.

    Per program: yearly views and their yearly rank among FBS programs; median rank and the spread between best and
    worst years; the share of all ten years' views that came in the single best year (concentration); recent rank
    (2024-2026 mean) against the earlier median; edits per year (engagement); and the program's share of its 2026
    conference's attention (competition for attention within its own league). Classes are descriptive labels:
      standing      median rank <= 25 and no year outside the top 40
      rising        recent mean rank at least 15 places better than the 2016-2023 median rank
      event_driven  best year holds 25% or more of ten years' views
      fading        recent mean rank at least 15 places worse than the 2016-2023 median rank
      steady        none of the above
    """
    membership = membership or json.loads((ROOT / "research/v8/fbs-membership.json").read_text())["2026"]
    years = YEARS + ("2026",)
    yearly = {}
    for school, row in doc["programs"].items():
        months = (row.get("views") or {}).get("months") or {}
        yearly[school] = {y: (sum(v for m, v in months.items() if m.startswith(y)) if any(m.startswith(y) for m in months)
                              else None) for y in years}
    ranks = {y: _ranks({s: yearly[s][y] for s in yearly}) for y in years}
    out = {}
    for school, row in doc["programs"].items():
        series = [ranks[y].get(school) for y in YEARS]
        known = [r for r in series if r]
        if len(known) < 8:
            out[school] = {"status": "insufficient history", "years_with_data": len(known)}
            continue
        early = statistics.median([ranks[y][school] for y in YEARS[:8] if school in ranks[y]])
        recent = statistics.mean([ranks[y][school] for y in ("2024", "2025", "2026") if school in ranks[y]])
        views = [yearly[school][y] or 0 for y in YEARS]
        best = max(views)
        concentration = best / sum(views) if sum(views) else None
        edits = (row.get("edits") or {}).get("months") or {}
        edits_year = [sum(v for m, v in edits.items() if m.startswith(y)) for y in YEARS] if edits else None
        cls = ("standing" if statistics.median(known) <= 25 and max(known) <= 40 else
               "rising" if recent <= early - 15 else
               "event_driven" if concentration and concentration >= 0.25 else
               "fading" if recent >= early + 15 else "steady")
        out[school] = {"median_rank_2016_2025": statistics.median(known), "best_rank": min(known), "worst_rank": max(known),
                       "early_median_rank_2016_2023": early, "recent_mean_rank_2024_2026": round(recent, 1),
                       "median_annual_views": round(statistics.median(views)), "best_year": YEARS[views.index(best)],
                       "best_year_share": round(concentration, 3) if concentration else None,
                       "median_annual_edits": round(statistics.median(edits_year)) if edits_year else None,
                       "class": cls, "yearly_rank": dict(zip(YEARS, series)) | {"2026": ranks["2026"].get(school)}}
    for school, row in out.items():
        conf = membership.get(school)
        peers = [s for s, c in membership.items() if c == conf and s in yearly]
        total = sum(yearly[s]["2026"] or 0 for s in peers)
        if conf and total:
            row["conference_2026"] = conf
            row["conference_share_2026"] = round((yearly[school]["2026"] or 0) / total, 3)
            row["conference_programs"] = len(peers)
    order = sorted((s for s in out if "median_rank_2016_2025" in out[s]), key=lambda s: out[s]["median_rank_2016_2025"])
    return {"method": durability.__doc__, "programs": {s: out[s] for s in order} |
            {s: out[s] for s in out if s not in order}}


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
    ap.add_argument("action", choices=["collect", "rank", "history", "durability", "clickstream"])
    ap.add_argument("file", nargs="?", type=Path)
    args = ap.parse_args(argv)
    if args.action == "history":
        doc = history()
        (args.file or HISTORY_OUT).write_text(json.dumps(doc, indent=1) + "\n")
        missing = [s for s, r in doc["programs"].items() if not r["views"]["months"] or not r["edits"]["months"]]
        print(json.dumps({"programs": len(doc["programs"]), "missing": missing}))
        # Artifacts cannot be downloaded from every review environment, so the log carries the derived analysis.
        for school, row in durability(doc)["programs"].items():
            print("DURABILITY\t" + json.dumps({"school": school, **row}, separators=(",", ":")))
        return 0
    if args.action == "clickstream":
        doc = clickstream([m.strip() for m in str(args.file).split(",") if m.strip()])
        (ROOT / "research/journal/audience/wikipedia-clickstream.json").write_text(json.dumps(doc, indent=1) + "\n")
        for month, block in doc["months"].items():
            print(json.dumps({"month": month, "status": block["status"]}))
            for school, row in (block["programs"] or {}).items():
                print("CLICKSTREAM\t" + json.dumps({"month": month, "school": school, **row}, separators=(",", ":")))
        return 0
    if args.action == "durability":
        print(json.dumps(durability(json.loads((args.file or HISTORY_OUT).read_text())), indent=1))
        return 0
    args.file = args.file or OUT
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
