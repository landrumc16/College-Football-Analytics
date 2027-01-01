"""The Journal preview: a mobile-first, static Journal site built from the accepted articles.

    python -m cfb_journal.site OUT_DIR [--base URL]

Pages: a front page (featured story, the reader's school, latest stories, topics, voices), one page per article
(reading time, narration controls, footnotes, related stories, revision history, sharing, search-engine metadata),
schools, topics, voices and search. Everything is static HTML with one stylesheet and one script, so the preview
opens from a folder, a zip or any static host.

The preview is not a publication. Every page carries robots noindex; the canonical URLs name the permanent
addresses the Journal would use at launch (BASE/<slug>/), so links can be fixed now and never change. Reader
measurement is defined (journal.js `measure`) but sends nothing: events are counted in the tab only, until the owner
approves publication and the events are added to the consented analytics in web/src/analytics.ts.
"""
from __future__ import annotations

import argparse
import html
import json
import math
import re
import shutil
from pathlib import Path

from . import article, citations, gates, render
from .__main__ import ARTICLES, CATALOG

ROOT = Path(__file__).resolve().parents[2]
ASSETS = Path(__file__).with_name("site_assets")
LEXICON = ROOT / "operations/journal/pronunciation.json"
BASE = "https://collegefbanalytics.com/journal/"
# Publication mode (python -m cfb_journal.site OUT --published). Off for the preview; set only by build().
MODE = {"published": False, "disclosure": None}
WORDS_PER_MINUTE = 230
FEATURED = ["the-rider-before-the-rider", "what-the-needle-recorded", "a-doorstop-from-california"]
TOPICS = [  # (name, slug, keywords matched against the article's angle)
    ("Mascots and names", "mascots", ("mascot", "nickname")),
    ("Traditions", "traditions", ("tradition", "music", "fan culture")),
    ("Stadiums", "stadiums", ("stadium",)),
    ("Historic games", "historic-games", ("historic game",)),
    ("Rivalries", "rivalries", ("rivalr", "realignment")),
    ("Forgotten programs", "forgotten-programs", ("forgotten",)),
    ("How the game changed", "evolution", ("evolution",)),
    ("Regional history", "regional", ("regional",)),
    ("Seasons and analysis", "analysis", ("forecast", "same-subject", "schematic", "preseason", "season against")),
]
# Speaking characteristics for browser narration. Rates and pitches only: the reader's device supplies the voice,
# and no setting imitates a real person.
PERSONA_SPEECH = {
    "chronicler": {"rate": 0.95, "pitch": 0.95},
    "bard": {"rate": 0.88, "pitch": 0.9},
    "old_sportswriter": {"rate": 1.08, "pitch": 1.05},
    "folklorist": {"rate": 1.0, "pitch": 1.05},
    "strategist": {"rate": 1.02, "pitch": 1.0},
    "investigator": {"rate": 1.0, "pitch": 0.98},
}


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def words(meta):
    return len(re.findall(r"[A-Za-z0-9’']+", article.MARK.sub("", meta["body"])))


def reading_minutes(meta):
    return max(1, math.ceil(words(meta) / WORDS_PER_MINUTE))


def format_name(n):
    if n <= 300:
        return "Quick Read"
    if n <= 750:
        return "Daily Feature"
    if n <= 1300:
        return "Extended Feature"
    return "Special Investigation"


def topics_for(meta):
    angle = (meta.get("angle") or "").lower()
    found = [(name, slug) for name, slug, keys in TOPICS if any(k in angle for k in keys)]
    return found or [("Seasons and analysis", "analysis")]


def plain(text):
    text = article.MARK.sub("", text)
    return re.sub(r"\*\*?([^*]+)\*\*?", r"\1", text)


def approval(entry, meta):
    """Whether the owner approved publication of this exact article version (the catalog entry's "publication")."""
    pub = (entry or {}).get("publication") or {}
    versions = (entry or {}).get("versions") or []
    return (pub.get("approved_by") == "owner" and bool(versions) and pub.get("version") == versions[-1]["version"]
            and versions[-1]["sha256"] == citations.digest(meta))


