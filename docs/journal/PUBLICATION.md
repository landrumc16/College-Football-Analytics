# Publishing the Journal

The public Journal is the preview site (`docs/journal/PREVIEW.md`) built in publication mode:
```
python -m cfb_journal.site OUT --published
```
The production build (`dashboard.yml`, full build) runs this command into `web/dist/journal`, so approved articles are
served at `https://collegefbanalytics.com/journal/<slug>/`. **Until the owner approves, publication mode writes nothing,
and the site has no `/journal/` at all.**

## What the owner approves

Approvals are recorded in `research/journal/catalog.json`, in a reviewed pull request.

1. **The publication policy, once.** It sets the AI-authorship disclosure printed on every page:
   ```json
   "publication_policy": {"approved_by": "owner", "approved": "YYYY-MM-DD", "disclosure": "<the approved wording>"}
   ```
2. **Each article version.** Add this under the article's catalog entry:
   ```json
   "publication": {"approved_by": "owner", "approved": "YYYY-MM-DD", "version": <the version approved>}
   ```
   Add `"lead": true` to the one article that should lead the front page. Otherwise the newest approved stories lead.

An article is published only if all of these hold:
- it passes every gate;
- the approved version is its latest;
- that version's recorded digest matches the article as it stands.

A later revision is therefore withheld until the owner approves the new version, and approving another version does
not count. Articles waiting for a source-rights decision (`MEDIA-ROADMAP.md`) are simply not approved.

## What changes in publication mode

| | Preview | Published |
|---|---|---|
| Articles | Every article that passes the gates | Owner-approved versions only (the front page, collections, search and related stories are built from these alone) |
| Indexing | `noindex,nofollow` | Indexable; canonical `BASE/<slug>/`, which exists |
| Masthead and footer | "Preview · not published" | The approved disclosure |
| The article's "How this was written" line | The draft wording (`voices.json` rules) | The approved disclosure |
| schema.org status | `Draft` | `Published` |

**Independence from data refreshes:**
- Articles cite frozen citation snapshots (`EDITORIAL-STANDARDS.md`, "Citations are permanent"). A refresh of
  Institute data never changes a published article.
- The fast data lane keeps the Journal from the last full build.
- A failure in the Journal step withholds the Journal and never blocks the core publication.

**Reader measurement:** it still sends nothing. The events are added to the consented analytics in
`web/src/analytics.ts` as a separate, reviewed change after publication approval.

**Tests:** `tests/journal/test_publication_gate.py` covers four cases:
- nothing is published without the policy and an approval;
- an approval of another version does not count;
- published pages are indexable and carry the disclosure;
- unapproved stories are absent, even from the search index.

**The published front page (2027-01-01).**
- Each story appears once: "Latest stories" leaves out the stories already featured, and is dropped when nothing is
  left.
- The writers section lists only writers with a published story, and the title carries no "(preview)".
- The approved disclosure begins "This article", so it is printed on article pages only: in the article and in the
  footer. Index pages carry no footer text.
