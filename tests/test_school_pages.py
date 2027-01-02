"""School intelligence pages: built only from published data, every recorded forecast shown, nothing invented."""
import json
import re
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from cfb_analytics import school_pages as sp

ROOT = Path(__file__).resolve().parents[1]
NS = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    d = tmp_path_factory.mktemp("site")
    shutil.copy(ROOT / "data/season-2026-report.json", d / "season-report.json")
    for name in ("postseason-2026.json", "v5-program-report-cards.json", "v6-program-context.json", "sitemap.xml"):
        shutil.copy(ROOT / "web/public" / name, d / name)
    result = sp.build(d)
    return d, result


def test_pages_index_and_sitemap(site):
    d, result = site
    report = json.loads((d / "season-report.json").read_text())
    assert result["ledger"] and result["pages"] == len(result["schools"]) == len(report["rankings"])   # every FBS program
    assert result["schools"][:len(sp.SCHOOLS)] == sp.SCHOOLS                                         # featured first
    index = (d / "schools.html").read_text()
    for team in result["schools"]:
        page = d / "schools" / f"{sp.slug(team)}.html"
        assert page.exists() and f'href="schools/{sp.slug(team)}.html"' in index
    locs = [e.text for e in ET.parse(d / "sitemap.xml").getroot().findall("s:url/s:loc", NS)]
    assert len(locs) == len(set(locs))
    assert all(loc.startswith(sp.BASE + "/") for loc in locs)
    schools = [loc for loc in locs if "/schools" in loc]
    assert len(schools) == result["pages"] + 1
    for loc in schools:
        assert (d / loc.removeprefix(sp.BASE + "/")).exists(), loc
    assert sp.build(d)["sitemap_added"] == 0          # rebuilding never duplicates sitemap entries


def test_slugs_are_stable_and_exact_paths():
    assert sp.slug("Texas Tech") == "texas-tech" and sp.slug("Texas A&M") == "texas-am"
    assert sp.slug("Miami (FL)") == "miami" and sp.slug("Miami (OH)") == "miami-oh"


def test_texas_tech_page_content(site):
    d, _ = site
    page = (d / "schools/texas-tech.html").read_text()
    assert '<link rel="canonical" href="https://collegefbanalytics.com/schools/texas-tech.html">' in page
    assert page.count("<h1>") == 1 and "application/ld+json" in page and "<meta name=\"description\"" in page
    report = json.loads((d / "season-report.json").read_text())
    rank = next(r for r in report["rankings"] if r["team"] == "Texas Tech")
    assert f"No. {rank['rank']} of {len(report['rankings'])}" in page
    assert "There is no separate strength-of-schedule term" in page            # the ranking explained, no new attribution
    assert "verified 2016\u20132025" in page and ">2025</th>" in page and "shortened season" in page
    # No outlook or accountability file in this site: the sections say so instead of inventing content.
    assert "The team analysis is not available in this build." in page
    assert "Across all" not in page
    assert "eliminated" not in page.lower()


def test_every_ledger_forecast_for_the_team_is_shown_and_scored(site):
    """No selective reporting: each completed game with a pregame ledger forecast is scored on the page, hit or miss."""
    d, _ = site
    inp = sp.load_inputs(d)
    for team in ("Texas Tech", "Alabama", "Ohio State"):
        rows = [r for r in inp["ledger"]["rows"] if team in (r["home"], r["away"])]
        page = (d / f"schools/{sp.slug(team)}.html").read_text()
        shown = page.count('class="tag ok"') + page.count('class="tag miss"')
        assert shown == len(rows), team
        hits = sum((r["p"] >= 0.5) == r["won"] if r["home"] == team else (r["p"] < 0.5) == (not r["won"]) for r in rows)
        if rows:
            assert f"picked the winner in <strong>{hits} of {len(rows)}</strong>" in page, team
        assert page.count('class="tag ok"') == hits


def test_a_verified_result_is_not_marked_like_a_forecast_hit(site):
    """The result-verification badge and the forecast hit/miss tags are distinct, so neither reads as the other."""
    d, _ = site
    for page in (d / "schools").glob("*.html"):
        text = page.read_text()
        assert '<span class="tag ok">verified' not in text


