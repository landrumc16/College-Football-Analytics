# School intelligence pages

Each program gets a permanent, crawlable page at `schools/<slug>.html`. The index is `schools.html`. The pages are
written at deploy by `python -m cfb_analytics.school_pages --site web/dist` (dashboard.yml, after the explanations
step) and added to the deployed `sitemap.xml`. The committed `web/public/sitemap.xml` is unchanged.

## Inputs (nothing new is collected or modelled)

| Section | Source |
|---|---|
| At a glance, ranking explanation | `season-report.json` (rankings, `ranking_explanation`, conference standings, data freshness) |
| How good, and why | `v10-team-outlook.json` answers and opponent-adjusted unit ranks |
| Game by game | report schedule plus `postseason-2026.json`; forecasts only from `data/pregame-2026-history.json` through `model_accountability.ledger_rows` (recorded before kickoff, verified provenance) |
| How our forecasts did | the team's ledger games, plus national figures from `v10-model-accountability.json` |
| Program health | `v5-program-report-cards.json`, `v6-program-context.json`, `research/archive/results/team-season-records-2016-2025.json` |

The generator reads only the deployed site's files (the exact published bytes) and the ledger. A missing file leaves
its section out or says it is unavailable; values are never filled in. If the generator fails, the deploy step removes
the pages and restores the plain sitemap, so the core publication never depends on them.

## Rules

- Every completed game with a ledger forecast is shown and scored, wins and misses alike. Games before the ledger began
  show "—". Retrospective replays never appear on these pages.
- Finals the app marks provisional are labelled provisional, and the page stamp gives the statistics date.
- Pages are plain files at exact paths, because the Cloudflare mirror serves exact paths only (`html_handling: none`).
- The page has no scripts and no analytics. It links into the app (`#/profile`, `#/compare`, `#/predictions`) and uses
  its own small stylesheet, `schools/schools.css`; the app's stylesheets are untouched.

## Adding programs

Append the team's exact report name to `SCHOOLS` in `src/cfb_analytics/school_pages.py`. Slugs are stable: lowercase,
`&` dropped, `(FL)` dropped, other non-alphanumerics become hyphens. Never rename a published slug, because search
engines and shared links depend on it.

Tests: `tests/test_school_pages.py`.
