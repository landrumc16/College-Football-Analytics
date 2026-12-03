# Version 10 master roadmap

**Status:** approved by the owner (December 2, 2026); Pass A in development on `v10-development`. Earlier status: revised roadmap proposed for final owner approval (initiated December 2, 2026; revision 2 incorporates the
owner's final-refinement direction of the same day). No broad implementation until this roadmap is approved; no merge
without explicit owner approval at a tested SHA.

**Vision:** evolve College Football Analytics from a statistics and prediction application into an intelligent,
self-maintaining, self-evaluating and continuously researching college football platform. Version 10 succeeds through
better intelligence (evidence a fan can use, and predictions that improve only when evidence supports it), not more
infrastructure or more statistics.

## 0. Guardrails (apply to every milestone and pass)

| Guardrail | Rule |
|---|---|
| Production first | Version 9 operational acceptance (issue #74), championship weekend (Dec 4–6), Selection Sunday (Dec 6), bowls and the CFP take priority. V10 work happens on `v10-development`; nothing reaches `main` without owner approval at a tested SHA. No V10 deployment during a live game, poll or CFP window unless it fixes a production defect. |
| Cost | Zero additional recurring cost: GitHub Actions (public repository), GitHub Pages, CFBD free tier (1,000 calls/month, shared with basketball), permitted public sources. No paid or unverified AI service (Gemini stays off; `docs/RESEARCH-BOT.md`). |
| Sources | Facts only, attributed. Paywalls, robots.txt and terms are respected (`docs/EVENT-DRIVEN-DATA.md`). CFBD raw data is never redistributed; only derived aggregates are published. ESPN, CBS Sports, USA TODAY, AFCA and Wikipedia adapters stay off. Missing information stays N/A; nothing is invented or imputed into published facts. |
| Methodology | The incumbent prediction method stays authoritative. Experimental models run beside it. **No production methodology change, automatic or otherwise, without documented evidence and explicit owner approval.** No arbitrary model adjustments for personnel or narratives. |
| Records | Authentic first-observed pregame forecasts, verified archives and historical records are immutable. A retrospective calculation is never labelled an archived prediction. |
| Interface | The five destinations stay (Home, Rankings, Teams, Playoffs, Research), along with the navy-and-gold collegiate design, mobile-first navigation, favorite-team personalization, the compact table standard (`web/src/sticky-tables.css`), sticky headers, visible statistics, expandable explanations and Title Case. `style.css` and `editorial-polish.css` stay byte-identical. New intelligence goes into existing sections or replaces weaker content; no new destination. |
| Operations | Five-minute publication objective (≥95% of completed FBS results and new ranking releases; denominator in section 7). Fast lane, newer-information guard, missed-refresh recovery and the watcher chain stay in place. |
| Honesty | Research conclusions and model improvements are never forced; null and negative findings are published. Every classification shows its method, evidence and uncertainty. |

## 1. Repository inventory (December 2, 2026, `main` at `90a3beca`)

| Area | Inventory |
|---|---|
| Python | 119 modules in `src/cfb_analytics`: rating engine, CFP Monte Carlo, acquisition, watcher, research modules V2–V9 |
| Web | 30 React components; five destinations with 19 sections (`web/src/Navigation.tsx`) |
| Tests | 163 Python test files (1,110 tests), 40 browser/unit suites in `web/tests` |
| Workflows | 33 GitHub Actions workflows: watcher chain, data/poll/statistics refresh, fast and full publication, research |
| Data | 2026 CFBD season snapshot and postseason; **966 authentic first-observed 2026 pregame forecasts** (`data/pregame-2026-history.json`; 259 FBS-vs-FBS games scored); verified 2016–2025 team-season records and accepted poll history (`research/archive/verified`, `results`); weekly AP/Coaches archive 2016–2025 (research-only where not independently verified); V7 closing-line archive (derived); V8 2026 per team-game offense/defense counts; recruiting, talent, returning-production and transfer research inputs (V3.4, research-only) |
| Operations | Event watcher with chain + keeper; official calendars (106 schools, 9 conferences); rankings engine (AP, Coaches via CFBD, CFP); CFP selections; calendar-verified bowls; announcement discovery (115 official feeds); fast publication lane; missed-refresh recovery; freshness monitor and alerts |
| Accountability | Archived-forecast scoring (winner accuracy, Brier, log loss, MAE, calibration); V9 accountability evidence; paired walk-forward evaluation (V3, V4, V7, V8); promotion gate (`v34_promotion.py`) |
| Existing fan intelligence | Team Stock Watch, Contenders & Pretenders, Conference Races, Playoff What-If, Program Trajectory, Hype Index, Report Cards, "Why This Prediction?", Compare & What If |

## 2. Intelligence architecture

One **intelligence coordinator** (the existing event watcher) schedules specialized responsibilities. Specialists are
modules called by the coordinator or by existing workflows, not separate bots and not duplicated infrastructure. The
decision loop stays **when → what → publish → verify → stop**.

| Specialist | Responsibility | Built on (existing) | New in V10 |
|---|---|---|---|
| Operations | Integrity, health, safe recovery, resource budget | `event_watcher`, `watch_keeper`, `freshness_monitor`, `fast_publish`, `quota_client` | Health ledger, integrity audits, safe rollback, resource scheduler |
| Acquisition | Results, polls, CFP, selections, bowls, announcements | `official_feeds`, `poll_sources`, `cfp_publish`, `cfp_selections`, `postseason_feeds`, `announcements` | Personnel facts from official announcements (M7) |
| Accountability | Score every authentic forecast; fair comparisons; drift | `forecast_ledger`, `v5_forecast_evaluation`, `paired_benchmark`, `v34_promotion` | Continuous evaluation, drift alerts, recommendation reports |
| Team and national intelligence | Opponent-adjusted profiles and national classifications | `ratings`, `v8_stats`, Stock Watch, Contenders, `v5_program_trajectory` | Team intelligence contract; six national classifications |
| Research laboratory | Registered studies and continuing agenda | `backtest`, `v4_historical`, `v7_validation`, `v8_challenger` protocol | Study registry, scheduler, reproducibility runner, backlog |
| History and rankings | Archives and ranking dynamics | `ranking_depth`, poll archives, `cfp_publish` | Verified archive completion; ranking intelligence |
| Personnel | Verified QB changes, availability, returning production, transfers, coaching | `coaching`, `talent`, `v34_*`, `announcements` | Coverage-gated personnel facts |
| Championship | Playoff and title intelligence | `cfp` Monte Carlo, `v6_scenarios`, `cfp_selections` | Paths, resumés, bracket intelligence, accountability |
| Analyst and briefings | Deterministic answers and favorite-team briefings | `FavoriteDefaults`, `EditorialHome`, explanations | Structured Football Analyst; briefings |

The coordinator owns one **resource scheduler**: every specialist declares its CFBD calls, requests per source and CI
minutes. Production acquisition always takes precedence: research and background processing never run during an event
window, never delay essential monitoring, and never consume protected acquisition capacity (`intelligence.allow`).

## 3. Milestones

Each milestone lists existing, partial and missing capabilities; reuse; dependencies; data and restrictions; cost; risks;
and a definition of complete. Requirement IDs (`V10-x.y`) feed the traceability matrix (section 8).

### M1 — Intelligence Foundation and Infrastructure

- **Existing:** watcher (coordinator), per-artifact contracts, provenance and evidence files, protected-file guard with release manifests, CI suites.
- **Partial:** no single registry of specialists, data contracts or health status; evidence formats differ by version.
- **Missing:**
  - `V10-1.1` specialist registry (name, schedule, inputs, outputs, budget);
  - `V10-1.2` unified data-contract catalogue with schema checks for every published JSON file;
  - `V10-1.3` intelligence ledger: append-only record of specialist decisions, published in aggregate;
  - `V10-1.4` machine-readable traceability with enforcement test;
  - `V10-1.5` resource scheduler and budget model (CFBD, Actions minutes, per-source requests).
- **Reuse:** `event_calendar`, `event_watcher`, `quota_client`, `scripts/verify_protected_changes.py`.
- **Dependencies:** none.
- **Data / restrictions:** internal only.
- **Cost:** $0.
- **Risk:** over-abstraction. The registry is data plus existing functions, not a framework.
- **Complete when:**
  - every published JSON file has a contract checked in CI;
  - specialists run from the registry;
  - the ledger records decisions;
  - the traceability test fails on an unmapped requirement;
  - research never displaces production calls in the scheduler test.

### M2 — Self-Maintaining Data and Application

- **Existing:** chain + keeper, missed-refresh recovery, fast lane with full-build fallback, newer-information guard, freshness alerts, 72-hour staleness contract, derived-analytics pending marker, deploy-time live verification.
- **Partial:** recovery covers the watcher and two refreshes; no scheduled integrity audit; alerts without a health history.
- **Missing:**
  - `V10-2.1` scheduled integrity audits (live files vs repository vs contracts; records vs results; polls vs archives);
  - `V10-2.2` recovery for every scheduled workflow class, rate-limited;
  - `V10-2.3` health view inside Research → Data Sources (existing section);
  - `V10-2.4` dependency and security checks at no cost (pinned actions, npm and Python audits);
  - `V10-2.5` publication-latency ledger with the section 7 denominator, counting missed publications;
  - `V10-2.6` **safe rollback**: restore the last good *application* while rolling *data* forward, so a rollback can never replace newer verified information. Guarded by `deploy-version.json` and the newer-information guard; rehearsed in CI.
- **Reuse:** `watch_keeper`, `freshness_monitor`, `fast_publish`, `derived_freshness`.
- **Dependencies:** M1.
- **Data / restrictions:** none new.
- **Cost:** $0.
- **Risk:** recovery loops. Per-workflow rate limits and the no-stacking rule apply.
- **Complete when:**
  - every injected fault in the adversarial suite recovers automatically;
  - the rollback rehearsal proves newer data survives;
  - seeded corruptions are caught;
  - the latency ledger reports the full denominator.
  - Operational verification is in section 6.

### M3 — Prediction Intelligence and Model Accountability

- **Existing:** 966 authentic 2026 pregame forecasts; scoring and calibration; V9 accountability; paired walk-forward; promotion gate; Standard/Momentum previews; V7 market comparison; V8 challenger with pre-registered protocol.
- **Partial:** evaluation at report build only; coverage 259 of 764 eligible games (archive began mid-season); no drift detection; no recommendation reports.
- **Missing:**
  - `V10-3.1` continuous evaluation of every authentic forecast as games finish, segmented (conference, spread size, home/neutral, week, ranked matchups);
  - `V10-3.2` calibration and drift monitoring with alerts;
  - `V10-3.3` **fair challenger tournament**: every model scored on the identical game set, using only information available at the same pregame cutoff, with retrospective forecasts labelled and never mixed with authentic ones;
  - `V10-3.4` evidence-backed recommendation reports (measured gain, intervals, risks, required owner decision). A recommendation may be "no change";
  - `V10-3.5` segment accountability in Research → Prediction Accuracy (existing section).
- **Reuse:** `forecast_ledger`, `v5_forecast_evaluation`, `paired_benchmark`, `dual_evaluation`, `v8_challenger`, `v34_promotion`, `v7_market_metrics`.
- **Dependencies:** M1.
- **Data / restrictions:** authentic forecasts only from the archive; closing lines derived-only.
- **Cost:** $0.
- **Risk:** small samples (one partial authentic season). Intervals are reported; no promotion on one season's evidence.
- **Complete when:**
  - 100% of finished games with an authentic forecast are scored within one refresh;
  - drift alerts are tested;
  - the tournament passes the equivalence-of-information test;
  - at least one recommendation report is reproducible (its conclusion may be no change).

### M4 — Advanced Team and National Intelligence

- **Existing:** opponent-adjusted ratings; V8 offense/defense (raw, opponent-adjusted, situational, trend, volatility); Team Profiles, Compare & What If, Report Cards, explanations; **Team Stock Watch** and **Contenders & Pretenders**.
- **Partial:** team intelligence is spread across components; Stock Watch and Contenders use descriptive rules without published uncertainty.
- **Missing (team):**
  - `V10-4.1` one team-intelligence contract per team (strength, efficiency, schedule, form, volatility, outlook);
  - `V10-4.2` opponent-adjusted matchup intelligence for every upcoming game (compatibility of strengths and weaknesses);
  - `V10-4.3` form and trend detection with significance thresholds;
  - `V10-4.4` Team Profile reorganized into compact intelligence panels.
- **Missing (national; shared with M6):** six classifications, each with a documented method, supporting evidence and uncertainty, published only when its supporting study (M5) supports it.

| ID | Classification | Built on | Evidence and uncertainty |
|---|---|---|---|
| `V10-4.5` | Emerging contenders | Stock Watch, ratings trend, CFP Monte Carlo | Study R2/R7; probability change with interval |
| `V10-4.6` | Vulnerable contenders | Contenders & Pretenders, volatility, close-game record | Study R5; backtested hit rate |
| `V10-4.7` | Misleading win-loss records | Record vs opponent-adjusted strength, close games, turnover margin | Study R5; expected wins vs actual, interval |
| `V10-4.8` | Upset watch | Incumbent probability plus matchup compatibility | Study R3/R6; calibrated upset rate by tier |
| `V10-4.9` | Championship-caliber profiles | Opponent-adjusted offense/defense thresholds | Study R4; share of past champions meeting the profile |
| `V10-4.10` | Meaningful improvement and decline | Trajectory, in-season trend | Study R7/R8; change beyond noise threshold |

- **Reuse:** `ratings`, `v8_stats`, `explain_publish`, `v6_programs`, Stock Watch, Contenders, `cfp`.
- **Dependencies:** M1; M3 (honest uncertainty); M5 studies for national classifications.
- **Data / restrictions:** CFBD within quota (derived only).
- **Cost:** $0.
- **Risk:** clutter and overconfident labels. Mitigations:
  - replace, don't append;
  - a classification with insufficient evidence is not shown;
  - usability gate.
- **Complete when:**
  - every FBS team has a validated intelligence record;
  - matchup intelligence covers every scheduled FBS game;
  - each published classification links to its method and study, with uncertainty;
  - usability tests pass (section 7).

### M5 — Autonomous Football Research Laboratory

- **Existing:** leakage-safe backtest; walk-forward protocols (V3/V4/V7/V8); as-of historical contracts; recruiting/talent, Elo, recency and strength-blend studies.
- **Partial:** one-off scripts with varied formats; no registry, pre-registration, scheduler or reproduction.
- **Missing:**
  - `V10-5.1` **study registry and pre-registration**: hypothesis, data manifest with content hashes, as-of cutoff, method, holdout seasons, decision rule, budget;
  - `V10-5.2` reproducibility runner in CI (re-runs reproduce published numbers);
  - `V10-5.3` statistical safeguards: holdout seasons, multiple-comparison control, effect sizes with intervals, leakage tests;
  - `V10-5.4` **at least twelve foundational studies** (below);
  - `V10-5.5` **continuing research agenda** (below);
  - `V10-5.6` findings in Research → Historical Research (existing section), plain language, null results included.
- **Foundational studies.** Prioritized by fan-intelligence or prediction value. Verified 2016–2025 data unless stated; each names the classification or model question it serves.

| # | Study | Question | Serves |
|---|---|---|---|
| R1 | Momentum and future performance | Do recent results or opponent-adjusted trends predict the next games beyond season strength? | Momentum model (M3), form (V10-4.3) |
| R2 | Opponent-adjusted offense/defense predictive value | Which adjusted measures predict future margins, and how early in a season? | Team intelligence, challenger features |
| R3 | Upset characteristics | What pregame profiles precede upsets at each probability tier? | Upset watch (V10-4.8) |
| R4 | Championship-caliber statistical profiles | What adjusted offense/defense profiles did eventual champions and finalists share, and how early? | V10-4.9 |
| R5 | Turnover and close-game sustainability | Do turnover margin and one-score records persist or regress within and across seasons? | Misleading records, vulnerable contenders |
| R6 | Matchup compatibility | Do specific strength-vs-weakness pairings explain margins beyond ratings? | Matchup intelligence (V10-4.2) |
| R7 | Emerging program strength | Which signals precede sustained program rises (multi-season)? | Emerging contenders, improvement |
| R8 | Regression and decline | Which signals precede declines; how much regression follows extreme seasons? | Decline (V10-4.10), trajectory |
| R9 | Pregame calibration of the incumbent | Where is the incumbent over- or under-confident (authentic 2026 plus labelled retrospective)? | Accountability (M3) |
| R10 | Home-field advantage by era, conference and travel | Has home edge changed, and does a single constant fit? | Model recommendation |
| R11 | Preseason expectation vs outcome | How informative are preseason polls (Hype calibration)? | Hype Index, Program Trajectory |
| R12 | Poll and committee movement | How do AP and CFP rankings move after results by rank and opponent? | Ranking intelligence (M6) |
| R13 | Model vs closing-line accuracy | Where does the market add information the model lacks (derived archive)? | Model recommendations |
| R14 | Personnel effects | First-season coach and verified QB-change effects within documented coverage | Personnel context (M7) |

- **Continuing research agenda (`V10-5.5`).** The laboratory does not stop at twelve studies:
  - **Backlog sources:** model weaknesses (M3 segments and drift), unexplained trends (integrity and intelligence anomalies), new historical data (M6), previous findings (follow-up questions), and hypotheses approved by the owner.
  - **Execution:** the coordinator schedules registered tasks within the resource budget (off-peak, never during event windows). Results append to the registry; null findings are preserved.
  - **Recommendations:** every study ends with recommended next research. A study that would change production produces a recommendation report for owner decision. **Nothing changes production automatically.**
- **Reuse:** `backtest`, `v4_historical`, `v4_season_strength`, `v34_*`, `v7_validation`, `v8_challenger`, `scripts/*research*`.
- **Dependencies:** M1; **data preparation DP** (section 4) for historical inputs. Research execution never waits on M6 ranking intelligence; M6 waits on DP only.
- **Data / restrictions:** verified archives; research-only seasons labelled; CFBD-derived aggregates only.
- **Cost:** $0.
- **Risk:** p-hacking and overfitting. Mitigations: pre-registration, holdouts, correction, published nulls.
- **Complete when:**
  - ≥12 studies are registered, pre-registered and reproduced in CI, with intervals and leakage tests;
  - findings are published (nulls included);
  - the agenda has executed at least one automatically scheduled follow-up within budget;
  - the backlog shows recommended next studies.

### M6 — Historical and Ranking Intelligence

- **Existing:** verified 2016–2025 records; accepted poll history; weekly AP/Coaches archive; ranking depth; Hype Index; trajectory; program directory; report cards; Team Stock Watch.
- **Partial:** historical CFP rankings not archived beyond 2026; 2025 preseason poll excluded pending authentic ingestion; research-only poll seasons.
- **Data preparation (DP; feeds M5 and M6):**
  - `V10-6.1` complete verified poll history (authentic preseason polls; AP verified against College Poll Archive);
  - `V10-6.2` CFP ranking archive (official releases, 2014– where permitted sources allow; limits documented);
  - `V10-6.6` historical game-level adjusted statistics for studies, paced within CFBD quota.
- **Intelligence:**
  - `V10-6.3` ranking intelligence: movement explanations, resumé metrics, committee-vs-model alignment;
  - `V10-6.4` trajectory intelligence with era context;
  - `V10-6.5` Rankings and Teams sections upgraded in place.
  - National classifications `V10-4.5`–`V10-4.10` are shared with M4.
- **Reuse:** `ranking_depth`, `poll_sources`, `cfp_publish`, `v5_program_*`, `v4_program_*`, archives.
- **Dependencies:** M1 (DP); M5 studies R11/R12 (intelligence).
- **Data / restrictions:** College Poll Archive (10 s crawl delay), official CFP releases (30 s), NCAA.com facts, CFBD within quota; no Wikipedia or ESPN.
- **Cost:** $0. Backfill is paced over weeks.
- **Risk:** source gaps. Missing data stays N/A with documented limits.
- **Complete when:**
  - every archived season passes integrity checks with provenance;
  - ranking intelligence is published weekly for ranked teams;
  - historical coverage limits are published.

### M7 — Personnel and Coaching Intelligence

- **Existing:** time-safe coaching observations (`coaching.py`); staff continuity research; talent, transfer and returning-production research inputs (`talent.py`, `v34_talent_matchups.py`); lineup advisory research (verified changes only).
- **Partial:** research-only; not published; no verified personnel dataset.
- **Missing (explicit requirements):**

| ID | Requirement | Permitted sources | Coverage and limits |
|---|---|---|---|
| `V10-7.1` | **Verified quarterback changes** (starter changes and season-ending changes) | Official school/conference announcements (announcement discovery); official post-game reports naming the starter | Recorded only when an official source names the starter. **Passing attempts or other statistics alone never establish a starting quarterback.** |
| `V10-7.2` | **Significant officially reported player availability** | Official availability reports where a conference or school publishes them; official announcements | Only where an official report exists; no rumor, social media or unofficial injury sources; coverage by conference documented |
| `V10-7.3` | **Returning production** | CFBD returning-production data (derived) | Seasons and teams CFBD covers; derived only |
| `V10-7.4` | **Transfer changes** | CFBD transfer data (derived); official announcements | Public commitment facts only; no personal data beyond public roster facts |
| `V10-7.5` | **Coaching changes** (head coach; coordinators where officially announced) | CFBD coaches data; official announcements (seen live Dec 1: Baylor, Cal hires) | Head coaches fully; coordinators only when officially announced |
| `V10-7.6` | **Coverage and limitations** published | — | Per-season, per-conference coverage table |

- **Use:** context on Team Profiles, matchups and briefings, plus research (R14). **No personnel adjustment to the incumbent model** without a study-backed recommendation and owner approval. Unknown personnel stays N/A.
- **Reuse:** `coaching`, `v34_staff_continuity`, `talent`, `v34_talent_matchups`, `announcements`.
- **Dependencies:** M1, M4.
- **Cost:** $0 (paced CFBD calls).
- **Risks:**
  - privacy: public professional facts only;
  - uneven official reporting across conferences: coverage published, gaps stay N/A.
- **Complete when:**
  - every published personnel fact has a source and timestamp;
  - coverage tables are published;
  - nothing unverified is shown;
  - no model adjustment exists without approval.

### M8 — Championship and Playoff Intelligence

- **Existing:** 10,000-season CFP Monte Carlo; conference races; contenders; playoff what-if; official selections (12-team rules); first round; calendar-verified bowls; CFP rankings acquisition.
- **Partial:** no dynamic paths, resumé comparisons, bracket intelligence or playoff accountability.
- **Missing:**
  - `V10-8.1` dynamic paths to the playoff and conference titles. **Mathematical elimination and guaranteed qualification require deterministic verification** (exhaustive enumeration or proof over the remaining outcomes under the official rules); simulation supplies probabilities only, never clinch or elimination claims;
  - `V10-8.2` resumé comparisons for bubble teams (transparent formulas; M6 resumé metrics);
  - `V10-8.3` bracket intelligence after selections (M4 matchup intelligence and incumbent probabilities) within the 5-minute objective;
  - `V10-8.4` playoff accountability: probabilities vs actual selections and results.
- **Reuse:** `cfp`, `v6_scenarios`, `cfp_selections`, `postseason`, `PlayoffScenarios.tsx`.
- **Dependencies:** **M4** (matchup intelligence, classifications) and **M6** (resumé and ranking intelligence); M3 for accountability. M8 therefore follows Pass B and DP (section 4).
- **Cost:** $0.
- **Risk:** path-search complexity. Bounded search, each path verified by simulation.
- **Complete when:**
  - clinch and elimination claims are proven deterministically, and probabilities match simulation, for every contender in replay of the archived 2026 season;
  - bracket intelligence publishes within 5 minutes in a replayed Selection Sunday;
  - operational verification follows on the next live Selection Sunday (section 6).

### M9 — Personalized Fan Intelligence and Structured Football Analyst

- **Existing:** favorite-team defaults and storage (V9); editorial home; explanations; PWA; consented privacy-conscious analytics.
- **Partial:** favorites drive defaults; no briefing and no question answering.
- **Missing:**
  - `V10-9.1` deterministic favorite-team briefing on Home (this week, what changed, what to watch, playoff path), from M3/M4/M6/M7/M8 outputs;
  - `V10-9.2` "since your last visit" changes, stored locally only;
  - `V10-9.3` optional multi-team follow (existing storage and precedence unchanged);
  - `V10-9.4` accessibility and privacy review;
  - `V10-9.5` **Structured Football Analyst**: deterministic question answering over the verified database and published analytical outputs. No paid AI service, no server: it runs in the browser on published JSON.
    - **Recognized intents:** team strength; momentum and form; weaknesses; matchup ("How does Texas Tech match up with Utah?"); historical comparison; prediction accuracy; playoff implications; personnel context.
    - **Method:** intents are parsed with a grammar of supported question forms and team aliases. Each intent maps to one existing data function.
    - **Answers:** each answer states its facts, uncertainty and sources, and links to the existing section that holds the detail. Unsupported questions say so and suggest supported forms. Nothing is generated beyond verified data.
    - **Placement:** one Analyst entry reached from the existing global search on Home and Teams (no new destination, no duplicated tables).
- **Reuse:** `FavoriteDefaults.tsx`, `EditorialHome.tsx`, `SchoolSearch.tsx`, explanations, `richText`.
- **Dependencies:** M4, M6, M7, M8 (for content); M3 (accuracy answers).
- **Data / restrictions:** no personal data leaves the device; analytics consent unchanged.
- **Cost:** $0.
- **Risk:** misleading free-text expectations. Mitigation: explicit supported question forms; every answer cites its data.
- **Complete when:**
  - briefings render for every FBS team;
  - the Analyst answers the supported intent catalogue (golden-question test set, 100% exact expected facts) and declines unsupported forms;
  - V9 favorite contracts are unchanged;
  - privacy and accessibility reviews pass;
  - usability (section 7) passes.

### M10 — Comprehensive Acceptance and Release

- `V10-10.1` consolidated acceptance suite: regression, security, performance, accessibility, PWA, data integrity, research reproduction, Analyst golden questions.
- `V10-10.2` human usability testing (section 7).
- `V10-10.3` release notes and evidence receipt.
- `V10-10.4` zero-cost verification.
- `V10-10.5` capability status report: implemented / tested / deployed / operationally verified, per requirement.
- **Dependencies:** M1–M9.
- **Complete when:** every traceability row is at least *deployed* with passing evidence; the operational-verification plan is approved for rows awaiting live events; the owner approves the release candidate.

## 4. Execution: five passes, parallel workstreams, shortest responsible path

All ten milestones remain; execution is organized into five substantial passes. **Development completion** (implemented,
tested, deployed on approval) is separated from **seasonal production verification** (behavior observed in live events),
so development is not held until the 2027 season.

| Pass | Milestones | Delivers | Depends on | Target window (development) |
|---|---|---|---|---|
| **A — Intelligent Foundation** | M1, M2 | Registry, contracts, ledger, scheduler, audits, recovery, safe rollback, latency ledger | — | Starts after Selection Sunday; about 2–3 weeks, deploying outside game and CFP windows |
| **DP — Data preparation** (workstream) | M6 data part (V10-6.1, 6.2, 6.6) | Verified poll and CFP archives, historical adjusted statistics | M1 contracts | Starts with Pass A; paced by crawl delays and the CFBD month; runs in parallel through Pass C |
| **B — Predictive Intelligence** | M3, M4 (team: 4.1–4.4) | Continuous accountability, fair tournament, recommendations, team intelligence, matchups | A | About 3–4 weeks after A (January 2027) |
| **C — Research and Historical Intelligence** | M5, M6 intelligence, M7, M4 national classifications (4.5–4.10) | ≥12 studies, continuing agenda, ranking intelligence, personnel facts, classifications backed by studies | A, DP; B for model-question studies | About 4–6 weeks; studies run in parallel within budget |
| **D — Fan-Facing Intelligence** | M8, M9 | Paths, resumés, bracket intelligence, briefings, Structured Football Analyst | B, C (M4 and M6 outputs) | About 3–4 weeks |
| **E — Integration and Acceptance** | M10 | Consolidated acceptance, human usability tests, release candidate | A–D | About 2 weeks |

**Circular dependency resolved:** M5 research execution depends only on DP (data preparation), not on M6 intelligence.
M6 intelligence depends on DP and on M5 studies R11/R12. **M8 sequencing corrected:** M8 is in Pass D, after M4
(Pass B) and M6/classifications (Pass C).

**Parallel workstreams:**
1. Operations (A, then maintenance).
2. Data preparation (DP, continuous, paced).
3. Models and accountability (B).
4. Research (C, scheduler-driven).
5. Front end. Interface work for each pass starts once that pass's data contracts are fixed, so it overlaps the pass's back-end work.

**Shortest responsible path:** A → B → C (national classifications) → D → E, with DP and studies overlapping A–C.
Development can be complete in roughly 4 months (about April 2027), not August. Items that need live events (game-day
latency, live Selection Sunday, bowl and CFP behavior) are verified operationally during the 2027 season, or earlier
where replay of the archived 2026 season gives equivalent evidence.

## 5. Testing requirements (every pass)

- **Unit and contract tests:** for every new module and data file (schema, provenance, invariants).
- **Leakage tests:** for every model and study (as-of cutoffs, holdout seasons). **Fair comparison tests** assert identical game sets and pregame information cutoffs.
- **Reproducibility:** CI re-runs registered studies and checks published numbers.
- **Browser automation:** journeys at 375/390/430/768/1536 px; PWA install, update, offline and recovery; `table-usability.mjs`; Title Case audit; axe accessibility checks.
- **Performance budgets:** bundle, page weight, CPU benchmark (median of 3).
- **Security:** pinned actions, dependency audits, no secrets, least-privilege permissions, protected-file guard.
- **Operations:** adversarial reliability suite, rollback rehearsal, latency ledger.
- **Analyst:** golden-question set with exact expected facts; refusal tests for unsupported forms.
- **Reporting:** what ran, what passed, what remains unverified.

## 6. Capability status levels

Every requirement is reported at exactly one level, never higher than its evidence:

| Level | Meaning | Evidence |
|---|---|---|
| Planned | In this roadmap | — |
| Implemented | Code merged to `v10-development` | Commit |
| Tested | Automated tests pass in CI | CI run |
| Deployed | Live on production after owner approval | Deployment receipt and live check |
| Operationally verified | Observed working in real events over its acceptance window | Ledger or receipt from live operation |

## 7. Acceptance standards

**Latency (five-minute objective).**
- **Denominator:** every completed FBS game and every new ranking release (AP, Coaches, CFP weekly and final, official CFP selections) in the acceptance window. Each is timed from authoritative availability (official publisher or authoritative release) to the live site.
- **Numerator:** items live within 5 minutes.
- **Missed and late publications count as failures**, including items that never published and the Coaches Poll when only CFBD supplies it.
- No exclusions except documented source outages, which are reported separately and never removed silently.
- The latency ledger (V10-2.5) computes this automatically.
- **The 95% objective remains unverified until the window holds representative production evidence** (at least 100 completed FBS games and 6 ranking releases), however good the percentage looks.

**Safe rollback.** Rollback restores application code only; verified data always rolls forward. A rollback can never
deploy a commit older than the live verified data (newer-information guard). Rehearsed in CI.

**Fair model comparisons.** Identical game sets; information restricted to the same pregame cutoff; authentic archived
forecasts kept separate from retrospective replays; intervals reported; no promotion without owner approval.

**Reproducible research.** Pre-registration, data manifests with hashes, holdout seasons, multiple-comparison control,
effect sizes with intervals, leakage tests, CI reproduction. Conclusions are never forced; nulls are published.

**Usability:**
- **Automated browser testing:** CI at five widths, PWA, tables, accessibility checks.
- **Human usability testing** (distinct, required): task-based sessions with real fans (for example the beta group, issue #27; volunteers at no cost) on their own phones. Tasks include finding a team's briefing, asking the Analyst a matchup question, reading the playoff path and comparing teams. Success rates, time and issues are recorded, and findings are fixed or documented before release.

**Accessibility and devices:** axe checks in CI and manual keyboard/screen-reader spot checks. Physical-device limits
are stated explicitly; automated device profiles are emulation (V9 accepted limitation), and human sessions on real
devices are recorded with the device list.

## 8. Traceability matrix

All rows are at **Planned** unless marked otherwise. "Existing" rows are already deployed and operationally verified
before V10, with the evidence named. The M1 traceability test (V10-1.4) enforces that every row reaches its level with
evidence.

| ID | Requirement | M | Pass | Level now | Implementation (reuse → new) | Acceptance evidence |
|---|---|---|---|---|---|---|
| V10-1.1 | Specialist registry | M1 | A | Tested (Pass A) | `event_watcher` → registry | Registry validated in CI; scheduler and keeper recovery driven by it |
| V10-1.2 | Data-contract catalogue | M1 | A | Tested (Pass A) | per-artifact checks → catalogue | CI contract test over every published JSON |
| V10-1.3 | Intelligence ledger | M1 | A | Tested (Pass A) | event ledger → unified ledger | Append-only schema tests |
| V10-1.4 | Traceability enforcement | M1 | A | Tested (Pass A) | this table → machine-readable | Fails on unmapped requirement |
| V10-1.5 | Resource scheduler | M1 | A | Tested (Pass A) | `quota_client`, watcher quota plan | Research never displaces production (test) |
| V10-2.1 | Integrity audits | M2 | A | Tested (Pass A) | `freshness_monitor` | Seeded-corruption test |
| V10-2.2 | Recovery for all scheduled workflows | M2 | A | Tested (Pass A) | `watch_keeper.recover_missed`, chain | Fault-injection suite |
| V10-2.3 | Health view | M2 | A | Tested (Pass A) | monitor-status → Data Sources | Browser test |
| V10-2.4 | Dependency/security checks | M2 | A | Tested (Pass A) | protected guard | CI audit job |
| V10-2.5 | Latency ledger with full denominator | M2 | A | Tested (Pass A) | watcher latency, fast-lane receipts | Ledger includes misses; window report |
| V10-2.6 | Safe rollback | M2 | A | Tested (Pass A) | `fast_publish` guard | Rollback rehearsal keeps newer data |
| V10-3.1 | Continuous forecast evaluation | M3 | B | Partial | `v5_forecast_evaluation` | 100% of finished authentic forecasts scored |
| V10-3.2 | Calibration and drift alerts | M3 | B | Planned | calibration bins | Drift alert test |
| V10-3.3 | Fair challenger tournament | M3 | B | Partial | `dual_evaluation`, `v8_challenger`, `v7_market_metrics` | Equivalent-information test; intervals |
| V10-3.4 | Recommendation reports | M3 | B | Planned | `v34_promotion` | Reproducible report; owner decision record |
| V10-3.5 | Segment accountability view | M3 | B | Planned | `PredictionAccountability.tsx` | Browser test |
| V10-4.1 | Team intelligence contract | M4 | B | Planned | `ratings`, `v8_stats` | Contract test, all FBS teams |
| V10-4.2 | Matchup intelligence | M4 | B | Partial | `explain_publish` | Every scheduled FBS game |
| V10-4.3 | Form and trend detection | M4 | B | Partial | V8 trend/volatility | Threshold tests (R1) |
| V10-4.4 | Team Profile panels | M4 | B | Planned | `TeamProfile.tsx` | Browser + usability |
| V10-4.5 | Emerging contenders | M4/M6 | C | Implemented (Pass C) | Stock Watch, `cfp` | `national_intelligence.emerging_programs`; R7 supported historical finding (reused holdout); cutoff is an untested threshold |
| V10-4.6 | Vulnerable contenders | M4/M6 | C | Implemented (Pass C) | Contenders & Pretenders | `vulnerable_contenders`; R5 and R8 supported historical findings (reused holdout); cutoffs untested |
| V10-4.7 | Misleading records | M4/M6 | C | Implemented (Pass C) | ratings, close-game data | Team outlook verdict surfaced nationally; R5/R7 evidence |
| V10-4.8 | Upset watch | M4/M6 | C | Implemented (Pass C) | incumbent probabilities | `upset_watch`; R3 explosive-underdog trait a supported historical finding (reused holdout, FDR-controlled); 80% favorite cutoff untested; probabilities unchanged |
| V10-4.9 | Championship-caliber profiles | M4/M6 | C | Implemented, descriptive (Pass C) | V8 adjusted stats | `championship_profile`; R4 not supported (45% share, 95% 27–64%), so labelled descriptive |
| V10-4.10 | Improvement and decline | M4/M6 | C | Partial | trajectory, Stock Watch | Pass B direction + R7/R8 regression evidence; multi-season decline view not extended |
| V10-5.1 | Study registry and pre-registration | M5 | C | Implemented (Pass C) | V8 protocol pattern | `operations/research-registry.json`; `test_registry_preregisters_every_study_and_records_holdout_reuse` |
| V10-5.2 | Reproducibility runner | M5 | C | Implemented (Pass C) | research scripts | `lab.runner check` (pytest + weekly workflow) reproduces all 15 results byte-identically |
| V10-5.3 | Statistical safeguards | M5 | C | Implemented (Pass C) | as-of contracts | Season-clustered bootstrap, BH families, reused-holdout ledger, agenda train-only CV test |
| V10-5.4 | ≥12 foundational studies (R1–R14) | M5 | C | Implemented (Pass C) | `backtest`, `v4_*`, `v34_*`, `v7_validation` | 14 studies run (6 supported on the reused holdout, 6 null, 2 descriptive) in `research/v10/studies`; none independently confirmed |
| V10-5.5 | Continuing research agenda | M5 | C | Implemented (Pass C) | coordinator scheduler | `lab.agenda` generates/executes within budget; `v10-research.yml` weekly; retry + ledger tests |
| V10-5.6 | Findings publication (nulls included) | M5 | C | Implemented (Pass C) | `HistoricalResults.tsx` | Research → Historical Research → Research Laboratory; Playwright phone/desktop check, no console errors |
| V10-5.7 | Prospective confirmation: combined adjusted measures (R15) | M5 | C | Registered and frozen (Pass C) | agenda A-4de1746e70 | Design, ridge (800, chosen by leave-one-season-out from a fixed grid), coefficients and gap-only baseline frozen before 2027 data; one evaluation on 2027 games after 2028-01-25; ≥300 games, interval below 0 and ≥0.10-point RMSE gain; no promotion without owner approval |
| V10-6.1 | Verified poll history | M6 | DP | Partial | accepted history, CPA archive | Integrity + provenance per season |
| V10-6.2 | CFP ranking archive | M6 | DP | Partial | `cfp_publish` evidence | Coverage report with limits |
| V10-6.3 | Ranking intelligence | M6 | C | Implemented (Pass C) | `ranking_depth`, Stock Watch | R12 poll movement + 2026 ranking movement view |
| V10-6.4 | Trajectory intelligence | M6 | C | Existing → extend | `v5_program_trajectory` | Contract + browser |
| V10-6.5 | Rankings/Teams upgrades | M6 | C | Partial | `PollRankings.tsx`, `RankingDepth.tsx` | National intelligence in Contenders & Pretenders; Rankings views unchanged |
| V10-6.6 | Historical adjusted statistics | M6 | DP | Partial | `v8_sources`, quota pacing | Season adjusted EPA ranks 2016–2025 from retained team-games (comparisons, R4); no new acquisition |
| V10-7.1 | Verified QB changes | M7 | C | Unknown by rule | `announcements`, CFBD player stats | No verified starter source retained; shown as unknown; passing attempts never used |
| V10-7.2 | Official player availability | M7 | C | Unknown by rule | `announcements` | No official availability source retained; shown as unknown |
| V10-7.3 | Returning production | M7 | C | Scheduled | `talent` | CFBD /player/returning acquisition built, gated to ≥2026-12-07 and background budget |
| V10-7.4 | Transfer changes | M7 | C | Scheduled | `v34_talent_matchups` | CFBD /player/portal acquisition built, same gates |
| V10-7.5 | Coaching changes | M7 | C | Implemented (Pass C) | `coaching`, `announcements` | Head-coach continuity 2016–2026 (V6 foundation); R14 study; team profile context |
| V10-7.6 | Coverage and limitations | M7 | C | Implemented (Pass C) | — | `v10-personnel.json` coverage table in Research Laboratory |
| V10-8.1 | Playoff and title paths | M8 | D | Implemented (Pass D RC) | `cfp`, `qualification`, `playoff_paths` | Every remaining verified title-game outcome enumerated (1,024 over 10 games); committee discretion named; simulation cross-check with no contradictions; point-in-time 2026 replay (`docs/evidence/v10/playoff-replay-2026.json`) |
| V10-8.2 | Resumé comparisons | M8 | D | Implemented (Pass D RC) | M6 resumé metrics | Bubble résumés; formula tests; replayed at each 2026 CFP release |
| V10-8.3 | Bracket intelligence | M8 | D | Implemented; live pending | `cfp_selections`, `postseason` | Field computation ≈5 ms in replay (`bracket-latency-replay.json`); live 5-minute measurement on Selection Sunday, Dec 6 |
| V10-8.4 | Playoff accountability | M8 | D | Implemented; live pending | `cfp` outputs | Pre-selection forecasts retained; scoring runs after official selections |
| V10-9.1 | Favorite-team briefing | M9 | D | Implemented (Pass D RC) | existing Home brief (`IntelligenceBrief`); `EditorialHome.tsx` unchanged | One collapsed line on Home; 138 teams briefed; five widths; Home 128px shorter with production data |
| V10-9.2 | Since-last-visit changes | M9 | D | Implemented (Pass D RC) | local storage | Browser-only snapshots; unit + browser tests |
| V10-9.3 | Multi-team follow | M9 | D | Implemented (Pass D RC) | `FavoriteDefaults.tsx` | All saved teams or first only; favorite storage unchanged |
| V10-9.4 | Accessibility/privacy review | M9 | D | Implemented (Pass D RC) | axe-core 4.10.3 | `accessibility-pass-d.mjs` in CI: scoped and whole-page WCAG 2.1 AA zero violations, keyboard, focus, 44px targets, 200% text; `docs/evidence/v10/accessibility-pass-d.json` |
| V10-9.5 | Structured Football Analyst | M9 | D | Implemented (Pass D RC); usability pending | `SchoolSearch.tsx`, published JSON | Free text from Home and the site search; 12 categories; 45/45 golden and refusal questions; 1,518 answers over published data; human usability sessions pending |
| V10-10.1 | Consolidated acceptance suite | M10 | E | Planned | existing suites | CI receipt |
| V10-10.2 | Human usability testing | M10 | E | Planned | beta group (#27) | Session records with devices |
| V10-10.3 | Release notes and evidence | M10 | E | Planned | V9 pattern | `docs/V10-RELEASE-ACCEPTANCE.md` |
| V10-10.4 | Zero-cost verification | M10 | E | Planned | guardrails | Cost audit |
| V10-10.5 | Capability status report | M10 | E | Planned | section 6 levels | Per-requirement status |
| V10-G.1 | Five-minute objective (full denominator) | All | — | Existing (verified) | watcher, fast lane | Latency ledger ≥95% |
| V10-G.2 | No methodology change without approval | All | — | Existing (verified) | promotion gate, guard | Decision records |
| V10-G.3 | Authentic records preserved | All | — | Existing (verified) | immutable archives | Archive integrity tests |
| V10-G.4 | Design and navigation preserved | All | — | Existing (verified) | style guards, table standard | Byte-identical guard, browser suites |
| V10-G.5 | V9 acceptance and issue #74 completed first | All | 0 | In progress | production monitoring | Post-Selection Sunday acceptance report |

## 9. Definition of complete (Version 10)

Version 10 is complete when the owner approves a release candidate that demonstrates, with evidence at the stated level:

| Outcome | Minimum level at release | Operational verification |
|---|---|---|
| Autonomous maintenance and safe recovery (M2) | Deployed | Event-cycle ledger with zero manual interventions |
| Automated evaluation of all available authentic pregame predictions (M3) | Deployed | Next live games scored automatically |
| Evidence-backed model improvement recommendations (M3); "no change" is valid | Tested | — |
| Comprehensive team and national intelligence, with method and uncertainty (M4) | Deployed | Weekly publication in season |
| ≥12 reproducible foundational studies and a continuing research agenda (M5) | Deployed | Scheduled follow-up executed |
| Historical and ranking intelligence (M6) | Deployed | Weekly ranking intelligence in season |
| Verified personnel context within documented coverage (M7) | Deployed | Coverage tables current |
| Dynamic championship and playoff intelligence (M8) | Deployed (2026 replay) | Next live Selection Sunday |
| Personalized briefings and Structured Football Analyst (M9) | Deployed | Human usability sessions |
| Regression, security, performance, accessibility and human usability testing (M10) | Tested | — |
| Zero additional recurring cost | Verified | Cost audit |
