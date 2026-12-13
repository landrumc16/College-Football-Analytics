# Comprehensive matchup intelligence — permanent institutional objective

Adopted 2026-12-13 by owner directive ("PERMANENT INSTITUTIONAL DIRECTIVE — COMPREHENSIVE MATCHUP INTELLIGENCE").
This is a standing objective, not a development pass. It authorizes no foundational reconstruction, architectural
investigation or major development project. Work under it proceeds through ordinary research and operations, with
the existing owner approvals for merges, sources, expenses and any prediction-methodology change.

## Objective

Understand every FBS program well enough that any two schools, scheduled or not, can be evaluated against each
other with the highest confidence the evidence supports. A complete matchup analysis explains:

- who should win;
- the expected score and margin;
- how the winner most likely wins, and how the game most likely unfolds;
- which personnel, positional and schematic matchups decide it;
- how each staff is likely to approach and adjust;
- what could produce a different outcome.

The expected score is the culmination of the analysis, not the whole of it. Demonstrated capability is kept separate
from assumption, reputation and incomplete information. Certainty is never claimed where evidence is incomplete.

## Where the institution stands (assessed 2026-12-13 against the code on `main`)

| Element of the objective | What exists today | Evidence class | Gap |
|---|---|---|---|
| Who wins, any two FBS schools | Compare & What If: win probability and margin for any rated pair, home or neutral (`web/src/hypothetical.ts`, incumbent ratings) | Production model, published accuracy record | None for the outcome itself; calibration on non-scheduled pairs is untestable by definition |
| Expected score | Standard and Momentum projected points for scheduled games (`dual_publish.py`); score MAE tracked (`dual_evaluation.py`) | Challenger models, evaluated | No expected score for hypothetical pairs; the incumbent publishes a margin only |
| Unit matchups (offense vs defense) | Rank-based unit edges with uncertainty ranges (`team_outlook.matchup`); Matchup Intelligence table (adjusted EPA, strength, recent level, schedule) | Descriptive, published | Edges are not translated into "how the game is won"; no evidence yet that edges add predictive value beyond ratings |
| Game progression | None | — | Play and drive data exist for 2026 via the v8 pipeline; no study of expected game script (pace, early-down success, explosiveness, field position) |
| Personnel and position matchups | Team-level talent, transfer and returning-production coverage (`v34_talent_matchups.py`, research only) | Descriptive | No player-level evaluation; person-level acquisition is deferred by owner decision (F-05) |
| Schemes and coaching | Scheme and coaching-continuity diagnostics exist as code (`v34_scheme_*`, `v34_coaching_matchup.py`) but are not run by any workflow and have no published data; coaching-tree knowledge in the library | Research code, dormant | Scheme tendencies need an approved tactical evidence source; footage is blocked (G-01) |
| Special teams, situational, discipline | Special-teams team stats and plays acquired (2014–2025); situational metrics in the V8 Offense & Defense view | Descriptive | Not yet connected to matchup explanations |
| Recruiting and development | Team-level talent aggregates; blue-chip and development studies; program draft aggregates (descriptive only) | Research, published studies | Individual development cannot be inferred from aggregates; see RA-12 |
| Learning from every game | Forecasts archived before kickoff; scored against finals (`model_accountability.py`) | Accountability record | Scoring covers outcomes and margins only, not whether the anticipated decisive matchups or game script occurred |
| Fan experience | Compare & What If, team profiles, Matchup Intelligence, Structured Football Analyst | Published | No single any-two-schools analysis that combines outcome, score, decisive matchups and caveats |

## Research priorities (ordinary institutional research, in order)

Each item reuses existing data and code. Each produces a study with a preregistered question, recorded null results
and no change to production forecasts without separate owner approval.

1. **Do unit edges explain outcomes beyond ratings?** Using archived pregame forecasts and finals (2014–2025
   retrospective, 2026 authentic), test whether `team_outlook.matchup` edges (for example a top-20 rushing offense
   against a bottom-40 run defense) predict margin residuals after the rating difference. This settles whether
   matchup-specific effects are measurable at team level or should be presented as description only.
