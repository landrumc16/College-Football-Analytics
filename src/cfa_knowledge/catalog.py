"""The master card catalog: one authoritative, versioned record store for every cabinet.

This is ChatGPT Work's validated proof kernel (handoff/chatgpt-work/master-knowledge-architecture/
knowledge-architecture/proof/catalog.py) promoted to the foundation. Its public API and invariants are
unchanged, and the original 28 contract tests run unmodified against this module
(tests/knowledge/test_handoff_contracts.py). Additions:

- the record type directory is the approved 162-type registry (registry.json), so every kind has
  exactly one owning cabinet and drawer;
- several records can be filed in one atomic transaction (whole ranking releases, imports);
- provider identifiers map to canonical records through an alias index with conflict refusal;
- bulk current-version retrieval for publication, with the same rights checks as resolve();
- outbox delivery state and publication generations, so essential publication is verifiable;
- an integrity audit over every version, hash, edge and outbox entry.

Standard library only. Storage is one SQLite catalog plus content-addressed JSON objects.
"""
from __future__ import annotations

import contextlib
import hashlib
import json
import os
import sqlite3
import tempfile
from datetime import datetime, timezone
from pathlib import Path

_REGISTRY = json.loads((Path(__file__).with_name("registry.json")).read_text())
CABINETS = set(_REGISTRY["cabinets"])
CABINET_NAMES = dict(_REGISTRY["cabinets"])
TYPES = _REGISTRY["types"]
KINDS = {kind: spec["cabinet"] for kind, spec in TYPES.items()}
DRAWERS = {kind: spec["drawer"] for kind, spec in TYPES.items()}

EPISTEMIC = {"fact", "derived_statistic", "analytical_conclusion", "prediction", "hypothesis",
             "contradictory_evidence", "unresolved_question"}
VERIFICATION = {"provisional", "verified", "registered", "unresolved"}
SCOPES = {"facts", "metadata", "media"}
AUDIENCES = {"internal", "research", "public"}
PROVENANCE = {"observed", "official_reported", "derived", "imported_archive", "synthetic"}
PREDICATES = {"related_to", "played_by", "scheduled_for", "member_of", "employed_by", "transferred_from",
              "transferred_to", "observed_in", "uses_scheme", "supports", "contradicts", "qualifies",
              "derived_from", "forecasts", "evaluated_against", "uses_methodology", "supersedes", "documents",
              "corrects", "fills_slot", "selected_in", "belongs_to_season"}
FACETS = {"subject", "information_type", "school", "player", "coach", "game", "season", "period",
          "competition", "scheme", "discipline", "source", "related_record", "conference", "round"}
TEAM_IDENTITY_KINDS = {"identity", "organization"}
TEAM_ENTITY_KINDS = {"program", "team"}
FORECAST_KINDS = {"forecast", "forecast_archive", "conference_projection", "cfp_simulation"}
FINDING_KINDS = {"finding", "null_result", "contradiction"}
MAX_PAYLOAD = 2_000_000


def canonical(value) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def timestamp(value):
    if value is None:
        return None
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("timezone required")
    return parsed.astimezone(timezone.utc).isoformat(timespec="microseconds")


