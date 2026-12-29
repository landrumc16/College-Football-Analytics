"""Move the normalized CFBD responses (data/knowledge/acquired/) to the private snapshot store, reversibly.

CFBD's terms permit privately storing and normalizing responses but bar public bulk copies (docs/COMMERCIAL-READINESS.md
B6). The public repository keeps only a manifest of names, sizes and hashes (data/knowledge/acquired-manifest.json);
the bytes live in the existing private store (landrumc16/cfb-analytics-private-data, folder normalized-acquired/).
Repository history is not rewritten. Workflows that build from these files restore them first and verify every hash.

  python scripts/private_store.py manifest                  write the public manifest from data/knowledge/acquired
  python scripts/private_store.py copy --store DIR          copy into DIR/normalized-acquired and verify
  python scripts/private_store.py restore --store DIR       copy back into data/knowledge/acquired and verify
  python scripts/private_store.py verify [--dir DIR]        check a directory against the manifest
"""
import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ACQUIRED = ROOT / "data/knowledge/acquired"
MANIFEST = ROOT / "data/knowledge/acquired-manifest.json"
FOLDER = "normalized-acquired"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def listing(directory):
    return {str(p.relative_to(directory)): {"bytes": p.stat().st_size, "sha256": digest(p)}
            for p in sorted(directory.rglob("*")) if p.is_file()}


def write_manifest(directory=None, out=None):
    directory, out = directory or ACQUIRED, out or MANIFEST
    files = listing(directory)
    if not files:
        raise SystemExit(f"{directory} holds no files; the manifest is written from the files themselves")
    out.write_text(json.dumps({"purpose": "Names, sizes and hashes of the normalized CFBD responses kept in the private "
                               "snapshot store (folder normalized-acquired/); the bytes are not in this repository.",
                               "store_folder": FOLDER, "count": len(files),
                               "bytes": sum(f["bytes"] for f in files.values()), "files": files}, indent=2) + "\n")
    return files


def problems(directory, manifest=None):
    want = json.loads((manifest or MANIFEST).read_text())["files"]
    have = listing(directory) if directory.exists() else {}
    found = [f"missing {n}" for n in want if n not in have]
    found += [f"hash differs {n}" for n in want if n in have and have[n]["sha256"] != want[n]["sha256"]]
    found += [f"not in the manifest {n}" for n in have if n not in want]
    return found


def mirror(source, target):
    for name in json.loads(MANIFEST.read_text())["files"]:
        (target / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source / name, target / name)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=["manifest", "copy", "restore", "verify"])
    ap.add_argument("--store", type=Path)
    ap.add_argument("--dir", type=Path)
    args = ap.parse_args(argv)
    if args.action == "manifest":
        print(f"manifest: {len(write_manifest())} files")
        return 0
    if args.action in ("copy", "restore") and not args.store:
        ap.error("--store is required")
    if args.action == "copy":
        source, target = ACQUIRED, args.store / FOLDER
    elif args.action == "restore":
        source, target = args.store / FOLDER, ACQUIRED
    else:
        source = target = args.dir or ACQUIRED
    if args.action != "verify":
        bad = problems(source)
        if bad:
            print(json.dumps({"source": str(source), "problems": bad[:20]}, indent=2))
            return 1
        mirror(source, target)
    bad = problems(target)
    print(json.dumps({"action": args.action, "checked": str(target), "files": json.loads(MANIFEST.read_text())["count"],
                      "problems": bad[:20], "verified": not bad}, indent=2))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
