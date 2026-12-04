# Version 10 release acceptance

**Status:** release candidate, prepared December 4, 2026, before championship weekend.

**Branches:**
- Production `main` is at `943ffd00`.
- The candidate is `v10-pass-e`; its tested commit is stated in the release-candidate report.

This document is V10-10.3/10.5. The authoritative per-requirement register is `docs/v10-traceability.json`. `tests/test_v10_traceability.py` enforces that every row cites existing implementation and evidence at its claimed level, and that no row claims deployment without a receipt.

## 1. Status vocabulary

Each requirement is reported at exactly one level, never higher than its evidence:

| Level | Meaning |
| --- | --- |
| Implemented | Code merged |
| Tested | Automated tests pass in CI |
| Deployed | Live on production, shown by `docs/evidence/v10/production-receipt-2026-12-04.json` |
| Operationally verified | Observed working during real events over its acceptance window |

Emulated devices and automated accessibility checks are testing. They are never physical-device or human usability evidence.

## 2. Register summary (64 requirements)

| Level | Count | Requirements |
| --- | --- | --- |
| Operationally verified | 3 | G.2 methodology gate, G.3 authentic records, G.4 design and navigation preserved |
| Deployed | 51 | All of M1–M5 and M8–M9; M6 except 6.1/6.2; M7 except 7.3/7.4; G.1 |
| Tested | 5 | 6.1 verified poll history and 6.2 CFP ranking archive (reconciliation acquisition runs after merge, in the weekly research workflow); 7.3 returning production and 7.4 transfers (acquisition gated to start Dec 7); 10.1 consolidated suite on the candidate |
| Implemented | 3 | 10.3 this document, 10.4 cost audit, 10.5 status report |
| In progress | 1 | G.5 issue #74 operational acceptance |
| Planned | 1 | 10.2 human usability testing (not conducted) |

### What is outstanding for each requirement

Every requirement below operational verification carries one category in `docs/v10-traceability.json` (enforced by `tests/test_v10_traceability.py`):

