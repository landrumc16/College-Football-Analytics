# Python test-suite runtime budget

`tests/conftest.py` fails a pull-request run when the full suite exceeds its budget (deployment runs only warn,
`CFB_TIME_BUDGET=warn`). The per-test limit (60 s) is unchanged. The suite budget moved from 300 s to 360 s on
2026-12-10 with owner approval, after the investigation below, and to 480 s on 2026-12-24 with owner approval.

## Symptom

Pull-request runs of "Python model tests" began failing only at the budget step: every test passed but the suite took
312–321 s (for example, ninth-pass head `5caf4717`: 1,416 passed in 312 s; historical job 1,412 passed in 312 s).

## Evidence

**CI history** (~400 runs of workflow 403260180 since 2026-11-30)

| Date | Tests | Median runtime | Per test |
|---|---|---|---|
| Nov 30 | 1,042 | 53 s | 50 ms |
| Dec 3 | ~1,200 | 112 s | 93 ms |
| Dec 10 | 1,394–1,416 | 232 s | 164 ms |

- **Runner variability.** The same 1,407-test suite ran in 182–318 s across 11 runs, and the 1,416-test suite in
  208–321 s: a spread of about 75% for identical code.
- **Recent medians** since Dec 8: push runs 235 s (41 runs) and pull-request runs 252 s (18 runs).

**Local, uncontended comparison**

- **Same files, then and now.** On the same 166 test files, Dec 2 `main` (`3f420056`) ran 1,170 tests in 54 s; the
  current code runs 1,189 tests in 70 s.
- **Common test IDs.** Across the 1,176 tests both versions share, time went from 47.3 s to 63.5 s (×1.34). Two tests
  account for most of the change, and neither is a regression:
  - the V9 scenario-packet complete review build, 0 s → 9.5 s (it was effectively skipped on Dec 2);
  - the V10 pass-A live audit, 0.02 s → 1.98 s.
  The remainder grew about 10%, in line with the larger season data.
- **New tests.** `tests/knowledge` (Records Room filing, rebuild, restore and history acceptance) adds 109 tests that
  take 116 s; its slowest are kernel lifecycle (26 s), population setup (16 s), intake setup (14 s) and rebuild
  (13 s). Nine other new top-level files add 78 tests in 53 s.

## Conclusion

The growth comes from new tests plus runner variability. No application code path or individual test regressed, and
no test makes a network call or sleeps. A 360 s budget leaves about 12% headroom over the worst run observed (321 s)
and still catches the failure the budget exists for (the Nov 30 regression took about 20 minutes). Assertions,
research validation and integrity code were not changed. Application performance and data-freshness requirements are
separate checks and are unaffected.

If runs approach 360 s again, profile with `pytest --durations=30` before raising the budget. Consolidating the
repeated catalog setup in `tests/knowledge` is the most likely saving.

## 2026-12-24: 360 s to 480 s (owner-approved)

PR #243 head `7ea9ffc5`: all 1,640 tests passed in each run, in 337 s, 396 s and 381 s on CI and 307 s locally. Only
the budget step failed. The slowest tests are the knowledge-library rebuild tests (about 70 s together:
`tests/knowledge/test_kernel.py` population, determinism and lifecycle tests). They cannot be shortened without
changing what they verify. The owner authorized 480 s on the condition that every individual test stays intact and no
application performance standard, analytical protection or validation requirement is weakened. Nothing else changed:
the 60 s per-test limit, the 3,000 ms 4x-CPU budget and the 1,688 px Home limit are as before.
