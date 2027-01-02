# Independent final-score authority

Owner direction, 2026-12-30, with that day's correction: CFBD must not be a mandatory dependency for independently
verified final scores. Verified results come from authorized online sources; CFBD supplies comprehensive statistics
later and reconciles. The goal is independence from any single data provider.

## The lifecycle

| Step | What happens | Where |
|---|---|---|
| 1. Monitor | The event watcher reads the authorized free school, conference and NCAA calendars (robots.txt and crawl delays honoured, one fetch per calendar per round). | `official_feeds.py`, `ai_research.ResearchStep` |
| 2. Verify | The game identity must match the retained schedule: game ID, home, away, observed after kickoff. `ai_research.verify` grades the score across publishers. A final with one original entry is re-read every 2 minutes for its first two hours (60 reads, sharing each round's calendar reads), then every 3 hours for up to 7 days (16 more), until a second independent entry agrees. | `ai_research.verify`, `corroboration_due` |
| 3. Publish | Two independent official entries stating the same final, with no conflict, make it **authoritative**. Independence counts original entries, not websites: each school's own calendar is its own entry, and a conference calendar is a copy of its member's entry (see below).: status `confirmed`, `verified_by: two_official_sources`, `verified_at`, publishers kept in `score_confirmation`. Labelled "Verified Final — Two Official Sources". A final with one official publisher stays `provisional`. | `rapid_results.transition` |
| 4. Update | Team records, standings and the postseason bracket move at once. For a regular-season final, the rapid publication dispatches a refresh with `independent_results=true`. That refresh makes **no CFBD request**: it applies the verified official finals to the retained snapshot and recalculates ratings and forecasts with the unchanged methodology, but only when every FBS game due a result has one. | `independent_results due`, `refresh.py` (`CFBD_WITHHOLD`), `official_results.py` |
| 5. Statistics | CFBD's comprehensive statistics come with the daily baseline refresh, not per game. The watcher spends no CFBD calls detecting an independently verified final. | `Watcher.adopt_independent_finals` |
| 6. Reconcile | CFBD's score is compared with the independent one. Agreement is recorded (`reconciliation.status: cfbd_agreed`). A difference is **not assumed correct**: the final becomes `disputed` (`cfbd_disagrees_under_review`, "Final Under Review — Sources Disagree"). The independently verified score stays shown, and every report is kept in `competing_evidence`. The official calendars are re-read on the same bounded schedule. The review closes only when the sources agree: CFBD reports the independent score (`cfbd_revised_to_independent`), or two official publishers report CFBD's score (`official_sources_agree_with_cfbd`, shown as corrected). Independent verifications, reconciliations and review evidence are archived permanently in `research/archive/rapid-confirmed`. | `rapid_results.review`, `export_confirmed` |

`python -m cfb_analytics.independent_results status` counts the published finals at each stage.

## Records Room conflicts and adjudication (2027-01-02)
In the Records Room catalog, a final that contradicts an accepted final opens a conflict case. The accepted score stays
published, marked `review: under_review`, until one of these resolves it:
- rapid correction evidence (CFBD and two official publishers agreeing on the new score);
- the provider revising a final it filed itself;
- a reviewed adjudication in `operations/score-adjudications.json`, with an owner or librarian decision that cites
  evidence.

A status label is never authority. Details are in `docs/operations/STALE-REFUSAL-DISPOSITION.md`.

## Score verification is not statistical completeness

| | Provisional | Independently verified | CFBD reconciled |
|---|---|---|---|
| Score | Final, labelled provisional | **Authoritative** | Authoritative (CFBD's if it differed) |
| Sources | One official publisher | Two independent official publishers | Independent publishers + CFBD |
| `status` | `provisional` | `confirmed` | `confirmed` / `corrected` |
| Team records | Updated | Updated | Updated |
| Regular-season ratings and forecasts | Not recalculated | Recalculated without CFBD | Recalculated |
| Game statistics (`statistics_pending`) | Pending | **Pending** | From CFBD |

## Validation that is unchanged

- Only authorized sources are read; an URL alone never authorizes acquisition.
- News reports, aggregators or a single publisher never verify a final.
- A disagreement between publishers is a conflict and publishes nothing. A later different report against a verified
  final marks it disputed and never replaces it.
- A score that differs from one already shown is not verified in the same step; corroboration re-reads it.
- Ratings recalculate from official finals only under the existing `official_results.py` rules, and
  `model.py`, `pipeline.py` and `predictions.py` are unchanged.
- CFBD is never assumed correct against an independent verification; a disagreement is reviewed (step 6).
- A result never changes a pregame forecast (`postseason.preserve_forecasts`, the V9/V10 forecast archives).

## Evidence

- On the real Nov 28, 2026 slate (`scripts/rapid_acceptance.py`), 31 of 35 finals were stated by two official
  publishers. All 35 matched CFBD exactly, so under this lifecycle 31 would have been authoritative before CFBD.
- On Dec 30, the ACC and American calendars alone independently matched 8 of the 30 single-publisher postseason
  finals, with no disagreement.
- In a watcher simulation, a game due a result costs 10 CFBD detection calls over 20 minutes. Once it is independently
  verified, it costs none (`tests/test_independent_results.py`).

## Ratings during a dispute and with a missing result

Both are owner-approved as of 2026-12-30, and activated after validation. See `docs/ANALYTICAL-INPUTS.md`:
- while CFBD disagrees with an undisputed independent verification, the ratings read the verified score, disclosed as provisional;
- an unreported game no longer blocks recalculation: it is named and left out until it arrives.

## Detailed statistics

See `docs/BOX-SCORE-SOURCES.md`, the owner-authorized investigation of official conference box scores. Until the
owner approves a box-score source, CFBD remains the only source of comprehensive statistics. It is no longer a
dependency for final scores, team records or the ratings that use them.

Tests: `tests/test_independent_results.py`, `tests/test_score_corroboration.py`, `tests/test_rapid_acceptance.py`,
`tests/test_rapid_production_replay.py`.

## Source independence (2026-12-31)

**Evidence.** A Sidearm conference calendar republishes each member school's own schedule entry, written from that
school's side. For example, the ACC lists "[L] Football Louisville vs Auburn", "L 17-61", with Louisville's radio
station and ticket link. The same format appears on the Mountain West, Sun Belt, Pac-12 and MAC calendars. In
non-conference games, each conference copies its own member.

**The rule.**
- A school's calendar and its conference's copy are one entry.
- Independent confirmation needs both schools' own entries, or one of them plus another independent official publisher.
- Each official claim carries its `upstream` school. Independence counts those (`ai_research.source_key`, `rapid_results.score_confirmation`, `postseason_feeds.combine`).
- The classes are in `operations/source-rights.json` → `independence`.

**Applied to finals already published** (`source_independence.review`, on every publication, no network access):
- a verification resting on one entry is withdrawn: provisional again, not a ratings input;
- a provisional final whose stored reports already include both schools' entries, agreeing with no conflict, is verified from that stored evidence, dated when the reports were observed.

Decisions are logged in `independence_reviews`. History and the immutable archive are never rewritten.

**First application, from the production state on 2026-12-31:**
- **Withdrawn (3):** Louisville at Auburn, Liberty at New Mexico, East Carolina at South Carolina. Each school's own calendar plus its conference's copy, so one entry.
- **Verified from stored evidence (10):** Kennesaw State at Tulsa, Buffalo at North Texas, South Alabama at Fresno State, UConn at Florida Atlantic, Cincinnati at Alabama, Indiana at BYU, Boise State at Texas, Texas Tech at Miami, Appalachian State at Middle Tennessee, Louisiana at Jacksonville State.

**Applied in production (2026-12-31 03:56 UTC, first publication on the #300 code):**
- the 10 verifications and 3 withdrawals above, exactly as predicted;
- live afterwards: 21 independently verified, 10 provisional.

**Transitional note.**
- A watcher run checks out the commit it started on, and lasts up to about six hours.
- The run started at 21:56 UTC on Dec 30, and the one queued behind it, use pre-rule code, so they still label a school-plus-conference pair as two sources.
- At 04:04 one did so for Louisville at Auburn. Publication confirmed the game and the review withdrew it again in the same commit, so nothing incorrect was published.
- Metrics count distinct games, and the log keeps each decision. This stops once a watcher run starts on current code.

## Normal operations (from 2026-12-31)

Independent score acquisition is part of normal operations. Nothing here needs a person during a game.

| Function | Runs in | Evidence it works |
|---|---|---|
| First official final, read every 2 minutes from kickoff + 3 h | event watcher | 48 of 48 games first reported by official sources |
| Second independent entry, every 2 minutes for 2 h, then every 3 h | event watcher | Awaiting a game on current code |
| Independence review of every published final | each publication (`rapid_results_cli`) | Applied 2026-12-31 03:56 UTC: 10 verified, 3 withdrawn |
| CFBD reconciliation of statistics | daily refresh, when quota allows | 17 of 17 official and CFBD finals agreed |
| Coverage directory, study exposure, library findings | weekly research laboratory | First weekly run pending |
| Metrics | `python -m cfb_analytics.independent_results metrics` | Reported in the weekly operational review |

**Not yet demonstrated; do not call operational independence complete until these exist:**
- first-report-to-independent-verification latency on current code;
- verified result to analytical update (first regular-season game of 2027);
- CFBD quota saved by independent finals (the quota resets in January; compare calls per game day before and after);
- final whistle to publication at the 5-minute objective (12 of 30 so far).

**Daily refresh timing.** The 11:23 UTC schedule starts late, not never.
- Every scheduled start from Dec 19 to Dec 30 landed between 15:56 and 21:33 UTC.
- Results do not wait for it: the watcher publishes finals and dispatches refreshes itself.
- Scheduled failures from Dec 19 to 24 were the 72-hour CFBD snapshot limit while the quota was exhausted. Resolved from Dec 25 by publishing from the retained snapshot.
- The Dec 30 failure was journal citation drift. Journal previews cite Records Room records by their current version. When a cited record gets a new version, the committed previews go stale, and every test run fails until someone re-renders them (`python -m cfb_journal build`, done in #301).
- **Open.** The fix belongs in the journal, not the release: pin each citation to the record version consulted when the article version was made. The Records Room release may stage only its two facts files, and that safeguard stays. The current articles cite Texas Tech records, and Texas Tech's season is over, so recurrence before the fix is unlikely.

**Bracket result status (fixed 2026-12-31).** `postseason --apply-rapid` updated only games not yet marked completed.
A bowl's first, provisional application marked it completed, so its later verification never reached the bracket: 30
results read "Provisional Final" while 20 of them were verified. A result applied by this step now follows its event.
A final from the retained CFBD calendar is still never replaced. The next refresh run applies the correction to the
published file.

**Commercial copy (2026-12-31).** Official calendars are `research_only` for commercial use (Sidearm terms). The
Institute's publication is unchanged; see `docs/commercial/SOURCE-LICENSING-REVIEW.md` §2.3.
