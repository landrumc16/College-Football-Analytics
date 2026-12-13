# Research assignments RA-01 to RA-12 (permanent institutional research agenda)

**Register:** `data/knowledge/library/research-assignments.json`. **Origin:** the 2026-12-11 audit reconciliation.

Each assignment names:
- the question;
- the records it affects;
- what evidence would answer it;
- when it closes.

## Rules

- **Uncertainty is kept.** Until an assignment closes, its records keep their present qualification, dispute or "reported" label. Nothing is upgraded in the meantime.
- **Null results count.** A documented search that finds no qualifying source is filed as a null result, with the queries, hosts and date. The assignment then closes as *unresolved – null result* and stays visible.
- **No self-certification.** The librarian who files an answer does not certify it.
- **Ordinary football knowledge** needs one practical public reference, not an academic citation.
- **Never acquired:** restricted person-level information.

## Contributor packages

Eight assignments are open to outside contributors: RA-01–RA-07 and RA-12.
- Each carries a ready `cfa-research-contribution/1` gap, the contribution rules and the restricted hosts.
- Contributors fill in `docs/knowledge/contribution-template.json`, following `docs/knowledge/RESEARCH-CONTRIBUTOR-INTAKE.md`.
- They check their file with `python -m cfa_knowledge.research_intake validate <file>`.

## Internal assignments

These four are done inside the project:

| ID | Task | Constraint |
|---|---|---|
| RA-08 | Reproduce the program context aggregates | Private inputs stay private; only aggregates and the method are published |
| RA-09 | Write the efficiency-statistic edge-case specification | — |
| RA-10 | Measure the havoc/sack overlap | — |
| RA-11 | Repair a source id/URL pairing | History is kept |

| ID | Type | Contributor |
|---|---|---|
| RA-01 | Iowa State 3-3-5 adoption (primary account) | yes |
| RA-02 | Lineage evidence: option → spread → RPO | yes |
| RA-03 | Zone-blitz origin accounts | yes |
| RA-04 | Coaches poll 1950 source repair | yes |
| RA-05 | Targeting milestones: NCAA links and redirects | yes |
| RA-06 | NLI end, eligibility model, redshirt waiver: NCAA primary sources | yes |
| RA-07 | 1906 first forward pass: original newspaper reports | yes |
| RA-08 | Program context aggregates reproduction | internal |
| RA-09 | Efficiency statistic edge cases | internal |
| RA-10 | Havoc/sack overlap | internal |
| RA-11 | Source n9-csu-airraid id/URL repair | internal |
| RA-12 | Recruiting-to-draft definitions and permitted linkage | yes |

## Contributor intake, 2026-12-13

Eight contributions (Grok: RA-01, 03, 04, 07; ChatGPT Work: RA-02, 05, 06, 12) were processed. The originals are kept
byte-identical with their hashes, and every decision is in
`data/knowledge/library/contributions/2026-12-13/intake-20261213.json`. Corrections are in `librarian-review.json`, and
each superseded correction is kept under `earlier`. References the librarian could not open are marked contributor-reported.

| ID | Outcome |
|---|---|
| RA-01 | Open. 2017 news reports filed with qualifications; an institutional account is still wanted |
| RA-02 | **Closed, answered.** Official sources plus bounded nulls: 2000 spread start and 2009 RPO date are not milestones; no universal lineage |
| RA-03 | **Closed, unresolved – null result.** No account of Walsh/Davis influence on the zone blitz; the question was misrouted from the Air Raid record |
| RA-04 | **Closed, answered.** 1950 United Press report replaces the mismatched AP poll reference |
| RA-05 | **Closed, answered.** NCAA archive articles and 2019/2020 rules memoranda (opened and checked) replace broken links; 2014 change added |
| RA-06 | **Closed, answered.** 2018 rule, 2025-26 waiver, 2024 NLI replacement and the June 2026 age-based model (Cabinet report opened and checked) |
| RA-07 | **Closed, unresolved – null result.** No original 1906 report found; the Saint Louis and Bates accounts are both kept |
| RA-12 | Open. Definitions filed; individual linkage waits on an owner decision about person-level processing |
| RA-13 | **New, open.** Air Raid: a primary account of what it borrowed from Walsh and the run-and-shoot |

Closing an assignment files an answer; it does not certify it. Independent verification is still pending.