SCHEMA = """
PRAGMA journal_mode=WAL;
CREATE TABLE IF NOT EXISTS sources(id TEXT PRIMARY KEY, grants TEXT NOT NULL, independence_group TEXT NOT NULL,
  expires_at TEXT, revoked INTEGER NOT NULL DEFAULT 0, description TEXT);
CREATE TABLE IF NOT EXISTS records(id TEXT PRIMARY KEY, kind TEXT NOT NULL, cabinet TEXT NOT NULL,
  drawer TEXT NOT NULL, current_version INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS versions(record_id TEXT REFERENCES records(id), version INTEGER, title TEXT, sha256 TEXT,
  byte_length INTEGER, epistemic TEXT, verification TEXT, scope TEXT, synthetic INTEGER, provenance TEXT,
  known_at TEXT, valid_from TEXT, event_at TEXT, observed_at TEXT, sources TEXT, commit_sequence INTEGER,
  PRIMARY KEY(record_id, version));
CREATE TABLE IF NOT EXISTS locations(record_id TEXT, version INTEGER, backend TEXT, locator TEXT,
  PRIMARY KEY(record_id, version), FOREIGN KEY(record_id, version) REFERENCES versions(record_id, version));
CREATE TABLE IF NOT EXISTS blobs(sha256 TEXT PRIMARY KEY, payload BLOB NOT NULL);
CREATE TABLE IF NOT EXISTS facets(record_id TEXT, version INTEGER, facet TEXT, value TEXT,
  PRIMARY KEY(record_id, version, facet, value), FOREIGN KEY(record_id, version) REFERENCES versions(record_id, version));
CREATE INDEX IF NOT EXISTS facet_lookup ON facets(facet, value, record_id, version);
CREATE INDEX IF NOT EXISTS record_kind ON records(kind);
CREATE TABLE IF NOT EXISTS edges(record_id TEXT, version INTEGER, predicate TEXT, target TEXT, target_version INTEGER,
  dependency INTEGER, PRIMARY KEY(record_id, version, predicate, target, target_version),
  FOREIGN KEY(record_id, version) REFERENCES versions(record_id, version),
  FOREIGN KEY(target, target_version) REFERENCES versions(record_id, version));
CREATE INDEX IF NOT EXISTS reverse_edges ON edges(target, target_version);
CREATE TABLE IF NOT EXISTS aliases(namespace TEXT, key TEXT, record_id TEXT REFERENCES records(id), basis TEXT,
  decided_at TEXT, PRIMARY KEY(namespace, key));
CREATE INDEX IF NOT EXISTS alias_record ON aliases(record_id);
CREATE TABLE IF NOT EXISTS observations(key TEXT PRIMARY KEY, input_hash TEXT, record_id TEXT, version INTEGER);
CREATE TABLE IF NOT EXISTS outbox(seq INTEGER PRIMARY KEY AUTOINCREMENT, topic TEXT, record_id TEXT, version INTEGER,
  at TEXT, payload TEXT, delivered_generation INTEGER);
CREATE INDEX IF NOT EXISTS outbox_record ON outbox(record_id, version);
CREATE TABLE IF NOT EXISTS control(seq INTEGER PRIMARY KEY AUTOINCREMENT, record_id TEXT, action TEXT, at TEXT, reason TEXT);
CREATE TABLE IF NOT EXISTS generations(generation INTEGER PRIMARY KEY AUTOINCREMENT, channel TEXT, at TEXT,
  outbox_through INTEGER, manifest_sha256 TEXT, records INTEGER);
CREATE VIRTUAL TABLE IF NOT EXISTS search USING fts5(record_id UNINDEXED, version UNINDEXED, title, body);
CREATE TRIGGER IF NOT EXISTS version_no_update BEFORE UPDATE ON versions BEGIN SELECT RAISE(ABORT, 'immutable version'); END;
CREATE TRIGGER IF NOT EXISTS version_no_delete BEFORE DELETE ON versions BEGIN
  SELECT RAISE(ABORT, 'append control event; rights-aware purge is separate'); END;
CREATE TRIGGER IF NOT EXISTS alias_no_update BEFORE UPDATE ON aliases BEGIN
  SELECT RAISE(ABORT, 'alias decisions are append-only; record a reviewed control event'); END;
CREATE TRIGGER IF NOT EXISTS generation_no_update BEFORE UPDATE ON generations BEGIN SELECT RAISE(ABORT, 'immutable generation'); END;
"""


