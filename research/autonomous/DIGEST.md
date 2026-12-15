# Autonomous research digest

Generated 2026-12-15 12:13 UTC by research/autonomous/governance/cycle.py. Researcher findings are not independent knowledge until another session reviews them.

## Findings

| Cycle | Pillar | Question | Verdict | Status |
|---|---|---|---|---|
| C-20261215T1212Z-Q-001-S1 | teams | Does a shrinkage estimate of run-share identity (close-game share pulled toward full-season share by close-gam | inconclusive | researcher_finding |
| C-20261215T0810Z-Q-009-N1 | coaching | Who is Iowa's 2026 offensive coordinator, verified in an official document on a listed host (Iowa or opponent  | supported | independently_reviewed |
| C-20261215T0412Z-Q-007 | teams | Was Iowa's 2026 fall in close-game run share a choice, or forced by game state and opponents? | supported | researcher_finding |
| C-20261214T2013Z-Q-005 | schemes | After a coaching change moves tempo sharply in year 1, does the new tempo persist in year 2, or partly revert? | mixed | reviewed_with_qualifications |
| C-20261214T1610Z-Q-003 | personnel | Why does defensive run quality barely change when the head coach changes: is it more closely tied to returning | supported | reviewed_with_qualifications |
| C-20261214T1609Z-Q-010 | economics | Which European soccer clubs had the highest wage bills in 2025? | redirected | researcher_finding |
| C-20261214T1211Z-Q-009 | schemes | What are the play-calling tendencies of Iowa's 2026 offensive coordinator Marcus Delaney on third down? | rejected | independently_reviewed |
| C-20261214T0815Z-Q-004 | coaching | Do the lasting-cohort tenure gains exceed what selection on early noise alone would produce (a survivorship si | supported | independently_reviewed |
| C-20261214T0812Z-Q-008 | history | How did Texas Tech's 31-28 regular-season win over Alabama in 2019 shape its later passing identity? | rejected | independently_reviewed |
| C-20261214T0414Z-Q-002 | coaching | Is the year-1 offensive decline after a head-coach change explained by lower returning production rather than  | contradicted | independently_reviewed |
| C-20261214T0202Z-Q-001 | teams | Is a team's close-game run-share preference stable from one season to the next when the head coach is unchange | mixed | reviewed_with_qualifications |

## Summaries

- **C-20261215T1212Z-Q-001-S1** (inconclusive, researcher_finding): Close-game run share adds almost nothing to full-season run share as an identity measure. Under the preregistered estimate, the team-specific gap between close-game and full-season share was no larger than noise, so the shrinkage estimate put under 1% weight on close games and predicted exactly as well as the full-season share (r 0.701 vs 0.701; close-game share alone 0.663). The preregistered noise term was too large because close games are part of the full season. Corrected post hoc, a small real gap remains (SD about 1.7 pp) and the shrinkage weight on close games is 9-18% at 3-7 close games, but prediction still improves by only +0.001 in r (CI -0.002 to +0.005). The preregistered rule gives inconclusive; the practical reading is to use full-season run share, lightly adjusted at most.
- **C-20261215T0810Z-Q-009-N1** (supported, independently_reviewed): Tim Lester is Iowa's offensive coordinator in the 2026 season. The University of Minnesota's official game notes for the Oct. 24, 2026 Minnesota-Iowa game (Minnesota won 13-10, catalog-confirmed) refer to "Iowa offensive coordinator Tim Lester" and say he was Western Michigan's head coach in 2020-21, having taken over there in 2017. "Delaney" appears nowhere in the 650 KB of extracted text. This positively confirms that the Q-009 premise (Marcus Delaney as Iowa's coordinator) was false. How many seasons Lester has held the role was not stated in the document and remains unverified.
- **C-20261215T0412Z-Q-007** (supported, researcher_finding): Iowa's 2026 drop in run share was not forced by game state or opponents. In 2026 Iowa's margins and opponents would have predicted slightly more running than in 2024 (+2.4 pp), yet Iowa ran 10.0 pp less over its 11 regular-season FBS games (62.0% to 52.0%). Beyond the league-wide expectation, Iowa went from +10.8 pp (8th most run-heavy of 134) to -1.6 pp (78th of 138), a change of -12.4 pp (CI -19.3 to -5.8). The same drop appears in close games (-16.0, 3 games each, descriptive) and in games Iowa led by more than 8 (-12.8). 'Choice' here means not explained by final margin or opponent defence; whether it came from a new offensive coordinator, the quarterback or another cause is not identified.
- **C-20261214T2013Z-Q-005** (mixed, reviewed_with_qualifications): Sharp first-year tempo changes under a new head coach mostly last into year 2, but no more than equally sharp tempo swings under a continuing coach. The preregistered coefficient puts the retained share at about half (0.50, CI 0.31-0.67), so the rule gives mixed. That coefficient splits the reversion with the prior-level term (they correlate -0.86); taken together, the model implies about 76% of a new staff's year-1 move remains in year 2 (CI 63-87%, post-hoc), against 70% (61-80%) for same-coach swings. The new-coach advantage (+0.06, CI -0.16 to +0.28) is not distinguishable from zero. 88% of new staffs' sharp moves keep the same direction in year 2.
- **C-20261214T1610Z-Q-003** (supported, reviewed_with_qualifications): Run defense keeps its rank through a head-coach change as well as it does without one (lag-1 r 0.40 after a change vs 0.37 under continuity; difference -0.03, CI -0.17 to +0.09), while tempo (0.17 vs 0.63) and pass defense (0.28 vs 0.47) lose persistence, so the method can detect staff effects. Four-class blue-chip share explains about three times as much next-season run-defense variance as the change indicator (dR2 0.045 vs 0.015; +0.34 percentile per blue-chip point, CI 0.25-0.43); whole-roster retention adds nothing. Preregistered verdict: supported. One qualification: a change still lowers the year-1 run-defense level by about 8 percentile points (CI -12.4 to -3.4) after talent is controlled, so a new staff is a one-time level cost, not a reshuffle of who is good. Run-defense rank is also noisy in general (r about 0.37), which is why its absolute year-to-year movement looks the same with or without a change. Returning defensive production could not be tested [U].
- **C-20261214T1609Z-Q-010** (redirected, researcher_finding): Redirected: European soccer wage bills serve no institutional pillar. An admissible football question would be: "Do FBS programs' reported athletics or football expenses (official NCAA or institutional financial reports) predict their adjusted on-field strength beyond recruiting talent, 2016-2024?" (pillar: teams or competition). That version would need official financial documents, which are permitted sources, and is left for the owner or a later cycle to queue.
- **C-20261214T1211Z-Q-009** (rejected, independently_reviewed): Rejected at grounding: 'Marcus Delaney' is not in the master catalog as Iowa's 2026 offensive coordinator or in any role, and no document read this cycle confirms him. Search summaries (unopened, P) consistently name Tim Lester as Iowa's offensive coordinator for 2026, in his third season since 2024, and none mention Delaney. Two official bigten.org articles that would have verified the role returned 404, so Iowa's actual 2026 coordinator remains unverified here. Third-down tendencies were not investigated.
- **C-20261214T0815Z-Q-004** (supported, independently_reviewed): The lasting-cohort offensive gains are partly real and partly selection. Lasting tenures (54 of 96 starts, 2017-2021) reach +14.5 percentile points of points-per-drive excess in year 4; ordinary program trajectories weighted by the same survival selection reach only +4.3, leaving a gain of +10.2 (team-clustered CI 2.9 to 17.3), so selection explains about 30% (preregistered verdict: supported). Passing (+10.9) and rushing (+8.4) gains also exceed selection by year 4. In years 2-3, though, about 60% of the cohort's excess is what selection alone produces and the gains are not separable from it. A post-hoc check finds the cohort definition also selects on year 4 itself (coaches changed during year 4 are excluded): counting them lowers the ppd gain to +7.9 (CI 0.6 to 14.8) and rushing becomes indistinguishable from zero. Of the year-4 ppd excess under the published cohort definition (+14.5 here), about 30% (primary) to 45% (post-hoc, +7.9 remaining) is not a staff effect.
- **C-20261214T0812Z-Q-008** (rejected, independently_reviewed): Rejected at grounding: the master catalog holds no 2019 Texas Tech-Alabama game, and none in any season 2016-2026. Texas Tech's retained 2019 schedule is 12 regular-season games (4-8; opponents Montana State through Texas) and Alabama's 13 games do not include Texas Tech. The question's premise is false; nothing about its consequences was investigated.
- **C-20261214T0414Z-Q-002** (contradicted, independently_reviewed): New head coaches do inherit less returning production (52.8% vs 59.7% of prior offensive PPA, gap -6.9 pp, CI -10.2 to -3.6), and returning production matters (+0.20 ppd percentile per point). But it accounts for only about a fifth of the year-1 offensive decline: the change coefficient moves from -7.0 to -5.6 percentile points (CI -9.7 to -1.4), 80% of the decline remaining (CI 45-92%). The preregistered rule gives contradicted: returning production does not explain the decline. The conclusion is fragile: dropping 2020-21 target seasons (post-hoc) leaves -4.2 (CI -8.9 to +0.3), still ~70% of the decline but no longer distinguishable from zero, and returning production can itself be lowered by a coaching change, so part of what it absorbs may be a coaching effect.
- **C-20261214T0202Z-Q-001** (mixed, reviewed_with_qualifications): Under an unchanged head coach, close-game run share is persistent between teams (r = 0.66, 534 pairs, 2016-24), but about 63% of a team's season-to-season change in it is what sampling noise from ~5 close games would produce (expected noise SD of a change 6.3 pp vs observed 8.0 pp). Full-season run share predicts next season's close-game share slightly better (0.70 vs 0.66). Preregistered rule gives mixed: preference is a real, durable team trait, but single-season close-game percentiles and their year-to-year moves are mostly noise; a change under ~2 noise SDs (about 11-15 pp with 3-6 close games) should not be read as an identity shift. Texas Tech (+8.6 pp, 1.4 SD) and Iowa (-14.8 pp, 1.9 SD) 2024->2026 close-game moves are each below that bar on close games alone, though both are matched by full-season moves in the same direction.

## Research allocation

coaching: 3, economics: 1, history: 1, personnel: 1, schemes: 2, teams: 3

## Corrections and quarantine

- none

## Unresolved questions

- If the submitter meant a different game (another opponent, season or a non-retained exhibition), it would need a new, grounded question.
- Defensive selection: whether adding regular-season defensive quality to the survival model changes the gain is [U] (season_table yields offense only).
- Voluntary departures of successful coaches cannot be separated from firings without coach identities [U].
- Iowa's 2026 offensive coordinator is [U] at V level; a working official document (Iowa or opponent game notes on s3 sidearm, or a bigten.org page) would settle it.
- Whether official school athletics sites (e.g. hawkeyesports.com) may be cited as V is an owner question (escalated).
- Whether to queue the admissible football-spending question is left open; it is not added here to keep secondary questions for investigated items.
- Returning defensive production and defensive-coordinator continuity are not held; whether either explains run-defense persistence better than blue-chip share is [U].
- Whether the -8 year-1 run-defense level cost recovers in year 2 under the same staff was not tested here.
- Whether year-3 tempo holds the year-2 level for new staffs is [U] (needs year 3 <= 2024; untested).
- How much of the continuing-coach swings are coordinator changes is [U].
- The cause of Iowa's shift (offensive coordinator, quarterback, line personnel) is [U]; Iowa's 2026 offensive coordinator remains unverified at V level.
- Whether the shift persists in Iowa's 2026 CFP game is for evaluation only (R-POST), after the game.
- Iowa is not in the institution directory: bigten.org returned an advertising interstitial on every route tried (3 requests), so no official conference page linking hawkeyesports.com to Iowa was read.
- Lester's start year as Iowa coordinator (reported 2024 at P level) is not verified.
- Whether game-state-adjusted all-game run share (as in Q-007) predicts next-season close-game share better than raw full-season share is [U].

## Queue (top 8)

- C-20261214T0202Z-Q-001-S2 [schemes, backlog]: Is season-to-season tempo (seconds per play) more or less noise-dominated than run share under an unchanged head coach?
- C-20261214T0414Z-Q-002-S1 [coaching, backlog]: Does returning passing production (quarterback continuity, percentPassingPPA) explain more of the first-year offensive d
- C-20261214T0815Z-Q-004-S1 [coaching, backlog]: Does adding regular-season defensive performance (points per drive allowed, opponent-adjusted) to the survival model red
- C-20261214T0815Z-Q-004-S2 [coaching, backlog]: Is the installation-horizon correlation between year-1 and year-3 offensive excess (r = 0.40) larger than ordinary progr
- C-20261214T1610Z-Q-003-S1 [coaching, backlog]: Does the first-year run-defense level cost after a head-coach change (about -8 percentile points beyond talent) recover 
- C-20261214T1610Z-Q-003-S2 [personnel, backlog]: Is defensive blue-chip share (defensive recruits only, from the retained recruiting classes) a stronger predictor of run
- C-20261214T0414Z-Q-002-S2 [coaching, backlog]: Is the first-year offensive decline larger when the prior season ended with an in-season firing or interim coach than af
- C-20261214T2013Z-Q-005-S1 [schemes, backlog]: Under a continuing head coach, are sharp season-to-season tempo swings concentrated in seasons with a new offensive coor

## Escalations for the owner

See ESCALATIONS.md.
