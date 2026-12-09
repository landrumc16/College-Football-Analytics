"""Partitioned, hash-verified retrieval index for the Records Room (static files, no hosted service).

A visitor never downloads the whole records room. `index-NNNNN/manifest.json` (verified against the generation manifest) lists
every partition with its SHA-256 and holds only what is needed to choose one: cabinet/drawer/record-type counts, seasons,
schools and the search vocabulary's bucket count. The application then fetches just the partitions a question needs:

  records/rNNN.json   every public current record, full summary + payload + links + backlinks, sharded by ID hash
  search/tNNN.json    title-word postings (exact words), sharded by word hash, with the compact rows they point to
  school/sNNN.json    each school's records by decade (every season), sharded by school|decade hash
  browse/<cabinet>/<season|none>-<page>.json   paged rows for cabinet × season browsing (historical periods included)

Shard counts grow with the data (byte budgets below), so the bytes fetched per question stay roughly constant as the
archive grows. Very common words ("game", "2024") are not posted; they narrow results from another word, a school, a
season or a cabinet instead. Payloads above LARGE_PAYLOAD bytes (engine input documents) are listed with their size and
hash, not embedded; their records stay individually retrievable.

Storage (schema 2): every partition is stored gzip-compressed (`<name>.gz`, fixed header, so rebuilds are byte-identical)
and decompressed by the client after verification. The JSON is highly repetitive (field names, titles, row summaries
repeated across search, school and browse partitions), so this keeps about one seventh of the raw bytes on the static
host. Published generations share content-addressed partitions (`parts/<aa>/<sha256>.json.gz` beside the index folders),
so a partition unchanged by a filing is stored once for every retained generation and a deployment uploads only what
changed. The manifest stays plain JSON and keeps the logical partition names; each entry gives the stored `path`, the
SHA-256 and size of the stored bytes, and the SHA-256 and size of the decoded JSON (`raw_sha256`, `raw_bytes`), so a
host that decodes gzip in transit is still verified.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import math
import re
from collections import defaultdict

from .catalog import CABINET_NAMES, DRAWERS, TYPES, digest

SCHEMA = "cfa-knowledge-index/2"
RECORD_BUDGET = 1_000_000      # raw bytes per record shard (HTTP compression reduces transfer roughly tenfold)
SEARCH_BUDGET = 500_000
SCHOOL_BUDGET = 500_000
PAGE_ROWS = 1_000
BROAD_POSTINGS = 1_500         # words posted on more records than this are listed as broad, not posted
LARGE_PAYLOAD = 64_000
BACKLINK_CAP = 25
WORD = re.compile(r"[a-z0-9]+(?:'[a-z]+)?")


def bucket(key: str, n: int) -> int:
    return int(hashlib.sha256(key.encode()).hexdigest()[:8], 16) % n


def words(text: str) -> list[str]:
    """Search vocabulary: lower-case words of two or more characters (the client applies the same rule)."""
    return sorted({w for w in WORD.findall(text.lower().replace("&", " and ")) if len(w) >= 2})


def decade(season: str) -> str:
    return season[:3] + "0s"


def _dump(data) -> bytes:
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode()


_COMPRESSED: dict[str, bytes] = {}


def compress(raw: bytes) -> bytes:
    """Deterministic gzip (no timestamp or file name in the header). Identical input gives identical bytes, so an
    unchanged partition from an earlier generation in this process is reused instead of being compressed again."""
    key = digest(raw)
    if key not in _COMPRESSED:
        if len(_COMPRESSED) > 20000:
            _COMPRESSED.clear()
        _COMPRESSED[key] = gzip.compress(raw, compresslevel=9, mtime=0)
    return _COMPRESSED[key]


def read_partition(index_dir, manifest, name):
    """Decoded JSON of one partition, verified against the index manifest (schema 1 plain files or schema 2 gzip)."""
    meta = manifest["files"][name]
    stored = (index_dir / meta.get("path", name)).read_bytes()
    if digest(stored) != meta["sha256"] or len(stored) != meta["bytes"]:
        raise ValueError(f"index partition {name} does not match its manifest")
    raw = gzip.decompress(stored) if meta.get("path", name).endswith(".gz") else stored
    if "raw_sha256" in meta and digest(raw) != meta["raw_sha256"]:
        raise ValueError(f"index partition {name} does not decode to its manifest hash")
    return json.loads(raw)


def row(r) -> dict:
    """Compact listing row (search, school and browse partitions); the record shard holds everything else."""
    return {"id": r["record_id"], "v": r["version"], "kind": r["kind"], "cabinet": r["cabinet"], "drawer": DRAWERS[r["kind"]],
            "title": r["title"], "synthetic": r["synthetic"], "seasons": r["facets"].get("season", []), "stale": bool(r["stale_dependencies"])}


def _edges(catalog, records):
    """Outgoing links of each current public version, restricted to public targets."""
    current = {r["record_id"]: r["version"] for r in records}
    out = defaultdict(list)
    with catalog.connect() as c:
        for e in c.execute("SELECT record_id, version, predicate, target, target_version, dependency FROM edges "
                           "ORDER BY record_id, predicate, target"):
            if current.get(e[0]) == e[1] and e[3] in current:
                out[e[0]].append({"predicate": e[2], "target": e[3], "target_version": e[4], "dependency": bool(e[5])})
    return out


def _shard(items: dict, budget: int, prefix: str, sizes: dict) -> dict[str, dict]:
    """Assign keyed items to ceil(total/budget) hash buckets."""
    n = max(1, math.ceil(sum(sizes.values()) / budget))
    files = defaultdict(dict)
    for key, value in items.items():
        files[f"{prefix}{bucket(key, n):03d}.json"][key] = value
    return {"count": n, "files": files}


def build_index(records, links=None, season=None):
    """Pure builder (also used by the scale evaluation with labelled synthetic records). Returns {path: data}."""
    links = links or {}
    titles = {r["record_id"]: (r["title"], r["kind"], r["cabinet"]) for r in records}
    rows = {r["record_id"]: row(r) for r in records}
    backlinks = defaultdict(list)
    for rid, out in links.items():
        for e in out:
            backlinks[e["target"]].append({"predicate": e["predicate"], "source": rid})

    # Record shards: one full, individually retrievable entry per record.
    full, sizes = {}, {}
    for r in records:
        rid = r["record_id"]
        payload_raw = _dump(r["payload"])
        entry = {**rows[rid], "sha256": r["sha256"], "epistemic": r["epistemic"], "verification": r["verification"],
                 "known_at": r["known_at"], "facets": r["facets"], "valid_from": r["valid_from"], "event_at": r["event_at"],
                 "stale_dependencies": r["stale_dependencies"],
                 "links": [{**e, "title": titles[e["target"]][0], "kind": titles[e["target"]][1]} for e in links.get(rid, [])],
                 "backlinks": [{**b, "title": titles[b["source"]][0], "kind": titles[b["source"]][1]}
                               for b in sorted(backlinks.get(rid, []), key=lambda b: (b["predicate"], b["source"]))[:BACKLINK_CAP]],
                 "backlink_count": len(backlinks.get(rid, []))}
        if len(payload_raw) > LARGE_PAYLOAD:
            entry["payload"] = None
            entry["payload_omitted"] = {"bytes": len(payload_raw), "sha256": digest(payload_raw),
                                        "reason": "large document; listed by size and hash, not embedded in the browse index"}
        else:
            entry["payload"] = r["payload"]
        full[rid] = entry
        sizes[rid] = len(_dump(entry))
    rec = _shard(full, RECORD_BUDGET, "records/r", sizes)

    # Search postings by exact word, with the compact rows each bucket refers to.
    postings = defaultdict(list)
    for rid, rw in rows.items():
        for w in words(rw["title"]):
            postings[w].append(rid)
    broad = {w: len(ids) for w, ids in postings.items() if len(ids) > BROAD_POSTINGS}
    posted = {w: ids for w, ids in postings.items() if w not in broad}
    row_bytes = {rid: len(_dump(rw)) for rid, rw in rows.items()}
    search_total = sum(row_bytes[i] + 40 for ids in posted.values() for i in ids)
    n_search = max(1, math.ceil(search_total / SEARCH_BUDGET))
    search = defaultdict(lambda: {"terms": {}, "rows": {}})
    for w, ids in posted.items():
        f = search[f"search/t{bucket(w, n_search):03d}.json"]
        f["terms"][w] = ids
        for i in ids:
            f["rows"][i] = rows[i]

    # School partitions keyed by school and decade, so one school's history stays reachable without any single partition
    # growing with the archive. A record with several seasons is listed under each decade it spans.
    by_school = defaultdict(set)
    for r in records:
        for s in r["facets"].get("school", []):
            for d in {decade(x) for x in r["facets"].get("season", [])} or {"none"}:
                by_school[f"{s}|{d}"].add(r["record_id"])
    school_total = sum(row_bytes[i] for ids in by_school.values() for i in ids)
    n_school = max(1, math.ceil(school_total / SCHOOL_BUDGET))
    schools = defaultdict(lambda: {"schools": {}, "rows": {}})
    for key, ids in by_school.items():
        f = schools[f"school/s{bucket(key, n_school):03d}.json"]
        f["schools"][key] = sorted(ids)
        for i in ids:
            f["rows"][i] = rows[i]

    # Browse pages by cabinet × season (records with several seasons are paged under each; "none" = no season).
    groups = defaultdict(list)
    for rid, rw in rows.items():
        for s in rw["seasons"] or ["none"]:
            groups[(rw["cabinet"], s)].append(rw)
    browse, pages = {}, defaultdict(dict)
    for (cab, s), items in sorted(groups.items()):
        items.sort(key=lambda x: (x["drawer"], x["kind"], x["title"], x["id"]))
        n = math.ceil(len(items) / PAGE_ROWS)
        names = []
        for p in range(n):
            name = f"browse/{cab}/{s}-{p:03d}.json"
            browse[name] = {"cabinet": cab, "season": s, "page": p, "pages": n, "rows": items[p * PAGE_ROWS:(p + 1) * PAGE_ROWS]}
            names.append(name)
        pages[cab][s] = {"records": len(items), "pages": names}

    files = {**rec["files"], **search, **schools, **browse}
    return {"files": {k: dict(v) for k, v in files.items()}, "record_shards": rec["count"], "search_shards": n_search,
            "school_shards": n_school, "broad": broad, "browse": pages, "rows": rows, "by_school": by_school}


def coverage(rows):
    counts = defaultdict(lambda: defaultdict(lambda: defaultdict(int)))
    for rw in rows.values():
        counts[rw["cabinet"]][rw["drawer"]][rw["kind"]] += 1
    cabinets = []
    for code, name in CABINET_NAMES.items():
        drawers = []
        for drawer in sorted({spec["drawer"] for spec in TYPES.values() if spec["cabinet"] == code}):
            types = sorted(k for k, spec in TYPES.items() if spec["cabinet"] == code and spec["drawer"] == drawer and not spec.get("legacy_proof_kind"))
            filled = dict(counts.get(code, {}).get(drawer, {}))
            if types or filled:
                drawers.append({"drawer": drawer, "record_types": types, "records": filled})
        cabinets.append({"code": code, "name": name, "records": sum(sum(d["records"].values()) for d in drawers), "drawers": drawers})
    return cabinets


def school_list(by_school, names):
    out = defaultdict(lambda: {"records": set(), "decades": {}})
    for key, ids in by_school.items():
        s, d = key.split("|")
        out[s]["records"] |= ids
        out[s]["decades"][d] = len(ids)
    return sorted(({"id": s, "name": names.get(s, s), "records": len(v["records"]), "decades": dict(sorted(v["decades"].items()))}
                   for s, v in out.items()), key=lambda x: (x["name"], x["id"]))


def write_index(out_dir, records, links, school_names, season, synthetic_label=None, shared=None):
    """Write every partition plus index/manifest.json; return the manifest entry (hash and size) for the generation.

    With `shared` (the generation root's `parts` folder, a sibling of the final index folder), partitions are stored once
    by content hash and named relative to the index folder (`../parts/...`); otherwise they sit inside the index folder."""
    built = build_index(records, links, season)
    root = out_dir
    root.mkdir(parents=True, exist_ok=True)
    files = {}
    for name, data in sorted(built["files"].items()):
        raw = _dump(data)
        stored = compress(raw)
        sha = digest(stored)
        if shared is not None:
            rel = f"../parts/{sha[:2]}/{sha}.json.gz"
            path = shared / sha[:2] / f"{sha}.json.gz"
        else:
            rel, path = name + ".gz", root / (name + ".gz")
        path.parent.mkdir(parents=True, exist_ok=True)
        if not (shared is not None and path.exists() and digest(path.read_bytes()) == sha):
            path.write_bytes(stored)
        files[name] = {"path": rel, "sha256": sha, "bytes": len(stored), "raw_sha256": digest(raw), "raw_bytes": len(raw)}
    season_counts = defaultdict(int)
    for rw in built["rows"].values():
        for s in rw["seasons"] or ["none"]:
            season_counts[s] += 1
    manifest = {
        "schema": SCHEMA, "current_season": season, "records": len(built["rows"]), "cabinets": coverage(built["rows"]),
        "seasons": dict(sorted(season_counts.items())),
        "schools": school_list(built["by_school"], school_names),
        "shards": {"records": built["record_shards"], "search": built["search_shards"], "school": built["school_shards"]},
        "broad_words": built["broad"], "browse": built["browse"], "files": files,
        "rules": {"words": "lower-case [a-z0-9]+ (apostrophe suffix kept), length >= 2, '&' read as 'and'",
                  "bucket": "int(sha256(key)[:8], 16) % shards", "encoding": "gzip; sha256/bytes describe the stored file, raw_sha256/raw_bytes the decoded JSON", "large_payload_bytes": LARGE_PAYLOAD, "backlink_cap": BACKLINK_CAP},
        **({"synthetic": synthetic_label} if synthetic_label else {}),
    }
    raw = json.dumps(manifest, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode()
    (root / "manifest.json").write_bytes(raw)
    return {"sha256": digest(raw), "bytes": len(raw)}, manifest


def publish_index(catalog, out_dir, season, records=None, shared=None):
    records = records if records is not None else catalog.current(audience="public")
    names = {r["record_id"]: r["payload"].get("name") or r["title"] for r in records if r["kind"] == "organization"}
    return write_index(out_dir, records, _edges(catalog, records), names, season, shared=shared)


def prune_parts(gen_root):
    """Remove shared partitions that no retained index folder names. Returns the number removed."""
    keep = set()
    for manifest in gen_root.glob("index-*/manifest.json"):
        for meta in json.loads(manifest.read_bytes())["files"].values():
            keep.add((manifest.parent / meta.get("path", "")).resolve())
    removed = 0
    for path in (gen_root / "parts").rglob("*.json.gz") if (gen_root / "parts").exists() else []:
        if path.resolve() not in keep:
            path.unlink()
            removed += 1
    return removed
