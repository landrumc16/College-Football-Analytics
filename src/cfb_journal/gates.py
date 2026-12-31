"""Editorial acceptance gates that a machine can check. A failure blocks acceptance; nothing is waived silently.

Checked here: citation integrity (every marker resolves to a dossier or fully described external source, and every
cited Library source is in the Library-built dossier), numbers (every figure in a paragraph is a value of a source
cited in that paragraph), quotations (only verbatim source quotes, titles or declared terms), first-person
experience, banned generic phrases, opening repetition against the catalog, and the voice's measured profile.

Not checked here, and required separately: whether each source supports its claim in meaning, storytelling quality,
originality and voice consistency. Those come from independent review (`docs/journal/EDITORIAL-STANDARDS.md`).
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from . import article, dossier, research, citations

ROOT = Path(__file__).resolve().parents[2]
VOICES = json.loads((ROOT / "operations/journal/voices.json").read_text())
REQUIRED_EXTERNAL = ("institution", "title", "date", "url", "locator")
NUMBER = re.compile(r"(?<![\w.,])(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)(?![\w])")
QUOTE = re.compile(r"[\"“]([^\"”]+)[\"”]")
# Proper names that contain digits are names, not figures.
NAMED = re.compile(r"\b(Big 12|Big Ten|Pac-12|Mountain West|Charlotte 49ers|49ers)\b")
RIGHTS = json.loads((ROOT / "operations/source-rights.json").read_text())
ELIGIBLE = {"unrestricted_fact", "commercially_authorized"}
# Library kinds whose facts are CFBD records; recaps and team statistics are the Institute's own computations from them.
CFBD_KINDS = {"game", "season_tally", "series", "championship", "membership"}
INSTITUTE_PUBLISHER = "College Football Analytics Institute"
CLAIM_STATUS = {"established", "disputed", "interpretation", "folklore", "unresolved"}
# A recalculated expectation must never read as a forecast archived before the season (AGENTS.md evidence rules).
ARCHIVED_FORECAST = re.compile(r"\b(before (the|its|it) (season )?(began|start)|before the first kickoff|in august|every august|"
                               r"the forecast (put|gave|had given|said|predicted)|predicted before)\b", re.I)
FIRST_PERSON = re.compile(r"\b(I|me|my|mine|I've|I'd|I'm|myself)\b")
FIGURATIVE = re.compile(r"\b(like a|like the|as if|as though)\b", re.I)


def _plain(text):
    return article.MARK.sub("", text)


def sentences(text):
    text = re.sub(r"\s+", " ", _plain(text))
    return [s for s in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9“\"])", text) if s.strip()]


def sources_for(meta, cache=None, live=False):
    """The sources an article version may cite: the frozen snapshot of that exact version (citations.py), or, for a
    version not yet frozen (or live=True), its dossiers built from current data."""
    if not live:
        snapshot = citations.frozen(meta)
        if snapshot is not None:
            return snapshot
    cache = {} if cache is None else cache
    pool = {}
    for school in meta.get("dossiers", []):
        if school not in cache:
            cache[school] = dossier.build(school)["sources"]
        pool.update(cache[school])
    for school, opponent in meta.get("series", []):
        src = dossier.series_source(school, opponent)
        pool[src["id"]] = src
    for subject in meta.get("research", []):
        pool.update(research.pool(subject))
    for key, src in (meta.get("external_sources") or {}).items():
        pool[key] = dict(src, id=key, kind="external", record_id=src.get("record_id"))
    return pool


def publisher(src):
    if src["kind"] == "external":
        return src.get("publisher")
    return "CollegeFootballData" if src["kind"] in CFBD_KINDS else INSTITUTE_PUBLISHER


def commercially_eligible(src):
    """The commercial publication gateway's rule applied to a citation: the publisher's class in the source-rights
    registry must permit commercial publication. Unassessed publishers are not eligible."""
    name = publisher(src)
    if name == INSTITUTE_PUBLISHER:
        return True, name
    entry = RIGHTS["publishers"].get(name or "")
    return bool(entry and entry["class"] in ELIGIBLE), name


def _numbers_ok(value, allowed):
    return any(abs(float(value) - float(a)) < 1e-9 for a in allowed if isinstance(a, (int, float)))


def check(meta, catalog_openings=(), cache=None):
    failures, notes = [], {}
    voice = VOICES["voices"].get(meta.get("voice"))
    if not voice:
        return [f"unknown voice {meta.get('voice')!r}"], notes
    pool = sources_for(meta, cache)
    citations = meta.get("citations", {})
    body = meta["body"]
    used = article.order(body)
    for key in used:
        if key not in citations:
            failures.append(f"marker [^{key}] has no citation")
    for key, cite in citations.items():
        if key not in used:
            failures.append(f"citation {key} is never cited in the text")
        src = pool.get(cite.get("source"))
        if not src:
            failures.append(f"citation {key}: source {cite.get('source')!r} is not in the dossier or external sources")
            continue
        if src["kind"] == "research_claim":
            if cite.get("status", src["status"]) != src["status"]:
                failures.append(f"citation {key}: status {cite.get('status')!r} contradicts the research claim's {src['status']!r}")
            for s in src["sources"]:
                if s["register"] == "excluded" or s["rights"] == "blocked":
                    failures.append(f"citation {key}: source {s['id']} is excluded or not eligible for publication")
                elif s["rights"] == "unassessed" or s["register"] != "approved":
                    # Recorded, not failed: publication is not authorized, and these await the owner's review.
                    pending = notes.setdefault("rights_pending", {})
                    pending.setdefault(s["publisher"], set()).add(s["register"])
            if cite.get("supports"):
                continue
            failures.append(f"citation {key}: states no claim it supports")
            continue
        if src["kind"] == "external":
            missing = [f for f in REQUIRED_EXTERNAL if not src.get(f)]
            if missing:
                failures.append(f"citation {key}: external source lacks {', '.join(missing)}")
        elif not src.get("record_id") and not src.get("derived_from"):
            failures.append(f"citation {key}: Library source without a record identifier or derivation")
        if not cite.get("supports"):
            failures.append(f"citation {key}: states no claim it supports")
        if cite.get("status", "established") not in CLAIM_STATUS:
            failures.append(f"citation {key}: status must be one of {sorted(CLAIM_STATUS)}")
        if cite.get("status", "established") != "established" and src["kind"] != "external":
            failures.append(f"citation {key}: Library records are established facts; label only external claims")
        ok, name = commercially_eligible(src)
        if not ok:
            failures.append(f"citation {key}: publisher {name!r} is not commercially eligible in operations/source-rights.json")
    terms = set(meta.get("terms", [])) | {meta["title"]}
    quotes = {s.get("quote") for s in pool.values() if s.get("quote")}
    for n, para in enumerate(article.paragraphs(body), 1):
        keys = set(article.MARK.findall(para))
        allowed = []
        for key in keys:
            src = pool.get(citations.get(key, {}).get("source"), {})
            allowed += src.get("values", [])
        for num in NUMBER.findall(NAMED.sub("", _plain(para))):
            num = num.replace(",", "")
            if not _numbers_ok(num, allowed):
                failures.append(f"paragraph {n}: the number {num} is not a value of a source cited in it")
        for q in QUOTE.findall(para):
            if q not in terms and q not in quotes:
                failures.append(f"paragraph {n}: quotation “{q[:40]}” is not a verbatim source quote, title or term")
        if FIRST_PERSON.search(_plain(para)):
            failures.append(f"paragraph {n}: first-person experience is not permitted")
    recalculated = any((pool.get(c.get("source"), {}).get("facts", {}).get("provenance") or {}).get("preseason")
                       not in (None, "archived") for c in citations.values()
                       if pool.get(c.get("source"), {}).get("kind") == "season_recap")
    if recalculated:
        for text in (meta.get("dek", ""), body):
            hit = ARCHIVED_FORECAST.search(_plain(text))
            if hit:
                failures.append(f"preseason expectations here were recalculated, not archived: {hit.group(0)!r} "
                                "presents them as a forecast made before the season")
    lower = _plain(body).lower()
    for phrase in VOICES["rules"]["banned_phrases"]:
        if re.search(r"\b" + re.escape(phrase) + r"\b", lower):
            failures.append(f"banned generic phrase: {phrase!r}")
    words = re.findall(r"[A-Za-z’']+", _plain(body))
    opening = " ".join(w.lower() for w in words[:5])
    if opening in set(catalog_openings):
        failures.append(f"opening repeats a catalogued article: {opening!r}")
    sents = sentences(body)
    mean = sum(len(s.split()) for s in sents) / max(len(sents), 1)
    lo, hi = voice["sentence_words"]
    figurative = 100 * len(FIGURATIVE.findall(_plain(body))) / max(len(words), 1)
    pending = {p: sorted(r) for p, r in sorted(notes.get("rights_pending", {}).items())}
    notes = {"words": len(words), "sentences": len(sents), "mean_sentence_words": round(mean, 1),
             "voice_range": [lo, hi], "figurative_per_100": round(figurative, 2), "opening": opening,
             "footnotes": len(used), "sources": len({citations[k]["source"] for k in used if k in citations})}
    if pending:
        notes["rights_pending"] = pending
    if not lo - 4 <= mean <= hi + 4:
        failures.append(f"mean sentence length {mean:.1f} is far outside {voice['name']}'s range {lo}-{hi}")
    return failures, notes
