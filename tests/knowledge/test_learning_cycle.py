"""DR-11 learning cycle: gap -> discovery -> study -> validation -> summary -> filing -> connection -> further learning."""
import copy

from cfa_knowledge import expertise, learning_cycle as lc, public_discovery as pd


def cycle():
    cycles = lc.load_all()
    assert [c["cycle"] for c in cycles] == ["2026-12-10-two-high-coverage"]
    return copy.deepcopy(cycles[0])


def test_committed_cycle_is_complete_and_filed():
    c = cycle()
    assert lc.validate(c) == []
    assert all(c[s] for s in lc.STAGES)
    # Honest about how sources were read; never presented as full-page study.
    assert c["access"]["method"] == "search_extract" and "not read" in c["access"]["statement"]
    # Applying again changes nothing: the summaries and sources are already in the library.
    assert lc.apply(c, expertise.load()) == []
    statuses = {x["status"] for x in c["validation"]["claims"]}
    assert statuses == {"corroborated", "single_source"} and c["validation"]["differences"]
    # No program gains a scheme claim from statistics or from this cycle.
    assert "No program is linked" in c["connections"]["note"]


def test_corroboration_needs_two_distinct_sources():
    c = cycle()
    claim = next(x for x in c["validation"]["claims"] if x["status"] == "corroborated")
    claim["sources"] = claim["sources"][:1]
    assert any("corroborated needs two or more sources" in p for p in lc.validate(c))


def test_sources_must_come_from_hosts_approved_for_study():
    c = cycle()
    data = expertise.load()
    data["sources"]["sources"].append({"id": "x-fsh", "url": "https://www.footballstudyhall.com/2016/5/12/x",
                                       "publisher": "Football Study Hall", "title": "x", "restriction": "BLOG"})
    c["discovery"]["selected"].append("x-fsh")
    c["study"].append({"source": "x-fsh", "notes": ["n"]})
    assert any("x-fsh: host is not approved for manual study" in p for p in lc.validate(c, data))
    sources = pd.load(pd.SOURCES)
    next(h for h in sources["hosts"] if h["host"] == "blogs.usafootball.com")["use"]["manual_study"] = False
    assert any("not approved for manual study" in p for p in lc.validate(cycle(), None, sources))


def test_every_stage_and_filing_is_checked():
    c = cycle()
    c["further_learning"] = []
    assert "missing stage: further_learning" in lc.validate(c)
    c = cycle()
    c["summary"]["def/coverage-tampa-2"] = "A different summary that was never filed."
    assert any("summary has not been filed" in p for p in lc.validate(c))
    c = cycle()
    c["study"] = c["study"][1:]
    assert any("every selected source must be studied" in p for p in lc.validate(c))


def test_apply_files_summary_sources_and_connections():
    data = expertise.load()
    entry = next(e for _, e in expertise.entries(data) if e["id"] == "def/coverage-tampa-2")
    entry["sources"] = ["n10-wiki-tampa2"]
    entry["related"] = ["def/coverage-cover-2-structure"]
    entry["explanation"] = "Original text."
    assert lc.apply(cycle(), data) == ["defense"]
    assert {"n11-wiki-dungy", "n11-wiki-lambert"} <= set(entry["sources"])
    assert "def/front-over-under" in entry["related"] and entry["explanation"].startswith("Original text. Tampa 2 grew")
