"""Continuous public discovery (seventh pass): gaps -> agenda -> discovery batch -> validation -> filing -> connection -> next gaps.

What is automated here: building the discovery agenda (public-knowledge gaps, library concepts still waiting for public
support, principle studies without a public statement, and open Version 10 research-agenda items read from
operations/research-registry.json, never written), validating each discovery batch, merging accepted batches into the
ledger the catalog files, connecting entries to library concepts and FBS programs, testing measurable claims against the
record, and filing the cycle with its next gaps.

What stays manual: reading public web pages and writing each entry in our own words. No paid model or service is used
(the Version 10 AI research adapter stays disabled), and nothing here fetches pages. A discovery run that could not
reach public sites is recorded as an unsuccessful run, never replaced by invented content.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from urllib.parse import urlsplit

from . import public_knowledge as pk

ROOT = Path(__file__).resolve().parents[2]
BATCHES = ROOT / "data/knowledge/public/batches"
RUNS = ROOT / "data/knowledge/public/discovery-runs.json"
REGISTRY = ROOT / "operations/research-registry.json"
RESTRICTIONS = {
    "WIKI": "Wikipedia text is CC BY-SA; facts used for understanding and restated independently, no text copied.",
    "NEWS": "Copyrighted article; read for understanding only, facts restated independently, no text reproduced.",
    "OFFICIAL": "Official organization page (copyrighted); facts restated independently, no text reproduced.",
    "BLOG": "Coaching or analysis publication (copyrighted); used for general tactical understanding only.",
    "RESEARCH": "Research preprint; findings summarized independently, no text reproduced.",
}
BLOCKED_HOSTS = {"gutenberg.org"}           # owner decision: not used
DOMAIN_CODES = set().union(*pk.DOMAINS.values()) | {"history", "rules"}
# How much of a source was examined: the page itself, or only a search service's summary of it (used when this
# environment's network policy blocks page fetches). A summary-only source never supports more than moderate confidence.
REVIEW_LEVELS = {"page read", "search summary"}
STATUSES = {"established", "partially_supported", "disputed", "unsupported"}
QUOTED = re.compile(r"[\"“]([^\"”]{60,})[\"”]")   # a long quotation suggests copied text
AUTOMATED = ["agenda generation", "batch validation", "ledger merge", "catalog filing", "concept and program connection",
             "data checks of measurable claims", "next-gap generation"]
MANUAL = ["reading public pages", "writing entries in our own words", "choosing a status for each entry"]


# ---------------------------------------------------------------- batches
def load_batches(directory=BATCHES):
    return [json.loads(p.read_bytes()) for p in sorted(Path(directory).glob("*.json"))] if Path(directory).exists() else []


def prior_batches(batch_path, directory=BATCHES):
    """The batches filed before this one (file names sort in filing order): what a batch is checked against, so a
    later cycle may revisit an earlier one but a batch is never compared with itself or with later cycles."""
    name = Path(batch_path).name
    paths = sorted(Path(directory).glob("*.json")) if Path(directory).exists() else []
    return [json.loads(p.read_bytes()) for p in paths if p.name < name]


def check_batch(batch, existing=None):
    """Problems with one discovery batch (an empty list means it can be merged)."""
    problems, existing = [], existing or {"sources": [], "entries": []}
    for key in ("batch", "accessed", "sources", "entries"):
        if key not in batch:
            problems.append(f"missing {key}")
    if problems:
        return problems
    known_sources = {s["id"] for s in existing["sources"]}
    ids = set()
    for s in batch["sources"]:
        host = urlsplit(s.get("url", "")).hostname or ""
        if not s.get("url", "").startswith("https://"):
            problems.append(f"source {s.get('id')}: url must be https")
        if any(host == h or host.endswith("." + h) for h in BLOCKED_HOSTS):
            problems.append(f"source {s.get('id')}: host {host} is not used (owner decision)")
        if s.get("restriction") not in RESTRICTIONS:
            problems.append(f"source {s.get('id')}: restriction must be one of {sorted(RESTRICTIONS)}")
        if s.get("review", "page read") not in REVIEW_LEVELS:
            problems.append(f"source {s.get('id')}: review must be one of {sorted(REVIEW_LEVELS)}")
        if not s.get("title") or not s.get("publisher"):
            problems.append(f"source {s.get('id')}: title and publisher are required")
        if s.get("id") in ids:
            problems.append(f"source {s.get('id')}: duplicate id")
        ids.add(s.get("id"))
    by_id = {s["id"]: {"review": s.get("review", "page read")} for s in batch["sources"]}
    titles = {e["title"].lower() for e in existing["entries"]}
    known_entries = {e.get("id") for e in existing["entries"]}
    slugs = set()
    for e in batch["entries"]:
        name = e.get("slug", "?")
        if name in slugs:
            problems.append(f"entry {name}: duplicate slug")
        slugs.add(name)
        if e.get("domain") not in DOMAIN_CODES:
            problems.append(f"entry {name}: unknown domain {e.get('domain')}")
        if e.get("status") not in STATUSES:
            problems.append(f"entry {name}: unknown status {e.get('status')}")
        text = e.get("knowledge", "")
        if not 20 <= len(text) <= 700:
            problems.append(f"entry {name}: knowledge must be 20-700 characters")
        if QUOTED.search(text):
            problems.append(f"entry {name}: long quotation; restate in our own words")
        if e.get("status") != "unsupported" and not e.get("sources"):
            problems.append(f"entry {name}: needs at least one source")
        for sid in e.get("sources", []):
            if sid not in ids and sid not in known_sources:
                problems.append(f"entry {name}: unknown source {sid}")
        if e.get("status") == "disputed" and not e.get("contradiction"):
            problems.append(f"entry {name}: a disputed entry keeps every position in 'contradiction'")
        if e.get("confidence") == "high" and e.get("sources") and all(
                by_id.get(sid, {}).get("review") == "search summary" for sid in e["sources"]):
            problems.append(f"entry {name}: summary-only sources support at most moderate confidence")
        for prior in e.get("revisits", []):   # a later cycle confirming, narrowing or correcting an earlier entry
            if prior not in known_entries:
                problems.append(f"entry {name}: revisits unknown entry {prior}")
        if e.get("player_evaluation"):
            problems.append(f"entry {name}: player evaluations need the stronger evidence standard, not this tier")
        if e.get("title", "").lower() in titles:
            problems.append(f"entry {name}: duplicates an existing entry title")
    return problems


def merge(base, batches):
    """Base ledger plus every accepted batch, in the ledger's own shape."""
    data = {**base, "sources": list(base["sources"]), "entries": list(base["entries"]), "batches": []}
    for b in batches:
        problems = check_batch(b, data)
        if problems:
            raise ValueError(f"discovery batch {b.get('batch')} invalid: " + "; ".join(problems[:5]))
        for s in b["sources"]:
            data["sources"].append({"id": s["id"], "title": s["title"], "url": s["url"], "publisher": s["publisher"],
                                    "source_type": s.get("source_type", "reference"), "accessed": b["accessed"],
                                    "restrictions": RESTRICTIONS[s["restriction"]],
                                    "review": s.get("review", "page read")})
        for e in b["entries"]:
            entry = {"id": f"pk/{b['batch']}/{e['slug']}", "concept": e.get("concept"), "domain": e["domain"], "title": e["title"],
                     "knowledge": e["knowledge"], "status": e["status"], "sources": e.get("sources", []),
                     "confidence": e.get("confidence", "moderate"), "batch": b["batch"]}
            for key in ("open_questions", "contradiction", "testable", "teams", "revisits"):
                if e.get(key):
                    entry[key] = e[key]
            if isinstance(entry.get("contradiction"), str):   # batches may state the disagreement in plain words
                entry["contradiction"] = {"finding": entry["contradiction"], "resolution": "unresolved"}
            data["entries"].append(entry)
        data["batches"].append({"batch": b["batch"], "accessed": b["accessed"], "sources": len(b["sources"]),
                                "entries": len(b["entries"])})
    return data


