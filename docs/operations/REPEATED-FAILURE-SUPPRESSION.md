# Repeated-failure suppression (plan A2)

This is the corrected design, after the independent acceptance review of `fee9f967`.

## Problem
From 2027-01-01 03:54 to 20:40 UTC, ten consecutive refreshes each spent CFBD requests and then failed the same
validation step with unchanged code. The repository SHA changed between them only because automated data commits had
landed. The first version of this fix decided from the latest workflow run, which had three flaws:
- its state did not survive skipped runs;
- any success cleared it;
- it could not tell whether a recovery was actually published.

## Design
All of it is in `src/cfb_analytics/refresh_suppression.py`.

**Storage.** One incident record, `operations/refresh-incident.json`, lives on the existing shared-ledger branch
(`operations/quota-ledger`). It is written with the same optimistic compare-and-swap as the CFBD quota ledger. It adds
no new branch, service, schedule or permission.

**Lifecycle**

| Event | Effect |
|---|---|
| Metered acquisition, then failure at a deterministic stage (build or validation on retained inputs) | A new `suspected` incident, keyed by the code fingerprint and the failure signature (failed steps plus failing test IDs from the validation step's JUnit report) |
| The same fingerprint and signature fail again | `confirmed`. Only a confirmed incident suppresses |
| Failure at any other stage (acquisition, checkout, runner) | Transient. Recorded, but it never opens or escalates an incident |
| A run that acquired nothing (retained snapshot, quota withheld, rapid publication) | No state change. A nonacquiring success never clears an incident |
| A successful acquiring refresh | `recovering`, with the new report's `generated_at`. This never suppresses |
| A deterministic failure while recovering | `confirmed` again |
| The live site's `season-report.json` shows the recovered `generated_at` | Cleared and moved to history (bounded to 20) |

**Gate (before acquisition).** A confirmed incident with unchanged code suppresses acquisition, except:
- a run started by a person;
- changed code;
- a newly eligible game;
- a daily probe (24 h after the last acquisition).

A game is eligible when it is:
- overdue (expected final passed and no final at all);
- resolved only provisionally;
- an official final awaiting the CFBD record;
- an official correction or dispute against a CFBD final.

Every acquisition covers every game eligible at that moment, so each game justifies at most one acquisition until a
recovery is verified live. The gate never suppresses on its own failure: an unavailable store or API means
acquisition, and the quota ledger still bounds spending.

**Monitoring during suppression.** When the gate suppresses, the gate job runs the watch keeper itself, because the
refresh job that normally runs it is skipped. Official finals keep publishing through `rapid_publication`, which makes
no CFBD request.

**Rejected candidates.** On a failure, the job uploads a 14-day workflow artifact containing the CFBD-derived snapshot,
the report and the test report. These are files of the same class the job commits publicly on success. It never
includes `data/knowledge/acquired`, which stays in the private store (B6). There is no cost on a public repository.

**A4 integration.** Readback uses the live site files that the publication check reads. Eligibility reads the retained
CFBD snapshots and `fast-results.json`. No new game-tracking system is added.

## Evidence
`tests/test_refresh_suppression.py` (11 tests) replays the real January history
(`tests/fixtures/refresh-history/january-2027.json`). The ten acquisitions become six:
- each of the three code fingerprints gets its failure and one confirming retry;
- the due official finals were covered by the first acquisition;
- the other four runs are suppressed.

The tests also cover:
- the transient versus deterministic distinction;
- a different signature;
- skipped runs and nonacquiring successes;
- readback-only clearing and reopening during recovery;
- overdue, provisional and correction eligibility, once each;
- coverage across superseding incidents;
- the probe, a code change and person runs;
- JUnit parsing;
- the workflow wiring.

## Merge order
This branch is stacked on #321 (A1), because both add a release manifest to `tests/test_protected_guard.py`.
Merge #321 first.
