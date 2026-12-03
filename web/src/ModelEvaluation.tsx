import { StatExplain, Takeaway } from './StatExplain'
import { titleCase } from './titleCase'
import { usePublished } from './usePublished'

// V10 continuous evaluation (v10-model-accountability.json). Evidence only: it never changes a forecast.
type Score = { games: number; winner_accuracy?: number; brier?: number; log_loss?: number; margin_mae?: number; calibration_slope?: number | null; calibration_intercept?: number | null; home_margin_bias?: number; favorite_margin_bias?: number }
type Diff = { mean_difference: number; ci95: [number, number]; games: number; excludes_zero: boolean; games_needed_at_this_effect: number | null } | null
type Segment = { segment: string; value: string; games: number; winner_accuracy?: number; brier?: number; brier_vs_overall?: number; note?: string }
type Packet = {
  schema_version: number; outcomes_as_of: string
  incumbent_baseline: Score & { eligible_completed_games: number; forecast_coverage: number | null; segments: Segment[] }
  model_comparison: { status: string; common_games: number; models: Record<string, Score>; differences_vs_official: Record<string, { brier: Diff; log_loss: Diff; winner_accuracy: Diff }>
    as_retained?: { common_games: number; information_matched_games: number; snapshot_gap_hours: { median: number | null; max: number | null }; models: Record<string, Score>; differences_vs_official: Record<string, { brier: Diff }> } }
  coverage_reconciliation?: { retained_official_forecasts: number; forecasts_by_outcome: Record<string, number>; eligible_completed_games: number; evaluated: number; eligible_without_evaluation: Record<string, number>; ledger_began: string | null }
  drift: { incumbent: { drift_detected: boolean; alarms: { at: string; direction: string }[]; h: number; k: number }; weekly: { week: number; games: number; brier: number; expected_brier_if_calibrated: number }[] }
  recommendation: { decision: string; reasons: string[]; production_change: string; rules: { minimum_common_games: number } }
  limitations: string[]
}
const n = (v: number | null | undefined, d = 3) => v == null || !Number.isFinite(v) ? 'Unavailable' : v.toFixed(d)
const pct = (v: number | undefined) => v == null ? 'Unavailable' : `${(v * 100).toFixed(1)}%`
const signed = (v: number, d = 4) => `${v > 0 ? '+' : ''}${v.toFixed(d)}`
const decisions: Record<string, string> = {
  no_change: 'No change: the evidence does not support replacing the Official model.',
  investigate: 'Keep the Official model and investigate: the monitoring rules found something to review. No model change is made.',
  owner_review: 'Evidence favors a challenger on the pre-registered rules. Any change still requires the owner’s approval.',
}
const valid = (p: Packet) => p?.schema_version === 1 && !!p.incumbent_baseline && !!p.model_comparison && !!p.recommendation

