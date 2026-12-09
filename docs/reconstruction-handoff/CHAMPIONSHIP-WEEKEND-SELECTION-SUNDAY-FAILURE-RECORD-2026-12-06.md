# Championship weekend and Selection Sunday: operational failure record (Dec 4–6, 2026)

**Purpose:** evidence for the foundational reconstruction initiative (ChatGPT Work).

**Scope:** every failure from Friday's conference championships through Selection Sunday. For each, the record gives the stage, root cause, detection, recovery time and architectural implication.

**Conventions**
- All times are UTC.
- **"Live"** means public availability, confirmed from live files and the origin `last-modified` header.
- A workflow "success" is never counted as publication.
- Unknown values stay unknown.

**Operational acceptance:** Friday, Saturday and Selection Sunday all **failed**. Nothing here is retroactively reclassified.

## 1. Four stages measured separately

| Stage | Definition | Evidence used |
|---|---|---|
| **Acquisition** | The pipeline obtained the source fact (CFBD final, poll, NCAA bracket) | Refresh run logs, snapshot `retrieved_at`, acquisition step output |
| **Repository publication** | The fact was committed to `main` | Commit time on `main` |
| **Deployment** | A Pages deployment carrying that commit completed | Full-lane deploy job completion; the fast-lane record only when it actually deployed |
| **Public availability** | The public site served it | Live JSON content and the origin `last-modified` header |

**Not available from any permitted source:**
- the actual completion time of each game;
- the official CFP announcement time.

So completion-to-live and release-to-live latency are **unknown** throughout.

## 2. Failure inventory

### F1. Friday: refresh gate failed once title games were played (acquisition OK; repository publication blocked)
- **When:** 02:18 – 06:41 UTC, Dec 5. Eight consecutive refreshes failed (runs `47466745264` to `47483528293`).
- **Root cause:** ten Python tests read live `data/` and assumed the title games were unplayed:
  - a title game still to be simulated;
  - no team clinched;
  - statistics current for every team.

  The refresh runs pytest on the data it is about to publish, so the first real title-game final made every refresh fail and publish nothing.
- **What was healthy:** CFBD had each final within minutes; detection triggered refreshes; the fast lane and deployment worked.
- **Stages:**
  - Acquisition: OK.
  - Repository publication: **blocked**.
  - Deployment and public availability: only provisional rapid-lane scores, in a collapsed Home panel.
- **Recovery:** PR #141 (test inputs only), owner-merged at 06:22:46.
  - First verified finals live at **06:41:50**.
  - That is **4 h 23 m** after the first failed refresh.
- **Follow-up:** PR #142 (owner-merged at 12:13:19) for the "after the regular season ends" stage.
- **Implication:** a publication gate that tests live, changing data against fixed season-stage assumptions is guaranteed to fail at stage transitions. Gate tests need frozen fixtures; live data needs contract checks, not stage assumptions.

### F2. Saturday: the site froze for 18 hours (repository publication OK; deployment blocked)
- **When:** every full-lane build from 00:34 Dec 6 to 18:33 Dec 6 failed at the deployment gate "Browser smoke at mobile widths". That was 19+ consecutive failures (dashboard runs `47588458084` to `47619401541` and later).
- **Root cause:** at 00:34 the first postseason game entered the data. The Game Predictions page then showed a "Bowls and College Football Playoff" card using the same card class. The smoke test searched for a school and asserted that *every* card matched. The product behaved as designed; the test selector was too broad for the new stage.
- **Stages:**
  - Acquisition and repository publication: OK. Texas–Georgia was on `main` by 00:52:58; the other finals followed.
  - Deployment: **blocked**.
  - Public availability: frozen at the 00:31:07 deployment.
- **Missed finals:**

  | Game | Detected | Live | Detected → live |
  |---|---|---|---|
  | Texas–Georgia | 00:50:41 | 18:37:09 | 17 h 46 m |
  | UCLA–Indiana | 04:35:36 | 18:37:09 | 14 h 01 m |
  | North Texas–UTSA | 05:09:30 | 18:37:09 | 13 h 27 m |

- **Partial recovery:** a manual dispatch (`47685618446`, commit `bc3bbb1d`) passed the intermittent check and deployed at **18:37:09**. The runs immediately before and after failed the same step.
- **Full recovery:** PR #154 (scope the prediction-search check to regular-season cards), owner-merged at 19:10:47.
- **Detection:** the watcher alerted correctly ("final not visible on the live site", "latest deployment failed"; freshness issues opened). Nothing recovered automatically.
- **Implication:**
  - A browser smoke test written for one season stage sits in the only deployment path, so a test assumption can stop all publication.
  - The data-only fast lane did not help, because every refresh also changed evidence files and was routed to the full lane.
  - The deploy gate needs stage-independent assertions, plus a data-only path that cannot be blocked by UI test assumptions.

