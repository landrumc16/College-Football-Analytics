"""Partitioned retrieval index on a real catalog: every public record individually retrievable, bounded partitions,
verified, deterministic, old index folders pruned.

Acceptance module, run explicitly (builds a catalog, beyond the default suite's time budget):

    CFB_TEST_LIMIT_SECONDS=300 PYTHONPATH=src python -m pytest -q tests/knowledge/index_acceptance.py

Fast synthetic checks of the same builder stay in test_index.py.
"""
from __future__ import annotations

import json

import pytest

from cfa_knowledge import Catalog
from cfa_knowledge.importers import populate
from cfa_knowledge.index import BROAD_POSTINGS, LARGE_PAYLOAD, bucket, read_partition, words
from cfa_knowledge.publish import publish


@pytest.fixture(scope="module")
def pub(tmp_path_factory):
    root = tmp_path_factory.mktemp("idx")
    catalog = Catalog(root / "catalog.sqlite", root / "objects")
    populate(catalog, history=False)
    receipt = publish(catalog, root / "pub")
    manifest = json.loads((root / "pub" / "manifest.json").read_bytes())
    index_dir = root / "pub" / manifest["index"].rsplit("/", 1)[0]
    return {"root": root, "catalog": catalog, "receipt": receipt, "manifest": manifest, "dir": index_dir,
            "index": json.loads((index_dir / "manifest.json").read_bytes())}


def load(pub, name):
    return read_partition(pub["dir"], pub["index"], name)


def test_partitions_are_stored_compressed_and_verified_both_ways(pub):
    files = pub["index"]["files"]
    stored, raw = sum(m["bytes"] for m in files.values()), sum(m["raw_bytes"] for m in files.values())
    assert all(m["path"] == f"../parts/{m['sha256'][:2]}/{m['sha256']}.json.gz" and (pub["dir"] / m["path"]).exists() for m in files.values())
    assert not any((pub["dir"] / n).exists() for n in files)
    assert stored * 4 < raw, (stored, raw)


def test_every_public_record_is_in_exactly_one_record_shard(pub):
    public = {r["record_id"]: r for r in pub["catalog"].current(audience="public")}
    n = pub["index"]["shards"]["records"]
    seen = {}
    for name in pub["index"]["files"]:
        if name.startswith("records/"):
            for rid, entry in load(pub, name).items():
                assert rid not in seen and name == f"records/r{bucket(rid, n):03d}.json"
                seen[rid] = entry
    assert set(seen) == set(public) and pub["index"]["records"] == len(public)
    for rid, entry in seen.items():
        assert entry["v"] == public[rid]["version"] and entry["sha256"] == public[rid]["sha256"]
        assert entry["payload"] == public[rid]["payload"] or entry["payload_omitted"]["bytes"] > LARGE_PAYLOAD


def test_the_generation_names_a_verified_index_and_catalog_json_stays_small(pub):
    assert pub["manifest"]["index"] in pub["manifest"]["files"]
    assert pub["manifest"]["files"]["catalog.json"]["bytes"] < 100_000
    catalog = json.loads((pub["root"] / "pub" / "catalog.json").read_bytes())
    assert "records" not in catalog and catalog["listing"]["counted"] == pub["index"]["records"]


def test_search_school_and_browse_partitions_cover_their_records(pub):
    idx = pub["index"]
    tech = next(s for s in idx["schools"] if s["name"] == "Texas Tech")
    key = f"{tech['id']}|2020s"
    part = load(pub, f"school/s{bucket(key, idx['shards']['school']):03d}.json")
    rows = [part["rows"][i] for i in part["schools"][key]]
    assert len(rows) == tech["decades"]["2020s"] and any(r["kind"] == "game" for r in rows)
    word = "miami"
    assert word not in idx["broad_words"]
    postings = load(pub, f"search/t{bucket(word, idx['shards']['search']):03d}.json")
    assert postings["terms"][word] and all(word in words(postings["rows"][i]["title"]) for i in postings["terms"][word])
    assert all(n > BROAD_POSTINGS for n in idx["broad_words"].values())
    browsed = sum(len(load(pub, p)["rows"]) for cab in idx["browse"].values() for s in cab.values() for p in s["pages"])
    assert browsed == sum(n for n in idx["seasons"].values())


def test_links_and_backlinks_are_public_and_navigable(pub):
    entries = {}
    for name in pub["index"]["files"]:
        if name.startswith("records/"):
            entries.update(load(pub, name))
    linked = [e for e in entries.values() if e["links"]]
    assert linked
    for e in linked[:500]:
        for link in e["links"]:
            assert link["target"] in entries and link["title"] == entries[link["target"]]["title"]
            assert any(b["source"] == e["id"] for b in entries[link["target"]]["backlinks"]) or entries[link["target"]]["backlink_count"] > 25


def test_index_is_deterministic_and_old_index_folders_are_pruned(pub):
    out = pub["root"] / "pub"
    second = publish(pub["catalog"], out)
    third = publish(pub["catalog"], out)
    m2 = json.loads((out / "manifest.json").read_bytes())
    assert third["generation"] == second["generation"] + 1
    assert second["files"][f"index-{second['generation']:05d}/manifest.json"]["sha256"] == \
        third["files"][f"index-{third['generation']:05d}/manifest.json"]["sha256"]
    # Unchanged partitions are shared: two identical generations store each partition once, and nothing unreferenced stays.
    parts = sorted(p for p in (out / "parts").rglob("*.json.gz"))
    m3 = json.loads((out / f"index-{third['generation']:05d}" / "manifest.json").read_bytes())
    assert len(parts) == len({m["sha256"] for m in m3["files"].values()})
    folders = sorted(p.name for p in out.glob("index-*"))
    assert folders == [f"index-{second['generation']:05d}", f"index-{third['generation']:05d}"], folders
    assert m2["index"] == f"index-{third['generation']:05d}/manifest.json"
