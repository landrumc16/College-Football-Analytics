// Program intelligence from the Records Room (src/cfa_knowledge/program_intelligence.py): one verified file per active
// FBS program, read through the generation manifest's SHA-256. Fails closed: without a verified generation (production
// today) nothing renders and the Teams destination is unchanged.
import { useEffect, useState } from 'react'
import DataBoundary from './DataBoundary'
import { useKnowledge, verifiedFile } from './knowledge'

type Season = { season: number; conference: string | null; partial_season: boolean
  record: { wins: number; losses: number; fbs_wins?: number | null; fbs_losses?: number | null; points_for?: number | null; points_against?: number | null } | null
  research_rating: number | null; research_rating_rank: number | null; rated_programs: number | null
  ap: { weeks: number; best: number | null; final: number | null; preseason: number | null }; ap_releases: number }
type Measure = { unit: string; measure: string; value: number | null; rank: number | null; of: number }
type Item = { kind: string; statement: string; study?: string; test?: string }
export type ProgramIntel = { program_id: string; team: string; season: number; conference: string | null
  summary: { seasons_2016_2025: number; wins: number; losses: number; win_pct: number | null; ap_final_appearances: number; ap_weeks_ranked: number }
  seasons: Season[]
  trajectory: { recent_mean_rating_2023_2025: number | null; prior_mean_rating_2019_2022_excl_2020: number | null; change: number | null
    slope_points_per_season_2021_2025: number | null; slope_95_interval?: [number, number] | null
    direction: string | null; distinguishable_from_flat?: boolean | null; definition: string }
  units: Record<string, { games: number; partial_season: boolean; measures: Measure[] }>
  coaching: { by_season: { season: number; same_dominant_coach_as_prior: boolean | null; consecutive_observed_seasons: number | null; roster_retained_share: number | null }[]
    current: { continuity: string | null; roster_retention: number | null } | null }
  recruiting: { by_season: { season: number; signees: number | null; mean_stars: number | null; blue_chip_share: number | null; mean_grade_rank: number | null; of: number }[] }
  findings: Item[]; hypotheses: Item[]; evidence_gaps: string[]; scope: string; sources: string[] }

const pct = (x: number | null | undefined) => x == null ? '—' : `${(100 * x).toFixed(1)}%`
const signed = (x: number | null | undefined) => x == null ? '—' : `${x > 0 ? '+' : ''}${x.toFixed(1)}`
const fmt = (m: Measure) => m.value == null ? '—' : /rate/i.test(m.measure) ? pct(m.value) : m.value.toFixed(2)
const ordinal = (n: number | null) => n == null ? '—' : `#${n}`

export function programFileName(files: Record<string, unknown>, programId: string): string | undefined {
  const tail = '/' + programId.split(':').pop() + '.json'
  return Object.keys(files).find(n => n.startsWith('programs-') && n.endsWith(tail))
}

