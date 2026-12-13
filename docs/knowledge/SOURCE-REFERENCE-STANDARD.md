# Source reference standard

Owner decision, 2026-12-13: a qualified version of Option 1, adopted when PRs #213 and #214 were approved. It applies to all
research contributions from that date: matchup archives, reconstruction case studies, knowledge entries and contributor
intake.

## What is permitted

- **Ordinary URL references** to publicly accessible sources that are *not excluded* may be cited in research text.
  Examples include news outlets, official school and conference athletics sites, and encyclopedias.
- Such a source does not have to be in the discovery register (`data/knowledge/public/discovery-sources.json`) before it is
  cited. It remains subject to **proportionate librarian review**: a host cited repeatedly or relied on for a decisive
  claim is queued for review and registration.

## What a reference is not

A URL reference is a pointer for a reader. It is **not** any of the following:

| Not this | Governed by |
|---|---|
| Automated acquisition (scripts, scheduled fetches, crawling) | The acquisition permissions in the discovery register and filing standards; unchanged |
| Proprietary data storage (committing a site's data, tables or files) | Unchanged restrictions; raw restricted corpora stay private |
| Content reproduction (quoting beyond a short attributed phrase, copying tables or articles) | Not permitted; facts are restated in our own words |
| Redistribution | Not permitted |

## What a reference does not prove

- A URL does not show that the page was accessed, and it does not verify the claim it is attached to.
- Each claim keeps its evidence label: **[D]** data we hold, **[P]** publicly reported, **[I]** inference, **[U]** unknown.
- A [P] claim stays "reported" until a second independent source or our own data corroborates it.
- If a page was not opened (for example, a claim taken from a search summary), the text says so.

## Unchanged

- **Excluded hosts stay excluded,** as references and as sources: espn.com, cbssports.com, sports-reference.com, and any
  host added to `restricted_hosts` in `data/knowledge/library/filing-standards.json`.
- All acquisition permissions, CFBD quota reserves, financial controls and privacy rules.
- Restricted person-level information is not acquired or published.

## Consistency

- PR #213 (news-site references) and PR #214 (official athletics-site references) both conform to this standard.
- Correction K1 in #214 removed the CBS Sports citations, which are excluded. Its broader treatment of unregistered
  news-site references as errors is superseded by this standard. The K1 record itself is preserved unchanged.
