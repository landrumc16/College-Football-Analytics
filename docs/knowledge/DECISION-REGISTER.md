# Decision register (sixth pass)

One place for every owner decision that blocks a requirement. Each row names the decision, the options, what it unblocks,
what it does not unblock, and what has already been done without it. Nothing here is decided by this document; an
owner's approval of a decision is never a substitute for a source's own permission.

Status as of 2026-12-10, foundational closure: the owner decided F-05, F-08, F-10, G-01 (DR-1, DR-5 in part), DR-11, DR-12 and DR-13; see "Owner decisions at foundational closure" below. Requirement IDs refer to `REQUIREMENT-ASSESSMENTS.md`.

## Owner decisions at foundational closure (2026-12-10)

| Item | Decision | Effect |
|---|---|---|
| F-05 playing time | Restricted person-level acquisition deferred; player and coaching intelligence stay permanent objectives | Blocked on a permitted person-level source, not on the owner |
| F-08 departure reasons | Unsupported data declined; unknown stays unknown | Policy settled; filing waits on the F-05 deferral |
| F-10 draft outcomes | Permitted aggregate counts approved | Waits on a reachable permitted source (CFBD reply or an approved retrieval path) |
| G-01 public information | Legitimate public research, independently written knowledge and practical references approved; reproduction and redistribution prohibited | Per-publisher terms verification next |
| DR-11 research hosts | Seven hosts approved together, subject to source-use verification; one bounded demonstration authorized; no recurring discovery, no production publication | Host records with permitted use in `data/knowledge/public/discovery-sources.json`; demonstration in `data/knowledge/public/learning-cycles/` |
| DR-12 challenger | Confirmatory research only; no promotion | Registered as research; engines unchanged |
| DR-13 Stage 2 | Deferred pending final readiness approval | Activation plan in `STAGE-2-OPERATIONAL-PLAN.md` |

## Summary

