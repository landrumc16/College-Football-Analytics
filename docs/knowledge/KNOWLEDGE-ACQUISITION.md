# Knowledge acquisition process

Every new source, and every proposed knowledge entry, goes through ten stages before anything is filed as knowledge
(`src/cfa_knowledge/acquisition.py`). Each stage files its outcome through the existing `FilingService` into the cabinet
that already owns that record type. There is no second knowledge store. The importer runs it on every build
(`acquisition` step), so the outcome is rebuilt and checked like every other record.

| # | Stage | Record filed (cabinet) | Rule |
|---|---|---|---|
| 1 | Discovery | `research_queue` (RS) | A candidate enters the queue, recording where it came from |
| 2 | Credibility | `verification` (EV) | Origin, authorship, date, edition and independent corroboration are scored to tiers A–D. A grouped entry's score is capped at 3 (tier C at best) |
| 3 | Permission | `rights_record` (EV) | Decided only from checks actually performed. Open access is not copyright permission. A claim of "public domain" is not verified until the publication year is read on the item itself (US works up to 1930). Blocked access stays unverified |
| 4 | Examination | `publication` (RS) | Bibliographic completeness: title, creator, edition, date, locator; missing fields are listed |
| 5 | Extraction | `knowledge_claim` (RS) | Only with a precise passage (page, section or quotation), only under a permitting status, quotations of 50 words or fewer |
| 6 | Validation | `validation` (RS) | Graduated by claim type (below) |
| 7 | Duplicates | `match_candidate` (ID) | Token overlap against the 319-entry library and earlier claims; matching years count for a match, different years against it |
| 8 | Filing | the catalog | Every stage's record is versioned and linked |
| 9 | Relationships | links, `contradiction` | Supports, contradicts or related to library entries; an inaccurate claim gets a contradiction record |
| 10 | Re-evaluation | `followup` (RS) | A due date by status: blocked access 30 days, terms 180 days |

## Graduated validation

Established football knowledge follows the practical public-knowledge standard (`src/cfa_knowledge/public_knowledge.py`, `docs/knowledge/PUBLIC-KNOWLEDGE.md`): no academic citation, original publication, page number or individual expert approval is required. Disputed claims record every conflicting account. Player evaluations, team-specific tactical assertions and original statistical findings keep the stronger standards below.

| Claim type | Needs | Human expert |
|---|---|---|
| **Established public knowledge** (rules, history, eligibility, widely described schemes) | One reliable public website reference: title, link, date accessed, restrictions; knowledge written independently (owner direction, 2026-12-09) | No |
| Basic definition | First-party definition; no team or result claimed | No |
| Established concept | One authoritative published description (coaching literature, rulebook) | No |
| Historical fact | One primary source with a located passage, or two independent secondary ones | No |
| Statistical tendency, predictive finding | A registered study with method, interval and replication (an engine change also needs owner approval) | No |
| Tactical relationship | Coaching literature plus a statistical proxy | **Yes** for verified |
| Team-specific observation | Permitted charting or film with inter-rater agreement | **Yes** |
| Technique evaluation | A published rubric | **Yes** |
| Player evaluation | Permitted source and the owner's names decision | **Yes** |

Agreement between AI systems is not independent evidence. Sources in the `ai-generated` independence group never count
toward corroboration. This is tested.

## Results of this pass

**Source inventory** (`data/knowledge/source-inventory.json`, 28 items, each assessed individually):

| Permission status | Items | Meaning |
|---|---:|---|
| Permitted by terms | 1 | CollegeFootballData.com: terms read on an allowed host. Caching, retention and derived use are permitted; bulk raw redistribution is not; no name or likeness rights |
| Access blocked, unverified | 9 | Spalding 1899 and 1915, Camp ×2, Warner, Yost, Heisman, Green 1955, Wikidata. Each host is outside this environment's network policy, so no title, edition, year or rights could be confirmed. The claimed rights are recorded as claims only |
| Unidentified | 18 | Grouped collections or entries without an access location (including Nelson, *The Anatomy of a Game*, which is in copyright: citation only once located) |

Credibility tiers: A 3, B 12, C 5, D 8. No item other than CFBD allows extraction, so **no passage was extracted and no
citation was resolved this pass**. The 62 pending-citation entries remain pending.

**Proposed entries** (`data/knowledge/expertise-review.json`; the proposal was 23 entries, of which 4 were grouped placeholders,
not the 100 records it described):

