import hashlib
import importlib.util
import json
import urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("mirror", ROOT / "scripts/cloudflare_mirror.py")
mirror = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mirror)

GH, CF = "https://gh.example/site/", "https://cf.example/"
LIVE = {"commit": "c2", "run_id": "200", "artifact": "github-pages-fast", "deployed_at": "2026-12-27T21:00:00+00:00"}
OLD = {"commit": "c1", "run_id": "100", "artifact": "github-pages", "deployed_at": "2026-12-27T20:00:00+00:00"}


def sites(monkeypatch, served):
    def get(url, attempt=""):
        if url not in served:
            raise urllib.error.HTTPError(url, 404, "nf", {}, None)
        body, headers = served[url]
        return body, headers
    monkeypatch.setattr(mirror, "get", get)


def test_plan_publishes_the_live_github_deployment_and_skips_when_cloudflare_matches(monkeypatch):
    sites(monkeypatch, {GH + "deploy-version.json": (json.dumps(LIVE).encode(), {}), CF + "deploy-version.json": (json.dumps(OLD).encode(), {}),
                        GH: (b"<html>new</html>", {}), CF: (b"<html>old</html>", {})})
    p = mirror.plan(GH, CF)
    assert (p["action"], p["run_id"], p["artifact"], p["rollback"], p["app_changed"]) == ("publish", "200", "github-pages-fast", False, True)
    sites(monkeypatch, {GH + "deploy-version.json": (json.dumps(LIVE).encode(), {}), CF + "deploy-version.json": (json.dumps(LIVE).encode(), {})})
    assert mirror.plan(GH, CF)["action"] == "current"


def test_plan_never_guesses_without_a_live_deployment_record_and_allows_named_rollback(monkeypatch):
    sites(monkeypatch, {})
    assert mirror.plan(GH, CF)["action"] == "skip"
    p = mirror.plan(GH, CF, force_run="100", force_artifact="github-pages")
    assert (p["action"], p["run_id"], p["rollback"]) == ("publish", "100", True)


def make_package(tmp_path, deploy):
    files = {"index.html": b"<html></html>", "season-report.json": b"{}", "sw.js": b"//", "deploy-version.json": json.dumps(deploy).encode()}
    for k, v in files.items():
        (tmp_path / "site" / k).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / "site" / k).write_bytes(v)
    sha = {k: hashlib.sha256(v).hexdigest() for k, v in files.items()} | {"_headers": "x", "_redirects": "y"}
    (tmp_path / "package-report.json").write_text(json.dumps({"sha256": sha}))
    return files


def served_copy(files, base, change=None):
    out = {base + k: (v, {"Cache-Control": "no-cache"}) for k, v in files.items()}
    out[base] = (files["index.html"], {"Cache-Control": "no-cache"})
    if change:
        out[base + change] = (b"different", {"Cache-Control": "no-cache"})
    return out


def test_verify_requires_byte_parity_headers_and_the_same_deployment_as_github(tmp_path, monkeypatch):
    files = make_package(tmp_path, LIVE)
    gh = {GH + "deploy-version.json": (json.dumps(LIVE).encode(), {})}
    sites(monkeypatch, served_copy(files, CF) | gh)
    r = mirror.verify(tmp_path, CF, GH, attempts=1, wait=0)
    assert r["status"] == "verified" and r["files_checked"] == 4 and r["matches_github"] is True
    sites(monkeypatch, served_copy(files, CF, change="season-report.json") | gh)
    r = mirror.verify(tmp_path, CF, GH, attempts=2, wait=0)
    assert r["status"] == "failed" and r["mismatched"] == ["season-report.json"] and r["attempts"] == 2
    cached = served_copy(files, CF) | gh
    cached[CF + "sw.js"] = (files["sw.js"], {"Cache-Control": "max-age=600"})
    sites(monkeypatch, cached)
    assert mirror.verify(tmp_path, CF, GH, attempts=1, wait=0)["bad_cache_headers"] == {"sw.js": "max-age=600"}


def test_verify_reports_superseded_when_github_moved_on_meanwhile(tmp_path, monkeypatch):
    files = make_package(tmp_path, OLD)
    sites(monkeypatch, served_copy(files, CF) | {GH + "deploy-version.json": (json.dumps(LIVE).encode(), {})})
    assert mirror.verify(tmp_path, CF, GH, attempts=3, wait=0)["status"] == "superseded"


