# College Football Journal — historical research process

The Journal's first collection drew only on the Master Knowledge Library, which covers 2016 onwards. This process lets
the newsroom research subjects the Library does not hold, such as mascot origins, traditions, historic stadiums,
legendary coaches and players, forgotten programs, rivalries, historic games and the evolution of the sport. It
registers what it learns through the Institute's existing processes rather than through a new store.

## 1. The research record

Every investigation produces one file, `research/journal/research/<subject>.json`, before any prose is written.

| Field | What it holds |
|---|---|
| `question` | The question the investigation answers |
| `sources` | Every source consulted, each fully described. The fields are institution, title, original date, https URL, locator, `kind`, `restriction`, `publisher` and `access`. `kind` is official, archival, contemporary, scholarly, reference, news or tertiary. `restriction` uses the Records Room's codes. `access` records how the source was read, such as a direct read or a search extract. |
| `claims` | Each finding, in the newsroom's own words, with the sources that bear on it, its numbers (`values`) and a status |
| `open_questions` | What remains unknown. These become research requests in the article header, not sentences in the article. |
| `set_aside` | Sources found but not used, and why. Examples are excluded hosts, AI-generated encyclopedias and fan wikis. |

Claims take one of these statuses.

| Status | Rule enforced by `cfb_journal.research.validate` |
|---|---|
| established | Needs a basis. `corroborated` means two or more distinct publishers. `official_record` means an official or archival source recording its own institution's history. |
| disputed | Two or more variants, each tied to a cited source. The dispute is recorded, never resolved by choosing one. |
| interpretation | A reading of the facts, attributed to the source that makes it |
| folklore | A story a source reports as told, not as documented |
| unresolved | Reported by a single later account and not yet checked against a contemporary record |

The validator also rejects the following:
- excluded hosts (espn.com, cbssports.com, sports-reference.com, and the register's exclusions);
- quotations longer than 25 words, which is the Records Room limit;
- any number in a claim that is not among its values.

## 2. How sources are found and read

- **Official and archival sources first.** These are university archives, athletics histories, conference and NCAA
  publications, state encyclopedias and scholarly journals. Contemporary newspapers come in through public archives where they can be reached.
- **Reading.** Development sessions cannot reach most historical hosts directly. Sources are therefore located by web
  search and read in the search service's extracts. That is the source register's `manual_study` use: no automated
  fetching and no copying of text. Sources read directly are marked `direct read`. The 1999 NCAA News series came from the NCAA's own public archive.
- **Owner-controlled discovery stays dormant.** The dormant, owner-gated public discovery workflow (DR-11,
  `knowledge-public-discovery.yml`) is not bypassed. No new fetching workflow was built.
- **Three hosts are never used:** espn.com, cbssports.com and sports-reference.com. Sources whose publishers block automated access are not used either; one example is the Lubbock newspaper's site.

## 3. From research to article

An article names its research subjects in its header (`"research": ["bevo"]`). Each footnote then cites a claim as
`<subject>/<claim>`. The gates in `cfb_journal.gates` enforce the following:
- every number in a paragraph is one of the values of a claim cited in that paragraph;
- a citation's status cannot contradict its claim's status;
- excluded or rights-blocked sources fail the article;
- sources whose publisher is unassessed in `operations/source-rights.json`, or whose host is not yet in the source register, do not fail the article. They are recorded as `rights_pending`, because publication is not authorized and these await the owner's review.

Each footnote prints:
- the claim's status;
- every source that bears on it;
- any recorded variants;
- whether a host awaits register review;
- the research record identifier (`journal-research:<subject>#<claim>`).

## 4. Registration with the Institute

`python -c "from cfb_journal import research; research.register(today='YYYY-MM-DD')"` writes three files next to the research records.

| File | Feeds |
|---|---|
| `_knowledge-candidates.json` | Established claims in the research-contribution vocabulary: claims, sources, evidence quality, and corroborated versus single source. A candidate is `fileable` only when every host is approved in the source register; otherwise it is `held`. |
| `_citation-request-responses.json` | Findings that answer a `pending_citation` entry in `data/knowledge/football-concepts.json`. For example, the 1906 forward pass and the 1906 governing body are answered from the NCAA's 1999 history. Entries stay pending until the acquisition process checks a scan, as that process requires. |
| `_host-register-proposals.json` | Hosts used but not in `data/knowledge/public/discovery-sources.json`. They are proposed for the owner's DR-11 review with manual study and citation only. Nothing is approved here. |

The Library has no department for program-specific history. The research-intake departments cover offense, defense,
positions, special teams, coaching and recruiting. Filing historical knowledge into the Library therefore waits on
an owner or architecture decision about where it lives. Until then, the research records are the catalogue.

## 5. Capacity

One subject took about ten searches and one research record. The ten subjects in the second collection took
roughly a hundred searches, which is within free use. One original article per FBS school per day is not reachable
at this depth without automated reading of primary sources. That path is the owner-gated discovery workflow and
the register review above.


## Permanent historical classification (2026-12-31)

**Where history is filed.** The Library already has a history cabinet: **HI, Football History & Evolution**, with three drawers:
- `eras_and_timelines`
- `histories_and_lineages`
- `historical_sources_and_disputes`

The Journal's historical research files there. No new cabinet, department or store is created.

**Classification of each research record.** Every record carries a `library` block with:
- *topic*: one of mascots and live animals; names and nicknames; traditions and songs; stadiums and places; historic games and seasons; coaches and players; rivalries; forgotten programs; rules and strategic evolution; regional culture;
- *Library type*: `historical_event`, `program_history`, `contested_origin`, `innovation_claim` or `historical_gap`;
- *schools*;
- *period*.

Topic, schools and period are facets. A fact is filed once and found many ways.

**Individual evaluation.** `research.register()` evaluates every established claim on its own:

| Verdict | Meaning |
|---|---|
| `ready_on_host_approval` | Corroborated by two or more publishers other than an encyclopedia wiki, or resting on the institution's own official record. It can be filed once its hosts pass the owner's register review. |
| `needs_independent_source` | Its corroboration depends on a wiki or a single publisher. It remains a Journal citation until a second independent source is found. |
| `fileable_now` | Every host is already approved. |

Interpretations, folklore and disputes are never filed as facts. A dispute may later be filed as a `contested_origin` record describing the competing accounts.

**Results (2026-12-31).**
- 90 established claims from 15 research records.
- 45 are ready on host approval; 45 need an independent source.
- Classified into HI as 40 histories and lineages, 38 eras and timelines, and 12 sources and disputes.

**Host evaluations.** `python -m cfb_journal.host_review` writes `_host-evaluations.json`, a separate recommendation for each of the 64 proposed hosts:

| Recommendation | Hosts |
|---|---|
| Approve | 34 (institutions' own records, archives, state encyclopedias, scholarly sources) |
| Citation only | 26 (news organizations, student newspapers, popular magazines) |
| Hold | 1 (the NCAA News archive, pending its terms) |
| Decline | 3 (a commercial newspaper archive, a fan blog, an aggregator) |

Each host also records how many candidates it alone holds back. **These are recommendations; approval is the owner's DR-11 decision.**

**Resolved this pass.**
- The NCAA founding dates no longer rest on the NCAA News archive alone. They also cite ncaa.org's history page, an approved host.
- The Dogies proposal is corroborated by the 2005 Texas Tech media guide.
- The first-live-horse claim for the Masked Rider is downgraded to unresolved.
