"""Eighth pass: summary-only discovery evidence, the blue-chip cross-check and the committed discovery batches."""
from __future__ import annotations

import json
from pathlib import Path

from cfa_knowledge import discovery, seventh_studies as ss

from .test_seventh_pass import league  # noqa: F401  (shared synthetic league fixture)

ROOT = Path(__file__).resolve().parents[2]


def _batch(confidence=None, review="search summary"):
    e = {"slug": "tempo", "domain": "analytics", "title": "Tempo and play volume", "status": "partially_supported",
         "knowledge": "Faster offenses run more plays per game, which also adds plays for their own defense.", "sources": ["s1"]}
    if confidence:
        e["confidence"] = confidence
    return {"batch": "2026-12-test8", "accessed": "2026-12-09",
            "sources": [{"id": "s1", "title": "Reference", "publisher": "Example", "url": "https://example.org/a",
                         "restriction": "WIKI", "review": review}],
            "entries": [e]}


def test_summary_only_sources_cap_confidence_and_carry_their_review_level():
    assert discovery.check_batch(_batch()) == []
    assert any("at most moderate" in p for p in discovery.check_batch(_batch(confidence="high")))
    assert discovery.check_batch(_batch(confidence="high", review="page read")) == []
    assert any("review must be" in p for p in discovery.check_batch(_batch(review="skimmed")))
    base = {"sources": [], "entries": [], "connections": []}
    merged = discovery.merge(base, [_batch()])
    assert merged["sources"][-1]["review"] == "search summary"


def test_committed_discovery_batches_are_valid_and_honest_about_review():
    batches = sorted((ROOT / "data/knowledge/public/batches").glob("*.json"))
    assert batches, "at least one discovery cycle is committed"
    data = discovery.load_all()
    for path in batches:
        b = json.loads(path.read_text())
        others = [x for x in discovery.load_batches() if x.get("batch") != b["batch"]]
        assert discovery.check_batch(b, discovery.merge(discovery.pk.load(), others)) == [], path.name
        assert all(s.get("review") in discovery.REVIEW_LEVELS for s in b["sources"]), path.name
    assert len(data["entries"]) > 83


def _champ_catalog(winners):
    games = [{"payload": {"season": s, "season_type": "postseason", "completed": True, "home_division": "FBS",
                          "away_division": "FBS", "home_score": 30, "away_score": 20, "start_date": f"{s + 1}-01-10",
                          "home_id": tid, "away_id": "t1", "home": name, "away": "T1"}} for s, (tid, name) in winners.items()]
    return type("C", (), {"current": staticmethod(lambda kinds: games if kinds == ["game"] else [])})()


def test_blue_chip_exceptions_are_checked_against_the_published_ratio(league, monkeypatch):
    # t30 (10% in our record) wins 2023 under Michigan's name, whose published ratio meets the line, and 2025 under
    # Indiana's, whose published ratio does not: only the second is a contradiction.
    winners = {s: ("t0", "T0") for s in range(2017, 2026)}
    winners[2023], winners[2025] = ("t30", "Michigan"), ("t30", "Indiana")
    r = ss.blue_chip_ratio_threshold(_champ_catalog(winners))
    assert [c["champion"] for c in r["contradictions"]] == ["Indiana"]
    assert r["contradictions"][0]["public_ratio"] == 0.08
    assert [w["champion"] for w in r["crosscheck"]["withdrawn"]] == ["Michigan"]
    assert r["crosscheck"]["unverified"] == []
    assert not r["supported"]
    assert any("in-house stars" in d for d in r["data_quality"])
    assert all(p["url"].startswith("https://") for p in ss.PUBLIC_BLUE_CHIP)
