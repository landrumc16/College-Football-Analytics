"""Blind error testing of the Independent Library Auditor with cases written by independent contributors (2026-12-11).

Developers write the built-in error suite (library_fixtures), so they know every case in advance. Blind cases are written
by someone else (ChatGPT Work, Grok or a person), as data rather than code, and are scored before the developers see them:

    python -m cfa_knowledge.library_blind seal  <cases.json>     # prints the sha256 commitment to record before the run
    python -m cfa_knowledge.library_blind run   <cases.json> [--to scores.json]

Each case is applied to its own fresh copy of the small correct fixture library, and the auditor runs over it.
  * expect = "detect": a planted error. Detected when the audit raises a new finding naming the planted record.
  * expect = "clean":  a near miss (correct but unusual). A false alert when a new non-info finding names the record.
Scores: detection rate, missed errors, false alerts, and critical detection. Correction effectiveness is measured
separately by the correction lifecycle (library.advance) for each detected case.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import tempfile
from pathlib import Path

from . import library_audit
from .library_fixtures import Fixture, rid

SCHEMA = "cfa-blind-error-cases/1"
ANCHORS = ("evidence", "season_2024", "season_2025", "model")  # fixture records a case may link to


def seal(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def validate(doc):
    problems = []
    if doc.get("schema") != SCHEMA:
        problems.append(f"schema must be {SCHEMA}")
    if not (doc.get("contributor") or {}).get("name") or (doc.get("contributor") or {}).get("independently_written") is not True:
        problems.append("contributor.name and contributor.independently_written: true are required")
    std = library_audit.load_standards()
    seen = set()
    for c in doc.get("cases", []):
        where = f"case {c.get('id')}"
        if c.get("id") in seen:
            problems.append(f"{where}: duplicate id")
        seen.add(c.get("id"))
        if c.get("expect") not in ("detect", "clean"):
            problems.append(f"{where}: expect must be detect or clean")
        if c.get("kind") not in std["types"]:
            problems.append(f"{where}: unknown record type {c.get('kind')}")
        if not isinstance(c.get("payload"), dict) or not c.get("title") or not c.get("key"):
            problems.append(f"{where}: key, title and payload are required")
        for link in c.get("links", []):
            if not (isinstance(link, list) and len(link) == 2 and (link[1] in ANCHORS or str(link[1]).startswith("case:"))):
                problems.append(f"{where}: links are [predicate, anchor] with anchor in {list(ANCHORS)} or case:<kind>:<key>")
    if not doc.get("cases"):
        problems.append("no cases")
    return problems


def _target(fx, name):
    if name.startswith("case:"):
        _, kind, key = name.split(":", 2)
        return rid(kind, key)
    return {"evidence": fx.ev, "season_2024": fx.s24, "season_2025": fx.s25, "model": fx.model}[name]


def _apply(fx, c):
    return fx.put(c["key"], c["kind"], c["title"], c["payload"], links=[(p, _target(fx, t)) for p, t in c.get("links", [])],
                  source="fixture-internal" if c.get("source") == "internal" else "fixture-official",
                  epistemic=c.get("epistemic", "fact"), verification=c.get("verification", "verified"),
                  scope=c.get("scope", "facts"))


def run(doc, work=None):
    problems = validate(doc)
    if problems:
        raise ValueError("; ".join(problems[:10]))
    work = Path(work or tempfile.mkdtemp(prefix="library-blind-"))
    work.mkdir(parents=True, exist_ok=True)
    rows = []
    for c in doc["cases"]:
        fx = Fixture(Path(tempfile.mkdtemp(dir=work))).build()
        s = library_audit.seal(fx.dir)
        before = {(f["check"], f["summary"]) for f in library_audit.Audit(fx.dir, history_seal=s).run()["findings"]}
        try:
            record = _apply(fx, c)
        except (ValueError, KeyError) as exc:   # refused at filing: the kernel itself caught it
            rows.append({"id": c["id"], "expect": c["expect"], "critical": bool(c.get("critical")),
                         "detected": c["expect"] == "detect", "detected_by": ["filing_refused"],
                         "false_alert": c["expect"] == "clean", "note": f"{type(exc).__name__}: {exc}"[:200]})
            continue
        after = library_audit.Audit(fx.dir, history_seal=library_audit.seal(fx.dir)).run()["findings"]
        new = [f for f in after if (f["check"], f["summary"]) not in before and record in f["records"]]
        alerts = [f for f in new if f["severity"] != "info"]
        rows.append({"id": c["id"], "expect": c["expect"], "critical": bool(c.get("critical")),
                     "detected": bool(alerts) if c["expect"] == "detect" else None,
                     "detected_by": sorted({f["check"] for f in alerts}),
                     "false_alert": bool(alerts) if c["expect"] == "clean" else None})
    planted = [r for r in rows if r["expect"] == "detect"]
    clean = [r for r in rows if r["expect"] == "clean"]
    crit = [r for r in planted if r["critical"]]
    return {"schema": "cfa-blind-error-scores/1", "contributor": doc["contributor"], "cases": rows,
            "measures": {"planted": len(planted), "detected": sum(r["detected"] for r in planted),
                         "detection_rate": round(sum(r["detected"] for r in planted) / len(planted), 3) if planted else None,
                         "missed": [r["id"] for r in planted if not r["detected"]],
                         "critical": len(crit), "critical_detected": sum(r["detected"] for r in crit),
                         "near_misses": len(clean), "false_alerts": [r["id"] for r in clean if r["false_alert"]]},
            "note": "Scores measure the auditor against cases its developers did not write. A missed case becomes a "
                    "library finding for the Chief Librarian; it is never fixed by editing the case."}


def main(argv=None):
    ap = argparse.ArgumentParser(prog="cfa_knowledge.library_blind")
    ap.add_argument("command", choices=["seal", "validate", "run"])
    ap.add_argument("cases")
    ap.add_argument("--to")
    a = ap.parse_args(argv)
    if a.command == "seal":
        print(seal(a.cases))
        return 0
    doc = json.loads(Path(a.cases).read_text())
    if a.command == "validate":
        problems = validate(doc)
        print("\n".join(problems) or "valid")
        return 1 if problems else 0
    out = run(doc)
    out["sealed_sha256"] = seal(a.cases)
    text = json.dumps(out, indent=1) + "\n"
    if a.to:
        Path(a.to).write_text(text)
    print(json.dumps(out["measures"], indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
