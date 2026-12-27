# Cloudflare parallel hosting proof (owner authorization, 2026-12-27)

A zero-cost second copy of the public website on Cloudflare Workers & Pages, uploaded manually by the owner. GitHub
Pages remains the production site; nothing here changes it, its workflows, or any permissions.

## How the package is made

`python scripts/package_static_site.py --out DIR` mirrors the files the live GitHub Pages site serves and writes
`DIR/cfb-analytics-cloudflare-site.zip` (index.html at the zip root) and `DIR/package-report.json`.

- **No rebuild.** The deployed site is the tested output of `dashboard.yml`, including its staged reports, evidence
  packets, monitoring status and the analytics public token held in GitHub's secret store. The Vite build uses a relative
  base (`base: './'`); the page, scripts, data requests, service worker scope and web manifest are all relative. So the
  deployed bytes run unchanged at the root of another host, and no GitHub Pages path needed correcting.
- **Only public files.** The package holds only files the public site already serves. Discovery: tracked `web/public`
  files, the deploy workflow's generated files, and a crawl of bundled assets (including workers named relative to
  `assets/`). A path that isn't served is skipped and listed. A policy filter refuses hidden, underscore-prefixed or
  secret-looking names and unexpected file types.
- **Cache headers.** Cloudflare `_headers`: hashed bundles are immutable; the page, the service worker and all data
  revalidate on every visit.
- **Upload limits.** The package is checked against the dashboard upload limits (1,000 files, 25 MiB per file) and is
  refused if over. Wrangler, not used here, allows 20,000 files.

## Behaviour on the Cloudflare copy

- **Snapshot:** it is a copy of the site as of the packaged deployment (`source_commit` in the report). Scores and
  forecasts on it do not update until a new package is uploaded. No scheduled workflow publishes there.
- **Analytics:** unchanged consent prompt and privacy behaviour. Visits on any host other than
  `landrumc16.github.io/College-Football-Analytics/` are tagged as test traffic, so the proof never mixes with
  production analytics.
- **No advertising code.** No AdSense or other advertising code is included.

## Verification

- **Unit tests:** `tests/test_package_static_site.py` (discovery, the exclusion policy, the zip layout, the limits).
- **Hosting-portability host:** `scripts/static_host.py` stands in for Cloudflare. It serves the package at `/`,
  applies `_headers`, sends correct content types, and serves index.html for unknown paths.
- **Journeys:** `STATIC_SITE=<package site folder> node web/tests/mobile-smoke.mjs` runs the production journeys
  against that host: five widths, plus Android PWA install, update, offline and recovery.
