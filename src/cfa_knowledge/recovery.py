"""Backup, restore and portable export for the records room.

- backup(): a consistent SQLite online backup plus the content-addressed object store, with a manifest that
  records the catalog fingerprint and the hash of every object file.
- restore(): copies a backup into a fresh location, re-verifies every version's bytes, and refuses a restore whose
  fingerprint does not match the manifest.
- export_jsonl(): every immutable version as one JSON line (identity, metadata, facets, links, payload). This is
  the storage-independent form: any later database can be rebuilt from it without this code.
"""
from __future__ import annotations

import json
import shutil
import sqlite3
from pathlib import Path

from .catalog import Catalog, digest, now


def backup(catalog: Catalog, dest):
    dest = Path(dest)
    if dest.exists() and any(dest.iterdir()):
        raise FileExistsError(f"backup destination {dest} is not empty")
    dest.mkdir(parents=True, exist_ok=True)
    with catalog.connect() as src, sqlite3.connect(dest / "catalog.sqlite") as out:
        src.backup(out)
    objects = {}
    if catalog.objects.exists():
        shutil.copytree(catalog.objects, dest / "objects")
        for f in sorted((dest / "objects").rglob("*")):
            if f.is_file():
                objects[str(f.relative_to(dest))] = digest(f.read_bytes())
    restored = Catalog(dest / "catalog.sqlite", dest / "objects")
    manifest = {"schema": "cfa-knowledge-backup/1", "created_at": now(), "fingerprint": catalog.fingerprint(),
                "counts": restored.verify()["counts"], "objects": objects,
                "catalog_sqlite_sha256": digest((dest / "catalog.sqlite").read_bytes())}
    (dest / "backup-manifest.json").write_text(json.dumps(manifest, indent=1, sort_keys=True))
    return manifest


def restore(backup_dir, dest):
    backup_dir, dest = Path(backup_dir), Path(dest)
    manifest = json.loads((backup_dir / "backup-manifest.json").read_text())
    if digest((backup_dir / "catalog.sqlite").read_bytes()) != manifest["catalog_sqlite_sha256"]:
        raise ValueError("backup catalog file does not match its manifest")
    for rel, sha in manifest["objects"].items():
        if digest((backup_dir / rel).read_bytes()) != sha:
            raise ValueError(f"backup object {rel} does not match its manifest")
    if dest.exists() and any(dest.iterdir()):
        raise FileExistsError(f"restore destination {dest} is not empty")
    dest.mkdir(parents=True, exist_ok=True)
    shutil.copy2(backup_dir / "catalog.sqlite", dest / "catalog.sqlite")
    if (backup_dir / "objects").exists():
        shutil.copytree(backup_dir / "objects", dest / "objects")
    catalog = Catalog(dest / "catalog.sqlite", dest / "objects")
    report = catalog.verify()
    if not report["ok"]:
        raise ValueError(f"restored catalog failed verification: {report['problems'][:5]}")
    if catalog.fingerprint() != manifest["fingerprint"]:
        raise ValueError("restored catalog fingerprint differs from backup manifest")
    return {"ok": True, "fingerprint": manifest["fingerprint"], "counts": report["counts"]}


def export_jsonl(catalog: Catalog, path):
    """Write every version (all audiences; this is an internal recovery export, never published)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with catalog.connect() as c, path.open("w") as out:
        rows = c.execute("SELECT r.id, r.kind, r.cabinet, r.drawer, v.* FROM records r JOIN versions v ON v.record_id=r.id "
                         "ORDER BY v.commit_sequence, v.record_id, v.version").fetchall()
        for row in rows:
            raw = catalog._raw(c, row["record_id"], row["version"], row["sha256"])
            facets = {}
            for f in c.execute("SELECT facet, value FROM facets WHERE record_id=? AND version=? ORDER BY facet, value",
                               (row["record_id"], row["version"])):
                facets.setdefault(f[0], []).append(f[1])
            links = [dict(e) for e in c.execute("SELECT predicate, target, target_version, dependency FROM edges "
                                                "WHERE record_id=? AND version=? ORDER BY predicate, target",
                                                (row["record_id"], row["version"]))]
            meta = {k: row[k] for k in ("record_id", "version", "kind", "cabinet", "drawer", "title", "sha256", "byte_length",
                                        "epistemic", "verification", "scope", "synthetic", "provenance", "known_at",
                                        "valid_from", "event_at", "observed_at", "sources", "commit_sequence")}
            out.write(json.dumps({**meta, "facets": facets, "links": links, "payload": json.loads(raw)},
                                 ensure_ascii=False, sort_keys=True) + "\n")
            n += 1
    return {"versions": n, "sha256": digest(path.read_bytes())}