def publication_policy(doc):
    """The owner-approved publication policy (the catalog's "publication_policy"): the disclosure on every page."""
    policy = doc.get("publication_policy") or {}
    return policy if policy.get("approved_by") == "owner" and policy.get("disclosure") else None


def collect(published=False):
    catalog = json.loads(CATALOG.read_text())["articles"]
    cache, items = {}, []
    for path in sorted(ARTICLES.glob("*.md")):
        meta = article.load(path)
        failures, _ = gates.check(meta, cache=cache)
        if failures:
            continue                                   # only articles that pass every gate are previewed
        if published and not approval(catalog.get(meta["slug"]), meta):
            continue                                   # publication needs the owner's approval of this exact version
        n = words(meta)
        versions = catalog.get(meta["slug"], {}).get("versions", [])
        items.append({"meta": meta, "pool": gates.sources_for(meta, cache), "words": n,
                      "minutes": reading_minutes(meta), "format": format_name(n), "topics": topics_for(meta),
                      "history": versions if len(versions) > 1 else (),
                      "kind": "History" if meta.get("research") else "Season analysis",
                      "lead": bool(((catalog.get(meta["slug"]) or {}).get("publication") or {}).get("lead"))})
    items.sort(key=lambda i: (i["meta"]["date"], i["meta"]["slug"]), reverse=True)
    return items


def related(item, items, k=3):
    def score(other):
        m, o = item["meta"], other["meta"]
        return (3 * len(set(m["subjects"]) & set(o["subjects"])) + 2 * len({t[1] for t in item["topics"]} & {t[1] for t in other["topics"]})
                + (1 if m["voice"] == o["voice"] else 0))
    ranked = sorted((o for o in items if o is not item), key=lambda o: (-score(o), o["meta"]["slug"]))
    return [o for o in ranked if score(o) > 0][:k]


def _voice(meta):
    return gates.VOICES["voices"][meta["voice"]]


def _head(title, description, depth, canonical=None, extra=""):
    up = "../" * depth
    tags = [f'<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
            f"<title>{html.escape(title)}</title>",
            f'<meta name="description" content="{html.escape(description)}">',
            *([] if MODE["published"] else ['<meta name="robots" content="noindex,nofollow">']),
            '<meta name="theme-color" content="#0f2340">',
            f'<link rel="stylesheet" href="{up}journal.css">']
    if canonical:
        tags.append(f'<link rel="canonical" href="{html.escape(canonical)}">')
    return "".join(tags) + extra


CURRENT = ' aria-current="page"'


def _ld_json(ld):
    return json.dumps(ld, ensure_ascii=False).replace("</", "<\\/")


def _shell(title, description, body, depth=0, canonical=None, extra="", page="home"):
    # Published: the owner-approved disclosure ("This article ...") is the footer of each article page only.
    disclosure = MODE["disclosure"] if page == "article" else None
    up = "../" * depth
    nav = "".join(f'<a href="{up}{href}"{CURRENT if key == page else ""}>{label}</a>'
                  for key, href, label in [("home", "index.html", "Journal"), ("schools", "schools.html", "Schools"),
                                           ("topics", "topics.html", "Topics"), ("voices", "voices.html", "Voices"),
                                           ("search", "search.html", "Search")])
    return (f'<!DOCTYPE html><html lang="en"><head>{_head(title, description, depth, canonical, extra)}</head>'
            f'<body data-page="{page}" data-root="{up}"><a class="skip" href="#main">Skip to content</a>'
            f'<header class="mast"><div class="mast-in"><a class="brand" href="{up}index.html">'
            f'<span>The College Football</span> Journal</a>'
            + ('' if MODE["published"] else '<span class="preview-flag">Preview · not published</span>')
            + f'</div><nav aria-label="Journal">{nav}</nav></header><main id="main">{body}</main>'
            + ((f'<footer class="foot"><p>{html.escape(disclosure)}</p></footer>' if disclosure else '') if MODE["published"] else
               '<footer class="foot"><p>The College Football Journal is written by an AI editorial system from researched, '
               'footnoted and independently checked sources. Preview for owner review; not published.</p></footer>')
            + f'<script src="{up}journal.js" defer></script></body></html>')


