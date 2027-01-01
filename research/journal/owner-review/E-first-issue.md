# Appendix E: the first written issue, for final publication approval (updated 2027-01-01)

Nothing here is published. Publication happens only through the approval records in `docs/journal/PUBLICATION.md`
(PR #306). The Journal is built from its own frozen articles and citations. It is independent of audio production
and of routine Institute data refreshes.

## The disclosure: accepted and recorded

The owner accepted the AI-authorship disclosure on 2027-01-01. It is recorded as the catalog's `publication_policy`:

> This article was produced by an AI editorial writer for the College Football Journal, drawing on documented
> research and verified sources. Supporting references are provided for independent review.

In publication mode this sentence replaces the draft "How this was written" line in every article and is printed in
the footer. Recording the policy publishes nothing on its own: each article still needs its own approval.

## The initial issue: three articles ready for final approval

Each article has been through an independent editorial review (below) and its source-eligibility review, and has
been corrected for the review's findings. Each passes every machine gate (`python -m cfb_journal`, 2027-01-01).

| Article | Voice | Version to approve | Digest (first 12) | Sources |
|---|---|---|---|---|
| **The Games Realignment Moved** (lead) | Folklorist | **3** (new) | `e3b54a27c8ca` | 4 membership records and 2 series tallies, all from CFBD records |
| **One Chance in Ten Thousand** | Investigator | **4** (new) | `575a02335034` | The Institute's season recap; 3 season tallies and 3 game records, all from CFBD records |
| **Utah's Thirteen Wins** (formerly *How Utah Closed*; same slug) | Strategist | **4** (new) | `b93e9b915b92` | The Institute's season recap; team statistics from CFBD play data; 6 game records from CFBD |

**Source eligibility.**
- Every cited record is from CollegeFootballData.com (`commercially_authorized` in `operations/source-rights.json`)
  or is the Institute's own analysis of those records.
- Each cited 2026 game was checked in the Records Room (`facts.json`, which holds 2026 only): none carries an
  official-calendar `result_source`, so each result came from CFBD. The 2016–2025 games cited by Realignment and the
  Wake Forest season tallies come from the CFBD team-game files, whose records carry numeric CFBD game ids. The
  Utah–Texas Tech title game is also confirmed from the CFBD API.
- No citation depends on an official athletics calendar, NCAA.com, a Sidearm-hosted site or any `research_only` or
  `unresolved` publisher. The one exception the independent review found (W1 below) is removed in version 4.

**Time-sensitive information updated (versions 3).** Both season articles are now scoped explicitly to the regular
season and the conference championship game, the span their records and statistics cover. No sentence depends on
the postseason, so neither article goes stale as the playoff continues.
- *One Chance in Ten Thousand:*
  - "One game remains, against Texas at the Rose Bowl Stadium" is removed.
  - "12-1 and won the ACC" now reads "12-1 through the ACC championship game".
  - "the only team to beat Wake Forest all season" now reads "through the championship game".
  - It closes with: "This account covers the regular season and the ACC championship game. The postseason is not part
    of it."
- *How Utah Closed:*
  - "13-0 and won the Big 12" now reads "13-0 through the Big 12 championship game".
  - The statistics are marked as running through the championship game.
  - It closes with the same scope sentence.
- *The Games Realignment Moved* (version 3) now says the two "played again in 2025 and 2026" instead of "every year
  since", so it does not go stale when the 2027 game is played.

**Editorial checks.**
- Versions 2 of all three passed a blind editorial evaluation and an independent fact and citation check in two
  passes (`research/journal/reviews/2026-12-29-fact-check.md`).
- **Independent review of the revised versions (2027-01-01).** A separate agent, which had not written or edited the
  articles, reviewed Realignment v2, Wake Forest v3 and Utah v3. It re-derived every figure from the underlying data,
  fetched every cited URL (all HTTP 200, byte-identical to the local copies), and recomputed the digests. Its verdicts
  were FAIL, FAIL and PASS WITH NOTES. Every finding was addressed in the new versions:

| Finding | Article | What the review found | Resolution |
|---|---|---|---|
| R1 (blocking) | Realignment | "the first season the two shared a conference" is false: Texas and Texas A&M shared the Big 12 (1996–2011) and the SWC | "In 2024, their first season together in the SEC" |
| R2 | Realignment | "every year since" goes stale after 2027 | "played again in 2025 and 2026" |
| R3 | Realignment | a sentence narrated newsroom process | removed |
| R4 | Realignment | "A game can mean a great deal to two places…" unsupported | removed |
| W1 (blocking) | Wake Forest | the recap footnote still stated the pending Rose Bowl game (from an official calendar; stale at kickoff) | removed from the citation |
| W2 | Wake Forest | "about 7.0 a year" wrong: 33 wins in 2021–25 is 6.6 a year; 7.0 is the 54% rate over 13 games | described as the recap computes it |
| W3 | Wake Forest | "the higher of those two baselines" had an unclear antecedent | "that standard of 7.0 wins" |
| W4 | Wake Forest | "the roster changed a great deal" half-supported (49 transfers is near the FBS median) | "a roster with little returning production" |
| U1 | Utah | "the Library does not break it down by game" is false | removed |
| U2 | Utah | 94th in defensive sack rate is not "ordinary" | "its pass rush ranked in the bottom third" |
| U3 | Utah | "strongest against the pass" selective (56th yards per dropback, 65th explosive passes) | both measures added, cited |
| U4, U5 | Utah | the title rested on the small late-game sample and implied a finished season | retitled *Utah's Thirteen Wins: An Explosive Run Game and a Defense Hard to Pass Against* |
| U6 | Utah | causal heads ("depended on", "the cost", "Big gains and lost downs arrived together") | recast as description; the sentence removed |
| X2 | this package | claimed no postseason dependence (contradicted by W1) and described the game check imprecisely | corrected above |

- The review confirmed every other number, rank, score and record, the scope statements (12-1 and 13-0 through the
  title games; Utah's statistics reproduce from 13 games, not 12), and the disclosure wording. Not re-derived: the
  0.0001 probability and the 5.67 and 9.18 expected wins, which are the recap's published values.
- The version 3 and 4 corrections add no new source and only one new figure (Utah's 56th and 65th passing ranks, from
  the statistics already cited). They were checked by the development side against the review, not re-reviewed
  independently. The gates recheck every figure against its frozen source.

**To approve**, add to each article's catalog entry (`research/journal/catalog.json`):
```json
"publication": {"approved_by": "owner", "approved": "<date>", "version": <3 or 4, as in the table>}
```
For *The Games Realignment Moved*, add `"lead": true` so it leads the front page (otherwise the newest story leads).

A publication-mode rendering of this issue, with the three approvals simulated in a scratch copy only, was checked on
2027-01-01:
- Realignment leads, and each story appears once.
- Only the three writers with stories are listed.
- Each article carries the approved disclosure twice, with no draft wording, no preview label and no noindex.
After #306 is merged, the next dashboard build publishes the approved articles at the Journal's address, with the
disclosure.

## Following issues (not delaying the first)

| Article | Status | Next step |
|---|---|---|
| The Long Way to December (Texas Tech) | Hold | A corrected version once CFBD confirms the Texas Tech–Miami result (expected after the January 1 quota reset). The correction cites the CFBD-confirmed record with the right credit. |
| Three Points of Evidence (Texas Tech) | Hold | The same correction. |
| A Doorstop From California (Clemson) | Hold | A full source read in a browser (checklist below), plus the source-rights rule (owner decision 3). Four of its sources are on Clemson's Sidearm-hosted athletics site. |
| The Brand Came Second (Texas) | Hold | A full source read in a browser, plus the source-rights rule. |

## Historical source review (Doorstop and Brand)

**What was attempted.**
- Each of the 11 key sources was to be read in full, with robots.txt checked first.
- None could be reached: all nine hosts are outside this session's network.
- No network change was requested, and no other route was tried.
- The research rests on search-service extracts, checked by two independent fact-check passes.

**The full read: a person, in a browser, about 30 minutes.** For each claim, mark it supported, contradicted or not on
the page.

| Article | Source | Claims to confirm |
|---|---|---|
| Doorstop | clemson.edu/about/traditions.html | origin (Jones, roadside rock, Death Valley CA, a joke) |
| Doorstop | clemsontigers.com/clemson-howards-rock/ | gift date (early or mid-1960s); doorstop until 1966 and Willimon's pedestal; first in place 9/24/1966 (Virginia 40-35, from 18 down, not rubbed); rubbing from 9/23/1967 (Wake Forest 23-6, "110 percent"); Ingram's 1970 move and the 1972 return; June 2013 vandalism (over $10,000) |
| Doorstop | clemsontigers.com/clemson-traditions/ and the game-program feature | McMillian credited with "Death Valley"; beatings or heat; the cemetery belief not supported |
| Doorstop | clemson.world (Summer 2022) | two rocks; the second's whereabouts unknown |
| Doorstop | en.wikipedia.org/wiki/Howard's_Rock | corroboration of all of the above |
| Doorstop | theclemsoninsider.com (2015-01-07) | the cemetery belief |
| Brand | alcalde.texasexes.org (2011) | Pinckney and the one-dollar collection; debut on 11/30/1916 against A&M; Dyer named it in the December 1916 Alcalde; the February 1917 13-0 branding |
| Brand | kut.org (2016-08-31) | the same, plus: why "Bevo" is unknown; the legend; the chronology; the barbecue fate; Nicar's no-rebrand account |
| Brand | statesman.com (2024-11-30) | debut; the legend |
| Brand | kvue.com | the no-rebrand account |

**On the result:**
- **Every claim holds:** record the read in the research file (`access: "full read, <date>"`).
- **Any discrepancy:** a corrected article version, re-checked and frozen in turn. The earlier version is never
  deleted.

## Provenance correction found in this review

- **What was wrong:** the citation builder labelled every Records Room game "CollegeFootballData.com (game data)",
  including results the Institute had only from an official calendar.
- **Fix:** `src/cfb_journal/dossier.py` now credits the source that stated the result. When that source is an
  official calendar, the citation names the calendar's host and carries its `result_source` URL.
- **Affected articles:** the Texas Tech–Miami record is cited by *The Long Way to December*, *Three Points of Evidence*
  and *Thirty-Three, Twice*. Their frozen snapshots stay as recorded, and each is corrected by a new version.
- **The first issue is unaffected.** None of its three articles cites an official-only result (checked above).

## Full digests (version to approve)

| Slug | Version | sha256 |
|---|---|---|
| the-games-realignment-moved | 3 | `e3b54a27c8ca5e86e526a74a29cb0b08e3258e36fc84025db84cbdb7b17c35e5` |
| one-chance-in-ten-thousand | 4 | `575a02335034c499e2e077b3f7a316b49a762b2be769f6e97d9261ad19ca0473` |
| how-utah-closed | 4 | `b93e9b915b92078d796d130f69d36cf309afe70b4746ce6233934afba04f6dbc` |
