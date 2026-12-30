import { useEffect, useState } from 'react'
import { StatExplain } from './StatExplain'
import type { FastEvent } from './fastResults'

// V10 team and matchup intelligence (v10-team-outlook.json): plain answers to six fan questions. Descriptive only.
type Edge = { label: string; team_side: string; team_rank: number; opponent_rank: number; edge: number; clear?: boolean; team_n?: number; opponent_n?: number }
type Game = { game_id: number; opponent: string; site: string; official_win_probability: number | null; official_margin: number | null; opponent_rating_rank: number | null; opponent_record?: [number, number] | null; advantages: Edge[]; concerns: Edge[] }
export type Outlook = {
  team: string; direction: { overall: string }; record: { verdict: string; wins: number; losses: number; rating_expected_wins: number; points_expected_wins: number | null; pregame_expected_wins?: number | null; performance?: string | null; one_score_record: [number, number] }
  upcoming: Game[]; answers: Record<string, string>
}
type Payload = { schema_version: number; teams: Outlook[]; limitations: string[]; sources?: { report_retrieved_at?: string | null } }
type Final = Pick<FastEvent, 'game_id' | 'home' | 'away' | 'home_score' | 'away_score' | 'status' | 'score_confirmation'>
const REFRESH_MS = 60_000                        // same cadence as Game Results (FastResults)
// Rapid finals are published within minutes; this analysis is rebuilt with the next full publication. Any final the
// analysis does not yet include is named, never silently mixed in (owner instruction 2026-12-03).
function newerFinals(): Promise<Final[]> {
  return fetch(import.meta.env.BASE_URL + 'fast-results.json', { cache: 'no-store' }).then(r => r.ok ? r.json() : null)
    .then(p => Array.isArray(p?.events) ? p.events.filter((e: Final) => Number.isFinite(e?.home_score) && Number.isFinite(e?.away_score)) : [])
    .catch(() => [])
}
const asOf = (iso?: string | null) => { const d = iso ? new Date(iso) : null; return d && !Number.isNaN(d.getTime()) ? d.toLocaleString('en-US', { month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit', timeZoneName: 'short' }) : 'unknown' }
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
const edgeText = (e: Edge, opponent: string) => `${capital(e.team_side)} ${e.label}: ${e.team_rank} vs ${opponent} ${e.opponent_rank}${e.clear === false ? ' (uncertain)' : ''}`

export default function TeamOutlook({ team }: { team: string }) {
  const [data, setData] = useState<Payload | null>(null)
  const [finals, setFinals] = useState<Final[]>([])
  useEffect(() => { let active = true; load().then(p => { if (active) setData(p) }).catch(() => undefined); return () => { active = false } }, [])
  useEffect(() => {
    // Keep checking while the profile stays open, so a final published after it opened is still named.
    let active = true
    const check = () => newerFinals().then(f => { if (active) setFinals(f) })
    check()
    const timer = window.setInterval(check, REFRESH_MS)
    return () => { active = false; window.clearInterval(timer) }
  }, [team])
  const t = data?.teams.find(row => row.team === team)
  if (!t) return null
  // Rapid observations may carry string or numeric ids (rapid_results keeps the source's type): compare as strings.
  const pendingIds = new Set(t.upcoming.map(g => String(g.game_id)))
  const notReflected = finals.filter(f => pendingIds.has(String(f.game_id)))
  return <details className="profile-more team-outlook"><summary>What the Evidence Says · {capital(t.direction.overall)} · {capital(t.record.verdict)}</summary>
    <p className="team-outlook-freshness"><small>Results through {asOf(data?.sources?.report_retrieved_at)}.</small></p>
    {notReflected.length > 0 && <p role="status" className="team-outlook-stale">{notReflected.map(f => `${f.away} ${f.away_score}, ${f.home} ${f.home_score}${f.status === 'provisional' && !f.score_confirmation ? ' (provisional)' : ''}`).join('; ')}: {notReflected.length === 1 ? 'this final is' : 'these finals are'} published in Game Results but not yet included here. These answers update with the next full analysis.</p>}
    <dl className="team-outlook-answers">{questions.filter(([key]) => t.answers[key]).map(([key, label]) => <div key={key}><dt>{label}</dt><dd>{t.answers[key]}</dd></div>)}</dl>
    {t.upcoming.length > 0 && <div className="table-wrap" tabIndex={0} role="region" aria-label={`${team} upcoming matchups`}><table><caption>Upcoming Matchups · National Unit Ranks (1 Is Best)</caption><thead><tr><th>Opponent</th><th>Official Win Chance</th><th>Edges</th><th>Concerns</th></tr></thead><tbody>{t.upcoming.map(g => <tr key={g.game_id}><th scope="row">{g.site === 'away' ? 'at ' : g.site === 'neutral' ? 'vs ' : ''}{g.opponent}{g.opponent_rating_rank ? ` (${g.opponent_rating_rank}${g.opponent_record ? `, ${g.opponent_record[0]}–${g.opponent_record[1]}` : ''})` : ''}</th><td>{g.official_win_probability == null ? 'Unavailable' : `${Math.round(g.official_win_probability * 100)}%`}</td><td>{g.advantages.map(e => edgeText(e, g.opponent)).join('; ') || 'None notable'}</td><td>{g.concerns.map(e => edgeText(e, g.opponent)).join('; ') || 'None notable'}</td></tr>)}</tbody></table></div>}
    <StatExplain label="How These Answers Are Built"><p>Strength rank uses the model rating; offense and defense ranks are opponent-adjusted efficiency against FBS opponents. Improving or declining compares the last four games with earlier games after adjusting for opponents, and is labelled only when the change is both beyond normal variation and at least half the typical difference between FBS teams. A record is called misleading when wins differ by 1.5 or more from the wins expected from points scored and allowed ({t.record.points_expected_wins?.toFixed(1) ?? 'unavailable'}). Separately, wins are compared with expectations available before each kickoff ({t.record.pregame_expected_wins?.toFixed(1) ?? 'unavailable'}); today's ratings would expect {t.record.rating_expected_wins.toFixed(1)}, shown for reference only. Matchup edges compare national unit ranks, are flagged at a gap of 40 places and marked uncertain when the two units' plausible rank ranges overlap. The opponent's model strength rank and record follow its name.</p>{data?.limitations.map(l => <p key={l}>{l}</p>)}</StatExplain>
  </details>
}
