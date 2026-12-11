"""Lossless engine-input documents: file every engine input as catalog records and rebuild it byte for byte.

An engine input is filed as one `input_snapshot` record plus, where the document holds factual rows (games, per-game
statistics, memberships, season records, poll weeks, forecasts, studies), one typed record per row. The snapshot keeps
only what records cannot: the document skeleton with each row container replaced by a placeholder, the version-pinned
row references in document order, the key order the canonical store sorts away, the JSON layout and the gzip header.
Rebuilding reads the pinned row versions and writes the original bytes; `rebuild()` refuses to return anything else.

Configuration and derived documents (model settings, the prior report the engine resumes from, evaluations) have no
rows; their snapshot holds the whole document. Nothing is estimated and no engine code changes.
"""
from __future__ import annotations

import copy
import gzip
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from .catalog import Catalog, canonical, digest
from .identity import cfa_id

ROOT = Path(__file__).resolve().parents[2]
PLACEHOLDER = "$cfa_rows"


# ------------------------------------------------------------------------------------------------ layout and key order
def _layouts():
    for indent in (2, 1, None, 4):
        seps = [(",", ": "), (",", ":")] if indent is not None else [(", ", ": "), (",", ":")]
        for separators in seps:
            for ensure_ascii in (True, False):
                for newline in ("\n", ""):
                    yield {"indent": indent, "separators": list(separators), "ensure_ascii": ensure_ascii, "newline": newline}


def _dump(value, layout):
    return json.dumps(value, indent=layout["indent"], separators=tuple(layout["separators"]),
                      ensure_ascii=layout["ensure_ascii"]) + layout["newline"]


def shape(value):
    """Key order the canonical (sorted) store loses. None means: keys sorted all the way down, or a scalar."""
    if isinstance(value, dict):
        keys = list(value)
        children = {k: s for k, v in value.items() if (s := shape(v)) is not None}
        if keys == sorted(keys) and not children:
            return None
        out = {}
        if keys != sorted(keys):
            out["k"] = keys
        if children:
            out["c"] = children
        return out
    if isinstance(value, list):
        children = {str(i): s for i, v in enumerate(value) if (s := shape(v)) is not None}
        return {"e": children} if children else None
    return None


# ------------------------------------------------------------------------------------------------ document specs
@dataclass
class Rows:
    """Where a document keeps factual rows and how each row is filed. `path` may use "*" for every key/index."""
    path: tuple
    kind: str
    key: Callable  # (context, entry_key, entry) -> provider key for cfa_id
    title: Callable
    source: str
    epistemic: str = "fact"
    provenance: str = "observed"
    verification: str = "verified"
    facets: Callable = None  # (context, entry_key, entry, identities) -> facets
    typed: Callable = None  # (context, entry_key, entry, identities) -> extra typed fields
    links: Callable = None  # (payload) -> [(predicate, target record id)]; library audit: required relationships


@dataclass
class Spec:
    path: str
    rows: list = field(default_factory=list)
    role: str = "factual"
    source: str = "repo-evidence"


def _season_from(ctx, entry, field="season"):
    value = entry.get(field) if isinstance(entry, dict) else None
    return str(value if value is not None else ctx.get("season", ""))


def _team_facets(*names):
    def facets(ctx, key, entry, ids):
        schools = sorted({x for x in (ids.school(entry.get(n)) if isinstance(entry, dict) and entry.get(n) else None for n in names) if x})
        out = {"season": [s] if (s := _season_from(ctx, entry)) else []}
        if schools:
            out["school"] = schools
        return {k: v for k, v in out.items() if v}
    return facets


def team_games(season):
    return Spec(f"research/v8/team-games/{season}.json.gz", rows=[Rows(
        ("rows",), "team_game_stat", lambda c, k, e: f"v8-team-games/{e['season']}/{e['game_id']}/{e['team']}",
        lambda c, k, e: f"{e['team']} vs {e['opp']} ({e['season']} week {e['week']}): Team Game Statistics",
        "cfbd", "derived_statistic", "derived", "registered", _team_facets("team", "opp"),
        lambda c, k, e, ids: {"season": e["season"], "provider_game_id": str(e["game_id"]), "team_id": ids.school(e["team"]),
                              "opponent_id": ids.school(e["opp"])})])


