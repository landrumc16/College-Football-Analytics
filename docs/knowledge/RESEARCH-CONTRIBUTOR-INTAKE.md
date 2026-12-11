# Research contributor intake

**Operational transition, 2026-12-11.** This is how ChatGPT, ChatGPT Work, Grok, a person or any other authorized research contributor delivers independently written football knowledge to the Records Room.

There is **no second repository**. A contribution is a learning cycle with three additions. It uses the same expertise library, source list, validator (`learning_cycle.validate`) and filing path (`learning_cycle.file_cycles`).

- **Template:** `docs/knowledge/contribution-template.json`. It is a complete, valid example.
- **Validate:** `python -m cfa_knowledge.research_intake validate <file>`
- **Accept:** `python -m cfa_knowledge.research_intake accept <file>`. This merges the new sources and the filing into the expertise files, then stores the contribution in `data/knowledge/contributions/`. Accepted contributions arrive by pull request like any other change, so the owner reviews them before they reach main.
- **Filed by:** the importer, as a study run with its claims plus research-queue items. Each Stage 2 cycle re-validates every stored contribution.

## What a contribution contains

| Part | Field | Rule |
|---|---|---|
| Research question | `gap` | `id`, `question`, the library `entries` it concerns, and `why` it matters |
| Contributor | `contributor` | `name`, `kind` (`ai_assistant`, `person` or `organization`), `delivered_at`, `independently_written: true`, and a statement |
| How sources were read | `access` | `method: contributor_report`. The Records Room reads nothing on the contributor's behalf |
| Search | `discovery` | queries, number of results considered, `selected` source ids, and `set_aside` items with reasons |
| Source references | `new_sources` | `id`, `title`, an `https` `url`, `publisher`, and a `restriction` code (`OFFICIAL`, `RESEARCH`, `WIKI`, `NEWS`, `BLOG` or `BOOK`). Existing ids from `data/knowledge/expertise/sources.json` may be reused |
| Notes | `study` | one entry per selected source, with notes in the contributor's own words |
| Knowledge entries | `summary`, `filing` | an independent summary per library entry; `filing` names the sources and related entries to add |
| Evidence quality | `validation.claims[].evidence_quality` | `strong`, `moderate` or `limited` on every claim. A claim is `corroborated` only with two or more distinct sources; otherwise it is `single_source` |
| Contradictions and uncertainty | `validation.differences`, `validation.uncertainty` | differences are recorded and never resolved by picking one account. An empty list states that none were found |
| Relationships | `connections` | entries and indicators, plus optional `relationships` (`from`, `to`, `kind`) |
| Further research | `further_learning` | items with an `id` and a `question` |

## Source restrictions

Sources are references, not acquisitions. The host register is `data/knowledge/public/discovery-sources.json`.

- A source on an **excluded** host (ESPN, CBS Sports, Sports-Reference) cannot be cited.
- A source on a host whose **terms are pending verification** cannot be cited. Today these are Football Study Hall and X&O Labs. Both stay pending until their terms are verified.
- Hosts not in the register may be cited as references. The Records Room never fetches them because of a contribution.
- **No reproduction:** any quotation longer than 25 words in a summary or note rejects the contribution. Paywalled or members-only material may be described, never copied.
- No restricted person-level information, and no material obtained by bypassing an access restriction. Unknown information stays unknown: say so in `uncertainty`, and never fill a gap with an estimate presented as fact.

## Requesting a contribution

Send the contributor the template, the gap (question and entries) and this page. Ask for one JSON file that passes `validate`. If it fails, return the listed problems; the validator states each one in plain words.
