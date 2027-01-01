# Repeated-failure suppression (plan A2; owner authorization 2027-01-01)

**Problem.** On January 1, 2027, ten refreshes acquired CFBD data (2–4 requests each) and then failed the same
validation step. Each had its own run ID and repository SHA. The SHAs differed because automated data commits
(research knowledge, Records Room facts, latency records) landed in between. The executable code changed only twice.
The watcher's per-event retry limit could not see the pattern, because each watcher run starts afresh.

**Gate.** `cfb_analytics.refresh_suppression` runs in `game_day_gate`, before any acquisition. It finds the most recent
refresh that reached acquisition, looking past runs the gate skipped and runs it suppressed. It suppresses a new
acquisition only when all of these hold:
- that refresh failed a **deterministic** stage (validation, rankings build, archive verification or scenario pairing);
- the **code fingerprint** is unchanged. The fingerprint covers the Git tree entries of `src/`, `tests/`, `scripts/`,
  `pyproject.toml` and `refresh-data.yml`. Data, research and site files are excluded;
- no exception applies.

**Exceptions (acquisition proceeds).**
- The code or contracts changed.
- A game became due after the failure (kickoff plus 3 h 30 min), and no official-source final covers it yet. This is
  a new essential event.
- A person dispatched the run: owner recovery or correction.
- At least 24 hours have passed since that failure. One bounded recovery probe a day per fingerprint, which also lets
  the daily reconciliation pick up CFBD corrections.
- The last failure was transient (the acquisition request, the checkout or the runner), or the last acquisition
  succeeded.
- The gate itself cannot read the run history, so it never blocks a refresh on its own failure.
- `independent_results` runs make no CFBD request, so the gate does not apply to them.

**Essential publication is unaffected.** Official-source finals publish through `rapid_publication`, which makes no
CFBD request. A suppressed refresh makes no CFBD request, commits nothing and records its reason in the step summary.

**Evidence.** `tests/fixtures/refresh-history/january-2027.json` holds the actual runs: IDs, SHAs, refresh outcomes,
failed steps and fingerprints. Replayed in order (`tests/test_refresh_suppression.py`):

| Measure | Result |
|---|---|
| Acquiring failures | 10 |
| Distinct SHAs | 10 |
| Distinct code fingerprints | 3 |
| Acquisitions with the gate | 3 (53085026995, 53121054012, 53159427629: the first run of each fingerprint) |
| Acquisitions avoided | 7, about 14–28 CFBD requests |

The 18:53 scheduled run is also suppressed, because its fingerprint failed at 15:33, less than 24 hours earlier.