def test_workflow_is_isolated_unscheduled_and_keeps_credentials_in_secrets():
    text = (ROOT / ".github/workflows/cloudflare-mirror.yml").read_text()
    assert "schedule:" not in text and "workflows: ['Build and publish analytics dashboard']" in text
    assert "permissions:\n  contents: read\n  actions: read" in text and "write" not in text.split("concurrency:")[0].split("permissions:")[1]
    assert "environment:" not in text and "github-pages\n" not in text.split("jobs:")[1].split("steps:")[0]
    assert "${{ secrets.CLOUDFLARE_API_TOKEN }}" in text and "${{ secrets.CLOUDFLARE_ACCOUNT_ID }}" in text
    # Inputs and outputs reach the shell only via env: no expression inside any run script.
    shell, indent = [], None
    for line in text.splitlines():
        stripped, depth = line.strip(), len(line) - len(line.lstrip())
        if indent is not None and stripped and depth <= indent:
            indent = None
        if indent is not None:
            shell.append(line)
        elif stripped.startswith("run:"):
            shell.append(stripped[4:])
            indent = depth if stripped in ("run: |", "run: >") else None
    assert len(shell) > 40 and not [line for line in shell if "${{" in line]
    config = (ROOT / "cloudflare/wrangler.jsonc").read_text()
    assert '"name": "cfb-analytics"' in config and "routes" not in config.replace("no routes", "")


def test_verify_rejects_redirects_and_a_root_that_does_not_serve_the_app(tmp_path, monkeypatch):
    # Run 52184739114: Cloudflare answered /offline.html with a 307 to /offline (same bytes), so the cached offline page
    # was a redirected response and the offline navigation failed. Byte parity alone missed it.
    files = make_package(tmp_path, LIVE)
    gh = {GH + "deploy-version.json": (json.dumps(LIVE).encode(), {})}
    redirected = served_copy(files, CF) | gh
    redirected[CF + "index.html"] = (files["index.html"], {"Cache-Control": "no-cache", "X-Mirror-Redirected-To": CF})
    sites(monkeypatch, redirected)
    r = mirror.verify(tmp_path, CF, GH, attempts=1, wait=0)
    assert r["status"] == "failed" and r["redirected"] == {"index.html": CF}
    no_root = served_copy(files, CF) | gh
    del no_root[CF]
    sites(monkeypatch, no_root)
    r = mirror.verify(tmp_path, CF, GH, attempts=1, wait=0)
    assert r["status"] == "failed" and r["root_serves_index"] is False


def test_cloudflare_serves_exact_paths_like_github_pages():
    config = (ROOT / "cloudflare/wrangler.jsonc").read_text()
    assert '"html_handling": "none"' in config and '"not_found_handling": "none"' in config
    pkg = importlib.util.spec_from_file_location("pkg", ROOT / "scripts/package_static_site.py")
    module = importlib.util.module_from_spec(pkg)
    pkg.loader.exec_module(module)
    assert module.REDIRECTS == "/ /index.html 200\n"


def test_verify_retries_propagation_even_when_github_moved_on(tmp_path, monkeypatch):
    # Run 52188905638: three just-changed files still served old bytes on the first pass while a newer GitHub Pages
    # deployment had already landed; verify gave up after one attempt. It must keep retrying until the files match.
    files = make_package(tmp_path, OLD)
    stale = served_copy(files, CF, change="season-report.json") | {GH + "deploy-version.json": (json.dumps(LIVE).encode(), {})}
    fresh = served_copy(files, CF) | {GH + "deploy-version.json": (json.dumps(LIVE).encode(), {})}
    passes = []

    def get(url, attempt=""):
        source = stale if len(passes) < 1 else fresh
        if url not in source:
            raise urllib.error.HTTPError(url, 404, "nf", {}, None)
        return source[url]
    monkeypatch.setattr(mirror, "get", get)
    monkeypatch.setattr(mirror.time, "sleep", lambda s: passes.append(s))
    r = mirror.verify(tmp_path, CF, GH, attempts=4, wait=1)
    assert r["status"] == "superseded" and r["attempts"] == 2 and r["mismatched"] == []
    # Files that never converge still fail, after every attempt.
    passes.clear()
    sites(monkeypatch, stale)
    monkeypatch.setattr(mirror.time, "sleep", lambda s: None)
    r = mirror.verify(tmp_path, CF, GH, attempts=3, wait=0)
    assert r["status"] == "failed" and r["attempts"] == 3