def test_provisional_finals_are_labelled(site):
    d, _ = site
    post = json.loads((d / "postseason-2026.json").read_text())
    for g in post["games"]:
        if (g.get("result") or {}).get("status") != "provisional":
            continue
        for team in (g["home"], g["away"]):
            path = d / f"schools/{sp.slug(team)}.html"
            if path.exists():
                text = path.read_text()
                assert "provisional</span>" in text and "await independent verification" in text, team


def test_missing_report_writes_nothing(tmp_path):
    with pytest.raises(SystemExit):
        sp.build(tmp_path)
    assert not (tmp_path / "schools").exists()


def test_text_is_escaped():
    assert sp.esc('<script>"x"</script>') == "&lt;script&gt;&quot;x&quot;&lt;/script&gt;"
    html = sp._shell("t", "d", "https://collegefbanalytics.com/x", "", 1, {"name": "</script><b>"})
    assert "</script><b>" not in html
    assert not re.search(r"https?://(?!collegefbanalytics\.com|schema\.org|collegefootballdata\.com)[^\"' <]+", html)


def test_app_links_open_this_school_and_carry_only_our_label(site):
    d, _ = site
    page = (d / "schools/texas-tech.html").read_text()
    assert 'href="../?from=school_page&amp;school=Texas%20Tech#/profile"' in page
    assert 'href="../?from=school_page&amp;school=Texas%20Tech#/compare"' in page
    assert '<a href="oregon-state.html">Oregon State</a>' in page                      # opponents link to their pages


def test_share_cards_are_referenced_only_when_rendered(tmp_path):
    for name in ("postseason-2026.json", "v5-program-report-cards.json", "v6-program-context.json", "sitemap.xml"):
        shutil.copy(ROOT / "web/public" / name, tmp_path / name)
    shutil.copy(ROOT / "data/season-2026-report.json", tmp_path / "season-report.json")
    (tmp_path / "cards").mkdir()
    (tmp_path / "cards" / "texas-tech.jpg").write_bytes(b"\xff\xd8")
    result = sp.build(tmp_path, schools=["Texas Tech", "Alabama"])
    assert result["share_cards"] == 1
    ttu = (tmp_path / "schools/texas-tech.html").read_text()
    assert '<meta property="og:image" content="https://collegefbanalytics.com/cards/texas-tech.jpg">' in ttu
    assert 'name="twitter:card" content="summary_large_image"' in ttu and 'id="share"' in ttu
    bama = (tmp_path / "schools/alabama.html").read_text()
    assert "og:image" not in bama and 'id="share"' not in bama


def test_independently_verified_finals_are_labelled_as_such(tmp_path):
    for name in ("v5-program-report-cards.json", "v6-program-context.json", "sitemap.xml"):
        shutil.copy(ROOT / "web/public" / name, tmp_path / name)
    shutil.copy(ROOT / "data/season-2026-report.json", tmp_path / "season-report.json")
    import scenario   # a provisional official-source final, as on December 31 (tests/scenario.py)
    post = scenario.load("web/public/postseason-2026.json")
    game = next(g for g in post["games"] if (g.get("result") or {}).get("status") == "provisional")
    game["result"].update(status="confirmed", verified_by="two_official_sources", statistics_pending=True,
                          score_confirmation={"tier": "two_official_sources", "publishers": ["a.edu", "b.com"],
                                              "confirmed_at": "2026-12-30T00:00:00+00:00"})
    (tmp_path / "postseason-2026.json").write_text(json.dumps(post))
    team = next(t for t in (game["home"], game["away"]) if t in sp.all_schools(sp.load_inputs(tmp_path)))
    sp.build(tmp_path, schools=[team])
    page = (tmp_path / f"schools/{sp.slug(team)}.html").read_text()
    assert "verified by two official sources" in page


def test_slugs_are_plain_ascii_and_stable():
    assert sp.slug("San José State") == "san-jose-state"
    assert sp.slug("Hawaiʻi") == "hawaii" and sp.slug("Hawai'i") == "hawaii"
    assert [sp.slug(t) for t in ("Texas Tech", "Texas A&M", "Miami", "Miami (OH)", "Miami (FL)")] == [
        "texas-tech", "texas-am", "miami", "miami-oh", "miami"]
    report = json.loads((ROOT / "data/season-2026-report.json").read_text())
    slugs = [sp.slug(r["team"]) for r in report["rankings"]]
    assert all(re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", s) for s in slugs) and len(set(slugs)) == len(slugs)
