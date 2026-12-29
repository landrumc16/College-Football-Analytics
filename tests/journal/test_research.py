import copy
import json
import re

import pytest

from cfb_journal import article, collection, gates, render, research

DOC = {
    "subject": "x",
    "sources": {
        "a": {"institution": "U", "title": "T", "date": "n.d.", "url": "https://www.depts.ttu.edu/a", "locator": "p",
              "kind": "official", "restriction": "OFFICIAL", "publisher": "Texas Tech University", "access": "search extract"},
        "b": {"institution": "W", "title": "T2", "date": "n.d.", "url": "https://en.wikipedia.org/wiki/B", "locator": "p",
              "kind": "tertiary", "restriction": "WIKI", "publisher": "Wikipedia", "access": "search extract"},
    },
    "claims": {
        "ok": {"text": "It happened in 1936.", "status": "established", "basis": "corroborated", "sources": ["a", "b"],
               "values": [1936]},
        "dis": {"text": "Accounts differ.", "status": "disputed", "sources": ["a", "b"],
                "variants": [{"source": "a", "says": "one"}, {"source": "b", "says": "two"}], "values": []},
    },
}


def test_every_committed_research_record_validates():
    paths = [p for p in research.DIR.glob("*.json") if not p.name.startswith("_")]
    assert len(paths) >= 10
    for p in paths:
        assert research.validate(research.load(p.stem)) == [], p.stem


@pytest.mark.parametrize("mutate, message", [
    (lambda d: d["claims"]["ok"].update(sources=["a"]), "two or more distinct publishers"),
    (lambda d: d["claims"]["ok"].pop("basis"), "established needs basis"),
    (lambda d: d["claims"]["dis"].update(variants=[{"source": "a", "says": "one"}]), "two or more variants"),
    (lambda d: d["claims"]["ok"].update(text="It happened in 1937."), "numbers ['1937']"),
    (lambda d: d["sources"]["b"].update(url="https://www.espn.com/x"), "excluded source"),
    (lambda d: d["sources"]["a"].pop("publisher"), "missing publisher"),
    (lambda d: d["claims"]["ok"].update(text="He said " + '"' + "word " * 26 + '"', values=[]), "quotation longer"),
])
def test_validation_refuses_weak_or_unsafe_research(mutate, message):
    doc = copy.deepcopy(DOC)
    assert research.validate(doc) == []
    mutate(doc)
    assert any(message in p for p in research.validate(doc)), research.validate(doc)


def test_register_status_and_rights_status():
    assert research.register_status("https://en.wikipedia.org/wiki/X") == "approved"
    assert research.register_status("https://www.espn.com/x") == "excluded"
    assert research.register_status("https://www.ttu.edu/x") == "not_in_register"
    assert research.rights_status("CollegeFootballData") == "eligible"
    assert research.rights_status("NCAA.com") == "blocked"
    assert research.rights_status("Texas Tech University") == "unassessed"


def _meta(slug):
    return article.load(gates.ROOT / f"research/journal/articles/{slug}.md")


def test_research_citations_cannot_contradict_the_claim_status():
    meta = _meta("the-brand-came-second")
    assert gates.check(meta)[0] == []
    bad = copy.deepcopy(meta)
    bad["citations"]["legend"]["status"] = "established"
    assert any("contradicts the research claim's 'folklore'" in f for f in gates.check(bad)[0])


def test_unassessed_publishers_are_recorded_as_pending_not_passed_silently():
    failures, notes = gates.check(_meta("the-rider-before-the-rider"))
    assert failures == [] and "Texas Tech University" in notes["rights_pending"]


def test_research_footnote_lists_every_source_status_and_variant():
    meta = _meta("then-the-chariots")
    page = render.render(meta, gates.sources_for(meta))
    assert "<strong class=\"status\">Disputed:</strong>" in page and "The accounts differ" in page
    assert "journal-research:rose-bowl-1902#crowd" in page and "8,000" in page and "8,500" in page
    assert "source-register review" in page and "from sources the newsroom researched" in page


def test_portable_collection_has_every_article_and_resolving_unique_anchors(tmp_path):
    (tmp_path / "a.md").write_text("# Appendix\n\n| A | B |\n|---|---|\n| 1 | 2 |\n\n- item\n")
    page = collection.build([tmp_path / "a.md"])
    ids = re.findall(r'id="([^"]+)"', page)
    assert len(ids) == len(set(ids))
    assert {h for h in re.findall(r'href="#([^"]+)"', page)} <= set(ids)
    slugs = [p.stem for p in collection.ARTICLES.glob("*.md")]
    assert all(f'id="{s}"' in page for s in slugs) and len(slugs) >= 17
    assert "<script" not in page and "<table>" in page and 'name="robots" content="noindex"' in page


def test_registration_holds_unregistered_hosts_and_answers_pending_requests(tmp_path):
    for p in research.DIR.glob("[!_]*.json"):
        (tmp_path / p.name).write_text(p.read_text())
    counts = research.register(tmp_path, today="2026-12-30")
    cands = json.loads((tmp_path / "_knowledge-candidates.json").read_text())["candidates"]
    assert counts["knowledge-candidates"] == len(cands) > 0
    assert all(c["filing"].startswith(("fileable", "held")) for c in cands)
    responses = json.loads((tmp_path / "_citation-request-responses.json").read_text())["responses"]
    assert {r["request"] for r in responses} == {"event/1906-forward-pass", "event/1906-governing-body"}
    assert all("pending_citation" in r["assessment"] for r in responses)
    hosts = json.loads((tmp_path / "_host-register-proposals.json").read_text())["hosts"]
    assert all(h["status"] == "proposed" and not h["requested_use"]["automated_fetch"] for h in hosts)
