"""Acceptance receipts: bound to the reviewed scope, stored off the reviewed branch, signed by a key the implementer lacks."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

pytest.importorskip("cryptography")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import acceptance as acc  # noqa: E402


def run(repo, *args):
    return subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def world(tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    repo.mkdir()
    run(repo, "init", "-q", "-b", "main")
    (repo / "operations/acceptance").mkdir(parents=True)
    (repo / "src").mkdir()
    (repo / "data").mkdir()
    (repo / "src/engine.py").write_text("x = 1\n")
    (repo / "data/scores.json").write_text("{}\n")
    scopes = {"scopes": {"engine": ["src/engine.py"],
                         "governance": ["operations/acceptance/*"]}}
    (repo / acc.SCOPES).write_text(json.dumps(scopes))
    key = tmp_path / "reviewer.pem"
    monkeypatch.setattr(acc, "ROOT", repo)
    public = subprocess.run([sys.executable, str(ROOT / "scripts/acceptance.py"), "keygen", str(key)],
                            check=True, capture_output=True, text=True).stdout.strip()
    (repo / acc.SIGNERS).write_text(json.dumps({"signers": [{"name": "codex", "public_key": public}]}))
    run(repo, "add", "-A")
    run(repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "base")
    base = run(repo, "rev-parse", "HEAD")
    run(repo, "checkout", "-q", "-b", "change")
    (repo / "src/engine.py").write_text("x = 2\n")
    run(repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qam", "change engine")
    return {"repo": repo, "base": base, "key": key, "receipts": tmp_path / "receipts"}


def commit(w, path, text, msg):
    (w["repo"] / path).write_text(text)
    run(w["repo"], "add", "-A")
    run(w["repo"], "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", msg)
    return run(w["repo"], "rev-parse", "HEAD")


def sign(w, scope, rev, key=None, verdict="accepted"):
    d = acc.digest(rev, scope)
    r = {"scope": scope, "scope_digest": d, "reviewed_sha": rev, "reviewer": "codex", "verdict": verdict,
         "procedures": ["5.10"], "accepted_at": "2027-01-01T20:00:00Z"}
    from cryptography.hazmat.primitives import serialization
    import base64
    k = serialization.load_pem_private_key((key or w["key"]).read_bytes(), None)
    r["signature"] = base64.b64encode(k.sign(acc.message(r))).decode()
    out = w["receipts"] / "receipts" / scope / f"{d}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(r))
    return out


def head(w):
    return run(w["repo"], "rev-parse", "HEAD")


def test_a_touched_scope_without_a_receipt_is_refused(world):
    assert acc.check(world["base"], head(world), world["receipts"]) == [
        f"engine: no receipt for scope digest {acc.digest(head(world), 'engine')[:16]}"]


def test_a_signed_receipt_for_the_reviewed_state_passes_without_touching_the_reviewed_branch(world):
    before = head(world)
    sign(world, "engine", before)
    assert acc.check(world["base"], before, world["receipts"]) == []
    assert head(world) == before                          # recording the receipt changed nothing that was reviewed


def test_an_unrelated_commit_keeps_the_receipt_and_a_relevant_one_invalidates_it(world):
    sign(world, "engine", head(world))
    later = commit(world, "data/scores.json", '{"g": 1}\n', "automated data publication")
    assert acc.check(world["base"], later, world["receipts"]) == []
    changed = commit(world, "src/engine.py", "x = 3\n", "another engine edit")
    assert acc.check(world["base"], changed, world["receipts"])[0].startswith("engine: no receipt")


def test_the_implementer_cannot_approve_itself(world, tmp_path):
    own = tmp_path / "implementer.pem"
    subprocess.run([sys.executable, str(ROOT / "scripts/acceptance.py"), "keygen", str(own)], check=True, capture_output=True)
    sign(world, "engine", head(world), key=own)           # signed with a key that is not registered
    assert acc.check(world["base"], head(world), world["receipts"]) == ["engine: signature not valid for a registered reviewer"]


def test_a_change_cannot_register_its_own_signer(world, tmp_path):
    own = tmp_path / "implementer.pem"
    public = subprocess.run([sys.executable, str(ROOT / "scripts/acceptance.py"), "keygen", str(own)],
                            check=True, capture_output=True, text=True).stdout.strip()
    rev = commit(world, acc.SIGNERS, json.dumps({"signers": [{"name": "codex", "public_key": public}]}), "swap signer")
    sign(world, "engine", rev, key=own)
    sign(world, "governance", rev, key=own)
    problems = acc.check(world["base"], rev, world["receipts"])   # signers are read from the base, not the change
    assert "engine: signature not valid for a registered reviewer" in problems
    assert "governance: signature not valid for a registered reviewer" in problems


def test_a_rejection_or_a_tampered_receipt_does_not_pass(world):
    path = sign(world, "engine", head(world), verdict="rejected")
    assert acc.check(world["base"], head(world), world["receipts"]) == ["engine: verdict 'rejected'"]
    path = sign(world, "engine", head(world))
    r = json.loads(path.read_text())
    r["procedures"] = ["none"]                              # edited after signing
    path.write_text(json.dumps(r))
    assert acc.check(world["base"], head(world), world["receipts"]) == ["engine: signature not valid for a registered reviewer"]