def card(item, depth=0, lead=False):
    m, up = item["meta"], "../" * depth
    v = _voice(m)
    topic = item["topics"][0][0]
    cls = "card lead" if lead else "card"
    return (f'<a class="{cls}" href="{up}a/{m["slug"]}.html" data-schools="{html.escape("|".join(m["subjects"]))}">'
            f'<span class="kicker">{html.escape(topic)} · {html.escape(", ".join(m["subjects"]))}</span>'
            f'<h3>{render._inline(m["title"])}</h3><p class="dek">{render._inline(m.get("dek", ""))}</p>'
            f'<span class="meta">{html.escape(v["name"])} · {item["minutes"]} min read · {item["format"]}</span></a>')


def article_page(item, items, base):
    m = item["meta"]
    v = _voice(m)
    canonical = f"{base}{m['slug']}/"
    description = plain(m.get("dek", ""))[:300]
    ld = {"@context": "https://schema.org", "@type": "Article", "headline": plain(m["title"]), "description": description,
          "datePublished": m["date"], "dateModified": (item["history"][-1]["date"] if item["history"] else m["date"]),
          "author": {"@type": "Organization", "name": f"The College Football Journal ({v['name']})"},
          "publisher": {"@type": "Organization", "name": "College Football Analytics"},
          "mainEntityOfPage": canonical, "wordCount": item["words"], "about": m["subjects"],
          "isAccessibleForFree": True, "creativeWorkStatus": "Published" if MODE["published"] else "Draft"}
    extra = (f'<meta property="og:type" content="article"><meta property="og:title" content="{html.escape(plain(m["title"]))}">'
             f'<meta property="og:description" content="{html.escape(description)}"><meta property="og:url" content="{canonical}">'
             f'<meta property="og:site_name" content="The College Football Journal"><meta name="twitter:card" content="summary">'
             f'<script type="application/ld+json">{_ld_json(ld)}</script>')
    speech = PERSONA_SPEECH[m["voice"]]
    toolbar = (f'<div class="readbar"><span>{item["minutes"]} min read · {item["format"]} · {item["words"]} words</span>'
               f'<button type="button" class="share" data-url="{canonical}" data-title="{html.escape(plain(m["title"]))}">Share</button></div>'
               f'<section class="listen" aria-label="Listen to this article" hidden data-voice="{m["voice"]}" '
               f'data-rate="{speech["rate"]}" data-pitch="{speech["pitch"]}">'
               f'<div class="listen-row"><button type="button" class="play" aria-pressed="false">Listen</button>'
               f'<button type="button" class="restart">Restart</button>'
               f'<label>Speed <select class="speed">'
               + "".join(f'<option value="{s}"{" selected" if s == 1 else ""}>{s}×</option>' for s in (0.75, 0.9, 1, 1.15, 1.3, 1.5))
               + '</select></label><label class="voice-pick">Voice <select class="voice"></select></label></div>'
               '<p class="listen-status" role="status" aria-live="polite"></p>'
               '<p class="listen-note">Read aloud by your device\'s own speech voice. Footnotes are not read.</p></section>')
    inner = render.article_html(m, item["pool"], item["history"])
    if MODE["published"]:                              # the owner-approved disclosure replaces the draft wording
        inner = re.sub(r'(<p class="disclosure"><strong>How this was written\.</strong> ).*?(</p>)',
                       lambda x: x.group(1) + html.escape(MODE["disclosure"]) + x.group(2), inner, count=1)
    inner = inner.replace('<article>', toolbar + '<article class="story">', 1)
    rel = related(item, items)
    rel_html = ("<section class=\"related\"><h2>Related stories</h2>" + "".join(card(r, 1) for r in rel) + "</section>") if rel else ""
    topics = " ".join(f'<a class="chip" href="../topics.html#{s}">{html.escape(n)}</a>' for n, s in item["topics"])
    schools = " ".join(f'<a class="chip" href="../schools.html#{slugify(s)}">{html.escape(s)}</a>' for s in m["subjects"])
    body = (f'<div class="article-wrap" data-slug="{m["slug"]}">{inner}<div class="end-marker" aria-hidden="true"></div>'
            f'<p class="chips">{schools} {topics} <a class="chip" href="../voices.html#{m["voice"]}">{html.escape(v["name"])}</a></p>'
            + ('' if MODE["published"] else f'<p class="permalink">Permanent address at launch: <code>{canonical}</code></p>')
            + f'{rel_html}</div>')
    return _shell(f'{plain(m["title"])} · The College Football Journal', description, body, 1, canonical, extra, "article")


