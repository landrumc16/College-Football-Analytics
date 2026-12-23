# Stage 2 operational readiness and activation plan

**Prepared at foundational closure, 2026-12-10; implemented as a separate workflow at the operational transition, 2026-12-11. Not activated.**
- Activating Stage 2 needs a separate owner approval at a tested SHA (DR-13).
- `python -m cfa_knowledge.stage2` returning ready means the tested code exists. It does **not** mean operations are ready. The real criteria are the ones listed below.

This plan builds on `STAGE-2-READINESS.md` (the capabilities and the code behind each one) and `TRANSITION-PLAN.md` (the stages, the timestamp chain and the activation gate).

## 1. Processes and where they run

| Process | Runs in | Trigger | Writes | On the game-day path |
|---|---|---|---|---|
| Site refresh (unchanged) | `refresh-data.yml`, GitHub-hosted runner | event watcher, daily 11:23 UTC baseline, manual | site JSON, deploy | yes |
| Poll refresh (unchanged) | `refresh-polls.yml` | release windows (Sun/Mon/Tue/Wed crons) and RSS discovery | ranking JSON | yes |
| **Stage 2 cycle** (new, separate workflow) | `records-room-stage2.yml`, its own GitHub-hosted runner; `cfa_knowledge.parallel` | `workflow_run`: each *successful* site or poll refresh on main, only when the repository variable `RECORDS_ROOM_STAGE` is `parallel` | a receipt and a private generation (7-day workflow artifact) and a catalog backup (Actions cache); `contents: read`, so it cannot write the repository or the site | no: it starts after the refresh has finished and deployed |
| Stage 2 acceptance | same workflow, `acceptance` job | a pull request touching the Stage 2 files, or a manual run with mode `acceptance` | receipts only | no |
| Latency ledger (unchanged) | `latency-ledger.yml` | after each event-watcher run | `operations/latency-ledger.json` | no |
| Research re-run | manual, or `v10-research.yml` weekly | a new season is filed | study results | no |
| Public discovery (DR-11) | `knowledge-public-discovery.yml`, manual only | owner dispatch | a private run directory | no (stays dormant; no recurring schedule) |

Stage 2 adds no source, schedule or acquisition, and no production workflow is edited. It files what the existing refreshes already fetched and committed to main.

## 2. Frequency and inputs

- **Frequency:** once per successful site refresh and once per successful poll refresh (a single concurrency group queues cycles; none is cancelled), so it follows the existing event-driven cadence. That cadence is about 20–60 runs on a game Saturday and 1–3 runs on a quiet day.
- **Inputs:** the artifacts the refresh just committed to main (games, postseason, polls, CFP selections, rapid results). The previous Stage 2 backup is restored from the Actions cache and verified by hash and fingerprint.
- **If no backup exists** (the first run, or an evicted cache entry), the cycle rebuilds from the repository. A full build took 11 min 29 s on this machine (tenth-pass RC), so it is expected only rarely.

## 3. Storage

- Private generation directory and catalog backup on the runner, uploaded as a workflow artifact with 7-day retention.
- No change to `web/public`, the Pages deploy or the repository tree. No new service or secret.
- A full generation is about 325 MB uncompressed. The partitioned backup is smaller. Both fit within GitHub artifact limits for a public repository at no charge.

## 4. Independent publication

- Stage 2 publishes each generation to the private directory with `cfa_knowledge.publish.publish`, then reads it back independently: a fresh read of the manifest and facts, verified by hash.
- The site never reads this directory in Stage 2 or Stage 3. Only Stage 4 points the site at a verified generation, and that needs its own approval.
- Essential results (scores, final status, rankings) are filed and published before any analytical product. An analytics failure therefore cannot hold back publication of the essential records. This is the ordering demonstrated in the third pass (`lifecycle-demonstration.json`).

## 5. Errors and contradictions

| Situation | Handling | Code |
|---|---|---|
| Artifact fails the contract | rejected before filing; receipt lists it; nothing published from it | `transition.validate_games` |
| Source correction (a score changes) | filed as a new version linked by supersedes; the prior version stays readable | `reconciliation.file` |
| Two sources disagree | both kept, linked with contradicts; marked unresolved until a review decides | `reconciliation`, catalog `contradictory_evidence` |
| Stale observation (older than what is already filed) | refused, as the site's stale-data guard does; #184 keeps this guard while letting superseded rapid batches be skipped | `fast_publish`, `transition.cycle` |
| Intake crashes | the Stage 2 job fails on its own runner; the site refresh has already finished; receipt or job log shows the failure | workflow |
| Readback hash mismatch | generation discarded; previous generation restored | `recovery.restore` |

## 6. Recovery

