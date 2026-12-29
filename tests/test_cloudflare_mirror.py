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


TAG = '<meta name="google-adsense-account" content="ca-pub-2940814737914585"/>'


def test_adsense_verification_tag_is_in_the_built_page_head_only_as_a_meta_tag():
    html = (ROOT / "web/index.html").read_text()
    head = html.split("<head>", 1)[1].split("</head>", 1)[0]
    assert html.count(TAG) == 1 and TAG in head
    assert mirror.head_meta(html.encode(), "google-adsense-account") == "ca-pub-2940814737914585"
    # Ownership verification only: no advertising script or ad markup anywhere in the shell or the application.
    sources = [html] + [p.read_text() for p in (ROOT / "web/src").rglob("*.ts*")]
    for banned in ("adsbygoogle", "pagead2.googlesyndication.com", "googletagservices", "data-ad-client", "data-ad-slot"):
        assert not any(banned in s for s in sources), banned


def test_head_meta_ignores_a_tag_outside_the_head():
    assert mirror.head_meta(b'<html><head><title>x</title></head><body><meta name="google-adsense-account" content="ca-pub-1"></body></html>', "google-adsense-account") is None
    assert mirror.head_meta(b'<html><head><meta name="google-adsense-account" content="ca-pub-1"></head></html>', "google-adsense-account") == "ca-pub-1"


def test_verify_fails_when_the_served_page_lacks_the_required_meta(tmp_path, monkeypatch):
    files = make_package(tmp_path, LIVE)
    sites(monkeypatch, served_copy(files, CF) | {GH + "deploy-version.json": (json.dumps(LIVE).encode(), {})})
    r = mirror.verify(tmp_path, CF, GH, attempts=1, wait=0, require_meta={"google-adsense-account": "ca-pub-2940814737914585"})
    assert r["status"] == "failed" and r["required_meta_present"] is False


def test_automatic_deploys_leave_the_dashboard_custom_domain_alone_and_check_both_addresses():
    config = (ROOT / "cloudflare/wrangler.jsonc").read_text()
    code = "\n".join(line.split("//")[0] for line in config.splitlines())
    # wrangler deploy changes routes or custom domains only when the config declares them (wrangler 4.177 source).
    assert '"routes"' not in code and '"route"' not in code and "custom_domain" not in code
    text = (ROOT / ".github/workflows/cloudflare-mirror.yml").read_text()
    assert "COMMERCIAL_SITE: ${{ vars.COMMERCIAL_SITE_URL || 'https://collegefbanalytics.com/' }}" in text
    assert text.count('--require-meta "$ADSENSE_META"') == 2 and 'DASHBOARD_URL: ${{ env.COMMERCIAL_SITE }}' in text


def test_verify_records_what_a_host_changed_in_a_mismatched_page(tmp_path, monkeypatch):
    files = make_package(tmp_path, LIVE)
    served = served_copy(files, CF) | {GH + "deploy-version.json": (json.dumps(LIVE).encode(), {})}
    served[CF + "index.html"] = (b"<html><script src='/injected.js'></script></html>", {"Cache-Control": "no-cache"})
    sites(monkeypatch, served)
    r = mirror.verify(tmp_path, CF, GH, attempts=1, wait=0)
    assert r["status"] == "failed" and any("injected.js" in line for line in r["differences"]["index.html"])


def test_search_readiness_metadata_robots_and_sitemap():
    import xml.etree.ElementTree as ET
    head = (ROOT / "web/index.html").read_text().split("</head>")[0]
    assert head.count('<link rel="canonical" href="https://collegefbanalytics.com/"/>') == 1
    assert head.count('<meta name="description"') == 1 and 'property="og:url" content="https://collegefbanalytics.com/"' in head
    robots = (ROOT / "web/public/robots.txt").read_text()
    assert "Disallow: /\n" not in robots and "Sitemap: https://collegefbanalytics.com/sitemap.xml" in robots
    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    locs = [e.text for e in ET.parse(ROOT / "web/public/sitemap.xml").getroot().findall("s:url/s:loc", ns)]
    assert locs and locs[0] == "https://collegefbanalytics.com/" and all(l.startswith("https://collegefbanalytics.com/") for l in locs)
    for loc in locs[1:]:
        assert (ROOT / "web/public" / loc.removeprefix("https://collegefbanalytics.com/")).exists(), loc
    spec = importlib.util.spec_from_file_location("pkg_search", ROOT / "scripts/package_static_site.py")
    pkg = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pkg)
    assert pkg.allowed("sitemap.xml") and pkg.allowed("robots.txt")


def test_contact_page():
    import re
    contact = (ROOT / "web/public/contact.html").read_text()
    emails = set(re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[a-z]{2,}", contact))
    assert emails == {"contact@collegefbanalytics.com"}, emails     # never the owner's personal address
    assert 'href="mailto:contact@collegefbanalytics.com"' in contact
    assert "Data provided by <a href=\"https://collegefootballdata.com\">CollegeFootballData.com</a>" in contact
    assert "SportsDataverse</a> (sportsdataverse.org), CC BY 4.0" in contact
    assert "<script" not in contact and "adsbygoogle" not in contact
    for href in re.findall(r'href="\./([^"#]*)"', contact):           # every local link resolves
        assert href == "" or (ROOT / "web/public" / href).exists(), href
    assert 'href="./contact.html"' in (ROOT / "web/src/AnalyticsPrivacy.tsx").read_text()


def test_privacy_page():
    privacy = (ROOT / "web/public/privacy.html").read_text()
    contact = (ROOT / "web/public/contact.html").read_text()
    # AdSense-required disclosures and the site's real practices.
    for phrase in ("Third-party vendors, including Google, use cookies", "adssettings.google.com", "aboutads.info",
                   "policies.google.com/technologies/partner-sites", "Global Privacy Control", "not directed at children",
                   "PostHog", "Cloudflare", "non-personalized", "Team Briefing", "Cloudflare\nEmail Routing",
                   "delete it on request", "Your choices", "Measurement IDs, only if you allow measurement",
                   "Do not sell or share my personal information"):
        assert phrase in privacy, phrase
    import re
    emails = set(re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[a-z]{2,}", privacy + contact))
    assert emails == {"contact@collegefbanalytics.com"}, emails
    assert "Data provided by <a href=\"https://collegefootballdata.com\">CollegeFootballData.com</a>" in contact
    assert "SportsDataverse</a> (sportsdataverse.org), CC BY 4.0" in contact
    for page in (privacy, contact):
        assert "adsbygoogle" not in page and "googlesyndication" not in page and "<script" not in page
    panel = (ROOT / "web/src/AnalyticsPrivacy.tsx").read_text()
    assert 'href="./privacy.html"' in panel and 'href="./contact.html"' in panel