def front(items):
    by_slug = {i["meta"]["slug"]: i for i in items}
    featured = [by_slug[s] for s in FEATURED if s in by_slug] or items[:3]   # published issue: newest stories lead
    if MODE["published"]:                                  # the owner may mark one approved article as the issue's lead
        featured = ([i for i in items if i["lead"]][:1] + [f for f in featured if not f["lead"]])[:3]
    lead, rest = featured[0], featured[1:]
    shown = {f["meta"]["slug"] for f in featured} if MODE["published"] else set()
    latest = [i for i in items if i["meta"]["slug"] not in shown]      # published: no story twice on one page
    schools = sorted({s for i in items for s in i["meta"]["subjects"]})
    topic_counts = [(n, s, sum(1 for i in items if s in {t[1] for t in i["topics"]})) for n, s, _ in TOPICS]
    voices = gates.VOICES["voices"]
    if MODE["published"]:                                  # only writers with a published article
        voices = {k: v for k, v in voices.items() if any(i["meta"]["voice"] == k for i in items)}
    body = ('<section class="hero" aria-label="Featured">' + card(lead, lead=True) +
            '<div class="hero-side">' + "".join(card(f) for f in rest) + '</div></section>'
            '<section class="mine" aria-labelledby="mine-h"><div class="mine-head"><h2 id="mine-h">Your school</h2>'
            '<label>Favorite school <select id="favorite"><option value="">Choose a school</option>'
            + "".join(f'<option>{html.escape(s)}</option>' for s in schools) +
            '</select></label></div><div id="mine-list" class="grid"></div>'
            '<p id="mine-empty" class="muted" hidden>No stories about this school yet. The newsroom adds schools as research is completed.</p></section>'
            + ('<section aria-labelledby="latest-h"><h2 id="latest-h">Latest stories</h2><div class="grid">'
               + "".join(card(i) for i in latest) + '</div></section>' if latest else '') +
            '<section aria-labelledby="topics-h"><h2 id="topics-h">Topics</h2><p class="chips">'
            + "".join(f'<a class="chip" href="topics.html#{s}">{html.escape(n)} <span>{c}</span></a>' for n, s, c in topic_counts if c) +
            '</p></section><section aria-labelledby="voices-h"><h2 id="voices-h">The writers</h2><div class="voices">'
            + "".join(f'<a class="voice-card" href="voices.html#{k}"><strong>{html.escape(v["name"])}</strong>'
                      f'<span>{html.escape(v["beat"])}</span></a>' for k, v in voices.items()) + '</div></section>')
    return _shell("The College Football Journal" + ("" if MODE["published"] else " (preview)"),
                  "Original college football history and analysis: researched, footnoted and checked.", body)


def grouped(items, title, page, groups, intro):
    sections = "".join(f'<section id="{gid}" class="group"><h2>{html.escape(name)}</h2>{lead}<div class="grid">'
                       + "".join(card(i) for i in members) + "</div></section>"
                       for gid, name, lead, members in groups if members)
    toc = '<p class="chips">' + "".join(f'<a class="chip" href="#{gid}">{html.escape(name)} <span>{len(members)}</span></a>'
                                        for gid, name, _, members in groups if members) + "</p>"
    return _shell(f"{title} · The College Football Journal", intro, f"<h1>{html.escape(title)}</h1><p class=\"dek\">{intro}</p>{toc}{sections}", page=page)