def load_all(base_path=None, directory=BATCHES):
    return merge(pk.load(base_path), load_batches(directory))


# ---------------------------------------------------------------- connections
def _words(text):
    return {w for w in re.findall(r"[a-z0-9]+", text.lower()) if len(w) > 2}


def connect(data, concepts, organizations):
    """Suggested links: each entry to library concepts sharing its key words, and to FBS programs it names."""
    lib = [(c["id"], _words(c["title"])) for c in concepts["entries"]]
    names = sorted(((o["name"], o["id"]) for o in organizations if o.get("entity_kind") == "program" and len(o["name"]) > 3),
                   key=lambda x: -len(x[0]))
    out = []
    for e in data["entries"]:
        words = _words(e["title"] + " " + e["knowledge"])
        concepts_hit = sorted(cid for cid, w in lib if w and w <= words)   # every key word of the concept's title appears
        text = e["title"] + " " + e["knowledge"] + " " + " ".join(e.get("teams", []))
        teams = sorted({oid for name, oid in names if re.search(r"(?<![A-Za-z])" + re.escape(name) + r"(?![A-Za-z])", text)})
        if concepts_hit or teams:
            out.append({"entry": e["id"], "concepts": concepts_hit[:8], "programs": teams[:8]})
    return out


# ---------------------------------------------------------------- agenda
def research_agenda(registry=REGISTRY):
    """Open Version 10 research-agenda items (read only): questions that public knowledge or new data could advance."""
    try:
        items = json.loads(Path(registry).read_bytes()).get("agenda", [])
    except (OSError, ValueError):
        return []
    return [{"id": "v10/" + a["id"], "priority": 4, "domain": "existing research", "origin": "V10 research agenda",
             "question": a["question"]} for a in items if a.get("status") == "needs design"]


