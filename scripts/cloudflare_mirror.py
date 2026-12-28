"""Automatic Cloudflare mirror of the live GitHub Pages site (.github/workflows/cloudflare-mirror.yml).

GitHub Pages stays the production site. After each dashboard deployment the mirror publishes, to Cloudflare, exactly
the deployment that is live on GitHub Pages (its own Pages artifact, so no rebuild and no second data collection),
then proves the two sites serve identical bytes.

    plan    --github URL --cloudflare URL [--force-run ID --force-artifact NAME]   -> GITHUB_OUTPUT: action, run_id, artifact
    package --artifact-dir DIR | --mirror-live URL  --out DIR                      -> DIR/site, DIR/package-report.json
    verify  --package DIR --cloudflare URL [--github URL]                          -> parity receipt (exit 1 on mismatch)

`plan` reads both sites' deploy-version.json. Cloudflare already serving the live deployment means nothing to do;
otherwise the live deployment's run and artifact name are what to publish. A rollback (workflow_dispatch) names an
earlier run and artifact and skips the live comparison. `verify` fetches every packaged file from Cloudflare and compares
SHA-256 hashes, checks the cache headers, and (unless rolling back) that Cloudflare and GitHub Pages report the same
deployment.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import package_static_site as packager  # noqa: E402

GITHUB = "https://landrumc16.github.io/College-Football-Analytics/"
CLOUDFLARE = "https://cfb-analytics.landrumc16.workers.dev/"
IDENTITY = ("commit", "run_id", "artifact", "deployed_at")
NO_CACHE = ("deploy-version.json", "season-report.json", "sw.js", "index.html")


def get(url, attempt=""):
    sep = "&" if "?" in url else "?"
    req = urllib.request.Request(f"{url}{sep}mirror={int(time.time())}{attempt}",
                                 headers={"Cache-Control": "no-cache", "User-Agent": "cfb-analytics-mirror"})
    with urllib.request.urlopen(req, timeout=60) as r:
        headers = dict(r.headers)
        if r.geturl().split("?")[0] != url.split("?")[0]:
            headers["X-Mirror-Redirected-To"] = r.geturl().split("?")[0]
        return r.read(), headers


def deployment(base):
    """The site's deploy-version.json, or None if it is missing or unreadable."""
    try:
        return json.loads(get(base + "deploy-version.json")[0])
    except (urllib.error.URLError, ValueError, OSError):
        return None


def same(a, b):
    return bool(a and b) and all(str(a.get(k)) == str(b.get(k)) for k in IDENTITY)


def plan(github, cloudflare, force_run=None, force_artifact=None):
    if force_run:
        return {"action": "publish", "run_id": str(force_run), "artifact": force_artifact or "github-pages",
                "reason": "rollback or manual publication of a named deployment", "rollback": True, "app_changed": True}
    live, mirror = deployment(github), deployment(cloudflare)
    if not live or not live.get("run_id") or not live.get("artifact"):
        return {"action": "skip", "reason": "GitHub Pages deploy-version.json is unavailable; nothing verifiable to mirror"}
    if same(live, mirror):
        return {"action": "current", "reason": "Cloudflare already serves the live deployment", "commit": live["commit"],
                "run_id": str(live["run_id"]), "artifact": live["artifact"]}
    return {"action": "publish", "run_id": str(live["run_id"]), "artifact": live["artifact"], "commit": live.get("commit"),
            "reason": "Cloudflare differs from the live GitHub Pages deployment", "rollback": False,
            "app_changed": page(github) != page(cloudflare),
            "cloudflare_was": {k: (mirror or {}).get(k) for k in IDENTITY}}


def page(base):
    """The application shell (index.html names the hashed bundles): differs only when the application changed."""
    try:
        return hashlib.sha256(get(base)[0]).hexdigest()
    except (urllib.error.URLError, OSError):
        return None


def head_meta(html, name):
    """content of <meta name=NAME> inside the document <head>, or None."""
    from html.parser import HTMLParser

    class Head(HTMLParser):
        def __init__(self):
            super().__init__()
            self.in_head, self.found = False, None

        def handle_starttag(self, tag, attrs):
            if tag == "head":
                self.in_head = True
            elif tag == "body":
                self.in_head = False
            elif tag == "meta" and self.in_head and dict(attrs).get("name") == name and self.found is None:
                self.found = dict(attrs).get("content")

        handle_startendtag = handle_starttag

        def handle_endtag(self, tag):
            if tag == "head":
                self.in_head = False

    parser = Head()
    parser.feed(html.decode("utf-8", "replace"))
    return parser.found


TEXT = {".html", ".js", ".css", ".json", ".webmanifest", ".txt", ".xml"}


def difference(packaged, served, limit=40):
    """A short unified diff of a mismatched text file (what the host changed), for the receipt."""
    import difflib
    split = lambda b: b.decode("utf-8", "replace").replace("><", ">\n<").splitlines()
    lines = list(difflib.unified_diff(split(packaged.read_bytes()), split(served), "packaged", "served", n=1, lineterm=""))
    return [line[:300] for line in lines[:limit]]


