"""The public Journal publishes only what the owner approved: the policy (disclosure) and each exact article version."""
import json

from cfb_journal import site


def _catalog(tmp_path, approve=(), policy=True, version_shift=0, lead=None):
    doc = json.loads(site.CATALOG.read_text())
    for slug in approve:
        latest = doc["articles"][slug]["versions"][-1]["version"]
        doc["articles"][slug]["publication"] = {"approved_by": "owner", "version": latest + version_shift,
                                                **({"lead": True} if slug == lead else {})}
    if policy:
        doc["publication_policy"] = {"approved_by": "owner", "disclosure": "Written with AI assistance (test wording)."}
    path = tmp_path / "catalog.json"
    path.write_text(json.dumps(doc))
    return path


def test_nothing_is_published_without_owner_approval(tmp_path, monkeypatch):
    monkeypatch.setattr(site, "CATALOG", _catalog(tmp_path, policy=False))
    out = site.build(tmp_path / "pub", published=True)
    assert out["articles"] == 0 and not (tmp_path / "pub").exists()
    monkeypatch.setattr(site, "CATALOG", _catalog(tmp_path, policy=True))
    assert site.build(tmp_path / "pub", published=True)["reason"] == "no owner-approved article version"


def test_only_the_approved_version_is_published_indexable_with_the_disclosure(tmp_path, monkeypatch):
    monkeypatch.setattr(site, "CATALOG", _catalog(tmp_path, approve=["how-utah-closed"], version_shift=1))
    assert site.build(tmp_path / "pub", published=True)["articles"] == 0      # approval of another version does not count
    monkeypatch.setattr(site, "CATALOG", _catalog(tmp_path, approve=["how-utah-closed"]))
    out = site.build(tmp_path / "pub", published=True)
    assert out["articles"] == 1 and [p.name for p in (tmp_path / "pub/a").iterdir()] == ["how-utah-closed.html"]
    page = (tmp_path / "pub/a/how-utah-closed.html").read_text()
    assert "noindex" not in page and "Preview" not in page and "not published" not in page
    assert "Written with AI assistance (test wording)." in page and '"creativeWorkStatus": "Published"' in page
    assert page.count("Written with AI assistance (test wording).") == 2                # in the article and the footer
    assert "AI editorial system in the house voice" not in page                          # the draft wording is gone
    assert (tmp_path / "pub/how-utah-closed/index.html").read_text() == page     # the canonical address exists
    assert "how-utah-closed" in (tmp_path / "pub/index.html").read_text()
    assert "the-crisis-counted" not in (tmp_path / "pub/journal.js").read_text()   # unapproved stories are not indexed
    preview = site.build(tmp_path / "prev")                                      # the preview is unchanged
    assert preview["articles"] == 22 and "noindex" in (tmp_path / "prev/index.html").read_text()


def test_the_published_front_page_leads_with_the_chosen_story_and_shows_each_story_once(tmp_path, monkeypatch):
    issue = ["the-games-realignment-moved", "one-chance-in-ten-thousand", "how-utah-closed"]
    monkeypatch.setattr(site, "CATALOG", _catalog(tmp_path, approve=issue, lead="the-games-realignment-moved"))
    assert site.build(tmp_path / "pub", published=True)["articles"] == 3
    front = (tmp_path / "pub/index.html").read_text()
    hero = front.split('<section class="hero"')[1].split("</section>")[0]
    assert hero.index("the-games-realignment-moved") < min(hero.index(s) for s in issue[1:])    # the owner's lead
    for slug in issue:
        assert front.count(f'href="a/{slug}.html"') == 1, slug                  # no story twice on the page
    assert "Latest stories" not in front                                         # nothing left beyond the featured three
    assert "<title>The College Football Journal</title>" in front                # no "(preview)" in the title
    assert "The Bard" not in front and "The Folklorist" in front                 # only writers with a published story
    assert "Written with AI assistance" not in front                             # "This article ..." only on articles
    assert "Written with AI assistance" not in (tmp_path / "pub/topics.html").read_text()
