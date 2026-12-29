# Independent fact and citation check — first proof set (2026-12-29)

**Reviewer:** an independent agent that did not write the articles.

**What it checked:** every sentence against the cited Library sources, which were exported in full, and against the underlying data:
- `season-recaps/2026.json`;
- `v8-team-stats.json`;
- `team-games/<season>.json.gz`;
- `fbs-membership.json`;
- `knowledge/facts.json`.

**Passes:** two. The first pass covered the first drafts. The second covered the revised versions.

## First pass, on the first drafts

| Article | Verdict | Principal findings |
|---|---|---|
| How Utah Closed | **Fail** | It said four wins by eight or fewer; there were five (BYU 28-20 was missing). It also made causal and game-plan claims beyond the statistics. |
| Was Texas Tech Unlucky? | **Fail** | It said the model's rating of Texas Tech slipped. The rating rose from 17.43 to 18.87, while the rank fell from 7 to 14. It called Cincinnati "the one game that was not close", and its definition of a one-score game was inconsistent. |
| One Chance in Ten Thousand | Pass with corrections | It called the expectation "not pessimistic" by the program's standard, which is wrong. It claimed, without support, how the rating was built. It called the remaining game a quarterfinal, which is not in the cited record. |
| The Long Way to December | Pass with corrections | It gave regular-season points allowed as a season total. The dek counted bowl wins. A five-season comparison did not cite every season it compared. It used personification and implied causes. |
| The Preseason Was Very Sure | Pass with corrections | It attributed feelings to fans. It made causal claims about schedules. |
| The Games Realignment Moved | Pass with corrections | It implied history before 2016 ("came back", "resumed"). It said realignment caused the schedule change. |
| Thirty-Three, Twice | Pass with corrections | It presented the preseason expectation as an August forecast. |

### Systemic finding

Every 2026 preseason expectation has the provenance `current_preseason`: "Calculated from the model's preseason ratings … It was not archived as a forecast before the season." Four drafts presented these figures as forecasts made before the season, and the voice gates had not caught it.

The response has two parts:
- **A new machine gate.** `gates.ARCHIVED_FORECAST` rejects timing language such as "before the season began", "in August" and "the forecast put" when a cited recap's preseason figures were recalculated.
- **A provenance note.** The renderer now prints the provenance note in every recap footnote.

## Second pass, on the revised versions

- Every first-pass finding was confirmed resolved.
- Every new sentence was verified, including:
  - Utah's five close wins;
  - Texas Tech's rating rising while its rank fell;
  - Texas Tech's 3-1 regular-season and 3-2 overall record in one-score games;
  - the 13% for Ohio State, 5% for Oregon and 21% for Georgia;
  - the 31 regular-season wins against the best earlier five-season window of 27;
  - the 33-10 opener.
- **Remaining items, all applied:**
  - Utah: the pass-defense wording.
  - Wake Forest and "Thirteen Percent": the timing of "calculated after the season began".
  - "Thirteen Percent": the framing of Georgia. Georgia's recap judges its 12-1 in line with expectation.
  - Three optional wording changes in other articles, also applied.

## Final state

All seven articles pass the machine gates and the second fact-check pass. Version 1 of each article, the first draft, and version 2, the reviewed text, are both kept in `research/journal/catalog.json`. Each version carries its revision note and a snapshot of its citations.