- Each run starts from the last good backup. A failed readback restores the previous generation automatically.
- The `restore-and-roll-back` CI job tests the restore on every knowledge-acceptance run. It passed on the tenth pass at f325163b: run 48642264286, with file-and-back-up, browser and restore-and-roll-back all succeeding.
- If every backup has expired, the step rebuilds from the repository (see section 2).

## 7. Metrics

| Metric | Definition | Target | Status today |
|---|---|---|---|
| Filing reliability | refreshes whose artifacts were all filed ÷ refreshes | 100% across one full game day (Stage 3 entry) | **not measured in production** |
| Site non-interference | site files byte-identical with and without the step | identical on the first two runs | not measured |
| Added refresh time | job duration with step − without | ≤ 5 min; never blocks deploy | not measured |
| **Essential game results** | items from source availability to independent readback | **≥ 95% within 5 minutes** | **unknown**: 0 complete production chains |
| Official ranking releases (AP, Coaches) | release to readback of the full poll | ≥ 95% within 15 minutes; every release published the same day | unknown |
| CFP committee rankings | Tuesday reveal to readback | within 15 minutes of the reveal | unknown |
| Postseason selections (Selection Sunday bracket, bowl pairings) | announcement to readback of all 12 seeds and the pairings | within 30 minutes; zero missing seeds | unknown |
| Mixed-clock exclusions | segments not timed because the two ends came from different clocks | reported, never timed | reported by `transition.report` |

The 5-minute game-result target is kept as the objective. It counts as **met** only when computed over complete chains measured in production, and only once the evidence is representative: at least 100 games, 6 ranking releases, 6 game days, 3 Saturdays and one 40-game day. Rankings and selections are event-driven, so each is measured per release, not as a rate.

## 8. Evidence: actual versus synthetic

| Evidence | Kind | What it shows | What it does not show |
|---|---|---|---|
| Production latency ledger (`main`): 22 runs, 12 items, 0 outages | **actual** | Detection followed availability by about 126–131 s on the 3 games with both times; the publication step took about 1.3 s after detection on 7 games | No item records both availability and publication; no readback from the site; the 2 poll items have no publication time |
| Transition rehearsal (10 real games replayed, 2026-12-08) | **synthetic timing on actual events** | Validate→file→publish→readback takes under 1 s on this machine | Production runner speed; deploy time; any segment across clocks |
| knowledge-acceptance CI (tenth pass) | **actual CI** | Build, filing, backup, browser and restore run green on GitHub runners | Behaviour inside the production refresh |
| Rapid-batch fix #184 | **actual code, replayed locally** | Merged as e23df42a. On main's own state, the blocking batch `ai-20261206T062112Z-97d72c667662` now exits 0 with both games acknowledged as superseded; the pre-merge code still raises "Refusing stale observation". The stale-observation tests pass | No production refresh has run on the merged code yet (the last one, 48652966204, ran pre-merge code); the next scheduled run is the daily 11:23 UTC baseline |

## 9. Resources and cost

- **Runner time:** one separate job per successful refresh, measured locally at 500.6 s (restore 225.6 s, intake 2.4 s, publication 58.5 s, verification 0.01 s, backup 214.0 s); peak memory 897 MB. Production refresh time is unchanged because it is a different workflow. GitHub-hosted runners are free for a public repository.
- **Storage:** one catalog backup of about 400 MB in the Actions cache (10 GB repository limit; older entries are evicted), plus the receipt and a 47 MB generation as a 7-day workflow artifact, at no charge.
- **Cost:** no paid service, no paid AI and no new secret.
- **People:** owner approval to add the steps, plus one watched first run. After that, no daily operator is needed; the receipts and the ledger are reviewed weekly.
- **Known budget pressure:** main's Python model tests run about 304 s against a 300 s limit (run 48653033250). Merging #180 raises the limit to 360 s and parallelises the tests, and it should be merged before Stage 2 adds any test load.

## 10. Production protection

- The site build, the deploy job, the prediction engines (`model.py`, `pipeline.py`, `predictions.py`), the protected stylesheets and the published files do not change.
- Stage 2 is a separate workflow with `contents: read` and no site job. It writes only to its runner, the Actions cache and workflow artifacts, and every cycle ends with a check that no tracked file changed. It cannot delay or block a production refresh or deploy.
- `RECORDS_ROOM_STAGE` fails closed: a missing or unknown value reads as dormant.
- The protected-change guard and the knowledge-acceptance workflow stay required on every change.

## 11. Stop and rollback

1. **Stop:** delete the `RECORDS_ROOM_STAGE` repository variable, or set it to `dormant`. The next refresh triggers nothing.
2. **Site impact:** none. The site never read the Records Room in Stage 2.
3. **Clean-up:** none. Private generations expire with their workflow artifacts, and cache entries are evicted automatically.
4. **Stop triggers:**
   - any change to a site file;
   - a cycle still running when the next refresh's cycle is queued, on two consecutive refreshes;
   - filing failures on two consecutive refreshes.

