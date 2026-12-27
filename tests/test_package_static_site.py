import importlib.util
import json
import zipfile
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("pkg", Path(__file__).resolve().parents[1] / "scripts/package_static_site.py")
pkg = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pkg)

SITE = {
    "index.html": b'<script type="module" src="./assets/index-AbCdEf12.js"></script><link href="./assets/index-ZyXw9876.css">',
    "assets/index-AbCdEf12.js": b'new URL("scenario.worker-Qwerty12.js",import.meta.url);fetch("season-report.json")',
    "assets/index-ZyXw9876.css": b"body{}",
    "assets/scenario.worker-Qwerty12.js": b"self.onmessage=()=>{}",
    "season-report.json": b'{"rankings":[]}',
    "deploy-version.json": b'{"commit":"abc"}',
    "sw.js": b"/* worker */",
    "secret-notes.json": b"{}",
}


@pytest.fixture
def fake(monkeypatch):
    monkeypatch.setattr(pkg, "tracked_public", lambda: ["sw.js", "secret-notes.json", "missing.json"])
    monkeypatch.setattr(pkg, "fetch", lambda base, path: SITE.get(path))


def test_mirrors_bundles_workers_and_data_with_index_at_zip_root(tmp_path, fake):
    report, zpath = pkg.package(tmp_path)
    names = set(zipfile.ZipFile(zpath).namelist())
    assert {"index.html", "_headers", "_redirects", "sw.js", "season-report.json", "assets/index-AbCdEf12.js",
            "assets/index-ZyXw9876.css", "assets/scenario.worker-Qwerty12.js"} <= names
    assert "secret-notes.json" not in names and "secret-notes.json" in report["refused_by_policy"]
    assert "missing.json" in report["skipped_not_served"] and report["source_commit"] == "abc"
    assert all(not n.startswith("site/") for n in names)
    assert json.loads((tmp_path / "package-report.json").read_text())["problems"] == []


def test_refuses_a_package_over_the_upload_limits(tmp_path, fake, monkeypatch):
    monkeypatch.setattr(pkg, "LIMITS", {"files": 3, "file_bytes": 25 * 1024 * 1024})
    with pytest.raises(SystemExit, match="upload limit"):
        pkg.package(tmp_path)
    assert not (tmp_path / "cfb-analytics-cloudflare-site.zip").exists()


def test_headers_keep_data_fresh_and_bundles_immutable():
    h = pkg.HEADERS
    assert "/assets/*\n  Cache-Control: public, max-age=31536000, immutable" in h
    for path in ("/*.json", "/sw.js", "/index.html", "/season-recaps/*", "/knowledge/*"):
        assert f"{path}\n  Cache-Control: no-cache" in h


def test_packages_an_unpacked_deployment_artifact_with_the_same_policy(tmp_path):
    art = tmp_path / "artifact"
    for path, body in SITE.items():
        (art / path).parent.mkdir(parents=True, exist_ok=True)
        (art / path).write_bytes(body)
    (art / ".nojekyll").write_bytes(b"")
    report, zpath = pkg.package(tmp_path / "out", from_dir=art)
    names = set(zipfile.ZipFile(zpath).namelist())
    assert names == (set(SITE) - {"secret-notes.json"}) | {"_headers", "_redirects"}
    assert set(report["refused_by_policy"]) == {".nojekyll", "secret-notes.json"}
    assert report["source_commit"] == "abc"
