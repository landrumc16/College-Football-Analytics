# Version 10 final integration review

**Candidate, not a live release.** The [capability matrix](v10-traceability.json) lists each roadmap requirement and the highest evidence level it has reached. It does not treat an automated browser as a fan or an offline replay as a live update.

## What changed

- **The separate refresh correction (#123):** the new report was being compared with an old-rules replay. The test now uses the same rules and verified title games as the report, verifies the source record separately, and still requires every result from 10,000 draws to match exactly. The forecast engine did not change. Run and confirm a real refresh after its separate approval and merge.
- **Phones:** Home meets the existing two-screen target with three favorites and the briefing loaded. No destination, section, favorite, stat, or detailed link was removed. A 375 × 844 desktop-hosted Chromium run using the production report build went from 1,762 to 1,628 pixels (limit: 1,688).
- **Test data:** stage the production-generated Team Intelligence and Accountability files before *all* browser checks. The Home size test must see the favorite-team briefing or it fails rather than measuring an incomplete page.
- **Model and budget:** no new forecast formula, rating, data provider, subscription, or production workflow in this candidate. No private snapshots used. Account charges are not established by these code checks.

## Local acceptance evidence

- Full Python suite against a regenerated season report: 1,255 passed and one skipped. This does not replace hosted checks.
- Chromium Home and destination journeys passed at 375 / 390 / 430 / 768 / 1,536 px. Mobile Home heights with three favorites and the briefing loaded: 1,628 / 1,595 / 1,595 pixels. Browser emulation is not a physical phone.
- The briefing, Playoff Paths and Analyst journeys passed all five widths. The Analyst answered 47 of 47 golden questions exactly. Scoped axe, keyboard, focus, 44-pixel controls and 200% text checks passed. The sticky-table suite found no issues across portrait, landscape, tablet and desktop.
- Registered offline research studies reproduced identically. Python dependency consistency passed and the production web dependency audit reported zero known vulnerabilities. Hosted dependency, cross-browser and candidate checks are still required. The production smoke check still needs to be observed after the separately approved refresh repair.

## Verification still required

| Requirement | Evidence needed before calling it complete |
|---|---|
| Live data refresh | Green post-approval refresh; read the updated site back and verify data changed as expected. |
| Championship weekend, polls, selections and bowls | Use live publisher timestamps and first confirmed site observation; retain failed and untimed items. #74 remains open. Five minutes is a target, not a demonstrated result. |
| Official selections fast lane | Local replay proves bracket and paths can be rebuilt, not that site publication beats five minutes. Today the official field changes the season report and requires the full build. Do not switch deployment behavior during the protected window; any later shortcut must update the official field, archived projection, paths and related accountabilities together, fail closed, and preserve the newer-information guard. |
| Historical/personnel and research | Per-source coverage and unverified inputs remain visible in the capability matrix. Start the remaining approved work on or after December 7; verify the first actual autonomous run and quota use. |
| Human usability | Observe fans on their own phones finding a briefing, asking a matchup question, finding their playoff path, and comparing teams. Record completion, time and confusion. Automated/physical device and screen-reader checks must be reported separately. |
| Final closeout | Review the exact candidate commit and review checks; no merge or deployment without Andy’s explicit approval. |

## Recovery order

After approval, release the narrow refresh correction outside protected event windows; confirm the next refresh and its deployment, then compare live data and timestamps. If live results differ or a check fails, use the existing audit/recovery path and keep the last known verified information; do not disable a check to force a publish. The final Version 10 integration candidate is a separate review decision.