2. **Style interactions.** Building on RA-10's havoc decomposition, test whether opponents with similar ratings but
   different profiles (pass-heavy vs run-heavy offense; havoc-generating vs bend-don't-break defense) produce
   different residuals, with effect sizes and intervals.
3. **Expected game progression.** From 2026 play and drive data, describe how margin develops by quarter relative
   to the pregame forecast, and whether pace and early-down success explain the difference between forecast and final.
4. **Learning from completed games.** Extend accountability from "was the margin right" to "did the anticipated
   unit edges show up in the box score". Keep original expectations unchanged; separate understanding errors from
   ordinary variance with an explicit noise band.
5. **Recruiting, development and draft outcomes (RA-12).** Measure what team-level data can support, and record the
   identity-linkage and permission limits that remain.

Items 1–2 can run now. Item 3 depends only on data already acquired for 2026. Items 4–5 build on 1–3. Expected scores
for hypothetical pairs, and any change to what Compare & What If shows, would be a product change needing owner
approval. Each would also need evidence from items 1–3 that the added content is accurate.

## Rules carried forward

- Unknown information stays unknown; a matchup explanation states what is not known.
- Descriptive diagnostics are never presented as forecast adjustments or betting edges.
- No restricted person-level acquisition, no paid sources, no footage or tactical sources without approval.
- The incumbent prediction methodology and frozen engine files stay unchanged; challengers need owner approval.

## Historical reconstruction and game context (owner directives, 2026-12-13)

Historical games are a permanent laboratory. These rules apply to all matchup research, historical and current:

- **Reconstruct blind, preserve first.**
  - A reconstructed pregame assessment uses only information dated before kickoff.
  - It is generated and committed, with a hash, before any outcome is read.
  - It is never rewritten afterwards. Post-game analysis quotes it and goes in a separate file.
- **Label provenance.**
  - Original archived forecasts (2026 onward, `data/pregame-2026-history.json`) are kept distinct from 2026-made
    reconstructions of earlier games.
  - Neither is presented as the other.
- **Select by rule.**
  - Samples come from seeded rules that use pregame information only.
  - Outcome-selected cases (large errors, upsets) are labelled as such and investigated alongside representative
    games, not instead of them.
  - Games are never excluded because they contradict a theory.
- **Use each validation set once.** New batches use new seeds and seasons, not the same games re-scored.
- **Classify discrepancies** as one of:
  1. incomplete football understanding;
  2. overlooked pregame circumstance;
  3. unexpected in-game development;
  4. incorrect assumption;
  5. ordinary variability.
- **Context is investigated, not assumed.**
  - Weather, venue, surface, travel, rest, injuries and crowd are each tested before they are treated as knowledge.
  - Their interaction with a team's personnel and scheme is not assumed equal across teams.
  - Missing context is recorded as unknown, never as normal conditions.
  - Scheduled travel is distinguished from verified travel, and forecast weather from observed weather.
- **Guard against bias:** survivorship, hindsight, selection, confirmation, outcome, recency, omitted-variable bias,
  and leakage. Where the analyst may already know a historical result, the pregame phase must be mechanical, and
  the post-reveal analysis is labelled as such.
- **Current state of the evidence and coverage:** `matchup/2026-12-13-historical-reconstruction-and-game-context.md`.
  - Scheduling and rest effects: inconclusive.
  - Average home edge: about 3 points beyond team strength.
  - Venue, travel, altitude, surface and weather: not yet held.

### Continued reconstruction research (2026-12-13)

Full results are in `docs/knowledge/matchup/2026-12-13-historical-reconstruction-and-game-context.md`, sections 6–10.

- **Calibration.** The blind reconstruction method is calibrated out of sample over 3,114 games: 69.5% of winners
  correct against 70.1% stated in 2022–2024 weeks 6–14.
  - Every stated-probability bin contains its stated value within the 95% interval.
  - This does not cover the postseason or early weeks.
- **Unit edges.** Aggregate unit edges predict which side wins a unit (55–69%, rising with the edge). They add no
  information about the margin beyond the rating gap.
  - The pilot's "coin flip" reading was a measurement artefact; correction K4 in that document explains it.
- **Turnovers.** Turnovers are essentially unpredictable from season rates. They account for a large share of big
  misses: a swing of 3 or more in 22% of misses, against 10% of other games.
- **Altitude: watch item, not established.** Low-elevation visitors at venues of 1,200 m or more under-performed by
  3–4 points in both periods. It fails the multiple-testing rule and needs confirmation on unseen games.
- **No forecast or methodology change.**
