"""Historical research beyond the Library: research files, claim validation, and registration with the Institute.

A research file (research/journal/research/<subject>.json) records one investigation:

  sources   every source consulted, fully described (institution, title, original date, URL, locator), with its kind
            (official, archival, contemporary, scholarly, reference, news, tertiary), restriction code (the Records Room's
            codes) and publisher; how it was read ("access"); and nothing copied beyond a short quotation
  claims    each finding in our own words, with a status (established, disputed, interpretation, folklore, unresolved),
            the sources that bear on it, the numbers it contains, and for disputes every variant with its source
  open_questions, set_aside   what remains unknown, and sources found but not used (and why)

Validation rules (validate):
  - established needs a basis: "corroborated" (two or more distinct publishers) or "official_record" (one official or
    archival source recording its own institution's history); anything weaker is not established
  - disputed needs two or more variants, each tied to a cited source; the dispute is recorded, never resolved by choice
  - folklore, interpretation and unresolved claims need at least one source that reports them as such
  - excluded hosts (the Records Room register, plus the Institute's excluded sources) cannot be cited
  - no quotation longer than the Records Room limit (25 words); every number in a claim is one of its values

Registration (register) feeds the Institute's existing processes rather than a new store:
  - claims that answer a pending_citation entry of the concept library become responses to the citation research
    requests (the entry stays pending until the acquisition process checks a scan, exactly as that process requires)
  - every established claim becomes a knowledge candidate in the research-contribution vocabulary (claims, sources,
    evidence quality, differences), marked fileable only when all its hosts are approved in the source register
  - hosts used but not in the register become proposals for the owner's DR-11 review; nothing is approved here
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
DIR = ROOT / "research/journal/research"
REGISTER = ROOT / "data/knowledge/public/discovery-sources.json"
RIGHTS = ROOT / "operations/source-rights.json"
CONCEPTS = ROOT / "data/knowledge/football-concepts.json"

STATUSES = {"established", "disputed", "interpretation", "folklore", "unresolved"}
KINDS = {"official", "archival", "contemporary", "scholarly", "reference", "news", "tertiary"}
RESTRICTIONS = {"OFFICIAL", "RESEARCH", "WIKI", "NEWS", "BLOG", "BOOK"}    # the Records Room's codes
EXCLUDED = {"espn.com", "cbssports.com", "sports-reference.com"}           # Institute source rules
QUOTE_LIMIT = 25                                                          # research_intake.QUOTE_LIMIT
REQUIRED = ("institution", "title", "date", "url", "locator", "kind", "restriction", "publisher", "access")
NUMBER = re.compile(r"(?<![\w.,])(\d[\d,]*(?:\.\d+)?)(?![\w])")


def _host(url):
    return (urlsplit(url).hostname or "").lower().removeprefix("www.")


def register_status(url, register=None):
    """The source register's view of a URL's host: approved, excluded, or not_in_register (owner review needed)."""
    register = register or json.loads(REGISTER.read_text())
    host = _host(url)
    if any(host == h or host.endswith("." + h) for h in EXCLUDED):
        return "excluded"
    for entry in register["hosts"]:
        h = entry["host"].lower().removeprefix("www.")
        if host == h or host.endswith("." + h):
            return entry["status"]
    return "not_in_register"


def rights_status(publisher, rights=None):
    """The commercial gateway's class for a publisher: eligible, blocked, or unassessed (owner review needed)."""
    rights = rights or json.loads(RIGHTS.read_text())
    entry = rights["publishers"].get(publisher or "")
    if not entry:
        return "unassessed"
    return "eligible" if entry["class"] in {"unrestricted_fact", "commercially_authorized"} else "blocked"


def load(subject, directory=DIR):
    doc = json.loads((Path(directory) / f"{subject}.json").read_text())
    doc.setdefault("subject", subject)
    return doc


def _numbers(text):
    return [n.replace(",", "") for n in NUMBER.findall(text)]