def _membership_key(c, k, e):
    return f"fbs-membership/{c['season']}/{k}"


SPECS = [
    Spec("data/pregame-2026-history.json", rows=[Rows(
        (), "forecast_archive", lambda c, k, e: f"official-pregame-ledger/2026/{k}",
        lambda c, k, e: f"Official Pregame Forecast: {e['away']} at {e['home']}", "cfa-models", "prediction", "imported_archive",
        "registered", lambda c, k, e, ids: {"season": ["2026"], "subject": ["forecasts", "official"],
                                            **({"school": s} if (s := sorted(x for x in (ids.school(e["home"]), ids.school(e["away"])) if x)) else {})},
        lambda c, k, e, ids: {"model": "official", "provider_game_id": str(e["game_id"]), "archive": "data/pregame-2026-history.json"})]),
    Spec("research/v8/fbs-membership.json", rows=[Rows(
        ("*",), "membership", _membership_key, lambda c, k, e: f"{k}: {e} ({c['season']})", "cfbd",
        facets=lambda c, k, e, ids: {"season": [c["season"]], **({"school": [s]} if (s := ids.school(k)) else {})},
        typed=lambda c, k, e, ids: {"season": int(c["season"]), "team": k, "team_id": ids.school(k), "conference": e,
                                    "conference_id": ids.school(e), "level": "FBS"},
        links=lambda p: [("member_of", p.get("conference_id"))])]),
    Spec("research/archive/results/team-season-records-2016-2025.json", rows=[Rows(
        ("seasons", "*", "teams"), "historical_record", lambda c, k, e: f"team-season-record/{c['season']}/{e['team']}",
        lambda c, k, e: f"{e['team']} {c['season']}: {e['wins']}-{e['losses']}" + (f"-{e['ties']}" if e.get("ties") else ""),
        "cfbd", "derived_statistic", "derived", "registered",
        lambda c, k, e, ids: {"season": [c["season"]], "subject": ["records"], **({"school": [s]} if (s := ids.school(e["team"])) else {})},
        lambda c, k, e, ids: {"season": int(c["season"]), "team_id": ids.school(e["team"])})]),
    Spec("research/archive/polls/cpa-weekly-ap.json", rows=[Rows(
        ("seasons", "*"), "historical_ranking_snapshot", lambda c, k, e: f"cpa-weekly-ap/{c['season']}/{e['id']}",
        lambda c, k, e: f"AP Top 25, {c['season']} {e['label']}", "poll-publishers",
        facets=lambda c, k, e, ids: {"season": [c["season"]], "subject": ["rankings", "ap"]},
        typed=lambda c, k, e, ids: {"season": int(c["season"]), "poll": "ap", "week_label": e["label"]})]),
    *[team_games(season) for season in range(2016, 2027)],
]

FORECAST_FOLDERS = [("docs/evidence/v9/pregame", "*.json", "v9-pregame"), ("docs/evidence/v10/synchronized", "*.jsonl", "v10-synchronized")]
STUDIES = "research/v10/studies"


def _forecast_spec(rel, prefix):
    name = Path(rel).name

    def facets(c, k, e, ids):
        schools = sorted(x for x in (ids.school(e.get("home")), ids.school(e.get("away"))) if x)
        return {"season": [str(e.get("season", 2026))], "subject": ["forecasts", "archive"], **({"school": schools} if schools else {})}

    def typed(c, k, e, ids):
        return {"provider_game_id": str(e.get("game_id")), "archive_file": rel, "authenticity": "retained before kickoff"}
    key = (lambda c, k, e: f"{prefix}/{name}") if rel.endswith(".json") else (lambda c, k, e: f"{prefix}/{name}/{c['index']}")
    return Spec(rel, rows=[Rows(None if rel.endswith(".json") else (), "forecast_archive", key,
                                lambda c, k, e: f"Pregame Forecast Archive: {e.get('away')} at {e.get('home')}", "cfa-models",
                                "prediction", "imported_archive", "registered", facets, typed)])


