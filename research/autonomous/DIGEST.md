# Autonomous research digest

Generated 2026-12-14 08:14 UTC by research/autonomous/governance/cycle.py. Researcher findings are not independent knowledge until another session reviews them.

## Findings

| Cycle | Pillar | Question | Verdict | Status |
|---|---|---|---|---|
| C-20261214T0812Z-Q-008 | history | How did Texas Tech's 31-28 regular-season win over Alabama in 2019 shape its later passing identity? | rejected | researcher_finding |
| C-20261214T0414Z-Q-002 | coaching | Is the year-1 offensive decline after a head-coach change explained by lower returning production rather than  | contradicted | independently_reviewed |
| C-20261214T0202Z-Q-001 | teams | Is a team's close-game run-share preference stable from one season to the next when the head coach is unchange | mixed | reviewed_with_qualifications |

## Summaries

- **C-20261214T0812Z-Q-008** (rejected, researcher_finding): Rejected at grounding: the master catalog holds no 2019 Texas Tech-Alabama game, and none in any season 2016-2026. Texas Tech's retained 2019 schedule is 12 regular-season games (4-8; opponents Montana State through Texas) and Alabama's 13 games do not include Texas Tech. The question's premise is false; nothing about its consequences was investigated.
- **C-20261214T0414Z-Q-002** (contradicted, independently_reviewed): New head coaches do inherit less returning production (52.8% vs 59.7% of prior offensive PPA, gap -6.9 pp, CI -10.2 to -3.6), and returning production matters (+0.20 ppd percentile per point). But it accounts for only about a fifth of the year-1 offensive decline: the change coefficient moves from -7.0 to -5.6 percentile points (CI -9.7 to -1.4), 80% of the decline remaining (CI 45-92%). The preregistered rule gives contradicted: returning production does not explain the decline. The conclusion is fragile: dropping 2020-21 target seasons (post-hoc) leaves -4.2 (CI -8.9 to +0.3), still ~70% of the decline but no longer distinguishable from zero, and returning production can itself be lowered by a coaching change, so part of what it absorbs may be a coaching effect.
- **C-20261214T0202Z-Q-001** (mixed, reviewed_with_qualifications): Under an unchanged head coach, close-game run share is persistent between teams (r = 0.66, 534 pairs, 2016-24), but about 63% of a team's season-to-season change in it is what sampling noise from ~5 close games would produce (expected noise SD of a change 6.3 pp vs observed 8.0 pp). Full-season run share predicts next season's close-game share slightly better (0.70 vs 0.66). Preregistered rule gives mixed: preference is a real, durable team trait, but single-season close-game percentiles and their year-to-year moves are mostly noise; a change under ~2 noise SDs (about 11-15 pp with 3-6 close games) should not be read as an identity shift. Texas Tech (+8.6 pp, 1.4 SD) and Iowa (-14.8 pp, 1.9 SD) 2024->2026 close-game moves are each below that bar on close games alone, though both are matched by full-season moves in the same direction.

## Research allocation

coaching: 1, history: 1, teams: 1

## Corrections and quarantine

- none

## Unresolved questions

- Whether a game-state model with possession-level margins (no play-by-play held) would reduce the noise share is [U].
- Q-001 cannot test 2025->2026 stability because 2025 game-level results are reserved; the newest same-coach pair here is 2023->2024.
- Whether quarterback continuity specifically (rather than total returning PPA) explains more of the decline is [U]; returning-<season> files hold percentPassingPPA, untested here.
- Whether the post-hoc fragility (2020-21) reflects a real era effect or sampling noise is [U]; 2025-2026 tenure starts cannot be used until 2025 is released from reservation and 2026 returning production is acquired.
- If the submitter meant a different game (another opponent, season or a non-retained exhibition), it would need a new, grounded question.

## Queue (top 8)

- Q-004 [coaching, open]: Do the lasting-cohort tenure gains exceed what selection on early noise alone would produce (a survivorship simulation)?
- Q-009 [schemes, open]: What are the play-calling tendencies of Iowa's 2026 offensive coordinator Marcus Delaney on third down?
- Q-010 [economics, open]: Which European soccer clubs had the highest wage bills in 2025?
- Q-003 [personnel, open]: Why does defensive run quality barely change when the head coach changes: is it more closely tied to returning defensive
- Q-005 [schemes, open]: After a coaching change moves tempo sharply in year 1, does the new tempo persist in year 2, or partly revert?
- Q-007 [teams, open]: Was Iowa's 2026 fall in close-game run share a choice, or forced by game state and opponents?
- C-20261214T0202Z-Q-001-S2 [schemes, backlog]: Is season-to-season tempo (seconds per play) more or less noise-dominated than run share under an unchanged head coach?
- C-20261214T0202Z-Q-001-S1 [teams, backlog]: Does a shrinkage estimate of run-share identity (close-game share pulled toward full-season share by close-game count) p

## Escalations for the owner

None.
