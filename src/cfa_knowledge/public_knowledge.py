"""Public knowledge: practical-standard football knowledge learned from public websites (owner direction, 2026-12-09).

The ledger (data/knowledge/public-knowledge.json) holds knowledge written independently for this project, each item with
the public references it was learned from (title, link, date accessed, restrictions) and a status: established,
partially_supported, disputed or unsupported. This module

  * validates the ledger (references complete, disputes recorded, no duplicate coverage of a library concept);
  * re-evaluates the football concept library: a dated claim pending citation becomes verified working knowledge when an
    established public entry covers it, provisional when partially supported, and contradictory evidence when disputed;
  * files the references, knowledge claims, contradictions and corrections into the records room, linked to the concepts;
  * detects gaps (unsupported items, open questions and thin domains) and files them as research-queue items, so each run
    of discovery starts from what the institution does not yet know.

Stronger standards still apply to disputed claims, player evaluations, team-specific tactics and original statistical
findings (acquisition.STANDARDS); this module never upgrades those.
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from .identity import cfa_id

ROOT = Path(__file__).resolve().parents[2]
LEDGER = "data/knowledge/public-knowledge.json"
STATUSES = ("established", "partially_supported", "disputed", "unsupported")
SOURCE_FIELDS = ("id", "title", "url", "publisher", "accessed", "restrictions")
# Owner-listed discovery domains -> the ledger/library domains that cover them.
DOMAINS = {
    "history and evolution": {"history"}, "rules": {"rules"}, "offensive systems": {"offense"}, "defensive systems": {"defense"},
    "special teams": {"special_teams"}, "position techniques": {"technique"}, "coaching philosophies and trees": {"coaching"},
    "recruiting": {"recruiting", "recruiting_roster"}, "player development": {"development", "player_development"},
    "roster construction and retention": {"roster", "recruiting_roster"}, "programs": {"programs"},
    "professional outcomes": {"pro_pathways", "professional_pathways"}, "statistical analysis": {"analytics"},
    "predictive modeling": {"predictive_modeling"}, "existing research": {"research"},
}
THIN = 3  # a domain with fewer established public entries than this is a discovery gap
# Concept library re-evaluation: public status -> (epistemic, verification) for a dated claim pending citation.
REEVALUATION = {"established": ("fact", "verified"), "partially_supported": ("fact", "provisional"),
                "disputed": ("contradictory_evidence", "unresolved"), "unsupported": ("fact", "unresolved")}


HOST_REGISTER = "data/knowledge/public/discovery-sources.json"
REVIEW = "data/knowledge/library/librarian-review.json"
CITABLE = ("established", "partially_supported")


def restricted_hosts(path=None):
    """Hosts the institution may not cite: excluded hosts and hosts whose terms are still pending verification."""
    register = Path(path) if path else ROOT / HOST_REGISTER
    hosts = {}
    if register.exists():
        for h in json.loads(register.read_bytes())["hosts"]:
            if h.get("status") == "excluded":
                hosts[h["host"].lower().removeprefix("www.")] = "excluded"
            elif h.get("verification") == "pending":
                hosts[h["host"].lower().removeprefix("www.")] = "terms pending"
    return hosts


def ineligible_hosts(review=None, restricted=None):
    """Every host whose references cannot count as supporting evidence, with the reason: excluded, terms pending (host
    register) or defunct (librarian register). One policy for every collection and research path (finding LAF-8004adbe1c,
    independent verification 2026-12-12). Source records themselves are kept; only their evidential role changes."""
    hosts = dict(restricted_hosts() if restricted is None else restricted)
    if review is None:
        path = ROOT / REVIEW
        review = json.loads(path.read_bytes()) if path.exists() else {}
    for host in (review or {}).get("defunct_hosts", {}):
        hosts.setdefault(host.lower().removeprefix("www."), "defunct")
    return hosts


def source_eligibility(url, ineligible):
    """'eligible', or why a reference on this URL cannot count as support ('excluded', 'terms pending', 'defunct')."""
    from urllib.parse import urlparse
    return ineligible.get((urlparse(url or "").hostname or "").lower().removeprefix("www."), "eligible")


def permitted_sources(entry, sources, restricted):
    """The entry's references that may be cited (not on an excluded or terms-pending host)."""
    from urllib.parse import urlparse
    host = lambda sid: (urlparse(sources[sid]["url"]).hostname or "").lower().removeprefix("www.")  # noqa: E731
    return [sid for sid in entry.get("sources", []) if sid in sources and host(sid) not in restricted]


