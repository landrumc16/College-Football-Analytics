"""Independent acceptance receipts (plan D2; corrected after the independent acceptance review of bd28ff26).

Trust model
-----------
* The verifier runs from the **base** revision (pull_request_target: the workflow, this script and the policy come from
  the target branch). The candidate is examined as Git data only (trees and blobs). None of its code runs.
* The policy (operations/acceptance/scopes.json, operations/acceptance/trust.json) is read from the base. If it is
  missing or invalid, the check fails closed. There is no bootstrap path in the verifier: the change that introduced
  it was reviewed by the owner directly, and every later change is checked.
* The candidate is the **integrated** tree: the merge commit GitHub prepares for the pull request. A receipt names the
  SHA that was reviewed. The verifier recomputes the scope digest at that SHA itself and requires it to equal the digest
  of the integrated tree. An unrelated base movement keeps the receipt valid; a movement inside the scope invalidates it.
* The scope digest covers mode, object type, object ID and path of every matching entry. A touched scope is found from
  both sides of every change (`--no-renames`), so moves, deletions, mode and type changes are all counted.
* Receipts are signed with Ed25519. They are valid only for a key in trust.json with the role "reviewer", that is not
  revoked, and whose holder is not an implementer. The owner role key signs trust changes (see ACCEPTANCE-RECEIPTS.md).
* A receipt must carry the repository, the scope, the scope digest, the reviewed SHA, the policy digest, the reviewer,
  the verdict "accepted", at least one procedure, at least one piece of evidence, a valid acceptance time and no open
  condition.

  python scripts/acceptance.py digest REV SCOPE [POLICY_REV]      scope digest of REV under the policy at POLICY_REV
  python scripts/acceptance.py policy-digest REV                    digest of the policy files at REV
  python scripts/acceptance.py keygen PRIVATE_KEY_FILE              print the new public key
  python scripts/acceptance.py sign RECEIPT_JSON PRIVATE_KEY        reviewer: validate and sign a receipt
  python scripts/acceptance.py check REPO BASE CANDIDATE RECEIPTS   CI: every touched scope has a valid receipt
"""
from __future__ import annotations

import base64
import fnmatch
import hashlib
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCOPES = "operations/acceptance/scopes.json"
TRUST = "operations/acceptance/trust.json"
FIELDS = ("repository", "scope", "scope_digest", "reviewed_sha", "policy_digest", "reviewer", "verdict", "procedures",
          "evidence", "conditions", "accepted_at")


class PolicyError(Exception):
    """The trusted policy cannot be read or is invalid: acceptance halts (fail closed)."""


def git(*args, check=True):
    return subprocess.run(["git", *args], cwd=ROOT, check=check, capture_output=True, text=True).stdout


def show(rev, path):
    try:
        return json.loads(git("show", f"{rev}:{path}"))
    except (subprocess.CalledProcessError, json.JSONDecodeError) as error:
        raise PolicyError(f"{path} unreadable at {rev[:12]}: {type(error).__name__}") from None


def policy(rev):
    scopes, trust = show(rev, SCOPES), show(rev, TRUST)
    if not isinstance(scopes.get("scopes"), dict) or not scopes["scopes"] or \
            not all(isinstance(v, list) and v and all(isinstance(p, str) for p in v) for v in scopes["scopes"].values()):
        raise PolicyError("scopes.json has no valid scope list")
    if not isinstance(trust.get("keys"), list) or not isinstance(trust.get("implementers"), list):
        raise PolicyError("trust.json lacks keys or implementers")
    return scopes["scopes"], trust


def policy_digest(rev):
    return hashlib.sha256((git("rev-parse", f"{rev}:{SCOPES}") + git("rev-parse", f"{rev}:{TRUST}")).encode()).hexdigest()


def entries(rev):
    """{path: 'mode type object'} for every entry at REV (submodules and links included)."""
    out = {}
    for line in git("ls-tree", "-r", "--full-tree", rev).splitlines():
        meta, path = line.split("\t", 1)
        out[path] = meta
    return out


def members(patterns, paths):
    return sorted(p for p in paths if any(fnmatch.fnmatchcase(p, pat) for pat in patterns))


def digest(rev, scope, scopes):
    tree = entries(rev)
    lines = [f"{tree[p]}\t{p}" for p in members(scopes[scope], tree)]
    return hashlib.sha256((scope + "\n" + "\n".join(lines)).encode()).hexdigest()


def touched(base, candidate, scopes):
    """Scopes with a changed entry on either side (additions, deletions, moves, mode and type changes)."""
    paths = set()
    for line in git("diff", "--raw", "--no-renames", "-z", base, candidate).split("\0:"):
        parts = line.lstrip(":").split("\0")
        paths.update(p for p in parts[1:] if p)
    return sorted(s for s, pats in scopes.items() if members(pats, paths))


def message(receipt):
    return json.dumps({k: receipt.get(k) for k in FIELDS}, sort_keys=True, separators=(",", ":")).encode()


