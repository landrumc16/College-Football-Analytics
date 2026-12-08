"""Partitioned retrieval index, fast checks with labelled synthetic records (index_acceptance.py covers a real catalog)."""
from __future__ import annotations

from cfa_knowledge.index import bucket, build_index, words
from cfa_knowledge.scale import LABEL, measure, synthetic


def test_bytes_per_question_do_not_grow_with_labelled_synthetic_scale():
    small, big = (measure(*synthetic(n)[:2]) for n in (8_000, 32_000))
    for question in small["bytes_per_question"]:
        assert big["bytes_per_question"][question] < 3_000_000
    assert big["total_bytes"] > 3 * small["total_bytes"] and big["partitions"] > small["partitions"]
    records, _, _ = synthetic(100)
    assert all(r["synthetic"] and r["payload"]["label"] == LABEL for r in records)


def test_words_rule_matches_the_client():
    assert words("Texas A&M at Miami (FL) 2016: Team Game Statistics") == \
        ["2016", "and", "at", "fl", "game", "miami", "statistics", "team", "texas"]
    assert build_index([])["files"] == {}


def test_every_synthetic_record_lands_in_its_hashed_shard_with_links_and_backlinks():
    records, links, _ = synthetic(3_000)
    built = build_index(records, links)
    n = built["record_shards"]
    found = {}
    for name, data in built["files"].items():
        if name.startswith("records/"):
            for rid, entry in data.items():
                assert name == f"records/r{bucket(rid, n):03d}.json"
                found[rid] = entry
    assert set(found) == {r["record_id"] for r in records}
    source, targets = next((k, v) for k, v in links.items() if v)
    assert found[source]["links"][0]["target"] == targets[0]["target"]
    assert any(b["source"] == source for b in found[targets[0]["target"]]["backlinks"]) or found[targets[0]["target"]]["backlink_count"] > 25