def apply_review(data, review=None, restricted=None):
    """The ledger as the Research Librarian has reviewed it. History stays in the input; this returns a copy.

    * Source corrections repair a reference's link (for example a malformed host); the previous link is kept on the source.
    * Hosts the register marks defunct cannot be checked by a reader, so, like excluded hosts, they do not count as support.
    * An established or partially supported entry whose every reference is on a host the institution may not cite (or a
      defunct one) is treated as unsupported: a statement learned only from an uncitable source is not working knowledge.
    * Entry corrections in the committed librarian review register set a reviewed status and a qualification, may replace
      the statement (``knowledge``), and may add references the librarian located (each with its own access date) or
      attach a reference already on file by its id.
    Every change is recorded on the entry (``librarian_review``) with the previous status and, where replaced, the previous
    statement, so nothing is silently overwritten.
    """
    review = review or {}
    restricted = ineligible_hosts(review, restricted)
    corrections = {c["entry"]: c for c in review.get("entry_corrections", [])}
    fixes = {f["id"]: f for f in review.get("source_corrections", [])}
    # A reference already on file is attached by id ({"id": ..., "existing": true}); it is not filed a second time.
    added = [s for c in corrections.values() for s in c.get("add_sources", []) if not s.get("existing")]
    base = [({**s, "url": fixes[s["id"]]["url"], "corrected_from": s["url"], "correction": fixes[s["id"]]["reason"]}
             if s["id"] in fixes else s) for s in data["sources"]]
    sources = {s["id"]: s for s in base + added}
    entries = []
    for original in data["entries"]:
        e = dict(original)
        if e["id"] in corrections and corrections[e["id"]].get("add_sources"):
            e["sources"] = list(e.get("sources", [])) + [s["id"] for s in corrections[e["id"]]["add_sources"]]
        if e["status"] in CITABLE and e.get("sources") and not permitted_sources(e, sources, restricted):
            e["librarian_review"] = {"previous_status": e["status"], "decision": "downgraded", "rule": "uncitable_references",
                                     "reason": "every reference is on an excluded, terms-pending or defunct host; the statement "
                                               "stays pending until a citable public reference is located"}
            e["status"] = "unsupported"
        c = corrections.get(e["id"])
        if c:
            e["librarian_review"] = {"previous_status": e["status"], "decision": c["decision"], "reason": c["reason"],
                                     "reviewed_by": c.get("reviewed_by") or review.get("reviewed_by"),
                                     "reviewed_at": c.get("reviewed_at") or review.get("reviewed_at"),
                                     **({"finding": c["finding"]} if c.get("finding") else {}),
                                     **({"previous_knowledge": e["knowledge"]} if c.get("knowledge") else {})}
            e["status"] = c.get("status", e["status"])
            if c.get("knowledge"):
                e["knowledge"] = c["knowledge"]
            if c.get("qualification"):
                e["qualification"] = c["qualification"]
        entries.append(e)
    return {**data, "sources": base + added, "entries": entries}


def apply_record_corrections(entries, review=None):
    """Concept-library and expertise entries as corrected in the librarian register (``record_corrections``).

    Each correction names an entry id, the fields it sets and any relations it removes. The entry keeps the previous values
    under ``librarian_review`` so the correction history travels with the record; the input list is not modified.
    """
    corrections = {c["id"]: c for c in (review or {}).get("record_corrections", [])}
    out = []
    for original in entries:
        c = corrections.get(original["id"])
        if not c:
            out.append(original)
            continue
        e = dict(original)
        previous = {k: original.get(k) for k in c.get("set", {})}
        e.update(c.get("set", {}))
        drop = {(r["type"], r["target"]) for r in c.get("remove_relations", [])}
        if drop:
            previous["relations"] = original.get("relations", [])
            e["relations"] = [r for r in original.get("relations", []) if (r["type"], r["target"]) not in drop]
        e["librarian_review"] = {"decision": c["decision"], "reason": c["reason"], "finding": c.get("finding"),
                                 "previous": previous, "reviewed_by": c.get("reviewed_by") or (review or {}).get("reviewed_by"),
                                 "reviewed_at": c.get("reviewed_at") or (review or {}).get("reviewed_at")}
        out.append(e)
    return out


