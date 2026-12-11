# Stage 2 operational readiness package (prepared; not activated)

Tenth pass, 2026-12-10. Stage 2 (`parallel`) runs the Records Room beside the application without changing production. The refresh keeps publishing the site exactly as today. A non-blocking added step files the same artifacts and publishes a generation to a private directory. **Stage 2 is not activated, and activating it needs a separate owner approval (DR-13).**

Check it with `python -m cfa_knowledge.stage2`. The test is `tests/knowledge/test_tenth_pass.py::test_stage2_package_is_backed_by_tested_code_and_not_activated`.

## Capabilities (each backed by existing, tested code)

| Capability | What Stage 2 does | Implementation | Tests |
|---|---|---|---|
| intake | Files each refreshed artifact (games, rankings, statistics) through the universal intake. | `cfa_knowledge.intake.run` | `tests/knowledge/test_intake.py` |
| filing | Validates the artifact contract, files changes, records each item's timestamp chain. | `cfa_knowledge.transition.cycle` | `tests/knowledge/test_transition.py` |
| independent publication | Publishes a verified generation to a private directory, separate from the site. | `cfa_knowledge.publish.publish` | `tests/knowledge/test_kernel.py` |
| source validation | Rejects artifacts that fail the contract before anything is filed. | `cfa_knowledge.transition.validate_games` | `tests/knowledge/test_transition.py` |
| automated recovery | Backs up each generation and restores the previous one on a failed readback. | `cfa_knowledge.recovery.restore` | `tests/knowledge/test_kernel.py` |
| research execution | Re-runs registered studies when new seasons are filed (off-season, not on game days). | `cfa_knowledge.research_cycle.rerun` | `tests/knowledge/test_research_cycle.py` |
| knowledge discovery | Builds the gap agenda; approved public discovery (DR-11) stays a separate, owner-triggered run. | `cfa_knowledge.discovery.cycle` | `tests/knowledge/test_public_knowledge.py`, `tests/knowledge/test_public_discovery.py` |
| data correction | Files corrections as new versions with supersedes links; prior versions stay readable. | `cfa_knowledge.reconciliation.file` | `tests/knowledge/test_seventh_pass.py` |
| monitoring | Times each segment on one clock, counts excluded mixed-clock segments, reports filing failures. | `cfa_knowledge.transition.report` | `tests/knowledge/test_transition.py` |
| accountability | Lists the open blockers before any later stage; owner approval at a tested SHA is always one. | `cfa_knowledge.transition.gate` | `tests/knowledge/test_transition.py` |

Research execution and knowledge discovery run off the game-day path: studies run when seasons are filed, and approved discovery (DR-11) is its own owner-triggered workflow. Stage 2 adds no new acquisition.

## Activation procedure

1. Owner approves Stage 2 at a tested SHA of the merged foundation (separate from any merge approval).
2. Add one step to refresh-data.yml after the site artifacts are written, with `continue-on-error: true`: restore the previous catalog backup, run `python -m cfa_knowledge intake --root <runner dir> --publish <private dir> --to receipt.json` (it files every refreshed artifact through the universal intake), then `python -m cfa_knowledge backup`, and upload the generation, backup and receipt as a 7-day workflow artifact. Set RECORDS_ROOM_STAGE=parallel on the step.
3. No change to the site build, the deploy job, the prediction engines or published files.
4. First run is watched; the receipt must show filed items and no rejected artifacts.

## Resources

- **runner minutes per refresh:** about 2-4 additional minutes on the existing GitHub-hosted runner (public repository: no charge)
- **storage:** a private generation directory and one backup per run, kept as workflow artifacts for 7 days (no new service)
- **secrets:** none beyond those the refresh already uses
- **people:** owner approval to add the step; no daily operator

## Rollback

- Set RECORDS_ROOM_STAGE=dormant (or delete the step): filing stops on the next refresh; the site is unaffected because it never read the Records Room.
- Private generations and backups expire with their workflow artifacts; nothing to clean in the repository.

## Acceptance criteria (for leaving Stage 2 for Stage 3)

- Every refresh during the window files its artifacts: zero filing failures across at least one full game day (entry condition for Stage 3).
- The site's published files are byte-identical with and without the step (compared on the first two runs).
- Refresh duration rises by no more than 5 minutes and the deploy is never blocked (continue-on-error verified).
- Each item has a timestamp chain; mixed-clock segments are excluded, never timed.
- A forced bad artifact is rejected without filing (contract check) and a forced failed readback restores the prior generation.

## What Stage 2 cannot show

Representative timing evidence (100 games, 6 ranking releases, a 40-game day) cannot be collected before the 2027 season (`TRANSITION-PLAN.md`). Stage 2 through the bowl season measures filing reliability and segment timings only.