### F3. Saturday: misreported latency (measurement failure)
- **What happened:** I reported Saturday's early games as live within 2–3 minutes, using the fast-lane job's deployment "success" record. That job reports success **even when it routes to the full lane and deploys nothing**.
- **Actual live times:** Wake Forest–Miami 20:27:37 (9 m 40 s after detection); Toledo–Buffalo 20:58:43 (8 m 38 s).
- **Correction:** made at 07:00 Dec 6. The owner's earlier acceptance of the "3 of 3" and "5 of 5" figures was based on this error.
- **Saturday:** 0 of 5 within 5 minutes, even from detection.
- **Implication:** publication must be measured from the public site (live content and `last-modified`), never from workflow status.

### F4. Latency ledger mis-stamps successor observations (measurement failure)
- **What happened:** the ledger recorded Friday's games as detected and published at 07:01:41 / 07:01:42, and Wake Forest–Miami and Toledo–Buffalo at 00:31:24 / 00:31:25. These are a successor watcher run's re-observation, not the real detection (20:17, 20:50) or publication.
- **A second gap:** dispatch-started watcher runs raise no `workflow_run` event, so their ledger entries are never recorded. Run `47521844717` completed at 00:30:55 with no ledger run following.
- **Recovery:** PR #145 targets this defect. It is still subject to separate owner approval and is not merged.
- **Implication:** an event ledger must record at the moment of observation and publication, from the publishing side, idempotently. It must not reconstruct timestamps after the fact.

### F5. Selection Sunday: official bracket not acquired (acquisition failure)
- **When:** from the rankings release (final CFP Top 25 on `main` at 18:14:49) until 19:18:42.
- **Root cause:**
  - NCAA.com published the bracket as `<span class="seed">N</span><span class="name">Team</span>`, with no records and no "Seed" label. Neither existing parser pattern matched, so every refresh reported "NCAA.com lists 0 of 12 seeds".
  - collegefootballplayoff.com returned 403 (bot protection). It was not worked around.
- **Stages:**
  - Acquisition: **failed** (0 of 12).
  - Repository publication, deployment, availability: none.
- **Recovery:** PR #155, a markup parser that keeps every validation check.
  - Owner-merged at 19:18:14; acquired at 19:18:42; on `main` at 19:21:42.
  - NCAA.com's bracket was readable **by 18:25** (page saved then); the announcement time is **unknown**.
  - Acquisition gap: at least 54 minutes from a readable page.
- **Implication:**
  - Source parsers were written against the expected layout, not tested against the publisher's actual one before the event.
  - A one-time annual event needs a pre-event dry run against the live source, plus a fail-loud alert that names "0 of 12 parsed" as an acquisition failure.

### F6. Selection Sunday: official field acquired but not deployable (deployment blocked)
- **When:** 19:21 – 20:29 UTC.
- **Root cause:** the deploy-gate smoke test required the "Projected 12-Team CFP Field" heading. Once selections were applied, the product correctly showed the "Official 12-Team CFP Field" instead. This is the same class as F1 and F2: a season-stage assumption in the only deployment path.
- **Stages:**
  - Acquisition and repository publication: OK.
  - Deployment: **blocked** (runs `47690992623`, `47691260588`, `47691565706`).
- **Recovery:** PR #158 (expects the official field once selections are published), owner-merged at 20:28:58.
  - Deploy job finished 20:35:05.
  - Origin `last-modified` **20:32:54**: first public availability of the official bracket.
- **Gaps:**
  - Main → live: **1 h 11 m**.
  - NCAA.com readable → live: **at least 2 h 07 m**.
  - Release → live: **unknown**.
- **Implication:** same as F2. Every UI state the season will enter must be exercised before it occurs.

### F7. Selection Sunday: the official bracket displayed with probabilities from a different bracket (correctness failure)
- **When:** live from 20:32:54 and still live as of this record.
- **Root cause:**
  - The frozen incumbent simulation selects its own 12-team field from simulated seasons.
  - After the announcement, the display used the official field, but every first-round, quarterfinal, semifinal and title probability still came from the model's field. That field had Alabama in and Iowa out, and different seeds for Miami (FL), Texas, Indiana, Texas Tech, Tennessee and BYU.
  - Alabama showed 5.7% title odds while not selected. Iowa showed 0% while selected.
- **Team page:** also showed the pre-selection outlook ("Playoff contender").
- **Stages:** acquisition, repository publication and deployment worked. **The published content was internally inconsistent.**
- **Recovery (prepared, awaiting owner approval):**
  - PR #160 re-simulates the bracket from the official seeds with the unchanged game model.
  - PR #159 updates the Team page.
