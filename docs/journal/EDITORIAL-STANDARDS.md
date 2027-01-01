# College Football Journal — editorial standards

These standards apply to every Journal article. Most of them are enforced by `python -m cfb_journal check`; the rest are applied by independent reviewers. An article is published only when it passes both. No article is published to meet a quota.

The other Journal documents are:
- `LITERARY-STUDY.md`: the techniques the Journal learned from, and what it will not do.
- `VOICES.md`: the six house voices, generated from `operations/journal/voices.json`.
- `AUDIENCE-RESEARCH.md`: which programs to cover first.

## 1. Originality

**Every article is original work built from records.** The newsroom never sees another publication's article, so it cannot summarize, paraphrase or rewrite one. A dossier holds only the Institute's records and fully described primary sources.

**Each article has its own angle, recorded in the catalog.** The catalog (`research/journal/catalog.json`) stores each article's subjects, angle and opening, and its research requests. These rules follow from it:
- A new article whose opening repeats a catalogued one fails the gates.
- Editors check the catalog before assigning a subject.
- A dossier that has already been compiled is reused rather than researched again.

**Length, structure and voice follow the subject.** In the first set, lengths run from about 260 to 430 words. Structures include:
- a refrain;
- an era-by-era chronicle;
- an investigation with labelled sections;
- a schematic profile;
- a comic accounting.

## 2. Research hierarchy

Sources are used in this order of authority:

1. **The Master Knowledge Library.** These are the Institute's validated records: CFBD game records, conference membership, coaching counts, and the Institute's own computed recaps and team statistics. Each carries a Library record identifier, or names the records it is derived from.
2. **Primary sources outside the Library.** These are university archives, official conference and NCAA records, and contemporary accounts.
3. **Academic research and credible historical publications.**

A claim the Library cannot support is not written. It becomes a research request (`research_requests` in the article header, copied to the catalog), to be answered through the Institute's existing acquisition and validation procedure. If the answer is validated, it enters the Library and can then be cited. The newsroom never adds facts to the Library itself.

The current Library holds the 2016–2026 seasons. Anything earlier, and all traditions, nicknames and mascot history, are outside it. The first set therefore files those questions as requests instead of telling them.

## 3. Kinds of claim

Every citation carries a `status`:

| Status | Meaning |
|---|---|
| `established` | The default; Library records are always established. |
| `disputed` | Sources disagree. |
| `interpretation` | A reading of the evidence. |
| `folklore` | Told and retold, not documented. |
| `unresolved` | Open question. |

Rules for status labels:
- A non-established label is allowed only on external sources.
- The label is printed in the footnote, so a reader always knows which kind of statement they are reading.
- Folklore is never presented as fact.

## 4. Citations

**Every factual statement carries a numbered, clickable footnote.** Each note gives:
- the claim it supports;
- the institution or author;
- the title;
- the original date;
- the direct URL;
- the page, section or record locator;
- the Library record identifier, or the records it was derived from.

**Recaps carry their provenance.** Footnotes for recaps also print the recap's provenance. For example, preseason expectations "calculated from the model's preseason ratings … not archived as a forecast before the season."

**Navigation is accessible:**
- Markers are links with `role="doc-noteref"`.
- Each note has a back-link (`role="doc-backlink"`) to every place it is cited.
- Targets are highlighted, and scroll offsets keep the reader's place.

**Gates check the numbers.** Every number in a paragraph must be a value of a source cited in that same paragraph. Proper names that contain digits ("Big 12") are excluded.

**External sources must be fully described.** One that lacks an institution, title, date, URL or locator fails.

**Corrections preserve history.** A new version is recorded whenever the article's text or citations change. Each version keeps its revision note and a snapshot of its citations. Earlier versions are never deleted, and published pages show the revision history.

**Citations are permanent (2026-12-31).** Each article version cites the exact record versions it was researched and
written from.
- When a build records a new version, its cited sources, and every source carrying a quotation, are frozen in
  `research/journal/citations/<slug>.json` under the version's content digest.
- From then on, the gates, the renderer and every collection read that version's sources from the snapshot. A Library
  record that later gains a version therefore changes nothing in an existing article, and Institute data refreshes
  never require historical articles to be regenerated.
- A correction is a new article version. It is researched against current data and frozen in turn. Snapshots are
  never rewritten.
- The snapshot is the accessible evidence for the version: identifiers with their `@version`, values and facts as
  consulted, and the public URL and locator.
- The 22 versions current on 2026-12-31 were frozen from the repository at the commit where each version entered the
  catalog. That restored the Texas Tech–Miami record they cite to `@2`. Earlier versions predate pinning; their
  history entries are unchanged.

## 5. What is never written

- **Quotations.** No invented quotations, interviews or eyewitness accounts. A quotation must be a verbatim quote field of a cited source, a title or a declared term; anything else fails.
- **First person.** No first-person experience; the gate rejects it.
- **Invented history.** No invented historical details or settings, and no feelings attributed to fans, players or coaches.
- **Overclaiming.** No causal claim the evidence cannot carry. Say what happened and what coincided with it, and leave causes to evidence that shows them.
- **Recalculated forecasts dressed as archived ones.** A recalculated expectation is never presented as a forecast made in advance. The `ARCHIVED_FORECAST` gate rejects timing language such as "before the season began" and "in August" when the cited figures were recalculated.
- **Unknowns filled in.** Unknown information stays unknown. Injuries, play calls and formations are not in the Library and are not described.
- **Banned phrases.** Generic phrasing in the house list (`operations/journal/voices.json` → `banned_phrases`) fails the gate.

