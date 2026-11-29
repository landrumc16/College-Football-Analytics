# Legacy Google Sheets system: inactive historical backup

The original model was a Google Sheet, **CFB Ranks 09.09.2026** (Drive file `1kpCF_5_BNQx43IywvwpUra5-o6kcdMZBHwed1pDVJ54`), plus a container-bound Apps Script. It is retired as an inactive historical backup. Do not delete the sheet, its script or the Drive folders listed below.

## Files in this folder

| File | What it is | SHA-256 |
|---|---|---|
| `workbook-snapshot-2026-11-29.json.gz` | Every one of the 26 tabs, including the 7 hidden ones. Each non-empty cell has its cached value (`v`) and, where it has one, its formula (`f`). The file also lists the 10 named ranges. Taken after the last automated run (Nov 29, 2026, 09:03 UTC). | `258c1edc306ff7b9f91abc48b8081c31275ba3bf521157b5a4614bb0c72898e9` |
| `apps-script-cfb_auto_update-2026-09-09.gs` | The Sept 9, 2026 copy of the Apps Script, saved to Drive as `cfb_auto_update.gs`. The live bound script is newer: it adds the `CFB Season` menu, `refreshClosingLines`, `pullHistory` and `pullRosterHistory`. Its source stays in the sheet's Apps Script project. | `2c34e1c8bea30e0d3acd460c80fb4c509fbbedf1207a0655e1cedb88f3385628` |
| `research-code-bundle-2026-10-13.txt` | The Python tuning and research code behind the Model Settings values (`engine.py`, `tune.py`, `prior.py` and others, plus `tuned.json` and `priorfit.json`). | `ab1e0b50400f74380d5a9c2243d1132b66cc84bbd6b7070e52d80c532219718b` |

The snapshot was extracted from Drive's `.xlsx` export of the sheet, SHA-256 `3258ddbba7b99edec76715ef5568db836bb1cc47e320d1e1b91b2737a411cf11`, 1.8 MB. Charts and formatting are kept only in the original sheet.

### Reading the snapshot

```python
import gzip, json
snap = json.load(gzip.open('research/archive/legacy-spreadsheet/workbook-snapshot-2026-11-29.json.gz'))
ph = next(s for s in snap['sheets'] if s['title'] == 'PredictionHistory')['cells']
ph['E2']   # {'v': 0.48..., } Home win probability for the first archived prediction
```

## Content that existed only in the spreadsheet

These are all in the snapshot:

- **PredictionHistory:** 636 archived spreadsheet-model predictions for 2026 weeks 2–13 (week 9 is missing), with results, grades, closing lines and model-only probabilities. There are no generation timestamps, so these are observational archive records, not certified pregame forecasts (see `docs/V2-OBSERVED-PARITY-RESULTS.md`). Weeks 2–6 carry known contamination after results came in.
- **RatingHistory:** the spreadsheet model's rating for every team after each week, 2026 weeks 1–13 (week 8 is missing).
- **PreseasonPrior:** the 2026 prior inputs: 2025 end rating, talent z, returning-production z and new-coach flag. `cfb_analytics.model` reproduces the formula.
- **Model Settings and named ranges:** the tuned constants and the evidence behind them. The `workbook_2026_baseline` model in this repository already uses them.
- **Season Odds:** the last 10,000-season simulation, written by the script.
- **Accuracy:** at the final run, 248 of 379 graded predictions were correct (65.4%) from week 7 on.
- **History:** empty. `archiveSeason()` never ran.

## Kept only in Drive, deliberately not copied here

These hold raw CFBD data, including betting lines, which stay private under the repository's source rules. They stay in Drive:

- `CFB_History` folder (`1MrKZthnhHrkB1L6wUrmgypsKjbxNN3Ph`): `cfb_2015.csv` … `cfb_2025.csv`, the season game files used for tuning.
- `CFB_Research` folder (`1Mv31ugOzJ-qG46kTh_XL9E_FtiP8BncD`): research outputs. The code bundle is copied above.
- `cfb_auto_update.gs` documents (July and September 2026) and `cfb_auto_update.gs.docx`.