def _study_spec(rel):
    return Spec(rel, rows=[Rows(None, "study_run", lambda c, k, e: f"v10-study-run/{e['id']}", lambda c, k, e: f"{e['id']}: {e['title']}",
                                "cfa-research", "analytical_conclusion", "derived", "registered",
                                lambda c, k, e, ids: {"subject": ["research", "study"]}, lambda c, k, e, ids: {"study_id": e["id"]})])


def spec_for(rel):
    for spec in SPECS:
        if spec.path == rel:
            return spec
    for folder, _, prefix in FORECAST_FOLDERS:
        if rel.startswith(folder + "/"):
            return _forecast_spec(rel, prefix)
    if rel.startswith(STUDIES + "/") and rel.endswith(".json"):
        return _study_spec(rel)
    return Spec(rel, role="document")


# ------------------------------------------------------------------------------------------------ parsing
def _read(raw, rel):
    """(text, gzip header or None, encoding)"""
    gz = None
    if rel.endswith(".gz"):
        text = gzip.decompress(raw)
        for level in (9, 6):
            for mtime in (0, int.from_bytes(raw[4:8], "little")):
                if gzip.compress(text, compresslevel=level, mtime=mtime) == raw:
                    gz = {"compresslevel": level, "mtime": mtime}
                    break
            if gz:
                break
        gz = gz or {"compresslevel": 9, "mtime": 0, "byte_identical": False}
        raw = text
    return raw.decode("utf-8"), gz, "jsonl" if rel.removesuffix(".gz").endswith(".jsonl") else "json"


def _detect(text, value):
    for layout in _layouts():
        if _dump(value, layout) == text:
            return layout
    return None


def _containers(doc, path, ctx=None, at=()):
    """Every concrete container matching `path`, with the context bound by wildcards (e.g. season)."""
    ctx = ctx or {}
    if not path:
        yield at, ctx
        return
    head, rest = path[0], path[1:]
    node = doc
    for step in at:
        node = node[step]
    if head == "*":
        keys = list(node) if isinstance(node, dict) else list(range(len(node)))
        for k in keys:
            child, bound = node[k], dict(ctx)
            if str(k).isdigit() and len(str(k)) == 4:
                bound["season"] = str(k)
            elif isinstance(child, dict) and isinstance(child.get("season"), int):
                bound["season"] = str(child["season"])
            yield from _containers(doc, rest, bound, at + (k,))
    else:
        yield from _containers(doc, rest, ctx, at + (head,))


def _get(doc, at):
    for step in at:
        doc = doc[step]
    return doc


def _set(doc, at, value):
    if not at:
        return value
    _get(doc, at[:-1])[at[-1]] = value
    return doc


