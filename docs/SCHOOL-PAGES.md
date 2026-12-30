# School intelligence pages

Every FBS program (every team in the season report's rankings) gets a permanent, crawlable page at
`schools/<slug>.html`, with the index at `schools.html`. Featured programs (`SCHOOLS`: Texas Tech, then the
top-20 brands from the audience research) are listed first and get original editorial work first. Coverage itself is
not restricted.

The deploy step (dashboard.yml, after the browser smoke) runs three commands, then adds the pages to the deployed
`sitemap.xml`; the committed `web/public/sitemap.xml` is unchanged:
1. `python -m cfb_analytics.share_cards html` writes the share-card HTML.
2. `node scripts/render_share_cards.mjs` renders the cards to JPEG with the Chromium already installed for that smoke.
3. `python -m cfb_analytics.school_pages --site web/dist` writes the pages.

## Cost of covering every program (measured 2026-12-30, live data)

| | 21 featured | All 138 |
|---|---|---|
| Page generation | under 0.2 s | 0.2 s |
| Pages on disk | 0.3 MB | 1.7 MB |
| Share cards (138 school + 12 matchup, JPEG) | — | 9.6 MB, about 8 s to render |
| Files added to the Cloudflare mirror | 23 | 290 (138 pages, index, stylesheet, 150 cards). The mirror holds about 333 files, so the total stays under the 1,000-file upload limit |

There is no new data, request, dependency or schedule. The generator is the same code, and every page is built from the
same published files, so coverage adds no maintenance work per program.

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
- The page has no scripts and no analytics. It links into the app with the school selected
  (`?from=school_page&school=<name>#/profile` or `#/compare`). Opponents link to their own pages. It uses its own small
  stylesheet, `schools/schools.css`; the app's stylesheets are untouched.
- A postseason final that two independent official publishers confirmed (`docs/SCORE-CONFIRMATION.md`) is labelled
  "score confirmed by two official sources"; other unverified finals stay "provisional".

## Share cards

`share_cards.py` writes a 1200x630 card for each program and for each upcoming postseason game with a published
forecast. Each card shows:
- school cards: model rank, record, opponent-adjusted offense and defense ranks, and the team's pregame-ledger record;
- matchup cards: both win probabilities, the forecast margin, both model ranks, and the ratings date.

Every card carries its data dates, CFA branding and the address of the permanent page. The page then gets
`og:image` and `twitter:card` tags, so a shared link previews as the card, plus a Share section with download links.
Cards are self-contained: the renderer refuses every network request. A school page references a card only if it rendered.

## Measurement

Measurement stays privacy-respecting and reuses existing tools. School pages carry no scripts and no measurement.

| Question | Source | Notes |
|---|---|---|
| Discovery: impressions, clicks, queries and position per page | Google Search Console (free); Bing Webmaster Tools (free, imports from Search Console) | Owner account actions are below. Aggregate only; no visitor data |
| Total visits to school pages | Cloudflare zone analytics for `collegefbanalytics.com` (free, edge logs, no script) | Counts every visitor, whether or not they consent |
| Engagement: school page into the app, depth and returns | PostHog, consented only. `cfa_visit_started` carries `entry_source: school_page` and the canonical `entry_school` when the visit came through a school page's app link (`?from=school_page&school=`) | A lower bound. The referrer is never read (privacy notice) |
| Shares | Not measured directly | A shared link's visits appear in Search Console only if they came from search, and in Cloudflare as visits |

PostHog query (run ad hoc; the owner dashboard's 12 insights are unchanged):

```sql
SELECT properties.entry_school AS school, count() AS visits, countIf(properties.return_visit = true) AS repeat_visits
FROM events WHERE timestamp >= now() - INTERVAL 30 DAY AND properties.traffic_type = 'beta'
  AND event = 'cfa_visit_started' AND properties.entry_source = 'school_page'
GROUP BY school ORDER BY visits DESC
```

Decisions that depend on traffic, such as which programs get original editorial work, wait for at least 8 weeks of
Search Console data. Covering every program does not wait, because its cost is negligible.

### Owner actions (free; only the owner holds these accounts)

1. In Google Search Console (search.google.com/search-console), add a **Domain** property for `collegefbanalytics.com`.
2. Verify it with the DNS TXT record Google shows. Add that record in Cloudflare DNS for the domain.
3. Submit the sitemap: `https://collegefbanalytics.com/sitemap.xml`.
4. Optional: in Bing Webmaster Tools, choose "Import from Google Search Console".
5. Optional, and an owner decision because it grants data access: add a read-only user or service account, so the
   weekly review can report Search Console figures automatically.

## Adding programs

Every ranked program is already published. To feature a program, add its exact report name to `SCHOOLS`. Slugs are
stable: accents folded to ASCII, apostrophes and the okina dropped, lowercase, `&` dropped, `(FL)` dropped, other non-alphanumerics become hyphens. Never rename a published slug,
because search engines and shared links depend on it.

Tests: `tests/test_school_pages.py`, `tests/test_share_cards.py`, and the school-page entry check in `web/tests/analytics-unit.mjs`.
