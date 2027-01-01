"""Render accepted articles as accessible HTML with numbered, linked footnotes and a full source list.

Each marker becomes a superscript link (role doc-noteref) to its note; each note links back (role doc-backlink) to
every place it is cited, so a reader returns to their reading position. Notes carry the source's institution, title,
date, URL, locator and Library record identifier.
"""
from __future__ import annotations

import html
import re

from . import article
from .gates import VOICES

CSS = """
:root{--navy:#0f2340;--gold:#c9a227;--ink:#1b1b1b;--paper:#fbf8f1;--rule:#d9d2c0}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:18px/1.65 Georgia,'Times New Roman',serif}
header.mast{background:var(--navy);color:#fff;padding:14px 20px;border-bottom:4px solid var(--gold)}
header.mast a{color:#fff;text-decoration:none;font:600 15px/1.2 system-ui,sans-serif;letter-spacing:.08em;text-transform:uppercase}
main{max-width:720px;margin:0 auto;padding:28px 20px 64px}
.kicker{font:600 13px/1.2 system-ui,sans-serif;letter-spacing:.1em;text-transform:uppercase;color:#7a5f0c}
h1{font-size:2.1rem;line-height:1.15;margin:.3em 0 .25em;color:var(--navy)}
.dek{font-size:1.15rem;color:#444;margin:0 0 1em}
.byline{font:14px/1.4 system-ui,sans-serif;color:#555;border-top:1px solid var(--rule);border-bottom:1px solid var(--rule);padding:8px 0;margin-bottom:1.6em}
article p{margin:0 0 1.1em}
sup a{font:600 .7em system-ui,sans-serif;text-decoration:none;color:#7a5f0c;padding:0 .1em}
sup a:focus,sup a:hover{text-decoration:underline}
[id]{scroll-margin-top:72px}
:target{background:#fff3c4;outline:2px solid var(--gold)}
section.notes{border-top:2px solid var(--navy);margin-top:2.5em;font:15px/1.5 system-ui,sans-serif}
section.notes h2{font:700 1rem system-ui,sans-serif;text-transform:uppercase;letter-spacing:.08em;color:var(--navy)}
section.notes li{margin:0 0 .8em}.back{text-decoration:none;margin-left:.3em}
.meta{color:#555}.rid{font-family:ui-monospace,monospace;font-size:.85em;word-break:break-all}
.srcs,.variants{margin:.2em 0 .3em 1.2em;padding:0}.srcs li,.variants li{margin:.1em 0}
.disclosure{font:14px/1.5 system-ui,sans-serif;background:#eef1f6;border-left:4px solid var(--navy);padding:10px 12px;margin-top:2em}
.history{font:14px/1.5 system-ui,sans-serif;color:#555}
.card{display:block;border-top:1px solid var(--rule);padding:16px 0;color:inherit;text-decoration:none}
.card h2{margin:.2em 0;color:var(--navy);font-size:1.35rem}.card p{margin:0;color:#444}
"""


def consulted(source_date, article_date):
    """The date of the version an article cites. A living dataset (a season recap, team statistics) is dated by its last
    rebuild; an article cannot have consulted a rebuild published after it was written, so the date is capped at the
    article's own date. Rebuilding a dataset therefore never changes an article that was accepted earlier."""
    text = str(source_date or "n.d.")
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(article_date or "")):
        return min(text, article_date)
    return text


def _page(title, inner):
    return (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" '
            f'content="width=device-width,initial-scale=1"><title>{html.escape(title)}</title>'
            f'<meta name="robots" content="noindex"><style>{CSS}</style></head><body>'
            f'<header class="mast"><a href="index.html">The College Football Journal</a></header>'
            f'<main>{inner}</main></body></html>')


def _inline(text):
    text = html.escape(text, quote=False)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    return re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"<em>\1</em>", text)


def _derived(ids):
    return ", ".join(ids) if len(ids) <= 3 else f"{len(ids)} Library records: {ids[0]} … {ids[-1]}"


REGISTER_NOTE = {"approved": "", "not_in_register": " (host awaiting the owner's source-register review)",
                 "proposed": " (host awaiting the owner's source-register review)"}


def _source_line(s):
    return (f'{html.escape(s["institution"])}, <cite>{html.escape(s["title"].rstrip("."))}</cite>'
            f'{", " + html.escape(s["author"]) if s.get("author") else ""}, {html.escape(str(s["date"]))}. '
            f'<a href="{html.escape(s["url"])}">{html.escape(s["url"])}</a>, {html.escape(s["locator"])}'
            f'{html.escape(REGISTER_NOTE.get(s.get("register"), ""))}.')


def _research_note(n, cite, src, backs, prefix=""):
    """A footnote for a researched claim: its status, every source that bears on it, and any recorded variants."""
    status = src["status"]
    label = "" if status == "established" else f'<strong class="status">{html.escape(status.capitalize())}:</strong> '
    basis = {"corroborated": "Established by two or more independent publishers.",
             "official_record": "Established from the institution's own record of its history."}.get(src.get("basis"), "")
    many = len(src["sources"]) > 1
    lines = "".join(f"<li>{_source_line(s)}</li>" for s in src["sources"])
    by_id = {s["id"]: i for i, s in enumerate(src["sources"], 1)}
    variants = "".join(f'<li>{html.escape(v["says"])} (source {by_id.get(v["source"], "?")})</li>' for v in src["variants"])
    return (f'<li id="{prefix}note-{n}">{label}{html.escape(cite["supports"])}. '
            + (f'<span class="meta">{html.escape(basis)}</span>' if basis else "")
            + f'<span class="meta"> {"Sources" if many else "Source"}:</span><ol class="srcs">{lines}</ol>'
            + (f'<span class="meta">The accounts differ:</span><ul class="variants">{variants}</ul>' if variants else "")
            + f'<span class="meta">Research record:</span> <span class="rid">{html.escape(src["record_id"])}</span> {backs}</li>')


