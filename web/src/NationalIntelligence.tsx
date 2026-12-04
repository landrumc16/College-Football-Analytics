import { useEffect, useState } from 'react'
import { StatExplain } from './StatExplain'

// V10 national intelligence (v10-national.json): evidence-backed classifications for Contenders & Pretenders. Each
// view names its rule and supporting study and says whether that support is a supported historical finding (reused holdout) or descriptive; every cutoff is an untested threshold.
type Evidence = { study: string | null; title?: string; status: string; finding: string | null }
type Row = Record<string, unknown>
type Section = { rule: string; evidence: Evidence | Evidence[]; note?: string; threshold_status?: string; teams?: Row[]; games?: Row[]; conferences?: Row[] }
type Payload = { schema_version: number; classifications: Record<string, Section>; history: Record<string, Section>; policy: string }
let pending: Promise<Payload> | undefined
function load() {
  pending ??= fetch(import.meta.env.BASE_URL + 'v10-national.json', { cache: 'no-store' }).then(async r => {
    if (!r.ok || !r.headers.get('content-type')?.includes('json')) throw Error('Not published')
    const p = await r.json()
    if (p.schema_version !== 1 || !p.classifications || !p.history) throw Error('Invalid contract')
    return p as Payload
  }).catch(error => { pending = undefined; throw error })
  return pending
}
const rec = (r: unknown) => Array.isArray(r) ? `${r[0]}–${r[1]}` : '—'
const pct = (x: unknown) => typeof x === 'number' ? `${Math.round(x * 100)}%` : '—'
const num = (x: unknown, d = 1) => typeof x === 'number' ? (x > 0 ? '+' : '') + x.toFixed(d) : '—'
const plain = (x: unknown) => x == null ? '—' : String(x)
type View = { key: string; label: string; group: 'classifications' | 'history'; columns: string[]; row: (r: Row) => string[]; list: 'teams' | 'games' | 'conferences' }
const views: View[] = [
  { key: 'championship_profile', label: 'Championship Profile', group: 'classifications', list: 'teams', columns: ['Team', 'Offense Rank', 'Defense Rank', 'Record'], row: r => [plain(r.team), plain(r.offense_rank), plain(r.defense_rank), rec(r.record)] },
  { key: 'vulnerable_contenders', label: 'Vulnerable Contenders', group: 'classifications', list: 'teams', columns: ['Team', 'AP', 'Model', 'Record', 'Wins vs Points', 'One-Score', 'Why'], row: r => [plain(r.team), plain(r.poll_rank), plain(r.model_rank), rec(r.record), num(r.wins_above_points), rec(r.one_score_record), plain(r.reason)] },
  { key: 'emerging_programs', label: 'Better Than Their Record', group: 'classifications', list: 'teams', columns: ['Team', 'Model Rank', 'Record', 'Wins vs Points', 'Direction'], row: r => [plain(r.team), plain(r.model_rank), rec(r.record), num(r.wins_below_points), plain(r.direction)] },
  { key: 'misleading_records', label: 'Misleading Records', group: 'classifications', list: 'teams', columns: ['Team', 'Record', 'Verdict', 'Wins vs Points', 'Wins vs Pregame'], row: r => [plain(r.team), rec(r.record), plain(r.verdict), num(r.wins_vs_points), num(r.wins_vs_pregame)] },
  { key: 'upset_watch', label: 'Upset Watch', group: 'classifications', list: 'games', columns: ['Underdog', 'Favorite', 'Stated Upset Chance', 'Explosive Rank (Dog / Fav)'], row: r => [plain(r.underdog), plain(r.favorite), pct(r.stated_upset_chance), `${plain(r.underdog_explosive_rank)} / ${plain(r.favorite_explosive_rank)}`] },
  { key: 'comparisons', label: 'Historical Comparisons', group: 'history', list: 'teams', columns: ['Team', 'Off / Def Rank', 'Most Similar Seasons (Final AP)'], row: r => [plain(r.team), `${plain(r.offense_rank)} / ${plain(r.defense_rank)}`, ((r.comparables as Row[]) || []).map(c => `${c.season} ${c.team} (${c.final_ap ?? 'NR'})`).join('; ')] },
  { key: 'ranking_movement', label: 'Poll Movement', group: 'history', list: 'teams', columns: ['Team', 'Now', 'Preseason', 'Best / Worst', 'Weeks Ranked', 'Avg. Weekly Move'], row: r => [plain(r.team), plain(r.current ?? 'NR'), plain(r.preseason ?? 'NR'), `${plain(r.best)} / ${plain(r.worst)}`, `${plain(r.weeks_ranked)} of ${plain(r.releases)}`, plain(r.average_weekly_move)] },
  { key: 'conference_strength', label: 'Conference Strength', group: 'history', list: 'conferences', columns: ['Conference', 'Avg. Rating', 'Vs Other FBS', 'Avg. Margin'], row: r => [plain(r.conference), num(r.average_rating), r.cross_conference_games ? `${pct(r.cross_conference_win_rate)} of ${r.cross_conference_games}` : '—', num(r.cross_conference_margin)] },
]

