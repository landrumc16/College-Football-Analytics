"""DR-11 approved public discovery: dormant by default, refuses everything outside the approved list, keeps no page text."""
import copy
import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from cfa_knowledge import public_discovery as pd

ROOT = Path(__file__).resolve().parents[2]
PAGE = ("<html><head><title>Air raid offense - Wikipedia</title>"
        "<meta name='description' content='The Air Raid is a pass-first offensive system.'>"
        "<meta property='article:modified_time' content='2026-11-01'></head><body><h1>Air raid offense</h1>"
        "<h2>History</h2><p>" + "Secret body text. " * 60 + "</p></body></html>")


def approved_sources():
    sources = pd.load(pd.SOURCES)
    wiki = next(h for h in sources["hosts"] if h["host"] == "en.wikipedia.org")
    wiki.update(status="approved", terms_reviewed="2026-12-10", approved_by="test owner")
    return sources


def request(*pages, approved=True):
    return {"approved": approved, "approved_by": "test owner" if approved else None,
            "approved_at": "2026-12-10" if approved else None, "max_pages": 10, "run": "test-run", "pages": list(pages)}


def page(url="https://en.wikipedia.org/wiki/Air_raid_offense", gap="corroborate/offense/air-raid"):
    return {"url": url, "gap": gap, "purpose": "test"}


def test_committed_state_is_dormant():
    status = pd.status(env={})
    assert status["dormant"] and not status["enabled_variable"] and not status["request_approved"]
    assert status["hosts"]["approved"] == 0 and status["source_list_problems"] == []
    workflow = (ROOT / ".github/workflows/knowledge-public-discovery.yml").read_text()
    assert "\n  schedule:" not in workflow and "workflow_dispatch" not in workflow
    assert "if: vars.PUBLIC_DISCOVERY_ENABLED == 'true'" in workflow and "secrets." not in workflow
    for wf in (ROOT / ".github/workflows").glob("*.yml"):
        assert "PUBLIC_DISCOVERY_ENABLED: 'true'" not in wf.read_text() and "PUBLIC_DISCOVERY_ENABLED: true" not in wf.read_text()


def test_unapproved_request_fetches_nothing():
    allowed, refused = pd.plan(request(page(), approved=False), approved_sources())
    assert allowed == [] and refused[0]["reason"] == "request is not approved by the owner"


@pytest.mark.parametrize("url,reason", [
    ("http://en.wikipedia.org/wiki/X", "https only"),
    ("https://en.wikipedia.org/w/index.php?search=x", "no query strings"),
    ("https://www.gutenberg.org/ebooks/1", "owner decision"),
    ("https://example.com/wiki/X", "not in the source list"),
    ("https://www.ncaa.org/sports/rules", "proposed, not approved"),
    ("https://www.espn.com/college-football/story/x", "excluded, not approved"),
    ("https://en.wikipedia.org/w/api.php", "outside the host's permitted prefixes"),
    ("https://en.wikipedia.org/wiki/players/", "person-level page"),
])
def test_refusals(url, reason):
    allowed, refused = pd.plan(request(page(url)), approved_sources())
    assert allowed == [] and reason in refused[0]["reason"]


def test_caps_and_gap_required():
    pages = [page(f"https://en.wikipedia.org/wiki/P{i}") for i in range(30)] + [page(gap="")]
    allowed, refused = pd.plan(request(*pages), approved_sources())
    assert len(allowed) == pd.MAX_PER_HOST
    assert any("limit" in r["reason"] for r in refused) and any("gap" in r["reason"] for r in refused)


def test_run_keeps_metadata_not_text_and_records_failures():
    concepts = pd.load(ROOT / "data/knowledge/football-concepts.json")
    orgs = pd.load(ROOT / "data/knowledge/organizations.json")["organizations"]
    items = [{"id": "corroborate/offense/air-raid", "question": "Find a reference for the Air Raid."},
             {"id": "corroborate/x", "question": "Other gap."}]

    def fetch(url):
        if url.endswith("Blocked"):
            raise PermissionError("robots.txt disallows " + url)
        if url.endswith("Down"):
            raise TimeoutError("timed out")
        return PAGE

    req = request(page(), page("https://en.wikipedia.org/wiki/Blocked", "corroborate/x"),
                  page("https://en.wikipedia.org/wiki/Down", "corroborate/x"), page("https://www.ncaa.org/sports/x"))
    out = pd.run(req, approved_sources(), fetch, concepts, orgs, items, now=datetime(2026, 12, 10, tzinfo=timezone.utc))
    assert out["fetched"] == 1 and len(out["failures"]) == 2 and len(out["refused"]) == 1
    assert "robots.txt" in out["failures"][0]["reason"]
    ref = out["references"][0]
    assert ref["title"] == "Air raid offense - Wikipedia" and ref["problems"] == [] and ref["gap_known"]
    assert ref["headings"] == ["Air raid offense", "History"] and len(ref["sha256"]) == 64
    assert "Secret body text" not in json.dumps(out)
    kinds = sorted(o["kind"] for o in out["opportunities"])
    assert kinds == ["gap still open", "review page"]


def test_validation_flags_error_pages():
    ref = pd.reference({**page(), "host": "en.wikipedia.org", "publisher": "Wikipedia", "restriction": "WIKI"},
                       "<title>Access denied</title>", "2026-12-10")
    assert {"page is nearly empty (possibly a block or error page)", "looks like an error, login or paywall page"} <= set(pd.validate(ref))


def test_source_list_rules():
    bad = copy.deepcopy(pd.load(pd.SOURCES))
    bad["hosts"][0].update(status="approved")
    bad["hosts"].append({"host": "www.gutenberg.org", "status": "proposed", "restriction": "WIKI", "paths": ["/"]})
    problems = pd.check_sources(bad)
    assert any("approval needs terms_reviewed" in p for p in problems) and any("owner decision" in p for p in problems)


def test_cli_refuses_without_variable(monkeypatch, capsys):
    monkeypatch.delenv(pd.ENABLE_VARIABLE, raising=False)
    assert pd.main(["run"]) == 1
    assert "dormant" in capsys.readouterr().out
