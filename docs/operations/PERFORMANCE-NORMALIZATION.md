# Hardware-normalized frontend performance testing (investigation, 2027-01-01)

**The protection.** `web/tests/v6-browser.mjs` runs the playoff scenario simulation five times at a 390 px width under
4x CPU throttling. The median must be at most **3,000 ms**. This is the predeclared budget, and it stays unchanged.

**The problem.** GitHub's standard runners are not one machine. The same code, measured in 58 CI runs (collected
2027-01-01 from the V5 and V8 acceptance logs), gives medians that depend on the runner's CPU model:

| Runner CPU (4 vCPU) | Runs | Median of medians (ms) | Range (ms) | Over 3,000 ms |
|---|---|---|---|---|
| AMD EPYC 9V45 | 7 | 1,639 | 1,587–2,111 | 0 |
| Intel Xeon 6973P-C | 4 | 2,332 | 2,285–2,388 | 0 |
| AMD EPYC 9V74 | 20 | 2,368 | 2,279–2,994 | 0 |
| Intel Xeon 6975P-C | 14 | 2,490 | 2,468–2,516 | 0 |
| AMD EPYC 7763 | 11 | 2,988 | 2,934–3,320 | 4 |
| Intel Xeon Platinum 8573C | 2 | 3,056 | 2,813–3,300 | 1 |

- **All five budget failures came from the two slowest CPU families.** Identical code measures about 1.8x slower on
  the slowest runner than on the fastest.
- So a pass or fail today says more about which machine was assigned than about the code. A failure on a slow runner
  is noise. Worse, a genuine 20% regression would pass unnoticed on a fast runner.

**Options considered.**

| Option | Verdict |
|---|---|
| Raise the budget, or rerun until it passes | **Rejected.** It weakens the standard, and reruns are limited to one. |
| A per-CPU-model table of budgets | **Rejected.** New runner models appear without notice, and the table would be hand-tuned. |
| **Calibrate each run:** time a fixed, app-independent workload under the same throttle, in the same page, and express the benchmark relative to it | **Proposed.** It tracks the actual machine, and it needs no table. |

**Step 1 (this change): measure only.**
- The test now also times a deterministic calibration workload: xorshift numbers, a numeric sort, and an object
  build with a JSON round trip. It runs five times, under the same 4x throttle.
- It logs the calibration median and the benchmark/calibration ratio, and records `calibrationMs4x` in the results.
- The cost is about 4 s per run. **The 3,000 ms assertion is unchanged.**

**Step 2 (after about 20 runs across at least three CPU families): decide on the evidence.** Normalization is adopted
only if the ratio is stable across CPU models, with a coefficient of variation under 5%, while the raw medians vary
about 1.8x. The assertion would then become two checks:
1. **Normalized:** benchmark × (reference calibration ÷ this run's calibration) ≤ 3,000 ms. The reference calibration
   is the median calibration measured on the reference CPU family (AMD EPYC 9V74, the most common), fixed in the test.
2. **An absolute ceiling kept as a backstop:** the raw median must not exceed the slowest runner's observed normal
   (3,320 ms). A slow runner can never excuse a genuinely slow build.

**Step 2 effect.** It makes the test **stricter on fast runners**, which catch regressions they now miss, and fairer
on slow ones. If the ratio turns out unstable, the calibration is removed and the raw budget stays as it is. Step 2 is
a change to a safeguard: it goes in its own reviewed PR, with the collected data.
