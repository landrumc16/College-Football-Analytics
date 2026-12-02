import { useEffect, useState } from 'react'
import { StatExplain } from './StatExplain'

// V10 team and matchup intelligence (v10-team-outlook.json): plain answers to six fan questions. Descriptive only.
type Edge = { label: string; team_side: string; team_rank: number; opponent_rank: number; edge: number }
type Game = { game_id: number; opponent: string; site: string; official_win_probability: number | null; official_margin: number | null; opponent_rating_rank: number | null; advantages: Edge[]; concerns: Edge[] }
export type Outlook = {
  team: string; direction: { overall: string }; record: { verdict: string; wins: number; losses: number; rating_expected_wins: number; points_expected_wins: number | null; one_score_record: [number, number] }
  upcoming: Game[]; answers: Record<string, string>
}
type Payload = { schema_version: number; teams: Outlook[]; limitations: string[] }
let pending: Promise<Payload> | undefined
function load() {
  pending ??= fetch(import.meta.env.BASE_URL + 'v10-team-outlook.json', { cache: 'no-store' }).then(async r => {
    if (!r.ok || !r.headers.get('content-type')?.includes('json')) throw Error('Not published')
    const p = await r.json()
    if (p.schema_version !== 1 || !Array.isArray(p.teams) || !p.teams.every((t: Outlook) => t.team && t.answers)) throw Error('Invalid contract')
    return p as Payload
  }).catch(error => { pending = undefined; throw error })
  return pending
}
const questions: [string, string][] = [['how_good', 'How Good Are They?'], ['direction', 'Improving or Declining?'], ['record', 'Is the Record Misleading?'], ['strengths', 'Strengths'], ['weaknesses', 'Weaknesses'], ['next_matchup', 'Next Matchup'], ['outlook', 'What the Evidence Suggests']]
const capital = (s: string) => s.charAt(0).toUpperCase() + s.slice(1)
const edgeText = (e: Edge, opponent: string) => `${capital(e.team_side)} ${e.label}: ${e.team_rank} vs ${opponent} ${e.opponent_rank}`

export default function TeamOutlook({ team }: { team: string }) {
  const [data, setData] = useState<Payload | null>(null)
  useEffect(() => { let active = true; load().then(p => { if (active) setData(p) }).catch(() => undefined); return () => { active = false } }, [])
  const t = data?.teams.find(row => row.team === team)
  if (!t) return null
  return <details className="profile-more team-outlook"><summary>What the Evidence Says · {capital(t.direction.overall)} · {capital(t.record.verdict)}</summary>
    <dl className="team-outlook-answers">{questions.filter(([key]) => t.answers[key]).map(([key, label]) => <div key={key}><dt>{label}</dt><dd>{t.answers[key]}</dd></div>)}</dl>
    {t.upcoming.length > 0 && <div className="table-wrap" tabIndex={0} role="region" aria-label={`${team} upcoming matchups`}><table><caption>Upcoming Matchups · National Unit Ranks (1 Is Best)</caption><thead><tr><th>Opponent</th><th>Official Win Chance</th><th>Edges</th><th>Concerns</th></tr></thead><tbody>{t.upcoming.map(g => <tr key={g.game_id}><th scope="row">{g.site === 'away' ? 'at ' : g.site === 'neutral' ? 'vs ' : ''}{g.opponent}</th><td>{g.official_win_probability == null ? 'Unavailable' : `${Math.round(g.official_win_probability * 100)}%`}</td><td>{g.advantages.map(e => edgeText(e, g.opponent)).join('; ') || 'None notable'}</td><td>{g.concerns.map(e => edgeText(e, g.opponent)).join('; ') || 'None notable'}</td></tr>)}</tbody></table></div>}
    <StatExplain label="How These Answers Are Built"><p>Strength rank uses the model rating; offense and defense ranks are opponent-adjusted efficiency against FBS opponents. Improving or declining compares the last four games with earlier games after adjusting for opponents, and is labelled only when the change is beyond normal variation. The record check compares wins with the wins expected from each game using the model's current ratings ({t.record.rating_expected_wins.toFixed(1)}) and with points scored and allowed ({t.record.points_expected_wins?.toFixed(1) ?? 'unavailable'}). A gap of 1.5 wins or more is flagged. Matchup edges compare national unit ranks and are flagged at a gap of 40 places.</p>{data?.limitations.map(l => <p key={l}>{l}</p>)}</StatExplain>
  </details>
}
