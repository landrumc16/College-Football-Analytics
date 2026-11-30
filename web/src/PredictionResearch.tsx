import { useEffect, useState } from 'react'
type Metrics = { brier_score: number; log_loss: number; winner_accuracy: number }
type Score = { games: number; reference: Metrics; challenger: Metrics; relative_brier_reduction: number }
type Research = { model_status: string; promotion: { eligible: boolean; incumbent_retained: boolean; blockers: string[] }; chronological_research: { retrospective: Score; retrospective_by_season: Record<string,Score>; by_home_conference: Record<string,Score>; reference_screen: { criteria: Record<string,boolean>; challenger_ece: number; reference_ece: number }; clustered_challenger_minus_reference_interval: { ci95_lower: number; ci95_upper: number; clusters: number; draws: number } }; folds: { season: number; paired_games: number; eligible_games: number; feature_coverage: number; missing_history_games: number }[] }
export default function PredictionResearch() {
  const [data,setData]=useState<Research|null>(null)
  const [failed,setFailed]=useState(false)
  useEffect(()=>{let active=true;fetch(import.meta.env.BASE_URL+'v6-prediction-research.json',{cache:'no-store'})
    .then(r=>{if(!r.ok || !r.headers.get('content-type')?.includes('json'))throw Error();return r.json()})
    .then((v:Research)=>{if(v.model_status!=='experimental_not_promoted' || !v.promotion.incumbent_retained || !v.chronological_research.retrospective)throw Error();if(active)setData(v)})
    .catch(()=>{if(active)setFailed(true)});return()=>{active=false}},[])
  if(!data)return <section className="accuracy-summary prediction-research" aria-label="Experimental prediction research"><h3>Experimental Prediction Research</h3><p role="status">{failed?'Research evidence unavailable. The incumbent remains authoritative.':'Loading frozen research evidence…'}</p></section>
  const r=data.chronological_research,p=r.retrospective,ci=r.clustered_challenger_minus_reference_interval
  const table=(items:Record<string,Score>)=><div className="table-wrap"><table><thead><tr><th>Season / Sample</th><th>Games</th><th>Reference Error</th><th>Challenger Error</th><th>Correct Winners</th><th>Log Loss</th></tr></thead><tbody>{Object.entries(items).map(([name,v])=><tr key={name}><th scope="row">{name}</th><td>{v.games}</td><td>{v.reference.brier_score.toFixed(4)}</td><td>{v.challenger.brier_score.toFixed(4)}</td><td>{(100*v.challenger.winner_accuracy).toFixed(1)}%</td><td>{v.challenger.log_loss.toFixed(4)}</td></tr>)}</tbody></table></div>
  return <section className="accuracy-summary prediction-research" aria-label="Experimental prediction research"><p className="section-kicker">MODEL RESEARCH</p><h3>Why We Kept the Current Model</h3>
    <p>Our live picks are unchanged. We tested an alternative on {p.games.toLocaleString()} historical games across four seasons, with no proven improvement in production accuracy.</p>
    {table({'2022–2025 pooled':p,...r.retrospective_by_season})}
    <p className="metric-note">The error columns use Brier score; lower is better. Historical replays cannot establish the accuracy of live picks.</p>
    <details><summary>How the Comparison Was Tested</summary>
    <p>The comparison uses a simple prior-results reference, not our live model. These are replays, not picks issued before those games.</p>
    <p>Paired challenger-minus-reference Brier 95% interval: {ci.ci95_lower.toFixed(5)} to {ci.ci95_upper.toFixed(5)} ({ci.draws.toLocaleString()} bootstrap draws, {ci.clusters} season/week clusters). An interval crossing zero does not establish improvement. Lower Brier and log loss are better.</p>
      <h4>Coverage, Calibration and Conference Results</h4>
      <p>Only lagged completed non-2020 FBS results and game location enter this experiment. Recruiting, roster and coaching snapshots are excluded because original historical cutoff availability is unverified. Training expands before each held-out season with no held-out tuning.</p>
      <p>{data.folds.map(f=>`${f.season}: ${f.paired_games}/${f.eligible_games} games (${(100*f.feature_coverage).toFixed(1)}%); ${f.missing_history_games} abstentions for insufficient history`).join(' · ')}.</p>
      <p>Ten-bin weighted calibration error: reference {r.reference_screen.reference_ece.toFixed(4)}, challenger {r.reference_screen.challenger_ece.toFixed(4)}. Missing history is never zero-imputed.</p>
      <ul>{Object.entries(r.reference_screen.criteria).map(([k,v])=><li key={k}>{k.replaceAll('_',' ')}: {v?'met':'not met'} (proxy screen only)</li>)}</ul>
      {table(r.by_home_conference)}
      <p>Conference groups use the home team's historical season attribution; cross-conference games remain in the home group. Small subgroups are descriptive, not proof of a stable edge.</p>
      <ul>{data.promotion.blockers.map(b=><li key={b}>{b}</li>)}</ul>
      <p><a href={`${import.meta.env.BASE_URL}v6-prediction-research.json`}>Frozen protocol, calibration bins, inputs and full research evidence</a>. The authentic 65-game incumbent archive above is reported separately.</p>
    </details>
  </section>
}
