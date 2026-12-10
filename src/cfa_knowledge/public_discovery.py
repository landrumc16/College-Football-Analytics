"""Approved public discovery (DR-11, tenth pass): a dormant, owner-triggered workflow that reads named public pages.

The loop: identify gaps (discovery.agenda) -> an owner-approved request names pages for those gaps -> each page is checked
against the source list (host approved, path permitted, caps) -> fetched with V10's poll_sources.Fetcher (robots.txt read
first and obeyed, crawl delay at least 3 s per site, identifying user agent, 30 s timeout, 3 MB cap) -> only reference
metadata is kept (title, description, dates, headings, length, SHA-256), never the page text -> each reference is
validated -> filed as a candidate -> connected to library concepts and FBS programs -> turned into research opportunities.

What stays manual: writing knowledge entries in our own words from a retrieved page and choosing their status. A retrieved
page becomes knowledge only through a reviewed discovery batch that passes discovery.check_batch.

Dormant by design. A run needs all three: the repository variable PUBLIC_DISCOVERY_ENABLED set to "true" (no workflow or
file in this repository sets it), an approval record with approved=true naming the owner and the pages, and each page's
host marked "approved" in the source list (every host is "proposed" until the owner reviews its terms).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

from . import discovery

ROOT = Path(__file__).resolve().parents[2]
SOURCES = ROOT / "data/knowledge/public/discovery-sources.json"
REQUEST = ROOT / "data/knowledge/public/discovery-request.json"
CANDIDATES = ROOT / "data/knowledge/public/candidates"
ENABLE_VARIABLE = "PUBLIC_DISCOVERY_ENABLED"
MAX_PAGES = 25                  # per run, whatever the request asks for
MAX_PER_HOST = 10               # per run
SAFEGUARDS = [
    "runs only on an owner-committed approval record and the PUBLIC_DISCOVERY_ENABLED repository variable; never on a schedule",
    "only hosts the owner marked approved after reading their terms; only the listed path prefixes",
    "robots.txt is read before the first request to a site; an unreadable or disallowing robots.txt stops that page",
    "at least 3 seconds (or the site's crawl delay) between requests to one site; one request per page; no retries",
    f"at most {MAX_PAGES} pages per run and {MAX_PER_HOST} per host",
    "no logins, cookies, paywalls, forms, search pages or API keys; https only",
    "page text is discarded; only title, description, dates, headings, length and a SHA-256 are kept",
    "no person-level records: player, recruit and roster pages are refused by path",
    "nothing becomes knowledge until a reviewer writes it in our own words and the batch passes discovery.check_batch",
]
# Pages about individual people are outside the public-knowledge tier ("Do not acquire restricted person-level information").
# Per-host source-use record (owner decision DR-11, 2026-12-10): approved hosts carry what their terms permit.
USE_KEYS = {"automated_fetch", "manual_study", "citation", "reproduction"}
VERIFICATION = {"terms_summarized", "pending"}
PERSON_PATHS = re.compile(r"/(roster|rosters|player|players|recruit|recruits|recruiting/player|bio|bios|people|athlete)s?(/|$)",
                          re.IGNORECASE)


# ---------------------------------------------------------------- source list and approval
def load(path):
    return json.loads(Path(path).read_bytes())


def enabled(env=None):
    return (env if env is not None else os.environ).get(ENABLE_VARIABLE) == "true"


def check_sources(sources):
    """Problems with the source list itself (an empty list means it is well formed)."""
    problems, seen = [], set()
    for s in sources.get("hosts", []):
        host = s.get("host", "")
        if host in seen:
            problems.append(f"{host}: listed twice")
        seen.add(host)
        if any(host == h or host.endswith("." + h) for h in discovery.BLOCKED_HOSTS):
            problems.append(f"{host}: not used (owner decision)")
        if s.get("status") not in {"proposed", "approved", "excluded"}:
            problems.append(f"{host}: status must be proposed, approved or excluded")
        if s.get("restriction") not in discovery.RESTRICTIONS:
            problems.append(f"{host}: restriction must be one of {sorted(discovery.RESTRICTIONS)}")
        if s.get("status") == "approved" and not (s.get("terms_reviewed") and s.get("approved_by")):
            problems.append(f"{host}: approval needs terms_reviewed (date) and approved_by")
        use = s.get("use")
        if s.get("status") == "approved" and (not isinstance(use, dict) or set(use) != USE_KEYS
                                              or not all(isinstance(v, bool) for v in use.values())):
            problems.append(f"{host}: approval needs a use record with exactly {sorted(USE_KEYS)} (true or false)")
        elif s.get("status") == "approved" and use["reproduction"]:
            problems.append(f"{host}: reproduction or redistribution of source text is never permitted")
        elif s.get("status") == "approved" and s.get("verification") not in VERIFICATION:
            problems.append(f"{host}: verification must be one of {sorted(VERIFICATION)}")
        elif s.get("status") == "approved" and s.get("verification") == "pending" and (use["automated_fetch"] or use["manual_study"]):
            problems.append(f"{host}: no use is permitted until its terms are verified")
        if not s.get("paths"):
            problems.append(f"{host}: needs at least one permitted path prefix")
    return problems


def plan(request, sources):
    """Split the requested pages into those that may be fetched and those refused, with reasons. Fetches nothing."""
    if not request.get("approved") or not request.get("approved_by") or not request.get("approved_at"):
        return [], [{"url": p.get("url"), "reason": "request is not approved by the owner"} for p in request.get("pages", [])]
    hosts = {s["host"]: s for s in sources.get("hosts", [])}
    allowed, refused, per_host = [], [], {}
    limit = min(int(request.get("max_pages", MAX_PAGES)), MAX_PAGES)
    for page in request.get("pages", []):
        url = page.get("url", "")
        parts = urlsplit(url)
        source = hosts.get(parts.hostname or "")
        reason = None
        if parts.scheme != "https":
            reason = "https only"
        elif parts.query or parts.username or parts.password:
            reason = "no query strings or credentials (search pages and forms are not fetched)"
        elif any((parts.hostname or "") == h or (parts.hostname or "").endswith("." + h) for h in discovery.BLOCKED_HOSTS):
            reason = "host not used (owner decision)"
        elif source is None:
            reason = "host is not in the source list"
        elif source["status"] != "approved":
            reason = f"host is {source['status']}, not approved"
        elif not (source.get("use") or {}).get("automated_fetch"):
            reason = "host's terms do not permit automated retrieval (manual study only, or terms not yet verified)"
        elif not any(parts.path.startswith(p) for p in source["paths"]):
            reason = "path is outside the host's permitted prefixes"
        elif PERSON_PATHS.search(parts.path):
            reason = "person-level page (rosters, players, recruits, bios) is not acquired"
        elif not page.get("gap"):
            reason = "each page must name the gap it serves"
        elif len(allowed) >= limit:
            reason = f"run limit of {limit} pages reached"
        elif per_host.get(parts.hostname, 0) >= MAX_PER_HOST:
            reason = f"host limit of {MAX_PER_HOST} pages reached"
        elif url in {a["url"] for a in allowed}:
            reason = "listed twice"
        if reason:
            refused.append({"url": url, "reason": reason})
            continue
        per_host[parts.hostname] = per_host.get(parts.hostname, 0) + 1
        allowed.append({**page, "host": parts.hostname, "publisher": source["publisher"],
                        "restriction": source["restriction"]})
    return allowed, refused


# ---------------------------------------------------------------- reference metadata (page text is never kept)
class _Meta(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title, self.meta, self.headings, self._in = "", {}, [], None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "meta":
            key = (a.get("property") or a.get("name") or "").lower()
            if key in {"description", "og:description", "og:title", "article:published_time", "article:modified_time",
                       "date", "dc.date", "last-modified"} and a.get("content"):
                self.meta.setdefault(key, a["content"].strip())
        elif tag in {"title", "h1", "h2"}:
            self._in, self._text = tag, ""

    def handle_data(self, data):
        if self._in:
            self._text += data

    def handle_endtag(self, tag):
        if tag == self._in:
            text = " ".join(self._text.split())
            if tag == "title":
                self.title = self.title or text
            elif text and len(self.headings) < 12:
                self.headings.append(text[:120])
            self._in = None


def reference(page, html, accessed):
    """The metadata kept for one fetched page: enough to cite and review it, never its text."""
    m = _Meta()
    m.feed(html)
    title = (m.meta.get("og:title") or m.title or "").strip()[:200]
    description = (m.meta.get("description") or m.meta.get("og:description") or "")[:300]
    published = next((m.meta[k][:25] for k in ("article:published_time", "dc.date", "date") if k in m.meta), None)
    return {"url": page["url"], "gap": page["gap"], "host": page["host"], "publisher": page["publisher"],
            "restriction": page["restriction"], "purpose": page.get("purpose", ""), "title": title,
            "description": description, "published": published,
            "modified": m.meta.get("article:modified_time", m.meta.get("last-modified")), "headings": m.headings,
            "characters": len(html), "sha256": hashlib.sha256(html.encode("utf-8", "replace")).hexdigest(),
            "accessed": accessed}


def validate(ref):
    """Problems with one retrieved reference. A reference with problems is recorded but not filed for review."""
    problems = []
    if not ref["title"]:
        problems.append("page has no title")
    if ref["characters"] < 500:
        problems.append("page is nearly empty (possibly a block or error page)")
    if discovery.QUOTED.search(ref["description"]):
        problems.append("description carries a long quotation; summarize instead")
    lowered = (ref["title"] + " " + ref["description"]).lower()
    if any(w in lowered for w in ("access denied", "page not found", "sign in", "subscribe to continue", "captcha")):
        problems.append("looks like an error, login or paywall page")
    return problems


# ---------------------------------------------------------------- connection and opportunities
def connect(refs, concepts, organizations, items):
    """Link each reference to library concepts, FBS programs and the gap it was requested for."""
    shaped = {"entries": [{"id": r["url"], "title": r["title"], "knowledge": " ".join([r["description"], *r["headings"]])}
                          for r in refs]}
    links = {link["entry"]: link for link in discovery.connect(shaped, concepts, organizations)}
    gaps = {i["id"]: i for i in items}
    for r in refs:
        hit = links.get(r["url"], {})
        r["concepts"], r["programs"] = hit.get("concepts", []), hit.get("programs", [])
        r["gap_known"] = r["gap"] in gaps
    return refs


def opportunities(refs, refused, failures, items):
    """Research opportunities produced by the run: pages to review into entries, and gaps still unanswered."""
    out = [{"id": "review/" + hashlib.sha1(r["url"].encode()).hexdigest()[:12], "kind": "review page",
            "question": f"Review '{r['title'][:90]}' ({r['publisher']}) for {r['gap']} and write any entry in our own words.",
            "gap": r["gap"], "url": r["url"], "concepts": r["concepts"], "programs": r["programs"]}
           for r in refs if not r["problems"]]
    answered = {r["gap"] for r in refs if not r["problems"]}
    requested = {r["gap"] for r in refs} | {f.get("gap") for f in failures}
    for gap in sorted(g for g in requested - answered if g):
        question = next((i["question"] for i in items if i["id"] == gap), gap)
        out.append({"id": "unanswered/" + gap, "kind": "gap still open", "gap": gap,
                    "question": f"No usable page was retrieved for: {question}"})
    return out


# ---------------------------------------------------------------- run
def run(request, sources, fetch, concepts, organizations, items, now=None):
    """One approved run. `fetch(url)` returns page text or raises (PermissionError for robots refusals)."""
    accessed = (now or datetime.now(timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ")
    allowed, refused = plan(request, sources)
    refs, failures = [], []
    for page in allowed:
        try:
            html = fetch(page["url"])
        except PermissionError as exc:
            failures.append({"url": page["url"], "gap": page["gap"], "reason": f"robots.txt: {exc}"})
            continue
        except Exception as exc:          # recorded, never retried in the same run
            failures.append({"url": page["url"], "gap": page["gap"], "reason": f"{type(exc).__name__}: {str(exc)[:160]}"})
            continue
        ref = reference(page, html, accessed)
        ref["problems"] = validate(ref)
        refs.append(ref)
    connect(refs, concepts, organizations, items)
    return {"schema": "cfa-public-discovery-candidates/1", "run": request.get("run") or accessed, "decision": "DR-11",
            "accessed": accessed, "approved_by": request.get("approved_by"), "approved_at": request.get("approved_at"),
            "requested": len(request.get("pages", [])), "fetched": len(refs), "refused": refused, "failures": failures,
            "references": refs, "opportunities": opportunities(refs, refused, failures, items), "safeguards": SAFEGUARDS,
            "status": "candidates awaiting review; nothing here is knowledge until a reviewed batch is merged"}


def file_candidates(imp, directory=CANDIDATES):
    """File each candidate run as a receipt and its opportunities as research-queue items."""
    from .identity import cfa_id
    from .research_cycle import _put
    count = 0
    for path in sorted(Path(directory).glob("*.json")) if Path(directory).exists() else []:
        run_ = json.loads(path.read_bytes())
        ev = imp.evidence(path, f"Approved public discovery run {run_['run']}")
        _put(imp, {"record_id": cfa_id("run_receipt", "approved-discovery/" + run_["run"]), "kind": "run_receipt",
                   "title": f"Approved public discovery run {run_['run']}: {run_['fetched']} of {run_['requested']} pages",
                   "source_ids": ["cfa-research"],
                   "payload": {k: run_[k] for k in ("run", "decision", "accessed", "approved_by", "requested", "fetched",
                                                    "refused", "failures", "status")},
                   "facets": {"subject": ["public knowledge", "discovery", "run-receipt"]}, "epistemic": "derived_statistic",
                   "verification": "registered", "provenance": "observed", "links": [imp.link("documents", ev)]})
        for o in run_["opportunities"]:
            _put(imp, {"record_id": cfa_id("research_queue", f"approved-discovery/{run_['run']}/{o['id']}"),
                       "kind": "research_queue", "title": o["question"][:140], "source_ids": ["cfa-research"],
                       "payload": {**o, "loop": "gap -> approved discovery -> review -> learning"},
                       "facets": {"subject": ["research", "public knowledge", "approved discovery"]},
                       "epistemic": "unresolved_question", "verification": "provisional", "provenance": "derived"})
            count += 1
    return count


def status(sources=None, request=None, env=None):
    sources = sources if sources is not None else load(SOURCES)
    request = request if request is not None else load(REQUEST)
    hosts = sources.get("hosts", [])
    return {"enabled_variable": enabled(env), "request_approved": bool(request.get("approved")),
            "pages_requested": len(request.get("pages", [])),
            "hosts": {s: sum(1 for h in hosts if h["status"] == s) for s in ("proposed", "approved", "excluded")},
            "source_list_problems": check_sources(sources), "dormant": not (enabled(env) and request.get("approved")
                                                                            and any(h["status"] == "approved" for h in hosts))}


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="Approved public discovery (DR-11). Dormant unless explicitly enabled.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    sub.add_parser("plan")
    r = sub.add_parser("run")
    r.add_argument("--out", default=str(CANDIDATES))
    args = ap.parse_args(argv)
    sources, request = load(SOURCES), load(REQUEST)
    if args.cmd == "status":
        print(json.dumps(status(sources, request), indent=1))
        return 0
    if check_sources(sources):
        print("\n".join(check_sources(sources)))
        return 1
    allowed, refused = plan(request, sources)
    if args.cmd == "plan":
        print(json.dumps({"allowed": allowed, "refused": refused}, indent=1))
        return 0
    if not enabled():
        print(f"Refusing to run: repository variable {ENABLE_VARIABLE} is not 'true' (dormant).")
        return 1
    if not allowed:
        print("Nothing to fetch: " + "; ".join(sorted({x["reason"] for x in refused})) if refused else "Nothing requested.")
        return 1
    from cfb_analytics.poll_sources import Fetcher
    concepts = load(ROOT / "data/knowledge/football-concepts.json")
    organizations = load(ROOT / "data/knowledge/organizations.json")["organizations"]
    from .seventh_studies import PRINCIPLES
    data = discovery.load_all()
    items = discovery.agenda(data, concepts, PRINCIPLES)
    result = run(request, sources, Fetcher(pause=3).get, concepts, organizations, items)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{re.sub(r'[^0-9A-Za-z-]', '-', result['run'])}.json").write_text(json.dumps(result, indent=1) + "\n")
    print(f"Fetched {result['fetched']} of {result['requested']} pages; {len(result['refused'])} refused; "
          f"{len(result['failures'])} failed; {len(result['opportunities'])} research opportunities.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
