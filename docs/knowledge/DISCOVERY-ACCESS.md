# Discovery access: what is blocked, why, and the two ways to open it

Ninth pass, 2026-12-10 (updates the eighth-pass record below). Nothing here changes any setting.

## How V10 did public discovery, and why sessions cannot do the same

V10's public acquisition (AP, Coaches and CFP rankings; official announcement feeds) does not run in a Claude session. It
runs in GitHub Actions (`refresh-polls.yml`, `event-watcher.yml`) on GitHub-hosted runners, which have unrestricted outbound
network. Every request goes through `cfb_analytics.poll_sources.Fetcher`:

- reads each site's `robots.txt` first and refuses to fetch if it cannot be read or disallows the page;
- spaces requests to one site by its crawl delay (at least 3 seconds);
- identifies itself (`cfb-analytics-polls/1.0 (+repository URL)`), with a 30-second timeout and a 3 MB cap;
- commits only parsed results and evidence hashes; sources are listed in the source and permission registers.

A Claude session in this repository runs on the environment "College-Football-Analytics" (personal), whose network policy is
**limited**: package registries plus an allowlist (the site's own Pages host, CollegeFootballData, the odds API, Kalshi,
collegefootballplayoff.com, ncaa.com and conference sites). Reference and news hosts are not on it, so page reads fail
(`ENOTFOUND` or proxy 403). Web search still works and returns summaries. The session asked the environments service to
add hosts three times (eighth pass twice, ninth pass once with eight hosts); the service rejected each request. Only the
owner can change the allowlist.

So the limit is a configuration choice, not a permanent property. Two routes open it.

## Route A (recommended, two minutes): allow named hosts for sessions

1. In the Claude app, open this session's environment menu in the title bar and choose **Edit**.
2. Under **Network access**, keep "Allow package managers" ticked and add these exact hosts under **Allowed domains**:
   `en.wikipedia.org`, `www.ncaa.org`, `blogs.usafootball.com`, `www.usafootball.com`, `www.afca.com`,
   `www.footballstudyhall.com`, `www.xandolabs.com`, `www.espn.com`, `www.cbssports.com`, `www.nfl.com`.
   (Optional, for the pending citations: `iro.uiowa.edu`, see `LIBRARY-HOSTS.md`. `www.gutenberg.org` was declined and is
   not proposed again.)
3. Save. New and resumed sessions pick it up; no repository change is needed.
4. Documentation: https://code.claude.com/docs/en/cloud-environments#network-access

Effect: a session can read the pages its searches find, so entries can be marked `review: "page read"` and are no longer
capped at moderate confidence. This is person-paced reading during a session, not bulk or scheduled collection.

## Route B (owner decision): reuse V10's Fetcher in a dormant, approval-triggered workflow

This is the V10 pattern applied to expertise sources. **Tenth pass: the owner approved bounded nonproduction development;
it is built and dormant** (`PUBLIC-DISCOVERY-WORKFLOW.md`). Acquisition still needs host approvals, the repository variable
and an approved request.

- Trigger: an owner-committed approval record listing exact URLs (as `acquisition-request.json` does); never a schedule.
- Fetching: `poll_sources.Fetcher` unchanged (robots, crawl delay, user agent, caps); one request per listed page; no logins,
  no paywalls; hosts limited to those whose terms are recorded in `PERMISSION-REGISTER.md`.
- Output: titles, URLs, dates and the reviewer's own short summary in a discovery batch that must pass
  `discovery.check_batch` and owner review before merge. Raw pages are not committed.
- Cost: none (GitHub-hosted runner minutes on a public repository).

## What happens until either route is taken

Discovery continues through search summaries (moderate confidence at most, enforced in `discovery.py`). The ninth pass used
them to check the expertise departments: `data/knowledge/expertise/sources.json` lists 35 public sources, each recorded as
reviewed through a search summary. No entry claims a page was read.

---

## Eighth-pass record (kept)

Eighth pass, 2026-12-10. Nothing here changes any setting; it records the barrier and the owner's options.

## What works and what does not (measured in this pass)

| Route | Result | Evidence |
|---|---|---|
| Web search (session tool) | Works. Returns result titles, URLs and short summaries. | Runs r3 and r4 in `data/knowledge/public/discovery-runs.json`: 69 sources recorded, 32 entries. |
| Reading a page (session fetch tool, `curl` through the container proxy) | Blocked. Public reference and news hosts do not resolve (`ENOTFOUND`) or the proxy returns 403. | Run r2: 0 pages read; hosts listed there. |
| Changing the allowlist from the session | Rejected twice by the environments service. Not retried. | Run r2 `attempted_remedy`. |

Consequence, enforced in code: a source reviewed only through a search summary is recorded with `review: "search summary"`,
and an entry that rests only on such sources is capped at `moderate` confidence (`discovery.py`, `REVIEW_LEVELS`). Runs r3
and r4 are filed as "completed (search summaries only)". No entry claims a page was read.

## Owner steps (only if you want pages read in a session)

1. Open the session's environment menu in the title bar, then **Edit**.
2. Under **Network access**, either choose a broader level or add exact hosts under **Allowed domains**.
3. Smallest useful list for football expertise: `en.wikipedia.org`, `www.ncaa.org`, `www.footballstudyhall.com`,
   `www.cbssports.com`, `www.espn.com`. For the pending citations the single most valuable host is `iro.uiowa.edu`
   (see `LIBRARY-HOSTS.md`). `www.gutenberg.org` was declined and is not proposed again.
4. Documentation: https://code.claude.com/docs/en/cloud-environments#network-access

Allowing a host permits a person-paced page review in a session. It is not permission for bulk or scheduled collection.

## The GitHub Actions route (assessed, not built)

GitHub-hosted runners have unrestricted outbound network, and the repository already has the pieces a discovery workflow
would reuse: the approval-record trigger pattern and private snapshot store in `knowledge-team-acquisition.yml`, the
source and permission registers, and the batch checker in `discovery.py`.

It is **not used**, for three reasons:
- It would route around the network policy the owner chose for these sessions. The directive says not to bypass access
  restrictions.
- Public reachability is not permission. Automated collection needs each site's terms and robots rules read and
  recorded first (the same gate DR-5 applies to publisher channels).
- A workflow that runs without a person reviewing each page changes what "page read" means in the ledger.

If the owner wants it, the minimum safe form is a decision-register item with:
- an explicit host list, each with its terms reviewed and recorded in `PERMISSION-REGISTER.md`;
- robots rules honoured, one request per page, a low daily cap, no logins, no paywalls;
- only titles, URLs, dates and short summaries committed; raw pages kept private or discarded;
- output as a batch file that must still pass `discovery.check_batch` and owner review before merge;
- trigger by an approval record (as `acquisition-request.json` does), never on a schedule by default.

Until then: search summaries (moderate confidence at most) and the external citation requests (DR-7) remain the routes.
