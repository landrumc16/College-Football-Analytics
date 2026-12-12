# Research assignments RA-01 to RA-12 (permanent institutional research agenda)

**Register:** `data/knowledge/library/research-assignments.json`. **Origin:** the 2026-12-11 audit reconciliation.

All twelve assignments are **open**. Each one names:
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