- **Implication:**
  - Display and computation consumed the selection fact independently. The display switched; the computation did not.
  - A stage fact (official field, completed game, champion) must flow through one shared state that every consumer reads, with a consistency check before publication: published probabilities must reference the published field.

### F8. Season-stage assumptions throughout PR CI (verification failure)
- **Failing on current data with no product regression:**
  - `editorial-home`: "CFP Outlook";
  - `favorite-defaults`: "Scenario winner";
  - `market-calculator`, `market-analysis`, `prediction-explanations`: need regular-season games;
  - `school-search`: two `.predictions-intro` sections.
- **About to fail after Army–Navy (Dec 12):** `v6-browser` and `editorial-polish`, which need a future what-if game.
- **Effect:**
  - Every web PR on Selection Sunday showed red CI for unrelated reasons, which masked real signals.
  - The `favorite-defaults` failure on PR #159 needed separate diagnosis: reproduced on main without the PR, so seasonal.
- **Recovery (prepared, awaiting owner approval):** PR #161, using a controlled pre-championship stage fixture derived from the genuine Dec 4 publication, live-stage checks, and a CI step forcing the controlled stage. No skipped tests and no weakened assertions.
- **Uncovered once the seasonal failures were removed:** v6-browser's 4x-CPU what-if benchmark (median of five runs, 3,000 ms budget, fixed committed fixture) is hardware-dependent in CI.
  - Passed: 2,369 ms median on an AMD EPYC 9V74 runner.
  - Failed: 3,138 – 3,300 ms on AMD EPYC 7763 and Intel Xeon 8573C runners.
  - The simulator code is unchanged. The failure was hidden on main because `frontend` stopped earlier, at editorial-home. **Open; the budget was not relaxed.**
- **Implication:** tests must declare which season stage they need and obtain it from a controlled fixture, not hope the calendar provides it.

