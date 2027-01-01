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

**Correction (revised after the independent acceptance review of `c9db23c3`).**
- **The catalog enforces the exception itself** (`Catalog.put`, `_absent_state_allowed`). A caller's
  `reports_absent_state` request is honoured only when all of these hold:
  - the record is a game;
  - no version of it was ever completed;
  - the incoming version is a final with both scores;
  - every identity and schedule field equals the current version's, so an older observation never rolls back schedule
    information.

  Otherwise the request is refused as stale. Each use writes `older_observation_reports_absent_state` to the control
  log in the same transaction, and an interrupted write leaves neither a version nor a log entry.
- **Observation order uses the newest observation of any version,** not only the current one. Once the exception is
  used, later files must still be newer than everything the record has seen.
- **`Intake` retries only an older final on an open game,** with the current version plus the older observation's
  result fields.
- **A different final against an accepted final is adjudicated, never silently replaced.** This follows
  `docs/SCORE-CONFIRMATION.md`: "A later different report against a verified final marks it disputed and never replaces
  it". It opens a `conflict_case`, and the accepted record stands. Correction authority is limited to these cases:
  - a `corrected` result (the rapid pipeline's corroborated correction);
  - the provider revising its own unreviewed final;
  - a stronger result superseding a single-publisher provisional final.

  An older different final is refused as stale, as before.
- **A stronger standing is never downgraded.** A single publisher's matching final leaves a confirmed or corrected
  official final, or the provider's own final, unchanged. This was found while replaying the simulated post-reset
  refresh (`scripts/simulate_postreset_refresh.py`): a newer provisional event was being classified as a
  "confirmation" of a provider final.
- **Provisional filing is separate:** a provisional final stays `provisional`, with catalog verification `provisional`
  and model ingestion off.
- **A pregame forecast follows its game across identifiers** (`postseason.keep_pregame`). An example is the Miami–Utah
  quarterfinal, forecast under `calendar-2026-Utah-Miami-(FL)-2026-12-31` and completed as 401874299. The match needs
  the same two teams, within a day of the same kickoff, and exactly one earlier row.

**Tests.**
- `tests/knowledge/test_a1_integrity.py`:
  - replays the review's stress case in the frozen scenario and checks each of the review's 35 dispositions
    (`tests/fixtures/pass0/independent-review-dispositions.csv`) event by event: result, status, verification,
    observation time, preserved history and unchanged schedule;
  - checks that the other 17 events are unchanged and that replay is idempotent;
  - exercises the direct catalog API (schedule rollback, non-final, no request, interrupted write, an older contrary
    final, observation order after the exception);
  - reproduces the review's 401874403 case: a contrary provider final opens a conflict, a contrary provisional final
    opens a conflict, and an explicit correction is accepted with history kept.
- The replay test (`test_intake.py`) has no aggregate allowance. Each rapid event's outcome is derived independently
  from its own game's state.
- `test_dependent_forecasts_are_marked_update_pending` makes its own kickoff change on its own copy, and every scenario
  test in `test_intake.py` gets its own catalog. Each passes run alone.
- `tests/test_scenario_provenance.py` binds every frozen fixture to `fixtures/scenario-2026-12-31/MANIFEST.json`: the
  exact bytes, sha256 and Git blob of main at `8bf20640`, all eight files from that one commit.
- `tests/knowledge/test_live_candidate.py` validates the live candidate independently of the frozen scenario: rapid
  identity, no contrary final without authority, no duplicate postseason game across identifiers. It also proves that
  a broken live candidate is rejected while the frozen counterpart stays valid.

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