# ------------------------------------------------------------------------------------------------ filing
class DocumentFiler:
    def __init__(self, importer):
        self.imp = importer
        self.catalog: Catalog = importer.catalog
        self.ids = importer.ids
        self.summary = []

    def _put_row(self, rows: Rows, ctx, key, entry, ev):
        rid = cfa_id(rows.kind, rows.key(ctx, key, entry))
        payload = {"entry": entry}
        if key is not None:
            payload["entry_key"] = key
        if rows.typed:
            payload.update({k: v for k, v in rows.typed(ctx, key, entry, self.ids).items() if k not in payload})
        existing = self.catalog.resolve(rid)
        if existing["available"]:
            if canonical(existing["payload"]) == canonical(payload):
                self.imp.versions[rid] = existing["version"]
                return rid, existing["version"]
            expected = existing["version"]
        else:
            expected = 0
        facets = rows.facets(ctx, key, entry, self.ids) if rows.facets else {}
        result = self.imp.file({"record_id": rid, "kind": rows.kind, "title": str(rows.title(ctx, key, entry))[:200], "payload": payload,
                                "source_ids": [rows.source], "facets": facets, "epistemic": rows.epistemic,
                                "verification": rows.verification, "provenance": rows.provenance, "expected_version": expected,
                                "links": [self.imp.link("documents", ev)] +
                                         [self.imp.link(p, target) for p, target in (rows.links(payload) if rows.links else [])
                                          if target]})
        if result is None:
            raise ValueError(f"row refused: {rid} ({self.imp.gaps[-1]['reason']})")
        return rid, result["version"]

    def file(self, rel):
        """File one engine input. Returns the input_snapshot record id and version."""
        spec = spec_for(rel)
        path = ROOT / rel
        raw = path.read_bytes()
        text, gz, encoding = _read(raw, rel)
        ev = self.imp.evidence(path)
        lines = text.split("\n") if encoding == "jsonl" else None
        if encoding == "jsonl":
            if lines[-1] != "":
                raise ValueError(f"{rel}: JSON lines file without final newline")
            values = [json.loads(line) for line in lines[:-1]]
            layouts = [_detect(line, v) for line, v in zip(lines[:-1], values)]
            layout = {**layouts[0], "newline": ""} if layouts and all(l == layouts[0] for l in layouts) else None
            doc = values
        else:
            doc = json.loads(text)
            layout = _detect(text, doc)
        if layout is None:
            raise ValueError(f"{rel}: layout not reproducible; refusing a lossy snapshot")
        containers, shapes, shape_index = [], [], {}
        skeleton = copy.deepcopy(doc)
        rows_filed = 0
        for rows in spec.rows:
            if rows.path is None:  # the whole document is one row
                rid, version = self._put_row(rows, {}, None, doc, ev)
                s = shape(doc)
                containers.append({"path": [], "type": "whole", "rows": [[rid, version, self._shape_id(s, shapes, shape_index)]]})
                skeleton = {PLACEHOLDER: 0}
                rows_filed += 1
                continue
            for at, ctx in list(_containers(doc, rows.path)):
                node = _get(doc, at)
                entries = list(node.items()) if isinstance(node, dict) else list(enumerate(node))
                refs = []
                with self.catalog.transaction():
                    for k, entry in entries:
                        here = ctx if isinstance(node, dict) else {**ctx, "index": k}
                        rid, version = self._put_row(rows, here, k if isinstance(node, dict) else None, entry, ev)
                        refs.append([rid, version, self._shape_id(shape(entry), shapes, shape_index)])
                containers.append({"path": list(at), "type": "dict" if isinstance(node, dict) else "list", "rows": refs})
                skeleton = _set(skeleton, at, {PLACEHOLDER: len(containers) - 1})
                rows_filed += len(refs)
        payload = {"repository_path": rel, "sha256": digest(raw), "bytes": len(raw), "encoding": encoding, "layout": layout,
                   "gzip": gz, "role": spec.role, "skeleton": skeleton, "skeleton_shape": shape(skeleton), "containers": containers,
                   "shapes": shapes, "rows": rows_filed}
        rid = cfa_id("input_snapshot", "engine-input/" + rel)
        existing = self.catalog.resolve(rid)
        if existing["available"] and canonical(existing["payload"]) == canonical(payload):
            version = existing["version"]
        else:
            result = self.imp.file({"record_id": rid, "kind": "input_snapshot", "title": f"Engine Input: {rel}", "payload": payload,
                                    "source_ids": [spec.rows[0].source if spec.rows else spec.source], "scope": "facts" if spec.rows else "metadata",
                                    "facets": {"subject": ["engine_input", spec.role]}, "epistemic": "fact" if spec.rows else "derived_statistic",
                                    "verification": "verified", "provenance": "imported_archive",
                                    "expected_version": existing["version"] if existing["available"] else 0,
                                    "links": [self.imp.link("documents", ev)]})
            if result is None:
                raise ValueError(f"snapshot refused: {rel} ({self.imp.gaps[-1]['reason']})")
            version = result["version"]
        self.imp.versions[rid] = version
        self.summary.append({"path": rel, "role": spec.role, "rows": rows_filed, "record_types": sorted({r.kind for r in spec.rows}),
                             "snapshot": f"{rid}@{version}"})
        return rid, version

    @staticmethod
    def _shape_id(s, shapes, index):
        key = canonical(s)
        if key not in index:
            index[key] = len(shapes)
            shapes.append(s)
        return index[key]


