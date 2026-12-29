"""Commercial guard: no restricted material may be monetized (commercial readiness blocker B1).

Scans the published site data for provenance naming a publisher whose terms prohibit commercial use without written
permission (cfb_analytics.commercial_mode.RESTRICTED). Report mode lists findings; --require-clean exits 1 if any is
found without its permission recorded. CI runs it on every change; once
advertising is active (operations/commercial-mode.json) any finding fails, with or without --require-clean.

    python scripts/commercial_guard.py [--require-clean] [DIR ...]   (default: web/public and data)
"""
import argparse
import json
import os
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from cfb_analytics import commercial_mode  # noqa: E402
from cfb_analytics.commercial_mode import RESTRICTED, RESTRICTED_DOMAINS  # noqa: E402
import re  # noqa: E402

PROVENANCE_KEYS = {"publisher", "publishers", "source", "sources", "url", "urls", "link", "links", "href", "confirmed_by",
                   "verified_by", "provenance", "origin", "feed"}
# Citations (a link plus our own words) are not republished material; they are reported separately, never as blockers.
CITATION_KEYS = ("citation", "citations", "references", "record_url", "sources_cited")
HOST = re.compile(r"https?://([^/\s\"'<>?#:]+)", re.I)


def provenance_key(key):
    k = key.lower()
    return k in PROVENANCE_KEYS or k.endswith(("_publisher", "_source", "_sources", "_url", "_urls", "_link"))


def restricted_in(value):
    """The restricted publisher a provenance string names: exactly, within prose, or by URL host (any subdomain)."""
    if not isinstance(value, str):
        return None
    for name in RESTRICTED:
        if re.search(r"(?<![\w.])" + re.escape(name) + r"(?![\w])", value, re.I):
            return name
    for host in HOST.findall(value):
        host = host.lower()
        for domain, name in RESTRICTED_DOMAINS.items():
            if host == domain or host.endswith("." + domain):
                return name
    return None


def walk(node, path, out, citation=False, provenance=False):
    """Checks every string under a provenance-named key, including list items and nested values."""
    if isinstance(node, dict):
        for key, value in node.items():
            walk(value, f"{path}.{key}", out, citation or key in CITATION_KEYS, provenance or provenance_key(key))
    elif isinstance(node, list):
        for i, value in enumerate(node):
            walk(value, f"{path}[{i}]", out, citation, provenance)
    elif provenance:
        hit = restricted_in(node)
        if hit:
            out.append({"path": path, "publisher": hit, "citation": citation, "value": node})


def scan(dirs, transform=None):
    """Findings in every JSON file under dirs; with transform, in the commercial copy of each file instead."""
    findings = []
    for d in dirs:
        for f in sorted(Path(d).rglob("*.json")):
            try:
                data = json.loads(f.read_text())
            except (OSError, ValueError):
                continue
            institute_record = (ROOT / "data" / "knowledge") in f.resolve().parents
            if transform and not institute_record:            # research records are judged as the Institute holds them
                data = transform(data)
            hits = []
            walk(data, "", hits)
            findings += [dict(h, file=str(f.relative_to(ROOT) if f.is_absolute() and ROOT in f.parents else f)) for h in hits]
    return findings


# Reviewed research citations (operations/commercial-citations.json): an institutional research record that names a
# restricted publisher only as the reference for a fact restated in our own words. Entries may name only research
# records under data/knowledge/, never published site data, and each must still match a finding (no stale entries).
REGISTER = ROOT / "operations/commercial-citations.json"
REGISTER_SCOPE = "data/knowledge/"


def apply_register(findings, register=REGISTER):
    """Marks registered research citations; returns (findings, problems)."""
    if not register.exists():
        return findings, []
    entries = json.loads(register.read_text()).get("entries", [])
    problems, keys = [], set()
    for e in entries:
        file = str(e.get("file", ""))
        if not file.startswith(REGISTER_SCOPE) or ".." in file or not e.get("reason") or not e.get("path") or "value" not in e:
            problems.append(f"register entry outside {REGISTER_SCOPE}, or without a path, value or reason: {file} {e.get('path')}")
            continue
        keys.add((file, e["path"], e.get("publisher"), e["value"]))
    matched = set()
    for f in findings:
        key = (f["file"], f["path"], f["publisher"], f.get("value"))
        if key in keys:
            f["citation"], f["registered"] = True, True
            matched.add(key)
    problems += [f"stale register entry (no such finding with that value): {k[0]} {k[1]}" for k in sorted(keys - matched)]
    return findings, problems


def blocking(findings):
    return [f for f in findings if not f["citation"] and os.environ.get(RESTRICTED[f["publisher"]]) != "true"]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--require-clean", action="store_true")
    parser.add_argument("dirs", nargs="*", default=[str(ROOT / "web/public"), str(ROOT / "data")])
    args = parser.parse_args(argv)
    switch = commercial_mode.SWITCH
    active = commercial_mode.advertising_active()
    if args.require_clean and not switch.exists():
        print(f"commercial guard: switch {switch} missing", file=sys.stderr)
        return 1
    args.require_clean = args.require_clean or active     # once advertising is active, a finding always fails
    # Institute-first architecture (owner-approved 2026-12-29): the Institute keeps original provenance; what must be
    # clean once advertising is active is the commercial copy, which the commercial gateway produces at the commercial
    # boundary. The gateway's unhandled findings (every ineligible publisher in operations/source-rights.json) also
    # fail, for every scanned file except Institute research records under data/knowledge/.
    transform, gateway_unhandled = None, []
    if active:
        import commercial_gateway as gateway
        rights = gateway.load_rights()
        blocked = gateway.ineligible_publishers(rights)
        eligible = gateway.eligible_domains(rights)
        transform = lambda doc: gateway.transform(doc, blocked, eligible)[0]  # noqa: E731
        for d in args.dirs:
            # Institute research records (data/knowledge/) are judged as held, through the citation register; every
            # other file, including the published web/public/knowledge/, is judged by the gateway's registry.
            institute = Path(d).resolve() == (ROOT / "data").resolve()
            gateway_unhandled += gateway.run(d, rights=rights, exclude=("knowledge",) if institute else ())["unhandled"]
    findings = scan(args.dirs, transform)
    scanned_root = any(Path(d).resolve() == (ROOT / "data").resolve() for d in args.dirs)
    findings, problems = apply_register(findings) if scanned_root else (findings, [])
    block = blocking(findings)
    files = sorted({f["file"] for f in block})
    print(json.dumps({"advertising_active": active, "judged": "commercial copy" if active else "Institute data", "restricted_provenance": len(block), "citations": len(findings) - len(block),
                      "registered_citations": sum(1 for f in findings if f.get("registered")), "register_problems": problems,
                      "files": files, "examples": [{k: v for k, v in f.items() if k != "value"} for f in block[:10]],
                      **({"gateway_unhandled": gateway_unhandled[:20]} if active else {})}, indent=2))
    return 1 if (args.require_clean and block) or problems or gateway_unhandled else 0


if __name__ == "__main__":
    sys.exit(main())
