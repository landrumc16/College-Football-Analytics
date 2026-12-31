"""The Journal's newsroom: Library dossiers, machine gates, accessible rendering and the committed prototype."""
import copy
import hashlib
import json
import re
from pathlib import Path

import pytest

from cfa_knowledge.identity import cfa_id
from cfb_journal import __main__ as journal, article, dossier, gates, render

ROOT = Path(__file__).resolve().parents[2]
ARTICLES = sorted((ROOT / "research/journal/articles").glob("*.md"))


@pytest.fixture(scope="module")
def ttu():
    return dossier.build("Texas Tech")["sources"]


def test_dossier_sources_carry_library_identity(ttu):
    game = ttu["game-401869533-Texas Tech"]
    assert game["record_id"] == cfa_id("game", "cfbd-game/401869533")
    assert game["values"][:2] == [33, 34] and game["facts"]["result"] == "L"
    cfp = next(s for k, s in ttu.items() if k.startswith("library-"))
    assert cfp["record_id"].startswith("urn:cfa:game:") and "@" in cfp["record_id"]
    assert cfp["facts"]["points_for"] == 33 and cfp["facts"]["points_against"] == 35
    tally = ttu["season-2025-Texas Tech"]
    assert tally["facts"]["regular"] == [12, 1] and tally["record_id"] is None and len(tally["derived_from"]) == 14
    for src in ttu.values():
        assert src["url"].startswith("https://") and src["locator"] and src["institution"]
        assert src.get("record_id") or src.get("derived_from")


def test_series_source_records_absent_seasons_as_absent():
    texas = dossier.series_source("Texas", "Texas A&M")
    assert texas["facts"]["seasons_met"] == [2024, 2025, 2026]
    assert texas["facts"]["seasons_without"] == list(range(2016, 2024))
    oklahoma = dossier.series_source("Oklahoma", "Oklahoma State")
    assert oklahoma["facts"]["seasons_without"] == [2024, 2025, 2026]


@pytest.mark.parametrize("path", ARTICLES, ids=lambda p: p.stem)
def test_every_proof_article_passes_the_gates(path):
    failures, notes = gates.check(article.load(path))
    assert failures == [], failures
    assert notes["footnotes"] >= 1 and notes["words"] > 150


def _sample():
    meta = article.load(next(p for p in ARTICLES if p.stem == "thirty-three-twice"))
    return copy.deepcopy(meta)


@pytest.mark.parametrize("change, expected", [
    (lambda m: m.update(body=m["body"].replace("Utah 34, Texas Tech 33.", "Utah 34, Texas Tech 31.")), "the number 31"),
    (lambda m: m.update(body=m["body"] + "\n\nI was there when it ended.[^utah]"), "first-person"),
    (lambda m: m.update(body=m["body"] + "\n\nA coach said “we left it all out there.”[^utah]"), "quotation"),
    (lambda m: m.update(body=m["body"] + "\n\nIt was a statement win.[^utah]"), "banned generic phrase"),
    (lambda m: m.update(body=m["body"] + "\n\nMore.[^nowhere]"), "has no citation"),
    (lambda m: m["citations"].update(ghost={"source": "game-0-Nowhere", "supports": "x"}), "not in the dossier"),
    (lambda m: m["citations"]["utah"].update(supports=""), "states no claim"),
    (lambda m: m.update(external_sources={"x": {"institution": "A", "title": "B"}},
                        citations={**m["citations"], "ext": {"source": "x", "supports": "y"}},
                        body=m["body"] + "\n\nAn external claim.[^ext]"), "external source lacks"),
])
def test_gates_block_unsupported_writing(change, expected):
    meta = _sample()
    change(meta)
    failures, _ = gates.check(meta)
    assert any(expected in f for f in failures), failures


def test_numbers_must_come_from_a_source_cited_in_the_same_paragraph():
    meta = _sample()
    # 23-0 is a true score, but only the Oregon source carries it; moving the marker away must fail.
    meta["body"] = meta["body"].replace("New Year's Day, 23-0.[^s25][^oregon]", "New Year's Day, 23-0.[^s25]")
    meta["body"] += "\n\nThat was all.[^oregon]"
    failures, _ = gates.check(meta)
    assert any("the number 23" in f for f in failures)


