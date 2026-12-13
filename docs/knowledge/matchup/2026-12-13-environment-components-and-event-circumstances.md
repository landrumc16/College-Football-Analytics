# Environment components, event circumstances and altitude: continued operations (2026-12-13)

This document continues `2026-12-13-historical-reconstruction-and-game-context.md`.

**Owner directive:** "Historical Football Intelligence — Continued Operations".

**Branch:** `research/historical-intelligence-continued-20261213`. It starts from PR #214's head `d61a9d9c`, which is
held unchanged for approval.

**Not changed:** no forecast, methodology or production change. No CFBD calls. No expenses.

## 1. Source review of PRs #213 and #214 (Priority 1)

**Excluded hosts:** none remain in either PR. CBS Sports was removed from #214 by correction K1.

**Unregistered hosts.** Neither PR adds a host to the register, and both cite hosts the register does not list.

| PR | Unregistered hosts | Nature of the citations |
|---|---|---|
| #213 (CFP pregame) | 12 news hosts, 15 citations: si.com (6), abcnews, bleacherreport, clutchpoints, deadspin, deseret (2), fox4news, roundtable.io, ajc, ksl, timesfreepress | All [P] background facts: coordinators, quotes, reported statistics |
| #214 | 5 official athletics sites: theamerican.org, appstatesports.com, calbears.com, txst.com, southernmiss.com | URL references; facts written independently; no text reproduced |

Wikipedia is approved; no others are. In every case only the URL is cited and the facts are written independently,
with no text reproduced. Pages were read through search summaries, never fetched.

**Inconsistency to resolve.** In #214, correction K1 treated citations to unregistered news hosts as errors and
replaced them. The #213 archive cites unregistered news hosts in the same way.
- I have not edited #213. It is the pregame archive, and the first kickoff is 2026-12-19.
- **Owner decision needed.** Either:
  - (a) accept URL-reference citations from unregistered, non-excluded hosts, with facts restated, as permitted
    pending librarian review; or
  - (b) require replacement with official or approved sources before merge.

  Under (b), #213 would need a pre-kickoff citation-only commit, and #214's official-site citations would need
  librarian registration.

## 2. Contextual knowledge acquisition (Priority 2)

| Item | Result |
|---|---|
| **Verified stadium elevations** (Wikipedia, approved host; search summaries) | LaVell Edwards (BYU) about 1,417 m. **Sun Bowl (UTEP) about 1,190 m**: below the 1,200 m threshold its NOAA proxy (1,202 m) had placed it above. War Memorial (Wyoming) ~2,200 m; Falcon (Air Force) ~2,018 m; Canvas (Colorado State) ~1,582 m; University Stadium (New Mexico) ~1,554 m; Maverik (Utah State) ~1,436 m; Mackay (Nevada) ~1,405 m. Utah was not found |
| Effect of the UTEP correction on altitude | **None material.** Excluding UTEP: development −2.9 (87 games), validation −4.4 (75), 2026 −5.6 (18). Reported as a sensitivity; the preregistered classification is unchanged |
| Playing surfaces | The approved Wikipedia FBS stadium list holds current surfaces, but it cannot be fetched here, and search summaries cannot reliably give 137 rows. Historical surface changes need dated sources. **Still unknown** |
| Neutral-site locations | Not held. CFBD `/games` carries a venue per game, but re-pulling it costs about one call per season, plus `/venues`: a planned use of the post-reset quota within the reserve. **Unknown until then** |
| Weather observations | NOAA ISD-Lite 2016 to Aug 2025, and NOAA GHCNh for 2025 (case venues). **Archived forecasts: none permitted and reachable; unknown** |
| Coaching identities and histories | CFBD `/coaches` (one call, post-reset). Official sites are not reachable. **Unknown until then** |
| Schemes and personnel availability | Public game accounts only, case by case. Person-level availability data is not acquired, by rule |

## 3. Environmental components (Priority 3)

- **Preregistered** at `38aa7960`, before analysis. Results are in `environment-components-results.json`.
- **Weather:** observed conditions, 2016–2024 (2025 unknown). Development 2016–2020; validation 2021–2024.
- **Verdict rule:** BH within each family. Every test is **inconclusive**, which is not evidence of no effect.

| Test | Development | Validation (95% CI) | Reading |
|---|---|---|---|
| W1 wind → total points (per m/s) | −0.44 | −0.37 (−0.71, −0.01), p = 0.034 | **Same sign twice.** Below the 0.5 threshold; fails BH. A small real effect is plausible |
| W2 wind → dropback success (per m/s) | −0.0033 | −0.0020 (−0.0038, −0.0002), p = 0.033 | Same sign twice; small |
| W3 strong wind × pass-oriented offense | −0.002 | +0.021 (−0.008, 0.049) | No sign that pass-heavy teams suffer more |
| W4 precipitation → turnovers per drive | +0.013 | +0.001 (−0.022, 0.023) | No link found |
| W5 cold × warm-climate visitor | −4.7 | −0.9 (−11.6, 11.1) | Very imprecise |
| W6 heat × cool-climate visitor | +0.6 | +4.6 (−2.7, 12.2) | Imprecise; the opposite of the prediction |
| R1 closed roof vs benign open air (total points) | +2.6 | +0.7 (−3.3, 4.6) | No roof effect shown (98 roof games) |
| Surface | — | — | Untestable |

