"""One portable HTML document holding every Journal article, for review outside Claude.

    python -m cfb_journal.collection OUT.html APPENDIX.md [APPENDIX.md ...]

The document is self-contained: styles are inline, no scripts, no external assets. Footnotes work because every
article's anchors are prefixed with its own slug. Articles appear in catalog order, first collection then second,
followed by the appendices (editorial evaluations, unresolved factual and source-rights concerns), which are written
in a small Markdown subset: headings, paragraphs, bullet lists and pipe tables.
"""
from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

from . import article, gates, render

ROOT = Path(__file__).resolve().parents[2]
ARTICLES = ROOT / "research/journal/articles"
CATALOG = ROOT / "research/journal/catalog.json"
SECOND = "2026-12-30"          # articles dated from the second development pass

EXTRA_CSS = """
nav.toc{font:15px/1.5 system-ui,sans-serif;background:#f6f7fa;border:1px solid #d9dde6;padding:12px 16px;margin:1.5em 0}
nav.toc ol{margin:.3em 0 .8em 1.2em;padding:0}nav.toc h2{font:700 .95rem system-ui,sans-serif;margin:.6em 0 .2em}
section.piece{border-top:3px double var(--navy);margin-top:3em;padding-top:1em}
.status-line{font:13px/1.4 system-ui,sans-serif;color:#555;margin:.2em 0 1em}
.appendix{font:15px/1.55 system-ui,sans-serif;border-top:3px double var(--navy);margin-top:3em;padding-top:1em}
.appendix table{border-collapse:collapse;width:100%;margin:.6em 0;font-size:14px;display:block;overflow-x:auto}
.appendix th,.appendix td{border:1px solid #d9dde6;padding:4px 6px;text-align:left;vertical-align:top}
.top{font:13px system-ui,sans-serif;display:block;margin-top:1.2em}
"""


def _inline(text):
    text = html.escape(text, quote=False)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    return re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"<em>\1</em>", text)


def markdown(text):
    """Headings, paragraphs, bullet lists and pipe tables: enough for the review appendices."""
    out, lines, i = [], text.strip().splitlines(), 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
        elif line.startswith("#"):
            level = min(len(line) - len(line.lstrip("#")) + 1, 4)
            out.append(f"<h{level}>{_inline(line.lstrip('#').strip())}</h{level}>")
            i += 1
        elif line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-+:?", c) for c in cells):
                    rows.append(cells)
                i += 1
            head, *body = rows
            out.append("<table><thead><tr>" + "".join(f"<th>{_inline(c)}</th>" for c in head) + "</tr></thead><tbody>"
                       + "".join("<tr>" + "".join(f"<td>{_inline(c)}</td>" for c in r) + "</tr>" for r in body)
                       + "</tbody></table>")
        elif re.match(r"\s*[-*] ", line):
            items = []
            while i < len(lines) and (re.match(r"\s*[-*] ", lines[i]) or lines[i].startswith("  ")):
                if re.match(r"\s*[-*] ", lines[i]):
                    items.append(re.sub(r"^\s*[-*] ", "", lines[i]))
                else:
                    items[-1] += " " + lines[i].strip()
                i += 1
            out.append("<ul>" + "".join(f"<li>{_inline(x)}</li>" for x in items) + "</ul>")
        else:
            para = []
            while i < len(lines) and lines[i].strip() and not lines[i].startswith(("#", "|")) \
                    and not re.match(r"\s*[-*] ", lines[i]):
                para.append(lines[i].strip())
                i += 1
            out.append(f"<p>{_inline(' '.join(para))}</p>")
    return "\n".join(out)


def build(appendices):
    catalog = json.loads(CATALOG.read_text())["articles"]
    metas = [article.load(p) for p in sorted(ARTICLES.glob("*.md"))]
    metas.sort(key=lambda m: (m["date"], list(catalog).index(m["slug"]) if m["slug"] in catalog else 999))
    cache, toc, body = {}, {"first": [], "second": []}, []
    for meta in metas:
        failures, _ = gates.check(meta, cache=cache)
        if failures:
            raise SystemExit(f"{meta['slug']} fails the gates: {failures}")
        pool = gates.sources_for(meta, cache)
        versions = catalog.get(meta["slug"], {}).get("versions", [])
        group = "second" if meta["date"] >= SECOND else "first"
        voice = gates.VOICES["voices"][meta["voice"]]["name"]
        toc[group].append(f'<li><a href="#{meta["slug"]}">{render._inline(meta["title"])}</a> '
                          f'<span class="meta">({html.escape(voice)})</span></li>')
        status = (f'{"Second" if group == "second" else "First"} collection · catalog version {len(versions) or 1} · '
                  f'passes the machine gates · not published')
        body.append(f'<section class="piece" id="{meta["slug"]}"><p class="status-line">{status}</p>'
                    + render.article_html(meta, pool, versions if len(versions) > 1 else (), prefix=f"{meta['slug']}-")
                    + '<a class="top" href="#contents">Back to contents</a></section>')
    apps = []
    for n, path in enumerate(appendices, 1):
        text = Path(path).read_text()
        title = next((l.lstrip("#").strip() for l in text.splitlines() if l.startswith("#")), f"Appendix {n}")
        toc.setdefault("appendices", []).append(f'<li><a href="#appendix-{n}">{_inline(title)}</a></li>')
        apps.append(f'<section class="appendix" id="appendix-{n}">{markdown(text)}'
                    '<a class="top" href="#contents">Back to contents</a></section>')
    nav = ('<nav class="toc" id="contents" aria-label="Contents">'
           f'<h2>First collection: the 2026 season, from the Library ({len(toc["first"])})</h2><ol>{"".join(toc["first"])}</ol>'
           f'<h2>Second collection: history, traditions and forgotten events ({len(toc["second"])})</h2>'
           f'<ol>{"".join(toc["second"])}</ol>'
           f'<h2>Editorial evaluations and open concerns</h2><ol>{"".join(toc.get("appendices", []))}</ol></nav>')
    intro = ('<p class="kicker">Owner review copy · not published · not for distribution</p>'
             '<h1>The College Football Journal</h1>'
             f'<p class="dek">All {len(metas)} articles from the first two development passes, with their footnotes, '
             'the independent editorial evaluations and fact-checks, and every unresolved factual or source-rights '
             'concern. Footnote numbers link to their notes, and each note links back.</p>')
    page = render._page("The College Football Journal: owner review copy", intro + nav + "".join(body) + "".join(apps))
    return page.replace("</style>", EXTRA_CSS + "</style>", 1).replace(
        '<header class="mast"><a href="index.html">', '<header class="mast"><a href="#contents">')


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    out, *appendices = argv
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(build(appendices))
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
