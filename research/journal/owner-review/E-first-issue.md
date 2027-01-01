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

Each article has completed its final editorial review and its source-eligibility review. Each passes every
machine gate (`python -m cfb_journal`, 2027-01-01).

| Article | Voice | Version to approve | Digest (first 12) | Sources |
|---|---|---|---|---|
| **The Games Realignment Moved** (lead) | Folklorist | **2** | `45333ca8e18b` | 4 membership records and 2 series tallies, all from CFBD records |
| **One Chance in Ten Thousand** | Investigator | **3** (new) | `6cbefb7d7610` | The Institute's season recap; 3 season tallies and 3 game records, all from CFBD records |
| **How Utah Closed** | Strategist | **3** (new) | `1853310e9f62` | The Institute's season recap; team statistics from CFBD play data; 6 game records from CFBD |

**Source eligibility.**
- Every cited record is from CollegeFootballData.com (`commercially_authorized` in `operations/source-rights.json`)
  or is the Institute's own analysis of those records.
- Each cited game was checked in the Records Room: every one carries no official-calendar `result_source`, so each
  result came from CFBD. The Utah–Texas Tech title game is also confirmed from the CFBD API.
- No citation depends on an official athletics calendar, NCAA.com, a Sidearm-hosted site or any `research_only` or
  `unresolved` publisher.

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
- *The Games Realignment Moved* needs no change. Its statements ("played every year since: 2024, 2025 and 2026") stay
  true until the 2027 season is played.

**Editorial checks.**
- Versions 2 of all three passed a blind editorial evaluation and an independent fact and citation check in two
  passes (`research/journal/reviews/2026-12-29-fact-check.md`).
- The version 3 edits add no new figure: they narrow the time scope and remove one sentence. The development side
  checked each changed sentence against the data. This was not an independent reviewer:
  - Wake Forest's 12-1 and Utah's 13-0 are the recaps' records, which include the conference title games.
  - Wake Forest's only loss was to Miami (33-20), and it beat Miami 34-31 for the title.
  - Utah's statistics cover 13 games. The last was the Big 12 title game on December 5; the statistics were
    generated December 6.
- The gates recheck every figure against its frozen source.

**To approve**, add to each article's catalog entry (`research/journal/catalog.json`):
```json
"publication": {"approved_by": "owner", "approved": "<date>", "version": <2 or 3, as in the table>}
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
