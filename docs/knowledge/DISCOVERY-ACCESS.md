# Discovery access: what is blocked, what the owner can change, and the Actions route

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
