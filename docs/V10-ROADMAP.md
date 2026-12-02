# Version 10 master roadmap

**Status:** roadmap proposed for owner review (initiated December 2, 2026). No broad implementation until this roadmap
is approved; no merge without explicit owner approval at a tested SHA.
**Vision:** evolve College Football Analytics from a statistics and prediction application into an intelligent,
self-maintaining, self-evaluating and continuously researching college football platform. Meaningful intelligence,
predictive accountability, research quality, operational independence and fan value over feature quantity.

## 0. Guardrails (apply to every milestone)

| Guardrail | Rule |
|---|---|
| Production first | Version 9 operational acceptance (issue #74), championship weekend (Dec 4–6), Selection Sunday (Dec 6) and bowl/CFP operations take priority. V10 work runs on `v10-development`; nothing reaches `main` without owner approval. |
| Cost | Zero additional recurring cost: GitHub Actions (public repository), GitHub Pages, CFBD free tier (1,000 calls/month, shared with basketball), permitted public sources. No paid or unverified AI service (Gemini stays off; `docs/RESEARCH-BOT.md`). |
| Sources | Facts only, attributed; respect paywalls, robots.txt and terms (`docs/EVENT-DRIVEN-DATA.md`). CFBD raw data is never redistributed; only derived aggregates are published. ESPN, CBS Sports, USA TODAY, AFCA and Wikipedia adapters stay off. |
| Methodology | The incumbent prediction method stays authoritative. Experimental models run beside it. **No production methodology change without documented evidence and explicit owner approval.** |
| Records | Authentic first-observed pregame forecasts, verified archives and historical records are immutable. A retrospective calculation is never labelled an archived prediction. |
| Interface | Keep the five destinations (Home, Rankings, Teams, Playoffs, Research), the navy-and-gold design, mobile-first navigation, favorite-team personalization, the compact table standard (`web/src/sticky-tables.css`), sticky headers, visible statistics, expandable explanations and Title Case. `style.css` and `editorial-polish.css` stay byte-identical. More intelligence, not more clutter: new content goes into existing sections or replaces weaker content. |
| Operations | Five-minute publication objective (95% of completed results and new ranking releases). Fast publication lane, newer-information guard, missed-refresh recovery and the watcher chain stay in place. |
| Testing | Every milestone ships with unit, integration, browser (375/390/430/768/1536 px), PWA, table-usability, security and performance checks, run in CI. Reports state what actually ran. |

## 1. Repository inventory (December 2, 2026, `main` at `90a3beca`)

| Area | Inventory |
|---|---|
| Python | 119 modules in `src/cfb_analytics` (rating engine, CFP Monte Carlo, acquisition, watcher, research modules V2–V9) |
| Web | 30 React components; five destinations with 19 sections (`web/src/Navigation.tsx`) |
| Tests | 163 Python test files (1,110 tests), 40 browser/unit suites in `web/tests` |
| Workflows | 33 GitHub Actions workflows (watcher chain, data/poll/statistics refresh, fast and full publication, research) |
| Data | 2026 CFBD season snapshot and postseason; 966 authentic first-observed 2026 pregame forecasts (`data/pregame-2026-history.json`; 259 FBS-vs-FBS games scored); verified 2016–2025 team-season records and accepted poll history (`research/archive/verified`, `results`); weekly AP/Coaches archive 2016–2025 (research-only where not independently verified); V7 closing-line archive; V8 2026 per team-game offense/defense counts; recruiting and talent research snapshots (V3.4) |
| Operations | Event watcher with chain + keeper, official calendars (106 schools, 9 conferences), rankings engine (AP, Coaches via CFBD, CFP), CFP selections, calendar-verified bowls, announcement discovery (115 feeds), fast publication lane, missed-refresh recovery, freshness monitor and alerts |
| Accountability | Archived-forecast scoring (winner accuracy, Brier, log loss, MAE, calibration); V9 accountability evidence; paired walk-forward evaluation (V3, V4, V7, V8); promotion gate (`v34_promotion.py`) |

## 2. Intelligence architecture

One **intelligence coordinator**, the existing event watcher, schedules specialized responsibilities. Specialists are
modules called by the coordinator or by the existing workflows. They are not separate bots and do not duplicate
infrastructure.

| Specialist | Responsibility | Built on (existing) | New in V10 |
|---|---|---|---|
| Operations | Data integrity, application health, safe recovery, resource budget | `event_watcher`, `watch_keeper`, `freshness_monitor`, `fast_publish`, `quota_client` | Health ledger, integrity audits, self-test schedule, resource optimizer |
| Acquisition | Results, polls, CFP, selections, bowls, announcements | `official_feeds`, `poll_sources`, `cfp_publish`, `cfp_selections`, `postseason_feeds`, `announcements` | — (reused unchanged) |
| Accountability | Score every authentic pregame forecast; calibration and drift; recommendations | `forecast_ledger`, `v5_forecast_evaluation`, `paired_benchmark`, `v34_promotion`, `scripts/v9_accountability.py` | Continuous evaluation service, drift alerts, recommendation reports |
| Team intelligence | Opponent-adjusted team profiles | `ratings`, `v8_stats`, `v6_foundation`, `v4_program_*` | Unified team intelligence contract |
| Research laboratory | Reproducible studies | `backtest`, `v4_historical`, `v7_validation`, `v8_challenger` protocol | Study registry, pre-registration, reproducibility runner |
| History and rankings | Program trajectory, ranking dynamics | `ranking_depth`, `v5_program_trajectory`, `v5_program_hype`, poll archives | Ranking intelligence (movement, resumé, committee alignment) |
| Personnel | Verified coaching and personnel context | `coaching`, `v34_staff_continuity`, `talent` | Coverage-gated coaching history from permitted sources |
| Championship | Playoff and conference-title intelligence | `cfp` Monte Carlo, `v6_scenarios`, `cfp_selections` | Dynamic paths, resumé comparisons, bracket intelligence |
| Fan briefings | Personalized summaries | `FavoriteDefaults`, `EditorialHome`, explanations | Deterministic favorite-team briefings (no AI service) |

The coordinator's decision loop stays **when → what → publish → verify → stop**. Every specialist writes facts with
provenance to the existing data files and archives, and every published claim is traceable to evidence.

## 3. Milestones

Each milestone lists existing, partial and missing capabilities; reuse; dependencies; data and restrictions; cost;
acceptance criteria (definition of complete); and risks. Requirement IDs (`V10-x.y`) feed the traceability matrix in
section 6.

### M1 — Intelligence Foundation and Infrastructure

- **Existing:** watcher (coordinator), data contracts per artifact, provenance and evidence files, protected-file guard with release manifests, CI suites.
- **Partial:** no single registry of specialists, data contracts or health status; evidence formats differ by version.
- **Missing:**
  - `V10-1.1` specialist registry: name, schedule, inputs, outputs, budget;
  - `V10-1.2` unified data-contract catalogue with schema checks for every published JSON file;
  - `V10-1.3` intelligence ledger: one append-only record of every specialist decision, published in aggregate;
  - `V10-1.4` traceability enforcement test, so every V10 requirement maps to code and evidence;
  - `V10-1.5` resource budget model (CFBD calls, Actions minutes, requests per source).
- **Reuse:** `event_calendar`, `event_watcher`, `quota_client`, `scripts/verify_protected_changes.py`.
- **Dependencies:** none (first).
- **Data / restrictions:** internal only.
- **Cost:** $0.
- **Complete when:**
  - every published JSON file has a contract checked in CI;
  - the coordinator runs specialists from the registry;
  - the ledger records decisions;
  - the traceability test fails on an unmapped requirement;
  - full regression passes.
- **Risks:** over-abstraction. Mitigation: registry is data plus existing functions, not a framework.

### M2 — Self-Maintaining Data and Application

- **Existing:** chain + keeper, missed-refresh recovery, fast lane with full-build fallback, newer-information guard, freshness alerts, 72-hour staleness contract, derived-analytics pending marker, deploy-time live verification.
- **Partial:** recovery covers watcher and two refreshes. No scheduled integrity audit of published data against sources. Alerts open issues but there is no health summary or trend.
- **Missing:**
  - `V10-2.1` scheduled integrity audits: live files vs repository vs contracts, records vs results, polls vs archives;
  - `V10-2.2` recovery for every scheduled workflow class, with budgets;
  - `V10-2.3` health dashboard section in Research → Data Sources (existing section, no new destination);
  - `V10-2.4` automated dependency and security checks (pinned actions, npm audit, Python audit, at no cost);
  - `V10-2.5` publication-latency ledger feeding the 95%/5-minute metric automatically;
  - `V10-2.6` self-test of rollback (re-deploy last good artifact).
- **Reuse:** `watch_keeper`, `freshness_monitor`, `fast_publish`, `derived_freshness`.
- **Dependencies:** M1.
- **Data / restrictions:** none new.
- **Cost:** $0 (Actions minutes within free public-repository use).
- **Complete when:**
  - 30 consecutive days (or a full event cycle) with zero manual interventions;
  - every injected fault in the adversarial suite recovers automatically;
  - the latency ledger reports ≥95% within 5 minutes over the acceptance window;
  - the audit catches seeded corruptions.
- **Risks:** recovery loops. Mitigation: per-workflow rate limits and the existing no-stacking rule.

### M3 — Prediction Intelligence and Model Accountability

- **Existing:** 966 authentic 2026 pregame forecasts; scoring (accuracy, Brier, log loss, MAE, calibration bins); V9 accountability evidence; paired walk-forward and promotion gate; Standard/Momentum preview models; market comparison (V7); V8 challenger with pre-registered protocol.
- **Partial:**
  - evaluation runs at report build, not as a continuous service;
  - coverage 259 of 764 eligible games (forecasts began mid-season);
  - no drift detection;
  - no recommendation report.
- **Missing:**
  - `V10-3.1` continuous evaluation of every authentic pregame forecast as games finish (segments: conference, spread size, home/neutral, week);
  - `V10-3.2` calibration and drift monitoring with alerts;
  - `V10-3.3` challenger tournament: Standard, Momentum, V8 challenger, market-assisted reference, all scored on identical games;
  - `V10-3.4` evidence-backed recommendation report: what would change, measured gain, uncertainty, risks. Owner approval required for any change;
  - `V10-3.5` Research → Prediction Accuracy upgraded with segment accountability (existing section).
- **Reuse:** `forecast_ledger`, `v5_forecast_evaluation`, `paired_benchmark`, `dual_evaluation`, `v8_challenger`, `v34_promotion`, `v7_market_metrics`.
- **Dependencies:** M1.
- **Data / restrictions:**
  - authentic forecasts only from the archive;
  - historical replays are labelled retrospective;
  - closing lines are derived-only (CFBD terms).
- **Cost:** $0.
- **Complete when:**
  - 100% of finished games with an authentic forecast are scored within one refresh;
  - drift alerts are tested;
  - the tournament reports confidence intervals;
  - at least one recommendation report is delivered with reproducible evidence;
  - no production change without approval.
- **Risks:** small samples (one partial season). Mitigation: intervals, multi-season retrospective support clearly labelled, no promotion on one season.

### M4 — Advanced Team Intelligence

- **Existing:** opponent-adjusted ratings; V8 offense/defense (raw, opponent-adjusted, situational, trend, volatility); team profiles, compare and what-if; program report cards; explanations; strength scores.
- **Partial:** team intelligence is spread across components with separate data files. Situational splits exist for 2026 only.
- **Missing:**
  - `V10-4.1` one team-intelligence contract per team (strength, efficiency, schedule, form, volatility, outlook) generated from existing outputs;
  - `V10-4.2` opponent-adjusted matchup intelligence for every upcoming game (strengths vs weaknesses), deterministic;
  - `V10-4.3` form and trend detection with significance thresholds (no over-claiming);
  - `V10-4.4` Team Profile reorganized into compact intelligence panels with expandable explanations (existing section).
- **Reuse:** `ratings`, `v8_stats`, `explain_publish`, `v6_programs`, `Intelligence.tsx`, `TeamProfile.tsx`.
- **Dependencies:** M1, M3 (for honest uncertainty).
- **Data / restrictions:** CFBD play/drive data within quota (V8 acquisition already paced); derived only.
- **Cost:** $0. Off-season backfill is paced against the 1,000-call month.
- **Complete when:**
  - every FBS team has a validated intelligence record;
  - matchup intelligence exists for every scheduled FBS game;
  - browser and usability tests pass at all widths;
  - page weight stays within the existing budget.
- **Risks:** clutter. Mitigation: replace, don't append; usability test gate.

### M5 — Autonomous Football Research Laboratory

- **Existing:** leakage-safe backtest, walk-forward protocols (V3/V4/V7/V8), historical as-of contracts, recruiting and talent studies, Elo study, recency screens, strength-blend screens.
- **Partial:** studies are one-off scripts with varied formats. No registry, pre-registration or automated reproduction.
- **Missing:**
  - `V10-5.1` study registry with pre-registered hypotheses, data manifest (content hashes), method, holdout and decision rule;
  - `V10-5.2` reproducibility runner in CI (re-run reproduces published numbers);
  - `V10-5.3` statistical safeguards: holdout seasons, multiple-comparison control, effect sizes with intervals, leakage checks (as-of cutoffs);
  - `V10-5.4` **at least twelve foundational studies**, published in Research → Historical Research (existing section) with plain-language findings;
  - `V10-5.5` the laboratory schedules re-runs when new seasons or data arrive (coordinator).
- **Proposed foundational studies** (verified 2016–2025 data unless stated):
  1. home-field advantage by era, conference and travel;
  2. preseason poll rank vs season outcome (Hype calibration);
  3. pregame probability calibration of the incumbent (authentic 2026 plus labelled retrospective);
  4. margin vs win/loss as a predictor of next-game results;
  5. year-to-year program strength persistence and regression to the mean;
  6. recruiting strength vs wins (reproduction of V3.4 research);
  7. close-game record and next-season regression;
  8. rest and bye-week effects;
  9. poll movement after wins and losses by rank and opponent;
  10. conference-championship-game effects on final rankings;
  11. model vs closing-line accuracy (derived market archive);
  12. first-season head-coach effects (where coverage is verified, M7);
  13. schedule strength vs committee ranking divergence (CFP era, coverage permitting);
  14. turnover margin persistence (quota permitting).
- **Reuse:** `backtest`, `v4_historical`, `v4_season_strength`, `v34_*` research, `v7_validation`, `scripts/*research*`.
- **Dependencies:** M1 (contracts, ledger); M6 data for ranking studies; M7 for the coaching study.
- **Data / restrictions:** verified archives only; research-only poll seasons are labelled; CFBD-derived aggregates only.
- **Cost:** $0 (CI minutes, paced CFBD backfill in the off-season).
- **Complete when:**
  - ≥12 studies are registered, pre-registered and reproduced byte-identically in CI;
  - each has documented holdout and leakage checks and a findings page;
  - no study changes production methodology without approval.
- **Risks:** p-hacking and overfitting. Mitigation: pre-registration, holdout seasons, correction, null results published.

### M6 — Historical and Ranking Intelligence

- **Existing:** 2016–2025 verified team-season records, accepted poll history, weekly AP/Coaches archive, ranking depth and consistency, Hype Index, 3/5/10-year trajectory, program directory, report cards, Team Stock Watch.
- **Partial:**
  - historical CFP rankings are not archived beyond 2026 releases;
  - the 2025 preseason poll is excluded pending authentic ingestion;
  - poll seasons are research-only where independent verification is missing.
- **Missing:**
  - `V10-6.1` complete verified poll history (authentic preseason polls; AP verification against College Poll Archive);
  - `V10-6.2` CFP ranking archive (official releases, 2014– where permitted sources allow);
  - `V10-6.3` ranking intelligence: movement explanations, resumé metrics, committee-vs-model alignment;
  - `V10-6.4` program trajectory intelligence with era context;
  - `V10-6.5` Rankings and Teams sections upgraded in place.
- **Reuse:** `ranking_depth`, `poll_sources`, `cfp_publish`, `v5_program_*`, `v4_program_*`, archives.
- **Dependencies:** M1; M5 for ranking studies.
- **Data / restrictions:**
  - College Poll Archive (permitted, 10 s crawl delay);
  - official CFP releases (30 s crawl delay);
  - NCAA.com facts;
  - CFBD rankings within quota;
  - no Wikipedia or ESPN.
- **Cost:** $0. Historical backfill is paced (crawl delays) over weeks.
- **Complete when:**
  - every archived season passes integrity checks with provenance;
  - ranking intelligence is published for all ranked teams each week;
  - historical CFP coverage is documented with exact limits.
- **Risks:** source gaps. Mitigation: missing data stays N/A with stated limits.

### M7 — Personnel and Coaching Intelligence

- **Existing:** time-safe coaching observations (`coaching.py`), staff continuity research, talent and transfer research inputs (V3.4), lineup advisory research.
- **Partial:** coverage is research-only and not published; no verified coaching history dataset.
- **Missing:**
  - `V10-7.1` verified head-coach history (CFBD coaches endpoint plus official school releases via announcement discovery);
  - `V10-7.2` coaching tenure and change context on Team Profiles, coverage-gated;
  - `V10-7.3` roster continuity and talent context where verified (CFBD talent/returning production);
  - `V10-7.4` documented coverage limits (what is unknown stays N/A).
- **Reuse:** `coaching`, `v34_staff_continuity`, `talent`, `announcements` (coaching hires appear in official feeds, e.g. Dec 1 ACC/Baylor announcements).
- **Dependencies:** M1, M4.
- **Data / restrictions:**
  - CFBD (derived only);
  - official school and conference announcements;
  - no player-level personal data beyond public roster facts;
  - no scraping of restricted sites.
- **Cost:** $0 (paced CFBD calls).
- **Complete when:**
  - head-coach records are verified for all FBS programs for the covered seasons, each with a source;
  - coverage limits are published;
  - nothing is shown without verification.
- **Risks:**
  - privacy: coaches' public professional facts only;
  - incomplete assistant-coach data: assistants stay out of scope unless verified.

### M8 — Championship and Playoff Intelligence

- **Existing:** 10,000-season CFP Monte Carlo, conference races, contenders and pretenders, playoff what-if, official selections (12-team rules, Notre Dame, seven at-large), first round, calendar-verified bowls, CFP rankings acquisition.
- **Partial:** what-if covers conference outcomes. There are no dynamic paths (which results each team needs), no bracket intelligence after selections, and no committee-alignment explanation.
- **Missing:**
  - `V10-8.1` dynamic paths to the playoff and to conference titles (minimal required outcomes);
  - `V10-8.2` resumé comparisons for bubble teams (quality wins, losses, strength of record) with transparent formulas;
  - `V10-8.3` bracket intelligence after Selection Sunday: matchup previews from M4 and win probabilities from the incumbent model;
  - `V10-8.4` playoff accountability: probabilities vs actual selections and results.
- **Reuse:** `cfp`, `v6_scenarios`, `cfp_selections`, `postseason`, `PlayoffScenarios.tsx`.
- **Dependencies:** M3, M4, M6.
- **Data / restrictions:** official CFP data and calendars (in place).
- **Cost:** $0.
- **Complete when:**
  - paths are validated against simulation for every contender;
  - bracket intelligence is published within the 5-minute objective after official selections;
  - accountability is scored after the season.
- **Risks:** deterministic-path complexity. Mitigation: verify each path by simulation; bound the search.

### M9 — Personalized Fan Intelligence

- **Existing:** favorite-team defaults and storage (V9), editorial home, explanations, PWA, privacy-conscious analytics with consent.
- **Partial:** favorites drive defaults and filters; there is no personalized briefing.
- **Missing:**
  - `V10-9.1` deterministic favorite-team briefing on Home (this week, what changed, what to watch, playoff path), generated from M3/M4/M6/M8 outputs, with no AI service;
  - `V10-9.2` "since your last visit" changes, stored locally only;
  - `V10-9.3` optional multi-team follow (existing storage, unchanged precedence);
  - `V10-9.4` accessibility and privacy review.
- **Reuse:** `FavoriteDefaults.tsx`, `EditorialHome.tsx`, explanations, `richText`.
- **Dependencies:** M4, M6, M8.
- **Data / restrictions:** no personal data leaves the device; analytics consent rules unchanged.
- **Cost:** $0.
- **Complete when:**
  - the briefing renders for every FBS team at all widths;
  - favorite precedence and storage are unchanged (V9 contract tests pass);
  - privacy review passes;
  - there is no added clutter (usability test).
- **Risks:** generic copy. Mitigation: template rules tied to verified facts; omit sections without data.

### M10 — Comprehensive Acceptance and Release

- **Existing:** release gates and evidence patterns (V4–V9), device profiles, adversarial reliability, live verification, table usability, PWA lifecycle tests.
- **Missing:**
  - `V10-10.1` consolidated V10 acceptance suite (regression, security, performance, usability, accessibility, PWA, data integrity, research reproduction);
  - `V10-10.2` live production acceptance across an event cycle;
  - `V10-10.3` release notes and evidence receipt;
  - `V10-10.4` zero-cost verification.
- **Dependencies:** M1–M9.
- **Complete when:**
  - every traceability row has passing evidence;
  - the owner approves the release candidate at a tested SHA;
  - production acceptance passes at five widths and on PWA.

## 4. Sequencing

| Phase | Window | Work | Production impact |
|---|---|---|---|
| 0 | Now → Selection Sunday (Dec 6) | V9 operational acceptance (#74), championship weekend, Selection Sunday. Roadmap review. | None (monitoring only) |
| 1 | After roadmap approval (bowl season) | **M1** foundation; **M2** self-maintenance; **M3** continuous accountability (uses live bowl and CFP results) | Each merged only on approval; no change during CFP game windows without need |
| 2 | Bowls → CFP final (Jan 2027) | **M8** playoff intelligence (validated live on the 2026 CFP); **M4** team intelligence | Same |
| 3 | Off-season (Jan–Jul 2027) | **M5** laboratory and studies; **M6** historical/ranking backfill (paced crawls, CFBD quota); **M7** personnel | Research section updates only |
| 4 | Pre-season (Aug 2027) | **M9** personalized briefings; **M10** acceptance through the first 2027 event cycle | Release on approval |

Critical path: M1 → M3 → M4 → M8 → M9 → M10. M5 and M6 run in parallel after M1; M7 follows M4.

## 5. Testing requirements (all milestones)

- **Unit and contract tests:** for every new module and data file (schema, provenance, invariants).
- **Leakage tests:** for every model or study (as-of cutoffs, holdout seasons).
- **Reproducibility:** CI re-runs registered studies and checks published numbers.
- **Browser:** journeys at 375/390/430/768/1536 px; PWA install, update, offline and recovery; `table-usability.mjs`; Title Case audit.
- **Performance budgets:** JS bundle, page weight, CPU benchmark (existing median-of-3 budgets).
- **Security:** pinned actions, dependency audits, no secrets, least-privilege workflow permissions, protected-file guard.
- **Operations:** adversarial reliability suite; injected faults recover; latency ledger.
- **Reporting:** what ran, what passed, what remains unverified.

## 6. Traceability matrix

Status values: **Existing** (implemented before V10; acceptance evidence named) · **Planned** (V10 work) · **Partial**.
Evidence paths name the tests or receipts that will prove each requirement; the M1 traceability test (`V10-1.4`)
will enforce that every row has passing evidence before release.

| ID | Requirement | Milestone | Status | Implementation (existing → planned) | Acceptance evidence |
|---|---|---|---|---|---|
| V10-1.1 | Specialist registry | M1 | Planned | `event_watcher` → registry data | Coordinator test: specialists run from registry |
| V10-1.2 | Data-contract catalogue | M1 | Planned | per-artifact checks → catalogue | CI contract test over every published JSON |
| V10-1.3 | Intelligence ledger | M1 | Planned | event ledger → unified ledger | Ledger schema + append-only tests |
| V10-1.4 | Traceability enforcement | M1 | Planned | this table → machine-readable copy | Test fails on unmapped requirement |
| V10-1.5 | Resource budget model | M1 | Partial | `quota_client`, watcher quota plan | Budget test; monthly CFBD ≤ allowance |
| V10-2.1 | Integrity audits | M2 | Planned | `freshness_monitor` | Seeded-corruption audit test |
| V10-2.2 | Recovery for every workflow class | M2 | Partial | `watch_keeper.recover_missed` (refresh-data, statistics), watcher chain | Fault-injection suite |
| V10-2.3 | Health section | M2 | Planned | monitor-status footer → Data Sources section | Browser test |
| V10-2.4 | Dependency and security checks | M2 | Planned | protected-file guard | CI audit job |
| V10-2.5 | Latency ledger (95%/5 min) | M2 | Partial | watcher latency report, fast-lane receipts | Ledger report over acceptance window |
| V10-2.6 | Rollback self-test | M2 | Planned | `fast_publish` artifacts | Rollback rehearsal receipt |
| V10-3.1 | Continuous forecast evaluation | M3 | Partial | `v5_forecast_evaluation`, report `prediction_accuracy` | 100% of finished authentic forecasts scored |
| V10-3.2 | Calibration and drift alerts | M3 | Planned | calibration bins | Drift alert test |
| V10-3.3 | Challenger tournament | M3 | Partial | `dual_evaluation`, `v8_challenger`, `v7_market_metrics` | Same-game tournament report with intervals |
| V10-3.4 | Recommendation report | M3 | Planned | `v34_promotion` gate | Reproducible report; owner decision record |
| V10-3.5 | Segment accountability UI | M3 | Planned | `PredictionAccountability.tsx`, `ForecastEvidence.tsx` | Browser test |
| V10-4.1 | Team-intelligence contract | M4 | Planned | `ratings`, `v8_stats`, `v6_programs` | Contract test for all FBS teams |
| V10-4.2 | Matchup intelligence | M4 | Partial | `explain_publish` | Every scheduled FBS game covered |
| V10-4.3 | Form and trend detection | M4 | Partial | V8 trend/volatility | Threshold and false-positive tests |
| V10-4.4 | Team Profile panels | M4 | Planned | `TeamProfile.tsx`, `Intelligence.tsx` | Browser and usability tests |
| V10-5.1 | Study registry and pre-registration | M5 | Planned | protocol pattern in `research/v8/evaluation-protocol.json` | Registry schema test |
| V10-5.2 | Reproducibility runner | M5 | Planned | research scripts | CI byte-identical reproduction |
| V10-5.3 | Statistical safeguards | M5 | Partial | as-of contracts, holdouts | Leakage and correction tests |
| V10-5.4 | ≥12 foundational studies | M5 | Planned | `backtest`, `v4_*`, `v34_*`, `v7_validation` | 12 reproduced studies + findings pages |
| V10-5.5 | Scheduled re-runs | M5 | Planned | coordinator | Ledger shows re-runs on new data |
| V10-6.1 | Verified poll history | M6 | Partial | accepted poll history, CPA archive | Integrity + provenance tests per season |
| V10-6.2 | CFP ranking archive | M6 | Partial | `cfp_publish` evidence (2026) | Coverage report with limits |
| V10-6.3 | Ranking intelligence | M6 | Partial | `ranking_depth`, Stock Watch | Weekly publication test |
| V10-6.4 | Trajectory intelligence | M6 | Existing → extend | `v5_program_trajectory` | Contract + browser tests |
| V10-6.5 | Rankings/Teams upgrades | M6 | Planned | `PollRankings.tsx`, `RankingDepth.tsx` | Browser and usability tests |
| V10-7.1 | Verified head-coach history | M7 | Planned | `coaching` | Per-program source test |
| V10-7.2 | Coaching context on profiles | M7 | Planned | `v34_staff_continuity` | Coverage-gated rendering test |
| V10-7.3 | Roster continuity / talent context | M7 | Partial | `talent`, `v34_talent_matchups` | Coverage test |
| V10-7.4 | Documented coverage limits | M7 | Planned | — | Published limits page |
| V10-8.1 | Dynamic playoff/title paths | M8 | Planned | `cfp`, `v6_scenarios` | Simulation cross-check for every contender |
| V10-8.2 | Resumé comparisons | M8 | Planned | report CFP data | Formula tests |
| V10-8.3 | Bracket intelligence | M8 | Partial | `cfp_selections`, `postseason` | Published ≤5 min after selections |
| V10-8.4 | Playoff accountability | M8 | Planned | `cfp` outputs | Post-season scoring report |
| V10-9.1 | Favorite-team briefing | M9 | Planned | `EditorialHome.tsx`, explanations | Renders for every FBS team; browser tests |
| V10-9.2 | Since-last-visit changes | M9 | Planned | local storage | Privacy and unit tests |
| V10-9.3 | Multi-team follow | M9 | Planned | `FavoriteDefaults.tsx` | V9 favorite contract tests unchanged |
| V10-9.4 | Accessibility/privacy review | M9 | Planned | axe checks | Review receipt |
| V10-10.1 | Consolidated acceptance suite | M10 | Planned | existing suites | CI run receipt |
| V10-10.2 | Live production acceptance | M10 | Planned | live verification | Five-width + PWA production receipt |
| V10-10.3 | Release notes and evidence | M10 | Planned | V9 evidence pattern | `docs/V10-RELEASE-ACCEPTANCE.md` |
| V10-10.4 | Zero-cost verification | M10 | Planned | cost guardrails | Cost audit receipt |
| V10-G.1 | Five-minute objective maintained | All | Existing | watcher, fast lane | Latency ledger ≥95% |
| V10-G.2 | No methodology change without approval | All | Existing | promotion gate, protected guard | Guard + decision records |
| V10-G.3 | Authentic records preserved | All | Existing | immutable archives | Archive integrity tests |
| V10-G.4 | Design and navigation preserved | All | Existing | style guards, table standard | Byte-identical guard, browser suites |

## 7. Definition of complete (Version 10)

Version 10 is complete when the owner approves a release candidate demonstrating, with evidence:

- autonomous operational maintenance and safe recovery (M2);
- automated evaluation of all available authentic pregame predictions (M3);
- evidence-backed model improvement recommendations (M3);
- comprehensive team intelligence (M4);
- at least twelve reproducible foundational research studies (M5);
- historical and ranking intelligence (M6);
- verified personnel context within documented coverage limits (M7);
- dynamic championship and playoff intelligence (M8);
- personalized fan intelligence (M9);
- comprehensive regression, security, performance and usability testing (M10);
- zero additional recurring operating costs (M10).
