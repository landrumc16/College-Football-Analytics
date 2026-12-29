"""Journal media pass: preview site, narration text, historical classification and host evaluations."""
import json
import re
from pathlib import Path

from cfb_journal import host_review, narration, research, site


def test_preview_site_builds_with_metadata_and_resolving_links(tmp_path):
    out = tmp_path / "preview"
    result = site.build(out)
    assert result["articles"] >= 22
    pages = list(out.rglob("*.html"))
    assert len(pages) == result["articles"] + 5
    for page in pages:
        text = page.read_text()
        assert '<meta name="robots" content="noindex,nofollow">' in text
        ids = re.findall(r'\sid="([^"]+)"', text)
        assert len(ids) == len(set(ids)), page
        for href in re.findall(r'href="([^"#:]+\.html)', text):
            assert (page.parent / href).resolve().exists(), (page, href)
        for frag in re.findall(r'href="#([^"]+)"', text):
            assert frag in ids, (page, frag)
    art = (out / "a" / "the-brand-came-second.html").read_text()
    assert 'rel="canonical" href="https://collegefbanalytics.com/journal/the-brand-came-second/"' in art
    ld = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', art).group(1))
    assert ld["@type"] == "Article" and ld["creativeWorkStatus"] == "Draft"
    assert 'class="listen"' in art and "min read" in art
    js = (out / "journal.js").read_text()
    assert "/*LEXICON*/" not in js and "Bee-voh" in js and "/*INDEX*/" not in js


def test_format_and_topics():
    assert site.format_name(250) == "Quick Read" and site.format_name(500) == "Daily Feature"
    assert site.format_name(1000) == "Extended Feature" and site.format_name(2000) == "Special Investigation"
    assert ("Stadiums", "stadiums") in site.topics_for({"angle": "traditions; stadiums"})
    assert site.topics_for({"angle": ""}) == [("Seasons and analysis", "analysis")]


def test_spoken_text_applies_lexicon_and_drops_markers():
    said = narration.spoken("Texas A&M lost 35-13 to Bevo's school.[^x] The NCAA said No. 4 gained a 59-yard pass for $3,000.")
    assert "Texas A and M" in said and "35 to 13" in said and "Bee-voh" in said and "[^" not in said
    assert "N C double A" in said and "number 4" in said and "59 yard" in said and "3,000 dollars" in said


def test_candidate_evaluation_verdicts():
    reg = {"hosts": [{"host": "en.wikipedia.org", "status": "approved", "paths": ["/wiki/"]}]}
    wiki = {"publisher": "Wikipedia", "restriction": "WIKI", "kind": "reference", "url": "https://en.wikipedia.org/wiki/X"}
    uni = {"publisher": "U", "restriction": "OFFICIAL", "kind": "official", "url": "https://u.edu/x"}
    news = {"publisher": "N", "restriction": "NEWS", "kind": "news", "url": "https://n.com/x"}
    lib = {"topic": "mascots", "type": "contested_origin", "schools": ["Texas"], "period": "1916"}
    e = research.evaluate({"basis": "corroborated"}, [wiki, uni], lib, reg)
    assert e["verdict"] == "needs_independent_source" and e["blocking_hosts"] == ["u.edu"]
    assert e["classification"] == "HI/historical_sources_and_disputes" and e["facets"]["topic"] == "Mascots and live animals"
    assert research.evaluate({"basis": "corroborated"}, [uni, news], lib, reg)["verdict"] == "ready_on_host_approval"
    assert research.evaluate({"basis": "official_record"}, [uni], None, reg)["verdict"] == "ready_on_host_approval"


def test_host_review_counts_what_each_host_holds_back(tmp_path):
    (tmp_path / "_host-register-proposals.json").write_text(json.dumps({"hosts": [
        {"host": "u.edu", "publishers": ["U"], "restriction": ["OFFICIAL"], "used_by": ["a/b"]},
        {"host": "newspapers.com", "publishers": ["Newspapers.com"], "restriction": ["NEWS"], "used_by": ["a/c"]}]}))
    (tmp_path / "_knowledge-candidates.json").write_text(json.dumps({"candidates": [
        {"id": "a/b", "evaluation": {"verdict": "ready_on_host_approval", "blocking_hosts": ["u.edu"]}}]}))
    summary = host_review.review(tmp_path, today="2026-12-31")
    doc = json.loads((tmp_path / "_host-evaluations.json").read_text())
    by = {h["host"]: h for h in doc["hosts"]}
    assert summary["approve"] == 1 and summary["decline"] == 1
    assert by["u.edu"]["sole_blocker_for"] == ["a/b"] and by["u.edu"]["recommended_use"]["automated_fetch"] is False
    assert by["newspapers.com"]["recommended_use"]["citation"] is False


def test_every_research_record_is_valid_and_classified():
    for path in sorted(Path(research.DIR).glob("*.json")):
        if path.name.startswith("_"):
            continue
        doc = research.load(path.stem)
        assert research.validate(doc) == [], path.stem
        assert doc["library"]["type"] in research.LIBRARY_TYPES and doc["library"]["topic"] in research.HISTORY_TOPICS
