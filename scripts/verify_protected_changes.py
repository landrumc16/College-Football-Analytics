"""V6 protected-path guard with a narrowly scoped, reviewed release manifest.

Default (any branch): protected paths must be byte-identical to the merge base, exactly as before.
Each reviewed release has its own manifest in .github/release-manifests/. Only a same-repository pull
request whose head branch equals a manifest's head_ref may carry that manifest's explicitly listed additions, and additive-only edits to the listed existing files.
Reviewed edits to protected files are pinned by the exact SHA-256 of their committed content ("modified_exact"):
any further change to such a file fails until the manifest is re-reviewed.
Deletions pass only when a manifest lists the path in removed_exact with the base bytes' sha256; renames (reported as
D+A), mode changes and any other modification still fail.
"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

MANIFEST_DIR = Path(".github/release-manifests")
SLUG_JSON = re.compile(r"^[a-z0-9-]+\.json$")


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout


def changes(base, paths):
    rows = []
    for line in git("diff", "--name-status", "--no-renames", base, "HEAD", "--", *paths).splitlines():
        status, path = line.split("\t", 1)
        rows.append((status, path))
    return rows


def deletions(base, path):
    added, removed, _ = git("diff", "--numstat", base, "HEAD", "--", path).split("\t", 2)
    return int(removed)


def load_manifests(directory=MANIFEST_DIR):
    return [json.loads(f.read_text()) for f in sorted(Path(directory).glob("*.json"))]


def select_manifest(manifests, head_ref, same_repo):
    """The one reviewed manifest naming this pull request's head branch, if any; otherwise strict."""
    matches = [m for m in manifests if same_repo and head_ref and m.get("head_ref") == head_ref]
    if len(matches) > 1:
        raise SystemExit(f"more than one release manifest names head branch {head_ref!r}")
    return matches[0] if matches else None


def head_sha256(path):
    return hashlib.sha256(subprocess.run(["git", "show", f"HEAD:{path}"], capture_output=True, check=True).stdout).hexdigest()


file_sha256 = head_sha256


def evaluate(rows, manifest, head_ref, same_repo, removed_lines, base_sha256=None):
    """Return (approved, rejected) lists. removed_lines(path) -> lines deleted versus the base; base_sha256(path) -> the
    sha256 of the path's bytes at the base (a deletion is approved only for exactly the reviewed bytes)."""
    applies = manifest is not None and same_repo and head_ref == manifest.get("head_ref")
    approved, rejected = [], []
    for status, path in rows:
        reason = None
        if applies and status == "A":
            if path in manifest["added_files"]:
                reason = manifest["added_files"][path]
            else:
                for prefix, why in manifest["added_file_patterns"].items():
                    rest = path[len(prefix):]
                    if path.startswith(prefix) and "/" not in rest and SLUG_JSON.match(rest):
                        reason = why
        elif applies and status == "M" and path in manifest["modified_additive_only"]:
            if removed_lines(path) == 0:
                reason = manifest["modified_additive_only"][path]
        elif applies and status == "M" and path in manifest.get("modified_exact", {}):
            entry = manifest["modified_exact"][path]
            if file_sha256(path) == entry["sha256"]:
                reason = entry["reason"]
        elif applies and status == "D" and path in manifest.get("removed_exact", {}) and base_sha256:
            entry = manifest["removed_exact"][path]
            if base_sha256(path) == entry["sha256"]:
                reason = entry["reason"]
        (approved if reason else rejected).append((status, path, reason))
    return approved, rejected


def main(argv):
    base, head_ref, same_repo, paths = argv[0], argv[1], argv[2] == "true", argv[4:]
    manifest = select_manifest(load_manifests(), head_ref, same_repo)
    rows = changes(base, paths)
    base_sha256 = lambda p: hashlib.sha256(subprocess.run(["git", "show", f"{base}:{p}"], capture_output=True,
                                                          check=True).stdout).hexdigest()
    approved, rejected = evaluate(rows, manifest, head_ref, same_repo, lambda p: deletions(base, p), base_sha256)
    scope = "release manifest applies" if manifest and same_repo and head_ref == manifest.get("head_ref") else "strict (no exception)"
    print(f"Protected-path guard: {len(rows)} changed protected file(s); {scope}")
    groups = {}
    for status, path, reason in approved:
        groups.setdefault((status, reason), []).append(path)
    for (status, reason), files in sorted(groups.items()):
        print(f"  approved {status} x{len(files)}: {reason} (e.g. {files[0]})")
    for status, path, _ in rejected:
        print(f"  REJECTED {status} {path}")
    return 1 if rejected else 0


if __name__ == "__main__":
    if len(sys.argv) < 5 or sys.argv[4] != "--":
        sys.exit("usage: verify_protected_changes.py BASE HEAD_REF SAME_REPO(true|false) -- PATH...")
    sys.exit(main(sys.argv[1:]))
