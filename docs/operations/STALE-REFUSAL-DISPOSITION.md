# Stale-observation refusal: disposition (2027-01-01)

**Finding.** The independent audit (pinned `bfa4afe7`, §7) found that replaying the committed official-source finals
against a rebuild from fresher CFBD snapshots produced 35 stale refusals, where the replay test allows only refusals for
games a newer snapshot already shows final (17). It asked for each refused event to be inspected before #321 merges,
and warned against raising the limit.

**Reproduction.** Only the top-level `retrieved_at` of `data/cfbd-2026-games.json` and `data/cfbd-2026-postseason.json`
was restamped from `2026-12-15T12:25` to `2027-01-01T12:25`. The current-season catalog was rebuilt, and the committed
`web/public/fast-results.json` was replayed through `Intake.fast_results`.

| | unchanged | stale_refused | result |
|---|---|---|---|
| Before the fix | 17 | 35 | 0 |
| After the fix | 17 | 0 | 35 |

**Classification of the 35 refusals.**
- **(a) Already accepted final:** 0.
- **(b) Open game refused only because the snapshot was retrieved later:** 35.

Every one is class (b): an official final observed in December, for a game the restamped snapshot still lists as
unplayed. It was refused because the rebuild filed that game with the snapshot's *retrieval* time as its observation
time, and `Catalog.put` refuses any older observation. A real refresh in which CFBD lags behind the official sources
would have dropped these finals from the Records Room.

**Rule (owner decision, 2027-01-01).**
- An independently verified final remains authoritative when a later-retrieved snapshot is incomplete.
- Retrieval time alone does not establish superior evidence.
- Conflicting verified evidence goes to adjudication and never silently overwrites an accepted record.

**Correction.**
- `Catalog.put` takes `reports_absent_state`.
- `Intake` sets it only when the incoming version reports a final and the current version does not. The older
  observation is then filed with its true observation time, and the exception is written to the control log as
  `older_observation_reports_absent_state`.
- In every other case the existing rule stands. In particular, an older final never replaces a newer final: that is
  still `stale_refused`, and a differing same-time claim is still a conflict case.

**Tests.**
- `test_a_verified_final_is_filed_though_an_incomplete_snapshot_was_retrieved_later`: fails without the fix, passes
  with it.
- `test_the_incomplete_snapshot_exception_never_lets_an_older_final_replace_a_newer_final`.
- The replay test's allowance is unchanged. It still permits refusals only for games a newer snapshot shows final, and
  it now passes under the stress case (60 of 60 across the six affected modules; the audit observed 59 of 60).

**Refused events (before the fix).**

| Game | Event status | Official observed (UTC) | Snapshot retrieved (restamped) | Snapshot shows final | Class |
|---|---|---|---|---|---|
| 401874403 | confirmed | 2026-12-21T22:42 | 2027-01-01T12:25 | no | b |
| 401874404 | confirmed | 2026-12-21T22:42 | 2027-01-01T12:25 | no | b |
| 401932016 | confirmed | 2026-12-21T22:42 | 2027-01-01T12:25 | no | b |
| 401874405 | confirmed | 2026-12-21T22:42 | 2027-01-01T12:25 | no | b |
| 401874406 | confirmed | 2026-12-21T22:42 | 2027-01-01T12:25 | no | b |
| 401874295 | confirmed | 2026-12-21T22:42 | 2027-01-01T12:25 | no | b |
| 401874296 | provisional | 2026-12-21T22:42 | 2027-01-01T12:25 | no | b |
| 401874297 | confirmed | 2026-12-21T22:42 | 2027-01-01T12:25 | no | b |
| 401874298 | confirmed | 2026-12-21T22:42 | 2027-01-01T12:25 | no | b |
| 401874407 | confirmed | 2026-12-21T22:42 | 2027-01-01T12:25 | no | b |
| 401874408 | provisional | 2026-12-21T23:19 | 2027-01-01T12:25 | no | b |
| 401874409 | provisional | 2026-12-22T22:03 | 2027-01-01T12:25 | no | b |
| 401874410 | provisional | 2026-12-23T02:32 | 2027-01-01T12:25 | no | b |
| 401874411 | provisional | 2026-12-23T05:08 | 2027-01-01T12:25 | no | b |
| 401874412 | confirmed | 2026-12-24T03:15 | 2027-01-01T12:25 | no | b |
| 401874413 | provisional | 2026-12-24T03:15 | 2027-01-01T12:25 | no | b |
| 401874417 | provisional | 2026-12-27T01:18 | 2027-01-01T12:25 | no | b |
| 401915245 | confirmed | 2026-12-30T22:43 | 2027-01-01T12:25 | no | b |
| 401874414 | provisional | 2026-12-30T22:43 | 2027-01-01T12:25 | no | b |
| 401874415 | confirmed | 2026-12-30T22:43 | 2027-01-01T12:25 | no | b |
| 401874416 | confirmed | 2026-12-30T22:43 | 2027-01-01T12:25 | no | b |
| 401874418 | confirmed | 2026-12-30T22:43 | 2027-01-01T12:25 | no | b |
| 401874419 | confirmed | 2026-12-30T22:43 | 2027-01-01T12:25 | no | b |
| 401874420 | confirmed | 2026-12-30T22:43 | 2027-01-01T12:25 | no | b |
| 401874422 | confirmed | 2026-12-30T22:43 | 2027-01-01T12:25 | no | b |
| 401874423 | confirmed | 2026-12-30T22:43 | 2027-01-01T12:25 | no | b |
| 401915453 | confirmed | 2026-12-30T22:43 | 2027-01-01T12:25 | no | b |
| 401874425 | confirmed | 2026-12-30T22:43 | 2027-01-01T12:25 | no | b |
| 401874426 | confirmed | 2026-12-30T22:43 | 2027-01-01T12:25 | no | b |
| 401874424 | provisional | 2026-12-31T04:33 | 2027-01-01T12:25 | no | b |
| 401874427 | provisional | 2026-12-31T04:33 | 2027-01-01T12:25 | no | b |
| 401874429 | provisional | 2026-12-31T20:31 | 2027-01-01T12:25 | no | b |
| 401874396 | provisional | 2026-12-31T22:38 | 2027-01-01T12:25 | no | b |
| 401874430 | confirmed | 2027-01-01T00:29 | 2027-01-01T12:25 | no | b |
| 401874431 | provisional | 2027-01-01T04:07 | 2027-01-01T12:25 | no | b |
