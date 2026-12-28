# Cloudflare parallel hosting proof (owner authorization, 2026-12-27)

A zero-cost second copy of the public website on Cloudflare Workers static assets: worker `cfb-analytics`,
https://cfb-analytics.landrumc16.workers.dev. The owner made the first deployment manually on 2026-12-27; it is now
published automatically after every GitHub Pages deployment. GitHub Pages remains the production site; no production
traffic is redirected and the Pages deployment, its workflows and its permissions are unchanged.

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

## Automatic publication (`.github/workflows/cloudflare-mirror.yml`)

**Trigger.** It runs after every completed, successful run of *Build and publish analytics dashboard*, and on demand.
It is not scheduled.

**Steps.**
1. **plan:** read both sites' `deploy-version.json`. If Cloudflare already serves the deployment that is live on GitHub
   Pages, stop.
2. **retrieve:** download that deployment's own Pages artifact (`github-pages` or `github-pages-fast`). That is the exact
   validated bytes, with no rebuild and no second data collection. If the artifact has expired (7-day retention),
   mirror the live GitHub Pages files instead.
3. **package:** the public-file policy, `_headers`, the root rewrite in `_redirects` and the upload limits, as above.
4. **publish:** `wrangler deploy` (pinned version) with `cloudflare/wrangler.jsonc`. The Worker is assets only: no code,
   bindings, routes or custom domains.
5. **verify:**
   - every served file's SHA-256 hash matches the package, at its exact path with no redirect;
   - the site root serves `index.html`;
   - data, the page and the service worker carry `no-cache`;
   - Cloudflare reports the same deployment as GitHub Pages.

   The check retries for propagation. If GitHub Pages moved on meanwhile, the run reports `superseded` and the next
   run publishes the newer deployment.
6. **browser:** when the application changed (or on manual runs), run the live journeys against Cloudflare:
   - `mobile-smoke.mjs`: five widths, predictions, research, My Teams personalization, and Android PWA install,
     update, offline and recovery;
   - `season-recap.mjs`;
   - `table-usability.mjs`.

   Data-only refreshes rely on the byte-parity check, because GitHub Pages already verified those exact bytes in the
   browser.
7. **receipt:** the `cloudflare-mirror-receipt` artifact (plan, parity report, package report, screenshots) and a job
   summary.

**Isolation.**
- It is a separate workflow with a read-only token (`contents: read`, `actions: read`) and no Pages environment.
- A Cloudflare failure cannot delay, fail or change a GitHub Pages deployment. It cannot change the dashboard run's
  result or the freshness monitor's view.
- Runs are serialized (`concurrency: cloudflare-mirror`, never cancelled mid-upload).
- The weekly review lists it as *Cloudflare parallel site*. A latest run that failed is reported for attention.

**Without credentials.** If the secrets are missing, every run still plans, packages and runs a wrangler dry run, then
reports that credentials are not configured. Nothing is published, and the run does not fail.

## Commercial domain (2026-12-28)

**Setup.** `collegefbanalytics.com` is attached to the `cfb-analytics` Worker in the Cloudflare dashboard. It stays
attached through automatic deployments: `wrangler deploy` changes routes or custom domains only when the config
declares them, and `cloudflare/wrangler.jsonc` declares none (tested). Do not add `routes` to that file; it would
require zone permissions on the token and would hand the domain's routing to the config.

**Checks on every publication.** The mirror verifies the commercial domain exactly like workers.dev:
- byte parity, no redirects, root, cache headers and deployment identity;
- the AdSense ownership tag in the page head.

The live browser journeys now run on the commercial domain. Override the address with the repository variable
`COMMERCIAL_SITE_URL`. Commercial readiness: `docs/COMMERCIAL-READINESS.md`.

**Host-side changes.** When files mismatch, the parity receipt now records a short diff of each changed text file.
That is how the Cloudflare Web Analytics beacon injected into the commercial domain's HTML was identified (blocker B5
in `docs/COMMERCIAL-READINESS.md`). Fix it in the Cloudflare dashboard: turn off Web Analytics automatic injection for
the site. Never allow-list it in the parity check.

The live journeys run whenever the publish step succeeded, even if parity failed. A parity failure still fails the run.

## Owner setup (one time, free)

**1. Create the API token** in the Cloudflare dashboard: **My Profile → API Tokens → Create Token → Create Custom Token**.
   - Name: `cfb-analytics GitHub mirror`.
   - Permissions: one row, **Account → Workers Scripts → Edit**. This is the only permission the mirror needs: it
     uploads static assets, updates the `cfb-analytics` script and keeps its workers.dev address enabled. Add no zone,
     DNS, billing, user or other permissions.
   - Account Resources: **Include → (your account)**.
   - Leave the optional IP filtering and TTL empty, then **Continue to summary → Create Token**, and copy the token.
     Cloudflare shows it once.

**2. Find the account ID:** **Workers & Pages → Overview**. It is shown in the right column ("Account ID"); it is also
   the long hexadecimal part of the dashboard URL.

**3. Add both values in GitHub** (repository **Settings → Secrets and variables → Actions → New repository secret**):
   - `CLOUDFLARE_API_TOKEN`: the token.
   - `CLOUDFLARE_ACCOUNT_ID`: the account ID.

   Secrets are encrypted and masked in logs, and never committed. No GitHub permission or integration is added.

**4. Optional variable:** if the Worker's address ever changes, add the repository variable `CLOUDFLARE_SITE_URL`
   (Variables tab).

