"""Permanent citations: every article version keeps the exact sources it was researched and written from.

A dossier is rebuilt from the Institute's current data, so a Library record that later gains a version (a corrected
score, a reconciled statistic) would change what an existing article cites. Instead, when a build records a new article
version, the sources that version cites (and every source carrying a quotation, which the quotation gate reads) are
frozen in ``research/journal/citations/<slug>.json`` under the version's content digest. From then on the gates, the
renderer and every collection read that version's sources from the snapshot, so a data refresh never requires a
historical article to be regenerated. A new article version is researched against current data and frozen in turn;
earlier snapshots are never rewritten.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DIR = ROOT / "research/journal/citations"


def digest(meta):
    """A version is the article's text and its citations; editorial metadata (reviews, notes) does not make one."""
    content = {"title": meta["title"], "dek": meta.get("dek", ""), "body": meta["body"], "citations": meta["citations"]}
    return hashlib.sha256(json.dumps(content, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def path(slug, directory=None):
    return (directory or DIR) / f"{slug}.json"


def frozen(meta, directory=None):
    """The frozen sources of this exact article version, or None when the version has not been frozen yet."""
    p = path(meta["slug"], directory)
    if not p.exists():
        return None
    want = digest(meta)
    for version in json.loads(p.read_text())["versions"].values():
        if version["sha256"] == want:
            return version["sources"]
    return None


def selection(meta, pool):
    """What a version needs from its pool: the cited sources and every quote-bearing source."""
    cited = {c.get("source") for c in meta["citations"].values()}
    return {k: v for k, v in sorted(pool.items()) if k in cited or v.get("quote")}


def freeze(meta, pool, version, at, note=None, directory=None):
    """Record a version's sources. An existing snapshot for that version is never replaced."""
    p = path(meta["slug"], directory)
    doc = json.loads(p.read_text()) if p.exists() else {"slug": meta["slug"], "versions": {}}
    key = str(version)
    if key in doc["versions"]:
        return False
    missing = sorted({c.get("source") for c in meta["citations"].values()} - set(pool))
    if missing:
        raise ValueError(f"{meta['slug']} v{version}: cited sources not in the pool: {missing}")
    doc["versions"][key] = {"sha256": digest(meta), "frozen_at": at, **({"note": note} if note else {}),
                            "sources": selection(meta, pool)}
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(doc, indent=1, ensure_ascii=False, sort_keys=False) + "\n")
    return True
