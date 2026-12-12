"""Football expertise departments (ninth pass): offense, defense, positions, special teams, coaching, recruiting.

Each department is a committed first-party file under data/knowledge/expertise/. An entry deepens a concept-library
entry, names related entries, and lists the team-level statistical indicators that bear on it. Indicators are measured
from the catalog; tactical observations (schemes, coverages, coaching intent, player evaluations) are never inferred
from them. Every explanation says which is which.
"""
from __future__ import annotations

import json
import statistics

from .identity import cfa_id
from .importers import ROOT

DIR = ROOT / "data/knowledge/expertise"
DEPARTMENTS = ("offense", "defense", "positions", "special_teams", "coaching", "recruiting")
REQUIRED = ("id", "kind", "topic", "title", "definition", "explanation", "evidence_status")
RUBRIC_FIELDS = ("responsibilities", "techniques", "physical_profile", "evaluation", "development", "interactions")
# Tenth pass: a deep profile on a major concept covers nine aspects. `versus` names opposing-system entries and how they
# interact; `statistics` says which indicators bear on the concept and what they cannot show.
PROFILE_FIELDS = ("purpose", "responsibilities", "strengths", "weaknesses", "situations", "versus", "countermeasures",
                  "statistics", "evaluation", "predictive")
KINDS = {"concept": "concept", "position_rubric": "technique_rubric"}
STATUS = {"general_definition": ("fact", "provisional"), "public_record": ("fact", "provisional")}
INDICATOR_NOTE = ("Statistical indicator: a team-level season measure from the catalog. It can be consistent with a "
                  "tactical explanation but does not show which scheme, coverage, technique or decision produced it.")


def _read(name):
    return json.loads((DIR / f"{name}.json").read_bytes())


def load():
    """Departments, indicator registry and source list as committed."""
    return {"departments": {d: _read(d) for d in DEPARTMENTS}, "indicators": _read("indicators"), "sources": _read("sources")}


def entries(data=None):
    data = data or load()
    return [(d, e) for d in DEPARTMENTS for e in data["departments"][d]["entries"]]


def validate(data=None, concepts=None):
    """Problems that would make the departments unsafe to file (empty list when valid)."""
    data = data or load()
    if concepts is None:
        concepts = json.loads((ROOT / "data/knowledge/football-concepts.json").read_bytes())
    library = {c["id"] for c in concepts["entries"]}
    indicators = data["indicators"]["indicators"]
    sources = {s["id"] for s in data["sources"]["sources"]}
    problems, seen = [], set()
    for dept, e in entries(data):
        where = f"{dept}:{e.get('id')}"
        for f in REQUIRED:
            if not e.get(f):
                problems.append(f"{where} missing {f}")
        if e["id"] in seen or e["id"] in library:
            problems.append(f"{where} duplicate id")
        seen.add(e["id"])
        if e["kind"] not in KINDS:
            problems.append(f"{where} unknown kind {e['kind']}")
        if e["evidence_status"] not in STATUS:
            problems.append(f"{where} unknown evidence status")
        if e["kind"] == "position_rubric":
            problems += [f"{where} rubric missing {f}" for f in RUBRIC_FIELDS if not e.get(f)]
        if e.get("deepens") and e["deepens"] not in library:
            problems.append(f"{where} deepens unknown {e['deepens']}")
        if e["evidence_status"] == "public_record" and not e.get("sources"):
            problems.append(f"{where} public record without a source")
        problems += [f"{where} unknown indicator {i}" for i in e.get("indicators", []) if i not in indicators]
        problems += [f"{where} unknown source {s}" for s in e.get("sources", []) if s not in sources]
        if len(e.get("explanation", "")) < 80:
            problems.append(f"{where} explanation too thin")
        if "profile" in e:
            prof = e["profile"]
            problems += [f"{where} profile missing {f}" for f in PROFILE_FIELDS if not prof.get(f)]
            problems += [f"{where} profile has unknown field {f}" for f in prof if f not in PROFILE_FIELDS]
    known = seen | library
    for dept, e in entries(data):
        problems += [f"{dept}:{e['id']} related unknown {r}" for r in e.get("related", []) if r not in known]
        problems += [f"{dept}:{e['id']} profile versus unknown {v.get('entry')}" for v in e.get("profile", {}).get("versus", [])
                     if v.get("entry") not in known or not v.get("dynamic")]
    return problems


def record_id(e):
    return cfa_id(KINDS[e["kind"]], "expertise/" + e["id"])


