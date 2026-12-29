"""python -m cfb_journal check|build  - validate every article, update the catalog, render the prototype."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

from . import article, gates, render

ROOT = Path(__file__).resolve().parents[2]
ARTICLES = ROOT / "research/journal/articles"
CATALOG = ROOT / "research/journal/catalog.json"
PROTOTYPE = ROOT / "research/journal/prototype"


def content_digest(meta):
    """A version is the article's text and its citations; editorial metadata (reviews, notes) does not make one."""
    content = {"title": meta["title"], "dek": meta.get("dek", ""), "body": meta["body"], "citations": meta["citations"]}
    return hashlib.sha256(json.dumps(content, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def run(build=False, today=None):
    catalog = json.loads(CATALOG.read_text()) if CATALOG.exists() else {"articles": {}}
    cache, report, entries = {}, {}, []
    paths = sorted(ARTICLES.glob("*.md"))
    metas = [article.load(p) for p in paths]
    for meta in metas:
        others = [m for m in metas if m is not meta]
        openings = [gates.check(m, cache=cache)[1].get("opening") for m in others]
        failures, notes = gates.check(meta, openings, cache)
        report[meta["slug"]] = {"failures": failures, "measures": notes}
        digest = content_digest(meta)
        entry = catalog["articles"].setdefault(meta["slug"], {"versions": []})
        entry.update({"title": meta["title"], "voice": meta["voice"], "subjects": meta["subjects"],
                      "angle": meta.get("angle"), "opening": notes.get("opening"),
                      "status": "accepted_by_gates" if not failures else "blocked",
                      "research_requests": meta.get("research_requests", []),
                      "independent_reviews": meta.get("reviews", [])})
        if not entry["versions"] or entry["versions"][-1]["sha256"] != digest:
            entry["versions"].append({"version": len(entry["versions"]) + 1, "date": today or meta["date"],
                                      "sha256": digest, "digest": "content", "note": meta.get("revision_note", "First version."),
                                      "citations": {k: v["source"] for k, v in meta["citations"].items()}})
        if build and not failures:
            pool = gates.sources_for(meta, cache)
            PROTOTYPE.mkdir(parents=True, exist_ok=True)
            history = entry["versions"] if len(entry["versions"]) > 1 else ()
            (PROTOTYPE / f"{meta['slug']}.html").write_text(render.render(meta, pool, history))
            entries.append({"slug": meta["slug"], "title": meta["title"], "dek": meta.get("dek", ""),
                            "subjects": meta["subjects"], "voice_name": gates.VOICES["voices"][meta["voice"]]["name"]})
    if build:
        (PROTOTYPE / "index.html").write_text(render.index(entries))
        CATALOG.write_text(json.dumps(catalog, indent=1, ensure_ascii=False) + "\n")
    return report


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    report = run(build=bool(argv) and argv[0] == "build")
    print(json.dumps(report, indent=1))
    return 1 if any(r["failures"] for r in report.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
