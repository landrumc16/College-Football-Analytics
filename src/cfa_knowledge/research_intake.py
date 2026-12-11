"""Research contributor intake: independently written football knowledge from authorized contributors.

ChatGPT, ChatGPT Work, Grok, a person, or any other authorized research contributor delivers one JSON contribution
(schema cfa-research-contribution/1, template in docs/knowledge/contribution-template.json). A contribution is a
learning cycle (learning_cycle.STAGES) with three additions:

  contributor   who wrote it, what kind of contributor, when, and a statement that the text is independently written
  new_sources   source references the contributor relied on, each with a restriction code from the source list
  evidence      every claim carries an evidence quality (strong, moderate, limited); differences and open questions
                are recorded, never resolved by choosing one account

The Records Room reads nothing on the contributor's behalf: sources are references, checked against the host register
(excluded hosts and hosts whose terms are pending verification cannot be cited) and reproduction is never accepted
(no quotation longer than QUOTE_LIMIT words anywhere in the summary or notes). Accepted contributions land in
data/knowledge/contributions/ and are filed by the importer exactly like learning cycles (study run, claims, research
queue). There is no second repository: the same expertise library, source list, validator and filing path are used.

  python -m cfa_knowledge.research_intake validate <file>   problems, or "ok"
  python -m cfa_knowledge.research_intake accept <file>     validate, merge sources and filing, store the contribution
"""
from __future__ import annotations

import argparse
import copy
import json
import re
import sys
from pathlib import Path

from . import expertise, learning_cycle, public_discovery

ROOT = Path(__file__).resolve().parents[2]
CONTRIBUTIONS = ROOT / "data/knowledge/contributions"
SCHEMA = "cfa-research-contribution/1"
CONTRIBUTOR_KINDS = {"ai_assistant", "person", "organization"}
EVIDENCE_QUALITY = {"strong", "moderate", "limited"}
RESTRICTIONS = {"OFFICIAL", "RESEARCH", "WIKI", "NEWS", "BLOG", "BOOK"}
QUOTE_LIMIT = 25
ID = re.compile(r"^[a-z0-9][a-z0-9-]{2,80}$")


def _quotes(text):
    return [q for q in re.findall(r"[\"“]([^\"”]+)[\"”]", text or "") if len(q.split()) > QUOTE_LIMIT]


def save(data, departments=(), sources=False):
    """Write changed expertise files in their committed format (indent 1, UTF-8, trailing newline)."""
    files = {d: data["departments"][d] for d in departments}
    if sources:
        files["sources"] = data["sources"]
    for name, doc in files.items():
        (expertise.DIR / f"{name}.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n")


def prepare(contribution, data=None):
    """The expertise data as it would be after acceptance (new sources merged, filing applied), without writing it."""
    data = copy.deepcopy(data or expertise.load())
    known = {s["id"] for s in data["sources"]["sources"]}
    data["sources"]["sources"] += [s for s in contribution.get("new_sources", []) if s.get("id") not in known]
    learning_cycle.apply(contribution, data)
    return data


def validate(contribution, data=None, sources_list=None):
    """Problems that keep a contribution out of the Records Room (empty when it can be accepted or is already filed)."""
    problems = []
    if contribution.get("schema") != SCHEMA:
        problems.append(f"schema must be {SCHEMA}")
    who = contribution.get("contributor") or {}
    if not who.get("name") or who.get("kind") not in CONTRIBUTOR_KINDS or not who.get("delivered_at"):
        problems.append("contributor needs a name, a kind (ai_assistant, person or organization) and delivered_at")
    if who.get("independently_written") is not True:
        problems.append("contributor must state the text is independently written (independently_written: true)")
    if (contribution.get("access") or {}).get("method") != "contributor_report":
        problems.append("access.method must be contributor_report")
    if not ID.match(str(contribution.get("cycle", ""))):
        problems.append("cycle must be a lowercase identifier (letters, digits, hyphens)")
    elif contribution["cycle"] in {c.get("cycle") for c in learning_cycle.load_all()}:
        problems.append("cycle identifier is already used by a learning cycle")
    data = data or expertise.load()
    existing = {s["id"]: s for s in data["sources"]["sources"]}
    for s in contribution.get("new_sources", []):
        if not all(s.get(k) for k in ("id", "title", "url", "publisher", "restriction")):
            problems.append(f"{s.get('id', '?')}: a new source needs id, title, url, publisher and restriction")
        elif s["restriction"] not in RESTRICTIONS:
            problems.append(f"{s['id']}: restriction must be one of {sorted(RESTRICTIONS)}")
        elif not str(s["url"]).startswith("https://"):
            problems.append(f"{s['id']}: url must be https")
        elif s["id"] in existing and existing[s["id"]]["url"] != s["url"]:
            problems.append(f"{s['id']}: id already used for a different source")
    for c in (contribution.get("validation") or {}).get("claims", []):
        if c.get("evidence_quality") not in EVIDENCE_QUALITY:
            problems.append(f"{c.get('id', '?')}: evidence_quality must be strong, moderate or limited")
    if "differences" not in (contribution.get("validation") or {}):
        problems.append("validation.differences must be present (an empty list states that none were found)")
    texts = list((contribution.get("summary") or {}).values()) + [" ".join(s.get("notes") or []) for s in contribution.get("study", [])]
    if any(_quotes(t) for t in texts):
        problems.append(f"a quotation longer than {QUOTE_LIMIT} words was found; contributions must be written independently")
    if problems:
        return problems
    after = prepare(contribution, data)
    sources_list = sources_list if sources_list is not None else public_discovery.load(public_discovery.SOURCES)
    return learning_cycle.validate(contribution, after, sources_list, citation_only=True)


def accept(path, data=None, directory=CONTRIBUTIONS, write=True):
    """Validate, then merge new sources and filing into the expertise files and store the contribution. Idempotent."""
    contribution = json.loads(Path(path).read_bytes())
    data = data or expertise.load()
    problems = validate(contribution, data)
    if problems:
        return {"accepted": False, "problems": problems}
    after = prepare(contribution, data)
    changed = learning_cycle.apply(contribution, data) or []
    added = [s["id"] for s in after["sources"]["sources"] if s["id"] not in {x["id"] for x in data["sources"]["sources"]}]
    data["sources"]["sources"] = after["sources"]["sources"]
    target = Path(directory) / f"{contribution['cycle']}.json"
    if write:
        save(data, departments=changed, sources=bool(added))
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(contribution, indent=1, ensure_ascii=False) + "\n")
    return {"accepted": True, "departments": changed, "sources_added": added, "stored": str(target)}


def main(argv=None):
    ap = argparse.ArgumentParser(prog="cfa_knowledge.research_intake")
    ap.add_argument("command", choices=["validate", "accept"])
    ap.add_argument("file")
    a = ap.parse_args(argv)
    if a.command == "validate":
        problems = validate(json.loads(Path(a.file).read_bytes()))
        print("ok" if not problems else "\n".join(problems))
        return 0 if not problems else 1
    result = accept(a.file)
    print(json.dumps(result, indent=1))
    return 0 if result["accepted"] else 1


if __name__ == "__main__":
    sys.exit(main())