| # | Decision | Unblocks (fully or partly) | Recommended option | Cost |
|---|---|---|---|---|
| DR-1 | Factual names of coaches and players | D-06, D-07, E-02 (person), E-03, F-01, F-05, F-06, F-07 (person), F-08, F-09, F-10, F-12, H-03, H-07 | Coaches first, adults only, after the CFBD reply | None |
| DR-2 | Send the CFBD permission request, and from whom | D-07, F-01, F-05, F-07, F-09, F-10 (all need the reply) | Send as drafted, from your own address | None |
| DR-3 | Special-teams play types from the already-permitted play source | D-03 | Approve | None (no new calls if the private play snapshot covers 2016-2025) |
| DR-4 | Stage 1 dormant merge of the foundation branch | E-01 (public display), H-11, every "nonproduction RC" row | Approve at the tested SHA in the RC report | None |
| DR-5 | Metadata-only links to official publisher channels | G-01, G-02 | Defer until per-platform terms can be read from a network that reaches them | None |
| DR-6 | Name a human football reviewer | D-05, H-03, H-11, F-08, D-01/D-02 definitions | Name one when available; no work waits on it except reviews | Unknown (a person's time) |
| DR-7 | Library and archive access for the 62 pending citations | D-08, H-04 | Run the research requests externally (no host change), then supply copies of what they find | None |
| DR-8 | Study steward (H-08 `responsible`) | H-08 (structure done) | Name yourself or a delegate | None |
| DR-9 | Prediction-methodology changes | E-06 | No change (keep the frozen engine) | — |
| DR-10 | Paid AI | H-10 | Decline (current policy) | Would be a recurring expense |
| DR-12 | Register a confirmatory challenger replication (tenth pass) | E-06 | Approve (research only; no promotion) | None |
| DR-13 | Stage 2 parallel operation (tenth pass) | Transition stage 2 | Defer until DR-4 is in production and verified | None (runner minutes on a public repository) |
| DR-11 | Public page reading for expertise sources (ninth pass) | D-08 (partly), P2 access, page-read confidence | Route A: add ten named hosts to the session allowlist (owner setting); Route B (V10 Fetcher workflow) only if wanted | None |

**Already decided this pass:** the bounded team-level acquisition (2014-2015 backfill, team returning production, team special
teams, transfer-portal counts), approved by you on 2026-12-09 ("Approve all four now"), ran as workflow run 48212823350:
54 of 54 calls succeeded, raw responses kept in the private snapshot store, aggregates only, no person-level records. That
approval closed the acquisition part of E-01, the team-level part of E-02, and the team-level counts part of F-07.

## DR-1 Factual names of coaches and players

- **Question.** May the application show the factual names of head coaches, coordinators and players where the law and the
  source's terms allow it?
- **Why it blocks.** CFBD's terms (section 8) grant no rights to "player names or likenesses". The project files no
  names until (a) you decide to show them and (b) the source permits it. Your decision alone is not enough.
- **Options.**
  1. *Coaches only* (public employees in public roles), after CFBD's reply. This unblocks D-07, E-03 and the coaching
     part of H-03. It is the lowest-risk step.
  2. *Coaches and adult players*, after the reply. This unblocks most of the F family (F-05, F-06, F-09, F-10).
     Prospects under 18 stay excluded (F-01), whatever the reply says.
  3. *Defer.* Everything stays team-level, as today.
- **Recommendation.** Option 1 now, conditional on CFBD's answer to question 1 of the request. Revisit option 2 after
  the reply.
- **Not unblocked by any option.** Likeness (photos, video). Players' attributed reasons for transferring (F-08) also
  need a reviewer and citation-only sources, because they are privacy-sensitive.
- **Done without it.** Coaching continuity, roster retention, returning production and portal counts, all team-level.
  The D-11 coaching-change study is team-level and makes no claim about any individual coach.

## DR-2 Send the CFBD permission request

- **The request.** `CFBD-PERMISSION-REQUEST-DRAFT.md` is complete. It contains the recipient (from CFBD's terms,
  section 14), seven questions and the notes. **It has not been sent.**
- **Decisions needed.**
  1. Approve the wording, or edit it.
  2. Choose the sender. The project does not put your contact details in files.
  3. Choose the channel: email (recommended) or the public Discord.
- **What the reply unblocks.** Names (with DR-1), individual records, upstream recruiting ratings, draft data, and the
  display-granularity question that the partitioned index depends on.
- **What it does not do.** Approving the request is not permission. Only CFBD's written answer counts.

## DR-3 Special-teams play types (D-03)

- **Question.** May the existing play pipeline aggregate special-teams play types (kickoffs, punts, field goals, returns)
  from the private play snapshot it already holds under CFBD's terms?
- **Done this pass.** Team-season return totals and starting field position for 2014-2025 come from the approved
  acquisition. The special-teams study is filed as a finding: about +0.41 rating points per yard of net starting field
  position beyond efficiency.
- **Still missing.** Kicking accuracy, punt distance and per-play outcomes.
- **Cost.** No new calls are expected. This must be confirmed against the snapshot's coverage before any run.

## DR-4 Stage 1 dormant merge

- **Question.** Should the foundation branch merge into `main` with every catalog path dormant, so production behaviour
  does not change?
- **Evidence.** See the RC report: CI results, parity, fail-closed checks and the rollback plan at the tested SHA.
- **Separate later decisions.**
  - Stage 2 parallel filing.
  - Showing 2014-2015 and the program files publicly (production activation).
  - The production restore drill.

## DR-5 Metadata-only links to official channels (G-01, G-02)

- **Question.** May the application store and show links (title, date, publisher, URL; no media copies) to official
  school and conference channels?
- **Blocked independently.** Each platform's terms must be read from a network that reaches them, which this
  environment does not. Recommendation: defer.

## DR-6 A named human football reviewer

- **What waits on it.** Sign-off on the 82 tactical definitions and the rubric (D-05), contested historical origins, and
  privacy-sensitive material (F-08).
- **Not waiting.** No engineering work waits on the reviewer. All statistical studies run without one and are labelled
  accordingly.

## DR-7 Library and archive access (D-08, H-04)

- **Background.** You declined allowing www.gutenberg.org. That request is not repeated here.
- **Options.**
  1. Allow a named list of hosts (see `LIBRARY-HOSTS.md`).
  2. Supply copies of specific works.
  3. Run `CITATION-RESEARCH-REQUESTS.md` with an external researcher (ChatGPT or Grok, run by you), then supply the scans
     or records it finds.
- **Recommendation.** Option 3. It needs no change to this environment. Returned answers are evidence to verify, never
  facts on arrival.

## DR-8 Study steward

- **Done this pass.** Every study run record carries `registry.responsible` = "Project owner (study steward role; no
  individual assigned)", plus `depends_on`, registration type and status.