def load(path=None):
    return json.loads((Path(path) if path else ROOT / LEDGER).read_bytes())


def validate(data, concepts):
    """Problems with the ledger, as strings; an empty list means it is usable."""
    problems = []
    sources = {s.get("id"): s for s in data["sources"]}
    for s in data["sources"]:
        missing = [f for f in SOURCE_FIELDS if not s.get(f)]
        if missing:
            problems.append(f"source {s.get('id')}: missing {', '.join(missing)}")
        if s.get("url") and not s["url"].startswith("https://"):
            problems.append(f"source {s['id']}: link must be https")
    library = {e["id"] for e in concepts["entries"]}
    seen = {}
    for e in data["entries"]:
        where = f"entry {e.get('id')}"
        if e.get("status") not in STATUSES:
            problems.append(f"{where}: unknown status {e.get('status')}")
        if not e.get("knowledge"):
            problems.append(f"{where}: no knowledge statement")
        unknown = [s for s in e.get("sources", []) if s not in sources]
        if unknown:
            problems.append(f"{where}: unknown sources {unknown}")
        if e.get("status") in {"established", "partially_supported", "disputed"} and not e.get("sources"):
            problems.append(f"{where}: {e['status']} needs at least one public reference")
        if e.get("status") == "disputed" and not (e.get("contradiction") or len(e.get("sources", [])) >= 2):
            problems.append(f"{where}: disputed needs the conflicting positions recorded")
        if e.get("concept"):
            if e["concept"] not in library:
                problems.append(f"{where}: unknown library concept {e['concept']}")
            if e["concept"] in seen:
                problems.append(f"{where}: duplicates {seen[e['concept']]} for {e['concept']}")
            seen[e["concept"]] = e["id"]
    ids = Counter(e.get("id") for e in data["entries"])
    problems += [f"entry {i}: duplicate id" for i, n in ids.items() if n > 1]
    return problems


def resolutions(data):
    """Library concept -> its public entry."""
    return {e["concept"]: e for e in data["entries"] if e.get("concept")}


def reevaluate(concept, data):
    """(epistemic, verification, public entry or None) for a library concept under the practical standard."""
    entry = resolutions(data).get(concept["id"])
    if not entry:
        return None
    if concept["evidence_status"] == "general_definition":
        # A provisional first-party definition is corroborated by an established public reference; never downgraded.
        return ("fact", "verified", entry) if entry["status"] == "established" else None
    if concept["evidence_status"] != "pending_citation":
        return None
    epistemic, verification = REEVALUATION[entry["status"]]
    return epistemic, verification, entry


def duplicates_of_library(data, concepts):
    """New entries (no concept) that the library already covers, by the acquisition duplicate detector."""
    from .acquisition import duplicates
    corpus = concepts["entries"]
    return {e["id"]: hits for e in data["entries"] if not e.get("concept")
            if (hits := duplicates(e["title"] + " " + e["knowledge"], corpus, threshold=0.55))}


def gaps(data, concepts):
    """Research-queue items: unsupported entries, open questions and thin domains (most important first)."""
    items = []
    for e in data["entries"]:
        if e["status"] == "unsupported":
            items.append({"id": "unsupported/" + e["id"], "priority": 1, "domain": e["domain"], "origin": e["id"],
                          "question": f"Locate a reliable public reference for: {e['title']}."})
        if e["status"] == "disputed":
            items.append({"id": "disputed/" + e["id"], "priority": 2, "domain": e["domain"], "origin": e["id"],
                          "question": f"Resolve the conflicting public accounts of: {e['title']}."})
        for n, q in enumerate(e.get("open_questions", []), 1):
            items.append({"id": f"open/{e['id']}/{n}", "priority": 2, "domain": e["domain"], "origin": e["id"], "question": q})
    established = Counter(e["domain"] for e in data["entries"] if e["status"] == "established")
    library = Counter(c["domain"] for c in concepts["entries"])
    for name, covered in DOMAINS.items():
        have = sum(established[d] for d in covered)
        if have < THIN:
            items.append({"id": "domain/" + name.replace(" ", "-"), "priority": 3, "domain": name, "origin": "coverage",
                          "question": f"Discover established public knowledge for {name} ({have} established public entries; "
                                      f"{sum(library[d] for d in covered)} first-party library entries)."})
    return sorted(items, key=lambda i: (i["priority"], i["id"]))


