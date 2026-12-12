# Permanent audit quality control

**Register:** `data/knowledge/library/audit-quality-control.json`. These safeguards are permanent.

Agreement between AI reviewers is evidence, not truth. Every verdict carries its own evidence.

## Five kinds of inspection

Each kind is reported separately, so one cannot stand in for another.

| Kind | Who | Can conclude | Cannot conclude |
|---|---|---|---|
| Structural inspection | `library_audit` (automated) | A record breaks a filing standard | That a statement is true |
| Factual verification | An external reviewer or a person, using permitted sources | A statement matches its cited source | That no better source exists |
| Evidence assessment | Librarian or reviewer | Whether the evidence class and status label fit | The underlying fact |
| Research reproduction | Anyone with the repository | A published number reproduces | That the method is right |
| Independent correction verification | A reviewer who did not make, direct or review the correction | The correction fixed the finding without introducing an error | Anything about records outside the sample |

## Sampling

**Risk-based**, drawn from:
- high-severity findings;
- records corrected in the last cycle;
- single-source or disputed records;
- dated policy and eligibility records;
- records routed to research;
- new kinds or new sources.

**Random:** a seeded draw across cabinets (the seed is recorded), at least one third of each package.

## Metrics

Each is measured per review:
- confirmed defects;
- defects missed by each inspection kind;
- false alerts;
- correction effectiveness (verified ÷ corrected, and reopened findings);
- recurring root-cause classes.

### Baseline from the 2026-12-11 reconciliation (60 records)

**Defects and uncertainty**

| Category | Records |
|---|---|
| Confirmed defects | 30 |
| Filing-standard defects | 12 |
| Missing evidence | 8 |
| Legitimate uncertainty | 4 |
| Suspected but not confirmed | 4 |
| No defect | 2 |

**Missed by the internal audit:** 25 records, under LAF-79c917aec5 and LAF-55f801e561. Separately, the reviewers found the review-packager defect LAF-e72f786c89, which affected 22 records.

**Reviewer results**

| Reviewer | Upheld | Partly upheld | Rejected (false alerts) | Missed |
|---|---|---|---|---|
| ChatGPT Work | 49 | 9 | 2 | — |
| Grok | 19 | — | — | 41 |

Four verdicts were classed as reviewer errors.

**Correction effectiveness:** 0 of 10 corrections are verified so far, pending the second independent review.

**Recurring root causes across the ten findings**

| Root cause | Findings |
|---|---|
| Written from summaries | 3 |
| Registration without validation | 2 |
| Filing-model ambiguity | 2 |
| Tooling defects | 2 |
| Scope not stated | 1 |

## Open safeguard

LAF-e72f786c89 has no regression test asserting that the review packager includes incoming supporting relationships.
