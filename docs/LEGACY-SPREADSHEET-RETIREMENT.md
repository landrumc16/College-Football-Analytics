# Legacy Google Sheets retirement (Nov 29, 2026)

GitHub is the only active CFBD data-acquisition system. The original Google Sheet and its Apps Script are kept as an inactive historical backup.

## 1. Dependency audit

| Direction | Finding |
|---|---|
| GitHub reads the sheet live | **None.** No workflow, Python module or web code calls the Sheets or Drive API or a `docs.google.com` URL. `tests/test_legacy_spreadsheet_retirement.py` enforces this. |
| GitHub uses spreadsheet-derived data | Frozen Week 7 snapshots only (`tests/fixtures/2026-week7-*.json`). They feed the diagnostic parity audit (`cfb_analytics.parity`, a non-blocking step in `dashboard.yml`) and the `workbook_2026_baseline` provenance label. Both are offline. |
| The sheet reads GitHub | None. |
| Shared resource | **The same CFBD account.** Measured, not assumed: after GitHub's last metered call (08:45 UTC, ledger `remaining: 2`), GitHub made no further CFBD calls. The sheet's weekly trigger ran at 09:03 UTC, and at 13:54 UTC CFBD's free `/info` reported `remainingCalls: 0` for GitHub's key. The sheet's run spent the reserve GitHub kept for Sunday's poll publication. GitHub's quota ledger cannot see or coordinate those calls. |

There is no production dependency on the sheet.

## 2. Content that existed only in the sheet: now preserved

See `research/archive/legacy-spreadsheet/README.md`. In short:

- **Archived in the repository:**
  - a values-and-formulas snapshot of all 26 tabs, with CFBD betting lines and values derived from them redacted (431 cells), because CFBD allows lines only inside team and game pages;
  - the archived Apps Script source;
  - the research and tuning code bundle.
- **Already in GitHub:**
  - the tuned constants and the preseason-prior formula (`workbook_2026_baseline`, `cfb_analytics.model`);
  - the observational analysis of PredictionHistory (`docs/V2-OBSERVED-PARITY-RESULTS.md`).
- **Kept in Drive only:** the complete, unredacted frozen `.xlsx` export (`CFB_Research`) and the raw CFBD historical game files with betting lines (`CFB_History`). Under the source rules they are not copied into this public repository.

The sheet's calculations are superseded by GitHub equivalents: ratings, rankings, predictions, season simulation, CFP projection, conference standings, remaining SOS, accuracy and AP poll comparison. None of its features is needed for production.

## 3. Disabling the automated CFBD triggers (owner step)

The script is bound to the spreadsheet. Its triggers can only be changed inside the Apps Script editor, which none of the connected tools can reach. **Do this before Friday, December 4**: a Friday `refreshClosingLines` trigger may exist, and the next `weeklyUpdate` is due Sunday, December 6, at about 09:03 UTC.

1. Open the sheet, then **Extensions → Apps Script → Triggers** (the clock icon).
2. Delete the `weeklyUpdate` trigger and, if present, `refreshClosingLines` and any other time-driven trigger. Deleting a trigger leaves the script code untouched.
3. Recommended: **Project Settings → Script Properties**, delete `CFBD_API_KEY`. This also stops manual or menu runs from spending the shared quota. Keep the property's name noted. The key itself is GitHub's `CFBD_API_KEY` secret, so it does not need to be saved anywhere else.
4. Leave the sheet, the script and every tab as they are. Do not run `archiveSeason()` or `Start new season`, because they clear working data.

**How to check:** once the triggers are gone, the sheet's Drive revision list stops gaining Sunday 09:03 UTC revisions, and GitHub's quota ledger matches CFBD's `/info` reading after Sunday, December 6.

## 4. GitHub runs on its own

- Every published page and data file is built from CFBD snapshots that GitHub acquired itself, plus GitHub's own archives.
- The Nov 28–29 game-day window was acquired, refreshed and deployed entirely by GitHub workflows, with the known publication gaps fixed in PR #89. During that window the sheet contributed nothing to production.

## 5. CFBD quota savings

These are on the free tier: 1,000 calls a month, shared by every consumer of the account.

| Measure | Value | Basis |
|---|---|---|
| Calls the sheet spent on Nov 29 | **2 or more**, which used up everything left | Measured: CFBD `/info` reading compared with GitHub's quota ledger. |
| Calls per `weeklyUpdate` | **5** (talent, full season games ×2, next week's games, rankings) | Counted from the archived Sept 9 script. The live script is newer and may make more, for example preseason-prior inputs. |
| Optional Friday `refreshClosingLines` | 1 or more per week, if its trigger exists | From the Season Checklist; call count not confirmed. |
| Estimated monthly saving | **about 22–30 calls** (2–3% of the monthly allowance) | 5 a week × 4.3 weeks, plus Friday lines if enabled. |
| Seasonal saving | **about 75–100 calls** | Roughly 15 regular-season and postseason weeks. |

Measured operational value: the sheet ran on its own schedule, so near the end of a month it could take GitHub's protected publication reserve without warning. On Nov 29 it did, and Sunday's AP and Coaches polls could not be published through CFBD until the reset on December 1 at 00:00 UTC. With the triggers removed, GitHub's ledger again accounts for every call.
