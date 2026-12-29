"""Individual recommendations for every host the Journal's research proposes for the source register.

    python -m cfb_journal.host_review      writes research/journal/research/_host-evaluations.json

Recommendations only: approving a host is the owner's DR-11 decision, and no recommendation grants automated
fetching or reproduction. Each host is judged on what it is (the institution's own record, a reference work, a
news organisation, a commercial archive, a blog or aggregator), what the Journal used it for, and how many
knowledge candidates it alone holds back.
"""
from __future__ import annotations

import json
from pathlib import Path

from .research import DIR

# Per-host judgments. Keys: recommendation, rationale. Hosts not listed fall back on their category below.
SPECIFIC = {
    "newspapers.com": ("decline", "Commercial subscription archive; its terms govern clippings. Find the 1937 byline in a "
                       "public-domain newspaper archive instead, or accept one citation-only link by owner decision."),
    "landgrantholyland.com": ("decline", "Fan blog (SB Nation); replaceable by the Ohio State University Libraries record already cited."),
    "sports.yahoo.com": ("decline", "Aggregator that republishes others' work; cite the originating publisher instead. "
                         "The hedge removal history it reports is also in the Red & Black."),
    "history.com": ("citation_only", "Popular secondary history from a commercial broadcaster; acceptable as corroboration, "
                    "never as the sole source. Lower priority: the NCAA and scholarly sources cover the same facts."),
    "parade.com": ("citation_only", "General-interest magazine; corroborates chart positions only. Prefer the Volopedia record."),
    "si.com": ("citation_only", "On SI pages are team-site columns of mixed provenance; cite for opinion and reported "
               "practice (ticket definitions), not as an archival record."),
    "theclemsoninsider.com": ("citation_only", "Independent team-news site; used only for the cemetery explanation, which "
                              "Clemson's own pages also address."),
    "ncaanewsarchive.s3.amazonaws.com": ("hold", "Official NCAA News archive, but NCAA.com's terms forbid commercial use and "
                                         "whether they extend to this archive is not established. Read the archive's own "
                                         "terms first. Since 2026-12-31 the founding dates (White House meeting, the two "
                                         "December 1905 meetings, the 1906 constitution, the 1905 casualty figures) also "
                                         "cite ncaa.org's history page, an already approved host; only the 1906 rule "
                                         "changes and the 1909 membership figure still rest on the archive alone."),
    "digital.la84.org": ("approve", "LA84 Foundation digital library hosting the Journal of Sport History (NASSH): scholarly, "
                         "peer-reviewed; the strongest secondary source for 1905-1906 and 1913."),
    "scholarship.law.gwu.edu": ("approve", "University scholarly repository (Watterson's history of the 1905 crisis)."),
    "swco-ir.tdl.org": ("approve", "Texas Tech's Southwest Collection institutional repository: archival primary record."),
    "bentley.umich.edu": ("approve", "University of Michigan's Bentley Historical Library: archival primary record."),
    "library.osu.edu": ("approve", "Ohio State University Libraries: archival record of Ohio Stadium."),
    "volopedia.lib.utk.edu": ("approve", "University of Tennessee Libraries' reference work: archival-quality institutional history."),
    "sc.centre.edu": ("approve", "Centre College special collections: archival record."),
    "michiganintheworld.history.lsa.umich.edu": ("approve", "University of Michigan history department project: scholarly."),
    "ajc.com": ("citation_only", "Major newspaper; paywalled pages cannot always be re-read. Cite, but do not rely on it alone."),
    "americanheritage.com": ("citation_only", "History magazine; corroboration only."),
}
CATEGORY = {
    "OFFICIAL": ("approve", "The institution's own published record about itself (university, athletics, alumni or library "
                 "page). Facts about the institution's own history; cite with a link, restate in the Journal's words."),
    "BOOK": ("approve", "State encyclopedia or historical association reference work: edited, sourced, non-commercial."),
    "RESEARCH": ("approve", "Scholarly publication."),
    "NEWS": ("citation_only", "Established news organisation or student newspaper of record: cite for reported facts, "
             "restate in the Journal's words, never reproduce text."),
    "BLOG": ("decline", "Blog; replace with a primary or official source."),
}
USE = {"approve": {"automated_fetch": False, "manual_study": True, "citation": True, "reproduction": False},
       "citation_only": {"automated_fetch": False, "manual_study": True, "citation": True, "reproduction": False},
       "hold": {"automated_fetch": False, "manual_study": False, "citation": False, "reproduction": False},
       "decline": {"automated_fetch": False, "manual_study": False, "citation": False, "reproduction": False}}


def review(directory=DIR, today=None):
    directory = Path(directory)
    hosts = json.loads((directory / "_host-register-proposals.json").read_text())["hosts"]
    cands = json.loads((directory / "_knowledge-candidates.json").read_text())["candidates"]
    ready = [c for c in cands if c["evaluation"]["verdict"] == "ready_on_host_approval"]
    out = []
    for h in hosts:
        restriction = "OFFICIAL" if "OFFICIAL" in h["restriction"] else h["restriction"][0]
        rec, why = SPECIFIC.get(h["host"], CATEGORY[restriction])
        holds = [c["id"] for c in ready if h["host"] in c["evaluation"]["blocking_hosts"]]
        alone = [c["id"] for c in ready if c["evaluation"]["blocking_hosts"] == [h["host"]]]
        priority = "high" if len(holds) >= 4 else "medium" if holds else "low"
        out.append({"host": h["host"], "publishers": h["publishers"], "category": restriction,
                    "recommendation": rec, "recommended_use": USE[rec], "rationale": why,
                    "used_by_claims": len(h["used_by"]), "holds_back_candidates": len(holds),
                    "sole_blocker_for": alone, "priority": priority if rec in {"approve", "citation_only"} else "n/a"})
    out.sort(key=lambda e: (-e["holds_back_candidates"], e["host"]))
    doc = {"schema": "cfb-journal-host-evaluations/1", "generated": today,
           "decision": "owner (DR-11). Recommendations only; nothing here changes data/knowledge/public/discovery-sources.json.",
           "method": "Each host judged individually by what it is and what the Journal used it for; holds_back_candidates "
                     "counts the corroborated knowledge candidates that cannot be filed until this host is approved.",
           "summary": {r: sum(1 for e in out if e["recommendation"] == r) for r in USE},
           "hosts": out}
    (directory / "_host-evaluations.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n")
    return doc["summary"]


if __name__ == "__main__":
    print(json.dumps(review(today="2026-12-31")))
