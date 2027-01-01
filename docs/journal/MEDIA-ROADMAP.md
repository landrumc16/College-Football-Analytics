# College Football media and creative roadmap

*Authoritative roadmap. Adopted from the owner's Master Development Directive, 2026-12-31.*

The College Football Analytics Institute is the knowledge foundation. One coordinated media division is built on
it, in stages, and each stage is paid for by the audience the previous stage proved. This page holds the long-term
plan, its status and the financial gates. Operating details live in the pages it links to.

## Divisions and status

| Division | What it is | Status (2026-12-31) |
|---|---|---|
| **College Football Journal** | Original journalism and historical storytelling in six editorial voices | **Built, not published.** 22 reviewed articles, all passing the gates; mobile-first preview site (`docs/journal/PREVIEW.md`). A first issue is proposed below and waits for owner approval. |
| **Journal Audio** | Narrated articles | **Prototype working.** Browser narration in the preview, at zero cost. The first synthesized voices were rejected for production. Mature male American auditions for all six writers await the owner's casting decision (`docs/journal/VOICE-CASTING.md`). |
| **College Football Storybook** | Factual audio stories written for listening | **Experimental sample only.** One 3–5 minute script with show notes; offline synthesis on the free runner. No regular production. |
| **College Football Audio Network** | A family of programs and personalized listening | **Future.** Roadmap only. |
| **Saturday Fireside** | Original historical fiction and audio drama | **Future.** Roadmap only; no resources diverted. |

## Written Journal: proposed first public issue (2026-12-30, for owner approval)

The written Journal is prepared independently of audio. All 22 articles pass every machine gate as of 2026-12-30
(`python -m cfb_journal`). The proposal separates them by what still stands between each article and publication.

**Ready on approval: seven season articles from the Library.** They cite only the Institute's own verified records
(memberships, season records, recaps), so they carry no publisher-rights question. Each passed two independent
fact-check passes after corrections.

| Article | Voice | Blind score (draft, of 20) | Notes |
|---|---|---|---|
| The Games Realignment Moved | Folklorist | 18 | Lead piece. Evergreen, and covers several schools |
| One Chance in Ten Thousand (Wake Forest) | Investigator | 18 | |
| The Long Way to December (Texas Tech) | Chronicler | 17 | The founding audience |
| How Utah Closed | Strategist | 16 | Refresh against final postseason data before release |
| Three Points of Evidence (Texas Tech) | Investigator | 14 | |
| Thirty-Three, Twice | Bard | 13 | Optional |
| The Preseason Was Very Sure | Old Sportswriter | 12 | Optional; weakest |

**Ready once the source-rights rule is decided: the 15 historical articles.** They cite outside publishers that the
rights register has not assessed (`research/journal/owner-review/B-unresolved-concerns.md`). The strongest are:
- *A Doorstop From California* (27 of 30 on the 2026-12-31 scale);
- *Written in a Hotel Room* and *What the Needle Recorded* (23 of 30 each);
- *The Brand Came Second* and *The Margin Nobody Needed* (17 of 20 each);
- *Then the Chariots* (16 of 20).

An issue should carry at most two legend-versus-record pieces.

**Recommended first issue:** the first five season articles, plus two historical pieces once the rule allows:
*A Doorstop From California* and *The Brand Came Second*. Each article links to the school pages
(`docs/SCHOOL-PAGES.md`), which gives the Journal permanent, school-specific entry points.

**Owner decisions still open (nothing is published until they are made):**
1. Publication approval for the issue, and for each article in it.
2. The AI-authorship disclosure wording printed on every article.
3. The source-rights rule. Either assess each publisher, or adopt the proposed rule: facts cited with a link need no
   per-publisher assessment when no expression is reproduced. The historical articles need this.
4. Register decisions for the proposed hosts (34 approve, 26 citation only, 1 hold, 3 decline) and the NCAA News terms.
5. Before release, a person, or an approved automated route, reads each historical article's key sources in full.
   Research read search extracts; the season articles are exempt.

**Technical path (built 2026-12-31):** the production build runs the preview builder in publication mode
(`docs/journal/PUBLICATION.md`). It publishes only owner-approved article versions, under the owner-approved disclosure.
Publishing an issue is now only the approval records in the catalog, in a reviewed pull request. No new service or
cost is involved.

## Stages and financial gates

| Stage | Capability | Entry condition |
|---|---|---|
| A | Reliable free analytics and Institute operations | In operation |
| B | Journal publication and audience growth | Owner publication approval; source-rights decisions (`research/journal/owner-review`) |
| C | Low-cost article narration | Browser narration costs nothing and ships with B. Pre-rendered audio files need hosting decided under the gates below. |
| D | Original factual podcast | Demonstrated Journal audience; commercial permission for voices and music; distribution accounts approved |
| E | Expanded audio network | Proven podcast demand and revenue |
| F | Original historical audio drama | Revenue and reserves that cover production |