def article_html(meta, pool, history=(), prefix=""):
    """The article, its notes and history, with every anchor id prefixed so several articles can share one page."""
    numbers = {k: n for n, k in enumerate(article.order(meta["body"]), 1)}
    counts, backrefs = {}, {k: [] for k in numbers}

    def marker(match):
        key = match.group(1)
        counts[key] = counts.get(key, 0) + 1
        ref = f"{prefix}ref-{numbers[key]}-{counts[key]}"
        backrefs[key].append(ref)
        return (f'<sup><a id="{ref}" href="#{prefix}note-{numbers[key]}" role="doc-noteref" '
                f'aria-label="Note {numbers[key]}">{numbers[key]}</a></sup>')

    paras = []
    for para in article.paragraphs(meta["body"]):
        if para.startswith("## "):
            paras.append(f"<h2>{_inline(para[3:])}</h2>")
            continue
        escaped = _inline(para)
        paras.append("<p>" + re.sub(r"\[\^([A-Za-z0-9_-]+)\]", marker, escaped) + "</p>")
    notes = []
    for key, n in numbers.items():
        cite = meta["citations"][key]
        src = pool[cite["source"]]
        backs = " ".join(f'<a class="back" href="#{r}" role="doc-backlink" aria-label="Back to reference {n}'
                         f'{"" if len(backrefs[key]) == 1 else f" ({i})"}">↩{"" if len(backrefs[key]) == 1 else i}</a>'
                         for i, r in enumerate(backrefs[key], 1))
        if src["kind"] == "research_claim":
            notes.append(_research_note(n, cite, src, backs, prefix))
            continue
        rid = f'<br><span class="meta">Knowledge record:</span> <span class="rid">{html.escape(src["record_id"])}</span>' \
            if src.get("record_id") else (f'<br><span class="meta">Derived from:</span> <span class="rid">'
                                          f'{html.escape(_derived(src["derived_from"]))}</span>' if src.get("derived_from") else "")
        status = cite.get("status", "established")
        label = "" if status == "established" else f'<strong class="status">{html.escape(status.capitalize())}:</strong> '
        prov = (src.get("facts") or {}).get("provenance") or {}
        method = (prov.get("method") or {}).get(prov.get("preseason") or "")
        caveat = f'<br><span class="meta">Preseason figures:</span> {html.escape(method)}' if method else ""
        notes.append(
            f'<li id="{prefix}note-{n}">{label}{html.escape(cite["supports"])}. '
            f'<span class="meta">Source:</span> {html.escape(src["institution"])}, <cite>{html.escape(src["title"])}</cite>, '
            f'{html.escape(consulted(src.get("date"), meta.get("date")))}. <a href="{html.escape(src["url"])}">{html.escape(src["url"])}</a>, '
            f'{html.escape(src["locator"])}.{rid}{caveat} {backs}</li>')
    voice = VOICES["voices"][meta["voice"]]
    rule = "disclosure_research" if meta.get("research") else "disclosure"
    disclosure = VOICES["rules"][rule].format(voice=voice["name"])
    hist = "".join(f"<li>Version {h['version']}, {h['date']}: {html.escape(h['note'])}</li>" for h in history)
    inner = (f'<p class="kicker">{html.escape(voice["name"])} · {html.escape(", ".join(meta["subjects"]))}</p>'
             f'<h1>{_inline(meta["title"])}</h1><p class="dek">{_inline(meta.get("dek", ""))}</p>'
             f'<p class="byline">By {html.escape(voice["name"])}, the College Football Journal · {html.escape(meta["date"])}</p>'
             f'<article>{"".join(paras)}</article>'
             f'<p class="disclosure"><strong>How this was written.</strong> {html.escape(disclosure)}</p>'
             f'<section class="notes" aria-labelledby="{prefix}notes-label"><h2 id="{prefix}notes-label">Notes and sources</h2>'
             f'<ol>{"".join(notes)}</ol></section>'
             + (f'<section class="history"><h2>Revision history</h2><ul>{hist}</ul></section>' if hist else ""))
    return inner


def render(meta, pool, history=()):
    return _page(meta["title"], article_html(meta, pool, history))


def index(entries):
    cards = "".join(f'<a class="card" href="{html.escape(e["slug"])}.html"><span class="kicker">'
                    f'{html.escape(e["voice_name"])} · {html.escape(", ".join(e["subjects"]))}</span>'
                    f'<h2>{_inline(e["title"])}</h2><p>{_inline(e["dek"])}</p></a>' for e in entries)
    inner = ('<p class="kicker">Editorial prototype · not published</p><h1>The College Football Journal</h1>'
             '<p class="dek">Proof articles for owner evaluation. Every factual statement is footnoted to the '
             'Institute\'s verified records.</p>' + cards)
    return _page("The College Football Journal (prototype)", inner)