## 12. Activation procedure

1. #180 and #182 are merged and verified in production (done 2026-12-11). The tenth pass (#186) merges with its own approval.
2. #184 is verified on a production refresh run: superseded rapid batches are skipped, and stale observations are still refused.
3. The Stage 2 pull request merges with its own approval. It adds the workflow, `cfa_knowledge.parallel`, the contributor intake and their tests. Merging activates nothing; only the acceptance job runs, and only on a pull request or a manual dispatch.
4. Owner approves activation at the merged SHA.
5. Set the repository variable `RECORDS_ROOM_STAGE` to `parallel`.
6. Watch the first cycle. Its receipt must show zero filing failures, a verified generation and no tracked-file change.
7. Run through the bowl season and the CFP, and report reliability and timings weekly from the receipts. Postseason chains are actual but not representative. Stage 3 needs a further approval.

## 13. Acceptance criteria

**Forced acceptance (before activation; `acceptance` job, checked by `python -m cfa_knowledge.parallel --check-receipts`):**
- dormant by default;
- a rebuild files with no failures and verifies;
- a restored cycle resumes from the exact backup fingerprint;
- an invalid games artifact is rejected before filing;
- a corrupted generation fails independent verification, and the previous generation is restored and republished;
- every committed learning cycle and contribution is valid;
- restored cycles finish within 900 s;
- no tracked file changes.

**Live window (after activation):**
- zero filing failures across every cycle;
- every cycle finishes before the next refresh's cycle;
- production refresh duration and deploys are unchanged;
- each item has a timestamp chain, and mixed-clock segments are excluded, never timed.

The 95%-within-5-minutes objective is judged only on representative regular-season coverage. Representative timing evidence cannot exist before the 2027 season.

## 14. Library administration and sustainability additions (2026-12-11)

Each cycle now does three more things:

1. **Bounded retention and fallback.** It keeps the latest and previous backups, and falls back to the previous one when the latest is corrupt.
2. **Separate phase timings.** The receipt reports publication latency separately from maintenance.
3. **A structural library audit after publication.** It never delays publication, and a seal stored with the backup makes historical changes detectable.

Acceptance adds Cycle 5 (corrupted latest backup) and the deliberate-error suite. See `library/SUSTAINABILITY-REPORT.md` and `library/AUDIT-PROTOCOL.md`.

Activation is still governed by section 12 and needs owner approval.

## 15. Event-driven dispatch and history preservation (Option B, owner-approved 2026-12-12)

**Why.** GitHub starts no workflow for a `push` or `workflow_run` event caused by `GITHUB_TOKEN`. Most production refreshes are started by the event watcher with that token. Their `workflow_run` events therefore never reached Stage 2: 14 watcher-started poll refreshes produced no Stage 2 run. `workflow_dispatch` is the documented exception.

**What changed.** The changes are small:
- After each deploy step, `refresh-data.yml` (both publishing jobs) and `refresh-polls.yml` (only when polls were published) run one step: `scripts/dispatch_stage2.sh`.
- The step runs only on `main` and only when `vars.RECORDS_ROOM_STAGE == 'parallel'`. It has `continue-on-error: true` and a 2-minute limit.
- It uses the built-in `GITHUB_TOKEN`; the workflows already hold `actions: write`. No new secret or token is used.
- It dispatches `records-room-stage2.yml` with `mode=cycle`, the published commit (`source_sha`) and the refresh run id.
- It tries three times, then writes `stage2_dispatch=failed`, a warning and a job-summary line. It never fails or delays the refresh.

**Safeguards.**

| Concern | Safeguard |
|---|---|
| Dormant | The production step is skipped unless the variable is `parallel`. The script checks the variable again. The Stage 2 cycle job checks it a third time. |
| Source identification | The cycle records `history.requested_source = {commit, included}` and checks it is an ancestor of the commit it filed. |
| Duplicates | Each reconciled commit gets one run receipt (`history/<sha>`). A dispatch for a commit already filed is a no-op: nothing is filed, published or retained. The same applies when `workflow_run` and a dispatch both fire. |
| Bounded concurrency | Every live cycle shares one group (`records-room-stage2-cycle`, no cancel-in-progress). At most one cycle runs and one waits. A newer dispatch replaces the waiting one, and its cycle files the superseded commits (below). |
| Failed or dropped dispatch | The next cycle files every commit since the last one it reconciled. A failure is visible in the refresh's job summary. |
| Emergency stop | Set `RECORDS_ROOM_STAGE` to `dormant`: no new dispatch is sent. Cancel any queued or running Stage 2 run from the Actions page, or with `POST /repos/{owner}/{repo}/actions/runs/{id}/cancel`. A cancelled cycle retains no backup, and the next cycle starts from the last retained one. |
| Production | The step is the last one before the freshness checks and only reads. It has `continue-on-error: true`. The `test_stage2_workflow_is_gated_read_only_and_separate_from_production` test allows no other mention of Stage 2 in a production workflow. |