**5. Run it.** It runs automatically after the next deployment, or run it now: **Actions → Mirror the published site
   to Cloudflare → Run workflow**.

The permission list was derived from the endpoints wrangler 4.177 calls for an assets-only deploy with
`CLOUDFLARE_ACCOUNT_ID` set (assets upload session, asset upload, script upload, workers.dev subdomain). If Cloudflare
ever refuses one of these, the run log names the refused request; add only the permission it names.

## Rollback and recovery

- **The Cloudflare copy shows a bad deployment:**
  - Cloudflare dashboard → **Workers & Pages → cfb-analytics → Deployments**: choose an earlier version, then
    **Rollback**. This takes effect immediately and needs no GitHub run.
  - Or **Actions → Mirror the published site to Cloudflare → Run workflow** with `source_run_id` set to an earlier
    dashboard run and `source_artifact` set to `github-pages` or `github-pages-fast`. Pages artifacts are kept 7 days.
  - The next normal deployment returns Cloudflare to whatever is live on GitHub Pages.
- **GitHub Pages is rolled back** (dashboard `rollback_application_run`): the mirror follows automatically, because it
  always publishes what GitHub Pages serves.
- **Mirror runs keep failing:** the GitHub Pages production site is unaffected. Read the run's summary and receipt:
  - credentials: rotate the token and update the secret;
  - parity mismatch: retry the run; if it persists, roll back as above;
  - a wrangler change: the version is pinned in the workflow.

  To pause the mirror, disable the workflow (**Actions → Mirror the published site to Cloudflare → ⋯ → Disable
  workflow**). Do not delete it.
- **Revoke access:** delete the token in Cloudflare (My Profile → API Tokens) and remove the two GitHub secrets. The
  copy already published stays as it was.
- **Retire the copy:** Cloudflare → cfb-analytics → Settings → Delete. GitHub Pages is unaffected.

## Incident: offline page failed on Cloudflare (run 52184739114, 2026-12-27)

**Symptom.** File parity passed, and browser navigation passed at all five widths. Then the Android PWA offline step
failed at `mobile-smoke.mjs:652` with `page.reload: net::ERR_FAILED`.

**Root cause.** The Worker used Cloudflare's default `html_handling: auto-trailing-slash`. Under that setting
`/offline.html` answers with a 307 redirect to `/offline`, and `/index.html` redirects to `/`; GitHub Pages serves
both files directly. The service worker caches `offline.html` at install, so it stored a *redirected* response.
Browsers refuse a redirected response for a page navigation, so the offline fallback failed. Byte parity did not notice
because the redirect target serves the same bytes.

**Correction** (hosting configuration only; the application and tests are unchanged):
- `cloudflare/wrangler.jsonc` uses `html_handling: "none"`, so every file is served at its exact path, as on GitHub
  Pages.
- The package adds a `_redirects` rewrite `/ /index.html 200` for the site root. A missing file is still a 404.
- The parity check now fails on any redirect and on a root that does not serve `index.html`. A recurrence is caught
  before the browser stage.

**Evidence.**
- **Reproduction:** `STATIC_SITE=<package> CLOUDFLARE_DEV=<wrangler> node web/tests/mobile-smoke.mjs` runs the
  journeys under Cloudflare's own asset handling (`wrangler dev`). It reproduced the exact failure with the old
  configuration and passes with the new one.

**Follow-up (run 52188905638).** The first automatic run after the fix published correctly. On its first parity pass,
three just-changed files still served the previous bytes, which looks like propagation across Cloudflare. A newer GitHub
Pages deployment had also landed meanwhile. `verify` treated that combination as final after one attempt. It now keeps
retrying until the files match, and reports `superseded` only once Cloudflare exactly serves what was published.
Files that never converge still fail.

**Note for an app installed earlier.** An app installed from the Cloudflare copy before the fix keeps the redirected
offline page until the service worker's shell cache next changes, at the next application release. Clearing the site's
data or reinstalling fixes it sooner. GitHub Pages installs were never affected.

## Behaviour on the Cloudflare copy

- **Freshness:** it follows GitHub Pages within one mirror run, typically a few minutes after each deployment. During
  rapid game-day publication it may trail by a run. The freshness warnings, timestamps and Data status shown are the
  same files as on GitHub Pages.
- **Analytics:** unchanged consent prompt and privacy behaviour. Visits on any host other than
  `landrumc16.github.io/College-Football-Analytics/` are tagged as test traffic, so the proof never mixes with
  production analytics.
- **No advertising code.** No AdSense or other advertising code is included.

## Verification

- **Mirror:** `tests/test_cloudflare_mirror.py` covers the plan, rollback, byte parity, cache headers, the superseded case
  and workflow isolation. A local end-to-end rehearsal ran plan → package → wrangler dry run → publish to the local
  host → parity: 333 of 333 files identical to live GitHub Pages; a tampered file was detected. `season-recap.mjs` and
  `table-usability.mjs` also run in `DASHBOARD_URL` mode against a published site.

- **Unit tests:** `tests/test_package_static_site.py` (discovery, the exclusion policy, the zip layout, the limits).
- **Hosting-portability host:** `scripts/static_host.py` stands in for Cloudflare. It serves the package at `/`,
  applies `_headers`, sends correct content types, and serves index.html for unknown paths.
- **Journeys:** `STATIC_SITE=<package site folder> node web/tests/mobile-smoke.mjs` runs the production journeys
  against that host: five widths, plus Android PWA install, update, offline and recovery.