# ---------------------------------------------------------------- validating public claims against the record
ACQUIRED = ROOT / "data/knowledge/acquired"


def _trend(points):
    """Least-squares line through (season, value) points: (slope, intercept)."""
    n = len(points)
    mx, my = sum(x for x, _ in points) / n, sum(y for _, y in points) / n
    slope = sum((x - mx) * (y - my) for x, y in points) / sum((x - mx) ** 2 for x, _ in points)
    return slope, my - slope * mx


def _rule_check(series, rule_season, before, unit):
    """Change at the rule season, its standard error, and the change beyond the pre-rule linear trend."""
    pre = [(y, series[y][0]) for y in range(rule_season - before, rule_season) if y in series]
    slope, intercept = _trend(pre)
    (v1, se1), (v0, se0) = series[rule_season], series[rule_season - 1]
    change, se = v1 - v0, (se1 ** 2 + se0 ** 2) ** 0.5
    beyond = v1 - (slope * rule_season + intercept)
    return {"rule_season": rule_season, "before": round(v0, 3), "after": round(v1, 3), "change": round(change, 3), "se": round(se, 3),
            "pre_rule_trend_per_season": round(slope, 3), "change_beyond_trend": round(beyond, 3), "unit": unit,
            "pre_rule_window": [rule_season - before, rule_season - 1]}


def data_validations(acquired=ACQUIRED):
    """Two registered checks of public claims against the project's own play record (aggregates). Never alters a claim's
    public status: the verdict is filed beside it as an evaluation."""
    out = []
    ppg = acquired / "plays_per_game.json"
    if ppg.exists():
        d = json.loads(ppg.read_bytes())["data"]
        series = {int(y): (r["scrimmage_mean"], r["scrimmage_sd"] / r["games"] ** 0.5) for y, r in d.items()}
        if 2022 in series and 2023 in series:
            r = _rule_check(series, 2023, 7, "scrimmage plays per FBS game")
            reproduced = -r["change"] >= 7
            out.append({"id": "clock-rule-2023", "entry": "pk/2023-clock", "claim": "the 2023 first-down clock rule removes seven or eight plays per game",
                        "result": r, "verdict": "not reproduced" if not reproduced else "reproduced",
                        "finding": (f"Scrimmage plays per FBS game fell {-r['change']:.1f} (SE {r['se']:.1f}) from 2022 to 2023, against a projected 7-8; "
                                    f"plays were already falling {-r['pre_rule_trend_per_season']:.1f} a season, so about {-r['change_beyond_trend']:.1f} of the "
                                    "drop is beyond the prior trend. The projection overstated the full-season effect in this record."),
                        "caveats": ["Play-row definitions differ from the committee's count; the 2022 all-rows mean is "
                                    f"{d['2022']['all_rows_mean']} against a published 179.3.", "Other 2023 changes are not separated."]})
    st = {int(f.stem.split("-")[-1]): json.loads(f.read_bytes())["data"] for f in sorted(acquired.glob("special_teams_plays-20*.json"))}
    if 2017 in st and 2018 in st:
        series = {}
        for y, teams in st.items():
            k = sum(t["kickoffs"] for t in teams.values())
            tb = sum(t["touchbacks"] for t in teams.values())
            p = tb / k
            series[y] = (p, (p * (1 - p) / k) ** 0.5)
        r = _rule_check(series, 2018, 2, "kickoff touchback share")
        out.append({"id": "kickoff-fair-catch-2018", "entry": "pk/new/2018-kickoff-fair-catch",
                    "claim": "the 2018 fair-catch-inside-the-25 rule increases touchbacks", "result": r,
                    "verdict": "consistent" if r["change"] > 3 * r["se"] and r["change_beyond_trend"] > 0 else "not shown",
                    "finding": (f"The touchback share rose {100 * r['change']:.1f} points (SE {100 * r['se']:.1f}) in 2018, "
                                f"{100 * r['change_beyond_trend']:.1f} points beyond the 2016-2017 trend; consistent with the rule, with only two "
                                "pre-rule seasons to set the trend."),
                    "caveats": ["Touchbacks are read from play text; a fair catch described without the word is not counted, so the "
                                "rule's effect may be understated.", "The share keeps rising after 2018, so other causes also act."]})
    hf = acquired / "home_field.json"
    if hf.exists():
        d = {int(y): r for y, r in json.loads(hf.read_bytes())["data"].items()}
        normal = {y: r for y, r in d.items() if y != 2020}
        slope, _ = _trend([(y, r["home_margin_mean"]) for y, r in normal.items()])
        n = len(normal)
        mx = sum(normal) / n
        resid = [r["home_margin_mean"] - (slope * y + _) for y, r in normal.items()]
        se = (sum(e * e for e in resid) / (n - 2) / sum((y - mx) ** 2 for y in normal)) ** 0.5
        typical = sum(r["home_margin_mean"] for r in normal.values()) / n
        declining = slope < 0 and -slope > 2 * se
        out.append({"id": "home-advantage-trend", "entry": "pk/new/hfa-decline",
                    "claim": "home advantage is declining at the highest collegiate levels",
                    "result": {"seasons": sorted(d), "trend_points_per_season": round(slope, 3), "trend_se": round(se, 3),
                               "typical_home_margin": round(typical, 2), "home_margin_2020": d.get(2020, {}).get("home_margin_mean"),
                               "excluded_from_trend": [2020]},
                    "verdict": "decline shown" if declining else "not shown",
                    "finding": (f"Across 2016-2025 FBS home games the mean home margin trends {slope:+.2f} points a season (SE {se:.2f}), "
                                f"around a typical {typical:.1f} points: no decline in this window. The 2020 season, with limited crowds, "
                                f"was the low point at {d.get(2020, {}).get('home_margin_mean')} points."),
                    "caveats": ["Raw margins are not adjusted for the strength of home and away teams.",
                                "The survey's decline may sit outside this ten-season window."]})
    return out


