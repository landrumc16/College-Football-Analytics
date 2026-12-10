# DR-12 confirmatory challenger replication: pre-registered protocol

**Registered** 2026-12-10, at foundational closure. The owner's decision is "confirmatory research only; no promotion."
- This protocol fixes the test before any 2026 outcome is seen by it.
- Nothing here changes an engine, a published forecast or the methodology.

## Hypothesis

Adding recruiting talent and returning production to a prior-rating preseason baseline lowers early-season absolute margin error. This is Challenger B of `tenth_studies.preseason_challenger_experiment`.

## Fixed in advance

| Item | Fixed value |
|---|---|
| Models | Exactly the three in `tenth_studies.MODELS`: the baseline (prior rating), Challenger A (+ talent) and Challenger B (+ talent + returning production). No new features and no retuning |
| Training | Least squares on all seasons 2014–2025 only |
| Information cutoff | Before the 2026 kickoff: the 2025 final rating, the four signing classes through 2026, and 2026 off-season returning production |
| Test | 2026 FBS-vs-FBS games, weeks 1–4, margins clipped to ±45; home field taken from the earlier seasons |
| Primary measure | Paired mean of (baseline error − Challenger B error) per game, with a paired bootstrap 95% interval |
| Decision rule | **Confirmed** if the mean is > 0 and the interval excludes 0. **Not confirmed** otherwise. No other measure can change the verdict |
| Secondary measures (reported only) | Winner accuracy; final-rating RMSE; Challenger A |

## Inputs not yet in the research context

1. 2026 returning production. It is a permitted team-level aggregate that the bounded acquisition used for earlier seasons.
2. 2026 regular-season games, weeks 1–4. They are in production data but not yet in the research context.

The 2026 talent figures are already present.

## Running it

The run uses the existing function restricted to test season 2026, once both inputs are filed. Its result is filed as a study with epistemic class `analytical_conclusion` and status provisional, whichever way it turns out. A negative result is kept.

**Promotion is out of scope.** Any later promotion would need a separate owner approval after this replication.
