// Compare: one any-two-schools explanation that combines the incumbent's current-ratings outcome, the phase-by-phase
// unit edges (v8-team-stats.json) and independently reviewed research. It explains the existing calculation; it never
// changes it. Nothing renders until both schools and the outcome are available.
import { analyse, type Outcome } from './matchupAnalysis'
import { matchupEdges } from './v8Stats'
import { useV8Stats } from './OffenseDefense'
import { forMatchup, useResearchKnowledge } from './researchKnowledge'
import { Takeaway } from './StatExplain'
import './matchup-analysis.css'

export function MatchupAnalysis({ home, away, neutral, outcome }: { home: string; away: string; neutral: boolean; outcome: Outcome | null }) {
  const { data } = useV8Stats(), knowledge = useResearchKnowledge()
  if (!outcome || !home || !away || home === away) return null
  const both = !!data?.teams[home] && !!data?.teams[away]
  const a = analyse({
    home, away, neutral, outcome, edges: both ? matchupEdges(data!, home, away) : null,
    games: { [home]: data?.teams[home]?.games_with_play_data, [away]: data?.teams[away]?.games_with_play_data },
    findings: forMatchup(knowledge, home, away),
  })
  const findings = [...a.research.teamSpecific, ...a.research.leagueWide]
  return <section className="matchup-analysis" aria-label={`Matchup analysis: ${home} vs ${away}`}>
    <h3>Matchup Analysis</h3>
    <p className="matchup-analysis-headline">{a.headline}</p>
    <Takeaway>{a.summary}</Takeaway>
    <h4>How the Game Most Likely Unfolds</h4>
    {a.howItUnfolds.map(line => <p key={line}>{line}</p>)}
    {a.decisive.length > 0 && <><h4>Decisive Matchups</h4><ul className="matchup-analysis-list">{a.decisive.map(d =>
      <li key={`${d.metric}-${d.unit}-${d.favours}`}><strong>{d.title}</strong> <span className="matchup-analysis-tag">{d.strength} edge · {d.favours}</span><br />{d.text}</li>)}</ul></>}
    <h4>What Could Change the Outcome</h4>
    <p>{a.upsetPath}</p>
    <ul className="matchup-analysis-list">{a.uncertainty.map(u => <li key={u}>{u}</li>)}</ul>
    <details className="matchup-analysis-more"><summary>Evidence, Research and What Is Not Known</summary>
      <p>Edges compare each offense's opponent-adjusted rate with the opposing defense's, in national standard deviations; only edges of at least half a standard deviation are called notable, and one of at least one is called clear. They describe the matchup and are not added to the projection.</p>
      {findings.length > 0 && <><p><strong>Reviewed research that applies</strong></p><ul>{findings.slice(0, 5).map(f => <li key={f.id}>{f.headline}</li>)}</ul></>}
      <p><strong>Not known or not modeled</strong></p><ul>{a.unknowns.map(u => <li key={u}>{u}</li>)}</ul>
    </details>
  </section>
}
