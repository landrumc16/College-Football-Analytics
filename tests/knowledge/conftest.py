"""Shared Records Room fixtures: the current-season catalog is built once per test session and copied per module.

Building it (populate, history=False) takes about 17 s; several modules only need their own isolated copy of it.
"""
from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from cfa_knowledge import Catalog
from cfa_knowledge.importers import populate


@pytest.fixture(scope="session")
def populated_root(tmp_path_factory):
    root = tmp_path_factory.mktemp("populated")
    catalog = Catalog(root / "catalog.sqlite", root / "objects", durable=False)
    populate(catalog, history=False)
    return root


def catalog_copy(source_root: Path, target: Path) -> Catalog:
    """An independent copy of a catalog directory (the database with any journal files, and its object store)."""
    target.mkdir(parents=True, exist_ok=True)
    for name in ("catalog.sqlite", "catalog.sqlite-wal", "catalog.sqlite-shm"):
        if (source_root / name).exists():
            shutil.copy2(source_root / name, target / name)
    shutil.copytree(source_root / "objects", target / "objects")
    return Catalog(target / "catalog.sqlite", target / "objects", durable=False)


@pytest.fixture(scope="session")
def scenario_root(tmp_path_factory):
    """The frozen December 31, 2026 postseason inputs (tests/scenario.py), as the importer's CFA_OVERLAY directory."""
    import scenario
    return scenario.frozen_dir(tmp_path_factory.mktemp("scenario"))


@pytest.fixture(scope="session")
def scenario_populated_root(tmp_path_factory, scenario_root):
    """The current-season catalog built from the frozen scenario, for tests that describe that moment of the season."""
    import os
    root = tmp_path_factory.mktemp("scenario-populated")
    previous = os.environ.get("CFA_OVERLAY")
    os.environ["CFA_OVERLAY"] = str(scenario_root)
    try:
        populate(Catalog(root / "catalog.sqlite", root / "objects", durable=False), history=False)
    finally:
        if previous is None:
            os.environ.pop("CFA_OVERLAY")
        else:
            os.environ["CFA_OVERLAY"] = previous
    return root
