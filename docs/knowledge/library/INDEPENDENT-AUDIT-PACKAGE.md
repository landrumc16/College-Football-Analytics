# Independent audit package

An external reviewer (ChatGPT Work, Grok, another AI system or a person) can use this package to examine a sample of library records **independently**.
It supplies the factual examination that the library's own checks cannot.

## Status

- **Package:** `data/knowledge/library/review-package.json`, prepared 2026-12-11 with seed 20261211.
- **Items:** 60. 16 were flagged by the initial audit; the other 44 were sampled at random from knowledge and research records.
- **Mix:** 23 history (HI), 17 schemes and concepts (SC), 15 research (RS), 4 sources and evidence (SE), 1 statistics (ST).
- **Screening before release:** no item cites an excluded or pending host, and no item carries person-level fields.
- **Reviews received: 0.** Factual examination therefore stands at 0 records, and no accuracy figure exists.

## What the reviewer is asked

For each record, judge it on its own evidence, without first consulting another reviewer:

| Question | Allowed answers |
|---|---|
| Is the content factually correct? | correct, incorrect, uncertain |
| Is it filed under the right classification? | correct, incorrect, uncertain |
| Are its relationships meaningful? | meaningful, questionable, uncertain |
| Are its conclusions qualified appropriately? | appropriate, overstated, uncertain |

- Every negative answer needs notes saying what is wrong and why.
- Sources must be `https` URLs on permitted hosts (see `../RESEARCH-CONTRIBUTOR-INTAKE.md`).
- `uncertain` is the right answer when the reviewer cannot verify. Unknown information stays unknown.

## Response format

```json
{
 "independently_written": true,
 "package_seed": 20261211,
 "reviewer": "<name of the AI system or person>",
 "verdicts": [
  {
   "classification": "correct | incorrect | uncertain",
   "factual": "correct | incorrect | uncertain",
   "notes": "<what is wrong and why>",
   "qualification": "appropriate | overstated | uncertain",
   "record_id": "<id>",
   "relationships": "meaningful | questionable | uncertain",
   "sources": [
    "https://..."
   ]
  }
 ]
}
```

## Checking a response

```
PYTHONPATH=src python -m cfa_knowledge.library validate-review \
  --package data/knowledge/library/review-package.json --response chatgpt.json grok.json
```

The command exits non-zero and lists every problem when a response:

- answers a different package;
- omits the independence statement or the reviewer;
- names records that are not in the package;
- uses an answer outside the allowed set;
- gives a negative verdict without notes; or
- cites a restricted host.

For valid responses it prints the agreement summary.

## How results are used

1. **Agreement is not proof.** Agreement is computed only over items that more than one reviewer decided (not `uncertain`), and the denominator is always printed. Two AI systems agreeing raises confidence but does not verify a record.
2. **Every `incorrect`, `questionable` or `overstated` verdict opens a finding** in the ledger at the *investigate* stage. A librarian then checks the cited source before any correction.
3. **A correction follows `CORRECTION-PROCEDURES.md`:** a new version with the reason, never an overwrite. A disputed account becomes a documented contradiction rather than a choice between accounts.
4. **Only after librarian confirmation** may a record count as factually examined. The examined count and its denominator then appear in the administration report.

## Sending the package

Send the reviewer:

- `review-package.json`;
- this page; and
- `../RESEARCH-CONTRIBUTOR-INTAKE.md` for the source rules.

No paid AI service is used. Reviews come from tools the owner already uses, and they are returned by pull request.

