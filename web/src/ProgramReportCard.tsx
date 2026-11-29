import { useFavoriteSelection } from './FavoriteDefaults'
import { titleCase } from './titleCase'
import { useEffect, useState, useSyncExternalStore } from 'react'
import { Takeaway } from './StatExplain'
import { reportCardTakeaway } from './statTakeaways'
import SchoolSearch from './SchoolSearch'
import { DepthPanel, depthCells, useDepth } from './RankingDepth'

type Category = { score: number | null; grade: string | null }
type Hype = { seasons: number; preseason_top25: number; retained_top25: number; dropped_out: number; entered_top25: number; ranked_to_ranked_movement: number }
type Trajectory = { windows: Record<string, number>; annual_slopes: Record<string, number>; direction: string; value: number }
type View = { categories: Record<'hype' | 'trajectory' | 'strength', Category>; overall_score: number | null; overall_grade: string | null; hype?: Record<string, Hype>; trajectory?: Trajectory | null }
type Program = View & { team: string; current?: View }
type Current = { season: number; status: string; hype_period: number[]; season_ending: Record<string, { week: number | string }>; coverage: Report['coverage'] }
export type Report = { current_season?: Current; schema_version: number; as_of: string; peer_universe: string; eligible_fbs_count: number; source_review: { polls: boolean; historical_results: boolean; incumbent_strength: boolean }; sources: string[]; coverage: Record<string, { verified: number; eligible: number; national_grades_available: boolean }>; programs: Program[] }

export function validReportCards(report: Report): boolean {
  return report?.schema_version === 1 && report.peer_universe === 'eligible_FBS' &&
    Number.isInteger(report.eligible_fbs_count) && report.eligible_fbs_count >= 120 &&
    typeof report.as_of === 'string' && !!report.as_of &&
    Array.isArray(report.sources) && report.sources.length > 0 && report.sources.every(s => s.startsWith('https://')) &&
    Array.isArray(report.programs) && report.programs.length === report.eligible_fbs_count && new Set(report.programs.map(p => p.team)).size === report.eligible_fbs_count &&
    ['hype', 'trajectory', 'strength'].every(k => {
      const c = report.coverage?.[k]
      const reviewed = report.source_review?.[k === 'hype' ? 'polls' : k === 'trajectory' ? 'historical_results' : 'incumbent_strength']
      return c && typeof c.national_grades_available === 'boolean' && Number.isInteger(c.verified) && c.eligible === report.eligible_fbs_count && c.verified >= 0 && c.verified <= c.eligible && (!c.national_grades_available || reviewed === true && c.verified / c.eligible >= .8)
    }) && report.programs.every(p => typeof p.team === 'string' && !!p.team &&
      ['hype', 'trajectory', 'strength'].every(k => {
        const c = p.categories?.[k as 'hype' | 'trajectory' | 'strength']
        return c && (c.score === null && c.grade === null || report.coverage[k].national_grades_available &&
          typeof c.grade === 'string' && typeof c.score === 'number' && Number.isFinite(c.score) && c.score >= 0 && c.score <= 100)
      }) && (p.overall_score === null && p.overall_grade === null ||
        ['hype', 'trajectory', 'strength'].every(k => p.categories[k as keyof typeof p.categories].score !== null) &&
        typeof p.overall_score === 'number' && Number.isFinite(p.overall_score) &&
        Math.abs(p.overall_score - (p.categories.hype.score! + p.categories.trajectory.score! + p.categories.strength.score!) / 3) < 1e-9 && typeof p.overall_grade === 'string'))
}
// One shared choice for every Report Card view: the current season (provisional until final polls) or completed seasons only.
let seasonMode = 'current'
const listeners = new Set<() => void>()
export function useSeasonMode(): [string, (mode: string) => void] {
  const mode = useSyncExternalStore(l => { listeners.add(l); return () => { listeners.delete(l) } }, () => seasonMode)
  return [mode, next => { seasonMode = next; listeners.forEach(l => l()) }]
}
export function seasonView(report: Report, mode: string): Report {
  const c = report.current_season
  return mode === 'current' && c ? { ...report, coverage: c.coverage, programs: report.programs.map(p => p.current ? { ...p, ...p.current } : p) } : report
}
export function periodLabel(report: Report, mode: string) {
  const c = report.current_season
  if (mode !== 'current' || !c) return 'Completed seasons 2016–2025.'
  return `Seasons 2016–${c.season}${c.status === 'final' ? '.' : `; ${c.season} is provisional, using the latest AP and Coaches polls (week ${c.season_ending.AP?.week}) until final polls are released.`}`
}
function SeasonSelect({ report }: { report: Report }) {
  const [mode, setMode] = useSeasonMode()
  if (!report.current_season) return null
  return <label>Seasons <select aria-label="Report Card seasons" value={mode} onChange={e => setMode(e.target.value)}><option value="current">Include {report.current_season.season}</option><option value="completed">Completed seasons only</option></select></label>
}
const display = (category?: Category) => category?.grade != null && category.score != null
  ? `${category.grade} (${category.score.toFixed(1)})` : 'N/A'