def _key(trust, name):
    """(public key, problem) for a reviewer named NAME under the trusted trust file."""
    matches = [k for k in trust["keys"] if k.get("name") == name]
    if len(matches) != 1:
        return None, "reviewer is not registered exactly once"
    k = matches[0]
    if k.get("role") != "reviewer":
        return None, "key is not a reviewer key"
    if k.get("revoked_at"):
        return None, "reviewer key is revoked"
    if name in trust["implementers"] or k.get("holder") in trust["implementers"]:
        return None, "an implementer cannot accept its own work"
    return k["public_key"], None


def verify_signature(public_key, receipt):
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    try:
        Ed25519PublicKey.from_public_bytes(base64.b64decode(public_key)).verify(base64.b64decode(receipt.get("signature") or ""),
                                                                                message(receipt))
        return True
    except (InvalidSignature, ValueError, TypeError):
        return False


def schema_problems(r, repository, scope):
    out = []
    if r.get("repository") != repository:
        out.append("repository does not match")
    if r.get("scope") != scope:
        out.append("scope does not match")
    if r.get("verdict") != "accepted":
        out.append(f"verdict {r.get('verdict')!r} is not 'accepted'")
    for field in ("procedures", "evidence"):
        if not isinstance(r.get(field), list) or not r[field] or not all(isinstance(x, str) and x.strip() for x in r[field]):
            out.append(f"{field} missing")
    if not isinstance(r.get("conditions"), list) or any(not (isinstance(c, dict) and c.get("closed") and c.get("evidence"))
                                                          for c in r["conditions"]):
        out.append("open or unevidenced condition")
    try:
        datetime.fromisoformat(str(r.get("accepted_at")).replace("Z", "+00:00"))
    except ValueError:
        out.append("accepted_at invalid")
    if not (isinstance(r.get("reviewed_sha"), str) and len(r["reviewed_sha"]) == 40):
        out.append("reviewed_sha missing")
    return out


def check(repository, base, candidate, receipts_dir):
    """Problems preventing acceptance of CANDIDATE (the integrated tree) against BASE. Empty means accepted."""
    try:
        scopes, trust = policy(base)
        pdigest = policy_digest(base)
    except (PolicyError, subprocess.CalledProcessError) as error:
        return [f"acceptance halted: {error}"]
    store = Path(receipts_dir) / "receipts"
    problems = []
    for scope in touched(base, candidate, scopes):
        want = digest(candidate, scope, scopes)
        if not store.is_dir():
            problems.append(f"{scope}: receipt store unavailable")
            continue
        path = store / scope / f"{want}.json"
        if not path.exists():
            problems.append(f"{scope}: no receipt for the integrated scope digest {want[:16]}")
            continue
        try:
            r = json.loads(path.read_text())
        except json.JSONDecodeError:
            problems.append(f"{scope}: receipt unreadable")
            continue
        errs = schema_problems(r, repository, scope)
        if r.get("policy_digest") != pdigest:
            errs.append("reviewed under a different policy")
        if r.get("scope_digest") != want:
            errs.append("scope digest differs from the integrated tree")
        if not errs:
            try:
                reviewed = digest(r["reviewed_sha"], scope, scopes)
            except subprocess.CalledProcessError:
                reviewed = None
            if reviewed != want:
                errs.append("the reviewed revision's scope differs from the integrated tree")
        key, why = _key(trust, r.get("reviewer"))
        if why:
            errs.append(why)
        elif not verify_signature(key, r):
            errs.append("signature not valid")
        problems += [f"{scope}: {e}" for e in errs]
    return problems


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    cmd = args.pop(0)
    if cmd == "digest":
        rev, scope = args[0], args[1]
        print(digest(rev, scope, policy(args[2] if len(args) > 2 else rev)[0]))
    elif cmd == "policy-digest":
        print(policy_digest(args[0]))
    elif cmd == "keygen":
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        key = Ed25519PrivateKey.generate()
        Path(args[0]).write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                                    serialization.NoEncryption()))
        Path(args[0]).chmod(0o600)
        print(base64.b64encode(key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)).decode())
    elif cmd == "sign":
        from cryptography.hazmat.primitives import serialization
        receipt = json.loads(Path(args[0]).read_text())
        scopes, _ = policy(receipt["reviewed_sha"])
        expected = digest(receipt["reviewed_sha"], receipt["scope"], scopes)
        errs = schema_problems(receipt, receipt.get("repository"), receipt.get("scope"))
        if receipt.get("scope_digest") != expected:
            errs.append(f"scope digest at the reviewed SHA is {expected}")
        if errs:
            sys.exit("refusing to sign: " + "; ".join(errs))
        key = serialization.load_pem_private_key(Path(args[1]).read_bytes(), None)
        receipt["signature"] = base64.b64encode(key.sign(message(receipt))).decode()
        Path(args[0]).write_text(json.dumps(receipt, indent=2) + "\n")
        print(f"signed receipts/{receipt['scope']}/{expected}.json")
    elif cmd == "check":
        problems = check(*args)
        print("\n".join(problems) if problems else "every touched high-impact scope has a valid independent acceptance receipt")
        return 1 if problems else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
