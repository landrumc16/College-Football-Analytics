# Operational sustainability report

Stage 2 operational acceptance, 2026-12-11. Stage 2 remains **dormant**: nothing here is activated.

## 1. Where the time went (before this change)

Stage 2 acceptance at `913d8879` (CI run 48717624103, GitHub-hosted runner, synthetic forced cycles) measured:

| Cycle | Total | Catalog start | Intake | Publish | Backup |
|---|---|---|---|---|---|
| 1 rebuild | 955.8 s | 684.5 s | 1.8 s | 41.2 s | 228.3 s |
| 2 restore | 495.6 s | 223.6 s | 1.7 s | 43.7 s | 226.6 s |
| 3 rejected artifact | 505.4 s | 234.3 s | 0.1 s | 43.1 s | 227.8 s |
| 4 recovered | 548.0 s | 227.9 s | 1.7 s | 43.5 s | 0.0 s |

In the restore cycle, backup and catalog start together took 450 s of the 496 s (91%). Filing and publication took 45 s.

**Root cause.** Both backup and restore run `catalog.verify`, and one of its outbox queries had no `outbox(record_id, version)` index. That made the query quadratic. Locally, on the same 65,151-record catalog:

| Step | Before | After the index |
|---|---|---|
| `catalog.verify` | 195 s | 3.6 s |
| Library audit (full) | 191 s | 9.3 s |
| Backup (with verify) | not measured separately | 16.4 s |
| Restore (with verify) | not measured separately | 12.2 s; fingerprint identical |

**After the change, on CI.** Library branch acceptance at `905b0be8` (CI run 48778092125, same runner type, synthetic forced cycles; all 9 checks passed):

| Cycle | Total | Catalog start | Intake | Publish | Backup | Library audit | Peak memory |
|---|---|---|---|---|---|---|---|
| 1 rebuild | 524.6 s | 473.4 s | 1.5 s | 36.0 s | 7.0 s | 6.7 s | 862 MB |
| 2 restore | 60.6 s | 5.7 s | 1.4 s | 39.4 s | 6.6 s | 7.5 s | 1,039 MB |
| 3 rejected artifact | 60.0 s | 5.7 s | 0.0 s | 40.2 s | 6.7 s | 7.4 s | 985 MB |
| 4 recovered | 94.7 s | 5.7 s | 1.4 s | 38.6 s | 0.0 s | 6.7 s | 1,057 MB |
| 5 corrupted latest backup | 61.3 s | 6.1 s | 1.4 s | 39.8 s | 6.7 s | 7.3 s | 1,042 MB |

- **The normal (restore) cycle fell from 495.6 s to 60.6 s.** Of the 60.6 s, about 46.5 s leads to verified publication; the other 14.1 s is maintenance after publication (backup and audit).
- **Publication is now the largest step,** at about 40 s for 144 files.
- **A rebuild from the repository** (first cycle, or no usable backup) still takes about 8 minutes. That is the cost of re-filing 65,000 records, which is why backups are kept.
- **Cycle 5** rejected the corrupted latest backup, restored the previous one, and verified publication within the time limit.

## 2. Publication latency separated from maintenance

Each cycle receipt now has a `phases` block:

- `to_verified_publication`: catalog start, intake, publication and independent verification. This is what fans wait for.
- `of_which_catalog_start`: the part spent restoring or rebuilding.
- `maintenance_after_publication`: backup and library audit. These run after publication is verified and never delay it.

## 3. Bounded backups and recovery

- **Retention:** one cache holds `latest/` and `previous/`. Older `stage2-catalog-` caches beyond the newest two are pruned.
- **Fallback:** a cycle tries each supplied backup in order. A missing manifest or a failed restore (including a failed verification) rejects that backup, and the receipt records it in `rejected_backups`. The cycle then tries the next backup, and rebuilds from the repository if none verifies.
- **Acceptance Cycle 5** corrupts one byte of the latest backup's catalog. The cycle must restore from the previous backup with the expected fingerprint and still verify publication.

## 4. Queue bound and emergency stop

- **Queue bound:** one concurrency group with `cancel-in-progress: false` allows at most one running and one pending cycle. GitHub drops older pending runs. A dropped cycle needs no replay, because the next cycle files the committed state on `main`.
- **Emergency stop:** set the `RECORDS_ROOM_STAGE` repository variable to `dormant` (every job reads it at start), or disable the workflow. Running and queued cycles can be cancelled through the Actions API. A cancelled cycle leaves the previous cache intact. Production publication is untouched, because Stage 2 never writes to `main` or the live site.

## 5. Independent publication path (plan only, not activated)

The verified generation could be published to a separate Pages-compatible branch or artifact. This would be independent of the analytics build, so essential results could still publish if the full dashboard build failed. Activating it needs:

- owner approval;
- a decision on where it is hosted; and
- a rollback rehearsal.

**No publisher has been created or enabled.**

## 6. Measurement limits

- The 95%-within-5-minutes objective for essential results is unchanged.
- All Stage 2 timings so far are **synthetic forced cycles**. Zero production chains record availability, publication and readback together. No claim of representative regular-season reliability is made. Representative evidence cannot exist before the 2027 season.
- Cycle duration is not the same as latency. Latency would be measured from source availability to readback on the live site.
