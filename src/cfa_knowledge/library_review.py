"""Blinded independent review packages (2026-12-11): one self-contained file per external reviewer.

Built from the 60-item library review package. Each item carries the full record, its classification, its relationships
(with target titles) and its cited public references with each host's status. The original auditor's verdict
(flagged_by_audit) is withheld and item order is randomized per reviewer.

Every part of an item (record body, title, type, classification, verification label, relationships and cited sources)
comes from the one catalog generation given, read in a single snapshot and identified in the package (``catalog_state``).
The review package supplies only which records to include. Before 2026-12-12 bodies and labels were taken from the review
package while relationships came from the catalog, which mixed two states (finding LAF-e72f786c89, independent
verification 2026-12-12). The packages sent on 2026-12-11 stay on file as historical packages.

    python -m cfa_knowledge.library_review <catalog_dir> <out_dir>
"""
import hashlib, json, sqlite3, sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[2]
REVIEWERS = (("ChatGPT Work", "chatgpt-work"), ("Grok", "grok"))


def build(cat, out, root=ROOT):
    cat, out, root = Path(cat), Path(out), Path(root)
    out.mkdir(parents=True, exist_ok=True)

    pkg = json.loads((root / "data/knowledge/library/review-package.json").read_text())
    std = json.loads((root / "data/knowledge/library/filing-standards.json").read_text())
    hosts = json.loads((root / "data/knowledge/public/discovery-sources.json").read_text())["hosts"]
    c = sqlite3.connect(f"file:{cat/'catalog.sqlite'}?mode=ro", uri=True, isolation_level=None)
    c.execute("BEGIN")  # one read snapshot: every body, label and edge below comes from the same catalog state
    state = catalog_state(c)
    from . import public_knowledge
    ineligible = public_knowledge.ineligible_hosts()  # the shared source-eligibility policy


    def current(rid):
        r = c.execute("SELECT r.kind, v.title, v.sha256, r.cabinet, r.drawer FROM records r JOIN versions v "
                      "ON v.record_id=r.id AND v.version=r.current_version WHERE r.id=?", (rid,)).fetchone()
        return r


    def host_status(url):
        h = (urlparse(url).hostname or "").lower()
        if public_knowledge.source_eligibility(url, ineligible) == "defunct":
            return "defunct host (kept as a historical reference; it does not count as support)"
        for e in hosts:
            if h == e["host"] or h == e["host"].removeprefix("www.") or "www." + h == e["host"]:
                if e["status"] == "excluded":
                    return "excluded host (the record cites it; reviewers may not use it)"
                u = e.get("use") or {}
                return "approved host" + ("" if u.get("manual_study") else " - terms pending: citation only, not for study")
        return "not in host register (may be cited as a reference)"


    SOURCE_KEYS = {}
    for s in json.loads((root / "data/knowledge/expertise/sources.json").read_text())["sources"]:
        SOURCE_KEYS[s["id"]] = s
    for s in json.loads((root / "data/knowledge/public-knowledge.json").read_text())["sources"]:
        SOURCE_KEYS.setdefault(s["id"], s)
    for b in sorted((root / "data/knowledge/public/batches").glob("*.json")):
        for s in json.loads(b.read_text())["sources"]:
            SOURCE_KEYS.setdefault(s["id"], s)


    def relationships(rid):
        rels, srcs = [], []
        ver = c.execute("SELECT current_version FROM records WHERE id=?", (rid,)).fetchone()[0]
        for pred, tgt in c.execute("SELECT predicate, target FROM edges WHERE record_id=? AND version=? ORDER BY predicate, target",
                                   (rid, ver)):
            t = current(tgt)
            if t and t[0] == "source":
                body = json.loads((cat / "objects" / f"{t[2]}.json").read_text())
                if body.get("url"):
                    srcs.append({"key": body.get("id"), "title": body.get("title"), "url": body["url"],
                                 "publisher": body.get("publisher"), "how_used": body.get("review"),
                                 "host_status": host_status(body["url"])})
                    continue
            rels.append({"predicate": pred, "target": tgt, "target_type": t[0] if t else None,
                         "target_title": t[1] if t else None,
                         "target_classification": f"{t[3]}/{t[4]}" if t else None})
        # Incoming support (independent audit reconciliation 2026-12-11): a concept-library record is supported by the
        # knowledge claims that point at it, and those claims carry the references. Reviewers see both.
        for (claimant, pred) in c.execute(
                "SELECT e.record_id, e.predicate FROM edges e JOIN records r ON r.id=e.record_id AND r.current_version=e.version "
                "WHERE e.target=? AND e.predicate IN ('supports','qualifies') ORDER BY e.record_id", (rid,)):
            t = current(claimant)
            rels.append({"predicate": pred, "direction": "incoming", "source_record": claimant, "target_type": t[0] if t else None,
                         "target_title": t[1] if t else None, "target_classification": f"{t[3]}/{t[4]}" if t else None})
            cver = c.execute("SELECT current_version FROM records WHERE id=?", (claimant,)).fetchone()[0]
            for (tgt,) in c.execute("SELECT target FROM edges WHERE record_id=? AND version=? AND predicate='derived_from'",
                                    (claimant, cver)):
                s = current(tgt)
                if s and s[0] == "source":
                    body = json.loads((cat / "objects" / f"{s[2]}.json").read_text())
                    if body.get("url") and body.get("id") not in {x["key"] for x in srcs}:
                        srcs.append({"key": body.get("id"), "title": body.get("title"), "url": body["url"],
                                     "publisher": body.get("publisher"), "how_used": body.get("review"),
                                     "host_status": host_status(body["url"]), "via": claimant})
        return rels, srcs


    def standard_for(kind):
        t = std["types"].get(kind, {})
        keep = ("authoritative_classification", "cabinet_name", "drawer", "information_class", "required_fields",
                "required_relationships", "relationships", "sources", "correction")
        return {k: t.get(k) for k in keep if k in t}


    def filed(rid):
        """The record as this catalog generation holds it (body, label, type, classification, version)."""
        row = c.execute("SELECT r.kind, r.cabinet, r.drawer, r.current_version, v.title, v.sha256, v.epistemic, "
                        "v.verification FROM records r JOIN versions v ON v.record_id=r.id AND v.version=r.current_version "
                        "WHERE r.id=?", (rid,)).fetchone()
        if row is None:
            raise ValueError(f"{rid} is not in the catalog generation {state['state_sha256'][:12]}")
        kind, cabinet, drawer, version, title, sha, epistemic, verification = row
        body = json.loads((cat / "objects" / f"{sha}.json").read_text())
        return {"type": kind, "classification": f"{cabinet}/{drawer}", "information_class": epistemic,
                "verification_status": verification, "title": title, "record": body, "version": version, "sha256": sha}

    items, kinds = [], set()
    for it in pkg["items"]:
        rec = filed(it["record_id"])
        rels, srcs = relationships(it["record_id"])
        payload_sources = list(rec["record"].get("sources") or rec["record"].get("source_ids") or [])
        embedded = rec["record"].get("public_knowledge")
        if isinstance(embedded, dict):  # keys embedded in the public-knowledge statement were not shown before 2026-12-11
            payload_sources += [k for k in embedded.get("sources") or [] if k not in payload_sources]
        keyed = {s["key"] for s in srcs}
        for k in payload_sources if isinstance(payload_sources, list) else []:
            if isinstance(k, str) and k not in keyed and k in SOURCE_KEYS:
                s = SOURCE_KEYS[k]
                srcs.append({"key": k, "title": s.get("title"), "url": s.get("url"), "publisher": s.get("publisher"),
                             "how_used": s.get("review") or s.get("source_type"), "host_status": host_status(s.get("url", ""))})
        kinds.add(rec["type"])
        items.append({"record_id": it["record_id"], "title": rec["title"], "type": rec["type"],
                      "classification": rec["classification"], "information_class": rec["information_class"],
                      "verification_status": rec["verification_status"], "record": rec["record"],
                      "record_version": rec["version"], "record_sha256": rec["sha256"],
                      "relationships": rels, "cited_sources": srcs})
        assert "flagged_by_audit" not in json.dumps(items[-1])

    DIMENSIONS = {
        "factual": ["correct", "incorrect", "partly_correct", "uncertain"],
        "classification": ["correct", "incorrect", "uncertain"],
        "evidence_quality": ["adequate", "weak", "inadequate", "uncertain"],
        "relationships": ["meaningful", "questionable", "uncertain"],
        "uncertainty_stated": ["appropriate", "understated", "overstated", "uncertain"],
        "qualification": ["appropriate", "overstated", "understated", "uncertain"],
    }
    INSTRUCTIONS = [
        "Work alone. Do not consult another reviewer's answers, and do not look up this project's own audit findings, "
        "correction ledger or earlier reviews (data/knowledge/library/findings.json, quarantine.json, administration-report.json, "
        "docs/knowledge/library/*). The package deliberately withholds the original auditor's verdict.",
        "Examine every item on six dimensions: factual accuracy; classification (is the cabinet/drawer and type right under the "
        "filing standard included with the item); evidence quality (do the cited sources actually support the statement); "
        "relationships (are the listed links meaningful and correctly typed); uncertainty (does the record state what is not "
        "known); qualification (are conclusions worded no more strongly than the evidence allows).",
        "Evidence standard: ordinary, established football knowledge does not need a formal academic citation; a practical "
        "public reference is enough. Disputed historical claims, program-specific tactical conclusions and original research "
        "need stronger evidence (official or primary sources, or two independent references).",
        "Cite https URLs only. Do not cite ESPN, CBS Sports or Sports-Reference (excluded hosts). Football Study Hall and "
        "X&O Labs may be named but not studied (terms pending). Do not use paid or members-only material, and never quote "
        "more than 25 words from any source.",
        "Do not supply restricted person-level information. Unknown information must remain unknown: answer 'uncertain' "
        "rather than guessing, and explain what evidence would settle it.",
        "Every verdict other than correct/adequate/meaningful/appropriate needs notes saying what is wrong and the "
        "proposed correction (correct, qualify, reclassify, or quarantine).",
        "Your agreement with the record, or with another AI reviewer, is not proof of accuracy. Disagreements and negative "
        "findings are routed to the project's librarian and correction lifecycle; nothing you write changes a record directly.",
    ]


    def template(reviewer, seed):
        return {"reviewer": reviewer, "package_seed": seed, "package_id": None, "independently_written": True,
                "completed_at": "<ISO-8601 timestamp>", "method_statement": "<how you checked; tools or browsing used>",
                "verdicts": [{"record_id": "<id>", **{d: " | ".join(v) for d, v in DIMENSIONS.items()},
                              "proposed_action": "none | correct | qualify | reclassify | quarantine",
                              "proposed_text": "<replacement wording, in your own words, if any>",
                              "notes": "<what is wrong and why; what would settle it if uncertain>",
                              "sources": ["https://..."]}]}


    for reviewer, slug in REVIEWERS:
        seed = pkg["seed"]
        order = sorted(items, key=lambda i: hashlib.sha256(f"{slug}:{i['record_id']}".encode()).hexdigest())
        body = {"schema": "cfa-blind-review-package/1", "package_id": f"library-review-{seed}-{slug}",
                "package_seed": seed, "prepared_for": reviewer, "prepared_at": "2026-12-11",
                "source_package": "data/knowledge/library/review-package.json (60 items, seed 20261211; record selection only)",
                "catalog_state": state,
                "record_state": "every record body, label, relationship and source is from the catalog generation in "
                                "catalog_state, read in one snapshot",
                "blinding": "The original auditor's verdict for each item is withheld from this file. Item order is randomized "
                            "per reviewer. The project's repository is public, so blinding depends on reviewers following the "
                            "instruction not to consult the project's audit files.",
                "instructions": INSTRUCTIONS, "dimensions": DIMENSIONS,
                "filing_standards": {k: standard_for(k) for k in sorted(kinds)},
                "host_rules": [{"host": h["host"], "status": h["status"], "use": h.get("use")} for h in hosts],
                "items": order, "response_template": template(reviewer, seed) | {"package_id": f"library-review-{seed}-{slug}"}}
        Path(out / f"library-review-{slug}.json").write_text(json.dumps(body, indent=1, ensure_ascii=False) + "\n")
    c.execute("COMMIT")
    c.close()
    return out


