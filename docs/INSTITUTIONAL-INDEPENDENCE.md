# Five-year institutional independence — permanent objective (owner directive, 2026-12-24)

The founder should be able to disengage for five years and return to an institution that is thriving, not merely
running. This is a standing objective pursued alongside ordinary operations. It does not restart development and does
not delay the August 1, 2027 public launch (`docs/PUBLIC-LAUNCH-2027.md`).

## Operating rule when the owner is unavailable

- **Routine work continues** under the standing development authority in `AGENTS.md`.
- **Owner decisions:** a change that needs the owner (methodology, architecture, expense, security, data permissions,
  research boundaries) is written up as a decision package in the weekly review's owner-attention issue. It stays
  pending, without a deadline-driven default.
- **Meanwhile:** the institution keeps operating on the approved methodology, sources and budget. No pending change is
  adopted by silence, and no safeguard is relaxed to keep something running.

## Where institutional knowledge lives (never in a conversation)

| Knowledge | Durable home |
|---|---|
| Governance, authorities, restrictions | `AGENTS.md`, `docs/RESEARCH-GOVERNANCE-AMENDMENTS.md`, this file |
| Methodology and its evidence | `docs/`, `research/` (preregistrations, results, sample ledger `research/v10/SAMPLE-LEDGER.md`) |
| Operations, owners of each job, recovery | `operations/specialists.json` (every scheduled workflow, its budget and recovery), `docs/EVENT-DRIVEN-DATA.md` |
| Served data and its shape | `operations/data-contracts.json` (CI, deployment lanes, live integrity audit) |
| What happened and when | Archived forecasts, latency ledger, season-recap ledger and archives, weekly reviews (`docs/operations/weekly-reviews/`) |
| Research journal | Public repository `landrumc16/cfb-research-journal` |

Any agent, with any provider, must be able to resume from these files alone. A practice that exists only in a session's
memory is a defect.

## Already in place

- **Self-checks:** a weekly engineering review with an owner-attention issue that clears itself; ChatGPT's weekly
  verification and monthly independent audit.
- **Automated recovery:** retries, alerts, a publication check with redeployment, retained snapshots and
  official-source fallbacks; a freshness monitor; a live integrity audit.
- **Release safeguards:** a protected-path guard with release manifests, data contracts, a full test suite and
  browser acceptance on every change.
- **History:** immutable archives (pregame forecasts, completed season recaps, Records Room generations) and a
  historical walk-forward record for accountability.

## Gaps and plan (sequenced behind launch-essential work)

| # | Capability | Status | Next step |
|---|---|---|---|
| I1 | Tested backups | **Gap**: GitHub is the only store of the repositories | Free, scheduled, verified mirror (git bundle) to a second location under existing accounts, with a monthly restore drill that rebuilds and tests from the backup alone. No new paid service |
| I2 | Continuity runbook | Partial | One page: credentials inventory (names and locations only, never values), quota reset dates, expiring tokens and renewal steps, what to do if a provider disappears |
| I3 | Expiry and drift watch | Partial | The weekly review flags token, certificate, dependency and runtime end-of-life dates before they expire |
| I4 | Provider independence | In progress | Continue the official-source fallbacks (issue #207 path); no single data or AI provider is required for scores, rankings or publication |
| I5 | Governed improvement pathway | In place for research | Preregistration, reserved samples and independent validation. Promotion is an owner decision package (DR-9); when the owner is absent the incumbent stays |
| I6 | Technology advancement | Standing authority (below) | A quarterly technology review is part of the weekly review cycle: candidates, tests, decisions, reversals |

## Institutional evolution

Architecture may be restructured or rebuilt under the permanent institutional evolution authority in `AGENTS.md`
(six principles; no cost; evidence; preserved history; independent review; parallel, reversible migration).

## Continuous technological advancement (standing authority)

The institution may evaluate, test and adopt free technologies, open-source software, improved AI capabilities and
better engineering tools without individual owner approval, when testing shows a meaningful benefit.

Areas to keep improving:
- analytical capabilities and research quality;
- data acquisition and database performance;
- automation and application performance;
- user experience, security and operational reliability.

**Conditions**
- Keep compatibility, historical information, security, data permissions and operational continuity. Use reversible
  migrations, and verify the recovery path before switching.
- No temporary free trials, no additional expense, no restrictive agreements and no unapproved external data
  dependencies.
- Significant analytical methodology changes keep their independent validation and owner decision.
- Avoid both stagnation and needless development cycles. No dependence on a single AI provider: work products are plain
  files, tests and documentation any capable agent can continue.