## 6. Intellectual property and the commercial gateway

The rules on content:
- All prose is original.
- No protected passage is reproduced.
- No photograph is used without a documented legal basis. The prototype uses none.

Every cited source must also be eligible for commercial publication under `operations/source-rights.json`, the registry the commercial publication gateway uses:
- **Eligible:** the publisher's class must be `unrestricted_fact` or `commercially_authorized`.
- **Not eligible:** a publisher marked `research_only` or `unresolved`, or one that has not been assessed, fails the gate.
- **Library records:** CFBD records are commercially authorized, and the Institute's own computations are its own work.

The gate respects each source's access conditions. Technical accessibility is not permission.

## 7. Disclosure

Every published article carries the owner-approved disclosure (2027-01-01), recorded as the catalog's
`publication_policy` and printed by the renderer in publication mode:

> This article was produced by an AI editorial writer for the College Football Journal, drawing on documented
> research and verified sources. Supporting references are provided for independent review.

Preview builds show a draft "How this was written" line instead; it is never published.

A voice is a house style, not a person. Bylines never imply that a real writer wrote or endorsed an article.

## 8. Acceptance

An article is accepted only when it passes all four steps below.

1. **Machine gates** (`python -m cfb_journal check`, tested in `tests/journal/`). They check:
   - citation integrity;
   - numbers;
   - quotations;
   - first person;
   - banned phrases;
   - repeated openings;
   - the voice's sentence-length profile;
   - claim labels;
   - commercial eligibility;
   - recalculated-forecast language.
2. **An independent fact and citation check.** A reviewer that did not write the article checks every sentence against its sources and the underlying data, and repeats the check after revision.
3. **A blind editorial evaluation.** The reviewer reads anonymized articles and scores storytelling, originality, voice consistency and prose quality. It also identifies each article's voice from the profiles alone.
4. **Owner approval before any public publication.**

Reviews are recorded in `research/journal/reviews/` and linked from the catalog.

**Results of the first proof set (2026-12-29):**
- The blind reviewer identified 7 of 7 voices.
- The first fact-check failed two drafts on factual errors and required corrections in the other five.
- All seven articles passed after revision and the second fact-check.

## 9. Scale: one article per FBS school per day

The system is designed for this. The prototype has not attempted it.

**Built to scale**
- **Dossiers:** built automatically for any of the 138 programs from the Library (`dossier.build`).
- **Gates:** run in seconds per article.
- **Catalog:** prevents repetition across thousands of articles.
- **Renderer:** produces accessible pages with complete notes.

**Not yet solved**
- **Writing.** Every proof article was written in a development session that already exists, at no additional cost. The Institute has no zero-cost way to generate 138 articles a day. The paid AI adapter is disabled. A free model would need testing against these same gates and reviews, and owner approval.
- **Independent review at volume.** Every article needs a separate fact-check. At 138 a day that is the largest cost and the main source of risk.
- **Subjects.** The Library cannot sustain 138 distinct, evidence-backed angles every day, especially in the offseason. Until the history acquisition program extends the Library, daily volume would force repetition or thin articles. The rule therefore stands: **no article is published to meet a quota.**

**Path to scale**
- Increase output only after quality, reliability and costs have been demonstrated at each step.
- The step sizes are a few articles per week, then one per major brand per week, then daily for the programs with the largest audiences (`AUDIENCE-RESEARCH.md`).
- The owner decides any generation cost.

## 10. Running it

```
PYTHONPATH=src python -m cfb_journal check   # gates and measures for every article
PYTHONPATH=src python -m cfb_journal build   # also updates the catalog and renders research/journal/prototype/
```

Articles are Markdown files in `research/journal/articles/`. Each starts with a JSON header holding:
- slug, title, voice and dek;
- subjects, dossiers and series;
- date;
- citations, research_requests, reviews and revision_note.

The prototype pages are marked `noindex` and are not deployed.

## Historical articles (second pass, 2026-12-30)

Articles on subjects outside the Library follow `docs/journal/HISTORICAL-RESEARCH.md`.

**Before writing:** a graded research record comes first. Every claim must be established, disputed,
interpretation, folklore or unresolved, under the rules that `cfb_journal.research.validate` enforces.

**In the text:**
- Each footnote prints its claim's status and every source that bears on it.
- The prose does not narrate the newsroom's own process. Open questions go in the article header's research requests.
- No "So …" summing-up paragraphs.
- At most two legend-versus-record pieces in one issue.

**Review:** two independent fact-check passes are required.
- The first runs on the drafts.
- The second runs on the revisions. In both collections, revisions introduced new errors that only the second pass caught.

**Rights:** publishers not yet assessed for commercial use are recorded as `rights_pending`. They block
publication until the owner resolves them; they do not block drafting.
