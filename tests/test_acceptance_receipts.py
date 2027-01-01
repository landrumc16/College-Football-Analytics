"""Acceptance receipts (plan D2), including every negative control from the independent review of bd28ff26.

cryptography is a dev dependency: these tests must run in CI, never skip.
"""
from __future__ import annotations

import base64
import fnmatch
import json
import subprocess
import sys
from pathlib import Path

import pytest
import yaml
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import acceptance as acc  # noqa: E402

REPO = "owner/repo"


def run(repo, *args):
    return subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True, text=True).stdout.strip()


def keypair():
    k = Ed25519PrivateKey.generate()
    pub = base64.b64encode(k.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)).decode()
    return k, pub


class World:
    def __init__(self, tmp, monkeypatch):
        self.repo, self.store = tmp / "repo", tmp / "store"
        self.repo.mkdir()
        (self.store / "receipts").mkdir(parents=True)
        monkeypatch.setattr(acc, "ROOT", self.repo)
        run(self.repo, "init", "-q", "-b", "main")
        self.key, pub = keypair()
        self.write("src/engine.py", "x = 1\n")
        self.write("src/other.py", "y = 1\n")
        self.write("data/scores.json", "{}\n")
        self.write(acc.SCOPES, json.dumps({"scopes": {"engine": ["src/engine.py", "src/engine_*.py"],
                                                      "governance": ["operations/acceptance/*"]}}))
        self.write(acc.TRUST, json.dumps({"implementers": ["claude"],
                                          "keys": [{"name": "codex", "holder": "codex", "role": "reviewer", "public_key": pub}]}))
        self.base = self.commit("base")
        run(self.repo, "checkout", "-q", "-b", "change")

    def write(self, path, text):
        (self.repo / path).parent.mkdir(parents=True, exist_ok=True)
        (self.repo / path).write_text(text)

    def commit(self, msg):
        run(self.repo, "add", "-A")
        run(self.repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", msg)
        return run(self.repo, "rev-parse", "HEAD")

    def integrated(self):
        """The merge commit GitHub would prepare: main merged with the change."""
        head = run(self.repo, "rev-parse", "change")
        run(self.repo, "checkout", "-q", "--detach", "main")
        run(self.repo, "-c", "user.name=t", "-c", "user.email=t@t", "merge", "-q", "--no-edit", head)
        merged = run(self.repo, "rev-parse", "HEAD")
        run(self.repo, "checkout", "-q", "change")
        return merged

    def main_tip(self):
        return run(self.repo, "rev-parse", "main")

    def receipt(self, scope, reviewed, key=None, **override):
        scopes, _ = acc.policy(self.main_tip())
        r = {"repository": REPO, "scope": scope, "scope_digest": acc.digest(reviewed, scope, scopes), "reviewed_sha": reviewed,
             "policy_digest": acc.policy_digest(self.main_tip()), "reviewer": "codex", "verdict": "accepted",
             "procedures": ["5.10 focused re-review"], "evidence": ["pytest tests/x.py: 4 passed"], "conditions": [],
             "accepted_at": "2027-01-02T00:00:00Z"}
        r.update(override)
        r["signature"] = base64.b64encode((key or self.key).sign(acc.message(r))).decode()
        path = self.store / "receipts" / scope / f"{r['scope_digest']}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(r))
        return path

    def check(self):
        return acc.check(REPO, self.main_tip(), self.integrated(), self.store)


@pytest.fixture
def w(tmp_path, monkeypatch):
    return World(tmp_path, monkeypatch)


def engine_change(w, text="x = 2\n"):
    w.write("src/engine.py", text)
    return w.commit("engine")


def test_a_touched_scope_needs_a_receipt_and_a_valid_one_passes_without_changing_the_reviewed_branch(w):
    head = engine_change(w)
    assert w.check() == [f"engine: no receipt for the integrated scope digest {acc.digest(w.integrated(), 'engine', acc.policy(w.base)[0])[:16]}"]
    w.receipt("engine", head)
    assert w.check() == [] and run(w.repo, "rev-parse", "change") == head


def test_missing_or_invalid_policy_and_a_missing_store_fail_closed(w, tmp_path):
    engine_change(w)
    assert acc.check(REPO, w.main_tip(), w.integrated(), tmp_path / "nowhere") == ["engine: receipt store unavailable"]
    run(w.repo, "checkout", "-q", "main")
    (w.repo / acc.TRUST).unlink()
    w.commit("drop trust")
    run(w.repo, "checkout", "-q", "change")
    assert w.check()[0].startswith("acceptance halted: operations/acceptance/trust.json unreadable")
    run(w.repo, "checkout", "-q", "main")
    w.write(acc.TRUST, json.dumps({"keys": []}))
    w.write(acc.SCOPES, json.dumps({"scopes": {}}))
    w.commit("empty policy")
    run(w.repo, "checkout", "-q", "change")
    assert w.check()[0].startswith("acceptance halted")
    assert acc.check(REPO, "0" * 40, w.integrated(), w.store)[0].startswith("acceptance halted")   # invalid ref


def test_unrelated_base_movement_keeps_a_receipt_and_relevant_base_movement_invalidates_it(w):
    head = engine_change(w)
    w.receipt("engine", head)
    run(w.repo, "checkout", "-q", "main")
    w.write("data/scores.json", '{"g": 1}\n')
    w.commit("automated data publication")
    run(w.repo, "checkout", "-q", "change")
    assert w.check() == []
    run(w.repo, "checkout", "-q", "main")
    w.write("src/engine_helpers.py", "z = 1\n")          # another member of the same scope lands on the base
    w.commit("scope moves on the base")
    run(w.repo, "checkout", "-q", "change")
    assert any("no receipt for the integrated scope digest" in p for p in w.check())


def test_moves_deletions_and_mode_changes_are_counted(w):
    run(w.repo, "mv", "src/engine.py", "src/moved.py")         # a pure move out of the scope
    w.commit("move")
    assert w.check() and w.check()[0].startswith("engine: no receipt")
    run(w.repo, "reset", "-q", "--hard", w.base)
    (w.repo / "src/engine.py").chmod(0o755)
    head = w.commit("mode")
    old = acc.digest(w.base, "engine", acc.policy(w.base)[0])
    assert acc.digest(head, "engine", acc.policy(w.base)[0]) != old
    w.receipt("engine", w.base)                                 # a receipt for the old mode does not cover the new one
    assert w.check() and w.check()[0].startswith("engine: no receipt")


@pytest.mark.parametrize("override, problem", [
    ({"reviewed_sha": None}, "reviewed_sha missing"),
    ({"procedures": []}, "procedures missing"),
    ({"evidence": []}, "evidence missing"),
    ({"accepted_at": None}, "accepted_at invalid"),
    ({"verdict": "accepted-with-conditions"}, "verdict 'accepted-with-conditions' is not 'accepted'"),
    ({"conditions": [{"text": "fix the test", "closed": False}]}, "open or unevidenced condition"),
    ({"repository": "someone/else"}, "repository does not match"),
    ({"policy_digest": "0" * 64}, "reviewed under a different policy"),
])
def test_signed_but_incomplete_receipts_are_refused(w, override, problem):
    head = engine_change(w)
    w.receipt("engine", head, **override)
    assert f"engine: {problem}" in w.check()


def test_a_receipt_for_a_different_reviewed_tree_is_refused(w):
    head = engine_change(w)
    other = engine_change(w, "x = 3\n")
    path = w.receipt("engine", head)                           # reviewed x = 2; the candidate is x = 3
    target = path.parent / f"{acc.digest(w.integrated(), 'engine', acc.policy(w.base)[0])}.json"
    r = json.loads(path.read_text())
    r["scope_digest"] = target.stem
    r["signature"] = base64.b64encode(w.key.sign(acc.message(r))).decode()
    target.write_text(json.dumps(r))
    assert "engine: the reviewed revision's scope differs from the integrated tree" in w.check()
    assert other


@pytest.mark.parametrize("key_change, problem", [
    (lambda k: {**k, "revoked_at": "2027-01-02T00:00:00Z"}, "reviewer key is revoked"),
    (lambda k: {**k, "role": "owner"}, "key is not a reviewer key"),
    (lambda k: {**k, "holder": "claude"}, "an implementer cannot accept its own work"),
])
def test_revoked_wrong_role_and_implementer_keys_are_refused(w, key_change, problem):
    trust = json.loads((w.repo / acc.TRUST).read_text())
    run(w.repo, "checkout", "-q", "main")
    trust["keys"] = [key_change(trust["keys"][0])]
    w.write(acc.TRUST, json.dumps(trust))
    w.commit("trust change on the base")
    run(w.repo, "checkout", "-q", "change")
    head = engine_change(w)
    w.receipt("engine", head)
    assert f"engine: {problem}" in w.check()


def test_an_unknown_key_a_tampered_receipt_and_a_self_registered_key_are_refused(w):
    head = engine_change(w)
    own, pub = keypair()
    w.receipt("engine", head, key=own)
    assert "engine: signature not valid" in w.check()
    path = w.receipt("engine", head)
    r = json.loads(path.read_text())
    r["evidence"] = ["nothing"]
    path.write_text(json.dumps(r))
    assert "engine: signature not valid" in w.check()
    # The candidate registers its own key: trust is read from the base, so the candidate's key is not trusted.
    trust = json.loads((w.repo / acc.TRUST).read_text())
    trust["keys"] = [{"name": "codex", "holder": "codex", "role": "reviewer", "public_key": pub}]
    w.write(acc.TRUST, json.dumps(trust))
    head = w.commit("swap the reviewer key")
    w.receipt("engine", head, key=own)
    w.receipt("governance", head, key=own)
    problems = w.check()
    assert "engine: signature not valid" in problems and "governance: signature not valid" in problems


# ---- the real policy and workflow ----------------------------------------------------------------------------------

POLICY = json.loads((ROOT / acc.SCOPES).read_text())
CRITICAL = ["scripts/acceptance.py", ".github/workflows/acceptance-bound.yml", "operations/acceptance/trust.json",
            "src/cfb_analytics/model.py", "src/cfb_analytics/pipeline.py", "src/cfb_analytics/predictions.py",
            "src/cfa_knowledge/catalog.py", "src/cfa_knowledge/intake.py", "src/cfb_analytics/postseason.py",
            "src/cfb_analytics/event_watcher.py", ".github/workflows/refresh-data.yml", "scripts/verify_protected_changes.py",
            "tests/test_protected_guard.py", ".github/workflows/tests.yml", "scripts/publish_refresh_snapshot.sh",
            "src/cfa_knowledge/publish.py", "scripts/commercial_gateway.py", "tests/conftest.py"]


def test_every_scope_pattern_matches_a_tracked_file_or_is_declared_pending():
    files = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
    pending = set(POLICY["pending_paths"]["patterns"])
    dead = [p for pats in POLICY["scopes"].values() for p in pats if p not in pending and not any(fnmatch.fnmatchcase(f, p) for f in files)]
    assert dead == []
    assert pending <= {p for pats in POLICY["scopes"].values() for p in pats}


def test_the_critical_paths_are_covered():
    pats = [p for pats in POLICY["scopes"].values() for p in pats]
    assert [f for f in CRITICAL if not any(fnmatch.fnmatchcase(f, p) for p in pats)] == []


def test_the_workflow_runs_only_the_trusted_base_and_never_executes_the_candidate():
    flow = yaml.safe_load((ROOT / ".github/workflows/acceptance-bound.yml").read_text())
    on = flow.get("on") or flow.get(True)
    assert "pull_request_target" in on and "pull_request" not in on
    assert flow["permissions"] == {"contents": "read", "pull-requests": "read"}
    steps = flow["jobs"]["acceptance-bound"]["steps"]
    checkouts = [s for s in steps if str(s.get("uses", "")).startswith("actions/checkout")]
    assert len(checkouts) == 1 and checkouts[0]["with"]["ref"] == "${{ steps.pr.outputs.base_ref }}"
    assert checkouts[0]["with"]["persist-credentials"] is False
    text = "\n".join(str(s.get("run", "")) for s in steps)
    assert "refs/candidate/" in text and "git checkout" not in text and "git worktree" not in text
    assert "secrets." not in (ROOT / ".github/workflows/acceptance-bound.yml").read_text()


def test_cryptography_is_a_dev_dependency_so_these_tests_never_skip():
    text = (ROOT / "pyproject.toml").read_text()
    assert "cryptography" in text.split("[project.optional-dependencies]", 1)[1]
