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
type Ranked = { measure: string; rank: number; of: number; season: number }
type Dev = { season: number; of: number; offense_ppa: number | null; offense_ppa_rank: number | null; offense_success_rate: number | null
  offense_success_rate_rank: number | null; defense_ppa: number | null; defense_ppa_rank: number | null; defense_success_rate: number | null; defense_success_rate_rank: number | null }
type Analog = { team: string; seasons: string; distance_points: number; next_season: number; next_season_rating: number; next_season_change: number }
export type ProgramIntel = { program_id: string; team: string; season: number; conference: string | null
  summary: { seasons_2014_2025: number; wins: number; losses: number; win_pct: number | null; ap_final_appearances: number; ap_weeks_ranked: number }
  seasons: Season[]
  trajectory: { recent_mean_rating_2023_2025: number | null; prior_mean_rating_2019_2022_excl_2020: number | null; change: number | null
    slope_points_per_season_2021_2025: number | null; slope_95_interval?: [number, number] | null
    direction: string | null; distinguishable_from_flat?: boolean | null; definition: string }
  units: Record<string, { games: number; partial_season: boolean; measures: Measure[] }>
  coaching: { by_season: { season: number; same_dominant_coach_as_prior: boolean | null; consecutive_observed_seasons: number | null; roster_retained_share: number | null }[]
    current: { continuity: string | null; roster_retention: number | null } | null }
  recruiting: { by_season: { season: number; signees: number | null; mean_stars: number | null; blue_chip_share: number | null; mean_grade_rank: number | null; of: number }[] }
  findings: Item[]; hypotheses: Item[]; evidence_gaps: string[]; scope: string; sources: string[]
  comparisons?: { era_2014_2017_mean?: number; era_2022_2025_mean?: number; era_change?: number; analogs?: Analog[]; analog_note?: string }
  development?: { by_season: Dev[]; summary: { offense_ppa_slope_2021_2025: number | null; defense_ppa_slope_2021_2025: number | null; note: string } }
  special_teams?: { by_season: { season: number; net_start_yards: number | null; net_start_rank: number | null; of: number; kick_return_average: number | null; punt_return_average: number | null }[] }
  recruiting_effectiveness?: { by_season: { season: number; rating_minus_talent_expectation: number; rank: number; of: number }[]; mean: number | null; definition: string }
  roster?: { by_season: { season: number; returning_ppa_share: number | null; returning_rank: number | null; of: number; portal_in: number | null; portal_out: number | null; portal_net: number | null }[]; note: string }
  coaching_association?: { applies: boolean; change_seasons_since_2022: number[]; statement: string; controls: string } | null
  strengths?: Ranked[]; weaknesses?: Ranked[]; strengths_definition?: string
  implications?: { statement: string; next_season_rating_range: [number, number]; provisional: boolean; from_season: number }[]
  questions?: { evidence_note: string; scope: string; answers: Answer[] }
  expertise?: { season: number; lenses: Lens[] } | null
  evidence_classes?: { classes: Record<string, EvidenceClass>; current_tenure: number | null; rule: string } }
type EvidenceClass = { label: string; definition: string; status: string; sources: string[]
  items: { statement: string; direction?: string; study?: string; test?: string }[] }
const CLASS_ORDER = ['established_fact', 'coaching_statement', 'statistical_indicator', 'tactical_observation', 'interpretation']
type Indicator = { label: string; value: number | null; percentile: number | null; teams: number; higher_is_better: boolean }
export type Lens = { id: string; title: string; question: string; season: number
  statistical_indicators: { values: Record<string, Indicator>; summary: string | null }
  national_evidence: { studies: { study: string; label: string; statement: string | null; value: number | null }[] }
  football_reading: { verified_for_program: false; departments: string[]; reading: string; caution: string
    concepts: { department: string; id: string; title: string; definition: string }[] }
  unknown: string }
type Answer = { key: string; question: string; answer: string[]; unknowns: string[]; national_findings: { study: string; supported: boolean }[]
  public_knowledge: { title: string; status: string }[]; statistical_indicators: number; records_cited: number }