### F9. Device checklist failure (verification failure; diagnosed)
- **Symptom:** the `devices` job fails on every PR since at least `817e1afb` (PR #154), including #158, #159 and #160. Its log shows "Page crashed" during offline, reload and PWA navigation.
- **Diagnosis (from the #160 job log):**
  - The "Page crashed" lines come only from the four **WebKit** profiles' offline steps. The test records those steps but by design does not assert them, because headless WebKit on Linux crashes after a service worker registers. This is a documented engine limitation (`docs/V9-DEVICE-TESTING.md`). They are **not** the cause of the failure.
  - The job's only defects are one journey on all six profiles: `scenarioOverrideAndExactReset`. The only unplayed game left is Army–Navy, between two teams already out of the field. Every team's field probability is exactly 0 or 1, so no pick can change the playoff table, but the test required that it change.
  - **Root cause:** a season-stage assumption, the same class as F8.
- **Recovery (prepared, awaiting owner approval):** included in PR #161.
  - When no pick can move the table, the live stage must apply a pick and leave the table exactly unchanged.
  - The override that must change the table, followed by an exact reset, runs on the controlled pre-championship stage. There, forcing UCLA over Indiana in the Big Ten title game drops Indiana's bye odds from 75.6% to 0.0%.
  - The first CI run exposed a second WebKit-only issue: the scenario files load after the service worker controls the page, and on WebKit request routing does not see worker-handled requests. The controlled context now blocks service workers; the offline app is still checked on the main context.
  - **CI at `1472dada`: `devices` passed on all six profiles** (4 WebKit, 2 Chromium), the first green device run since at least PR #154.
- **Implication:** an unexplained, persistent red check normalizes ignoring CI. A recorded-but-unasserted known engine crash in the same log made a simple seasonal failure look like an infrastructure fault.

## 3. Consolidated publication timeline (Dec 4–6)

| Fact | Acquired | On `main` | Deployed | Publicly available | Gap |
|---|---|---|---|---|---|
| Friday finals (5) | by 02:19 – 05:23 (CFBD) | 06:41:27 | 06:41:50 (data lane) | 06:41:50 | 1–4 h after acquisition |
| Wake Forest–Miami | 20:17:57 (detected) | 20:20:17 | 20:27:37 (full) | 20:27:37 | 9 m 40 s from detection |
| Toledo–Buffalo | 20:50:05 | 20:52:10 | 20:58:43 | 20:58:43 | 8 m 38 s |
| Texas–Georgia | 00:50:41 | 00:52:58 | 18:37:09 | 18:37:09 | 17 h 46 m |
| UCLA–Indiana | 04:35:36 | not re-verified for this record | 18:37:09 | 18:37:09 | 14 h 01 m |
| North Texas–UTSA | 05:09:30 | not re-verified for this record | 18:37:09 | 18:37:09 | 13 h 27 m |
| AP week 15 | before 17:03:40 | 17:03:40 | 18:37:09 | 18:37:09 | 1 h 33 m from main |
| Final CFP Top 25 | 18:12:28 | 18:14:49 | 18:37:09 | 18:37:09 | 22 m from main |
| Official CFP field | 19:18:42 (NCAA.com readable by 18:25) | 19:21:42 | 20:35:05 job; 20:32:54 `last-modified` | 20:32:54 | 1 h 11 m from main; ≥ 2 h 07 m from readable |
| Official-bracket probabilities | n/a | not yet (PR #160) | – | **not available** | open |

- **5-minute objective, completion → live:** unmeasurable (completion times unknown).
- **Detection → live:** met for **0** of the 10 tracked weekend finals.

## 4. Root-cause classes

1. **Season-stage assumptions in gates and CI (F1, F2, F6, F8, F9).** Tests encoded what the data looks like at one point in the season. They were in the refresh gate or the only deployment path, so stage transitions (title games played, postseason scheduled, field announced) halted publication. This class caused about **25 hours** of blocked publication across the weekend.
2. **Measurement from workflow status instead of the public site (F3, F4).** Latency and acceptance were overstated.
3. **Untested annual-event sources (F5).** The parser was not validated against the publisher's actual bracket markup before Selection Sunday.
4. **Uncoordinated stage facts (F7).** Display and computation read the same fact separately and diverged.
5. **Recovery required owner merges at every step.** No automated rollback or bypass existed for a test-assumption failure, so each recovery took 30 minutes to 4 hours of human approval latency. That safeguard was intended, but its cost was not designed for.
6. **Persistent red checks with misleading logs (F9).** Known, unasserted engine crashes in the same log hid a simple seasonal cause.

## 5. Architectural implications for the reconstruction
- **Separate data publication from UI verification.** A verified data change should deploy through a path that UI-test assumptions cannot block. UI checks should gate code changes, not every data refresh.
- **Make the season stage explicit.** Derive one stage value from the data (preseason, regular season, championship week, selections, bowls/CFP, offseason). Have tests declare the stages they cover and run against controlled fixtures for each. Pre-render every stage before it happens.
- **Single source of stage facts.** Official field, champions and completed games should be written once and read by display, simulation, explanations and accountability. Add a pre-publication consistency contract, for example that published CFP probabilities reference the published field.
- **Measure from the outside.** Publication time is when the public origin serves the change. Ledgers should record observation and publication at the time they happen, idempotently.
- **Rehearse annual events.** Dry-run the CFP selection parser against the publisher's real page before the event, and alert loudly on partial parses.
- **Design bounded recovery.** For example, a pre-approved data-only redeploy of the last known-good UI with new data, so a test-assumption failure does not freeze the site pending a merge.

## 6. Current status (as of this record)

| PR | Head | Status |
|---|---|---|
| #160: official-bracket probabilities | `8cfb902449d41fddb0e8096edf98e891147cbdef` | Awaiting owner approval |
| #159: Team page official status | `0754ce42bd5da85d310f873077c85e7aaec0efa4` | Awaiting owner approval |
| #161: season-stage test audit, including devices | `1472dadaef00c2f90ec8514f0d84a0730acd1e32` | Awaiting owner approval |

- **`devices`:** diagnosed as seasonal (F9); fix included in #161 and passing in CI.
- **v6-browser 4x-CPU benchmark:** hardware-dependent CI failures; open (F8).
- **PR #145:** subject to separate approval (the Dec 7 15:07Z check will not merge it).
- **Version 10 closure:** remains suspended.

## 7. Post-merge findings (2026-12-07, after #161, #160 and #159)

- **F-P1 — Deploy step order publishes stale Standard/Momentum playoff fields.**
  - `dashboard.yml` runs `dual_publish` before it regenerates the season report, so the dual file is built from the committed report.
  - After #160 merged, the committed report predated the official-field simulation. The live Standard field then contained Alabama and New Mexico instead of BYU and Boise State.
  - Expected to self-correct at the 11:23 UTC daily refresh, which regenerates the report first. The ordering itself needs a separately reviewed correction.
- **F-P2 — Overlapping poll refreshes conflict.**
  - Two "Refresh official polls" runs overlapped. One (47744903550) failed rebasing `data/postseason-announced-2026.json`.
  - The other published, so no data was lost. Same concurrency class as earlier watcher and refresh races.
- **Benchmark (hardware) observations, v6-browser 4× CPU budget of 3,000 ms:**
  - 3,175 ms (#160 at `aff34e83`) and 3,388 ms (#164 at `64f07dd4`) failed;
  - #164 at `3b5d4722` passed;
  - the simulator code was identical in all three runs.
  - This confirms the budget is sensitive to which CI machine runs it. Nothing was tuned, rerun or disabled.
- **Process:** a failing benchmark stops the `frontend` job, so later browser checks don't run in CI. For #160 those 15 checks were run locally at the merged revision and passed.