def summary(data, concepts):
    pending = [c for c in concepts["entries"] if c["evidence_status"] == "pending_citation"]
    res = resolutions(data)
    after = Counter(res[c["id"]]["status"] if c["id"] in res else "not_reviewed" for c in pending)
    return {"sources": len(data["sources"]), "entries": len(data["entries"]),
            "status_counts": dict(Counter(e["status"] for e in data["entries"])),
            "new_knowledge": sum(1 for e in data["entries"] if not e.get("concept")),
            "pending_citation_reevaluated": {"total": len(pending), **dict(after)},
            "definitions_corroborated": sum(1 for c in concepts["entries"] if c["evidence_status"] == "general_definition"
                                            and res.get(c["id"], {}).get("status") == "established"),
            "contradictions": sum(1 for e in data["entries"] if e.get("contradiction") or e["status"] == "disputed"),
            "corrections": sum(1 for e in data["entries"] if e.get("correction"))}


def reference_links(imp, keys, src_rid, eligible):
    """Links from a record to its references: derived_from (supporting evidence) for eligible sources, related_to (a
    historical reference kept for provenance, not support) for excluded, terms-pending or defunct ones."""
    return [imp.link("derived_from" if eligible.get(k) == "eligible" else "related_to", src_rid[k]) for k in keys]