**Before any capability with a recurring cost, all six gates must be met:**
1. Genuine audience demand is demonstrated.
2. The complete incremental operating cost is established.
3. Existing financial obligations are covered.
4. Revenue and reserves are sufficient.
5. Usage limits and a rollback procedure are in place.
6. The owner has explicitly authorized the expense.

Projected advertising revenue never justifies a current expense. Advertising readiness continues in parallel under
its existing compliance requirements.

## Shared research and production architecture

**One knowledge foundation.**
- Every factual product draws on the same verified research: the Library and the Journal's graded research records (`research/journal/research/`).
- Research is collected and verified once. An article, a narrated version and a Storybook episode reuse the same claims and sources.
- The Storybook sample's show notes cite the same research claims as the article it was adapted from.

**Separate publication records.** Editorial, factual and fictional work are each recorded separately:

| Record | Where | What enters the Library |
|---|---|---|
| Knowledge | Library (cabinet HI for history) | Only established claims, through the existing candidate and register process |
| Editorial | `research/journal/catalog.json` and article versions | Nothing; articles cite knowledge, they are not knowledge |
| Audio | `research/journal/audio/` scripts, show notes and receipts | Nothing |
| Fiction (Fireside) | A future `research/fireside/` record, kept separate from knowledge | **Never.** Fiction cannot be cited by any factual product, and fictional events never enter the Library. |

**Reuse.**
- Narration uses the pronunciation lexicon (`operations/journal/pronunciation.json`), shared by the browser and offline synthesis.
- The preview reuses the article renderer, gates and catalog.
- Measurement is designed to join the existing consented PostHog analytics.
- No new databases, departments, scheduled workflows or infrastructure.

## College Football Storybook (factual audio)

**Formats:** short stories of 3–5 minutes; features of 10–20; strategy and culture of 15–30; documentaries of 30–60.

**Each episode carries:**
- an original script written for the ear: short sentences, numbers spoken, disputes told as story;
- a transcript;
- footnoted show notes;
- source verification;
- an AI and synthetic-voice disclosure.

**First sample:** `research/journal/audio/storybook-001-the-brand-came-second.md`.

Regular production waits for four things: proven audio quality, commercial permissions, a known operating cost and demonstrated demand.

## College Football Audio Network (future)

**Possible programs:**
- *Football in Five* (a daily five-minute briefing);
- *College Football Storybook*;
- *Between the Lines* (strategy);
- *Saturday Roundtable* (the six voices discussing one question);
- *Football Archives* (documentary).

**Personalization** follows the Journal's favorite school, topics and writers.

**Distribution:**
- *Investigated:* the Journal's own site (an RSS feed on existing hosting), Spotify for Creators, Apple Podcasts, YouTube and Amazon Music.
- *Not activated:* no accounts, agreements or commitments. Each needs owner authorization.

## Saturday Fireside (future)

**Concept:** original historical fiction and audio drama in the tradition of classic radio storytelling, 30–60 minutes an episode. Fictional players, coaches, students and communities, in authentic settings researched by the Institute.

**Illustrative premises (not approved scripts):**
- a West Texas farmhand trying out in 1925;
- a Depression-era coach saving his program;
- a returning veteran in 1946;
- integration in the 1960s;
- a backup quarterback's last chance;
- an unconventional coordinator.

**Standards:**
- Every episode is labelled fiction.
- A *Behind the Story* segment separates the historical setting, its sources and the invented elements.
- No real person is depicted saying or doing anything undocumented.
- Music and sound must be original or properly licensed.
- Scripts, characters and assets are kept as Institute intellectual property.

**Not started.** Stage F, and it is not funded from Journal effort.

## Capacity objective: one article per FBS school per day

This is a capacity objective, not a quota. It is limited by research depth and checking, not by writing.

**Measured cost so far:** one researched historical Daily Feature takes about 6–10 searches, a graded research record and two independent review passes. In this pass, both review passes found material errors in first drafts.

**What would raise capacity without lowering quality:**
- Owner approval of the recommended source hosts (`research/journal/research/_host-evaluations.json`), so verified research can be filed once and reused.
- The owner-gated automated discovery route (DR-11), for primary documents.
- Priority by audience: the first twenty brands plus Texas Tech (`docs/journal/AUDIENCE-RESEARCH.md`).
- Reusing each record across formats: article, narration, Storybook episode.