def agenda(data, concepts, principle_studies=None):
    items = list(pk.gaps(data, concepts))
    supported = {e["concept"] for e in data["entries"] if e.get("concept") and e["status"] == "established"}
    for c in concepts["entries"]:
        if c.get("evidence_status") == "pending_citation" and c["id"] not in supported:
            items.append({"id": "corroborate/" + c["id"], "priority": 2, "domain": c["domain"], "origin": c["id"],
                          "question": f"Find a reliable public reference for the library entry: {c['title']}."})
    for key, meta in (principle_studies or {}).items():
        if not meta.get("entry"):
            items.append({"id": "principle/" + key, "priority": 2, "domain": "statistical analysis", "origin": key,
                          "question": f"Find the public statement of the principle tested by {key}: {meta['principle']}"})
    items += research_agenda()
    for i in items:
        i["automated"] = "the item is generated, filed and closed automatically when a batch answers it"
        i["manual"] = "reading public pages and writing the entry in our own words"
    return sorted(items, key=lambda i: (i["priority"], i["id"]))


# ---------------------------------------------------------------- runs and filing
def runs(path=RUNS):
    return json.loads(Path(path).read_bytes()) if Path(path).exists() else {"schema": "cfa-discovery-runs/1", "runs": []}


def cycle(data=None, concepts=None, organizations=None):
    """The whole loop on the current files, without filing: what was learned, what it connects to, what to learn next."""
    from .seventh_studies import PRINCIPLES
    data = data or load_all()
    concepts = concepts or json.loads((ROOT / "data/knowledge/football-concepts.json").read_bytes())
    organizations = organizations or json.loads((ROOT / "data/knowledge/organizations.json").read_bytes())["organizations"]
    links = connect(data, concepts, organizations)
    items = agenda(data, concepts, PRINCIPLES)
    return {"ledger": pk.summary(data, concepts), "batches": data.get("batches", []), "connections": len(links),
            "entries_with_programs": sum(1 for c in links if c["programs"]),
            "entries_with_concepts": sum(1 for c in links if c["concepts"]),
            "agenda": len(items), "agenda_by_origin": _count(i["origin"] if i["origin"] in ("coverage", "V10 research agenda")
                                                               else i["id"].split("/")[0] for i in items),
            "runs": runs()["runs"], "automated": AUTOMATED, "manual": MANUAL, "items": items, "links": links}


def _count(values):
    out = {}
    for v in values:
        out[v] = out.get(v, 0) + 1
    return dict(sorted(out.items()))


def file_cycle(imp):
    """File each discovery run and the agenda items public_knowledge does not already file. Returns a short report."""
    from .identity import cfa_id
    from .research_cycle import _put
    report = cycle()
    ev = imp.evidence(RUNS, "Public discovery run log") if RUNS.exists() else None
    for run in report["runs"]:
        _put(imp, {"record_id": cfa_id("run_receipt", "public-discovery/" + run["id"]), "kind": "run_receipt",
                   "title": f"Public discovery run {run['id']}: {run['outcome']}", "source_ids": ["cfa-research"], "payload": run,
                   "facets": {"subject": ["public knowledge", "discovery", "run-receipt"]}, "epistemic": "derived_statistic",
                   "verification": "registered", "provenance": "observed", "links": [imp.link("documents", ev)] if ev else []})
    own = [i for i in report["items"] if i["id"].split("/")[0] in ("corroborate", "principle", "v10")]
    for item in own:
        _put(imp, {"record_id": cfa_id("research_queue", "public-discovery/" + item["id"]), "kind": "research_queue",
                   "title": item["question"][:140], "source_ids": ["cfa-research"],
                   "payload": {**item, "loop": "gap -> public discovery -> learning"},
                   "facets": {"subject": ["research", "public knowledge", item["domain"]]},
                   "epistemic": "unresolved_question", "verification": "registered", "provenance": "derived"})
    return {k: report[k] for k in ("batches", "connections", "entries_with_programs", "entries_with_concepts", "agenda",
                                   "agenda_by_origin", "automated", "manual")} | {"runs": len(report["runs"]), "filed_items": len(own)}


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="Public discovery cycle: agenda, batch checks and status (no page fetching).")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    a = sub.add_parser("agenda")
    a.add_argument("--limit", type=int, default=40)
    c = sub.add_parser("check")
    c.add_argument("batch")
    args = ap.parse_args(argv)
    if args.cmd == "check":
        candidate = json.loads(Path(args.batch).read_bytes())
        problems = check_batch(candidate, merge(pk.load(), prior_batches(args.batch)))
        print("\n".join(problems) or "batch is valid")
        return 1 if problems else 0
    report = cycle()
    if args.cmd == "agenda":
        for i in report["items"][: args.limit]:
            print(f"[{i['priority']}] {i['domain']}: {i['question']}")
        return 0
    print(json.dumps({k: v for k, v in report.items() if k not in ("items", "links", "runs")}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
