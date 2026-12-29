"""Article source format.

An article is a Markdown file with a JSON header between lines of three dashes:

    ---
    {"slug": "...", "title": "...", "dek": "...", "voice": "bard", "subjects": ["Texas Tech"],
     "dossiers": ["Texas Tech"], "date": "2026-12-29", "angle": "...",
     "citations": {"result": {"source": "<dossier source id>", "supports": "what this source shows"}},
     "external_sources": {"<id>": {"institution": ..., "title": ..., "date": ..., "url": ..., "locator": ...,
                                    "values": [...], "quote": "<verbatim, when a quotation is used>"}},
     "terms": ["defined terms that may appear in quotation marks"],
     "research_requests": [{"question": "...", "why": "..."}]}
    ---
    Prose with footnote markers like this.[^result]

Footnotes are numbered in order of first appearance when rendered.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

MARK = re.compile(r"\[\^([A-Za-z0-9_-]+)\]")


def load(path):
    text = Path(path).read_text()
    if not text.startswith("---\n"):
        raise ValueError(f"{path}: missing JSON header")
    header, body = text[4:].split("\n---\n", 1)
    meta = json.loads(header)
    meta["body"] = body.strip()
    meta["path"] = str(path)
    return meta


def paragraphs(body):
    return [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip()]


def order(body):
    """Citation keys in order of first appearance."""
    seen = []
    for key in MARK.findall(body):
        if key not in seen:
            seen.append(key)
    return seen
