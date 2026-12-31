"""Permanent citations: an article version keeps the sources it was written from (owner directive, 2026-12-31)."""
import json
from pathlib import Path

import pytest

from cfb_journal import article, citations, gates

ROOT = Path(__file__).resolve().parents[2]
ARTICLES = sorted((ROOT / "research/journal/articles").glob("*.md"))


def test_every_current_article_version_is_frozen_with_all_its_cited_sources():
    catalog = json.loads((ROOT / "research/journal/catalog.json").read_text())["articles"]
    for path in ARTICLES:
        meta = article.load(path)
        snapshot = citations.frozen(meta)
        assert snapshot is not None, meta["slug"]
        assert {c["source"] for c in meta["citations"].values()} <= set(snapshot)
        doc = json.loads(citations.path(meta["slug"]).read_text())
        assert doc["versions"][str(catalog[meta["slug"]]["versions"][-1]["version"])]["sha256"] == citations.digest(meta)


def test_a_data_refresh_does_not_change_a_frozen_version(monkeypatch):
    meta = article.load(next(p for p in ARTICLES if p.stem == "thirty-three-twice"))
    before = gates.sources_for(meta)
    monkeypatch.setattr(gates.dossier, "build", lambda school: {"sources": {}})   # every live record changes or vanishes
    assert gates.sources_for(meta) == before
    assert gates.check(meta)[0] == []
    assert any(s.get("record_id", "").endswith("@2") for s in before.values() if s.get("record_id"))


def test_a_new_version_reads_live_data_and_snapshots_are_never_rewritten(tmp_path):
    meta = {"slug": "x", "title": "T", "body": "B", "citations": {"a": {"source": "s1"}}}
    pool = {"s1": {"id": "s1", "record_id": "urn:r@1"}, "s2": {"id": "s2"}, "q": {"id": "q", "quote": "words"}}
    assert citations.freeze(meta, pool, 1, "2026-12-31", directory=tmp_path)
    assert set(citations.frozen(meta, tmp_path)) == {"s1", "q"}
    assert not citations.freeze(meta, {"s1": {"id": "s1", "record_id": "urn:r@2"}}, 1, "2027-01-01", directory=tmp_path)
    assert citations.frozen(meta, tmp_path)["s1"]["record_id"] == "urn:r@1"
    meta2 = dict(meta, body="B2")
    assert citations.frozen(meta2, tmp_path) is None                    # a new version is researched against live data
    with pytest.raises(ValueError):
        citations.freeze(dict(meta2, citations={"a": {"source": "gone"}}), pool, 2, "2027-01-01", directory=tmp_path)


def test_a_library_result_is_credited_to_the_source_that_stated_it():
    from cfb_journal import dossier
    game = {"id": "urn:cfa:game:x", "home": "Miami (FL)", "away": "Texas Tech", "home_score": 35, "away_score": 33,
            "start_date": "2026-12-20T00:30:00Z", "display_label": "CFP First Round",
            "result_source": "https://big12sports.com/calendar.ashx/calendar.ics?sport_id=2"}
    official = dossier.library_game_source(game, "Texas Tech")
    assert official["institution"].startswith("Official athletics calendar (big12sports.com)")
    assert "CollegeFootballData" not in official["institution"] and official["result_source"] == game["result_source"]
    cfbd = dossier.library_game_source({**game, "result_source": "https://api.collegefootballdata.com/games"}, "Texas Tech")
    assert cfbd["institution"] == dossier.CFBD
    assert dossier.library_game_source({**game, "result_source": None}, "Texas Tech")["institution"] == dossier.CFBD
