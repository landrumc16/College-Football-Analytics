"""Intake from committed artifacts, backup, and the restore/rollback drill (CI also runs the drill on a separate runner).

Acceptance module, run explicitly (builds a catalog, beyond the default suite's time budget):

    CFB_TEST_LIMIT_SECONDS=300 PYTHONPATH=src python -m pytest -q tests/knowledge/drill_acceptance.py
"""
from __future__ import annotations

import json

import pytest

from cfa_knowledge import Catalog
from cfa_knowledge.drill import drill
from cfa_knowledge.importers import populate
from cfa_knowledge.intake import ARTIFACTS, run
from cfa_knowledge.recovery import backup


@pytest.fixture(scope="module")
def filed(tmp_path_factory):
    root = tmp_path_factory.mktemp("drill")
    catalog = Catalog(root / "kb" / "catalog.sqlite", root / "kb" / "objects")
    populate(catalog, history=False)
    result = run(catalog, ".", publish_dir=root / "generation")
    backup(catalog, root / "backup")
    return {"root": root, "catalog": catalog, "intake": result}


def test_intake_files_every_mechanism_and_publishes_a_verified_generation(filed):
    receipts = {r["mechanism"]: r for r in filed["intake"]["receipts"]}
    assert set(receipts) == set(ARTIFACTS)
    assert all("artifact_missing" not in r["outcomes"] for r in receipts.values())
    assert filed["intake"]["publication"]["verified_readback"]


def test_restore_republish_change_and_roll_back_from_the_backup(filed):
    root = filed["root"]
    report = drill(root / "backup", root / "work", expect=root / "generation")
    assert report["ok"], json.dumps({k: report[k] for k in ("restore", "change", "rollback")})[:2000]
    assert report["matches_original_generation"]  # the restored catalog republishes the original bytes
    assert report["change"]["visible"] and report["change"]["facts_changed"]
    assert report["rollback"]["identical_to_pre_change"] and report["rollback"]["generation_increased"]


def test_a_damaged_backup_is_refused(filed, tmp_path):
    import shutil
    damaged = tmp_path / "damaged"
    shutil.copytree(filed["root"] / "backup", damaged)
    obj = next(p for p in (damaged / "objects").rglob("*") if p.is_file())
    obj.write_bytes(obj.read_bytes() + b" ")
    with pytest.raises(ValueError, match="does not match"):
        drill(damaged, tmp_path / "work")
