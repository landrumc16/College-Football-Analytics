# Appendix E: the first written issue, for final owner review (2026-12-31)

Nothing here is published. Publication happens only through the approval records in `docs/journal/PUBLICATION.md`
(PR #306): the policy once, then each article version. The Journal is built from its own frozen articles and
citations. It is independent of audio production and of routine Institute data refreshes.

## Proposed disclosure (owner wording)

> This article was produced by an AI editorial writer for the College Football Journal, drawing on documented
> research and verified sources. Supporting references are provided for independent review.

In publication mode this sentence replaces the draft "How this was written" line in every article and is printed in
the footer, so each page carries the one approved wording. To adopt it, add this record to
`research/journal/catalog.json`:
```json
"publication_policy": {"approved_by": "owner", "approved": "<date>", "disclosure": "<the wording above>"}
```

## Article-level recommendations

Every article passes the machine gates (`python -m cfb_journal`, 2026-12-31).

| # | Article | Voice | Recommendation | What stands between it and publication |
|---|---|---|---|---|
| 1 | **The Games Realignment Moved** (lead) | Folklorist | **Publish** | Nothing. It cites only Institute records (memberships, season records) and makes no time-sensitive statement. |
| 2 | **One Chance in Ten Thousand** (Wake Forest) | Investigator | **Publish before the Rose Bowl quarterfinal, or after a new version** | "One game remains, against Texas at the Rose Bowl Stadium" is true until that game ends (January 1–2). After it, publish a new version that states the result, from a CFBD-confirmed record. |
| 3 | **The Long Way to December** (Texas Tech) | Chronicler | **Hold for a corrected version (expected in the first days of January)** | It cites the Texas Tech–Miami CFP result. The Records Room has that result only from an official athletics calendar (`big12sports.com`), which is `research_only` for commercial use. The frozen citation also wrongly credits it to "CollegeFootballData.com (game data)". This PR fixes that label for future versions. Once CFBD confirms the result after the January 1 quota reset, rebuild: the new version cites a CFBD-confirmed record, with the correct credit. |
| 4 | **How Utah Closed** | Strategist | **Publish once refreshed** | It is about the regular season and the title game, and makes no postseason statement. The roadmap asks for a refresh against final postseason data before release, so that no reader expects a postseason account. Confirm in review that the dek and ending read as complete. |
| 5 | **Three Points of Evidence** (Texas Tech) | Investigator | **Hold for a corrected version**, as #3 | It cites the same Texas Tech–Miami result and counts it in the close-game record. |
| 6 | **A Doorstop From California** (Clemson) | Old Sportswriter | **Hold for the full source read and the rights rule** | See the historical review below. Four of its seven sources are Clemson's athletics site, `clemsontigers.com`, a Sidearm-hosted site whose terms say content is for "personal, noncommercial use". Citing facts with a link reproduces no expression. Whether citation is a "use" those terms reach is part of the source-rights rule (owner decision 3). |
| 7 | **The Brand Came Second** (Texas) | Folklorist | **Hold for the full source read and the rights rule** | See below. Its sources are an alumni magazine and three news outlets, none assessed in the rights register. The reason for the name stays printed as unresolved. |

**Recommended first issue:**
- **Ready now:** #1, #2 (with its timing condition) and #4 (once its ending is confirmed).
- **In the first days of January:** add #3 and #5 once CFBD confirms the Texas Tech–Miami result and the corrected
  versions are built.
- **Later:** add #6 and #7 once the full source read and the rights rule are done.

The issue stays within the roadmap's limit of at most two legend-versus-record pieces.

## Historical source review (#6 and #7)

**What was attempted (2026-12-31).**
- Each of the two articles' 11 key sources was to be read in full, with robots.txt checked first.
- **None could be reached.** All nine hosts are outside this session's network: `clemson.edu`, `clemsontigers.com`,
  `clemson.world`, `en.wikipedia.org`, `theclemsoninsider.com`, `alcalde.texasexes.org`, `kut.org`, `statesman.com` and
  `kvue.com`.
- No network change was requested, and no other route was tried.
- The research rests on search-service extracts, as Appendix B records. Two independent fact-check passes were run
  against those extracts.

**The full read: a person, in a browser, about 30 minutes.** The checklist is the claim list per source, generated
from `research/journal/research/howards-rock.json` and `bevo.json`. For each claim, mark it supported, contradicted
or not on the page.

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
- **Every claim holds:** record the read in the research file (`access: "full read, <date>"`). The article needs no new
  version.
- **Any discrepancy:** a corrected article version, re-checked and frozen in turn. The earlier version is never
  deleted.

**Source rights (owner decision 3 in `docs/journal/MEDIA-ROADMAP.md`).** Two choices:
- adopt the proposed rule: facts cited with a link need no per-publisher assessment when no expression is reproduced;
- or assess each publisher.

Under the proposed rule, both historical articles qualify after the full read. Clemson's athletics site is
Sidearm-hosted, so the Sidearm permission request (`docs/commercial/PERMISSION-REQUESTS.md` §4) would settle it either
way.

## Provenance correction found in this review

- **What was wrong:** the citation builder labelled every Records Room game "CollegeFootballData.com (game data)",
  including results the Institute had only from an official calendar.
- **Fix:** `src/cfb_journal/dossier.py` now credits the source that stated the result. When that source is an
  official calendar, the citation names the calendar's host and carries its `result_source` URL (test:
  `tests/journal/test_permanent_citations.py`).
- **Frozen snapshots stay as recorded.** Snapshots are permanent and never rewritten. The three affected articles are
  *The Long Way to December*, *Three Points of Evidence* and *Thirty-Three, Twice*, all cited the Texas Tech–Miami
  record. Each is corrected by a new version, as the editorial standards require.
