"""The frozen scenario's fixtures are exactly the bytes their manifest names, taken from one commit on main."""
from __future__ import annotations

import hashlib
import json
import subprocess

import pytest
import scenario

MANIFEST = json.loads((scenario.FIXTURES / "MANIFEST.json").read_text())


def test_every_frozen_file_is_listed_and_unchanged():
    assert set(MANIFEST["files"]) == set(scenario.FROZEN)
    for rel, entry in MANIFEST["files"].items():
        raw = scenario.raw(rel)
        assert len(raw) == entry["bytes"] and hashlib.sha256(raw).hexdigest() == entry["sha256"], rel
        blob = subprocess.run(["git", "hash-object", "--stdin"], input=raw, capture_output=True, check=True).stdout.decode().strip()
        assert blob == entry["git_blob"], rel


def test_the_fixtures_are_the_source_commit_when_its_history_is_available():
    commit = MANIFEST["source_commit"]
    have = subprocess.run(["git", "cat-file", "-e", f"{commit}^{{commit}}"], cwd=scenario.ROOT, capture_output=True).returncode == 0
    if not have:
        pytest.skip("source commit not in this (shallow) checkout; the byte and blob checks still bind the fixtures")
    for rel, entry in MANIFEST["files"].items():
        at = subprocess.run(["git", "rev-parse", f"{commit}:{rel}"], cwd=scenario.ROOT, capture_output=True, text=True).stdout.strip()
        assert at == entry["git_blob"], rel
