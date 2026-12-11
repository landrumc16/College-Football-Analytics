# Approved public discovery workflow (DR-11, dormant)

Tenth pass, 2026-12-10. Built and tested. **Not enabled. Nothing has been fetched.**

## What it does

| Step | What happens | Code |
|---|---|---|
| 1. Gaps | Builds the agenda: coverage gaps, library concepts without public support, untested principles, open V10 agenda items | `discovery.agenda` |
| 2. Request | The owner commits `data/knowledge/public/discovery-request.json`, naming pages and the gap each serves | — |
| 3. Checks | Each page is checked before any request: https, approved host, permitted path, no query strings, no person-level pages, caps | `public_discovery.plan` |
| 4. Fetch | V10's `poll_sources.Fetcher`, unchanged: robots.txt first, ≥3 s per site, identifying user agent, 30 s timeout, 3 MB cap | `poll_sources.Fetcher` |
| 5. Reference | Keeps title, description, dates, headings, length and SHA-256. **Page text is discarded** | `public_discovery.reference` |
| 6. Validation | Flags empty, error, login and paywall pages and long quotations | `public_discovery.validate` |
| 7. Filing | Run receipt plus research-queue items in the catalog | `public_discovery.file_candidates` |
| 8. Connection | Links each reference to library concepts, FBS programs and its gap | `public_discovery.connect` |
| 9. Opportunities | "Review this page for gap X" items, plus "gap still open" items for pages that failed | `public_discovery.opportunities` |

A retrieved page never becomes knowledge on its own. A reviewer writes any entry in our own words and chooses its status. The entry then goes through a discovery batch, which must pass `discovery.check_batch`.

## Three gates, all closed today

1. The repository variable `PUBLIC_DISCOVERY_ENABLED` must be `true`. Nothing in the repository sets it, and a test checks this.
2. The approval record must have `approved: true`, `approved_by` and `approved_at`. The committed record is unapproved, with one illustrative page.
3. Each page's host must be `approved` in `data/knowledge/public/discovery-sources.json`, with `terms_reviewed` and `approved_by`. Every host is currently `proposed` or `excluded`.

The workflow (`.github/workflows/knowledge-public-discovery.yml`) runs only on a push of the approval record to a `foundation/**` branch, with the job conditioned on the variable. It has no schedule, no manual trigger and uses no secrets. It runs on GitHub-hosted runners at no cost, because the repository is public.

This route is separate from session network settings. It does not change or work around the development environment's restrictions: sessions still cannot read these hosts.

## Proposed source list (for owner review)

| Host | Publisher | Offers | Status |
|---|---|---|---|
| en.wikipedia.org (`/wiki/`) | Wikipedia | Concept, scheme and program history | proposed. Text is CC BY-SA; facts restated, no text copied |
| www.ncaa.org (`/sports/`, `/news/`) | NCAA | Rule history, official records context | proposed. Terms unread from here; NCAA.com is a different site and restricts reuse |
| www.usafootball.com, blogs.usafootball.com | USA Football | Position fundamentals, coaching education | proposed |
| www.afca.com (`/news/`, `/articles/`) | AFCA | Public coaching articles; members-only content excluded | proposed |
| www.footballstudyhall.com | Football Study Hall | Public analytical essays | proposed |
| www.xandolabs.com | X&O Labs | Free scheme explanations only | proposed |
| www.espn.com | ESPN | Interviews | **excluded**: not for automated retrieval |
| www.cbssports.com | CBS Sports | News | **excluded**: terms bar republishing (same decision as `CBS_POLLS_AUTHORIZED`) |
| www.sports-reference.com | Sports Reference | Records | **excluded**: permission register says do not acquire |
| www.gutenberg.org | — | — | not used (owner decision) |

## Access requirements

- **Owner reads each proposed host's terms.** The terms pages are unreachable from this environment, so none is verified. For each host the owner sets `status: approved`, `terms_reviewed` and `approved_by`.
- **Owner sets `PUBLIC_DISCOVERY_ENABLED=true`.** This is a repository variable, set in GitHub under Settings → Secrets and variables → Actions → Variables.
- **Owner commits an approved request** listing pages and their gaps.
- Nothing is paid, and no API key, login or personal data is involved.

## Safeguards (enforced in code and tested in `tests/knowledge/test_public_discovery.py`)

- **Trigger:** runs only on an owner-committed approval record and the repository variable; never on a schedule.
- **Hosts and paths:** only hosts the owner marked approved after reading their terms, and only their listed path prefixes.
- **robots.txt:** read before the first request to a site. An unreadable or disallowing robots.txt stops that page.
- **Rate:** at least 3 seconds, or the site's crawl delay, between requests to one site; one request per page; no retries.
- **Caps:** at most 25 pages per run and 10 per host.
- **Access:** https only; no logins, cookies, paywalls, forms, search pages or API keys.
- **Content kept:** page text is discarded. Only title, description, dates, headings, length and a SHA-256 are kept.
- **No person-level records:** player, recruit and roster pages are refused by path.
- **Review:** nothing becomes knowledge until a reviewer writes it in our own words and the batch passes `discovery.check_batch`.
