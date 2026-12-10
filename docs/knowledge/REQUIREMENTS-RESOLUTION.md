# Remaining requirements: exact work, decisions and permissions

Tenth pass, 2026-12-10. Source of truth: `data/knowledge/requirements-ledger.json`. Counts: 66 implemented, 27 partial, 7 blocked, 4 not started (of 104). This pass moved G-03 from blocked to partial (coaching-statement intake built) and added engineering to D-01, D-04, D-06, E-03, E-06, F-12, H-02, H-05 and H-09.

## The four owner-blocked requirements

| ID | Requirement | Decision needed | Recommendation | Why |
|---|---|---|---|---|
| F-05 | Playing time and utilization | Whether to acquire person-level snap or participation records | **Decline person-level.** Keep team-level measures (returning production, roster retention) | Person-level participation is restricted person-level information; team-level measures already answer the program questions |
| F-08 | Documented departure reasons | Whether to record why individual players left | **Decline; keep it unknown.** | Departure reasons are personal and often unverifiable; the guidance says unknown information must remain unknown |
| F-10 | NFL draft outcomes | Whether to acquire draft results | **Approve counts only**: picks per program per year, no player names published, through the existing bounded-acquisition approval record | CFBD's terms allow derived outputs, and a count is team-level. Names stay under DR-1 |
| G-01 | Official footage discovery | Whether to catalogue links to official team and conference video | **Defer** until the platform terms are read from a network that reaches them; then metadata-only links (title, date, URL), never downloads or analysis | Platform terms are unread; film evaluation is not authorized |

## Every remaining requirement