**The football reading.**
- Wind is the only component with a consistent sign. It lowers scoring and passing efficiency modestly for both
  teams.
- There is no evidence that it hurts pass-oriented offenses more than run-oriented ones.
- Rain, cold and heat effects, if real, are too small or too variable to see in these samples.

## 4. Altitude: promising, unconfirmed (preserved hypothesis)

| Evidence | Estimate (visitor points vs expectation) | Independence |
|---|---|---|
| 2016–2021 | −3.1 (106 games) | Development |
| 2022–2025 | −3.8 (88), p = 0.038, fails BH | Validation, where the pattern was first noticed |
| **2026 (never used before)** | **−5.2 (20 games), 95% CI −10.7 to +1.5** | **Independent; preregistered as direction-only** |
| Acclimatized visitors (≥ 1,200 m) at the same venues, 2016–2025 | +1.0 (128) | Post-hoc contrast, same seasons |
| A2: late-game success fade of low-elevation visitors at altitude | dev −0.027; val −0.019 (−0.081, 0.045) | Mechanism; same games |
| A3: visitor plays below its own norm at altitude | dev −2.7; val −0.7 (−3.3, 2.2) | Mechanism; same games |

**Status.** Every estimate points the same way, but none is conclusive and the mechanism signals are weak.
- The 2027 season is reserved for a properly powered confirmation, stated in advance.
- Venue-level heterogeneity is real and unexplained. BYU shows 0.0 over 23 games, for example.
- The hypothesis is preserved as promising but unconfirmed. No adjustment is applied.

## 5. Circumstances of decisive events (Priority 4)

**At scale** (family E, box-score level). No circumstance tested explains sacks or turnovers beyond each team's
season rates:
- **E1, rest ≤ 6 days → sacks:** validation +0.005 (−0.003, 0.013).
- **E2, previous heavy game → sacks:** −0.001.
- **E3, short rest → turnovers:** −0.004.
- **E4, weak protection against a strong rush:** offenses with weak protection did *better* than the additive
  expectation (+0.012, p = 0.10), the opposite of compounding. The additive expectation already captures the
  mismatch, and if anything over-penalises it.

**Fatigue proxies and precipitation do not account for turnover surges.** What remains is execution, personnel and
game state, none of which the box score holds.

**Case updates** (official school pages via search summaries; unregistered hosts, flagged as in section 1)

| Case | New evidence | Grade |
|---|---|---|
| **Cal at Stanford** (3 lost fumbles) | The fumbles came from three different ball-carriers: a quarterback, a running back and a receiver. At least one was forced by a Stanford defender ([Cal postgame notes](https://calbears.com/news/2025/11/22/football-postgame-notes-stanford-31-california-10.aspx)) | **Documented:** the fumbles and their returns caused the margin. **Plausible:** independent events, not one ball-security weakness (three different players). **Unresolved:** why they happened together |
| **UTEP at Delaware** (6 turnovers) | Five interceptions and one fumble; UTEP's recap says the giveaways led to 17 Delaware points. Separately, Delaware scored 17 unanswered points in the second quarter ([UTEP recap](https://utepminers.com/news/2025/11/29/football-delaware-downs-utep-in-high-scoring-season-finale-61-31.aspx); [Delaware recap](https://bluehens.com/news/2025/11/29/football-scores-most-points-since-2000-in-61-31-win-over-utep-to-earn-sixth-victory-of-first-fbs-season)) | **Documented:** turnovers produced 17 points. **Plausible:** a 1st-percentile passing offense, trailing and throwing more, produces interceptions (W1/W2 show no weather role; the game was dry). **Unresolved:** decision-making against coverage; personnel not held |
| **FSU at Clemson** (6 sacks) | Clemson's season-high six sacks, reported as all in the second half ([Clemson](https://clemsontigers.com/?p=805674); [FSU recap](https://seminoles.com/news/2025/11/8/football-florida-state-falls-on-the-road-to-clemson)) | **Plausible:** a second-half game state (FSU trailing, obvious passing downs) concentrated the pressure. **Unresolved:** whether line personnel changed. No public information was found, so this stays unknown, not "no injuries" |

## 6. Integrity (Priority 5)

- **Sample ledger:** `research/v10/SAMPLE-LEDGER.md`.
  - It records what each sample informed. 2026 is now marked *used* for the altitude replication.
  - It reserves 2027 for confirmation, and the ~466 untouched 2025 week 6–14 games for the next reconstruction
    validation.
- **Information timing:** weather observations and attendance are post-kickoff. Studies that use them are labelled
  explanatory. The CFP environment addendum uses only pregame-knowable items and climatology.

## 7. Current intelligence (Priority 6)

`2026-12-13-cfp-first-round-environment-addendum.md` applies these findings to the four first-round games before
kickoff:
- altitude for Indiana at BYU, with the venue caveat;
- small wind effects on totals;
- rest, travel, time zone and climatology for all four games.

It fixes post-game checks in advance. The archived assessments in PR #213 are unchanged, and evaluation follows the
games (December 19–20).