def validate(doc, register=None):
    problems = []
    sources, claims = doc.get("sources", {}), doc.get("claims", {})
    for sid, s in sources.items():
        missing = [k for k in REQUIRED if not s.get(k)]
        if missing:
            problems.append(f"source {sid}: missing {', '.join(missing)}")
            continue
        if s["kind"] not in KINDS:
            problems.append(f"source {sid}: kind must be one of {sorted(KINDS)}")
        if s["restriction"] not in RESTRICTIONS:
            problems.append(f"source {sid}: restriction must be one of {sorted(RESTRICTIONS)}")
        if not s["url"].startswith("https://"):
            problems.append(f"source {sid}: url must be https")
        if register_status(s["url"], register) == "excluded":
            problems.append(f"source {sid}: {_host(s['url'])} is an excluded source")
    for cid, c in claims.items():
        cited = c.get("sources", [])
        unknown = [s for s in cited if s not in sources]
        if unknown:
            problems.append(f"claim {cid}: unknown sources {unknown}")
            continue
        status = c.get("status")
        if status not in STATUSES:
            problems.append(f"claim {cid}: status must be one of {sorted(STATUSES)}")
        if status == "established":
            publishers = {sources[s].get("publisher") for s in cited} - {None}
            basis = c.get("basis")
            if basis == "corroborated" and len(publishers) < 2:
                problems.append(f"claim {cid}: corroborated needs two or more distinct publishers")
            elif basis == "official_record" and not any(sources[s].get("kind") in {"official", "archival"} for s in cited):
                problems.append(f"claim {cid}: official_record needs an official or archival source")
            elif basis not in {"corroborated", "official_record"}:
                problems.append(f"claim {cid}: established needs basis corroborated or official_record")
        if status == "disputed":
            variants = c.get("variants", [])
            if len(variants) < 2 or any(v.get("source") not in cited for v in variants):
                problems.append(f"claim {cid}: disputed needs two or more variants, each from a cited source")
        if status in {"folklore", "interpretation", "established", "disputed"} and not cited:
            problems.append(f"claim {cid}: {status} needs at least one source")
        text = " ".join([c.get("text", "")] + [v.get("says", "") for v in c.get("variants", [])])
        if any(len(q.split()) > QUOTE_LIMIT for q in re.findall(r"[\"“]([^\"”]+)[\"”]", text)):
            problems.append(f"claim {cid}: quotation longer than {QUOTE_LIMIT} words")
        values = {str(v) for v in c.get("values", [])}
        stray = [n for n in _numbers(c.get("text", "")) if n not in values]
        if stray:
            problems.append(f"claim {cid}: numbers {stray} are not among its values")
    return problems


def pool(subject, directory=DIR, register=None, rights=None):
    """Citable entries for the newsroom: one per claim, carrying its sources, status and numbers."""
    doc = load(subject, directory)
    register = register or json.loads(REGISTER.read_text())
    rights = rights or json.loads(RIGHTS.read_text())
    out = {}
    for cid, c in doc["claims"].items():
        srcs = []
        for sid in c.get("sources", []):
            s = dict(doc["sources"][sid], id=sid)
            s["register"] = register_status(s["url"], register)
            s["rights"] = rights_status(s["publisher"], rights)
            srcs.append(s)
        out[f"{subject}/{cid}"] = {
            "id": f"{subject}/{cid}", "kind": "research_claim", "status": c["status"], "basis": c.get("basis"),
            "text": c["text"], "variants": c.get("variants", []), "quote": c.get("quote"), "values": [v for v in c.get("values", [])],
            "sources": srcs, "record_id": f"journal-research:{subject}#{cid}",
            "record": f"research/journal/research/{subject}.json"}
    return out


# The permanent historical classification: Journal research topics file into the Library's existing Football History
# & Evolution cabinet (HI); no new cabinet, department or store. School, period and topic are facets, not copies.
HISTORY_TOPICS = {
    "mascots": "Mascots and live animals", "names": "Names and nicknames", "traditions": "Traditions and songs",
    "stadiums": "Stadiums and places", "historic-games": "Historic games and seasons",
    "people": "Coaches and players", "rivalries": "Rivalries", "forgotten-programs": "Forgotten programs",
    "rules-and-strategy": "Rules and strategic evolution", "regional": "Regional culture and circumstances",
}
LIBRARY_TYPES = {  # filing-standards.json types in cabinet HI, by their drawer
    "historical_event": "HI/eras_and_timelines", "program_history": "HI/histories_and_lineages",
    "contested_origin": "HI/historical_sources_and_disputes", "innovation_claim": "HI/eras_and_timelines",
    "historical_gap": "HI/historical_sources_and_disputes",
}
TERTIARY = {"WIKI"}