| Outcome | Count | Detail |
|---|---:|---|
| Matches an existing library entry | 7 | Filed as match candidates; no duplicate created |
| New, consistent with the library | 6 | Added as `pending_citation` events: downs (1882), field goal 3 points (1909), seven on the line (1910), inbounds lines (1933), helmets (1939), passing from anywhere behind the line (1945) |
| Inaccurate, rejected | 3 | #2: by 1912 the rule was already three downs to gain ten yards (1906), so the 1912 change added a fourth down. #3: "later" is wrong, because the field goal fell to 3 points in 1909, before the 1912 touchdown change. #17: the T formation predates the single wing; the modern T was a revival. Each has a contradiction record |
| Unsupported, rejected | 3 | Huddle 1916, ball-size reduction 1926, facemasks 1951: dates given without a source, and they conflict with commonly cited dates |
| Grouped placeholders | 4 | 19-30, 31-45, 46-70, 71-100: no individual content to assess |

One entry (spread formation, a basic definition) validates as verified. Historical facts stay `insufficient` until a passage is located.

## Unblocking

- The library hosts checked (archive.org, openresearchlibrary.org, en.wikisource.org, iro.uiowa.edu, libguides.library.nd.edu, www.wikidata.org) are outside the network policy, and the request to allow www.gutenberg.org was declined. Either allow a named host list, or supply copies. The process then records the check, verifies the year and extracts passages. Sixth pass: each host's value and minimum permission is in `LIBRARY-HOSTS.md`, and every pending citation has a precise external research request in `CITATION-RESEARCH-REQUESTS.md`.
- Re-evaluation dates are filed: blocked items are due 30 days after this check.

## Continuous public discovery (seventh pass)

Public football knowledge under the practical standard grows in batches through one loop
(`src/cfa_knowledge/discovery.py`). The importer files the loop on every build.

| Step | Automated or manual | Where |
|---|---|---|
| Build the agenda: public-knowledge gaps, library concepts still waiting for public support, principle studies with no public statement, open Version 10 research-agenda items (read only) | Automated | `discovery.agenda`; `python -m cfa_knowledge.discovery agenda` |
| Read public pages and write each entry in our own words, with status, sources and contradictions | **Manual** | a batch file in `data/knowledge/public/batches/` |
| Validate the batch: https, a known restriction category, no blocked host, 20-700 characters, no long quotation, sources present, disputed entries keep every position, no player evaluations, no duplicate titles | Automated | `discovery.check_batch`; `python -m cfa_knowledge.discovery check <batch>` |
| Merge into the ledger, file claims, sources and concept links | Automated | `discovery.merge`, `public_knowledge.file` |
| Connect each entry to library concepts and FBS programs | Automated | `discovery.connect` |
| Test measurable claims against the record and file the evaluation beside the public statement (its status is never changed by our data) | Automated | `seventh_studies`, `public_knowledge` rule checks |
| File the run receipt and the next agenda items | Automated | `discovery.file_cycle` |

No paid model or service is used and nothing fetches pages automatically. Runs are logged in
`data/knowledge/public/discovery-runs.json`. Run `2026-12-09-r1` added 75 sources and 83 entries. Run `2026-12-09-r2`
was blocked: this environment's network policy refuses public reference and news hosts. It is filed as a blocked run
with zero pages read. To unblock it, add the hosts in the environment's network settings (Allowed domains), then
rerun the planned batches.

## Principles tested against the record (seventh pass)

| Public principle | Our 2014-2025 result | Verdict |
|---|---|---|
| Efficiency matters more than explosiveness | 8.3 points of margin per SD of success-rate differential against 2.6 for explosiveness (difference 95% 5.4 to 6.1, both halves) | Supported |
| Disruptive defenses (havoc) allow less per play | r -0.29 (95% -0.33 to -0.24); havoc repeats year to year (r 0.58) | Supported |
| A fast offense makes its defense look worse per game than per play | pace raises yards allowed per game more than per play (difference in r 0.22, 95% 0.19 to 0.25) | Supported |
| Finishing drives matters beyond efficiency | 4.4 points of margin per point per opportunity at equal success rate (95% 4.0 to 4.8) | Supported |
| Champions sign at least 50% blue-chip recruits | 5 of 7 champions met it; Michigan 2023 (37%) and Indiana 2025 (8.5%) did not. Teams at or above 50% finished top four 31% of the time against 1% below it | Not supported as a rule; a strong tendency |

Each result is filed as `evaluation/principle/<study>` and linked to its verdict, the public entry and the library concept.
