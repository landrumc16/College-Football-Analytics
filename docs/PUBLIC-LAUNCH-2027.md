# 2027 public launch — readiness plan

**Owner directive (2026-12-16):** College Football Analytics launches publicly, free, on **August 1, 2027**. The beta
stays live through the offseason. Readiness is reported in the existing consolidated weekly report; there is no
separate reporting system. This file is the single list of launch requirements, risks and owner decisions. Update it
when a status changes; do not add parallel trackers.

Guardrails are unchanged:
- no foundational reconstruction;
- reuse existing systems;
- no unsupported claims or unvalidated prediction methods to meet the date;
- financial restrictions, source permissions, security safeguards and owner merge approval all stay in force.

## Baseline (measured 2026-12-16, live site)

| Area | Today |
|---|---|
| FBS coverage | 138 programs in ratings, rankings, unit statistics (`v8-team-stats`), team intelligence and report cards |
| Rankings and predictions | Frozen incumbent engine; archived pregame forecasts; dual projections |
| Ranking explanations | Strength breakdown, takeaways and "Why this prediction?"; ranking-order explanations are partial |
| Matchup intelligence | Any two schools on Compare: outcome, decisive unit matchups, upset path, uncertainty, unknowns (PR #226) |
| Coaching and program knowledge | Five evidence classes per program. Coaching continuity is held without names; coaching statements and film observations: none held |
| Personnel and recruiting | Team-level aggregates only (talent, returning production). No person-level data |
| Research publication | Two autonomous desks, 6 cycles/day, independent review, gated publication (9 reviewed notes live) |
| Season support | **2026 only.** `report.py` and `pipeline.py` refuse other seasons; `dashboard.yml` asserts season 2026; `poll_sources.py` requests `seasonid=2026` |

## Launch requirements

### Essential (launch-blocking)

| # | Requirement | Status | Work |
|---|---|---|---|
| L1 | **2027 season rollover** | Not started | Season-parameterized report, pipeline, workflows and poll sources. 2027 FBS/conference universe (research Q-027). 2027 preseason prior feed using the **existing** `preseason_prior` formula and settings. **Needs owner decision D1** (frozen files) |
| L2 | Timely essential information | Works for 2026 | Verify 2027 schedule, score, poll and CFP-format sources in a July dry run. Re-confirm the CFBD terms and API tier cover public-launch traffic (attribution already shipped) |
| L3 | Evidence-supported rankings and predictions | Works | Disclose early-season uncertainty (research Q-025). Keep the documented accuracy current |
| L4 | Meaningful ranking explanations | Partial | Explain what separates neighbouring teams and when the order is effectively a tie (research Q-026) |
| L5 | Any-two-schools matchup intelligence | Initial release live | Fold in reviewed findings (efficiency first, big plays as the underdog route, unit interactions). Never invent personnel or scheme knowledge |
| L6 | Accessible research findings | Live | Keep the publication gate and desks healthy. Each note links to its record |
| L7 | Professional mobile and desktop | Live | Existing five-width, PWA, accessibility and table-standard tests. Public-scale copy review (beta wording, Texas Tech defaults already national) |
| L8 | Reliable autonomous operations | In acceptance to 2026-12-22 | Weekly report; escalate only real failures |
| L9 | Public-use basics | Partial | Analytics privacy notice exists. Add a plain disclaimer (not betting advice, model limits) where missing |
| L10 | School season recaps (owner requirement, 2026-12-24) | First release built: 2017–2026 | Every FBS school's season against its preseason expectation, in-season expectations, recent program standard and actual results, on the Teams page. Updated each refresh, archived once complete; method in `docs/SEASON-RECAPS.md`. Sequenced behind L1 and L8: it reuses their outputs and never delays them. July dry run includes a 2027 recap from real early results |
| L11 | Search-friendly school pages (commercial direction review, 2026-12-30) | First release built: Texas Tech + 20 brands | Crawlable `schools/<slug>.html` per program, generated at deploy from the deployed files and the pregame ledger only, listed in the sitemap. Method and maintenance in `docs/SCHOOL-PAGES.md`. Extend to every FBS program once search traffic is measured |

### Commercial direction review (2026-12-30)

An outside review (Grok) was checked against the live site rather than adopted wholesale. The results fold into the
requirements above; there is no separate roadmap.

| Recommendation | Evidence on the live site | Disposition |
|---|---|---|
| Reliability and freshness | The CFBD shared quota is exhausted (monitor alert, issue #207). Statistics behind the ratings date from Dec 15. 30 postseason finals from official calendars stay "provisional" until CFBD confirms them. Home discloses all of this ("Scores checked Dec 30 · Statistics Dec 15") | L2/L8. No change to validation or quotas. Finals stay provisional until confirmed; the stamp on every school page carries the same dates. The quota reset is the only fix |
| Discoverability | The sitemap listed 3 URLs; every view is a hash route, so no school was crawlable | L11 (built) |
| Analytical differentiation | Ranking components, opponent-adjusted units, record against expectation and direction were already published, but only inside the app | Shown on each school page from the same files (L4, L11). No methodology change |
| Public accountability | Ledger metrics were app-only. Retrospective replays are kept separate | Each school page scores every ledger forecast for that school, hits and misses alike, next to the national ledger figures. It names the ledger's start date and leaves replays out |
| Journal and audience | Journal, audio and cards are prepared but unreleased | Public Journal and audio release stay with the owner (`docs/journal/MEDIA-ROADMAP.md`). Shareable cards follow after the school pages show search demand |
| Program health | Grades, win-rate windows, coaching continuity, recruiting and roster context, and 2016–2025 records were already published | Combined on each school page; the app's Program views are unchanged |

### Enhancements (may continue after launch)

- Five-year institutional independence (permanent objective, `docs/INSTITUTIONAL-INDEPENDENCE.md`): tested backups and a
  continuity runbook before launch where they are cheap; the rest continues after launch.

- Named coaching staffs and documented coaching statements (after D2 and source approval).
- Player-level personnel, depth and availability (blocked on a permitted person-level source).
- Recruiting beyond team aggregates.
- Special-teams and field-position intelligence (needs regular-season-only data; owner decision D4).
- Film-based tactical observations (no authorized film access).
- Any challenger model promotion (only through DR-9 with preregistered validation).

## Milestones

| Window | Focus | Exit evidence |
|---|---|---|
| Jan–Feb | Team knowledge; 2027 universe (Q-027); prior diagnostics (Q-024); ranking explanations (Q-026) | Reviewed findings published; L1 design agreed |
| Mar–Apr | Ranking and prediction improvements | Preregistered validation by Mar 15; decision package by Apr 30. Engine unchanged unless the owner approves (DR-9) |
| May–Jun | L1 implementation; L3–L5 and L9 in the app | Released through normal PRs with full acceptance |
| July | Expanded beta; 2027 dry run on real schedules; operational validation | Go/no-go report with exact SHA |
| Aug 1 | Public launch | Owner approval |

## Material feasibility constraints

1. **Personnel.**
   - No permitted person-level source exists: DR-1 and DR-2 are pending, and F-05 is deferred.
   - At launch, personnel intelligence will be team-level aggregates (returning production, recruited talent, continuity), labelled as such.
   - This is the largest gap against the "personnel intelligence" objective.
2. **Coaching.**
   - Coach names are not shown (DR-1), and coaching statements wait on source approval.
   - Coaching intelligence today is continuity, tenure-group findings and statistical tendencies.
3. **Schemes.**
   - No film access, so schemes are described only through statistical tendencies under the existing claim rules.
   - No tactical assertions are made.
4. **Research capacity.**
   - About 40 investigations a week (allowance of 8 per 24 hours), reviewed by AI sessions only. No human football reviewer is named (DR-6).
   - Enough for aggregate team questions; not a substitute for missing sources.
5. **Prediction improvements.**
   - The engine is frozen.
   - The reserved 2025 holdout (weeks 6–14) can confirm a change once; it must be used for a preregistered test, not exploration.
6. **Release friction.**
   - The 4x-CPU scenario benchmark runs near its 3,000 ms budget on slower CI runners, even on main.
   - Not a launch blocker; any change to it needs owner approval.

## Owner decisions

| # | Decision | Needed by | Recommendation |
|---|---|---|---|
| D1 | Authorize 2027 season rollover in `report.py`, `pipeline.py`, workflows and poll sources, with the methodology unchanged (same prior formula and settings) | Feb 28 | Approve |
| D2 | DR-1, factual coach names from official sources (coaches first, adults only) | Mar 31 | Approve coaches |
| D3 | DR-2, send the drafted CFBD permission request from the owner's address | Optional (off the launch path, 2026-12-29) | Optional: CFBD's published terms already permit ad-supported use |
| D4 | Regenerate special-teams counts from the existing private snapshot, regular season only (desk A escalation, 2026-12-16; no CFBD call) | Mar 31 | Approve |
| D5 | Confirm this directive authorizes launch-necessary development beyond the V10 roadmap gate (merges still need approval) | Now | Confirm |
