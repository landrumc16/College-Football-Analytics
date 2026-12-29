# Journal preview

**Build:**
```
PYTHONPATH=src python -m cfb_journal.site research/journal/preview
```
**Test:**
```
node tests/journal/preview-browser.mjs research/journal/preview
```

The preview is a static, mobile-first Journal site generated from the articles that pass every gate. It opens from a
folder or a zip, with no server and no network requests. It is **not published**: every page carries
`robots noindex,nofollow`, and the masthead says *Preview · not published*.

## What it includes

| Feature | How |
|---|---|
| Featured stories | Front-page lead and two secondary stories (`FEATURED` in `site.py`) |
| Latest articles | Every accepted article, newest first |
| School collections | `schools.html`, one section per school; the front page's *Your school* list |
| Favorite school | The reader's Journal choice (`cfj-favorite-v1`), else the app's first favorite (`cfba-favorites-v1`), so app users arrive personalized |
| Writer profiles | `voices.html`: beat, tone and stories for each of the six voices |
| Topics | `topics.html`: mascots and names, traditions, stadiums, historic games, rivalries, forgotten programs, how the game changed, regional history, seasons and analysis |
| Search | `search.html`: in-browser search over titles, schools, topics, writers, deks and full text; the query is kept in the address |
| Related articles | Three per story, ranked by shared school, topic and writer |
| Reading time and format | Words ÷ 230, rounded up; Quick Read / Daily Feature / Extended Feature / Special Investigation by length |
| Permanent URLs | Each page's canonical URL is its launch address, `https://collegefbanalytics.com/journal/<slug>/`; Share copies it |
| Search-engine metadata | Description, canonical, Open Graph and schema.org `Article` JSON-LD (`creativeWorkStatus: Draft`) |
| Footnotes | Numbered note links with `doc-noteref`, backlinks with `doc-backlink`, the full source list, status labels and the revision history |
| Narration | *Listen* controls on every article (`docs/journal/AUDIO-FEASIBILITY.md`) |

## Reader measurement (defined, not collected)

`journal.js` calls `measure()` for the following events:
- `journal_article_viewed`;
- `journal_article_completed`: the end of the story is on screen after at least a third of its reading time;
- `journal_listen_started` and `journal_listen_completed`;
- `journal_search` (result count only);
- `journal_favorite_set`;
- `journal_share`.

In the preview, events are only counted in the tab's `sessionStorage` and announced as a DOM event. Nothing leaves the browser.

**At launch**, these names join the existing consented, cookieless PostHog capture in `web/src/analytics.ts`. They carry the same consent modes, `traffic_type`, Global Privacy Control and Do-Not-Track handling, and no person profiles.
- *Returning visitors:* measured only under the existing *returning* consent.
- *Search discovery:* from the landing page's referrer class.

That integration is a change to the production app and needs the owner's publication approval.

## Integration plan (after approval)

**Hosting.** The Journal deploys as static pages under `/journal/` on the existing GitHub Pages and commercial-domain hosting. There is no new service or cost.

**Build.** The deploy workflow runs `python -m cfb_journal.site` into the published folder, with `robots` switched to indexable and a sitemap added.

**Navigation.**
- The five primary destinations stay as approved.
- The Journal is reached from a Home card (*From the Journal*), from Research, and from each school's profile (*Stories about this school*).
- Adding a sixth primary destination would need owner approval.

**Design.** Same navy and gold, Georgia serif reading text, and system-font interface. The app's approved stylesheets are untouched.

## Verified (2026-12-31)

`tests/journal/preview-browser.mjs` passes against the built preview:
- no horizontal overflow at 375, 390, 768 and 1280 px;
- no script errors;
- the app favorite pre-selects Texas Tech;
- the Journal favorite persists;
- search ranking and empty results;
- footnote jump and return;
- canonical, noindex and Article metadata;
- listen controls hidden without speech support;
- narration reads every paragraph without footnote markers, applies the pronunciation lexicon and the writer's rate times the chosen speed, splits long paragraphs, and pauses, resumes and restarts;
- measurement events are counted locally only.

*Not verified here:* real devices and real speech voices (headless Chromium has none).