def verify(package_dir, cloudflare, github=None, attempts=6, wait=15, require_meta=None):
    package_dir = Path(package_dir)
    expected = json.loads((package_dir / "package-report.json").read_text())["sha256"]
    served = [p for p in expected if p not in ("_headers", "_redirects")]   # parsed by Cloudflare, never served
    result = {}
    for attempt in range(1, attempts + 1):
        mismatched, missing, redirected, differences = [], [], {}, {}
        for path in served:
            try:
                body, served_headers = get(cloudflare + path, f"-{attempt}")
            except urllib.error.HTTPError as error:
                missing.append(f"{path} ({error.code})")
                continue
            if served_headers.get("X-Mirror-Redirected-To"):
                # GitHub Pages serves every file at its exact path; a redirect breaks the offline page (run 52184739114).
                redirected[path] = served_headers["X-Mirror-Redirected-To"]
            if hashlib.sha256(body).hexdigest() != expected[path]:
                mismatched.append(path)
                if len(differences) < 3 and Path(path).suffix in TEXT:
                    differences[path] = difference(package_dir / "site" / path, body)
        headers = {}
        for path in NO_CACHE:
            try:
                headers[path] = get(cloudflare + path, f"-h{attempt}")[1].get("Cache-Control")
            except urllib.error.URLError as error:
                headers[path] = f"error {error}"
        bad_headers = {p: h for p, h in headers.items() if "no-cache" not in str(h)}
        mirror = deployment(cloudflare)
        packaged = json.loads((package_dir / "site" / "deploy-version.json").read_bytes())
        live = deployment(github) if github else None
        try:
            root = get(cloudflare, f"-r{attempt}")[0]
        except urllib.error.URLError:
            root = b""
        root_ok = root == (package_dir / "site" / "index.html").read_bytes()
        meta = {n: head_meta(root, n) for n in (require_meta or {})}
        meta_ok = all(meta[n] == c for n, c in (require_meta or {}).items())
        result = {"files_checked": len(served), "mismatched": mismatched, "differences": differences, "missing": missing,
                  "redirected": redirected,
                  "root_serves_index": root_ok, "required_meta": meta, "required_meta_present": meta_ok,
                  "cache_control": headers,
                  "bad_cache_headers": bad_headers, "cloudflare_deployment": mirror, "packaged_deployment": packaged,
                  "github_deployment": live, "attempts": attempt}
        result["matches_package"] = (not mismatched and not missing and not redirected and root_ok and meta_ok
                                     and same(mirror, packaged))
        result["matches_github"] = same(mirror, live) if github else None
        if result["matches_package"] and not bad_headers and result["matches_github"] is not False:
            result["status"] = "verified"
            return result
        if github and live and not same(live, packaged) and result["matches_package"] and not bad_headers:
            # GitHub Pages moved on while this ran: what was published is exact, and the next mirror run publishes the
            # newer deployment. Until the files match, keep retrying: just-changed files can take a moment to
            # propagate across Cloudflare (run 52188905638), and that is not a failure.
            result["status"] = "superseded"
            return result
        time.sleep(wait)
    result["status"] = "failed"
    return result


def write_output(values):
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a") as f:
            for k, v in values.items():
                if isinstance(v, (str, int, bool)):
                    f.write(f"{k}={str(v).lower() if isinstance(v, bool) else v}\n")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="command", required=True)
    p = sub.add_parser("plan")
    p.add_argument("--github", default=GITHUB)
    p.add_argument("--cloudflare", default=CLOUDFLARE)
    p.add_argument("--force-run")
    p.add_argument("--force-artifact")
    k = sub.add_parser("package")
    k.add_argument("--artifact-dir")
    k.add_argument("--mirror-live")
    k.add_argument("--out", required=True)
    v = sub.add_parser("verify")
    v.add_argument("--package", required=True)
    v.add_argument("--cloudflare", default=CLOUDFLARE)
    v.add_argument("--github")
    v.add_argument("--receipt", default="cloudflare-mirror-receipt.json")
    v.add_argument("--require-meta", action="append", default=[], metavar="NAME=CONTENT",
                   help="a <meta name=NAME content=CONTENT> the served page head must carry (repeatable)")
    a = ap.parse_args(argv)
    if a.command == "plan":
        result = plan(a.github, a.cloudflare, a.force_run, a.force_artifact or None)
        write_output(result)
    elif a.command == "package":
        if bool(a.artifact_dir) == bool(a.mirror_live):
            ap.error("give exactly one of --artifact-dir or --mirror-live")
        report, _ = packager.package(a.out, (a.mirror_live or packager.BASE).rstrip("/") + "/", a.artifact_dir)
        result = {k: v for k, v in report.items() if k != "sha256"}
        write_output({"site": str(Path(a.out) / "site"), "files": report["files"]})
    else:
        required = dict(item.split("=", 1) for item in a.require_meta)
        result = verify(a.package, a.cloudflare.rstrip("/") + "/", a.github and a.github.rstrip("/") + "/",
                        require_meta=required)
        Path(a.receipt).write_text(json.dumps(result, indent=1) + "\n")
        write_output({"status": result["status"]})
    print(json.dumps(result, indent=1))
    return 1 if a.command == "verify" and result["status"] == "failed" else 0


if __name__ == "__main__":
    sys.exit(main())
