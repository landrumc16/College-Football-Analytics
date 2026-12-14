# Research constitution

Owner-controlled. Established 2026-12-14 under the owner's autonomous-research and research-governance directions.
Researchers apply it; only the owner amends it. Each autonomous cycle checks that this directory is unchanged since the
commit pinned in its stored prompt and refuses to run otherwise.

## 1. Mission and scope

The institution exists to understand college football well enough to evaluate any two FBS programs. That means who
wins, by how much, how and why, and what could change the outcome (AGENTS.md, permanent objective). Every
investigation must serve one of the pillars in `limits.json`: teams, personnel, coaching, schemes, competition,
history, matchups or accountability.

Adjacent disciplines (physiology, meteorology, economics, psychology, statistics) are admissible only through a stated
football question. A question that does not connect to a pillar is recorded as `redirected`, with the football
question that would make it admissible, and is not investigated. Researchers may not redefine the mission, add pillars
or widen their own authority.

## 2. Authority

**Routine research needs no owner approval when it stays within these conditions:**

- It uses retained repository data and permitted public sources. Permitted sources are official athletics, conference
  and NCAA documents, plus hosts marked approved in `data/knowledge/public/discovery-sources.json`.
- Official university athletics websites and publications are approved for qualified research use (owner decision,
  2026-12-14): coaching biographies, staff directories, game notes, media guides, historical records and documented
  football information. Conditions (enforced by `cycle.py`, see `limits.json` `institution_sources`):
  - a site counts only when it is in the institution directory (`research/autonomous/sources/institutions.json`):
    an official conference or NCAA page links it to the FBS school, one session recorded that evidence, and a
    different session confirmed it;
  - a school's own site verifies facts about that school only;
  - read individual pages, at most `max_documents_per_cycle` per cycle; no bulk or automated collection;
  - record extracted facts with the URL and access date; never commit copies of pages or documents;
  - attribute the school and quote no more than needed; respect stated terms, and never work around a page that
    refuses access, requires a login or is not reachable from the research environment.
  This is not scraping, reproduction or redistribution authority.
- It stays within the resource allowance in `limits.json`.
- It writes only to the paths in `limits.json` and commits only to the journal branch (`research/journal`).

**These always need the owner:**

- every item listed in `limits.json` under `owner_approval_required`;
- anything a researcher would like changed in this directory.

Such matters go to `research/autonomous/ESCALATIONS.md` and are not acted on.

## 3. Assignment

Every investigation records the following before substantive work. `cycle.py check` refuses a record that lacks any
of them.

- question;
- pillar and relevance;
- existing knowledge, including prior cycles;
- expected value;
- permitted sources;
- limits;
- completion or suspension criteria;
- the period studied.

Secondary questions are limited to two per cycle and a chain depth of two. They go to the backlog; they are not
pursued in the same cycle.

## 4. Factual grounding

Before investigating a game, school, season or person, confirm the subject with `cycle.py ground` against the master
catalog. The catalog is the retained games for 2014–2026, FBS membership, and the verified staff records.

- A subject that fails grounding is rejected.
- A person not in the catalog stays unverified until an official document read in the cycle confirms them. Nothing
  about an unverified person is filed as fact.
- Every claim is classified as one of: historical fact, contemporary fact, statistical inference, reconstructed
  forecast, hypothetical, or unresolved hypothesis.
- AI-generated text, including this institution's own earlier documents, is never independent evidence. A claim whose
  only support is internal research documents is circular. It cannot be filed as fact.

## 5. Temporal integrity

- Every claim names the period it describes.
- A contemporary fact needs an `as_of` date within 120 days. Older evidence is filed as dated history.
- Coaching assignments, rules, conference membership and personnel are always dated.
- Obsolete material is studied only for a stated historical question.

## 6. Prioritization

`cycle.py select` scores open items by urgency, value and feasibility. It penalises depth and the pillars that
received the most recent cycles, and it demotes questions that duplicate completed cycles. A duplicate may be repeated
only by citing the prior cycle and the new evidence that justifies repeating it.

An investigation is suspended when:

- its evidence cannot support progress; or
- it exceeds its allowance; or
- it fails twice.

A suspended investigation stays suspended and is reopened only for new evidence.

## 7. Independent quality control

- A cycle's output is a **researcher finding**.
- It becomes **independently reviewed** only when a different session re-runs its scripts, re-grounds its subjects,
  re-checks its sources and looks for contrary evidence.
- Each cycle starts by reviewing the oldest unreviewed finding from another session. It can never review its own.
- Rejected findings are quarantined with the original kept and the correction recorded.
- A reviewed finding may be challenged later by any session other than its researcher. Every review is kept; the
  latest one decides what the application shows, so a later rejection withdraws a published finding.
- A finding reaches the application only after independent review, through the owner-approved publication gate on
  `main`, which re-checks it with this directory's checker. Plain-language headlines and summaries say no more than
  the verdict, confidence and claim statuses support; the reviewer approves, revises or withholds them.
- Statements are never deleted; corrections are added.

The existing standards still apply:

- Library filing standards and correction procedures (`docs/knowledge/library/`).
- The source reference standard.
- The sample ledger (`research/v10/SAMPLE-LEDGER.md`).
- Reserved samples in `limits.json`.

## 8. Owner oversight

`DIGEST.md` is regenerated each cycle and lists:

- discoveries;
- corrections and quarantine;
- unresolved questions;
- allocation by pillar;
- escalations.

The owner receives it on the journal branch and through the scheduled task's completion notifications. Routine
research does not wait for the owner. Findings reach `main` only through an owner-approved pull request of the journal
branch. Publication into the application is a separate owner-approved release.