const pct = (x: number | null | undefined) => x == null ? '—' : `${(100 * x).toFixed(1)}%`
const signed = (x: number | null | undefined) => x == null ? '—' : `${x > 0 ? '+' : ''}${x.toFixed(1)}`
const fmt = (m: Measure) => m.value == null ? '—' : /rate/i.test(m.measure) ? pct(m.value) : m.value.toFixed(2)
const ordinal = (n: number | null) => n == null ? '—' : `#${n}`
const of = (r: number | null | undefined, n: number) => r == null ? '—' : `${r}/${n}`
const DEPT: Record<string, string> = { offense: 'Offense', defense: 'Defense', positions: 'Positions', special_teams: 'Special Teams', coaching: 'Coaching', recruiting: 'Recruiting' }
const indicatorValue = (key: string, v: number | null) => v == null ? '—'
  : /rate|share|returning|success|possession/.test(key) && Math.abs(v) <= 1 ? pct(v) : Math.abs(v) >= 10 ? v.toFixed(1) : v.toFixed(2)

export function ExpertiseLenses({ team, lenses, season }: { team: string; lenses: Lens[]; season: number }) {
  return <details className="program-file-expertise"><summary>Football Expertise: {team}, {season}</summary>
    <p className="section-deck">Each panel reads {team}'s numbers through several expertise departments. Numbers are measured; the football reading says what such numbers are consistent with in general and is not an observation of {team}'s scheme.</p>
    {lenses.map(l => <details key={l.id}><summary>{l.title}{l.statistical_indicators.summary ? ` · ${l.statistical_indicators.summary.replace('Average national percentile', 'avg percentile')}` : ''}</summary>
      <p>{l.question}</p>
      <div className="table-wrap"><table aria-label={`${l.title} indicators, ${team} ${l.season}`}>
        <thead><tr><th>Statistical Indicator</th><th>{l.season}</th><th>FBS Percentile</th></tr></thead>
        <tbody>{Object.entries(l.statistical_indicators.values).map(([key, v]) => <tr key={key}><th scope="row">{v.label}</th>
          <td>{indicatorValue(key, v.value)}</td><td>{v.percentile == null ? '—' : `${v.percentile}${v.higher_is_better ? '' : ' (lower is better)'}`}</td></tr>)}</tbody></table></div>
      <p className="metric-note">Percentile: share of FBS teams this season that {team} was better than (100 is best).</p>
      {l.national_evidence.studies.map(s => <p key={s.study + s.label} className="metric-note"><strong>National evidence · {s.label}:</strong> {s.statement ?? 'not yet run'}</p>)}
      <p><strong>Football reading ({l.football_reading.departments.map(d => DEPT[d] ?? d).join(', ')}):</strong> {l.football_reading.reading}</p>
      <ul>{l.football_reading.concepts.map(c => <li key={c.id}><strong>{c.title}</strong> <span className="metric-note">({DEPT[c.department] ?? c.department})</span>: {c.definition}</li>)}</ul>
      <p className="metric-note">{l.football_reading.caution} Verified tactical observations for {team}: 0.</p>
      <p className="metric-note">Unknown: {l.unknown}</p>
    </details>)}
  </details>
}

const ranked = (x: Ranked) => `${x.measure}: ${x.rank} of ${x.of} (${x.season})`