def file_all(imp, data=None, concepts=None):
    """File references, knowledge claims, contradictions, corrections and research-queue gaps. Returns a report."""
    data = data or load()
    if concepts is None:
        concepts = json.loads((ROOT / "data/knowledge/football-concepts.json").read_bytes())
    problems = validate(data, concepts)
    if problems:
        raise ValueError("public knowledge ledger invalid: " + "; ".join(problems[:5]))
    ledger_path = ROOT / LEDGER
    ev = imp.evidence(ledger_path, "Public knowledge ledger (practical standard)")
    ineligible = ineligible_hosts()
    src_rid, eligible = {}, {}
    for s in data["sources"]:
        src_rid[s["id"]] = cfa_id("source", "public-web/" + s["id"])
        eligible[s["id"]] = source_eligibility(s["url"], ineligible)
        imp.file({"record_id": src_rid[s["id"]], "kind": "source", "title": s["title"][:140], "scope": "metadata",
                  "payload": {**s, "independence_group": "public-web:" + s["publisher"], "eligibility": eligible[s["id"]]},
                  "source_ids": ["public-web-references"], "facets": {"subject": ["sources", "public knowledge"]},
                  "verification": "verified", "provenance": "observed", "links": [imp.link("documents", ev)]})
    concept_rid = {c["id"]: cfa_id(c["kind"], "football-concepts/" + c["id"]) for c in concepts["entries"]}
    claim_kind = {"established": ("fact", "verified", "supports"), "partially_supported": ("fact", "provisional", "qualifies"),
                  "disputed": ("contradictory_evidence", "unresolved", "qualifies"),
                  "unsupported": ("unresolved_question", "unresolved", "related_to")}
    for e in data["entries"]:
        epistemic, verification, predicate = claim_kind[e["status"]]
        rid = cfa_id("knowledge_claim", "public-knowledge/" + e["id"])
        links = [imp.link("documents", ev)] + reference_links(imp, e["sources"], src_rid, eligible)
        if e.get("concept"):
            links.append(imp.link(predicate, concept_rid[e["concept"]]))
        imp.file({"record_id": rid, "kind": "knowledge_claim", "title": e["title"][:140],
                  "payload": {**e, "standard": "practical public knowledge", "status_meaning": data["statuses"][e["status"]],
                              "expression": data["expression"]},
                  "source_ids": ["public-web-references"],
                  "facets": {"subject": ["football knowledge", "public knowledge", e["domain"]], "discipline": ["Football Expertise"]},
                  "epistemic": epistemic, "verification": verification, "provenance": "derived", "links": links})
        if e.get("contradiction") or e["status"] == "disputed":
            imp.file({"record_id": cfa_id("contradiction", "public-knowledge/" + e["id"]), "kind": "contradiction",
                      "title": "Conflicting accounts: " + e["title"][:120],
                      "payload": {"entry": e["id"], "concept": e.get("concept"), "sources": e["sources"],
                                  **(e.get("contradiction") or {"finding": "public references disagree", "resolution": "unresolved"})},
                      "source_ids": ["public-web-references"], "facets": {"subject": ["public knowledge", "contradiction", e["domain"]]},
                      "epistemic": "contradictory_evidence", "verification": "unresolved", "provenance": "derived",
                      "links": [imp.link("qualifies", rid)] + ([imp.link("qualifies", concept_rid[e["concept"]])] if e.get("concept") else [])})
        if e.get("correction"):
            imp.file({"record_id": cfa_id("correction", "public-knowledge/" + e["id"]), "kind": "correction",
                      "title": "Refinement: " + e["title"][:120], "payload": {"entry": e["id"], "concept": e.get("concept"), **e["correction"]},
                      "source_ids": ["public-web-references"], "facets": {"subject": ["public knowledge", "correction", e["domain"]]},
                      "verification": "verified", "provenance": "derived",
                      "links": [imp.link("derived_from", rid)] + ([imp.link("corrects", concept_rid[e["concept"]])] if e.get("concept") else [])})
    claim_rid = {e["id"]: cfa_id("knowledge_claim", "public-knowledge/" + e["id"]) for e in data["entries"]}
    checks = data_validations()
    for check in checks:
        imp.file({"record_id": cfa_id("evaluation", "public-knowledge/" + check["id"]), "kind": "evaluation",
                  "title": "Public claim tested against the record: " + check["claim"][:100], "payload": check,
                  "source_ids": ["cfa-research"], "facets": {"subject": ["public knowledge", "validation"], "discipline": ["Statistical Data Research"]},
                  "epistemic": "analytical_conclusion", "verification": "registered", "provenance": "derived",
                  "links": [imp.link("evaluated_against", claim_rid[check["entry"]])]})
    queue = gaps(data, concepts)
    for item in queue:
        imp.file({"record_id": cfa_id("research_queue", "public-knowledge/" + item["id"]), "kind": "research_queue",
                  "title": item["question"][:140], "payload": {**item, "loop": "gap -> public discovery -> learning"},
                  "source_ids": ["cfa-research"], "facets": {"subject": ["research", "public knowledge", item["domain"]]},
                  "epistemic": "unresolved_question", "verification": "registered", "provenance": "derived",
                  "links": [imp.link("documents", ev)]})
    report = summary(data, concepts)
    report["research_queue"] = len(queue)
    report["data_validations"] = {c["id"]: c["verdict"] for c in checks}
    report["library_duplicates"] = duplicates_of_library(data, concepts)
    return report


