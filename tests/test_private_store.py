"""B6: normalized CFBD responses move to the private store reversibly, every byte verified by hash."""
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("private_store", ROOT / "scripts/private_store.py")
ps = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ps)


@pytest.fixture
def repo(tmp_path, monkeypatch):
    acquired = tmp_path / "acquired"
    (acquired / "draft").mkdir(parents=True)
    (acquired / "games-2014.json").write_text('{"data": [1]}')
    (acquired / "draft" / "draft-2020.json").write_text('{"data": [2]}')
    monkeypatch.setattr(ps, "ACQUIRED", acquired)
    monkeypatch.setattr(ps, "MANIFEST", tmp_path / "manifest.json")
    ps.write_manifest(acquired, tmp_path / "manifest.json")
    return tmp_path


def test_copy_then_restore_reproduces_every_file(repo):
    store = repo / "store"
    assert ps.main(["copy", "--store", str(store)]) == 0
    original = ps.listing(repo / "acquired")
    for f in (repo / "acquired").rglob("*.json"):
        f.unlink()
    assert ps.main(["restore", "--store", str(store)]) == 0
    assert ps.listing(repo / "acquired") == original


def test_any_missing_altered_or_extra_file_fails(repo):
    store = repo / "store"
    ps.main(["copy", "--store", str(store)])
    (store / ps.FOLDER / "games-2014.json").write_text('{"data": [9]}')
    (store / ps.FOLDER / "extra.json").write_text("{}")
    (store / ps.FOLDER / "draft" / "draft-2020.json").unlink()
    found = ps.problems(store / ps.FOLDER)
    assert any("hash differs" in p for p in found) and any("missing" in p for p in found)
    assert any("not in the manifest" in p for p in found)
    assert ps.main(["restore", "--store", str(store)]) == 1        # never restores an unverified copy


def test_committed_manifest_matches_the_files_while_they_are_in_the_repository():
    manifest = json.loads((ROOT / "data/knowledge/acquired-manifest.json").read_text())
    assert manifest["count"] == len(manifest["files"]) == 81
    if (ROOT / "data/knowledge/acquired").exists():
        assert ps.problems(ROOT / "data/knowledge/acquired") == []


def test_migration_workflow_is_manual_and_verifies_before_any_removal():
    text = (ROOT / ".github/workflows/knowledge-private-migration.yml").read_text()
    trigger = text.split("\non:\n", 1)[1].split("\n\n", 1)[0]
    assert trigger.strip() == "workflow_dispatch:"                    # manual only: no schedule, push or pull_request
    assert "must be private" in text and "verify --dir" in text and "Catalogs identical" in text
    assert "defaults:\n  run:\n    shell: bash" in text              # pipefail: a failed copy or check fails the job
    assert '"fingerprint"' in text and "kb-without.json differ" in text   # content comparison with a negative control


def test_manifest_names_outside_the_folder_are_never_written(repo):
    manifest = json.loads((repo / "manifest.json").read_text())
    manifest["files"]["../escape.json"] = {"bytes": 2, "sha256": "0" * 64}
    (repo / "manifest.json").write_text(json.dumps(manifest))
    assert ps.main(["copy", "--store", str(repo / "store")]) == 1
    assert not (repo / "escape.json").exists() and not (repo / "store").exists()


def test_every_catalog_building_workflow_restores_a_verified_copy_once_the_public_one_is_gone():
    for name, count in (("records-room-stage2.yml", 3), ("knowledge-acceptance.yml", 2), ("tests.yml", 1),
                        ("refresh-data.yml", 1), ("dashboard.yml", 3)):
        text = (ROOT / ".github/workflows" / name).read_text()
        assert text.count("python scripts/private_store.py restore") == count, name


def test_every_full_suite_run_restores_the_private_copy_first():
    """A job that runs the whole pytest suite reads data/knowledge/acquired; it must restore it before pytest."""
    import re
    for path in sorted((ROOT / ".github/workflows").glob("*.yml")):
        jobs = re.split(r"\n  [A-Za-z0-9_-]+:\n", path.read_text())
        for job in jobs:
            full = re.search(r"pytest -q(\s+tests/?)?(\s+-[-\w]+(=\S+)?|\s+-k\s+\"[^\"]*\")*\s*($|\|)", job, re.M)
            if full:
                restore = job.find("python scripts/private_store.py restore")
                assert 0 <= restore < full.start(), f"{path.name}: full pytest without a prior private-store restore"


def test_normalized_acquisition_is_paused_until_the_store_is_versioned():
    for name in ("knowledge-team-acquisition.yml", "knowledge-draft-acquisition.yml"):
        text = (ROOT / ".github/workflows" / name).read_text()
        assert text.index("Normalized acquisition needs a versioned private store") < text.index("- name: Acquire")
