"""Independent library audit of a Records Room catalog (Library Administration, tenth responsibility).

The auditor deliberately does not use the filing code. It opens the SQLite catalog read-only, re-hashes the
content-addressed object files itself, and judges every record against two published, machine-readable
documents rather than the constants in catalog.py:

- src/cfa_knowledge/registry.json (the 162-type registry: one owning cabinet and drawer per type), and
- data/knowledge/library/filing-standards.json (required fields, permitted relationships, association rules,
  semantic rules and source restrictions).

So a filing defect that the filing code would not notice (because the same code wrote it) can still be found here.
It never writes to the catalog. Findings are observations with evidence, not corrections: correction and closure
follow the lifecycle in cfa_knowledge.library.

Categories: catalog, collection, relationship, knowledge, research, source, operational.
Severity: critical (integrity or permission violation that blocks publication), high (wrong information or broken
structure), medium (needs librarian review), info (recorded condition, no action required).
"""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import time
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REGISTRY = HERE / "registry.json"
STANDARDS = ROOT / "data/knowledge/library/filing-standards.json"
LIBRARIAN_REVIEW = ROOT / "data/knowledge/library/librarian-review.json"
SEVERITIES = ("critical", "high", "medium", "info")
CATEGORIES = ("catalog", "collection", "relationship", "knowledge", "research", "source", "operational")
STALE_PUBLICATION_SECONDS = 86400  # an accepted change unpublished for longer than a day is incomplete publication
SAMPLE = 8  # record ids kept per finding as evidence; counts are always complete
ID_PATTERN = re.compile(r"^urn:cfa:[a-z0-9_]+:[^\s]+$")
URL = re.compile(r"https?://([A-Za-z0-9.-]+)")


def _sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def load_standards(path=STANDARDS):
    return json.loads(Path(path).read_text())


