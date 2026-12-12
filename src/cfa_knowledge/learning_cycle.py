"""Public knowledge learning cycles (owner decision DR-11, 2026-12-10).

A learning cycle records how the institution turned a knowledge gap into filed knowledge, stage by stage:

    gap -> discovery -> study -> validation -> independent summary -> filing -> connection -> further learning

Website metadata and hashes alone are not knowledge: a cycle must contain study notes for each source, claims checked
against two or more sources where possible (single-source claims are labelled), differences recorded rather than
resolved by choice, a summary written in our own words, the library entries it changed and the questions it opens.

Every studied source must be on an approved host whose recorded terms permit manual study (public_discovery source
list). The cycle file records the access method truthfully (for example search extracts when full pages could not be
read), and that statement travels with the filed record.
"""
from __future__ import annotations

import json
from pathlib import Path
from urllib.parse import urlsplit

from . import expertise, public_discovery, public_knowledge

ROOT = Path(__file__).resolve().parents[2]
CYCLES = ROOT / "data/knowledge/public/learning-cycles"
STAGES = ["gap", "discovery", "study", "validation", "summary", "filing", "connections", "further_learning"]
ACCESS = {"full_page", "search_extract", "contributor_report"}
CLAIM_STATUS = {"corroborated", "single_source"}


def load_all(directory=CYCLES):
    return [json.loads(p.read_bytes()) for p in sorted(Path(directory).glob("*.json"))] if Path(directory).exists() else []


def validate(cycle, data=None, sources_list=None, citation_only=False):
    """Problems that keep a cycle from being filed (an empty list means every stage is complete and consistent).

    citation_only (research contributions, research_intake): the institution reads nothing itself, so a source may be on
    any host that is not excluded and not awaiting terms verification; reproduction is never permitted either way."""
    data = data or expertise.load()
    sources_list = sources_list if sources_list is not None else public_discovery.load(public_discovery.SOURCES)
    hosts = {h["host"]: h for h in sources_list.get("hosts", [])}
    library = {e["id"]: e for _, e in expertise.entries(data)}
    srcs = {s["id"]: s for s in data["sources"]["sources"]}
    ineligible = public_knowledge.ineligible_hosts()
    problems = [f"missing stage: {s}" for s in STAGES if not cycle.get(s)]
    if problems:
        return problems
    if cycle.get("access", {}).get("method") not in ACCESS or not cycle["access"].get("statement"):
        problems.append("access must state its method (full_page, search_extract or contributor_report) and how the sources were read")
    studied = {s["source"] for s in cycle["study"]}
    for sid in studied | set(cycle["discovery"].get("selected", [])):
        src = srcs.get(sid)
        if src is None:
            problems.append(f"{sid}: not in the expertise source list")
            continue
        host = hosts.get(urlsplit(src["url"]).hostname or "")
        if citation_only:
            if host and (host["status"] != "approved" or host.get("verification") == "pending"):
                problems.append(f"{sid}: host is {host['status']}"
                                f"{' (terms pending)' if host.get('verification') == 'pending' else ''}; it cannot be cited")
        elif not host or host["status"] != "approved" or not host.get("use", {}).get("manual_study"):
            problems.append(f"{sid}: host is not approved for manual study")
        reason = public_knowledge.source_eligibility(src["url"], ineligible)
        if reason == "defunct":  # the shared policy; excluded and terms-pending hosts are reported above
            problems.append(f"{sid}: host is defunct; it cannot count as support")
    for s in cycle["study"]:
        if not s.get("notes"):
            problems.append(f"{s['source']}: study has no notes")
    if set(cycle["discovery"].get("selected", [])) != studied:
        problems.append("every selected source must be studied, and only selected sources")
    for c in cycle["validation"]["claims"]:
        distinct = set(c["sources"])
        if c["status"] not in CLAIM_STATUS:
            problems.append(f"{c['id']}: status must be corroborated or single_source")
        elif (c["status"] == "corroborated") != (len(distinct) >= 2):
            problems.append(f"{c['id']}: corroborated needs two or more sources; single_source exactly one")
        if not distinct <= studied:
            problems.append(f"{c['id']}: cites a source that was not studied")
    claim_ids = {c["id"] for c in cycle["validation"]["claims"]}
    for f in cycle["filing"]:
        entry = library.get(f["entry"])
        if entry is None:
            problems.append(f"{f['entry']}: filing targets an unknown library entry")
            continue
        if f["entry"] not in cycle["summary"]:
            problems.append(f"{f['entry']}: no independent summary written")
        missing = set(f["add_sources"]) - set(entry.get("sources", []))
        if missing:
            problems.append(f"{f['entry']}: filed sources not on the entry: {sorted(missing)}")
        for r in f.get("add_related", []):
            if r not in library:
                problems.append(f"{f['entry']}: related entry {r} is unknown")
            elif r not in entry.get("related", []):
                problems.append(f"{f['entry']}: related entry {r} not connected")
        for cid in f.get("explanation_append", "").split(","):
            if cid and cid not in claim_ids:
                problems.append(f"{f['entry']}: summary draws on unknown claim {cid}")
        if cycle["summary"].get(f["entry"]) and cycle["summary"][f["entry"]] not in entry.get("explanation", ""):
            problems.append(f"{f['entry']}: summary has not been filed into the entry explanation")
    for e in cycle["connections"]["entries"]:
        if e not in library:
            problems.append(f"connection to unknown entry {e}")
    if not all(q.get("id") and q.get("question") for q in cycle["further_learning"]):
        problems.append("each further-learning item needs an id and a question")
    return problems


