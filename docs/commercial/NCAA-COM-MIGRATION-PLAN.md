# Commercial data permissions: NCAA.com migration plan (blocker B1)

**Status: plan, awaiting the owner's decision between option B (stop automated use) and option C (ask for permission).**
The options are set out in `docs/knowledge/NCAA-COM-USAGE-REVIEW.md`.
- **Timing:** this needs deciding before ads are activated. The site is noncommercial until then.
- **Why it isn't done now:** switching NCAA.com off during the postseason would cut live operations. It is also a
  source-restriction change, which needs owner approval.

## Why it blocks advertising
NCAA.com's Terms of Service (updated Feb 21, 2023; read Dec 8, 2026) prohibit using NCAA Content for commercial
purposes. Ads would make the site commercial.

## Every place the site uses NCAA.com (inventory, 2026-12-28)
| Use | Code | Published? | Replacement under option B | Operational effect |
|---|---|---|---|---|
| AP Top 25, authoritative publisher | `poll_sources.SOURCES['ap']` (`ncaa_ap`); `event_watcher` reads it every 2 min on poll day | Yes: `poll-snapshot.json` names NCAA.com | College Poll Archive (already the confirming source), reconciled with CFBD's rankings endpoint | AP ranks may publish later on poll day. Measure the delay in the latency ledger first |
| CFP rankings, confirming publisher | `poll_sources.SOURCES['cfp']` (`ncaa_cfp`) | Yes: named as the confirming publisher | The committee's official release stays authoritative; CFBD becomes the independent confirmation | A release stays "confirmation pending" longer |
| CFP bracket, secondary | `cfp_selections.SOURCES` (`NCAA_BRACKET`) | Cited in `season-report.json` | The official CFP bracket only, with CFBD postseason games as the cross-check | No recovery source if collegefootballplayoff.com is down |
| Labels and policy text | `poll_refresh.AP_SOURCE`, `cfp_publish` messages, `poll_sources.POLICY` | Yes | Reword to name the new publishers | None |
| Citations (links plus our own words) | `cfp.py` format article; `playoff_paths` group-bid note | A link only | Keep as citations, or cite the CFP's own protocol page once it is readable | None |
| AI research source suggestion | `ai_research.py` prompt | No | Remove NCAA.com from the suggested-source list | None |

**Not NCAA.com:**
- `v5_ncaa_schedule_acquire` reads sportsdataverse's GitHub release of stats.ncaa.org data. Its terms are a separate
  review item and belong under R1.
- Existing archives stay immutable. Records already published with NCAA.com provenance remain as historical records.

## Implementation (option B)
1. **Gate the adapters:** add an `NCAA_COM_AUTHORIZED` gate to the NCAA.com adapters, matching the existing
   `CBS_POLLS_AUTHORIZED` pattern. No workflow sets it, and a test checks that.
2. **Update the tests:**
   - existing NCAA.com-path tests run with the gate set, so they keep passing unchanged;
   - new tests cover the ungated default for AP (College Poll Archive primary, then CFBD reconciliation), CFP (CFBD
     confirmation) and the bracket (official only).
3. **Reword:** change the published labels and policy text.
4. **Run in parallel first:** for at least one regular-season poll cycle, ahead of the 2027 season, record how long AP
   and CFP releases take to publish without NCAA.com before switching over.
5. **Reversible:** setting `NCAA_COM_AUTHORIZED=true`, after written permission under option C, restores the current
   behaviour.

## Owner decision
- **B:** remove NCAA.com from automated use, as above.
- **C:** request written permission through NCAA.com's Contact Us page. Nothing is drafted or sent without approval.
