"""Partitioned retrieval index: every public record individually retrievable, bounded partitions, verified, deterministic."""
from __future__ import annotations

import json

import pytest

from cfa_knowledge import Catalog
from cfa_knowledge.importers import populate
from cfa_knowledge.index import BROAD_POSTINGS, LARGE_PAYLOAD, bucket, build_index, words
from cfa_knowledge.publish import publish
from cfa_knowledge.scale import LABEL, measure, synthetic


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
    return json.loads((pub["dir"] / name).read_bytes())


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
    folders = sorted(p.name for p in out.glob("index-*"))
    assert folders == [f"index-{second['generation']:05d}", f"index-{third['generation']:05d}"], folders
    assert m2["index"] == f"index-{third['generation']:05d}/manifest.json"


def test_bytes_per_question_do_not_grow_with_labelled_synthetic_scale():
    small, big = (measure(*synthetic(n)[:2]) for n in (20_000, 80_000))
    for question in small["bytes_per_question"]:
        assert big["bytes_per_question"][question] < 3_000_000
    assert big["total_bytes"] > 3 * small["total_bytes"] and big["partitions"] > small["partitions"]
    records, _, _ = synthetic(100)
    assert all(r["synthetic"] and r["payload"]["label"] == LABEL for r in records)


def test_words_rule_matches_the_client():
    assert words("Texas A&M at Miami (FL) 2016: Team Game Statistics") == \
        ["2016", "and", "at", "fl", "game", "miami", "statistics", "team", "texas"]
    assert build_index([])["files"] == {}
