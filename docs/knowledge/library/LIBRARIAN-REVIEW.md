# Research Librarian review: outstanding knowledge status (2026-12-11)

Scope: the two knowledge findings left open by the initial library audit:
- **LAF-21eb7eafe0:** 40 records marked verified while their payload still said `pending_citation`;
- **LAF-3d3c2ec7f7:** 12 program-specific claims supported only by general references.

The register of every decision is `data/knowledge/library/librarian-review.json`. It is applied at every rebuild, and nothing is overwritten:
- a changed record is a new catalog version that records its previous status (`librarian_review.previous_status`);
- earlier versions stay in the catalog and in Git.

**This review was performed by an AI system acting as Research Librarian. It is librarian review, not independent factual verification.** Both findings therefore stand at the **correct** stage of the lifecycle. They close only after independent verification, through the blinded external review or a person.

## Evidence standard applied

- Ordinary, established football knowledge needs one citable practical public reference. No formal academic citation is required.
- Disputed history, program-specific tactical conclusions and original research need official or primary sources, or two independent citable references.
- References on excluded hosts (ESPN, CBS Sports, Sports-Reference) or terms-pending hosts (Football Study Hall, X&O Labs) do not count.

## The 40 verified records with a pending-citation label

**Root cause:** the importer correctly raised these records to verified under the owner-approved practical standard (2026-12-09), but left the filing-time label in the payload.

| Outcome | Records | What changed |
|---|---|---|
| Confirmed | 36 | Each has at least one citable reference. Relabelled `practical_reference`, with `evidence_status_at_filing` kept. The 7 eras note that their boundaries are project conventions anchored to cited events |
| Qualified, now provisional | 3 | **Signing periods** and the **2023 first-down clock rule** previously rested only on ESPN and CBS. They were re-sourced to official NCAA pages (NCAA.com, 2017; NCAA.org, 2023), which support the core rule; the dates and play-count details stay open. **Emergence of the pistol:** the contested origin has one reference |
| Qualified, still verified | 1 | **Eligibility clock:** the "five seasons in five years" change is recorded as a direction; whether it has been adopted is unknown as of 2026-12-11 |

## The 12 program-specific claims

| Outcome | Records | Basis |
|---|---|---|
| Confirmed | 8 | Established coaching and scheme history (Air Raid ×3, option lineage, spread passing lineage, zone read origin, quarters and TCU), each with two or more citable references or ordinary attribution. **Zone blitz** was a false positive: "Pittsburgh" meant the NFL Steelers |
| Qualified (partially supported) | 3 | Both **3-3-5** records: the claim that Iowa State's 2017 version became the Big 12 model rests on one citable reference plus CBS Sports. **The pistol:** contested origin |
| Downgraded (unsupported) | 1 | **Naming the wishbone:** a single-source anecdote on an excluded host |

Each confirmed or qualified determination stores a hash of the record's statement. If the statement changes, the program-specific check flags the record again.

## A wider problem found during the review (LAF-52eefc4533)

The quarantine of 31 excluded-host source records removed the sources but did not re-evaluate claims learned only from them. Nine further public-knowledge entries were established or partially supported on excluded hosts alone:
- NIL collectives;
- two House settlement revenue-cap entries and the 105-player roster cap;
- plays per game after 2023;
- early signing share;
- the blue-chip ratio definition;
- the kickoff fair-catch effect;
- the wishbone name.

A rebuild rule (`public_knowledge.apply_review`) now treats any such entry as unsupported, records its previous status, and places it in the research queue.

## Still outstanding

1. **Independent verification of both corrections:** the blinded package for ChatGPT Work and Grok, or a person.
2. **Citable references for the 9 downgraded entries and the open details** in the 4 qualified entries.
3. **Program-level evidence** for the Iowa State 3-3-5 clause.
4. **Not yet delivered:** independent factual examination of the wider library. Structural inspection covers every record, but it is **not** factual verification.