**History preservation (`cfa_knowledge.chronicle`).** Before filing the checked-out state, each cycle walks the first-parent history back to the last commit it reconciled, up to 300 commits. It then files each intermediate commit that changed an artifact, oldest first:
- the games, postseason, poll, selection and rapid-results artifacts;
- the pregame forecast ledger, through the new `Intake.forecasts`.

Rules for this filing:
- Every version keeps its artifact's own observation time. The catalog's stale rule refuses an older observation, so history cannot be reordered.
- Git committer times appear only in run receipts, labelled as commit times.
- An issued forecast is never revised. A rewritten ledger row opens a conflict case, and the original stands.
- An interrupted reconciliation resumes after the last receipted commit.
- With no reconciled commit within reach (for example, a rebuilt catalog), the cycle records a baseline. Earlier states stay in Git; nothing is backfilled or invented.

Tests are in `tests/knowledge/test_chronicle.py`. The real-data replay evidence is in `docs/knowledge/history-preservation-demo.json`. Hosted dispatch, concurrency and cancellation evidence is in `docs/knowledge/stage2-dispatch-evidence.json`.

**Activation (after the owner approves activation at a merged SHA):**
1. Merge the operational release with its own approval. Merging activates nothing: the production step is skipped while the variable is unset.
2. Check that the last production refresh shows the step as *skipped*.
3. Set the repository variable `RECORDS_ROOM_STAGE` to `parallel`: Settings → Secrets and variables → Actions → Variables.
4. On the next refresh, confirm three things:
   - the refresh job summary says "Records Room Stage 2 cycle dispatched";
   - a `Records Room Stage 2` run starts with event `workflow_dispatch`;
   - its receipt shows `history.status = reconciled`, `requested_source.included = true`, zero filing failures and a verified generation.
5. The first cycle after activation records a baseline. Each later cycle files the commits since the previous one.
6. To stop, see the emergency stop above.

## 16. Essential facts release to the application (issue #230, owner-directed 2026-12-22)

The library now releases verified essential facts to the application on its own path. It does not wait for analytics, research or the forecast calculations.

- **Receive:** the rapid publication job validates each batch: identity, approved sources, official-tier or two-source agreement, no tie, no final before kickoff, stale observations refused. It then commits the scores **before** the bracket calculation and its tests run, deploys them, and starts a Stage 2 cycle. A failed calculation or test still marks the run as failed, but it can no longer hold back a verified score.
- **File:** `Intake.fast_results` files provisional (official-source), confirmed and corrected finals as new versions of the existing game records, with their source and standing (`result_status`).
  - Disputed results are never filed.
  - A score for a game the library does not list is held; no phantom game is created.
  - Names are matched through canonical school IDs.
  - The catalog refuses an observation older than the filed version (stale), so older information never replaces a newer verified record.
  - A lagging CFBD snapshot never withdraws a filed final.
  - A later CFBD final confirms the record when the scores agree, or files a correction when they differ, keeping the earlier version.
- **Release:** after a cycle's independent readback, the `release-facts` job runs `cfa_knowledge.site_release`. It copies `facts.json` with an essential-only manifest to `web/public/knowledge/`, commits through the overlap-checked publisher, and deploys through the fast lane. A release is refused, and the site keeps its current facts, on any of these:
  - a manifest hash mismatch;
  - a final without two scores, a tie, or a score on an unplayed game;
  - a duplicate game, provider ID or same-day pairing;
  - a synthetic record;
  - a withdrawn final, or a score change without a newer filed version;
  - an older ranking week;
  - a generation built from a commit the published facts already contain.
- **Read:** the application already prefers verified library facts (`knowledge.ts`, fail-closed to the existing files). Postseason games, the CFP field, polls and next games come from the facts. The later-round bracket chances still come from the postseason file and are marked as catching up when the facts hold a newer CFP final. Teams records include postseason results, and Playoff Paths shows verified results as soon as they are published.
- **Unchanged:** prediction methods, ratings, forecasts (pregame forecasts are archived and shown unchanged), and research.
- **Stop or roll back:**
  - Set the repository variable `RECORDS_ROOM_PUBLIC` to `off`. No further release happens, and the site keeps the last released facts.
  - Delete `web/public/knowledge/` on main to return to the existing files.
  - Set `RECORDS_ROOM_STAGE` to `dormant` to stop the library entirely.