def apply(cycle, data=None):
    """Apply the cycle's filing to the expertise departments (idempotent). Returns the department names changed."""
    data = data or expertise.load()
    changed = set()
    for dept, entry in expertise.entries(data):
        f = next((f for f in cycle["filing"] if f["entry"] == entry["id"]), None)
        if not f:
            continue
        before = json.dumps(entry, sort_keys=True)
        entry["sources"] = sorted(set(entry.get("sources", [])) | set(f["add_sources"]))
        entry["related"] = entry.get("related", []) + [r for r in f.get("add_related", []) if r not in entry.get("related", [])]
        summary = cycle["summary"][entry["id"]]
        if summary not in entry.get("explanation", ""):
            entry["explanation"] = (entry.get("explanation", "").rstrip() + " " + summary).strip()
        if json.dumps(entry, sort_keys=True) != before:
            changed.add(dept)
    return sorted(changed)


def file_cycles(imp, directory=CYCLES, check=None, label="Learning cycle"):
    """File each valid cycle as a study run with its claims, and its further-learning items as research-queue records.

    check: the validator (research_intake.validate for contributions); the default is this module's validate."""
    from .identity import cfa_id
    from .research_cycle import _put
    filed = []
    data = expertise.load()
    for path in sorted(Path(directory).glob("*.json")) if Path(directory).exists() else []:
        cycle = json.loads(path.read_bytes())
        problems = (check or validate)(cycle, data)
        if problems:
            raise ValueError(f"{path.name}: {problems}")
        ev = imp.evidence(path, f"{label} {cycle['cycle']}")
        links = [imp.link("documents", ev)]
        for f in cycle["filing"]:
            entry = next(e for _, e in expertise.entries(data) if e["id"] == f["entry"])
            rid = expertise.record_id(entry)
            if imp.catalog.resolve(rid)["available"] or rid in imp.versions:
                links.append(imp.link("supports", rid))
        _put(imp, {"record_id": cfa_id("study_run", "learning-cycle/" + cycle["cycle"]), "kind": "study_run",
                   "title": f"{label}: {cycle['gap']['question'][:110]}", "source_ids": ["cfa-research"],
                   "payload": {"cycle": cycle["cycle"], "decision": cycle["decision"], "access": cycle["access"],
                               "gap": cycle["gap"], "sources": [s["source"] for s in cycle["study"]],
                               "claims": cycle["validation"]["claims"], "differences": cycle["validation"]["differences"],
                               "summary": cycle["summary"], "entries": [f["entry"] for f in cycle["filing"]],
                               "loop": " -> ".join(STAGES),
                               **({"contributor": cycle["contributor"]} if cycle.get("contributor") else {})},
                   "facets": {"subject": ["public knowledge", "learning cycle", "expertise"]},
                   "epistemic": "analytical_conclusion",
                   "verification": "provisional", "provenance": "derived", "links": links})
        for q in cycle["further_learning"]:
            _put(imp, {"record_id": cfa_id("research_queue", f"learning-cycle/{cycle['cycle']}/{q['id']}"),
                       "kind": "research_queue", "title": q["question"][:140], "source_ids": ["cfa-research"],
                       "payload": {**q, "cycle": cycle["cycle"], "loop": "further learning from a filed cycle"},
                       "facets": {"subject": ["research", "public knowledge", "learning cycle"]},
                       "epistemic": "unresolved_question", "verification": "provisional", "provenance": "derived"})
        filed.append(cycle["cycle"])
    return filed