export default function ModelEvaluation() {
  const [data, failed] = usePublished<Packet>('v10-model-accountability.json', valid)
  if (!data) return failed ? <p role="status">Continuous evaluation is not published; no additional accuracy is inferred.</p> : null
  const b = data.incumbent_baseline, c = data.model_comparison, drift = data.drift.incumbent
  return <details className="stat-explain model-evaluation"><summary>Continuous Evaluation · Baseline, Comparison and Drift</summary><div className="stat-explain-body">
    <Takeaway>{decisions[data.recommendation.decision] ?? data.recommendation.decision}</Takeaway>
    <p><small>Outcomes through {data.outcomes_as_of ? new Date(data.outcomes_as_of).toLocaleString('en-US', { month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit', timeZoneName: 'short' }) : 'unknown'}. Provisional finals in Game Results are scored after official confirmation.</small></p>
    <div className="table-wrap" tabIndex={0} role="region" aria-label="Official Model Baseline"><table><caption>Official Model · Every Authentic Pregame Forecast</caption><thead><tr><th>Measure</th><th>Value</th></tr></thead><tbody>
      <tr><th scope="row">Games Scored</th><td>{b.games} of {b.eligible_completed_games}</td></tr>
      <tr><th scope="row">Correct Winners</th><td>{pct(b.winner_accuracy)}</td></tr>
      <tr><th scope="row">Brier Score</th><td>{n(b.brier, 4)}</td></tr>
      <tr><th scope="row">Log Loss</th><td>{n(b.log_loss, 4)}</td></tr>
      <tr><th scope="row">Margin Error (Points)</th><td>{n(b.margin_mae, 1)}</td></tr>
      <tr><th scope="row">Calibration Slope</th><td>{n(b.calibration_slope, 2)}</td></tr>
      <tr><th scope="row">Home Margin Bias (Points)</th><td>{b.home_margin_bias == null ? 'Unavailable' : signed(b.home_margin_bias, 1)}</td></tr>
    </tbody></table></div>
    <StatExplain label="How to Read the Baseline"><p>Every Official forecast recorded before kickoff for a completed FBS-versus-FBS game is scored, the same population as the tracked-season results. Lower Brier, log loss and margin error are better. A calibration slope of 1 means stated probabilities match outcomes; below 1 means probabilities were too confident, above 1 too cautious. Negative home margin bias means home teams did worse than forecast. Outcomes as of {data.outcomes_as_of}.</p></StatExplain>
    {data.coverage_reconciliation && <details className="profile-more"><summary>Forecast Coverage · {data.coverage_reconciliation.evaluated} of {data.coverage_reconciliation.eligible_completed_games} Eligible Games Scored</summary>
      <div className="table-wrap" tabIndex={0} role="region" aria-label="Forecast Coverage Reconciliation"><table><thead><tr><th>Category</th><th>Count</th></tr></thead><tbody>
        <tr><th scope="row">Retained Official Forecasts</th><td>{data.coverage_reconciliation.retained_official_forecasts}</td></tr>
        {Object.entries(data.coverage_reconciliation.forecasts_by_outcome).map(([k, v]) => <tr key={'f' + k}><th scope="row">Forecast: {k}</th><td>{v}</td></tr>)}
        <tr><th scope="row">Eligible Completed FBS Games</th><td>{data.coverage_reconciliation.eligible_completed_games}</td></tr>
        {Object.entries(data.coverage_reconciliation.eligible_without_evaluation).map(([k, v]) => <tr key={'g' + k}><th scope="row">Not scored: {k}</th><td>{v}</td></tr>)}
      </tbody></table></div><p>Every retained forecast and every eligible game is accounted for. The engine forecasts games in every division, but only completed FBS-versus-FBS games are scored. Games played before the forecast ledger began{data.coverage_reconciliation.ledger_began ? ` (${data.coverage_reconciliation.ledger_began.slice(0, 10)})` : ''} have no authentic archived forecast and are never scored with recalculated forecasts.</p></details>}
    <div className="table-wrap" tabIndex={0} role="region" aria-label="Information-Matched Model Comparison"><table><caption>Same Games, Same Data · {c.common_games} Games · {titleCase(c.status)}</caption><thead><tr><th>Model</th><th>Brier</th><th>Difference vs Official (95% Interval)</th><th>Correct Winners</th></tr></thead><tbody>
      {Object.entries(c.models).map(([model, s]) => { const d = c.differences_vs_official[model]?.brier; return <tr key={model}><th scope="row">{titleCase(model)}</th><td>{n(s.brier, 4)}</td><td>{d ? `${signed(d.mean_difference)} (${signed(d.ci95[0])} to ${signed(d.ci95[1])})` : 'Reference'}</td><td>{pct(s.winner_accuracy)}</td></tr> })}
    </tbody></table></div>
    <StatExplain label="Why This Comparison Is Preliminary"><p>Models are compared only on games all three forecast before kickoff from the same data snapshot, so no model benefits from newer information.{c.as_retained ? ` Comparing each model's earliest retained forecast instead gives ${c.as_retained.common_games} common games, but none of them were built from matching data (median gap ${c.as_retained.snapshot_gap_hours.median ?? 'unknown'} hours), so that comparison is descriptive only and cannot rank the models.` : ''} A negative difference means fewer probability errors than Official. When the interval includes zero, the difference could be chance. The pre-registered rule requires at least {data.recommendation.rules.minimum_common_games} common games and an improvement in both Brier score and log loss before any change is even proposed.</p>{data.recommendation.reasons.map(r => <p key={r}>{r}</p>)}<p>{data.recommendation.production_change}.</p></StatExplain>
    <details className="profile-more"><summary>Where the Official Model Is Strongest and Weakest</summary><div className="table-wrap" tabIndex={0} role="region" aria-label="Official Model Segments"><table><thead><tr><th>Segment</th><th>Games</th><th>Correct</th><th>Brier vs Overall</th></tr></thead><tbody>
      {b.segments.filter(s => s.brier != null).map(s => <tr key={s.segment + s.value}><th scope="row">{titleCase(s.segment.replaceAll('_', ' '))}: {s.value}</th><td>{s.games}</td><td>{pct(s.winner_accuracy)}</td><td>{s.brier_vs_overall == null ? '' : signed(s.brier_vs_overall)}</td></tr>)}
    </tbody></table></div><p>Positive values mean more probability error than the model's overall average. Segments with fewer than 10 games are not evaluated.</p></details>
    <details className="profile-more"><summary>Drift Monitoring · {drift.drift_detected ? `${drift.alarms.length} Alert${drift.alarms.length === 1 ? '' : 's'}` : 'No Drift Detected'}</summary><p>{drift.drift_detected ? `Results moved away from the stated probabilities: ${drift.alarms.map(a => `${a.at.slice(0, 10)} (${a.direction})`).join('; ')}.` : 'Results have stayed consistent with the stated probabilities.'} The monitor (CUSUM, k {drift.k}, h {drift.h}) is checked at every build; an alert asks for investigation and never changes the model.</p>
      <div className="table-wrap" tabIndex={0} role="region" aria-label="Weekly Brier Score"><table><thead><tr><th>Week</th><th>Games</th><th>Brier</th><th>Expected If Calibrated</th></tr></thead><tbody>{data.drift.weekly.map(w => <tr key={w.week}><th scope="row">{w.week}</th><td>{w.games}</td><td>{n(w.brier, 3)}</td><td>{n(w.expected_brier_if_calibrated, 3)}</td></tr>)}</tbody></table></div></details>
    <StatExplain label="Evaluation Limitations">{data.limitations.map(l => <p key={l}>{l}</p>)}<a href={`${import.meta.env.BASE_URL}v10-model-accountability.json`}>Supporting Evaluation Data</a></StatExplain>
  </div></details>
}