/** One primary home per capability: Poll Movement lives in Rankings > Poll Rankings and the cross-conference record in
 *  Playoffs > Conference Races; Contenders keeps the contender classifications. */
export const HOMED_ELSEWHERE = ['ranking_movement', 'conference_strength']
export function useNational() {
  const [data, setData] = useState<Payload | null>(null)
  useEffect(() => { let active = true; load().then(p => { if (active) setData(p) }).catch(() => undefined); return () => { active = false } }, [])
  return data
}
export type ConferenceRecord = { conference: string; cross_conference_win_rate?: number; cross_conference_games?: number; cross_conference_margin?: number }
export const conferenceRecords = (data: Payload | null) => ((data?.history.conference_strength?.conferences || []) as ConferenceRecord[])

export default function NationalIntelligence({ only, title = 'Contender Classifications' }: { only?: string[]; title?: string }) {
  const data = useNational()
  const available = views.filter(v => only ? only.includes(v.key) : !HOMED_ELSEWHERE.includes(v.key))
  const [key, setKey] = useState(available[0].key)
  if (!data) return null
  const view = available.find(v => v.key === key)!
  const section = data[view.group][view.key]
  if (!section) return null
  const rows = (section[view.list] || []) as Row[]
  const evidence = Array.isArray(section.evidence) ? section.evidence : [section.evidence]
  const level = (status: string) => status.startsWith('supported historical finding') ? 'Supported Historical Finding (Reused Holdout)' : status === 'independently confirmed' ? 'Independently Confirmed' : 'Descriptive'
  const supported = evidence.some(e => e.status.startsWith('supported historical finding'))
  return <section className="notice national-intelligence" aria-label={title}>
    <h3>{title}</h3>
    {available.length > 1 && <label>View <select aria-label="National intelligence view" value={key} onChange={e => setKey(e.target.value)}>{available.map(v => <option key={v.key} value={v.key}>{v.label}</option>)}</select></label>}
    <p><strong>{supported ? 'Supported Historical Finding (Reused Holdout)' : 'Descriptive'}{section.threshold_status === 'untested threshold' ? ' · Untested Threshold' : ''}</strong> · {section.rule}.</p>
    {rows.length ? <div className="table-wrap" tabIndex={0} role="region" aria-label={view.label === title ? `${view.label} Table` : view.label}><table><thead><tr>{view.columns.map(c => <th key={c}>{c}</th>)}</tr></thead><tbody>{rows.map((r, i) => { const cells = view.row(r); return <tr key={i}><th scope="row">{cells[0]}</th>{cells.slice(1).map((c, j) => <td key={j}>{c}</td>)}</tr> })}</tbody></table></div> : <p role="status">No teams meet this rule right now.</p>}
    <StatExplain label="Evidence Behind This View">{evidence.map((e, i) => <p key={i}><strong>{e.study ? `${e.study}${e.title ? ` ${e.title}` : ''}` : 'Context'} · {level(e.status)}:</strong> {e.finding}</p>)}{section.note && <p>{section.note}</p>}<p>{data.policy}</p><p>Win chances shown elsewhere in the app are the Official model’s prospective predictions; these views describe teams and do not predict.</p></StatExplain>
  </section>
}
