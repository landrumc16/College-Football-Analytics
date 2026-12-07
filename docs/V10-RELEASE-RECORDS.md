# Version 10 release records

Permanent decisions and findings from the PR #145 release review (December 5, 2026). Version 10 and issue #74 remain
open; this record does not close them.

## 1. Compressed JavaScript budget (`beta-analytics.yml`, privacy-and-browser)

The check builds a fixed baseline commit and the candidate with the same dependencies and data, sums the gzip size of
every `web/dist/assets/*.js`, and fails if the candidate grows by more than **10,240 bytes**. There is one allowance and
no exceptions.

| Period | Baseline commit | Compressed JS at baseline | Authority |
|---|---|---|---|
| Nov 26 – Dec 5, 2026 | `b204bd6f38629540d45bfb4a885b20909b7f2c0b` (production main, Nov 26) | 115,434 B | Owner-authorized Option C |
| From PR #145 | `8bee33a2c220da9a57a68ebb70fd7659e8cf89d2` (verified production, deployed Dec 5, 2026 20:25 UTC) | 145,552 B | Owner-authorized revised baseline, Dec 5, 2026 |

The figures were measured locally with the CI procedure. CI runners report slightly different absolute figures
(for example 115,358 B for `b204bd6`).

**Why the baseline was revised**
- The check ran only when analytics files changed. Version 9 and Version 10 frontend releases, all owner-approved,
  therefore merged without running it.
  - On Nov 30 (`ee30517a`) it last passed, at +10,226 B.
  - Production then grew to +30,118 B.
- The investigation found:
  - **Dependencies unchanged:** React and ReactDOM only, with nothing duplicated.
  - **No unused code shipped:** Rollup already removes unused exports, and `tsc` found 2 unused locals.
  - **Growth is approved feature code:** Version 10 Passes A–D added about 19.9 KB.
- Returning under the old limit would require removing approved functionality.
- **Mobile cost:** emulated Slow 4G with 4× CPU throttling, time to Home:

| Build | Time to Home |
|---|---|
| Nov 26 baseline | 2,765 ms |
| Production | 3,288 ms |
| PR #145 | 3,298 ms |

**Coverage**
- The check now runs for:
  - every frontend build input: `web/src/**`, `web/index.html`, `web/package.json`, `web/vite.config.ts` and `web/tsconfig*.json`;
  - its own workflow file.
- `tests/test_bundle_budget_coverage.py` requires that coverage, the single baseline commit and the single
  10,240-byte allowance, and also requires this record. Changing any of them must be an explicit owner decision.

**Baseline equivalence.** The baseline build copies the candidate's `web/public/*.json`, and no source file imports
data statically. The compressed size therefore depends only on frontend build inputs.
- Between `8fe49460` and `8bee33a2`, main changed data only, and both measure 145,552 B.
- Before merging PR #145, confirm that main's frontend build inputs are unchanged since `8bee33a2`. If they changed,
  the baseline must be re-pinned and re-approved.

## 2. Season lifecycle: simulated acceptance versus live acceptance

**Simulated acceptance (accepted Dec 5, 2026).** The real offline pipeline, the production test gate and
`web/tests/season-lifecycle.mjs` ran at controlled dates on a simulated clock: Selection Sunday, after Army–Navy, bowls
in progress, bowls complete, national championship complete, offseason and next preseason. Official selections and
postseason games were simulated fixtures. This proves the application's behavior for those data states. It is **not**
live operational acceptance of those events.

**Live operational acceptance** happens only as each real event occurs, from production evidence.

**2027 season initialization is neither implemented nor verified.** Until a deliberate season switch, the site remains
a complete 2026 archive.

## 3. Future architectural considerations (Version 11 feasibility inputs)

These are recorded for future feasibility work. They do not authorize Version 10 expansion or Version 11 implementation.

### Centralized season management
The 2026 season is hard-coded across:
- about 12 workflows;
- 12 frontend files;
- about 51 Python modules (for example `SEASON = 2026`, `postseason-2026.json`, CFP release dates).

Investigate:
- one season configuration;
- historical archive management of the completed season;
- a controlled, tested annual rollover that keeps immutable archives and the prediction methodology.

### Application loading efficiency
The on-demand loading prototype is preserved as `docs/v11-feasibility/on-demand-loading-prototype.patch`: `React.lazy`
for 16 secondary destinations, which touches the protected `main.tsx`. Measured against the PR #145 build:

| | Single bundle | Prototype |
|---|---|---|
| JS downloaded on first load | 144,415 B | 112,350 B (−22%) |
| Total compressed JS | 146,351 B | 156,882 B (+10,531 B) |
| Slow 4G / 4× CPU time to Home | 3,298 ms | 2,642 ms |

The current total-size gate would reject the prototype. Investigate separate initial-load and total application-size
budgets, each owner-approved.

### Offline application functionality
`web/public/sw.js` caches assets only when the name matches `/\.[a-f0-9]{8,}\.(js|css)$/`. Vite emits `name-<hash>.js`,
so the application JavaScript and CSS are never cached. Offline visits therefore show `offline.html` rather than the
application. This is the existing, accepted behavior, and it is unchanged. Investigate what offline behavior is
appropriate, for example the cached application with clearly dated data, in future work.
