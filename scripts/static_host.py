#!/usr/bin/env python3
"""Hosting-portability check: a local stand-in for Cloudflare static assets. python scripts/static_host.py SITE PORT

Serves SITE at '/', applies _headers rules, correct MIME types,
index.html for unknown paths (Cloudflare's single-page-application default when no 404.html exists)."""
import fnmatch, http.server, mimetypes, sys
from pathlib import Path
SITE = Path(sys.argv[1]).resolve(); PORT = int(sys.argv[2])
mimetypes.add_type('application/manifest+json', '.webmanifest'); mimetypes.add_type('text/javascript', '.js')
rules, cur = [], None
for line in (SITE / '_headers').read_text().splitlines():
    if not line.strip() or line.startswith('#'): continue
    if not line.startswith(' '): cur = (line.strip(), []); rules.append(cur)
    else: k, v = line.strip().split(':', 1); cur[1].append((k.strip(), v.strip()))
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k): super().__init__(*a, directory=str(SITE), **k)
    def log_message(self, *a): pass
    def send_head(self):
        path = self.path.split('?')[0]
        f = SITE / path.lstrip('/')
        if path != '/' and not f.exists() or path.endswith('/_headers'):
            self.path = '/index.html'
        return super().send_head()
    def end_headers(self):
        path = self.path.split('?')[0]
        for pattern, hs in rules:
            if fnmatch.fnmatch(path, pattern) or pattern == path:
                for k, v in hs: self.send_header(k, v)
        super().end_headers()
http.server.ThreadingHTTPServer(('127.0.0.1', PORT), H).serve_forever()