# ---------------------------------------------------------------------------------------------------- indicators
def _num(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def _path(payload, dotted):
    v = payload
    for part in dotted.split("."):
        v = v.get(part) if isinstance(v, dict) else None
    return _num(v)


def _ratio(stats, a, b):
    x, y = _num(stats.get(a)), _num(stats.get(b))
    return x / y if x is not None and y else None


def _games(ctx, t, s):
    st = ((ctx.tables["season_stat"].get((t, s)) or {}).get("payload") or {}).get("statistics") or {}
    return _num(st.get("games")) or ctx.games_played.get((t, s)) or None


def indicator(ctx, key, t, s):
    """Value of one indicator for team t in season s, or None when the catalog does not hold it."""
    spec = INDICATORS[key]
    table, field = spec["table"], spec["field"]
    if table == "recruiting_class_snapshot":
        return ctx.talent(t, s)[0]
    rec = ctx.tables[table].get((t, s))
    if not rec:
        return None
    p = rec["payload"]
    if table == "derived_metric":
        if "/" in field:
            num, den = (x.strip() for x in field.split("/"))
            v, g = _path(p, num), _games(ctx, t, s)
            return v / g if v is not None and g else None
        return _path(p, field)
    if table == "development_measure":
        v = _path(p, field)
        return v if v is not None and 0 <= v <= 1 else None
    if table == "retention_cohort":
        return _path(p, field)
    st = p.get("statistics") or {}
    if key == "turnover_margin":
        a, b, g = _num(st.get("turnoversOpponent")), _num(st.get("turnovers")), _num(st.get("games"))
        return (a - b) / g if None not in (a, b) and g else None
    if key == "possession_share":
        a, b = _num(st.get("possessionTime")), _num(st.get("possessionTimeOpponent"))
        return a / (a + b) if a is not None and b is not None and a + b else None
    num, den = (x.strip() for x in field.split("/"))
    return _ratio(st, num, den)


def _load_indicators():
    return json.loads((DIR / "indicators.json").read_bytes())["indicators"]


INDICATORS = _load_indicators()


def season_values(ctx, key, s, teams):
    out = {}
    for t in teams:
        v = indicator(ctx, key, t, s)
        if v is not None:
            out[t] = v
    return out


def percentile(values, team, higher_is_better):
    """Share of the season's teams this team is better than (0-100), oriented so higher always means better."""
    if team not in values or len(values) < 20:
        return None
    mine = values[team]
    better = sum(1 for v in values.values() if (v < mine if higher_is_better else v > mine))
    return round(100 * better / (len(values) - 1))


def profile(ctx, t, s, keys, fbs):
    """Indicator values with national percentiles among FBS teams in the same season."""
    out = {}
    for k in keys:
        vals = season_values(ctx, k, s, fbs)
        spec = INDICATORS[k]
        v = vals.get(t)
        out[k] = {"label": spec["label"], "value": None if v is None else round(v, 4),
                  "percentile": percentile(vals, t, spec["higher_is_better"]), "teams": len(vals),
                  "higher_is_better": spec["higher_is_better"]}
    return out


# ---------------------------------------------------------------------------------------------------- filing
def file_all(imp, data=None, concepts=None):
    """File every department entry with links to the concept it deepens, related entries and sources. Returns a report."""
    data = data or load()
    if concepts is None:
        concepts = json.loads((ROOT / "data/knowledge/football-concepts.json").read_bytes())
    problems = validate(data, concepts)
    if problems:
        raise ValueError("expertise departments invalid: " + "; ".join(problems[:5]))
    concept_rid = {c["id"]: cfa_id(c["kind"], "football-concepts/" + c["id"]) for c in concepts["entries"]}
    rid = {e["id"]: record_id(e) for _, e in entries(data)}
    target = {**concept_rid, **rid}
    from . import public_knowledge
    ineligible = public_knowledge.ineligible_hosts()  # the one source-eligibility policy (also used by public knowledge)
    src_rid, eligible = {}, {}
    src_ev = imp.evidence(DIR / "sources.json", "Expertise department sources (public search summaries)")
    for s in data["sources"]["sources"]:
        src_rid[s["id"]] = cfa_id("source", "public-web/" + s["id"])
        eligible[s["id"]] = public_knowledge.source_eligibility(s["url"], ineligible)
        imp.file({"record_id": src_rid[s["id"]], "kind": "source", "title": s["title"][:140], "scope": "metadata",
                  "payload": {**s, "accessed": data["sources"]["accessed"], "method": data["sources"]["method"],
                              "independence_group": "public-web:" + s["publisher"], "eligibility": eligible[s["id"]]},
                  "source_ids": ["public-web-references"], "facets": {"subject": ["sources", "football expertise"]},
                  "verification": "verified", "provenance": "observed", "links": [imp.link("documents", src_ev)]})
    counts, filed = {}, set()
    review_path = ROOT / public_knowledge.REVIEW
    review = json.loads(review_path.read_bytes()) if review_path.exists() else None
    for dept, e in entries(data):
        e = public_knowledge.apply_record_corrections([e], review)[0]  # librarian corrections keep their history
        doc = data["departments"][dept]
        ev = imp.evidence(DIR / f"{dept}.json", f"Expertise department: {doc['title']}")
        epistemic, verification = STATUS[e["evidence_status"]]
        support = supporting_sources(e, eligible)
        if e.get("sources") and not support:  # learned only from references that cannot count as support
            verification = "unresolved"
            e = {**e, "source_eligibility": "no eligible supporting source: every reference is excluded, terms-pending "
                                            "or defunct; the references are kept as historical references"}
        payload = {**e, "department": dept, "department_title": doc["title"], "authorship": doc["authorship"],
                   "related_records": [{"key": r, "record_id": target[r]} for r in e.get("related", [])],
                   "indicator_definitions": [{"key": k, **INDICATORS[k]} for k in e.get("indicators", [])],
                   "indicator_note": INDICATOR_NOTE}
        links = [imp.link("documents", ev)]
        if e.get("deepens"):
            links.append(imp.link("qualifies", concept_rid[e["deepens"]]))
        # Mutual relations are allowed; an entry links to the ones already filed and the payload names all of them.
        links += [imp.link("related_to", target[r]) for r in e.get("related", []) if r in concept_rid or r in filed]
        links += public_knowledge.reference_links(imp, e.get("sources", []), src_rid, eligible)
        imp.file({"record_id": rid[e["id"]], "kind": KINDS[e["kind"]], "title": e["title"][:140], "payload": payload,
                  "source_ids": ["cfa-editorial"],
                  "facets": {"subject": ["football knowledge", "expertise", dept], "discipline": ["Football Expertise"],
                             "scheme": [e["id"]]},
                  "epistemic": epistemic, "verification": verification, "provenance": "derived", "links": links})
        filed.add(e["id"])
        counts[dept] = counts.get(dept, 0) + 1
    return {"entries": sum(counts.values()), "by_department": counts, "sources": len(src_rid),
            "indicators": len(INDICATORS), "not_in_catalog": data["indicators"]["not_in_catalog"]}


def supporting_sources(entry, eligible):
    """The entry's references that count as supporting evidence under the shared source-eligibility policy."""
    return [s for s in entry.get("sources", []) if eligible.get(s) == "eligible"]


def source_eligibility(data=None):
    """Eligibility of every expertise source key ('eligible' or the reason it cannot count as support)."""
    from . import public_knowledge
    data = data or load()
    ineligible = public_knowledge.ineligible_hosts()
    return {s["id"]: public_knowledge.source_eligibility(s["url"], ineligible) for s in data["sources"]["sources"]}


def coverage(data=None):
    """Department, topic and indicator coverage for the RC and the traceability matrix. A public source counts only when
    it is eligible as support; entries whose every reference is ineligible are counted separately."""
    data = data or load()
    eligible = source_eligibility(data)
    out = {}
    for d in DEPARTMENTS:
        es = data["departments"][d]["entries"]
        out[d] = {"entries": len(es), "topics": sorted({e["topic"] for e in es}),
                  "with_indicators": sum(1 for e in es if e.get("indicators")),
                  "deepening_library": sum(1 for e in es if e.get("deepens")),
                  "with_public_sources": sum(1 for e in es if supporting_sources(e, eligible)),
                  "with_only_ineligible_sources": sum(1 for e in es if e.get("sources") and not supporting_sources(e, eligible))}
    used = {i for _, e in entries(data) for i in e.get("indicators", [])}
    return {"departments": out, "total": sum(v["entries"] for v in out.values()),
            "indicators_used": len(used), "indicators_defined": len(INDICATORS),
            "median_explanation_words": statistics.median(len(e["explanation"].split()) for _, e in entries(data))}
