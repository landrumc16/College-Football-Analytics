"""Records-room command line (nonproduction).

  python -m cfa_knowledge build   --root build/knowledge [--publish web/public/knowledge]
  python -m cfa_knowledge publish --root build/knowledge --publish web/public/knowledge
  python -m cfa_knowledge verify  --root build/knowledge
  python -m cfa_knowledge inventory --root build/knowledge
  python -m cfa_knowledge backup  --root build/knowledge --to <dir>
  python -m cfa_knowledge restore --from <dir> --to <dir>
  python -m cfa_knowledge export  --root build/knowledge --to <file.jsonl>
  python -m cfa_knowledge coverage  --root build/knowledge   (writes docs/knowledge/CABINET-COVERAGE.md)
  python -m cfa_knowledge demo-update --root <scratch> --publish <dir> --event kickoff|ap|cfp   (synthetic, scratch only)
  python -m cfa_knowledge registry           (extend the committed organization registry, append-only)
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

from . import recovery
from .catalog import Catalog


def open_catalog(root):
    root = Path(root)
    return Catalog(root / "catalog.sqlite", root / "objects")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="cfa_knowledge")
    ap.add_argument("command", choices=["build", "publish", "verify", "inventory", "backup", "restore", "export", "registry", "coverage", "demo-update"])
    ap.add_argument("--root", default="build/knowledge")
    ap.add_argument("--publish")
    ap.add_argument("--from", dest="source")
    ap.add_argument("--to")
    ap.add_argument("--season", type=int, default=2026)
    ap.add_argument("--event", choices=["kickoff", "ap", "cfp"])
    a = ap.parse_args(argv)
    if a.command == "registry":
        from .importers import organization_registry
        print(len(organization_registry()["organizations"]), "organizations")
        return 0
    if a.command == "restore":
        print(json.dumps(recovery.restore(a.source, a.to), indent=1))
        return 0
    if a.command == "build":
        shutil.rmtree(a.root, ignore_errors=True)
        from .importers import populate
        populate(open_catalog(a.root))
    catalog = open_catalog(a.root)
    if a.command in {"build", "verify"}:
        report = catalog.verify()
        print(json.dumps({"verify": report["ok"], "counts": report["counts"], "problems": report["problems"][:10],
                          "fingerprint": catalog.fingerprint()}, indent=1))
        if not report["ok"]:
            return 1
    if a.command in {"build", "publish"} and a.publish:
        from .publish import publish
        print(json.dumps(publish(catalog, a.publish, season=a.season), indent=1))
    if a.command == "inventory":
        print(json.dumps(catalog.inventory(), indent=1))
    if a.command == "backup":
        print(json.dumps({k: v for k, v in recovery.backup(catalog, a.to).items() if k != "objects"}, indent=1))
    if a.command == "coverage":
        from .coverage import write
        t = write(catalog, "docs/knowledge/cabinet-coverage.json", "docs/knowledge/CABINET-COVERAGE.md")["totals"]
        print(json.dumps(t))
    if a.command == "demo-update":
        # Scratch catalogs only: files one labeled synthetic change and publishes one generation.
        from .lifecycle_demo import single_update
        print(json.dumps(single_update(catalog, a.event, a.publish)))
    if a.command == "export":
        print(json.dumps(recovery.export_jsonl(catalog, a.to)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