- **Decision needed.** Name the steward. Nothing else blocks H-08.

## DR-9 Prediction methodology

- **Status.** Not requested and not changed.
- **Research findings.** Returning production, special teams, coaching change and persistence are possible inputs for a
  future registered challenger study only. Any change to the protected engine needs your explicit approval.

## DR-10 Paid AI

- **Status.** Declined under the current policy; H-10 stays experimental.
- **Effect.** The learning workflow (P8) runs without any AI service.

## DR-11 Public page reading (ninth pass; development approved in the tenth pass)

- **Decided (tenth pass).** The owner approved bounded nonproduction development of the public discovery capability.
- **Built, dormant.** `public_discovery.py` and `.github/workflows/knowledge-public-discovery.yml` reuse V10's
  `poll_sources.Fetcher`. Three gates are closed today: the repository variable, an approved request record, and per-host
  approval after a terms review. Proposed hosts, access requirements and safeguards: `PUBLIC-DISCOVERY-WORKFLOW.md`.
- **Decided at closure (2026-12-10).** The seven hosts are approved together, subject to source-use verification. Each
  host now records what its terms permit (`use`: automated_fetch, manual_study, citation, reproduction):
  - en.wikipedia.org: automated retrieval, study and citation (CC BY-SA, identified and rate-limited access).
  - www.ncaa.org, www.usafootball.com, blogs.usafootball.com, www.afca.com: manual study and citation only; their terms
    prohibit or do not grant automated access, so the workflow refuses them.
  - www.footballstudyhall.com (Vox Media terms) and www.xandolabs.com (membership site, no terms page found): verification
    pending, no use permitted.
  Terms were summarized from public search results because no host is reachable from the development environment.
- **Demonstration.** One bounded learning cycle (`learning-cycles/2026-12-10-two-high-coverage.json`) corroborated and
  extended the Quarters and Tampa 2 entries from approved hosts. Full pages could not be read; sources were studied as search
  extracts and that is filed with the cycle. The workflow was not run and the repository variable was not set.
- **Route A** (session allowlist) is unchanged and independent. The workflow does not bypass the session's restrictions.

## DR-12 Challenger candidates from the tenth pass (E-06)

- **Finding.** In a walk-forward experiment with identical information cutoffs, adding recruiting talent and returning
  production to a prior-rating preseason baseline lowered early-season margin error by about 0.37 points per game. The
  95% interval excludes zero, and the challenger beat the baseline in 4 of 5 test seasons. The first replication half,
  which holds one season, does not repeat it.
- **Options.**
  1. Register a confirmatory replication on the 2026 season, research only.
  2. Do nothing.
- **Recommendation.** Option 1. It changes no production engine, and promotion stays a separate decision under DR-9.
- **Decided at closure.** Option 1 approved: confirmatory research only, no promotion.

## DR-13 Stage 2 parallel operation

- **Package.** `STAGE-2-READINESS.md` and `src/cfa_knowledge/stage2.py`. All ten capabilities are backed by tested code.
- **Decision.** Approve adding the non-blocking Stage 2 step to the production refresh at a tested SHA, or defer.
- **Recommendation.** Defer until the dormant merge (DR-4) is in production and verified. Then run Stage 2 through the
  bowl season to measure filing reliability.
- **Decided at closure.** Deferred pending final readiness approval. The actionable plan is `STAGE-2-OPERATIONAL-PLAN.md`.