const percentage = (v?: number) => v == null ? 'N/A' : `${(100 * v).toFixed(1)}%`
export function useReportCards() {
  const [report, setReport] = useState<Report | null>(null)
  useEffect(() => {
    let active = true
    fetch(import.meta.env.BASE_URL + 'v5-program-report-cards.json', { cache: 'no-store' })
      .then(r => { if (!r.ok || !r.headers.get('content-type')?.includes('json')) throw new Error('Not published'); return r.json() })
      .then((data: Report) => { if (active && validReportCards(data)) setReport(data) })
      .catch(() => { if (active) setReport(null) })
    return () => { active = false }
  }, [])
  return report
}
function Card({ team, report: source, nested }: { team: string; report: Report | null; nested?: boolean }) {
  const [mode] = useSeasonMode()
  const report = source && seasonView(source, mode)
  const record = report?.programs.find(p => p.team === team)
  const publishedCategories = (['hype', 'trajectory', 'strength'] as const).filter(k => report?.coverage[k]?.national_grades_available)
  const takeaway = record ? reportCardTakeaway(team, publishedCategories.map(k => ({ label: k === 'hype' ? 'Hype Index' : k === 'trajectory' ? 'Program Trajectory' : 'Program Strength', ...record.categories[k] }))) : null
  return <section className="accuracy-summary" aria-label={`CFA Program Report Card for ${team}`}>
    <h3>{team} · CFA Program Report Card</h3>
    {report && !nested && <><SeasonSelect report={report} /><p className="table-guide">{periodLabel(report, mode)}</p></>}
    <p>Three independent peer-relative grades, equally weighted. Overall: <strong>{record?.overall_grade != null && record.overall_score != null ? `${record.overall_grade} (${record.overall_score.toFixed(1)}/100)` : 'N/A — awaiting all three reviewed categories'}</strong></p>
    {takeaway && <Takeaway>{takeaway}</Takeaway>}
    <div className="team-profile-grid">
      {(['hype', 'trajectory', 'strength'] as const).map(k => <div className="team-profile-tile" key={k}>
        <small>{k === 'hype' ? 'Hype Index' : k === 'trajectory' ? 'Program Trajectory' : 'Program Strength'}</small>
        <strong>{report?.coverage[k]?.national_grades_available ? display(record?.categories?.[k]) : 'N/A'}</strong>
      </div>)}
    </div>
    {record?.trajectory && <p>FBS win rates through {mode === 'current' && report?.current_season ? `${report.current_season.season} (provisional)` : 'the last completed season'}: 3 years {percentage(record.trajectory.windows['3'])} · 5 years {percentage(record.trajectory.windows['5'])} · 10 years {percentage(record.trajectory.windows['10'])}. Direction: <strong>{record.trajectory.direction}</strong> ({(100 * record.trajectory.value).toFixed(2)} percentage points/year). Disrupted 2020 excluded.</p>}
    {record?.hype && Object.entries(record.hype).map(([poll, h]) => <p key={poll}>{poll}, {h.seasons} seasons: preseason Top 25 {h.preseason_top25} · retained {h.retained_top25} · dropped out {h.dropped_out} · unranked to Top 25 {h.entered_top25} · ranked-to-ranked net movement {h.ranked_to_ranked_movement > 0 ? '+' : ''}{h.ranked_to_ranked_movement}.</p>)}
    <p>{report ? `Current strength as of ${report.as_of}; eligible FBS peer universe: ${report.eligible_fbs_count} programs. Verified Hype ${report.coverage.hype.verified}, Trajectory ${report.coverage.trajectory.verified}, Strength ${report.coverage.strength.verified}.` : 'Reviewed national report cards have not been published.'} {publishedCategories.length > 0 && publishedCategories.length < 3 ? 'Available categories are shown independently.' : ''} Missing historical coverage is N/A; category percentiles use eligible peers with sufficient evidence.</p>
    <details><summary>Report Card Methods and Sources</summary><p>Hype measures expectation management using AP and Coaches preseason-to-final movement. Unranked uses a capped boundary value of 26 for the index only, never an asserted poll rank; unranked-to-unranked is neutral. Trajectory measures direction using the mean annual win-rate slope in 3/5/10-year windows; within ±1 percentage point/year is stable. Strength uses the incumbent current-season rating. Each category uses midrank percentiles; ties share a score. Overall is the unrounded arithmetic mean of all three scores. These grades are descriptive, not win probabilities.</p>{report?.sources.map(s => <p key={s}><a href={s} target="_blank" rel="noreferrer">{s.includes('ncaa_mfb_teams') ? 'Independent NCAA FBS roster' : 'Retained inputs, comparisons and exceptions'}</a></p>)}</details>
  </section>
}
export default function ProgramReportCard({ team }: { team: string }) {
  return <Card team={team} report={useReportCards()} />
}
export function ReportCardExplorer({ report: source, onTeam, conferenceTeams, view }: { report: Report; onTeam: (team: string) => void; conferenceTeams: Record<string, string[]>; view: string }) {
  const [mode] = useSeasonMode()
  const report = seasonView(source, mode)
  const last = mode === 'current' && report.current_season ? report.current_season.season : 2025
  const [query, setQuery] = useState('')
  const [conference, setConference] = useState('all')
  const [poll, setPoll] = useState('AP')
  const [selected,setSelected]=useFavoriteSelection({scope:'historical-report-card',eligible:report.programs.map(p=>p.team)})
  const [all, setAll] = useState(false)
  const depth = useDepth()
  const dv = depth?.views[mode]?.programs
  const category = view === 'hype' ? 'hype' : 'trajectory'
  const rows = report.programs.filter(p => p.team.toLowerCase().includes(query.toLowerCase()) && (conference === 'all' || conferenceTeams[conference]?.includes(p.team))).sort((a, b) => (b.categories[category].score ?? -1) - (a.categories[category].score ?? -1) || a.team.localeCompare(b.team))
  return <section aria-label="Verified national historical intelligence">
    <SeasonSelect report={report} />
    <p><strong>{periodLabel(report, mode)}</strong> Verified 2016–2025 records are unchanged. Grades compare {report.eligible_fbs_count} FBS programs; incomplete records show N/A.</p>
    <label>Search <input aria-label="Search historical programs" value={query} onChange={e => setQuery(e.target.value)} /></label>
    <label>Conference <select aria-label="Filter historical programs by conference" value={conference} onChange={e => setConference(e.target.value)}><option value="all">All Conferences</option>{Object.keys(conferenceTeams).sort().map(c => <option key={c}>{c}</option>)}</select></label>
    {view === 'hype' && <label>Poll <select aria-label="Historical expectations poll" value={poll} onChange={e => setPoll(e.target.value)}><option>AP</option><option>Coaches</option></select></label>}
    <SchoolSearch label="Choose Historical Program" value={selected} onChange={setSelected} schools={report.programs.map(p => p.team)} />
    {selected && <Card team={selected} report={source} nested />}
    {selected && depth && view === 'hype' && <DepthPanel team={selected} depth={depth} mode={mode} poll={poll} />}
    {view === 'hype' ? <div className="table-guide"><p><strong>How to read:</strong> counts are seasons, 2016–{last}, in the {poll} Poll. <strong>Preseason Top 25</strong>: started ranked. <strong>Retained</strong>: started and finished ranked. <strong>Dropped Out</strong>: started ranked, finished unranked. <strong>New Entrants</strong>: started unranked, finished ranked. A higher <strong>Hype Grade</strong> means finishing above preseason expectations more often than other FBS programs; it does not measure popularity or strength.</p>
      <details><summary>How the Hype Grade Is Calculated</summary><p>Each season and poll scores preseason rank minus final rank (unranked counts as 26). The average across all seasons and both polls becomes a midrank percentile among FBS programs with full coverage, then a letter grade. Teams that start near No. 1 have little room to beat expectations, so elite programs can grade low.</p></details></div>
      : <div className="table-guide"><p><strong>How to read:</strong> FBS win percentages over the last 3, 5 and 10 seasons through {last} (2020 excluded). <strong>Direction</strong>: whether win rates are rising or falling. A higher <strong>Trajectory Grade</strong> means improving faster than other FBS programs.</p>
      <details><summary>How the Trajectory Grade Is Calculated</summary><p>The mean annual win-rate change across the 3, 5 and 10-season windows (within ±1 point per year is stable), as a midrank percentile among FBS programs with full coverage.</p></details></div>}
    <div className="table-wrap"><table><thead><tr><th>Program</th><th>{titleCase(view === 'hype' ? 'Hype grade' : 'Trajectory grade')}</th>{view === 'hype' ? <><th>Preseason Top 25</th><th>Retained</th><th>Dropped Out</th><th>New Entrants</th>{dv && <><th>Expectation</th><th>Poll Standing</th><th>Weeks Ranked</th></>}</> : <><th>3-Year Win %</th><th>5-Year Win %</th><th>10-Year Win %</th><th>Direction</th></>}</tr></thead><tbody>{(all ? rows : rows.slice(0, 25)).map(p => <tr key={p.team}><td><button type="button" onClick={() => onTeam(p.team)}>{p.team}</button></td><td>{display(p.categories[category])}</td>{view === 'hype' ? <><td>{p.hype?.[poll]?.preseason_top25 ?? 'N/A'}</td><td>{p.hype?.[poll]?.retained_top25 ?? 'N/A'}</td><td>{p.hype?.[poll]?.dropped_out ?? 'N/A'}</td><td>{p.hype?.[poll]?.entered_top25 ?? 'N/A'}</td>{dv && depthCells(dv[p.team], poll)}</> : <><td>{percentage(p.trajectory?.windows['3'])}</td><td>{percentage(p.trajectory?.windows['5'])}</td><td>{percentage(p.trajectory?.windows['10'])}</td><td>{p.trajectory?.direction ?? 'N/A'}</td></>}</tr>)}</tbody></table></div>
    {rows.length > 25 && <button type="button" onClick={() => setAll(!all)}>{titleCase(all ? 'Show first 25 programs' : `Show all ${rows.length} programs`)}</button>}
    {!rows.length && <p role="status">No programs match this search.</p>}
  </section>
}