// Tenth pass: the program file sorted into five kinds of evidence, so a fan can see what is fact, what a coach said,
// what the numbers show, what was observed on film (nothing, today) and what is interpretation.
export function EvidenceClasses({ team, ev }: { team: string; ev: NonNullable<ProgramIntel['evidence_classes']> }) {
  return <details className="program-file-evidence"><summary>What We Know About {team}, and How We Know It</summary>
    <p className="metric-note">{ev.rule}</p>
    {CLASS_ORDER.filter(k => ev.classes[k]).map(k => { const c = ev.classes[k]
      return <details key={k}><summary>{c.label} · {c.items.length}</summary>
        <p className="metric-note">{c.definition}</p>
        {c.items.length ? <ul>{c.items.map(i => <li key={i.statement}>{i.direction ? <strong>{i.direction === 'strength' ? 'Strength: ' : 'Weakness: '}</strong> : null}{i.statement}{i.study ? <span className="metric-note"> ({i.study.replace(/-/g, ' ')})</span> : null}</li>)}</ul> : <p>{c.status}</p>}
      </details> })}
  </details>
}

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
      <div className="team-profile-tile"><small>2014–2025 Record</small><strong>{p.summary.wins}-{p.summary.losses}</strong><span>{pct(p.summary.win_pct)}</span></div>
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
    {(p.strengths?.length || p.weaknesses?.length) ? <div className="program-file-ranks">
      <p><strong>Strengths:</strong> {p.strengths?.length ? p.strengths.map(ranked).join('; ') : 'none in the top fifth of FBS'}.</p>
      <p><strong>Weaknesses:</strong> {p.weaknesses?.length ? p.weaknesses.map(ranked).join('; ') : 'none in the bottom fifth of FBS'}.</p>
      <p className="metric-note">{p.strengths_definition}</p></div> : null}
    {p.implications?.map(i => <p key={i.from_season} className="metric-note"><strong>Implication{i.provisional ? ' (provisional)' : ''}:</strong> {i.statement}</p>)}
    {p.questions?.answers.length ? <div className="program-file-questions">
      <h4>Football Questions</h4>
      <p className="section-deck">Why {team} wins or struggles, how its units interact, what lasts and what may change, answered from filed statistics.</p>
      {p.questions.answers.map((a, i) => <details key={a.key} open={i === 0}><summary>{a.question}</summary>
        {a.answer.length ? <ul>{a.answer.map(t => <li key={t}>{t}</li>)}</ul> : <p>Not answerable from the filed records.</p>}
        {a.national_findings.length > 0 && <p className="metric-note">National studies: {a.national_findings.map(f => `${f.study.replace(/-/g, ' ')} (${f.supported ? 'supported' : 'not supported'})`).join('; ')}.</p>}
        {a.public_knowledge.length > 0 && <p className="metric-note">Football knowledge: {a.public_knowledge.map(k => `${k.title} [${k.status.replace(/_/g, ' ')}]`).join('; ')}.</p>}
        {a.unknowns.map(u => <p key={u} className="metric-note">Unknown: {u}</p>)}
        <p className="metric-note">{a.statistical_indicators} statistical indicators · {a.records_cited} catalog records · 0 verified tactical observations</p>
      </details>)}
      <p className="metric-note">{p.questions.evidence_note}</p></div> : null}
    {p.evidence_classes ? <EvidenceClasses team={team} ev={p.evidence_classes} /> : null}
    {p.expertise?.lenses.length ? <ExpertiseLenses team={team} lenses={p.expertise.lenses} season={p.expertise.season} /> : null}
    {p.development && p.development.by_season.length > 0 && <details><summary>Offense and Defense Development, {p.development.by_season[0].season}–{p.development.by_season[p.development.by_season.length - 1].season}</summary>
      <div className="table-wrap"><table aria-label={`Unit development, ${team}`}>
        <thead><tr><th>Season</th><th>Off EPA/Play</th><th>Off Rank</th><th>Off Success</th><th>Def EPA/Play</th><th>Def Rank</th><th>Def Success</th></tr></thead>
        <tbody>{[...p.development.by_season].reverse().map(d => <tr key={d.season}><th scope="row">{d.season}</th>
          <td>{d.offense_ppa?.toFixed(3) ?? '—'}</td><td>{of(d.offense_ppa_rank, d.of)}</td><td>{pct(d.offense_success_rate)}</td>
          <td>{d.defense_ppa?.toFixed(3) ?? '—'}</td><td>{of(d.defense_ppa_rank, d.of)}</td><td>{pct(d.defense_success_rate)}</td></tr>)}</tbody></table></div>
      <p className="metric-note">{p.development.summary.note} 2021–2025 slope: offense {p.development.summary.offense_ppa_slope_2021_2025 ?? '—'}, defense {p.development.summary.defense_ppa_slope_2021_2025 ?? '—'} per season.</p></details>}
    {(p.special_teams?.by_season.length || p.roster?.by_season.length) ? <details><summary>Special Teams, Returning Production and Transfers</summary>
      <div className="table-wrap"><table aria-label={`Special teams and roster, ${team}`}>
        <thead><tr><th>Season</th><th>Net Start</th><th>Rank</th><th>Kick Ret</th><th>Punt Ret</th><th>Returning</th><th>Portal In/Out</th></tr></thead>
        <tbody>{[...new Set([...(p.special_teams?.by_season ?? []).map(x => x.season), ...(p.roster?.by_season ?? []).map(x => x.season)])].sort((a, b) => b - a).map(y => {
          const st = p.special_teams?.by_season.find(x => x.season === y), r = p.roster?.by_season.find(x => x.season === y)
          return <tr key={y}><th scope="row">{y}</th><td>{st?.net_start_yards != null ? `${signed(st.net_start_yards)} yd` : '—'}</td><td>{of(st?.net_start_rank, st?.of ?? 0)}</td>
            <td>{st?.kick_return_average?.toFixed(1) ?? '—'}</td><td>{st?.punt_return_average?.toFixed(1) ?? '—'}</td>
            <td>{r?.returning_ppa_share != null ? `${pct(r.returning_ppa_share)} (${of(r.returning_rank, r.of)})` : '—'}</td>
            <td>{r?.portal_in != null ? `${r.portal_in}/${r.portal_out}` : '—'}</td></tr>})}</tbody></table></div>
      <p className="metric-note">Net start: defense average starting position minus offense average starting position (yards of field-position edge). {p.roster?.note}</p></details> : null}
    {(p.comparisons?.analogs?.length || p.recruiting_effectiveness?.by_season.length) ? <details><summary>Historical Comparisons and Recruiting Effectiveness</summary>
      {p.comparisons?.era_change != null && <p>Mean research rating {signed(p.comparisons.era_2014_2017_mean)} in 2014–2017 against {signed(p.comparisons.era_2022_2025_mean)} in 2022–2025 ({signed(p.comparisons.era_change)} points).</p>}
      {p.comparisons?.analogs?.length ? <><p>Closest earlier five-season paths to {team}'s 2021–2025:</p><ul>{p.comparisons.analogs.map(a => <li key={a.team + a.seasons}>{a.team} {a.seasons} (distance {a.distance_points.toFixed(1)} pts): next season {signed(a.next_season_rating)} ({signed(a.next_season_change)})</li>)}</ul><p className="metric-note">{p.comparisons.analog_note}</p></> : null}
      {p.recruiting_effectiveness?.by_season.length ? <><p>Performance against recruiting talent averaged {signed(p.recruiting_effectiveness.mean)} points per season: {p.recruiting_effectiveness.by_season.map(e => `${e.season} ${signed(e.rating_minus_talent_expectation)}`).join(', ')}.</p><p className="metric-note">{p.recruiting_effectiveness.definition}</p></> : null}
    </details> : null}
    <details><summary>What the Research Says for {team}</summary><ul>{p.findings.map(f => <li key={f.study}>{f.statement}</li>)}</ul>
      <p><strong>Open hypotheses:</strong></p><ul>{p.hypotheses.map(h => <li key={h.statement}>{h.statement} <em>Test: {h.test}</em></li>)}</ul></details>
    <details><summary>Continuity and Recruiting by Season</summary>
      <ul>{p.coaching.by_season.map(c => <li key={c.season}>{c.season}: {c.same_dominant_coach_as_prior === false ? 'head-coach change' : c.same_dominant_coach_as_prior ? 'same head coach' : 'continuity unknown'}{c.roster_retained_share != null ? `, roster carryover ${pct(c.roster_retained_share)}` : ''}</li>)}</ul>
      {p.coaching_association && <p>{p.coaching_association.applies ? `Head-coach change in ${p.coaching_association.change_seasons_since_2022.join(', ')}. ` : ''}{p.coaching_association.statement} Controls: {p.coaching_association.controls}.</p>}
      <ul>{p.recruiting.by_season.map(r => <li key={r.season}>{r.season} class: {r.signees ?? '—'} signees, {r.mean_stars?.toFixed(2) ?? '—'} mean stars, blue-chip {pct(r.blue_chip_share)}, grade rank {r.mean_grade_rank ?? '—'} of {r.of}</li>)}</ul></details>
    <details><summary>Evidence Gaps, Scope and Sources</summary><ul>{p.evidence_gaps.map(g => <li key={g}>{g}</li>)}</ul>
      <p>{p.scope}</p><p>{p.trajectory.definition}</p><p>Built from {p.sources.length} program records plus league-wide game and statistic records in Records Room generation {k.manifest.generation}.</p></details>
  </section>
}

export default function ProgramFile({ team }: { team: string }) {
  return <DataBoundary key={team}><ProgramFileBody team={team} /></DataBoundary>
}
