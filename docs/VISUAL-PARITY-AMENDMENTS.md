# Visual parity: authorized analytical differences

The Editorial Polish check (`.github/workflows/editorial-polish.yml`, `web/tests/editorial-polish.mjs`) builds the
frozen V6 source (`70191e42df15f932733843df801a54de04847319`) and the current source against the same data bytes. It
then requires the visible behaviour of the two builds to match. That frozen baseline is unchanged.

## Authorized difference (owner, 2026-12-04, Decision 2 option B)

Only the playoff what-if **scenario result after a pick** may differ from the frozen V6 build. It may differ only
through the owner-approved amendments:

- **A1 (#119, disclosed in #121):**
  - verified conference championship games decide those titles;
  - the official 2026 automatic bids: the Power Four champions, the highest-ranked group-of-five champion, and Notre
    Dame when ranked in the top 12.
- **A2 (#122):** first-round games are played at the higher seed's home field.

The browser engine (`web/src/scenarios.ts`) applies these only when the published scenario packet carries
`title_games` and `selection_rules`.

## How the check proves attribution

1. **Exact comparison of everything else.** Every other captured value must equal the frozen V6 capture exactly:
   - favorites, rankings, profile and program metrics;
   - matchup probabilities, verified scores, research tables and the tracked ledger;
   - the scenario pick and the exact reset.
2. **Exact match with the amendment inputs removed.** The current build runs the same pick a second time with only
   `title_games` and `selection_rules` removed from the same packet. That result must equal the frozen V6 scenario
   result **exactly**, so the engine is otherwise unchanged.
3. **A difference must be backed by the amendment inputs.** A difference with the published packet is accepted only
   when the packet carries those amendment inputs. Each such difference is recorded in
   `polish-evidence/behavior-parity.json` (`authorized_amendment_differences`).

No tolerance was added. No check was skipped, and no baseline was regenerated.

## Recorded example (data of 2026-12-04)

The test picks Navy to beat Army (Dec 12).

| Build | No. 12 seed | Liberty's title odds (last column) |
| --- | --- | --- |
| Frozen V6 rules | BYU, 64.7% | — |
| Approved 2026 rules | Liberty, 80.5% (the group-of-five champion bid) | 79.8% |

Other teams' title odds move with the different field, for example Indiana 64.7% → 75.6%.

## Saved-team postseason status (owner correction, 2026-12-07, #164)

The released Home names a saved team's next **regular-season** game and says "No upcoming game listed" otherwise.
After the owner's Selection Sunday usability correction, a saved team with no regular-season game names its published
postseason status instead: its CFP or bowl game, a first-round bye, its official seed, or "Not in the CFP field".

`web/tests/editorial-polish.mjs` keeps every saved-team row identical except in this one case:

- The released row must read "No upcoming game listed" and "Forecast unavailable".
- The team name, rank and record must be identical.
- The new line must be one of the postseason wordings. A week ("W15 · …") is not allowed.

Each such row is recorded in `polish-evidence/behavior-parity.json` (`authorized_postseason_status_rows`). Regular-season
rows must still match exactly. No other metric, table, probability or behaviour comparison changed.

## Official seed line on the Home CFP card (owner decision, 2026-12-09, Option A)

On the Featured Matchups card for a CFP game or first-round bye, each official seed ("No. 10") is its own compact gold
line above the team name on phones (under 768px); wider screens keep it inline ("No. 10 Texas Tech"). The approved
first-card team-name size is unchanged, so names like "Texas Tech" stay on one line and Home stays within two phone
screens (`editorial-polish.mjs`: 1669px at 375px, limit 1688px, unchanged). The card's text, seeds, forecast and
behaviour are identical; only the line break differs. Pinned by `.github/release-manifests/cfp-provider-round-labels.json`.

## Research insight in Program Spotlight (owner direction, 2026-12-14)

Program Spotlight carries one reviewed research insight from `research-knowledge.json` at every width: one truncated line
on tablet and desktop, a 44px touch target of at most two lines on phones. On phones the spotlight's archive note runs on
after the win-rate sentence to make room. The Data Freshness Warning is one visible line with its explanation on demand.
Phone Home measures 1556px at 375px with research and no favorites, and 1684px in the worst measured case (stale data,
three favorites), against the 1688px limit. No data, forecast or calculation changes. Pinned by
`.github/release-manifests/research-knowledge-publication.json`.

## Postseason results in the Team Profile record (owner direction, issue #230, 2026-12-22)

The Teams profile Record tile adds published bowl and CFP finals to the season record and states them separately, for example `11–3 (postseason 0–1)`. The parity check accepts a difference in that tile only when removing the stated postseason wins and losses gives exactly the record the released build showed. Every other profile metric stays identical. Each accepted difference is written to `behavior-parity.json` as `authorized_postseason_records`.
