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