| Category | Count | Requirements |
| --- | --- | --- |
| Long-term operational acceptance | 43 | Deployed capabilities awaiting observation over a full acceptance window, including G.1 (≥100 games, 6 releases) and G.5 (#74) |
| Completed engineering awaiting a real-world event | 10 | 2.5 latency ledger, 5.5 scheduled agenda, 5.7 (2027 games), 7.3/7.4 (first scheduled run Dec 9), 8.3/8.4 (Selection Sunday), 10.3–10.5 (final package) |
| Implemented, awaiting deployment | 3 | 6.1, 6.2, 10.1 (PR #132) |
| Testing limitation | 3 | 9.4 manual screen reader, 9.5 and 10.2 human usability |
| Unavailable source information | 2 | 7.1 verified starting quarterbacks, 7.2 official availability |
| Incomplete engineering | 0 | — |

**Explicit owner acceptance requested** for the parts that cannot reasonably be completed:
- **6.1:** 14 disputed Coaches team-weeks stay unknown; the reconciliation source's listing is shown but not treated as verified.
- **6.2:** historical CFP releases are corroborated by two aggregators, not confirmed against the official site (bot protection; historical pages not catalogued).
- **7.1 / 7.2:** no permitted verified source exists; the values stay unknown.
- **9.4:** no manual screen-reader review or testing with disabled users.
- **10.2:** no human usability sessions.

### Corrections made during this review

- **G.1 (five-minute objective).** Changed from "operationally verified" to **deployed**.
  - The full-denominator latency ledger started Dec 3 and holds no completed games yet.
  - Section 7 of the roadmap keeps the 95% objective unverified until the ledger holds at least 100 games and 6 ranking releases.
- **Rows that were still "planned".** Pass D rows (8.x, 9.x) and others delivered in Passes A–D are now raised to their evidence-backed levels.

## 3. Production integrity and freshness

`scripts/v10_production_receipt.py` reads only the public site and the local git history.

- **Live commit:** `943ffd00`, full lane, run 47271578942, deployed 05:11:47 UTC Dec 4.
- **Merged work live:** all 14 merged Version 10 PRs are contained in the live commit (Passes A–D, amendments A1–A3, corrections, #129, #130, #131).
- **Published files:** all 31 contract-catalogued files are served, and none fails its contract.
- **Integrity audit** (`cfb_analytics.integrity_audit --live`): 7/7 checks passed at 04:41 UTC.

## 4. Testing

- **Python:** 1,269 passed, 2 skipped on the candidate. This includes contracts, the protected-path guard, security, traceability, playoff paths, qualification, selections fast lane and rollback.
- **Browser, five widths, with live production data staged:**
  - official selections (pre- and post-selection, Home ≤ 1,688 px on phones);
  - content homes (one primary home per capability);
  - statistics explanations;
  - mobile smoke, including Android Chrome PWA install, update, offline and recovery;
  - table usability, section navigation, team briefing;
  - accessibility (axe WCAG 2.1 A/AA, keyboard, focus, targets, 200% text);
  - favorite defaults and school search.
- **Cross-browser** (`device-profiles.mjs`): eight profiles.
  - WebKit: iPhone SE, iPhone 13, iPhone 14 Pro Max, iPad Mini and desktop Safari.
  - Chromium: Pixel 7 and Galaxy S9+.
  - Firefox: desktop.
  - All journeys pass with zero defects (run 47268686721).
  - These are emulated devices running on real browser engines, not physical hardware.
- **Offline lifecycle finding.**
  - *Symptom:* Chromium profiles had recorded an empty offline page in CI.
  - *Cause:* the emulated offline flag does not reach service-worker fetches in that Chromium build. The worker fetched the document from the network while the page's asset requests were blocked. This is the same limitation `mobile-smoke.mjs` already handles.
  - *Classification:* a test-environment limitation, not an application defect. The worker serves `offline.html` when the network is truly unavailable (verified locally and in Firefox).
  - *Fix:* the test now causes genuine network loss by stopping the preview server, then restarts it for recovery (the method `mobile-smoke.mjs` uses). The offline page and recovery, previously only recorded, are now **asserted** on Chromium and Firefox. An earlier TCP-gate attempt hung in CI and was replaced.
  - *Negative check:* the new assertion fails when the worker's offline fallback is broken.
  - *Remaining limit:* headless WebKit still crashes after a service worker registers, so its offline steps stay recorded only. This is a documented test-engine limitation.

## 5. Navigation and placement of Version 10 capabilities

Each capability has one primary home, with links from other destinations. `content-homes.mjs` enforces the consolidated placements.

| Capability | Primary home |
| --- | --- |
| Model accountability and calibration (M3) | Research › Prediction Accuracy › Intelligence & Accountability |
| Team outlook and trajectory (M4) | Teams › Team Profile (collapsed panels) |
| Matchup intelligence (M4) | Teams › Compare & What If |
| Current playing level and played-schedule context | Rankings › Model Rankings (National Intelligence) |
| Opponent-adjusted units | Teams › Offense & Defense, linked from Model Rankings |
| Contender classifications, upset watch, historical comparisons | Playoffs › Contenders & Pretenders |
| Poll movement (M6) | Rankings › Poll Rankings |
| Conference strength with cross-conference record | Playoffs › Conference Races |
| Playoff paths, bracket, official field, playoff accountability (M8) | Playoffs › CFP Projections |
| Research laboratory and personnel coverage (M5, M7) | Research › Historical Research |
| Health view (M2) | Research › Data Sources |
| Briefings and since-last-visit (M9) | Home › My Teams |
| Structured Football Analyst (M9) | Home and the site search |

**Accessibility-tree inspection** (Chromium, 1536 px) across all 20 sections:
- Every section has a visible H2.
- Hidden headings exist only inside collapsed expandable sections.
- Keyboard Tab order runs from the app menu through the five destinations with a visible focus indicator.

## 6. Accessibility

- **Automated:** axe WCAG 2.1 A/AA reports zero violations, both scoped and whole-page. Keyboard, focus, 44 px target and 200% text checks run in CI at five widths (`docs/evidence/v10/accessibility-pass-d.json`).
- **Inspection:** the accessibility-tree and keyboard inspection in section 5.
- **Not independently verified:**
  - a manual screen-reader review (VoiceOver, TalkBack or NVDA);
  - testing by users with disabilities.

  Neither can be performed in this environment, so neither is claimed.

## 7. Security and privacy

- **Workflows:** least privilege is verified. `contents: write` appears only where a workflow commits or publishes, actions are only first-party and pinned, and secrets are reached only through the secrets context (`tests/test_v10_security.py`, 6 passed).
- **Credentials:** none in tracked files. The CI security job audits dependencies.
- **Runtime dependencies:** `npm audit --omit=dev` reports **0 vulnerabilities**.
- **Development-only advisories:** two remain (esbuild ≤ 0.24.2 through Vite ≤ 6.4.3, GHSA-67mh-4wv8-2f99).
  - They concern a running development server, which lets other web pages read its responses.
  - **Exposure reviewed (Dec 4):** no workflow or test starts the development server. All 25 local preview servers in the browser tests bind to `127.0.0.1` on short-lived CI runners or a developer machine. Production is static files on GitHub Pages, where neither tool runs. `tests/test_v10_security.py::test_development_servers_are_never_publicly_exposed` now enforces this (it fails if a server binds elsewhere or `vite dev` is introduced).
  - The fix is a breaking major Vite upgrade in the protected `web/package.json`. It is not made during championship weekend; it is documented and deferred.
- **Privacy:**
  - Analytics is opt-in only, and Global Privacy Control and Do Not Track are honored.
  - No names, search text, favorite lists or full URLs are collected.
  - Version 10 briefings and since-last-visit state stay in browser storage.
  - Raw personnel responses go only to a private store, never this repository (test enforced).

## 8. Performance (`docs/evidence/v10/performance-pass-e.json`)

The candidate was compared with production `main` on identical live data. Measurements use Chromium at 375×844 with 4× CPU throttling, median of 5 runs.

| Metric | Production `main` | Candidate |
| --- | --- | --- |
| JavaScript size | 482,276 bytes | +263 bytes (+189 gzip) |
| CSS size | 77,337 bytes | Identical |
| Largest contentful paint (median) | 424 ms | 452 ms |
| My Teams visible (median) | 440 ms | 464 ms |
| CFP bracket (median) | 315 ms | 285 ms |

Every median lies within the other build's run-to-run range, so there is no measurable regression.

**Scenario benchmark variability** (`docs/evidence/v10/benchmark-variability-2026-12-04.json`): 32 CI runs since Nov 28 of the unchanged 4× CPU scenario benchmark (median of five, 3,000 ms budget).

| Runner CPU | Runs | Median | Range | Over budget |
| --- | --- | --- | --- | --- |
| AMD EPYC 9V45 | 4 | 1,922 ms | 1,735–2,045 | 0 |
| Intel Xeon 6975P-C | 17 | 2,500 ms | 2,468–2,548 | 0 |
| AMD EPYC 9V74 | 6 | 2,561 ms | 2,359–2,739 | 0 |
| AMD EPYC 7763 | 3 | 2,995 ms | 2,959–3,128 | 1 |
| Intel Xeon Platinum 8370C | 2 | 3,050 ms | 3,043–3,057 | 2 |

- The variation comes from the runner hardware: throttling slows each host by a fixed factor, so the fixed budget depends on the machine. On one CPU model results are stable.
- Every over-budget run was on the two oldest runner types. No code regression is indicated.
- **Decision:** the 3,000 ms budget and the method stay unchanged. Runner CPU and samples are logged, so a failure on a fast runner would point to a real regression.

## 9. Recovery and rollback

- **Rehearsed in tests:**
  - A rollback restores code and rolls verified data forward.
  - It refuses a bad data file and writes nothing.
  - It never replaces newer live information.
  - It re-pairs the scenario packet with the report.
  - The keeper recovers exactly the workflows the registry declares.
- **Observed in production (Dec 4):** the keeper restarted a dropped refresh-polls schedule slot once (run 47238943231, PR #127).

## 10. Research reproducibility and autonomous operation

- **Reproducibility:** `python -m cfb_analytics.lab.runner check` reproduces all 14 completed studies byte-identically (14 s locally; also in pytest and the weekly workflow).
  - Study outcomes: 6 supported on the reused holdout, 6 null, 2 descriptive. None is independently confirmed.
  - R15 is frozen until its prospective 2027 evaluation.
- **Autonomous agenda and personnel acquisition:** both run weekly in `v10-research.yml` within the background budget.
  - Personnel acquisition opens on 2026-12-07.
  - Its first genuine execution, coverage and resource use are reported after it runs. Coverage is unknown until then.

## 11. Zero added recurring cost (V10-10.4)

Version 10 adds no paid service, subscription or paid AI.

| Resource | Basis |
| --- | --- |
| GitHub Actions | Public repository, so minutes are free. The added Firefox and desktop Safari profiles run in an existing workflow. |
| Hosting | GitHub Pages, free |
| CollegeFootballData | Free tier, within the protected budget. Background research is capped at 150 calls a month; personnel acquisition at 40 a month. |
| Analytics | Pre-existing opt-in beta analytics, unchanged |

## 12. Limitations and coverage gaps

- **V10-6.1 / 6.2:**
  - The weekly AP/Coaches archive 2016–2026 is two-publisher verified. Residual gaps: 14 disputed Coaches team-weeks and the December 20, 2020 week; their reconciliation listing is recorded separately and the verified archive is never altered.
  - CFP committee rankings 2014–2025: 72 releases found in one public source; each is accepted only when CollegeFootballData lists the identical order. That acquisition (14 calls) runs in the existing weekly research workflow after Selection Sunday, once this candidate is merged.
  - Official confirmation of historical CFP releases is not attempted: the committee site blocks automated clients outside the release-day path, and its historical release pages are not catalogued. Source independence between the two aggregators is not established.
- **V10-7.1 / 7.2:** verified starting quarterbacks and official availability are **unknown by rule**. No verified official source is retained, and nothing is inferred.
- **V10-7.3 / 7.4:** coverage is unknown until acquisition runs from Dec 7.
- **V10-10.2:** human usability sessions with real fans on real devices have not been conducted.
- **Physical devices and screen readers:** not tested (see sections 4 and 6).
- **Event-dependent, not yet operationally verified:**
  - the real official CFP field transition and the pre-selection archive and accountability scoring (Dec 6);
  - the first genuine fast-lane publication and its latency;
  - the five-minute objective over a representative window.
- **Selections fast lane (Pass E, protected `fast_publish.py`):** tested with simulated selections only. It is not deployed. Official selections publish through the proven full build until it is approved and merged.