class Audit:
    """One audit run. `findings` is the list of results; `coverage` says what was examined."""

    def __init__(self, catalog_dir, standards=None, registry=None, generation_dir=None, history_seal=None, librarian_review=None):
        self.dir = Path(catalog_dir)
        self.db = self.dir / "catalog.sqlite"
        self.objects = self.dir / "objects"
        self.standards = standards or load_standards()
        self.registry = registry or json.loads(REGISTRY.read_text())
        self.generation_dir = Path(generation_dir) if generation_dir else None
        self.history_seal = history_seal
        self.findings = []
        self.coverage = {"checks": [], "records_structurally_checked": 0, "payloads_rehashed": 0,
                         "records_semantically_checked": 0, "by_cabinet": {}, "by_drawer": {}}
        self._payload_cache = {}
        self.shared_title_reviews = []
        self.librarian_reviews = []
        review = Path(librarian_review) if librarian_review else LIBRARIAN_REVIEW
        self.librarian_review = json.loads(review.read_text()) if review.exists() else {}

    # ------------------------------------------------------------------ helpers
    def _connect(self):
        c = sqlite3.connect(f"file:{self.db}?mode=ro", uri=True)
        c.row_factory = sqlite3.Row
        return c

    def find(self, category, check, severity, summary, records=(), count=None, function=None, evidence=None,
             correction=None):
        assert category in CATEGORIES and severity in SEVERITIES, (category, severity)
        records = list(records)
        self.findings.append({
            "category": category, "check": check, "severity": severity, "summary": summary,
            "count": len(records) if count is None else count, "records": records[:SAMPLE],
            "function": function or self.standards["checks"].get(check, {}).get("function", "chief"),
            "evidence": evidence or {}, "proposed_correction": correction,
            "deterministic": self.standards["checks"].get(check, {}).get("deterministic", False)})

    def _shared_title_exempt(self, rids, rule):
        """True only when every condition of the owner-approved shared-title exemption holds for this group."""
        pay = {r: self.payload(self.active[r]["sha256"]) for r in rids}
        if any(not isinstance(p, dict) for p in pay.values()):
            return False, "a payload is unreadable"
        key, deep = rule["library_key"], rule["profile_field"]
        keys = [pay[r].get(key) for r in rids]
        if len(set(rids)) != len(rids) or None in keys or len(set(keys)) != len(keys):
            return False, "record identities or library keys are not distinct"
        parents = [r for r in rids if not pay[r].get(deep)]
        if len(parents) != 1:
            return False, f"{len(parents)} parent concepts in the group (exactly one is required)"
        parent = parents[0]
        std_type = self.standards["types"].get(self.records[parent]["kind"], {})
        for r in rids:
            rec = self.records[r]
            if std_type and (rec["cabinet"] != std_type.get("cabinet") or rec["drawer"] != std_type.get("drawer")):
                return False, f"{r} is not filed in the type's cabinet and drawer"
            if r == parent:
                if not pay[r].get(rule["parent_classification"]):
                    return False, "the parent concept has no classification"
                continue
            if pay[r].get(deep) != pay[parent].get(key):
                return False, f"{r} does not name the parent concept it deepens"
            version = self.records[r]["current_version"]
            if not any(e["record_id"] == r and e["version"] == version and e["predicate"] == rule["parent_relationship"]
                       and e["target"] == parent for e in self.edges):
                return False, f"{r} has no '{rule['parent_relationship']}' relationship to the parent concept"
            if not pay[r].get(rule["profile_classification"]):
                return False, f"{r} has no classification"
        shas = [self.active[r]["sha256"] for r in rids]
        texts = [_norm(pay[r].get(rule["content_field"]) or "") for r in rids]
        if len(set(shas)) != len(shas) or "" in texts or len(set(texts)) != len(texts):
            return False, "duplicate content: identical payloads or definitions"
        targets = defaultdict(set)
        for a in self.aliases:
            targets[(a["namespace"], a["key"])].add(a["record_id"])
        if any(len(v) > 1 and v & set(rids) for v in targets.values()):
            return False, "an alias resolves to more than one record"
        kind = self.records[parent]["kind"]
        holders = defaultdict(set)
        for r, v in self.active.items():
            if self.records[r]["kind"] == kind:
                q = self.payload(v["sha256"])
                if isinstance(q, dict) and q.get(key) in keys:
                    holders[q.get(key)].add(r)
        if any(len(v) > 1 for v in holders.values()):
            return False, "a library key resolves to more than one record"
        return True, "linked concept and in-depth profile (owner-approved shared-title exemption)"

    def ran(self, check):
        self.coverage["checks"].append(check)

    def payload(self, sha):
        if sha not in self._payload_cache:
            path = self.objects / f"{sha}.json"
            try:
                raw = path.read_bytes()
                self._payload_cache[sha] = json.loads(raw) if _sha(raw) == sha else None
            except (OSError, ValueError):
                self._payload_cache[sha] = None
        return self._payload_cache[sha]

    # ------------------------------------------------------------------ run
    def run(self, semantic=True):
        started = time.time()
        timings = {}
        with self._connect() as c:
            self._load(c)
            for name in ("catalog", "collection", "relationship", "source", "operational"):
                t = time.time()
                getattr(self, f"_{name}")(c)
                timings[name] = round(time.time() - t, 2)
            if semantic:
                t = time.time()
                self._knowledge(c)
                self._research(c)
                self._reconciliation(c)
                timings["knowledge_and_research"] = round(time.time() - t, 2)
        self.coverage["seconds"] = round(time.time() - started, 2)
        self.coverage["timings"] = timings
        return self.result()

    def result(self):
        by_sev = Counter(f["severity"] for f in self.findings)
        by_cat = Counter(f["category"] for f in self.findings)
        return {"schema": "cfa-library-audit/1", "catalog": str(self.dir), "counts": self.counts,
                "coverage": self.coverage, "findings": self.findings, "shared_title_reviews": self.shared_title_reviews,
                "librarian_reviews": self.librarian_reviews,
                "summary": {"findings": len(self.findings), "by_severity": dict(by_sev), "by_category": dict(by_cat),
                            "affected_records": sum(f["count"] for f in self.findings if f["severity"] != "info")}}

    def _load(self, c):
        self.records = {r["id"]: dict(r) for r in c.execute("SELECT * FROM records")}
        self.versions = defaultdict(dict)
        for v in c.execute("SELECT * FROM versions"):
            self.versions[v["record_id"]][v["version"]] = dict(v)
        self.current = {}
        for rid, r in self.records.items():
            v = self.versions.get(rid, {}).get(r["current_version"])
            if v:
                self.current[rid] = v
        self.edges = [dict(e) for e in c.execute("SELECT * FROM edges")]
        self.aliases = [dict(a) for a in c.execute("SELECT * FROM aliases")]
        last = {}
        for row in c.execute("SELECT record_id, action FROM control WHERE action IN ('withdraw','restore') ORDER BY seq"):
            last[row[0]] = row[1]
        # Quarantined (withdrawn) records keep their history but are out of public retrieval: they are reported once as
        # quarantined and not re-raised by the content checks below.
        self.quarantined = {rid for rid, action in last.items() if action == "withdraw"}
        self.active = {rid: v for rid, v in self.current.items() if rid not in self.quarantined}
        self.counts = {"records": len(self.records), "versions": sum(len(v) for v in self.versions.values()),
                       "relationships": len(self.edges)}
        cab, dra = Counter(), Counter()
        for r in self.records.values():
            cab[r["cabinet"]] += 1
            dra[f"{r['cabinet']}/{r['drawer']}"] += 1
        self.coverage["by_cabinet"], self.coverage["by_drawer"] = dict(sorted(cab.items())), dict(sorted(dra.items()))
        self.coverage["records_structurally_checked"] = len(self.records)

    # ------------------------------------------------------------------ catalog integrity
    def _catalog(self, c):
        types = self.registry["types"]
        for check, test in (
                ("unknown_record_type", lambda r: r["kind"] not in types),
                ("wrong_cabinet", lambda r: r["kind"] in types and types[r["kind"]]["cabinet"] != r["cabinet"]),
                ("wrong_drawer", lambda r: r["kind"] in types and types[r["kind"]]["cabinet"] == r["cabinet"]
                 and types[r["kind"]]["drawer"] != r["drawer"]),
                ("malformed_identity", lambda r: not ID_PATTERN.match(r["id"]))):
            self.ran(check)
            bad = [rid for rid, r in self.records.items() if test(r)]
            if bad:
                sev = "high" if check != "malformed_identity" else "medium"
                self.find("catalog" if check in ("unknown_record_type", "malformed_identity") else "collection", check, sev,
                          f"{len(bad)} record(s) fail {check.replace('_', ' ')} against the type registry", bad,
                          evidence={"example": {k: self.records[bad[0]][k] for k in ("kind", "cabinet", "drawer")}},
                          correction="restore the catalog from the last verified backup (the filing code refuses this state)")
        self.ran("current_pointer_missing")
        missing = [rid for rid, r in self.records.items() if r["current_version"] not in self.versions.get(rid, {})]
        if missing:
            self.find("catalog", "current_pointer_missing", "critical",
                      f"{len(missing)} catalog entr(ies) point to a version that does not exist (missing record)", missing,
                      correction="restore from the last verified backup")
        self.ran("version_without_catalog_entry")
        orphans = [rid for rid in self.versions if rid not in self.records]
        if orphans:
            self.find("catalog", "version_without_catalog_entry", "critical",
                      f"{len(orphans)} record version(s) have no catalog entry", orphans,
                      correction="restore from the last verified backup")
        self.ran("location_mismatch")
        locs = {(r["record_id"], r["version"]): dict(r) for r in c.execute("SELECT * FROM locations")}
        wrong, absent = [], []
        for rid, vs in self.versions.items():
            for n, v in vs.items():
                loc = locs.get((rid, n))
                if not loc:
                    absent.append(rid)
                elif loc["backend"] == "file" and loc["locator"] != v["sha256"] + ".json":
                    wrong.append(rid)
        if wrong:
            self.find("catalog", "location_mismatch", "critical",
                      f"{len(wrong)} version(s) have a storage reference that does not match their content hash "
                      "(incorrect catalog reference)", wrong, correction="restore from the last verified backup")
        if absent:
            self.find("catalog", "location_mismatch", "critical", f"{len(absent)} version(s) have no storage location", absent)
        self.ran("object_without_catalog_entry")
        if self.objects.exists():
            referenced = {v["sha256"] for vs in self.versions.values() for v in vs.values()}
            stray = [p.name for p in self.objects.iterdir() if p.suffix == ".json" and p.stem not in referenced]
            if stray:
                self.find("catalog", "object_without_catalog_entry", "high",
                          f"{len(stray)} stored object(s) are not referenced by any catalog version (records without "
                          "catalog entries)", stray, evidence={"example": stray[0]},
                          correction="investigate origin; file through intake or remove the stray object")
        self.ran("information_type_facet")
        facet_kinds = defaultdict(set)
        for row in c.execute("SELECT f.record_id, f.value FROM facets f JOIN records r ON r.id=f.record_id AND "
                             "f.version=r.current_version WHERE f.facet='information_type'"):
            facet_kinds[row[0]].add(row[1])
        bad = [rid for rid, r in self.records.items() if rid in self.current and r["kind"] not in facet_kinds.get(rid, set())]
        if bad:
            self.find("catalog", "information_type_facet", "high",
                      f"{len(bad)} record(s) are missing their information-type index entry", bad)
        self.ran("search_index")
        indexed = {(r[0], r[1]) for r in c.execute("SELECT record_id, version FROM search")}
        bad = [rid for rid, v in self.current.items() if (rid, v["version"]) not in indexed]
        if bad:
            self.find("catalog", "search_index", "high",
                      f"{len(bad)} current record(s) cannot be found through search (broken retrieval path)", bad)
        self.ran("alias_target")
        bad = [f"{r['namespace']}:{r['key']}" for r in c.execute("SELECT * FROM aliases")
               if r["record_id"] not in self.records]
        if bad:
            self.find("catalog", "alias_target", "high", f"{len(bad)} provider alias(es) resolve to no record", bad)
        alias_kinds = self.standards.get("alias_kinds", {})
        mis = [f"{r['namespace']}:{r['key']}" for r in c.execute("SELECT * FROM aliases")
               if r["record_id"] in self.records and r["namespace"] in alias_kinds
               and self.records[r["record_id"]]["kind"] not in alias_kinds[r["namespace"]]]
        if mis:
            self.find("catalog", "alias_target", "high",
                      f"{len(mis)} provider alias(es) resolve to a record of the wrong type (incorrect catalog reference)", mis)

    # ------------------------------------------------------------------ collection integrity
    def _collection(self, c):
        self.ran("payload_hash")
        corrupt, length = [], []
        for rid, vs in self.versions.items():
            for v in vs.values():
                path = self.objects / f"{v['sha256']}.json"
                try:
                    raw = path.read_bytes()
                except OSError:
                    corrupt.append(rid)
                    continue
                self.coverage["payloads_rehashed"] += 1
                if _sha(raw) != v["sha256"]:
                    corrupt.append(rid)
                elif v["byte_length"] is not None and len(raw) != v["byte_length"]:
                    length.append(rid)
        if corrupt:
            self.find("collection", "payload_hash", "critical",
                      f"{len(corrupt)} record version(s) are damaged, missing or corrupted (bytes do not match hash)", corrupt,
                      correction="restore the object store from the last verified backup")
        if length:
            self.find("collection", "payload_hash", "high", f"{len(length)} version(s) have a wrong recorded length", length)
        self.ran("version_sequence")
        gaps = [rid for rid, vs in self.versions.items() if sorted(vs) != list(range(1, len(vs) + 1))]
        unordered = [rid for rid, vs in self.versions.items()
                     if any(vs[n]["known_at"] < vs[n - 1]["known_at"] for n in vs if n > 1 and n - 1 in vs)]
        if gaps:
            self.find("collection", "version_sequence", "critical", f"{len(gaps)} record(s) have a gap in version history", gaps)
        if unordered:
            self.find("collection", "version_sequence", "high", f"{len(unordered)} record(s) have versions out of time order",
                      unordered)
        self.ran("history_seal")
        if self.history_seal:
            changed = []
            for rid, n, sealed in self.history_seal["versions"]:
                v = self.versions.get(rid, {}).get(n)
                if not v or _version_digest(v) != sealed:
                    changed.append(rid)
            if changed:
                self.find("collection", "history_seal", "critical",
                          f"{len(changed)} historical version(s) changed or disappeared since the last sealed audit "
                          "(unauthorized historical modification)", changed,
                          evidence={"seal_created": self.history_seal.get("created_at")},
                          correction="restore from the last verified backup; investigate the change path")
        self.ran("required_fields")
        req = self.standards["required_fields"]
        missing = defaultdict(list)
        for rid, v in self.current.items():
            fields = req.get(self.records[rid]["kind"])
            if not fields:
                continue
            p = self.payload(v["sha256"])
            if isinstance(p, dict):
                gone = [f for f in fields if f not in p]
                if gone:
                    missing[self.records[rid]["kind"]].append(rid)
        for kind, rids in missing.items():
            self.find("collection", "required_fields", "high",
                      f"{len(rids)} {kind} record(s) lack required fields {req[kind]}", rids)
        self.ran("content_classification")
        sig = self.standards["content_signatures"]
        mis = defaultdict(list)
        for rid, v in self.current.items():
            p = self.payload(v["sha256"])
            if not isinstance(p, dict):
                continue
            kind = self.records[rid]["kind"]
            for name, spec in sig.items():
                if all(k in p for k in spec["keys"]) and kind not in spec["kinds"]:
                    mis[(name, kind)].append(rid)
        for (name, kind), rids in mis.items():
            self.find("collection", "content_classification", "high",
                      f"{len(rids)} record(s) filed as {kind} carry the content signature of {name}", rids,
                      evidence={"signature": sig[name]["keys"]})
        self.ran("duplicate_identity")
        keys = self.standards["natural_keys"]
        for kind, fields in keys.items():
            seen = defaultdict(list)
            for rid, v in self.active.items():
                if self.records[rid]["kind"] != kind:
                    continue
                p = self.payload(v["sha256"])
                if not isinstance(p, dict) or any(p.get(f) in (None, "") for f in fields):
                    continue
                key = tuple(_norm(p[f]) for f in fields)
                seen[key].append(rid)
            dup = {k: v for k, v in seen.items() if len(v) > 1}
            rule = self.standards.get("shared_title_exemptions", {}).get(kind)
            if rule:
                for k in list(dup):
                    ok, reason = self._shared_title_exempt(dup[k], rule)
                    self.shared_title_reviews.append({"key": list(k), "records": dup[k], "exempt": ok, "reason": reason})
                    if ok:
                        del dup[k]
            if dup:
                recs = [r for v in dup.values() for r in v]
                self.find("collection", "duplicate_identity", "high",
                          f"{len(dup)} {kind} natural key(s) are held by more than one authoritative record", recs,
                          evidence={"key_fields": fields, "example": [list(k) for k in list(dup)[:3]]})
        self.ran("person_level_public")
        person = set(self.standards["person_level_keys"])
        bad = []
        for rid, v in self.current.items():
            p = self.payload(v["sha256"])
            if isinstance(p, dict) and person & set(_keys(p)):
                bad.append(rid)
        if bad:
            self.find("source", "person_level_public", "critical",
                      f"{len(bad)} record(s) carry person-level fields; person-level information is not permitted", bad)

    # ------------------------------------------------------------------ relationship integrity
    def _relationship(self, c):
        rules = self.standards["predicate_rules"]
        permitted = {tuple(t) for t in self.standards["permitted_relationships"]}
        broken, incompatible, unreviewed = [], defaultdict(list), defaultdict(list)
        self.ran("broken_relationship")
        self.ran("incompatible_relationship")
        self.ran("unreviewed_relationship_pattern")
        for e in self.edges:
            src = self.records.get(e["record_id"])
            tgt = self.records.get(e["target"])
            if not tgt or e["target_version"] not in self.versions.get(e["target"], {}):
                broken.append(e["record_id"])
                continue
            if not src:
                continue
            rule = rules.get(e["predicate"], {})
            if ("targets" in rule and tgt["kind"] not in rule["targets"]) or \
                    ("sources" in rule and src["kind"] not in rule["sources"]) or \
                    (rule.get("same_kind") and src["kind"] != tgt["kind"]):
                incompatible[(src["kind"], e["predicate"], tgt["kind"])].append(e["record_id"])
            elif (src["kind"], e["predicate"], tgt["kind"]) not in permitted:
                unreviewed[(src["kind"], e["predicate"], tgt["kind"])].append(e["record_id"])
        if broken:
            self.find("relationship", "broken_relationship", "critical",
                      f"{len(broken)} relationship(s) point to a record version that does not exist", broken)
        for triple, rids in incompatible.items():
            self.find("relationship", "incompatible_relationship", "high",
                      f"{len(rids)} relationship(s) {triple[0]} -{triple[1]}-> {triple[2]} join incompatible record types",
                      rids, evidence={"pattern": list(triple)})
        for triple, rids in unreviewed.items():
            self.find("relationship", "unreviewed_relationship_pattern", "medium",
                      f"{len(rids)} relationship(s) use the unreviewed pattern {triple[0]} -{triple[1]}-> {triple[2]}",
                      rids, evidence={"pattern": list(triple)})
        self.ran("dependency_cycle")
        graph = defaultdict(set)
        for e in self.edges:
            if e["dependency"]:
                graph[e["record_id"]].add(e["target"])
        cyc = _cycles(graph)
        if cyc:
            self.find("relationship", "dependency_cycle", "high",
                      f"{len(cyc)} record(s) participate in a prohibited dependency cycle", sorted(cyc))
        self.ran("missing_required_relationship")
        out = defaultdict(set)
        for e in self.edges:
            src = self.records.get(e["record_id"])
            tgt = self.records.get(e["target"])
            if src and tgt and e["version"] == src["current_version"]:
                out[e["record_id"]].add((e["predicate"], tgt["kind"]))
        for kind, needs in self.standards["required_relationships"].items():
            for need in needs:
                pred, tkind = need.split(":")
                lack = [rid for rid, r in self.records.items() if r["kind"] == kind and rid in self.current
                        and (pred, tkind) not in out.get(rid, set())]
                if lack:
                    self.find("relationship", "missing_required_relationship", "medium",
                              f"{len(lack)} {kind} record(s) lack a required {pred} relationship to a {tkind}", lack,
                              evidence={"required": need})
        self.ran("association_consistency")
        self._associations()

    def _associations(self):
        """School, season, competition and game associations that are type-valid but may be semantically wrong."""
        problems = defaultdict(list)
        for e in self.edges:
            src, tgt = self.records.get(e["record_id"]), self.records.get(e["target"])
            if not src or not tgt or e["version"] != src["current_version"] or e["record_id"] in self.quarantined:
                continue
            sv, tv = self.current.get(e["record_id"]), self.versions.get(e["target"], {}).get(e["target_version"])
            if not sv or not tv:
                continue
            sp, tp = self.payload(sv["sha256"]), self.payload(tv["sha256"])
            if not isinstance(sp, dict) or not isinstance(tp, dict):
                continue
            pair = (src["kind"], e["predicate"], tgt["kind"])
            if e["predicate"] == "belongs_to_season" and "season" in sp and "season" in tp and sp["season"] != tp["season"]:
                problems[("season association", pair)].append(e["record_id"])
            elif pair == ("forecast", "forecasts", "game"):
                if {sp.get("home_id"), sp.get("away_id")} != {tp.get("home_id"), tp.get("away_id")}:
                    problems[("forecast teams differ from the game it forecasts", pair)].append(e["record_id"])
            elif pair == ("championship", "related_to", "game"):
                if sp.get("season") != tp.get("season") or sp.get("champion_id") not in (tp.get("home_id"), tp.get("away_id")):
                    problems[("championship not consistent with its title game", pair)].append(e["record_id"])
            elif pair == ("derived_metric", "related_to", "game") and "season" in tp and sp.get("season") != tp.get("season"):
                problems[("metric season differs from its game", pair)].append(e["record_id"])
            elif pair == ("membership", "member_of", "organization") and sp.get("conference_id") and \
                    e["target"] != sp.get("conference_id"):
                problems[("membership points to a different conference than it names", pair)].append(e["record_id"])
        for (what, pair), rids in problems.items():
            self.find("relationship", "association_consistency", "high",
                      f"{len(rids)} relationship(s) {pair[0]} -{pair[1]}-> {pair[2]}: {what}", rids,
                      evidence={"pattern": list(pair)})

    # ------------------------------------------------------------------ source integrity
    def _source(self, c):
        sources = {r["id"]: dict(r) for r in c.execute("SELECT * FROM sources")}
        self.ran("source_registered")
        bad, revoked = [], []
        for rid, v in self.current.items():
            for sid in json.loads(v["sources"] or "[]"):
                s = sources.get(sid)
                if not s:
                    bad.append(rid)
                elif s["revoked"]:
                    revoked.append(rid)
        if bad:
            self.find("source", "source_registered", "critical",
                      f"{len(bad)} record(s) cite a source with no source record", bad)
        if revoked:
            self.find("source", "source_registered", "critical",
                      f"{len(revoked)} record(s) rely on a revoked source", revoked)
        self.ran("source_permission_expiry")
        expired = [sid for sid, s in sources.items() if s["expires_at"] and s["expires_at"] < _now()]
        if expired:
            self.find("source", "source_permission_expiry", "high", f"{len(expired)} source permission(s) expired", expired)
        self.ran("restricted_host_citation")
        hosts = self.standards["restricted_hosts"]
        cited = defaultdict(list)
        for rid, v in self.active.items():
            p = self.payload(v["sha256"])
            if p is None:
                continue
            for host in set(URL.findall(json.dumps(p))):
                h = host.lower()
                status = hosts.get(h) or hosts.get(h.removeprefix("www."))
                if status and rid not in cited[(h, status)]:
                    cited[(h, status)].append(rid)
        for (host, status), rids in cited.items():
            sev = "critical" if status == "excluded" else "high"
            self.find("source", "restricted_host_citation", sev,
                      f"{len(rids)} record(s) cite {host}, whose status is {status}", rids,
                      evidence={"host": host, "status": status},
                      correction="quarantine (withdraw from public retrieval) and route to the Research Librarian")
        self.ran("publication_permission")
        no_publish = {sid for sid, s in sources.items() if "publish" not in json.loads(s["grants"]).get("facts", [])}
        restricted = {rid for rid, v in self.current.items()
                      if v["scope"] == "facts" and set(json.loads(v["sources"] or "[]")) & no_publish}
        if self.generation_dir and restricted:
            exposed = sorted(rid for rid in restricted if rid in _published_ids(self.generation_dir))
            if exposed:
                self.find("source", "publication_permission", "critical",
                          f"{len(exposed)} record(s) without a publish grant appear in the public generation", exposed,
                          correction="withdraw and republish")
        visibility = self.standards.get("visibility_markers", {})
        flagged = []
        for rid, v in self.active.items():
            p = self.payload(v["sha256"])
            if isinstance(p, dict):
                vis = str(p.get(visibility.get("field", "visibility"), "")).lower()
                if vis and vis not in visibility.get("public_values", ["public"]) and \
                        not (set(json.loads(v["sources"] or "[]")) & no_publish):
                    flagged.append(rid)
        if flagged:
            self.find("source", "publication_permission", "critical",
                      f"{len(flagged)} record(s) marked restricted are filed under publishable sources (restricted "
                      "record would be public)", flagged, correction="withdraw from public retrieval and refile")

    # ------------------------------------------------------------------ operational integrity
    def _operational(self, c):
        self.ran("outbox_delivery")
        pending = c.execute("SELECT count(*) FROM outbox WHERE delivered_generation IS NULL").fetchone()[0]
        gens = c.execute("SELECT count(*) FROM generations").fetchone()[0]
        if gens == 0:
            self.find("operational", "outbox_delivery", "high", "no publication generation has been recorded", count=1)
        elif pending:
            oldest = c.execute("SELECT min(at) FROM outbox WHERE delivered_generation IS NULL").fetchone()[0]
            stale = oldest and _iso(oldest) and (_iso(_now()) - _iso(oldest)).total_seconds() > STALE_PUBLICATION_SECONDS
            self.find("operational", "outbox_delivery", "medium" if stale else "info",
                      f"{pending} accepted change(s) await publication" + (" for more than a day (incomplete publication)"
                                                                           if stale else " (within the publication window)"),
                      count=pending, evidence={"oldest_pending": oldest})
        self.ran("outbox_coverage")
        accepted = {(r[0], r[1]) for r in c.execute("SELECT record_id, version FROM outbox WHERE topic='record.accepted'")}
        uncovered = sum(1 for rid, vs in self.versions.items() for n in vs if (rid, n) not in accepted)
        if uncovered:
            self.find("operational", "outbox_coverage", "high",
                      f"{uncovered} version(s) were filed without an acceptance event (missed intake event)", count=uncovered)
        self.ran("operational_receipts")
        failed = []
        for rid, r in self.records.items():
            if r["kind"] in ("run_receipt",) and rid in self.current:
                p = self.payload(self.current[rid]["sha256"])
                if isinstance(p, dict) and (p.get("status") == "failed" or p.get("filing_failures")):
                    failed.append(rid)
        if failed:
            self.find("operational", "operational_receipts", "medium",
                      f"{len(failed)} operational receipt(s) record a failure", failed)
        self.ran("open_conflicts")
        open_cases = [rid for rid, r in self.records.items() if r["kind"] == "conflict_case" and rid in self.current
                      and self.current[rid]["verification"] == "unresolved"]
        if open_cases:
            self.find("operational", "open_conflicts", "info",
                      f"{len(open_cases)} conflict case(s) remain unresolved (documented, held for review)", open_cases)
        if self.quarantined:
            self.find("operational", "quarantine_register", "info",
                      f"{len(self.quarantined)} record(s) are quarantined (withdrawn from public retrieval, history kept)",
                      sorted(self.quarantined), function="chief")
        self.ran("sqlite_integrity")
        check = c.execute("PRAGMA quick_check").fetchone()[0]
        if check != "ok":
            self.find("operational", "sqlite_integrity", "critical", f"catalog database integrity check: {check}", count=1)

    # ------------------------------------------------------------------ knowledge integrity (semantic, deterministic)
    def _texts(self, kinds):
        for rid, v in self.active.items():
            if self.records[rid]["kind"] in kinds:
                p = self.payload(v["sha256"])
                if isinstance(p, dict):
                    yield rid, v, p, _text(p)

    def _knowledge(self, c):
        sem = self.standards["semantic_rules"]
        kinds = set(sem["knowledge_kinds"])
        checked = 0
        self.ran("football_concept_rules")
        self.ran("superseded_statements")
        self.ran("terminology_expansions")
        self.ran("epistemic_consistency")
        wrong, outdated, terms, epistemic = defaultdict(list), defaultdict(list), defaultdict(list), []
        for rid, v, p, text in self._texts(kinds):
            checked += 1
            title = (p.get("title") or self.current[rid]["title"] or "").lower()
            for rule in sem["concept_rules"]:
                if re.search(rule["subject"], title) and any(re.search(f, text) for f in rule["forbidden"]):
                    wrong[rule["id"]].append(rid)
            for rule in sem["superseded"]:
                if re.search(rule["pattern"], text) and not re.search(rule.get("unless", r"$^"), text):
                    outdated[rule["id"]].append(rid)
            for rule in sem["terminology"]:
                for m in re.finditer(rule["acronym"] + r"\s*\(([^)]+)\)", p.get("definition", "") + " " +
                                     str(p.get("explanation", ""))):
                    if not re.search(rule["expansion"], m.group(1).lower()):
                        terms[rule["acronym"]].append(rid)
            status = str(p.get("evidence_status", "")).lower()
            if v["verification"] == "verified" and (p.get("citation_needed") is True or status in sem["unverified_status"]):
                epistemic.append(rid)
        self.coverage["records_semantically_checked"] += checked
        for rule_id, rids in wrong.items():
            rule = next(r for r in sem["concept_rules"] if r["id"] == rule_id)
            self.find("knowledge", "football_concept_rules", "high",
                      f"{len(rids)} record(s) contradict the established definition: {rule['statement']}", rids,
                      evidence={"rule": rule_id}, correction="file a corrected version with a correction record")
        for rule_id, rids in outdated.items():
            rule = next(r for r in sem["superseded"] if r["id"] == rule_id)
            self.find("knowledge", "superseded_statements", "high",
                      f"{len(rids)} record(s) state as current what is outdated: {rule['statement']}", rids,
                      evidence={"rule": rule_id}, correction="file a corrected version qualified to its period")
        for acro, rids in terms.items():
            self.find("knowledge", "terminology_expansions", "high",
                      f"{len(rids)} record(s) expand {acro} incorrectly", rids)
        if epistemic:
            self.find("knowledge", "epistemic_consistency", "medium",
                      f"{len(epistemic)} record(s) are marked verified while their own evidence status says citation "
                      "needed or unverified", epistemic)
        self.ran("contradiction_register")
        self._contradictions()
        self.ran("program_specific_claims")
        schools = [n.lower() for n in self.standards.get("school_names", [])]
        scheme = re.compile(sem["scheme_terms"])
        generic = set(sem["generic_sources"])
        flagged = []
        # A record the Research Librarian reviewed for this check is not re-flagged while its statement is unchanged.
        reviewed = {d["record_id"]: d for d in self.librarian_review.get("determinations", [])
                    if d.get("check") == "program_specific_claims" and d.get("decision") in ("confirmed", "qualified")}
        for rid, v, p, text in self._texts({"knowledge_claim", "concept", "scheme_fit_hypothesis", "countermeasure"}):
            if scheme.search(text) and any(re.search(r"\b" + re.escape(s) + r"\b", text) for s in schools) and \
                    set(json.loads(v["sources"] or "[]")) <= generic and v["epistemic"] == "fact":
                d = reviewed.get(rid)
                if d and d.get("statement_sha256") == statement_sha256(p):
                    self.librarian_reviews.append({"record_id": rid, "check": "program_specific_claims",
                                                   "decision": d["decision"]})
                    continue
                flagged.append(rid)
        if flagged:
            self.find("knowledge", "program_specific_claims", "medium",
                      f"{len(flagged)} record(s) state program-specific tactical facts supported only by general "
                      "references; route to the Research Librarian", flagged)

    def _reconciliation(self, c):
        """Permanent controls added after the independent audit reconciliation of 2026-12-11.

        Deterministic: subtype consistency, relation direction, malformed or defunct source links, snapshot period labels.
        Judgment (routed to a librarian): knowledge-gap records contradicted by holdings, and research conclusions whose
        wording claims more than their outcome."""
        rules = self.standards.get("reconciliation_rules")
        if not rules:
            return
        kinds = {rid: r["kind"] for rid, r in self.records.items()}
        # 1. Subtype consistency: a library entry's own kind is its record type or a published subtype of it.
        self.ran("subtype_consistency")
        bad = []
        for rid, v in self.active.items():
            p = self.payload(v["sha256"])
            if isinstance(p, dict) and isinstance(p.get("id"), str) and p.get("kind") and p["kind"] != kinds[rid] \
                    and p["kind"] not in rules["subtypes"].get(kinds[rid], []) and kinds[rid] not in ("finding", "null_result",
                                                                                                    "question"):
                bad.append(rid)
        if bad:
            self.find("catalog", "subtype_consistency", "medium",
                      f"{len(bad)} record(s) carry an entry kind that is neither their record type nor a published subtype",
                      bad, correction="normalise the entry kind or publish the subtype in the filing standards")
        # 2. Relation direction: 'uses' runs from a scheme to what it is built from, never from a grouping or event.
        self.ran("relation_direction")
        wrong = []
        for rid, v in self.active.items():
            p = self.payload(v["sha256"])
            if not isinstance(p, dict):
                continue
            for r in p.get("relations") or []:
                rule = rules["relation_subjects"].get(r.get("type")) if isinstance(r, dict) else None
                if rule and kinds[rid] in rule["not_allowed"]:
                    wrong.append(rid)
        if wrong:
            self.find("relationship", "relation_direction", "high",
                      f"{len(wrong)} record(s) state a relation in the wrong direction ({rules['relation_subjects']['uses']['why']})",
                      sorted(set(wrong)), correction="remove or reverse the relation in a corrected version")
        # 3. Knowledge-gap inventory: a gap that asserts an absence the library contradicts.
        self.ran("gap_inventory")
        gaps = {}
        for rid, v in self.active.items():
            if kinds[rid] == "historical_gap":
                p = self.payload(v["sha256"])
                if isinstance(p, dict):
                    gaps[p.get("id")] = (rid, ((p.get("title") or "") + " " + (p.get("definition") or "")).lower())
        contradicted, evidence = [], {}
        for g in rules["gap_probes"]:
            if g["gap"] not in gaps or not re.search(g["absence"], gaps[g["gap"]][1]):
                continue
            held = self._probe(c, g["probe"])
            if held:
                contradicted.append(gaps[g["gap"]][0])
                evidence[g["gap"]] = {"holding": g["holding"], "count": held}
        if contradicted:
            self.find("knowledge", "gap_inventory", "high",
                      f"{len(contradicted)} knowledge-gap record(s) assert an absence the library contradicts", contradicted,
                      evidence=evidence, correction="replace the absence claim with the bounded, dated gap actually shown")
        # 4. Source links: malformed hosts and hosts the librarian register marks defunct.
        self.ran("source_link_validity")
        defunct = {h.lower().removeprefix("www.") for h in self.librarian_review.get("defunct_hosts", {})}
        malformed = [re.compile(x) for x in rules["malformed_source_urls"]]
        broken, dead = [], []
        for rid, v in self.active.items():
            if kinds[rid] != "source":
                continue
            p = self.payload(v["sha256"])
            url = p.get("url") if isinstance(p, dict) else None
            if not url:
                continue
            host = ((URL.findall(url) or [""])[0]).lower().removeprefix("www.")
            if any(m.search(url) for m in malformed):
                broken.append(rid)
            elif host in defunct:
                dead.append(rid)
        if broken:
            self.find("source", "source_link_validity", "high", f"{len(broken)} source record(s) have a malformed link",
                      broken, correction="repair the link through a register source correction")
        if dead:
            self.find("source", "source_link_validity", "medium",
                      f"{len(dead)} source record(s) are on a defunct host and cannot be checked by a reader; they do not "
                      "count as support", dead, evidence={"hosts": sorted(defunct)},
                      correction="locate a citable replacement reference")
        # 5. Snapshot periods: program snapshots name their own measurement period and scope.
        self.ran("snapshot_periods")
        unlabeled = []
        for kind, fields in rules["snapshot_fields"].items():
            for rid, v, p, _ in self._texts({kind}):
                if any(k in p and need not in p for k, need in fields.items()):
                    unlabeled.append(rid)
        if unlabeled:
            self.find("collection", "snapshot_periods", "high",
                      f"{len(unlabeled)} program snapshot record(s) do not state their measurement period or scope",
                      unlabeled, correction="re-file with the published period labels and scope")
        # 6. Research conclusions that claim more than their outcome (judgment: routed to the Research Librarian).
        self.ran("research_conclusion_wording")
        rule = rules["conclusion_overreach"]
        pattern = re.compile(rule["pattern"], re.I)
        over = [rid for rid, v, p, _ in self._texts(set(rule["kinds"]))
                if p.get("conclusion") != "supported" and pattern.search(str((p.get("result") or {}).get("practical_importance", "")))]
        if over:
            self.find("research", "research_conclusion_wording", "medium",
                      f"{len(over)} research record(s) state a practical conclusion stronger than their outcome", over,
                      correction="qualify the wording in the study and re-run the research cycle")

    def _probe(self, c, probe):
        """How many active records hold what a knowledge-gap record says is absent."""
        if probe["type"] == "kinds":
            return sum(1 for rid in self.active if self.records[rid]["kind"] in probe["kinds"])
        if probe["type"] == "facet":
            marks = ",".join("?" * len(probe["values"]))
            rows = c.execute(f"SELECT f.record_id FROM facets f JOIN records r ON r.id=f.record_id AND "
                             f"r.current_version=f.version WHERE f.facet=? AND f.value IN ({marks})",
                             (probe["facet"], *probe["values"])).fetchall()
            return sum(1 for (rid,) in rows if rid in self.active and (not probe.get("kinds") or
                                                                       self.records[rid]["kind"] in probe["kinds"]))
        if probe["type"] == "source_hosts":
            n = 0
            for rid, v in self.active.items():
                if self.records[rid]["kind"] == "source":
                    p = self.payload(v["sha256"])
                    url = (p.get("url") or "") if isinstance(p, dict) else ""
                    n += any(h in url for h in probe["hosts"])
            return n
        if probe["type"] == "program_claims":
            schools = [s.lower() for s in self.standards.get("school_names", [])]
            scheme = re.compile(self.standards["semantic_rules"]["scheme_terms"])
            return sum(1 for _, _, _, text in self._texts({"knowledge_claim"})
                       if scheme.search(text) and any(re.search(r"\b" + re.escape(s) + r"\b", text) for s in schools))
        return 0

    def _contradictions(self):
        claims = defaultdict(list)
        linked = set()
        for e in self.edges:
            if e["predicate"] in ("contradicts", "qualifies", "corrects", "supersedes"):
                linked.update({e["record_id"], e["target"]})
        for rid, v, p, _ in self._texts({"knowledge_claim", "historical_event", "historical_record"}):
            subject, attribute = p.get("subject"), p.get("attribute")
            if subject and attribute and "value" in p:
                claims[(str(subject).lower(), str(attribute).lower())].append((rid, json.dumps(p["value"], sort_keys=True)))
        unlinked = []
        for key, items in claims.items():
            if len({val for _, val in items}) > 1 and not all(rid in linked for rid, _ in items):
                unlinked.extend(rid for rid, _ in items)
        if unlinked:
            self.find("knowledge", "contradiction_register", "high",
                      f"{len(unlinked)} record(s) make conflicting claims about the same subject without a recorded "
                      "contradiction", unlinked, correction="file a contradiction record and route for review")
        open_c = [rid for rid, r in self.records.items() if r["kind"] in ("contradiction", "contested_origin")
                  and rid in self.current and self.current[rid]["verification"] == "unresolved"]
        if open_c:
            self.find("knowledge", "contradiction_register", "info",
                      f"{len(open_c)} documented contradiction(s) remain open (recorded as contradictory evidence)", open_c)

    # ------------------------------------------------------------------ research integrity
    def _research(self, c):
        sem = self.standards["semantic_rules"]
        causal = re.compile(sem["causal_language"])
        designs = set(sem["causal_designs"])
        self.ran("research_limitations")
        self.ran("unsupported_causal_conclusion")
        self.ran("research_epistemic_class")
        no_limits, causal_hits, fact_class = [], [], []
        for rid, v, p, text in self._texts({"finding", "null_result"}):
            self.coverage["records_semantically_checked"] += 1
            if not p.get("limitations"):
                no_limits.append(rid)
            conclusion = _text({"c": p.get("conclusion"), "f": p.get("finding")})
            level = str(p.get("evidence_level", "")).lower()
            if causal.search(conclusion) and not any(d in level for d in designs):
                causal_hits.append(rid)
            if v["epistemic"] == "fact":
                fact_class.append(rid)
        if no_limits:
            self.find("research", "research_limitations", "high",
                      f"{len(no_limits)} research finding(s) state no limitations", no_limits)
        if causal_hits:
            self.find("research", "unsupported_causal_conclusion", "medium",
                      f"{len(causal_hits)} finding(s) use causal language without a causal design; review wording",
                      causal_hits)
        if fact_class:
            self.find("research", "research_epistemic_class", "high",
                      f"{len(fact_class)} research finding(s) are classified as established fact", fact_class)
        self.ran("forecast_chronology")
        late = []
        games = {rid: self.current[rid] for rid, r in self.records.items() if r["kind"] == "game" and rid in self.current}
        for e in self.edges:
            if e["predicate"] != "forecasts" or e["record_id"] not in self.current:
                continue
            fv = self.current[e["record_id"]]
            if e["version"] != fv["version"] or e["target"] not in games:
                continue
            fp = self.payload(fv["sha256"])
            gp = self.payload(games[e["target"]]["sha256"])
            if not isinstance(fp, dict) or not isinstance(gp, dict):
                continue
            issued, kickoff = fp.get("issued_at"), gp.get("start_date")
            mode = str(fp.get("archive_mode", "")).lower()
            if issued and kickoff and _iso(issued) and _iso(kickoff) and _iso(issued) > _iso(kickoff) \
                    and "pregame" in mode and not mode.startswith("recorded after kickoff"):
                # a label that already says "recorded after kickoff (not a pregame forecast...)" is the correction
                late.append(e["record_id"])
        if late:
            self.find("research", "forecast_chronology", "critical",
                      f"{len(late)} forecast(s) labelled pregame were recorded after kickoff (pregame label is wrong; "
                      "possible leakage if evaluated as pregame)", late,
                      correction="relabel at filing as recorded after kickoff; confirm the evaluation excludes them")
        self.ran("finding_lineage")
        derived = defaultdict(set)
        for e in self.edges:
            tgt = self.records.get(e["target"])
            if tgt and e["predicate"] == "derived_from":
                derived[e["record_id"]].add(tgt["kind"])
        orphan = [rid for rid, r in self.records.items() if r["kind"] in ("finding", "null_result") and rid in self.current
                  and not derived.get(rid, set()) & {"study_run", "protocol", "question"}]
        if orphan:
            self.find("research", "finding_lineage", "medium",
                      f"{len(orphan)} finding(s) cannot be traced to a study run, protocol or question (reproducibility)",
                      orphan)


