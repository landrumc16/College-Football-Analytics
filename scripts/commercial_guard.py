"""Commercial guard: no restricted material may be monetized (commercial readiness blocker B1).

Scans the published site data for provenance naming a publisher whose terms prohibit commercial use without written
permission (cfb_analytics.commercial_mode.RESTRICTED). Report mode lists findings; --require-clean exits 1 if any is
found without its permission recorded. Advertising activation runs --require-clean first (docs/commercial/ADS-ACTIVATION.md).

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
from cfb_analytics.commercial_mode import RESTRICTED, RESTRICTED_HOSTS  # noqa: E402

PROVENANCE_KEYS = ("publisher", "source", "url", "cfp_source", "ap_publisher", "cfp_publisher", "coaches_publisher")
# Citations (a link plus our own words) are not republished material; they are reported separately, never as blockers.
CITATION_KEYS = ("citation", "citations", "references", "record_url", "sources_cited")


def restricted_in(value):
    if not isinstance(value, str):
        return None
    if value in RESTRICTED:
        return value
    host = urlparse(value).hostname if value.startswith("http") else None
    return RESTRICTED_HOSTS.get(host or "")


def walk(node, path, out, citation=False):
    if isinstance(node, dict):
        for key, value in node.items():
            cite = citation or key in CITATION_KEYS
            if not isinstance(value, (dict, list)) and (key in PROVENANCE_KEYS or key.endswith("_publisher") or key.endswith("_source")):
                hit = restricted_in(value)
                if hit:
                    out.append({"path": f"{path}.{key}", "publisher": hit, "citation": cite})
            else:
                walk(value, f"{path}.{key}", out, cite)
    elif isinstance(node, list):
        for i, value in enumerate(node):
            walk(value, f"{path}[{i}]", out, citation)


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
    findings = scan(args.dirs)
    block = blocking(findings)
    files = sorted({f["file"] for f in block})
    print(json.dumps({"restricted_provenance": len(block), "citations": len(findings) - len(block), "files": files,
                      "examples": block[:10]}, indent=2))
    return 1 if args.require_clean and block else 0


if __name__ == "__main__":
    sys.exit(main())