def catalog_state(c):
    """Identifies one catalog generation: the latest publication generation, the outbox position and a digest of every
    record's current version."""
    h = hashlib.sha256()
    count = 0
    for rid, ver, sha in c.execute("SELECT r.id, r.current_version, v.sha256 FROM records r JOIN versions v ON "
                                   "v.record_id=r.id AND v.version=r.current_version ORDER BY r.id"):
        h.update(f"{rid}\t{ver}\t{sha}\n".encode())
        count += 1
    gen = c.execute("SELECT max(generation) FROM generations").fetchone()[0]
    outbox = c.execute("SELECT coalesce(max(seq),0) FROM outbox").fetchone()[0]
    return {"publication_generation": gen, "outbox_seq": outbox, "records": count, "state_sha256": h.hexdigest()}


def consistent(package_path, catalog_dir):
    """Problems where a built package disagrees with the catalog generation it names (empty list when consistent)."""
    body = json.loads(Path(package_path).read_text())
    c = sqlite3.connect(f"file:{Path(catalog_dir)/'catalog.sqlite'}?mode=ro", uri=True)
    problems = []
    if body.get("catalog_state") != catalog_state(c):
        problems.append("package names a different catalog generation")
    for it in body["items"]:
        row = c.execute("SELECT r.current_version, v.sha256, v.verification, r.kind FROM records r JOIN versions v ON "
                        "v.record_id=r.id AND v.version=r.current_version WHERE r.id=?", (it["record_id"],)).fetchone()
        if row is None or (it.get("record_version"), it.get("record_sha256"), it["verification_status"], it["type"]) != row:
            problems.append(f"{it['record_id']}: body or label is not the generation's current version")
    c.close()
    return problems


if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2])