# ---------------------------------------------------------------------------------------------------- helpers
def statement_sha256(payload):
    """Hash of what a record asserts (its definition or knowledge, plus any linked public-knowledge statement)."""
    pk = payload.get("public_knowledge") if isinstance(payload.get("public_knowledge"), dict) else {}
    text = "\n".join([str(payload.get("definition") or payload.get("knowledge") or ""), str(pk.get("knowledge") or "")])
    return _sha(text.encode())


def _norm(value):
    if isinstance(value, str):
        return re.sub(r"[^a-z0-9]+", " ", value.lower()).strip()
    return json.dumps(value, sort_keys=True)


def _keys(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield k
            yield from _keys(v)
    elif isinstance(obj, list):
        for x in obj:
            yield from _keys(x)


def _text(obj):
    return json.dumps(obj, ensure_ascii=False).lower() if not isinstance(obj, str) else obj.lower()


def _iso(value):
    from datetime import datetime, timezone
    try:
        t = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return t.astimezone(timezone.utc) if t.tzinfo else None


def _now():
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def _published_ids(generation_dir):
    ids = set()
    for f in Path(generation_dir).rglob("*.json"):
        try:
            text = f.read_text()
        except OSError:
            continue
        ids.update(re.findall(r'"(urn:cfa:[^"]+)"', text))
    return ids


def _cycles(graph):
    """Records on a directed cycle (iterative Tarjan)."""
    index, low, on, stack, out, counter = {}, {}, set(), [], set(), [0]
    for start in list(graph):
        if start in index:
            continue
        work = [(start, iter(graph.get(start, ())))]
        index[start] = low[start] = counter[0]
        counter[0] += 1
        stack.append(start)
        on.add(start)
        while work:
            node, it = work[-1]
            nxt = next(it, None)
            if nxt is None:
                work.pop()
                if work:
                    low[work[-1][0]] = min(low[work[-1][0]], low[node])
                if low[node] == index[node]:
                    comp = []
                    while True:
                        w = stack.pop()
                        on.discard(w)
                        comp.append(w)
                        if w == node:
                            break
                    if len(comp) > 1 or node in graph.get(node, ()):
                        out.update(comp)
            elif nxt not in index:
                index[nxt] = low[nxt] = counter[0]
                counter[0] += 1
                stack.append(nxt)
                on.add(nxt)
                work.append((nxt, iter(graph.get(nxt, ()))))
            elif nxt in on:
                low[node] = min(low[node], index[nxt])
    return out


SEALED = ("sha256", "title", "epistemic", "verification", "scope", "sources", "known_at", "observed_at")


def _version_digest(v):
    return _sha("|".join(str(v[k]) for k in SEALED).encode())[:32]


def seal(catalog_dir):
    """A history seal: a digest of every version's content hash and metadata at audit time. The next audit must find
    every sealed version unchanged; an append (new version) is allowed, an edit or removal is not."""
    with sqlite3.connect(f"file:{Path(catalog_dir) / 'catalog.sqlite'}?mode=ro", uri=True) as c:
        c.row_factory = sqlite3.Row
        rows = [[r["record_id"], r["version"], _version_digest(r)]
                for r in c.execute("SELECT * FROM versions ORDER BY record_id, version")]
    return {"schema": "cfa-history-seal/1", "created_at": _now(), "versions": rows,
            "sha256": _sha(json.dumps(rows).encode())}


def audit(catalog_dir, **kw):
    semantic = kw.pop("semantic", True)
    return Audit(catalog_dir, **kw).run(semantic=semantic)