def markdown(data, concepts):
    """docs/knowledge/PUBLIC-KNOWLEDGE.md, generated from the ledger and the data checks."""
    s, g, v = summary(data, concepts), gaps(data, concepts), data_validations()
    srcs = {x["id"]: x for x in data["sources"]}
    link = lambda i: f"[{srcs[i]['publisher']}]({srcs[i]['url']})"
    label = lambda k: k.replace("_", " ")
    L = ["# Public knowledge (practical standard)", "",
         "Owner direction, 2026-12-09: established football knowledge is learned from reliable public websites and written up "
         "independently. Each item records the source title, link, date accessed and restrictions. No academic citation, original "
         "publication, page number or individual expert approval is required. Disputed claims record every account. Player "
         "evaluations, team-specific tactics and original statistical findings keep their stronger standards "
         "(`src/cfa_knowledge/acquisition.py`). The external citation-research assignment is suspended.", "",
         f"- Ledger: `{LEDGER}`. Code: `src/cfa_knowledge/public_knowledge.py`.",
         "- Filed on every catalog build: each reference as a `source`, each entry as a `knowledge_claim` linked to its library concept, "
         "disputes as `contradiction`, refinements as `correction`, data checks as `evaluation`, and gaps as `research_queue` items.",
         "- Validate, list gaps and regenerate this page: `PYTHONPATH=src python -m cfa_knowledge.public_knowledge --write-doc`.", "",
         f"## Current ledger (discovery run {data['discovery_run']['date']})", "",
         f"{s['sources']} public references and {s['entries']} entries; {s['new_knowledge']} are new knowledge beyond the library. Status: "
         + ", ".join(f"{label(k)} {n}" for k, n in s["status_counts"].items()) + f". {s['definitions_corroborated']} first-party "
         "definitions are now corroborated by a public reference.", "",
         "| The 62 dated claims pending citation | Count |", "|---|---|"]
    L += [f"| {label(k)} | {n} |" for k, n in s["pending_citation_reevaluated"].items() if k != "total"]
    L += ["", "Covered concepts are filed by status: established as verified working knowledge, partially supported as provisional, "
          "disputed as contradictory evidence. Unsupported concepts stay unresolved.", "", "## Disputes and corrections", ""]
    for e in data["entries"]:
        if e["status"] == "disputed" or e.get("contradiction") or e.get("correction"):
            note = ((e.get("contradiction") or {}).get("resolution") or (e.get("correction") or {}).get("note")
                    or "public accounts differ; all are recorded").rstrip(".")
            L.append(f"- **{e['title']}** ({label(e['status'])}): {note}. Sources: " + (", ".join(link(i) for i in e["sources"]) or "none") + ".")
    L += ["", "## Public claims tested against the project's own record", "",
          "These checks use aggregates from the permitted private play and game snapshot (counts and means only). Each check is filed "
          "beside its public claim and never changes the claim's status.", ""]
    L += [f"- **{x['claim']}**: {x['verdict']}. {x['finding']} Caveats: " + " ".join(x["caveats"]) for x in v]
    L += ["", "## Gaps for the next discovery run", "", f"{len(g)} research-queue items: unsupported items first, then disputes and "
          "open questions, then thin domains.", ""]
    L += [f"- [{i['priority']}] {i['question']}" for i in g[:15]]
    L += ["", "## Continuous learning loop", "",
          "1. **Gaps:** `gaps()` lists unsupported items, disputes, open questions and owner domains with fewer than three established entries.",
          "2. **Discovery:** public web search over those gaps. Each useful page is recorded with its title, link, date accessed and restrictions.",
          "3. **Learning:** findings are written independently into the ledger. A conflict becomes a dispute, with every position kept. Where public sources refine a library wording, a correction is recorded.",
          "4. **Validation:** claims the project's own record can test are checked by `data_validations()` and filed as evaluations.",
          "5. **Filing:** the next catalog build files everything. The remaining gaps become the next run's queue.", ""]
    return "\n".join(L)


def main(argv=None):
    import argparse
    p = argparse.ArgumentParser(description="Validate the public knowledge ledger and list its gaps.")
    p.add_argument("--ledger", default=None)
    p.add_argument("--write-doc", action="store_true", help="regenerate docs/knowledge/PUBLIC-KNOWLEDGE.md")
    a = p.parse_args(argv)
    data = load(a.ledger)
    concepts = json.loads((ROOT / "data/knowledge/football-concepts.json").read_bytes())
    problems = validate(data, concepts)
    if a.write_doc and not problems:
        (ROOT / "docs/knowledge/PUBLIC-KNOWLEDGE.md").write_text(markdown(data, concepts))
    print(json.dumps({"problems": problems, **summary(data, concepts), "gaps": gaps(data, concepts)[:15]}, indent=1))
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