function ProgramFileBody({ team }: { team: string }) {
  const k = useKnowledge()
  const [p, setP] = useState<ProgramIntel | null | undefined>(undefined)
  useEffect(() => {
    if (!k) return
    let on = true
    const id = k.schoolId.get(team)
    const name = id ? programFileName(k.manifest.files, id) : undefined
    if (!name) { setP(null); return }
    verifiedFile(name, k.manifest)
      .then(raw => JSON.parse(new TextDecoder().decode(raw)) as ProgramIntel)
      .then(v => { if (on) setP(v.team === team || v.program_id === id ? v : null) })
      .catch(() => { if (on) setP(null) })
    return () => { on = false }
  }, [k, team])
  if (!k || p === null) return null
  if (p === undefined) return <section className="accuracy-summary program-file" aria-label={`Program intelligence for ${team}`}><p role="status">Loading program intelligence…</p></section>
  const complete = p.seasons.filter(s => !s.partial_season)
  const current = p.seasons.find(s => s.partial_season)
  const latestUnit = Object.keys(p.units).sort().pop()
  const unit = latestUnit ? p.units[latestUnit] : null
  const latestCoach = p.coaching.by_season[p.coaching.by_season.length - 1]
  const latestClass = p.recruiting.by_season[p.recruiting.by_season.length - 1]
  return <section className="accuracy-summary program-file" aria-label={`Program intelligence for ${team}`}>
    <p className="section-kicker">PROGRAM INTELLIGENCE</p><h3>{team} by the Records</h3>
    <p className="section-deck">Results, strength, units, continuity and recruiting from filed records. Every figure is counted, not described.</p>
    <div className="team-profile-grid">
      <div className="team-profile-tile"><small>2016–2025 Record</small><strong>{p.summary.wins}-{p.summary.losses}</strong><span>{pct(p.summary.win_pct)}</span></div>
      <div className="team-profile-tile"><small>Strength Trend 2021–25</small><strong>{p.trajectory.direction ? p.trajectory.direction[0].toUpperCase() + p.trajectory.direction.slice(1) : '—'}</strong><span>{signed(p.trajectory.slope_points_per_season_2021_2025)} pts/season{p.trajectory.slope_95_interval ? ` (95%: ${signed(p.trajectory.slope_95_interval[0])} to ${signed(p.trajectory.slope_95_interval[1])}${p.trajectory.distinguishable_from_flat ? '' : ', within noise'})` : ''}</span></div>
      <div className="team-profile-tile"><small>{current?.season ?? p.season} Research Rating</small><strong>{ordinal(current?.research_rating_rank ?? null)}</strong><span>{signed(current?.research_rating)} pts vs average</span></div>
      <div className="team-profile-tile"><small>AP Final Top 25</small><strong>{p.summary.ap_final_appearances} of {complete.length}</strong><span>seasons</span></div>
    </div>
    <div className="table-wrap"><table aria-label={`Season by season, ${team}`}>
      <thead><tr><th>Season</th><th>Record</th><th>Rating</th><th>Rank</th><th>AP Best</th><th>AP Final</th><th>Conference</th></tr></thead>
      <tbody>{[...p.seasons].reverse().map(s => <tr key={s.season}>
        <th scope="row">{s.season}{s.partial_season ? '*' : ''}</th>
        <td>{s.record ? `${s.record.wins}-${s.record.losses}` : '—'}</td><td>{signed(s.research_rating)}</td>
        <td>{s.research_rating_rank ? `${s.research_rating_rank}/${s.rated_programs}` : '—'}</td>
        <td>{ordinal(s.ap.best)}</td><td>{s.ap.final ? `#${s.ap.final}` : s.partial_season ? '—' : 'NR'}</td><td>{s.conference ?? '—'}</td></tr>)}</tbody></table></div>
    <p className="metric-note">*{current?.season} is in progress. Rating: points better than an average FBS team on a neutral field (research rating; margins capped at 28), ranked among FBS programs that season. AP columns use the two-source verified poll archive.</p>
    {unit && latestUnit && <><h4>Offense and Defense, {latestUnit}{unit.partial_season ? ' (in progress)' : ''}</h4>
      <div className="table-wrap"><table aria-label="Unit measures and FBS ranks">
        <thead><tr><th>Measure</th><th>Value</th><th>FBS Rank</th></tr></thead>
        <tbody>{unit.measures.map(m => <tr key={m.unit + m.measure}><th scope="row">{m.unit === 'team' ? '' : m.unit === 'offense' ? 'Offense · ' : 'Defense · '}{m.measure}</th><td>{fmt(m)}</td><td>{m.rank ? `${m.rank} of ${m.of}` : '—'}</td></tr>)}</tbody></table></div>
      <p className="metric-note">{unit.games} FBS games with play data. Defensive ranks: lower allowed is better (sack rate: higher is better).</p></>}
    <div className="team-profile-grid">
      <div className="team-profile-tile"><small>Head-Coach Continuity</small><strong>{latestCoach?.consecutive_observed_seasons ? `${latestCoach.consecutive_observed_seasons} seasons` : '—'}</strong><span>{latestCoach?.season ?? ''} team-level measure</span></div>
      <div className="team-profile-tile"><small>Roster Carryover</small><strong>{pct(latestCoach?.roster_retained_share)}</strong><span>of prior roster</span></div>
      <div className="team-profile-tile"><small>{latestClass?.season ?? ''} Class Grade</small><strong>{latestClass?.mean_grade_rank ? `#${latestClass.mean_grade_rank}` : '—'}</strong><span>{latestClass ? `of ${latestClass.of}` : ''}</span></div>
      <div className="team-profile-tile"><small>Blue-Chip Share</small><strong>{pct(latestClass?.blue_chip_share)}</strong><span>{latestClass?.signees ?? '—'} signees</span></div>
    </div>
    <details><summary>What the Research Says for {team}</summary><ul>{p.findings.map(f => <li key={f.study}>{f.statement}</li>)}</ul>
      <p><strong>Open hypotheses:</strong></p><ul>{p.hypotheses.map(h => <li key={h.statement}>{h.statement} <em>Test: {h.test}</em></li>)}</ul></details>
    <details><summary>Continuity and Recruiting by Season</summary>
      <ul>{p.coaching.by_season.map(c => <li key={c.season}>{c.season}: {c.same_dominant_coach_as_prior === false ? 'head-coach change' : c.same_dominant_coach_as_prior ? 'same head coach' : 'continuity unknown'}{c.roster_retained_share != null ? `, roster carryover ${pct(c.roster_retained_share)}` : ''}</li>)}</ul>
      <ul>{p.recruiting.by_season.map(r => <li key={r.season}>{r.season} class: {r.signees ?? '—'} signees, {r.mean_stars?.toFixed(2) ?? '—'} mean stars, blue-chip {pct(r.blue_chip_share)}, grade rank {r.mean_grade_rank ?? '—'} of {r.of}</li>)}</ul></details>
    <details><summary>Evidence Gaps, Scope and Sources</summary><ul>{p.evidence_gaps.map(g => <li key={g}>{g}</li>)}</ul>
      <p>{p.scope}</p><p>{p.trajectory.definition}</p><p>Built from {p.sources.length} program records plus league-wide game and statistic records in Records Room generation {k.manifest.generation}.</p></details>
  </section>
}

export default function ProgramFile({ team }: { team: string }) {
  return <DataBoundary key={team}><ProgramFileBody team={team} /></DataBoundary>
}