def evaluate(claim, srcs, library, register_doc):
    """An individual filing decision for one established claim.

    ready_on_host_approval: independently corroborated (two or more publishers other than an encyclopedia wiki) or
    resting on the institution's own record, so it can be filed once its hosts pass the owner's register review.
    needs_independent_source: the corroboration depends on a wiki or on one publisher; it stays a Journal citation
    until a second independent source is found. Interpretations, folklore and disputes are never filed as facts."""
    independent = {s["publisher"] for s in srcs if s["restriction"] not in TERTIARY}
    official = claim.get("basis") == "official_record" and any(s.get("kind") in {"official", "archival"} for s in srcs)
    blocking = sorted({_host(s["url"]) for s in srcs if register_status(s["url"], register_doc) != "approved"})
    verdict = "ready_on_host_approval" if (len(independent) >= 2 or official) else "needs_independent_source"
    if verdict == "ready_on_host_approval" and not blocking:
        verdict = "fileable_now"
    typ = (library or {}).get("type", "historical_event")
    return {"verdict": verdict, "independent_publishers": sorted(independent), "blocking_hosts": blocking,
            "library_type": typ, "classification": LIBRARY_TYPES.get(typ, "HI/eras_and_timelines"),
            "facets": {"topic": HISTORY_TOPICS.get((library or {}).get("topic"), "unclassified"),
                       "schools": (library or {}).get("schools", []), "period": (library or {}).get("period")}}


def _quality(claim, n_publishers):
    if claim["status"] == "established":
        return "strong" if n_publishers >= 2 else "moderate"
    return "moderate" if claim["status"] == "disputed" else "limited"


def register(directory=DIR, today=None):
    """Registration outputs for the Institute's existing processes (written next to the research files)."""
    register_doc = json.loads(REGISTER.read_text())
    rights = json.loads(RIGHTS.read_text())
    pending = {e["id"]: e for e in json.loads(CONCEPTS.read_text())["entries"] if e.get("evidence_status") == "pending_citation"}
    candidates, responses, hosts = [], [], {}
    for path in sorted(Path(directory).glob("*.json")):
        if path.name.startswith("_"):
            continue
        doc = load(path.stem, directory)
        for cid, c in doc["claims"].items():
            srcs = [dict(doc["sources"][s], id=s) for s in c.get("sources", [])]
            for s in srcs:
                status = register_status(s["url"], register_doc)
                if status == "not_in_register":
                    h = hosts.setdefault(_host(s["url"]), {"host": _host(s["url"]), "status": "proposed",
                                                           "publishers": set(), "restriction": set(), "used_by": set()})
                    h["publishers"].add(s["publisher"])
                    h["restriction"].add(s["restriction"])
                    h["used_by"].add(f"{doc['subject']}/{cid}")
            fileable = all(register_status(s["url"], register_doc) == "approved" for s in srcs)
            publishers = {s["publisher"] for s in srcs}
            if c["status"] == "established":
                candidates.append({
                    "id": f"{doc['subject']}/{cid}", "claim": c["text"], "status": "corroborated" if len(publishers) > 1
                    else "single_source", "basis": c.get("basis"), "evidence_quality": _quality(c, len(publishers)),
                    "sources": [{k: s[k] for k in ("id", "institution", "title", "date", "url", "locator", "restriction")}
                                for s in srcs],
                    "filing": "fileable: every host approved in the source register" if fileable else
                              "held: one or more hosts await the owner's source-register review",
                    "evaluation": evaluate(c, [dict(doc["sources"][s]) for s in c.get("sources", [])],
                                           doc.get("library"), register_doc)})
            for entry_id in c.get("answers_request", []):
                if entry_id in pending:
                    responses.append({
                        "request": entry_id, "entry_title": pending[entry_id]["title"], "finding": c["text"],
                        "status": c["status"], "sources": [{k: s[k] for k in ("institution", "title", "date", "url",
                                                                               "locator", "kind")} for s in srcs],
                        "assessment": "Secondary and official accounts found; no printed rulebook or record-book scan "
                                      "was examined, so the entry stays pending_citation as the acquisition process "
                                      "requires."})
    proposals = [{**h, "publishers": sorted(h["publishers"]), "restriction": sorted(h["restriction"]),
                  "used_by": sorted(h["used_by"]),
                  "requested_use": {"automated_fetch": False, "manual_study": True, "citation": True, "reproduction": False}}
                 for h in sorted(hosts.values(), key=lambda h: h["host"])]
    out = {"knowledge-candidates": {"schema": "cfb-journal-knowledge-candidates/1", "generated": today,
                                    "rule": "Corroborated means two or more distinct publishers; one is single-source.",
                                    "candidates": candidates},
           "citation-request-responses": {"schema": "cfb-journal-citation-responses/1", "generated": today,
                                          "responses": responses},
           "host-register-proposals": {"schema": "cfb-journal-host-proposals/1", "generated": today,
                                       "note": "Proposed for the owner's DR-11 review. Nothing here approves a host.",
                                       "hosts": proposals}}
    for name, doc in out.items():
        (Path(directory) / f"_{name}.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n")
    return {k: len(v.get("candidates", v.get("responses", v.get("hosts", [])))) for k, v in out.items()}
