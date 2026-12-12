# Blind error testing of the Independent Library Auditor

**Permanent institutional responsibility (2026-12-11).** The built-in error suite (`library_fixtures`) was written by the same developers who wrote the auditor, so they knew every case in advance. Its 28/28 detection rate therefore shows only that the auditor catches what its authors expected. Blind testing measures the auditor against errors it was not written for.

## Who writes the cases

An independent contributor who has not seen the project's error suite: ChatGPT Work, Grok, or a person. Each delivery is one JSON file following `docs/knowledge/library/blind-error-case-template.json`. A case is data, not code:
- a record type, title and content;
- links to fixture anchors (`evidence`, `season_2024`, `season_2025`, `model`) or to other cases;
- `expect`:
  - `detect` for a planted error;
  - `clean` for a correct but unusual record (a near miss that must not raise an alert).

**What makes good cases:** realistic errors of the kinds a football library actually suffers.
- Wrong scheme definitions, wrong rule years, misattributed origins.
- Overstated program conclusions and outdated policies stated as current.
- Mislabelled verification, wrong cabinet or drawer, broken or mistyped relationships.
- Restricted material marked public.
- Correct statements that only look suspicious, as near misses.

## How a run stays blind

1. **Delivery:** the contributor delivers the file to the owner, not to the developers.
2. **Seal:** the owner records the commitment `python -m cfa_knowledge.library_blind seal cases.json`, a SHA-256 hash, before anyone runs it. Run and validate the file with `PYTHONPATH=src` from the repository root.
3. **Run:** `python -m cfa_knowledge.library_blind run cases.json --to scores.json`. It applies each case to its own fresh fixture library and runs the auditor. The scores carry the same hash, proving the scored file is the sealed file.
4. **Publish:** the case file is committed to `data/knowledge/library/blind-cases/` only after scoring.
5. **Missed cases:** a missed case becomes a library finding for the Chief Librarian. **A case is never edited to make the auditor pass.** Each new cycle uses new cases; earlier cases join the regression suite.

## What is measured

| Measure | Meaning |
|---|---|
| Detection rate | Planted errors the auditor raised a finding for, naming the planted record |
| Missed errors | Planted errors with no finding; each opens a finding |
| Critical detection | Planted errors the contributor marked critical, and how many were caught |
| False alerts | Near misses that raised a non-information finding |
| Correction effectiveness | For each detected case: whether the correction lifecycle closes it with independent verification. Measured with `library.advance`, as in the built-in remediation demonstration |

## Limits

- The fixture library is small. A case that needs a large catalog, such as a contradiction across many seasons, belongs in the external review package instead.
- Cases test the rules the auditor has, plus the filing kernel's own refusals. Factual errors outside the semantic rules are expected to be missed. That is exactly what the blinded factual review is for.
- Status on 2026-12-11: the runner, template and validation are in place, but no independent case file has been received. No blind detection rate exists yet.
