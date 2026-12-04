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