def search_index(items):
    return [{"slug": i["meta"]["slug"], "title": plain(i["meta"]["title"]), "dek": plain(i["meta"].get("dek", "")),
             "schools": i["meta"]["subjects"], "topics": [t[0] for t in i["topics"]], "voice": _voice(i["meta"])["name"],
             "minutes": i["minutes"], "format": i["format"], "text": plain(i["meta"]["body"])} for i in items]


def build(out, base=BASE, published=False):
    """The preview, or (published=True) the public Journal: owner-approved article versions only, under the
    owner-approved disclosure, indexable. With nothing approved, publication writes nothing."""
    out, policy = Path(out), None
    if published:
        policy = publication_policy(json.loads(CATALOG.read_text()))
        items = collect(published=True) if policy else []
        if not items:
            return {"articles": 0, "out": None, "published": True,
                    "reason": "no owner-approved publication policy" if not policy else "no owner-approved article version"}
    else:
        items = collect()
    if out.exists():
        shutil.rmtree(out)
    (out / "a").mkdir(parents=True)
    MODE.update(published=published, disclosure=policy["disclosure"] if policy else None)
    try:
        return _write(out, base, items)
    finally:
        MODE.update(published=False, disclosure=None)


def _write(out, base, items):
    for item in items:
        page = article_page(item, items, base)
        (out / "a" / f"{item['meta']['slug']}.html").write_text(page)
        if MODE["published"]:                          # the canonical address BASE/<slug>/ exists (same depth, same links)
            (out / item["meta"]["slug"]).mkdir()
            (out / item["meta"]["slug"] / "index.html").write_text(page)
    (out / "index.html").write_text(front(items))
    schools = sorted({s for i in items for s in i["meta"]["subjects"]})
    (out / "schools.html").write_text(grouped(items, "Schools", "schools", [
        (slugify(s), s, "", [i for i in items if s in i["meta"]["subjects"]]) for s in schools],
        "Every story, by the schools it is about."))
    (out / "topics.html").write_text(grouped(items, "Topics", "topics", [
        (slug, name, "", [i for i in items if slug in {t[1] for t in i["topics"]}]) for name, slug, _ in TOPICS],
        "Mascots, traditions, stadiums, historic games, rivalries and how the game changed."))
    voices = gates.VOICES["voices"]
    (out / "voices.html").write_text(grouped(items, "The writers", "voices", [
        (k, v["name"], f'<p class="profile"><strong>{html.escape(v["beat"])}</strong> {html.escape(v["tone"])}</p>',
         [i for i in items if i["meta"]["voice"] == k]) for k, v in voices.items()],
        "Six editorial voices, each with its own beat, rhythm and habits. All six are written by the Journal's AI "
        "editorial system; none imitates a real writer."))
    (out / "search.html").write_text(_shell(
        "Search · The College Football Journal", "Search every Journal story.",
        '<h1>Search</h1><label class="search-label" for="q">Search stories, schools, writers and topics</label>'
        '<input id="q" type="search" autocomplete="off" placeholder="Try Bevo, stadium, 1905, Texas Tech">'
        '<p id="search-count" class="muted" role="status" aria-live="polite"></p><div id="results" class="grid"></div>', page="search"))
    lexicon = json.loads(LEXICON.read_text())
    script = (ASSETS / "journal.js").read_text().replace("/*LEXICON*/null", json.dumps(
        {"replacements": lexicon["replacements"],
         "patterns": [{"pattern": p["pattern"], "say": re.sub(r"\\(\d)", r"$\1", p["say"])} for p in lexicon["patterns"]]}))
    script = script.replace("/*INDEX*/null", json.dumps(search_index(items), ensure_ascii=False))
    (out / "journal.js").write_text(script)
    shutil.copy(ASSETS / "journal.css", out / "journal.css")
    return {"articles": len(items), "out": str(out), "published": MODE["published"]}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("out")
    ap.add_argument("--base", default=BASE)
    ap.add_argument("--published", action="store_true",
                    help="the public Journal: owner-approved article versions only (writes nothing until then)")
    args = ap.parse_args(argv)
    print(json.dumps(build(args.out, args.base, args.published)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