class Catalog:
    def __init__(self, db_path, object_dir, durable: bool = True):
        self.path = Path(db_path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.objects = Path(object_dir)
        self.objects.mkdir(parents=True, exist_ok=True)
        self.durable = durable
        self._tx = None
        with self.connect() as c:
            c.execute("PRAGMA synchronous=" + ("FULL" if durable else "NORMAL"))
            c.executescript(SCHEMA)

    # ------------------------------------------------------------------ connections and transactions
    def connect(self):
        c = sqlite3.connect(self.path, timeout=10, isolation_level=None, check_same_thread=False)
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA foreign_keys=ON")
        c.execute("PRAGMA busy_timeout=10000")
        return c

    @contextlib.contextmanager
    def transaction(self):
        """File several records atomically. Every put() inside commits together or not at all."""
        if self._tx is not None:
            raise RuntimeError("nested catalog transaction")
        c = self.connect()
        c.execute("BEGIN IMMEDIATE")
        self._tx = c
        try:
            yield self
            c.commit()
        except BaseException:
            c.rollback()
            raise
        finally:
            self._tx = None
            c.close()

    @contextlib.contextmanager
    def _write(self):
        if self._tx is not None:
            yield self._tx
            return
        with self.connect() as c:
            c.execute("BEGIN IMMEDIATE")
            try:
                yield c
                c.commit()
            except BaseException:
                c.rollback()
                raise

    # ------------------------------------------------------------------ sources and rights
    def register_source(self, source_id, grants, independence_group, expires_at=None, description=None):
        if not source_id or not independence_group or not isinstance(grants, dict):
            raise ValueError("explicit source, grants and independence group required")
        allowed = {"store", "read", "analyze", "publish"}
        if any(scope not in SCOPES or not isinstance(actions, list) or set(actions) - allowed
               for scope, actions in grants.items()):
            raise ValueError("unsupported action grant")
        data = (canonical(grants).decode(), independence_group, timestamp(expires_at))
        with self._write() as c:
            old = c.execute("SELECT * FROM sources WHERE id=?", (source_id,)).fetchone()
            if old:
                if (old["grants"], old["independence_group"], old["expires_at"]) != data:
                    raise ValueError("source permission changes require an explicit reviewed control event")
            else:
                c.execute("INSERT INTO sources VALUES(?,?,?,?,0,?)", (source_id, *data, description))

    def sources(self):
        with self.connect() as c:
            return [dict(r) | {"grants": json.loads(r["grants"])} for r in c.execute("SELECT * FROM sources ORDER BY id")]

    def _source_allowed(self, c, source_ids, scope, action, at=None):
        for sid in source_ids:
            s = c.execute("SELECT * FROM sources WHERE id=?", (sid,)).fetchone()
            if (not s or s["revoked"] or (s["expires_at"] and s["expires_at"] <= (at or now()))
                    or action not in json.loads(s["grants"]).get(scope, [])):
                return False
        return bool(source_ids)

    def _allowed(self, c, rid, version, audience, seen=None, cache=None):
        key = (rid, version, audience)
        if cache is not None and key in cache:
            return cache[key]
        seen = set() if seen is None else seen
        if (rid, version) in seen:
            return False
        seen = seen | {(rid, version)}
        v = c.execute("SELECT * FROM versions WHERE record_id=? AND version=?", (rid, version)).fetchone()
        ok = bool(v)
        if ok:
            action = "publish" if audience == "public" else "analyze" if audience == "research" else "read"
            ok = self._source_allowed(c, json.loads(v["sources"]), v["scope"], action)
        if ok:
            tomb = c.execute("SELECT action FROM control WHERE record_id=? AND action IN ('withdraw','restore') "
                             "ORDER BY seq DESC LIMIT 1", (rid,)).fetchone()
            ok = not (tomb and tomb[0] == "withdraw")
        if ok:
            for edge in c.execute("SELECT target, target_version FROM edges WHERE record_id=? AND version=? AND dependency=1",
                                  (rid, version)).fetchall():
                if not self._allowed(c, edge[0], edge[1], audience, seen, cache):
                    ok = False
                    break
        if cache is not None:
            cache[key] = ok
        return ok

    # ------------------------------------------------------------------ objects
    def _stage(self, raw):
        h = digest(raw)
        path = self.objects / (h + ".json")
        if path.exists():
            if digest(path.read_bytes()) != h:
                raise ValueError("existing content object corrupt")
            return h
        fd, tmp = tempfile.mkstemp(dir=self.objects, prefix="staged-")
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(raw)
                f.flush()
                if self.durable:
                    os.fsync(f.fileno())
            os.replace(tmp, path)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)
        return h

    def _raw(self, c, rid, version, h):
        loc = c.execute("SELECT * FROM locations WHERE record_id=? AND version=?", (rid, version)).fetchone()
        if loc["backend"] == "sqlite":
            row = c.execute("SELECT payload FROM blobs WHERE sha256=?", (h,)).fetchone()
            raw = bytes(row[0]) if row else b""
        elif loc["backend"] == "file" and loc["locator"] == h + ".json":
            raw = (self.objects / loc["locator"]).read_bytes()
        else:
            raise ValueError("unsupported logical location")
        if digest(raw) != h:
            raise ValueError("payload corruption; do not publish or silently fall back")
        return raw

    # ------------------------------------------------------------------ validation
    def _team_identity(self, c, entity, message):
        identity = c.execute("SELECT v.*, r.kind FROM records r JOIN versions v ON v.record_id=r.id AND "
                             "v.version=r.current_version WHERE r.id=?", (entity,)).fetchone()
        if not identity or identity["kind"] not in TEAM_IDENTITY_KINDS or identity["verification"] not in {"registered", "verified"}:
            raise ValueError("unverified " + message)
        obj = json.loads(self._raw(c, entity, identity["version"], identity["sha256"]))
        if obj.get("entity_kind") not in TEAM_ENTITY_KINDS:
            raise ValueError(message + " is not a football team/program")

    @staticmethod
    def _validate_payload(kind, payload):
        if kind == "game":
            scores = [payload.get("home_score"), payload.get("away_score")]
            if type(payload.get("completed")) is not bool:
                raise ValueError("completed status must be boolean")
            if any(v is not None and (type(v) is not int or v < 0) for v in scores):
                raise ValueError("invalid score field")
            if payload.get("completed") is True and (any(type(v) is not int or v < 0 for v in scores) or scores[0] == scores[1]):
                raise ValueError("invalid completed scores")
            if payload.get("home_id") == payload.get("away_id") or not payload.get("home_id") or not payload.get("away_id"):
                raise ValueError("distinct canonical teams required")
        if kind == "ranking_release":
            order, size = payload.get("ordered_teams"), payload.get("expected_size")
            if type(size) is not int or size < 1 or not isinstance(order, list) or len(order) != size or len(set(order)) != size:
                raise ValueError("ranking release must be whole, ordered and unique")
        if kind == "selection":
            seeds = payload.get("seeds")
            if not isinstance(seeds, list) or not seeds:
                raise ValueError("official selection must list its whole field")
            numbers = [s.get("seed") for s in seeds]
            teams = [s.get("team_id") for s in seeds]
            if numbers != list(range(1, len(seeds) + 1)) or len(set(teams)) != len(teams) or not all(teams):
                raise ValueError("official selection seeds must be complete, ordered and unique")

    # ------------------------------------------------------------------ filing
    def put(self, record_id, kind, cabinet, title, payload, source_ids, facets, links=None, epistemic="fact",
            verification="provisional", valid_from=None, event_at=None, observed_at=None, expected_version=0,
            observation_key=None, scope="facts", synthetic=False, fail_before_commit=False, provenance=None,
            aliases=None, reports_absent_state=False):
        """`reports_absent_state` requests the one exception to observation order (owner decision 2027-01-01: retrieval
        time alone is not superior evidence): an older observation of a game's final result, where the current version was
        retrieved later but still shows the game unplayed. The catalog does not take the caller's word for it. Inside
        this transaction it requires that:
          * the record is a game;
          * the current version is not completed, and no version of the record was ever completed;
          * the incoming version is completed with both scores;
          * identity and schedule fields (everything except RESULT_FIELDS) equal the current version's, so an older
            observation never rolls back schedule information.
        Otherwise the request is refused as stale. Each use is written to the control log in the same transaction, and
        every earlier version is kept. Observation order is checked against the newest observation of any version, so
        once the exception is used, later files must still be newer than everything the record has seen."""
        links = [] if links is None else links
        aliases = [] if aliases is None else aliases
        if not isinstance(record_id, str) or not record_id.startswith("urn:cfa:") or len(record_id) > 200:
            raise ValueError("stable namespaced ID required")
        if cabinet not in CABINETS or KINDS.get(kind) != cabinet:
            raise ValueError("record type has exactly one owning cabinet")
        if epistemic not in EPISTEMIC or verification not in VERIFICATION or scope not in SCOPES:
            raise ValueError("explicit information class and verification required")
        if (not isinstance(payload, dict) or not isinstance(facets, dict) or not title or type(synthetic) is not bool
                or not source_ids):
            raise ValueError("invalid filing envelope")
        provenance = provenance or ("synthetic" if synthetic else "observed")
        if provenance not in PROVENANCE or (provenance == "synthetic") != synthetic:
            raise ValueError("provenance must be explicit and synthetic fixtures labeled")
        if kind in FORECAST_KINDS and epistemic != "prediction":
            raise ValueError("forecast is prediction, never established fact")
        if kind in FINDING_KINDS and epistemic == "fact":
            raise ValueError("finding needs conclusion/hypothesis/evidence class")
        self._validate_payload(kind, payload)
        valid_from, event_at, observed_at = map(timestamp, (valid_from, event_at, observed_at))
        if observed_at and observed_at > now():
            raise ValueError("future observation not evidence")
        for facet, values in facets.items():
            if facet not in FACETS or not isinstance(values, list) or any(not isinstance(x, str) or not x for x in values):
                raise ValueError("unsupported facet")
        for alias in aliases:
            if set(alias) - {"namespace", "key", "basis"} or not alias.get("namespace") or not alias.get("key"):
                raise ValueError("alias needs namespace and key")
        envelope = {"record_id": record_id, "kind": kind, "cabinet": cabinet, "title": title, "payload": payload,
                    "source_ids": source_ids, "facets": facets, "links": links, "epistemic": epistemic,
                    "verification": verification, "valid_from": valid_from, "event_at": event_at,
                    "observed_at": observed_at, "scope": scope, "synthetic": synthetic}
        input_hash = digest(canonical(envelope))
        raw = canonical(payload)
        if len(raw) > MAX_PAYLOAD:
            raise ValueError("bounded payload")
        with self._write() as c:
            if not self._source_allowed(c, source_ids, scope, "store"):
                raise ValueError("storage permission unavailable")
            if observation_key:
                old = c.execute("SELECT * FROM observations WHERE key=?", (observation_key,)).fetchone()
                if old:
                    if old["input_hash"] != input_hash:
                        raise ValueError("idempotency key collision")
                    return {"record_id": old["record_id"], "version": old["version"], "duplicate": True}
            absent_state_exception = None
            old = c.execute("SELECT * FROM records WHERE id=?", (record_id,)).fetchone()
            current = old["current_version"] if old else 0
            if type(expected_version) is not int or expected_version != current:
                raise ValueError("concurrent or stale version; re-read before update")
            if old and (old["kind"] != kind or old["cabinet"] != cabinet):
                raise ValueError("authority/type cannot be silently changed")
            if kind in FORECAST_KINDS and current:
                raise ValueError("authentic forecast is immutable; issue a separately identified forecast")
            if old and observed_at:
                prev = c.execute("SELECT observed_at, sha256 FROM versions WHERE record_id=? AND version=?",
                                 (record_id, current)).fetchone()
                newest = c.execute("SELECT MAX(observed_at) AS t FROM versions WHERE record_id=?", (record_id,)).fetchone()["t"]
                if newest and observed_at < newest:
                    if not (reports_absent_state and self._absent_state_allowed(c, record_id, kind, current, prev, payload)):
                        raise ValueError("stale observation cannot overwrite new information")
                    absent_state_exception = (newest, observed_at)
                if prev["observed_at"] and observed_at == prev["observed_at"] and kind == "game":
                    prior = json.loads(self._raw(c, record_id, current, prev["sha256"]))
                    if any(prior.get(k) != payload.get(k) for k in ["home_id", "away_id", "home_score", "away_score", "completed"]):
                        raise ValueError("same-time conflicting game claim requires separate review; canonical state preserved")
            if kind == "game":
                for entity in (payload["home_id"], payload["away_id"]):
                    self._team_identity(c, entity, "team identity")
            if kind == "ranking_release":
                for entity in payload["ordered_teams"]:
                    self._team_identity(c, entity, "ranking identity")
            if kind == "selection":
                for seed in payload["seeds"]:
                    self._team_identity(c, seed["team_id"], "selection identity")
            for edge in links:
                if (set(edge) != {"predicate", "target", "version", "dependency"} or edge["predicate"] not in PREDICATES
                        or type(edge["version"]) is not int or type(edge["dependency"]) is not bool):
                    raise ValueError("version-pinned relationship required")
                if edge["target"] == record_id and edge["dependency"]:
                    raise ValueError("self-dependent record refused")
                if not c.execute("SELECT 1 FROM versions WHERE record_id=? AND version=?", (edge["target"], edge["version"])).fetchone():
                    raise ValueError("unresolved relation target")
            for alias in aliases:
                held = c.execute("SELECT record_id FROM aliases WHERE namespace=? AND key=?", (alias["namespace"], alias["key"])).fetchone()
                if held and held[0] != record_id:
                    raise ValueError("provider identifier already resolves to a different canonical record")
            h = self._stage(raw)
            version = current + 1
            known = now()
            sequence = c.execute("SELECT coalesce(max(commit_sequence),0)+1 FROM versions").fetchone()[0]
            drawer = DRAWERS[kind]
            c.execute("INSERT OR IGNORE INTO records VALUES(?,?,?,?,0)", (record_id, kind, cabinet, drawer))
            c.execute("INSERT INTO versions VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                      (record_id, version, title, h, len(raw), epistemic, verification, scope, int(synthetic), provenance,
                       known, valid_from, event_at, observed_at, canonical(source_ids).decode(), sequence))
            c.execute("INSERT INTO locations VALUES(?,?,?,?)", (record_id, version, "file", h + ".json"))
            merged = {k: set(v) for k, v in facets.items()}
            merged.setdefault("information_type", set()).add(kind)
            merged.setdefault("source", set()).update(source_ids)
            for k, values in merged.items():
                for value in values:
                    c.execute("INSERT INTO facets VALUES(?,?,?,?)", (record_id, version, k, value))
            for edge in links:
                c.execute("INSERT INTO edges VALUES(?,?,?,?,?,?)",
                          (record_id, version, edge["predicate"], edge["target"], edge["version"], int(edge["dependency"])))
            for alias in aliases:
                c.execute("INSERT OR IGNORE INTO aliases VALUES(?,?,?,?,?)",
                          (alias["namespace"], alias["key"], record_id, alias.get("basis", "filed"), known))
            c.execute("INSERT INTO search VALUES(?,?,?,?)", (record_id, version, title, raw.decode()))
            c.execute("UPDATE records SET current_version=? WHERE id=?", (version, record_id))
            c.execute("INSERT INTO outbox(topic,record_id,version,at,payload) VALUES(?,?,?,?,?)",
                      ("record.accepted", record_id, version, known, canonical({"cabinet": cabinet, "kind": kind, "sha256": h}).decode()))
            if observation_key:
                c.execute("INSERT INTO observations VALUES(?,?,?,?)", (observation_key, input_hash, record_id, version))
            if fail_before_commit:
                raise RuntimeError("controlled interruption before atomic catalog commit")
            if absent_state_exception:
                c.execute("INSERT INTO control(record_id,action,at,reason) VALUES(?,?,?,?)",
                          (record_id, "older_observation_reports_absent_state", now(),
                           f"current observed {absent_state_exception[0]}; filed observation {absent_state_exception[1]}"))
            return {"record_id": record_id, "version": version, "sha256": h, "known_at": known, "duplicate": False}

    # ------------------------------------------------------------------ retrieval
    def _version(self, c, rid, version=None, as_of=None):
        if version is not None:
            row = c.execute("SELECT * FROM versions WHERE record_id=? AND version=?", (rid, version)).fetchone()
            return None if row and as_of and row["known_at"] > timestamp(as_of) else row
        if as_of is not None:
            return c.execute("SELECT * FROM versions WHERE record_id=? AND known_at<=? ORDER BY version DESC LIMIT 1",
                             (rid, timestamp(as_of))).fetchone()
        return c.execute("SELECT v.* FROM versions v JOIN records r ON r.id=v.record_id AND r.current_version=v.version "
                         "WHERE r.id=?", (rid,)).fetchone()

    def _describe(self, c, r, v, raw):
        facets = {}
        for f in c.execute("SELECT facet, value FROM facets WHERE record_id=? AND version=? ORDER BY facet, value",
                           (r["id"], v["version"])):
            facets.setdefault(f[0], []).append(f[1])
        stale = []
        for e in c.execute("SELECT * FROM edges WHERE record_id=? AND version=? AND dependency=1", (r["id"], v["version"])).fetchall():
            current = c.execute("SELECT current_version FROM records WHERE id=?", (e["target"],)).fetchone()[0]
            if current != e["target_version"]:
                stale.append({"record_id": e["target"], "pinned_version": e["target_version"], "current_version": current})
        return {"available": True, "record_id": r["id"], "version": v["version"], "kind": r["kind"], "cabinet": r["cabinet"],
                "title": v["title"], "sha256": v["sha256"], "epistemic": v["epistemic"], "verification": v["verification"],
                "synthetic": bool(v["synthetic"]), "known_at": v["known_at"], "valid_from": v["valid_from"],
                "event_at": v["event_at"], "observed_at": v["observed_at"], "facets": facets, "payload": json.loads(raw),
                "stale_dependencies": stale, "logical_locator": f"cfa://record/{r['id']}@{v['version']}"}

    def resolve(self, record_id, version=None, audience="internal", as_of=None):
        if audience not in AUDIENCES:
            raise ValueError("unsupported audience")
        with self.connect() as c:
            v = self._version(c, record_id, version, as_of)
            if not v:
                return {"available": False, "reason": "not_found_or_not_known_at_cutoff", "record_id": record_id}
            if not self._allowed(c, record_id, v["version"], audience):
                return {"available": False, "reason": "withheld_by_current_policy", "record_id": record_id}
            r = c.execute("SELECT * FROM records WHERE id=?", (record_id,)).fetchone()
            return self._describe(c, r, v, self._raw(c, record_id, v["version"], v["sha256"]))

    def current(self, kinds=None, audience="internal", facet=None):
        """Every current, policy-permitted version of the given kinds, read in one consistent snapshot."""
        if audience not in AUDIENCES:
            raise ValueError("unsupported audience")
        with self.connect() as c:
            c.execute("BEGIN")
            sql = ("SELECT r.*, v.* FROM records r JOIN versions v ON v.record_id=r.id AND v.version=r.current_version")
            params, where = [], []
            if kinds:
                where.append("r.kind IN (" + ",".join("?" for _ in kinds) + ")")
                params.extend(kinds)
            if facet:
                name, value = facet
                where.append("EXISTS(SELECT 1 FROM facets f WHERE f.record_id=v.record_id AND f.version=v.version "
                             "AND f.facet=? AND f.value=?)")
                params.extend([name, value])
            if where:
                sql += " WHERE " + " AND ".join(where)
            cache, out = {}, []
            for row in c.execute(sql + " ORDER BY r.id", params).fetchall():
                if self._allowed(c, row["id"], row["version"], audience, cache=cache):
                    out.append(self._describe(c, row, row, self._raw(c, row["id"], row["version"], row["sha256"])))
            c.execute("COMMIT")
            return out

    def history(self, record_id, audience="internal"):
        with self.connect() as c:
            versions = [r[0] for r in c.execute("SELECT version FROM versions WHERE record_id=? ORDER BY version", (record_id,))]
        return [self.resolve(record_id, v, audience) for v in versions]

    def lookup(self, namespace, key):
        """Resolve a provider identifier to its canonical record ID, or None. Names are never matched loosely."""
        with self.connect() as c:
            row = c.execute("SELECT record_id FROM aliases WHERE namespace=? AND key=?", (namespace, key)).fetchone()
        return row[0] if row else None

    def aliases(self, namespace=None):
        with self.connect() as c:
            sql, params = "SELECT namespace, key, record_id FROM aliases", ()
            if namespace:
                sql, params = sql + " WHERE namespace=?", (namespace,)
            return [tuple(r) for r in c.execute(sql + " ORDER BY namespace, key", params)]

    def dependents(self, record_id):
        """Reverse dependency index: records whose versions pin any version of record_id."""
        with self.connect() as c:
            return [dict(r) for r in c.execute("SELECT record_id, version, predicate, target_version FROM edges "
                                               "WHERE target=? ORDER BY record_id, version", (record_id,))]

    def query(self, filters=None, text="", audience="internal", as_of=None, limit=100):
        if not 1 <= limit <= 1000 or len(text) > 200:
            raise ValueError("bounded query required")
        filters = filters or {}
        if any(not isinstance(v, list) or not v for v in filters.values()):
            raise ValueError("nonempty facet value lists required")
        with self.connect() as c:
            c.execute("BEGIN")
            generation = c.execute("SELECT coalesce(max(seq),0) FROM outbox").fetchone()[0]
            predicates, params = [], []
            if as_of is None:
                predicates.append("v.version=r.current_version")
            else:
                predicates.append("v.known_at<=? AND v.version=(SELECT max(v2.version) FROM versions v2 "
                                  "WHERE v2.record_id=v.record_id AND v2.known_at<=?)")
                params.extend([timestamp(as_of), timestamp(as_of)])
            if text:
                predicates.append("(v.record_id,v.version) IN (SELECT record_id,CAST(version AS INTEGER) FROM search WHERE search MATCH ?)")
                params.append(text)
            for facet, values in filters.items():
                predicates.append("EXISTS(SELECT 1 FROM facets f WHERE f.record_id=v.record_id AND f.version=v.version "
                                  "AND f.facet=? AND f.value IN (" + ",".join("?" for _ in values) + "))")
                params.extend([facet, *values])
            sql = ("SELECT v.record_id,v.version FROM versions v JOIN records r ON r.id=v.record_id WHERE "
                   + " AND ".join(predicates) + " ORDER BY v.record_id")
            cache = {}
            candidates = [(v[0], v[1]) for v in c.execute(sql, params).fetchall() if self._allowed(c, v[0], v[1], audience, cache=cache)]
            c.execute("COMMIT")
        results = []
        for rid, version in candidates[:limit]:
            item = self.resolve(rid, version, audience, as_of)
            if item["available"]:
                results.append(item)
        return {"records": results, "returned": len(results), "truncated": len(candidates) > limit, "audience": audience,
                "as_of": as_of, "catalog_schema": "cfa-catalog/1", "catalog_generation": generation}

    # ------------------------------------------------------------------ storage, control and rights events
    def relocate(self, record_id, version, backend):
        if backend not in {"file", "sqlite"}:
            raise ValueError("unsupported storage adapter")
        with self._write() as c:
            v = self._version(c, record_id, version)
            if not v:
                raise ValueError("unknown version")
            raw = self._raw(c, record_id, version, v["sha256"])
            if backend == "sqlite":
                c.execute("INSERT OR IGNORE INTO blobs VALUES(?,?)", (v["sha256"], raw))
                locator = v["sha256"]
            else:
                locator = self._stage(raw) + ".json"
            c.execute("UPDATE locations SET backend=?, locator=? WHERE record_id=? AND version=?", (backend, locator, record_id, version))
        return {"record_id": record_id, "version": version, "sha256": v["sha256"], "backend": backend}

    def revoke_source(self, source_id, reason):
        if not reason:
            raise ValueError("revocation evidence/reason required")
        with self._write() as c:
            r = c.execute("UPDATE sources SET revoked=1 WHERE id=?", (source_id,))
            if r.rowcount != 1:
                raise ValueError("unknown source")
            t = now()
            c.execute("INSERT INTO control(record_id,action,at,reason) VALUES(?,?,?,?)", (source_id, "source_revoked", t, reason))
            c.execute("INSERT INTO outbox(topic,record_id,version,at,payload) VALUES(?,?,?,?,?)",
                      ("rights.changed", source_id, None, t, canonical({"reason": reason}).decode()))

    def withdraw(self, record_id, reason):
        if not reason:
            raise ValueError("reason required")
        with self._write() as c:
            if not c.execute("SELECT 1 FROM records WHERE id=?", (record_id,)).fetchone():
                raise ValueError("unknown record")
            t = now()
            c.execute("INSERT INTO control(record_id,action,at,reason) VALUES(?,?,?,?)", (record_id, "withdraw", t, reason))
            c.execute("INSERT INTO outbox(topic,record_id,version,at,payload) VALUES(?,?,?,?,?)",
                      ("record.withdrawn", record_id, None, t, canonical({"reason": reason}).decode()))

    def newest_observation(self, record_id):
        """The newest observation time of any version of the record (the reference for observation order)."""
        with self.connect() as c:
            return c.execute("SELECT MAX(observed_at) AS t FROM versions WHERE record_id=?", (record_id,)).fetchone()["t"]

    def source_ids(self, record_id):
        """The source ids of the record's current version."""
        with self.connect() as c:
            row = c.execute("SELECT v.sources FROM versions v JOIN records r ON r.id=v.record_id AND r.current_version=v.version "
                            "WHERE r.id=?", (record_id,)).fetchone()
        return json.loads(row["sources"]) if row else []

    def result_origin(self, record_id):
        """Filed provenance of the current game result: the sources and provenance of the earliest version in the
        unbroken run of latest versions that already carried the current score. Answers "who actually filed this
        final", from stored versions, never from status fields on the payload."""
        with self.connect() as c:
            rows = c.execute("SELECT version, sources, provenance FROM versions WHERE record_id=? ORDER BY version DESC",
                             (record_id,)).fetchall()
        if not rows:
            return None
        key = lambda p: (bool(p.get("completed")), p.get("home_score"), p.get("away_score"))
        current = key(self.resolve(record_id)["payload"])
        origin = None
        for row in rows:
            payload = self.resolve(record_id, version=row["version"])
            if not payload["available"] or key(payload["payload"]) != current:
                break
            origin = {"version": row["version"], "sources": json.loads(row["sources"]), "provenance": row["provenance"]}
        return origin

    RESULT_FIELDS = ("completed", "home_score", "away_score", "result_status", "result_source")

    def _absent_state_allowed(self, c, record_id, kind, current, prev, payload):
        """The stale-observation exception's invariant, checked against stored versions (see put)."""
        if kind != "game" or not payload.get("completed") or payload.get("home_score") is None or payload.get("away_score") is None:
            return False
        prior = json.loads(self._raw(c, record_id, current, prev["sha256"]))
        if prior.get("completed"):
            return False
        for row in c.execute("SELECT version, sha256 FROM versions WHERE record_id=?", (record_id,)).fetchall():
            if json.loads(self._raw(c, record_id, row["version"], row["sha256"])).get("completed"):
                return False                     # a final was filed once: a different final is a conflict, not absence
        keys = (set(prior) | set(payload)) - set(self.RESULT_FIELDS)
        return all(prior.get(k) == payload.get(k) for k in keys)

    def record_control(self, record_id, action, reason):
        """Append a control event (rejection receipt, review decision) inside any open transaction."""
        with self._write() as c:
            c.execute("INSERT INTO control(record_id,action,at,reason) VALUES(?,?,?,?)", (record_id, action, now(), reason))

    def control_events(self, action=None):
        with self.connect() as c:
            sql, params = "SELECT * FROM control", ()
            if action:
                sql, params = sql + " WHERE action=?", (action,)
            return [dict(r) for r in c.execute(sql + " ORDER BY seq", params)]

    # ------------------------------------------------------------------ publication bookkeeping
    def pending_outbox(self):
        with self.connect() as c:
            return [dict(r) for r in c.execute("SELECT * FROM outbox WHERE delivered_generation IS NULL ORDER BY seq")]

    def record_generation(self, channel, manifest_sha256, records, outbox_through):
        """Append a publication generation and mark the outbox it covers as delivered (one transaction)."""
        with self._write() as c:
            cur = c.execute("INSERT INTO generations(channel,at,outbox_through,manifest_sha256,records) VALUES(?,?,?,?,?)",
                            (channel, now(), outbox_through, manifest_sha256, records))
            generation = cur.lastrowid
            c.execute("UPDATE outbox SET delivered_generation=? WHERE delivered_generation IS NULL AND seq<=?",
                      (generation, outbox_through))
            return generation

    def generations(self, channel=None):
        with self.connect() as c:
            sql, params = "SELECT * FROM generations", ()
            if channel:
                sql, params = sql + " WHERE channel=?", (channel,)
            return [dict(r) for r in c.execute(sql + " ORDER BY generation", params)]

    def outbox_high_water(self):
        with self.connect() as c:
            return c.execute("SELECT coalesce(max(seq),0) FROM outbox").fetchone()[0]

    # ------------------------------------------------------------------ integrity
    def verify(self):
        """Audit every version: bytes match hashes, edges resolve, current pointers exist, outbox covers versions."""
        problems = []
        with self.connect() as c:
            versions = c.execute("SELECT record_id, version, sha256, byte_length FROM versions").fetchall()
            for v in versions:
                try:
                    raw = self._raw(c, v["record_id"], v["version"], v["sha256"])
                    if v["byte_length"] is not None and len(raw) != v["byte_length"]:
                        problems.append(("length", v["record_id"], v["version"]))
                except (ValueError, OSError) as error:
                    problems.append(("bytes", v["record_id"], v["version"], str(error)))
            for r in c.execute("SELECT id, current_version FROM records WHERE current_version NOT IN "
                               "(SELECT version FROM versions WHERE record_id=records.id)"):
                problems.append(("current_pointer", r[0], r[1]))
            for e in c.execute("SELECT record_id, version, target, target_version FROM edges WHERE NOT EXISTS "
                               "(SELECT 1 FROM versions v WHERE v.record_id=edges.target AND v.version=edges.target_version)"):
                problems.append(("edge", *tuple(e)))
            missing_outbox = c.execute("SELECT count(*) FROM versions v WHERE NOT EXISTS (SELECT 1 FROM outbox o WHERE "
                                       "o.record_id=v.record_id AND o.version=v.version AND o.topic='record.accepted')").fetchone()[0]
            if missing_outbox:
                problems.append(("outbox", missing_outbox))
            check = c.execute("PRAGMA integrity_check").fetchone()[0]
            if check != "ok":
                problems.append(("sqlite", check))
            counts = {"records": c.execute("SELECT count(*) FROM records").fetchone()[0], "versions": len(versions),
                      "edges": c.execute("SELECT count(*) FROM edges").fetchone()[0],
                      "aliases": c.execute("SELECT count(*) FROM aliases").fetchone()[0],
                      "control_events": c.execute("SELECT count(*) FROM control").fetchone()[0],
                      "generations": c.execute("SELECT count(*) FROM generations").fetchone()[0]}
        return {"ok": not problems, "problems": problems, "counts": counts}

    def fingerprint(self):
        """A content fingerprint over every record version (id, version, hash, kind). Independent of storage paths."""
        h = hashlib.sha256()
        with self.connect() as c:
            for row in c.execute("SELECT v.record_id, v.version, v.sha256, r.kind FROM versions v JOIN records r ON r.id=v.record_id "
                                 "ORDER BY v.record_id, v.version"):
                h.update(("|".join(map(str, tuple(row))) + "\n").encode())
        return h.hexdigest()

    def inventory(self):
        """Counts by cabinet, drawer and kind, current versions only."""
        with self.connect() as c:
            return [dict(r) for r in c.execute("SELECT cabinet, drawer, kind, count(*) AS records FROM records "
                                               "GROUP BY cabinet, drawer, kind ORDER BY cabinet, drawer, kind")]

    # ------------------------------------------------------------------ proof-compatible page bundle
    def bundle(self, page, school=None, season=None, audience="internal"):
        from .bundles import proof_bundle
        return proof_bundle(self, page, school, season, audience)
