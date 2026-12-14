# Research operations inventory (2026-12-14)

What was genuinely automated before this change, what needed a person, and what was added. Scheduled data
processing is listed separately from research that requires reasoning.

| Responsibility | Before | Now |
|---|---|---|
| Data refresh, polls, game results, freshness alerts | Automated (GitHub Actions: refresh-data, refresh-polls, event-watcher) | Unchanged |
| Re-running registered studies | Automated weekly (v10-research.yml, `lab.runner check`); has run once (2026-12-10) | Unchanged |
| Exploratory agenda | Automated, but only fixed executors over fixed features (`lab/agenda.py`). This is data processing, not reasoning: it cannot form a new kind of question, read a document or judge evidence | Unchanged; kept as the deterministic layer |
| Identifying gaps and forming questions | Manual: the owner's messages, carried out by an assistant session | Scheduled research sessions select from and add to `queue.json` (PROTOCOL §2, §6) |
| Investigating, reading official documents, testing | Manual: assistant sessions the owner started | Scheduled research sessions, within `limits.json` |
| Factual grounding | In documents only (source reference standard; "unknown stays unknown") | Enforced: `cycle.py ground` against retained games 2014–2026, FBS membership and verified staff records; `check` refuses ungrounded facts |
| Evidence labels, circularity, AI text as evidence | In documents only (V/P/D/I/U labels) | Enforced by `check` (internal documents cannot be V; internal-only support is circular; unlabelled AI text is refused) |
| Temporal integrity | In documents only | Enforced: every claim dated; contemporary facts older than 120 days refused; outdated assignments detected |
| Duplicate and diminishing research | Not handled | Enforced: duplicates demoted in selection and refused at filing without new basis; attempts capped at 2 |
| Resource limits | CFBD quota monitor (automated); none for research effort | Enforced: per-cycle minutes and web requests, daily cycle cap, CFBD 0, paid 0 |
| Independent quality control | Librarian audit of the catalog (automated in CI); review of research by other assistants arranged by the owner | Each cycle reviews another session's finding first; self-review refused; rejections quarantined with originals kept |
| Governance protection | None for research sessions | Preflight refuses to run when governance differs from the owner-pinned commit or has uncommitted changes |
| Filing findings | A pull request per research round, merged by the owner | Committed directly to the `research/journal` branch (no production effect); reaching `main` remains an owner-approved pull request |
| Owner reporting | The owner relayed reports between assistants | `DIGEST.md` regenerated each cycle; completion notifications from the scheduled task |

## Execution environment and costs

- **Reasoning runtime.** Claude Code cloud sessions started by a scheduled task in the owner's existing environment,
  using the existing subscription allowance. They incur no new charge while overage is off: on 2026-12-14 the session
  reported `isUsingOverage: false`. Each cycle consumes part of the subscription's usage limits.
- **Not used.**
  - GitHub Actions with an AI API: paid, and needs owner approval (`ai_research.py` stays gated).
  - Gemini free tier: not enabled; see `docs/RESEARCH-BOT.md`.
- **Network.** The environment's allowlist. Official athletics PDFs on the sidearm S3 host, conference sites and
  NCAA sites are reachable. School sites, Wikipedia and On3 are not.
- **Credentials.** No new credentials. The CFBD key is not used by cycles.

## Known limits

- Coach and player identities outside the verified staff records cannot be grounded from retained data. They stay
  unverified until an official document is read.
- The master catalog holds no rosters. Player claims are limited to official documents.
- A scheduled session may fail to start, hit a usage limit or time out. Missed cycles are visible in the session list
  and in the gap between cycle timestamps; the next firing continues.
