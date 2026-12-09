# What blocks the 48 requirements that are not yet implemented (fourth pass; individual assessments in REQUIREMENT-ASSESSMENTS.md)

The 104-requirement matrix (`requirements-traceability.csv`) now stands at:

| Status | Count |
|---|---:|
| Implemented (nonproduction RC) | 56 |
| Partially implemented | 29 |
| Architecture only | 19 |

This page names, for each of the 48 that are not implemented, the dependency that blocks the next step and who can remove it. The same text is in the CSV column `Foundation Blocking Dependency`.

**The main finding:** engineering is no longer the bottleneck for any of the 48. Each one waits on at least one of three things:
- an owner decision;
- a reply from a third party;
- evidence or a person that this environment cannot supply.

## Dependencies, grouped by who can remove them

| # | Dependency | Who | Requirements it blocks | What is ready |
|---|---|---|---|---|
| 1 | **Decision on publishing person names** (players, coaches, recruits) | Owner | F-01 to F-12, E-02, E-03, H-03, H-07, part of D-07 and D-11 (**≈19**) | Privacy and likeness analysis (`PERMISSION-REGISTER.md`); record types PL, RE, CO and PR are registered |
| 2 | **CFBD written reply** on person-level and draft data | CFBD, once the owner sends the drafted request | Same as 1, plus F-10 and F-11 | Complete request with recipient, subject and seven questions (`CFBD-PERMISSION-REQUEST-DRAFT.md`), **not sent** |
| 3 | **A permitted charting or film source** | Owner, plus a source's terms | D-01 to D-04, D-09, D-10, E-04, G-04, G-05, H-02 (**10**) | 319-entry concept library; 18 interactions marked "commonly described, unresolved"; evidence rules that stop proxy statistics from becoming scheme labels |
| 4 | **Per-platform terms review for metadata-only film links** | Owner, after reading terms on a network that reaches the platforms | G-01 to G-03 (G-06 and G-07 also need 3 and compute) | ME cabinet registered, metadata-only evidence objects, plan in `SOURCE-ALTERNATIVES.md` |
| 5 | **A human expert reviewer** | Owner names one | D-05 to D-08, D-11, H-04 (moving 226 definitions and 62 pending citations to verified) | Each entry carries its evidence status, the evidence it requires, and its gap |
| 6 | **Citation sources** (ncaa.org records and rules history) | A network that allows those hosts | D-08 and the 62 pending-citation entries | Entries name the kind of source that would cite them |
| 7 | **Go-ahead for the bounded CFBD 2014–2015 backfill** | Owner (no new source and no cost) | E-01 (full history), parts of E-05 and H-01 | Terms already followed; the importers accept those seasons |
| 8 | **A decision on AI assistance** | Owner (no paid AI) | H-10, and the "bounded compute queue" half of H-01 to H-09 | Eight reproducible investigations already run without AI; a queue is buildable but has no approved use |

## Partially implemented (29): what is done and what is missing

| Family | Requirements | Done in this branch | Missing, and why |
|---|---|---|---|
| Tactical ontology and studies | D-01 to D-11 | Library of 319 entries in twelve domains, with lineage, variants, contested origins and countermeasures | Team-specific observations (3), reviewer (5), citations (6) |
| Program timelines and change detection | E-01 to E-06 | Registry, seasons 2016–2026, reconciled records, team-level coaching and roster measures; change-versus-noise studies (turnover persistence, clock rule) | Personnel timelines (1, 2), scheme change (3), 2014–2015 (7) |
| Research departments | H-01 to H-12 | Eight investigations, including one preserved null result, with controls, intervals, alternative explanations and replication. H-08, H-09, H-11 and H-12 are substantially met | Person-level departments (1, 2, 3), AI (8), reviewer (5) |

## Architecture only (19)

| Family | Requirements | Why nothing more is built |
|---|---|---|
| People | F-01 to F-12 | Building person records without a permitted source and a name decision would mean acquiring restricted data, which is not authorized |
| Film | G-01 to G-07 | No platform's terms have been verified for even metadata links. G-06 and G-07 (automated tracking and evaluation) also need film rights and compute that the zero-cost rule excludes |

## The quickest path to more implemented requirements

Ordered by how much each step unlocks for each decision:

1. **Decide on names, and send the CFBD request.** These are two owner actions that unblock about 19 requirements.
2. **Approve the 2014–2015 backfill.** One run within the free quota, which completes history for E-01.
3. **Name a reviewer.** This moves the library from general definitions to verified ones (D-05 to D-08).
4. **Approve stage 2 parallel filing.** It starts the production timing chain. Representative evidence still needs the 2027 season.
