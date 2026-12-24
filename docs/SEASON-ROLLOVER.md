# Season rollover (owner decision D1; directive of 2026-12-24)

The system receives a new season automatically when its information exists, and never invents what is missing.
The prediction methodology is unchanged: same engine, same prior formula, same settings.

## How a new season becomes active
1. **Calendar.** `operations/season-calendar.json` holds each season's published dates: CFP ranking releases,
   selection day and playoff field size, each with its source. A date the CFP has not yet published stays `null`,
   and no release is expected or watched for it. The 2027 entry has the 24-team field, Nov. 27 regular-season end and
   Jan. 24, 2028 title game from the Nov. 10, 2026 announcement. Its release dates and selection day are still null.
2. **Roster with priors.** `season_priors.py` builds `data/season-<season>-teams.json` (team, conference, prior) from
   `data/prior-inputs-<season>.json`. It uses the unchanged workbook formula, which reproduces the production 2026
   priors exactly, including the rule for teams new to FBS. It writes a roster only when every input is present for
   every FBS team. Run: `python -m cfb_analytics.season_priors --season 2027`. Today it reports four inputs not
   yet available; the 2026 end-of-season ratings come from the published 2026 report.
3. **Active season.** `season.py` makes a season active only when it has both a CFBD schedule snapshot and a ready
   roster. Until then the previous season stays active (`python -m cfb_analytics.season` prints it). The refresh and
   dashboard workflows resolve the season this way. The report builder refuses a season without a ready roster.

## Inputs still to be acquired for 2027 (unknown until published)
| Input | Expected source | Status |
| --- | --- | --- |
| FBS teams and conferences | CFBD `/teams/fbs?year=2027`; conference releases | Not yet available |
| 247 talent composite | CFBD `/talent?year=2027` | Not yet available |
| Returning production (returning PPA) | CFBD `/player/returning?year=2027` | Not yet available |
| Head coach changed | CFBD `/coaches?year=2027`; school announcements | Not yet available |

Before the first 2027 roster is used, confirm two definitions against the 2026 workbook z-values: the z-score
convention (population standard deviation over the season's FBS teams) and the exact returning-production field.
Confirmation sets `definitions_verified`.

## Still pinned to 2026 (next passes)
- Postseason and CFP publication: `postseason.py`, `postseason_feeds.py`, `cfp_publish.py`, `cfp_selections.py`
  (`SEASON = 2026`), the `web/public/postseason-2026.json` file name, and the rapid-publication job's schedule paths.
- Knowledge importers: `cfa_knowledge/importers.py` (`SEASON = 2026`).
- Evaluation modules scoped to the 2026 archive: `dual_evaluation.py`, `v8_challenger.py`. These are intentional
  for 2026 evidence.
- Acceptance workflows (`knowledge-acceptance.yml`, `v5-acceptance.yml`) validate the frozen 2026 evidence and stay
  pinned on purpose.
- 24-team qualification and bracket simulation already exist (`cfp.py`, `CFP_SELECTION_RULES[2027]`), with every
  unconfirmed format assumption listed in `CFP_FORMAT_UNCONFIRMED`. The 24-team web presentation is still to be built.
