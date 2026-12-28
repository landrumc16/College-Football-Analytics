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
            out.append({"path": path, "publisher": hit, "citation": citation})


def scan(dirs):
    findings = []
    for d in dirs:
        for f in sorted(Path(d).rglob("*.json")):
            try:
                data = json.loads(f.read_text())
            except (OSError, ValueError):
                continue
            hits = []
            walk(data, "", hits)
            findings += [dict(h, file=str(f.relative_to(ROOT) if f.is_absolute() and ROOT in f.parents else f)) for h in hits]
    return findings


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
    findings = scan(args.dirs)
    block = blocking(findings)
    files = sorted({f["file"] for f in block})
    print(json.dumps({"advertising_active": active, "restricted_provenance": len(block), "citations": len(findings) - len(block), "files": files,
                      "examples": block[:10]}, indent=2))
    return 1 if args.require_clean and block else 0


if __name__ == "__main__":
    sys.exit(main())