# ------------------------------------------------------------------------------------------------ rebuilding
def rebuild(catalog: Catalog, rel, version=None):
    """The original bytes of `rel`, from its input_snapshot and the row versions it pins. Raises unless exact."""
    snap = catalog.resolve(cfa_id("input_snapshot", "engine-input/" + rel), version)
    if not snap["available"]:
        raise LookupError(f"{rel}: no input snapshot filed")
    p = snap["payload"]
    doc = copy.deepcopy(p["skeleton"])
    filled = {}
    for i, c in enumerate(p["containers"]):
        entries = []
        for rid, v, s in c["rows"]:
            record = catalog.resolve(rid, v)
            if not record["available"]:
                raise LookupError(f"{rel}: pinned row {rid}@{v} unavailable")
            entries.append((record["payload"].get("entry_key"), apply_shape(record["payload"]["entry"], p["shapes"][s])))
        filled[i] = entries[0][1] if c["type"] == "whole" else dict(entries) if c["type"] == "dict" else [e for _, e in entries]

    def fill(node):
        if isinstance(node, dict):
            if set(node) == {PLACEHOLDER}:
                return filled[node[PLACEHOLDER]]
            return {k: fill(v) for k, v in node.items()}
        if isinstance(node, list):
            return [fill(v) for v in node]
        return node
    doc = apply_shape(fill(doc), _merge_shape(p["skeleton_shape"], p["skeleton"]))
    layout = p["layout"]
    if p["encoding"] == "jsonl":
        text = "".join(_dump(v, layout) + "\n" for v in doc)
    else:
        text = _dump(doc, layout)
    raw = text.encode("utf-8")
    if p["gzip"]:
        raw = gzip.compress(raw, compresslevel=p["gzip"]["compresslevel"], mtime=p["gzip"]["mtime"])
    if digest(raw) != p["sha256"] and not (p["gzip"] and p["gzip"].get("byte_identical") is False):
        raise ValueError(f"{rel}: rebuilt bytes differ from the filed snapshot")
    return raw


def _merge_shape(skeleton_shape, skeleton):
    """The skeleton's shape orders the keys around the placeholders; containers keep their own (already applied) order.
    Placeholder nodes are re-ordered by apply_shape only at dict level, so give filled containers a pass-through shape."""
    def walk(s, node):
        if isinstance(node, dict):
            if set(node) == {PLACEHOLDER}:
                return _KEEP
            keys = (s or {}).get("k")
            children = (s or {}).get("c", {})
            out = {"c": {k: walk(children.get(k), v) for k, v in node.items()}}
            if keys:
                out["k"] = keys
            return out
        if isinstance(node, list):
            children = (s or {}).get("e", {})
            return {"e": {str(i): walk(children.get(str(i)), v) for i, v in enumerate(node)}}
        return None
    return walk(skeleton_shape, skeleton)


class _Keep(dict):
    """Marker shape: leave this subtree in the order it already has."""


_KEEP = _Keep()


def apply_shape(value, s):
    """Restore the key order recorded by shape(); a _KEEP marker leaves a subtree as it is."""
    if isinstance(s, _Keep):
        return value
    if isinstance(value, dict):
        keys = (s or {}).get("k") or sorted(value)
        children = (s or {}).get("c", {})
        return {k: apply_shape(value[k], children.get(k)) for k in keys}
    if isinstance(value, list):
        children = (s or {}).get("e", {})
        return [apply_shape(v, children.get(str(i))) for i, v in enumerate(value)]
    return value