| ID | Status | Requirement | Exact remaining work | Waits on | Decision | Recommendation |
|---|---|---|---|---|---|---|
| D-01 | partial | Offensive Schemes | None in engineering. Owner decides whether to pursue a charting licence; until then team pages keep stating that no scheme is known. | external permission or source | DR-11 | Approve specific hosts after reading their terms |
| D-02 | partial | Defensive Schemes | None in engineering. Include front and coverage fields in any charting licence the owner pursues for D-01. | external permission or source | DR-11 | Approve specific hosts after reading their terms |
| D-03 | partial | Special Teams Systems | Owner approves the acquisition; then add an importer for punt, kickoff, field-goal and return plays and run the registered special-teams study. | owner decision | DR-3 | Approve: no new calls if the private play snapshot covers 2016-2025 |
| D-04 | partial | Tactical Interactions | None in engineering; the 18 unresolved interactions stay unresolved until charted plays exist. | external permission or source | DR-11 | Approve specific hosts after reading their terms |
| D-05 | partial | Position Responsibilities And Evaluation | Owner names a reviewer; the reviewer signs off or corrects the 13 rubrics and 21 position definitions. | named football reviewer | DR-6 | Name a reviewer when available |
| D-06 | partial | Coaching Philosophies | Owner names decision. Then identify individual sources with locators; Nelson's book is citation-only but has no access location. | owner decision | DR-1 | Coaches only, after CFBD's reply (DR-1 option 1); players stay team-level |
| D-07 | partial | Coaching Trees | Owner decides on names; the drafted CFBD question on coach names is sent if the owner approves it. | owner decision | DR-1 | Coaches only, after CFBD's reply (DR-1 option 1); players stay team-level |
| D-08 | partial | Historical Evolution Of Football | Owner either allows a named list of library hosts or supplies the sources. The acquisition process then extracts passages from verified public-domain or permitted works. | external permission or source | DR-7 | Suspended by the owner (citation research) |
| D-10 | partial | Scheme And Personnel Compatibility | None until both paths open; the hypotheses stay hypotheses. | external permission or source | DR-11 | Approve specific hosts after reading their terms |
| E-01 | partial | Evolving Profiles For Every FBS Program | Owner decision DR-4. | owner decision | DR-1 | Coaches only, after CFBD's reply (DR-1 option 1); players stay team-level |
| E-02 | partial | Personnel Change Recognition | Ask the owner for the bounded team-level acquisition; that unblocks topic 1 without publishing any person. | owner decision | DR-1 | Coaches only, after CFBD's reply (DR-1 option 1); players stay team-level |
| E-03 | partial | Coaching Change Recognition | Owner names decision; then identify dated sources (school announcements, citation only). | owner decision | DR-1 | Coaches only, after CFBD's reply (DR-1 option 1); players stay team-level |
| E-04 | partial | Scheme And Tactical Change Recognition | None in engineering; program files keep the statement that no scheme is known. | external permission or source | DR-11 | Approve specific hosts after reading their terms |
| E-06 | partial | Detect Investigate Validate Adapt Forecast Learn | Owner decides whether to register the two candidate features (talent, returning production) for a confirmatory challenger replication on the 2026 season; the incumbent is not changed. | owner decision | DR-9 | No engine change; register a confirmatory challenger replication (DR-12) |
| F-01 | partial | High School Recruiting | Owner names decision, with a recommendation not to publish prospect names; send the CFBD request if approved. | owner decision | DR-1 | Coaches only, after CFBD's reply (DR-1 option 1); players stay team-level |
| F-02 | blocked | College Recruitment | Identify a dated source after the names decision. | external permission or source | DR-2 | Hold (owner instruction: do not send the CFBD message) |
| F-03 | partial | Talent Acquisition And Program Fit | None until both are available. | external permission or source | DR-2 | Hold (owner instruction: do not send the CFBD message) |
| F-05 | blocked | Playing Time And Utilization | None until the decision. | owner decision | DR-1 | Coaches only, after CFBD's reply (DR-1 option 1); players stay team-level |
| F-06 | partial | Roster Retention | Team level is complete for 2016-2025; person level waits on the decision. | owner decision | DR-1 | Coaches only, after CFBD's reply (DR-1 option 1); players stay team-level |
| F-07 | partial | Transfer Portal Movement | Ask the owner whether counts-only use is acceptable; if so, add a bounded CFBD portal acquisition. | owner decision | DR-1 | Coaches only, after CFBD's reply (DR-1 option 1); players stay team-level |
| F-08 | blocked | Documented Departure Reasons | Recommend leaving it unknown by default; take no action until the names decision. | owner decision | DR-1 | Coaches only, after CFBD's reply (DR-1 option 1); players stay team-level |
| F-09 | partial | College Performance | None until the decision. | owner decision | DR-2 | Hold (owner instruction: do not send the CFBD message) |
| F-10 | blocked | NFL Draft Outcomes | None until the decision. | owner decision | DR-2 | Hold (owner instruction: do not send the CFBD message) |
| F-11 | blocked | Professional Performance And Longevity | None until F-10 exists. | external permission or source | DR-2 | Hold (owner instruction: do not send the CFBD message) |
| F-12 | partial | School And Coach Talent Effectiveness | Person-level version waits on the F-family decisions; the team-level version is complete. | owner decision | DR-1 | Coaches only, after CFBD's reply (DR-1 option 1); players stay team-level |
| G-01 | blocked | Official Footage Discovery | Owner reads the platform terms (unreachable from here) and decides. | owner decision | DR-5 | Defer until per-platform terms are read |
| G-02 | partial | Authorized Link Cataloguing | After G-01, file links through the acquisition process (rights_record per link). | owner decision | DR-5 | Defer until per-platform terms are read |
| G-03 | partial | Coaching Presentation Research | Owner approves the candidate source types after their terms are read; statements are then filed through check_claim, citation only. | external permission or source | DR-5 | Defer until per-platform terms are read |
| G-04 | partial | Tactical And Statistical Evidence Integration | None until those sources exist. | external permission or source | DR-5 | Defer until per-platform terms are read |
| G-05 | not_started | Limited Authorized Film Evaluation | None. | — | — | — |
| G-06 | not_started | Automated Player Tracking | None. | — | — | — |
| G-07 | not_started | Automated Full-Game Evaluation | None; reassess only if G-05 and G-06 succeed. | — | — | — |
| H-02 | partial | Scheme Intelligence Department | None in engineering. | external permission or source | DR-11 | Approve specific hosts after reading their terms |
| H-03 | blocked | Player Evaluation Department | None until both. | named football reviewer | DR-6 | Name a reviewer when available |
| H-04 | partial | Football History And Evolution Department | As D-08. | external permission or source | DR-7 | Suspended by the owner (citation research) |
| H-07 | partial | Recruiting And Talent Development Department | As F-01 and F-04. | owner decision | DR-1 | Coaches only, after CFBD's reply (DR-1 option 1); players stay team-level |
| H-10 | not_started | Selective AI Assistance | None unless the owner decides; a free-tier investigation was done earlier. | — | — | — |
| H-11 | partial | Permanent Knowledge And Institutional Learning | Owner migration decision; reviewer. | owner decision | DR-4 | Approve at the tested SHA (already scheduled: #180 then #182) |

## Experimental or not currently viable

- **G-05 Limited authorized film evaluation.** Needs licensed footage, a reviewer and a charting protocol. None exists, and no work is possible without authorization.
- **G-06 Automated player tracking.** Needs tracking data or computer-vision models trained on authorized footage. Not viable at zero cost, and it raises person-level concerns.
- **G-07 Automated full-game evaluation.** Depends on G-05 and G-06. Reassess only if both succeed.
- **H-10 Selective AI assistance.** Paid AI is declined (DR-10). A free-tier investigation was done earlier, and no AI service is used.

## External permissions still needed

- **CFBD** written answer on names, person-level records and draft data (DR-2 is on hold by owner instruction).
- **Terms review by the owner** for each proposed public-discovery host (DR-11) and for transcript and media-guide sources (G-03).
- **Platform terms** for official video channels (DR-5, G-01 and G-02).
- **Library or archive access** for the pending historical citations (DR-7, suspended).
- **A charting or film licence** for scheme, interaction and evaluation work (D-01, D-02, D-04, D-10, E-04 and H-02).