def test_opening_repetition_and_voice_measures_are_enforced():
    meta = _sample()
    failures, notes = gates.check(meta, catalog_openings=["in september thirty three was"])
    assert any("opening repeats" in f for f in failures)
    meta["voice"] = "chronicler"   # the Bard's short sentences are far outside the Chronicler's range
    assert any("mean sentence length" in f for f in gates.check(meta)[0])


def test_render_is_accessible_and_discloses_authorship():
    meta = _sample()
    page = render.render(meta, gates.sources_for(meta), history=[{"version": 1, "date": "d", "note": "First."}])
    assert '<meta name="robots" content="noindex' in page
    notes = re.findall(r'<li id="note-(\d+)">', page)
    assert notes == [str(n) for n in range(1, len(notes) + 1)]
    for ref in re.findall(r'<a id="(ref-\d+-\d+)" href="#note-(\d+)" role="doc-noteref"', page):
        assert f'href="#{ref[0]}" role="doc-backlink"' in page
    assert "AI editorial system" in page and "Knowledge record:" in page and "Revision history" in page
    assert "[^" not in page


def test_committed_prototype_and_catalog_match_the_articles():
    catalog = json.loads((ROOT / "research/journal/catalog.json").read_text())
    report = journal.run(build=False)
    assert set(catalog["articles"]) == set(report) == {p.stem for p in ARTICLES}
    cache = {}
    for path in ARTICLES:
        meta = article.load(path)
        entry = catalog["articles"][meta["slug"]]
        assert entry["status"] == "accepted_by_gates"

        assert entry["versions"][-1]["sha256"] == journal.content_digest(meta)
        assert entry["independent_reviews"] and all((ROOT / r["record"]).exists() for r in entry["independent_reviews"])
        history = entry["versions"] if len(entry["versions"]) > 1 else ()
        expected = render.render(meta, gates.sources_for(meta, cache), history)
        assert (ROOT / f"research/journal/prototype/{meta['slug']}.html").read_text() == expected


def _external(meta, publisher, status="established"):
    meta["external_sources"] = {"x": {"institution": "Example University Archives", "title": "Football records",
                                      "date": "1950", "url": "https://example.edu/records", "locator": "p. 4",
                                      "publisher": publisher}}
    meta["citations"]["ext"] = {"source": "x", "supports": "An archival claim", "status": status}
    meta["body"] += "\n\nAn archival claim.[^ext]"
    return meta


def test_commercial_gateway_and_claim_labels():
    assert gates.check(_external(_sample(), "College Football Playoff"))[0] == []
    assert any("not commercially eligible" in f for f in gates.check(_external(_sample(), "NCAA.com"))[0])
    assert any("not commercially eligible" in f for f in gates.check(_external(_sample(), "Unassessed Blog"))[0])
    folklore = _external(_sample(), "College Football Playoff", status="folklore")
    assert gates.check(folklore)[0] == []
    assert "Folklore:" in render.render(folklore, gates.sources_for(folklore))
    assert any("one of" in f for f in gates.check(_external(_sample(), "College Football Playoff", "rumour"))[0])
    meta = _sample()
    meta["citations"]["utah"]["status"] = "disputed"
    assert any("label only external" in f for f in gates.check(meta)[0])


def test_a_dataset_rebuilt_after_an_article_keeps_the_articles_citation():
    """Production, 2026-12-31: a season-recap rebuild dated the citations of six accepted articles with the rebuild's
    date, so the refresh's publication check failed. An article cites the version it could have consulted."""
    assert render.consulted("2026-12-31", "2026-12-29") == "2026-12-29"
    assert render.consulted("2026-12-06", "2026-12-29") == "2026-12-06"
    assert render.consulted("2026", "2026-12-29") == "2026" and render.consulted(None, "2026-12-29") == "n.d."
