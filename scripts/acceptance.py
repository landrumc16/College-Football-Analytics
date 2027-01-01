"""Independent acceptance receipts bound to the reviewed implementation (CFA-INDEPENDENT-ACCEPTANCE-PROTOCOL.md).

A receipt approves one scope of files in the exact state reviewed. Nothing is written to the reviewed branch:
receipts live on the separate `acceptance-receipts` branch (receipts/<scope>/<digest>.json). Because a receipt binds to
the scope digest (the Git blob ids of the scope's files), an unrelated commit (an automated data publication, another
scope) leaves it valid, and any change to a file in the scope invalidates it. Receipts are signed with an Ed25519 key the
implementer does not hold; signers are listed in operations/acceptance/allowed_signers.json.

  python scripts/acceptance.py digest REV SCOPE                  print the scope digest at REV
  python scripts/acceptance.py keygen PRIVATE_KEY_FILE            reviewer: create a key, print the public key
  python scripts/acceptance.py sign RECEIPT_JSON PRIVATE_KEY      reviewer: add digest check and signature
  python scripts/acceptance.py check BASE HEAD RECEIPTS_DIR       CI: every touched scope has a valid receipt
"""
from __future__ import annotations

import base64
import fnmatch
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCOPES = "operations/acceptance/scopes.json"
SIGNERS = "operations/acceptance/allowed_signers.json"
FIELDS = ("scope", "scope_digest", "reviewed_sha", "reviewer", "verdict", "procedures", "accepted_at")


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True, text=True).stdout


def show(rev, path):
    return json.loads(git("show", f"{rev}:{path}"))


def tree(rev):
    """{path: blob id} for every file at REV."""
    out = {}
    for line in git("ls-tree", "-r", rev).splitlines():
        meta, path = line.split("\t", 1)
        out[path] = meta.split()[2]
    return out


def members(patterns, paths):
    return sorted(p for p in paths if any(fnmatch.fnmatch(p, pat) for pat in patterns))


def digest(rev, scope, scopes=None):
    """sha256 over the sorted (path, blob id) pairs of the scope's files at REV (an absent file counts as absent)."""
    scopes = scopes or show(rev, SCOPES)["scopes"]
    files = tree(rev)
    pairs = [f"{p}\t{files[p]}" for p in members(scopes[scope], files)]
    return hashlib.sha256((scope + "\n" + "\n".join(pairs)).encode()).hexdigest()


def message(receipt):
    """The signed bytes: the receipt's fields in a fixed order (the signature itself excluded)."""
    return json.dumps({k: receipt.get(k) for k in FIELDS}, sort_keys=True, separators=(",", ":")).encode()


def verify(receipt, signers):
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    for s in signers:
        if s.get("name") != receipt.get("reviewer"):
            continue
        key = Ed25519PublicKey.from_public_bytes(base64.b64decode(s["public_key"]))
        try:
            key.verify(base64.b64decode(receipt.get("signature", "")), message(receipt))
            return True
        except (InvalidSignature, ValueError):
            return False
    return False


def touched(base, head, scopes):
    changed = [p for p in git("diff", "--name-only", f"{base}...{head}").splitlines() if p]
    return sorted(s for s, pats in scopes.items() if members(pats, changed))


def check(base, head, receipts_dir):
    """Problems for every scope the change touches that lacks a valid receipt. Scopes and signers are read from BASE,
    so a change cannot approve itself by editing either file."""
    try:
        scopes, signers = show(base, SCOPES)["scopes"], show(base, SIGNERS)["signers"]
    except subprocess.CalledProcessError:
        return []   # bootstrap: the change that introduces acceptance scopes is reviewed by the owner directly
    problems = []
    for scope in touched(base, head, scopes):
        d = digest(head, scope, scopes)
        path = Path(receipts_dir) / "receipts" / scope / f"{d}.json"
        if not path.exists():
            problems.append(f"{scope}: no receipt for scope digest {d[:16]}")
            continue
        r = json.loads(path.read_text())
        if r.get("scope") != scope or r.get("scope_digest") != d:
            problems.append(f"{scope}: receipt does not match the reviewed state")
        elif r.get("verdict") not in ("accepted", "accepted-with-conditions"):
            problems.append(f"{scope}: verdict {r.get('verdict')!r}")
        elif not signers:
            problems.append(f"{scope}: no reviewer key is registered (owner bootstrap pending)")
        elif not verify(r, signers):
            problems.append(f"{scope}: signature not valid for a registered reviewer")
    return problems


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    cmd = args.pop(0)
    if cmd == "digest":
        print(digest(*args))
    elif cmd == "keygen":
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        key = Ed25519PrivateKey.generate()
        Path(args[0]).write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                                    serialization.NoEncryption()))
        Path(args[0]).chmod(0o600)
        print(base64.b64encode(key.public_key().public_bytes(serialization.Encoding.Raw,
                                                             serialization.PublicFormat.Raw)).decode())
    elif cmd == "sign":
        from cryptography.hazmat.primitives import serialization
        receipt = json.loads(Path(args[0]).read_text())
        key = serialization.load_pem_private_key(Path(args[1]).read_bytes(), None)
        expected = digest(receipt["reviewed_sha"], receipt["scope"])
        if receipt.get("scope_digest") != expected:
            sys.exit(f"scope digest at {receipt['reviewed_sha'][:12]} is {expected}, not the receipt's")
        receipt["signature"] = base64.b64encode(key.sign(message(receipt))).decode()
        Path(args[0]).write_text(json.dumps(receipt, indent=2) + "\n")
        print(f"signed receipts/{receipt['scope']}/{expected}.json")
    elif cmd == "check":
        problems = check(*args)
        print("\n".join(problems) if problems else "every touched high-impact scope has a valid acceptance receipt")
        return 1 if problems else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
