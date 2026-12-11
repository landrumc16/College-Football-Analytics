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
