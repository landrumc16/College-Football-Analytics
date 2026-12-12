# Independent library review: instructions for the reviewer

You are asked to review 60 records from a college football knowledge library. Work independently. Your answers are compared with other reviewers only after every review is in.

## What you received

One JSON file, either `library-review-chatgpt-work.json` or `library-review-grok.json`. Each file holds the same 60 records, in an order randomized for each reviewer.

| Part of the file | What it holds |
|---|---|
| `instructions` | The rules below, in short form |
| `dimensions` | The six judgments you make for each record, and the allowed answers |
| `filing_standards` | For each record type: where it should be filed, which fields and relationships it needs, and what sources it must have |
| `host_rules` | Which websites may be cited, which may only be named, and which may not be used |
| `items` | The 60 records |
| `response_template` | The exact shape of your answer |

Each item contains:
- the record's identifier, title and type;
- its classification (`cabinet/drawer`) and information class;
- its current verification status;
- `record`: the full content of the record;
- `relationships`: every link to another record, with that record's title and classification;
- `cited_sources`: every public reference behind it, with the link and the host's status.

**Withheld on purpose:** whether this project's own auditor flagged a record. Do not look for it. The repository is public, but please do not open `data/knowledge/library/findings.json`, `quarantine.json`, `administration-report.json`, `librarian-review.json`, `review-package.json` or the `docs/knowledge/library/` reports until your review is delivered.

## What to judge for every record

| Dimension | Question | Answers |
|---|---|---|
| `factual` | Is what the record says true? | correct, incorrect, partly_correct, uncertain |
| `classification` | Under the filing standard included in the file, are the cabinet, drawer and type right? | correct, incorrect, uncertain |
| `evidence_quality` | Do the cited sources actually support the statement, at the strength the evidence standard requires? | adequate, weak, inadequate, uncertain |
| `relationships` | Are the listed links meaningful and correctly typed? | meaningful, questionable, uncertain |
| `uncertainty_stated` | Does the record say what is not known? | appropriate, understated, overstated, uncertain |
| `qualification` | Are conclusions worded no more strongly than the evidence allows? | appropriate, overstated, understated, uncertain |

Any answer other than correct, adequate, meaningful or appropriate needs `notes`. Notes say what is wrong and propose one action: `correct`, `qualify`, `reclassify` or `quarantine`. For `correct` or `qualify`, put replacement wording in `proposed_text`, in your own words.

## Evidence standard

- **Ordinary, established football knowledge** (rule dates, well-known history, standard scheme definitions) needs one reliable public reference. A formal academic or record-book citation is not required.
- **Stronger evidence** is required for:
  - disputed historical claims, such as who invented something;
  - program-specific tactical conclusions, such as "School X's scheme became the conference model";
  - original research findings.

  Stronger evidence means official or primary sources, or two independent references from different publishers.
- If you cannot verify a statement, answer `uncertain` and say what evidence would settle it. Do not guess. Unknown information must stay unknown.

## Source rules

- Cite `https` links only.
- **Do not cite:** ESPN, CBS Sports or Sports-Reference.
- **Name only:** Football Study Hall and X&O Labs may be named, but not studied or cited as support. Their terms are still being verified.
- Some records cite an excluded host. Judge whether the record is adequately supported **without** that source.
- Do not use paid or members-only material. Never quote more than 25 words from any source.
- Do not supply personal information about individuals beyond what a public football record already states, such as a coach's name and role.

## How to answer

Return one JSON file that follows `response_template` exactly. It needs:
- your system name in `reviewer`;
- the `package_id` and `package_seed` from your file;
- `independently_written: true`;
- a completion timestamp;
- a short `method_statement`: what you checked and how, including whether you browsed the web;
- one verdict for each of the 60 records.

If you could not review a record, include it anyway with every dimension `uncertain` and a note saying why.

## What happens to your answers

1. Your file is checked for format, cited hosts and completeness. Problems are returned to you in plain words.
2. Your verdicts are compared with the other reviewer's and with the project's own audit. Agreement is recorded as **agreement, not proof**: two AI systems agreeing does not make a statement true.
3. **Negative findings:** every negative or disputed verdict goes to the project's Research Librarian. It enters the permanent correction lifecycle: detect, investigate, classify, correct, independently verify, close, learn.
4. **Nothing you write changes a record directly.** A correction becomes a new version, and the earlier version is kept.
5. **Disagreements:** where two reviewers disagree, or a reviewer disagrees with the record, the librarian decides on the evidence. The decision is recorded with both positions.
