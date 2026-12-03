import { useEffect, useState } from 'react'
import { StatExplain, Takeaway } from './StatExplain'

// V10 research laboratory (v10-research.json): registered studies with their verdicts, null results included,
// plus the continuing agenda and personnel coverage. Research only; nothing here changes a prediction.
type Table = { columns: string[]; rows: (string | number | null)[][] } | null
type Study = { id: string; title: string; question: string; hypothesis: string; kind: string; decision_rule: string; baseline: string; conclusion: string; finding: string; alternatives: string[]; limitations: string[]; next_research: string[]; data: string[]; holdout_status: string | null; table: Table }
type AgendaItem = { id: string; origin: string; question: string; status: string; result?: { reading: string } | null }
type Payload = { schema: string; protocol: Record<string, unknown> & { holdout_status: string }; holdout_ledger: { holdout: string; use: string; when: string }[]; studies: Study[]; counts: Record<string, number>; completed: number; agenda: { items: AgendaItem[]; by_status: Record<string, number>; policy: string } }
type Coverage = { coverage: { by_season: { season: number; programs: number; head_coach_known: number; new_head_coach: number; roster_retention_known: number }[]; domains: Record<string, { status: string; source?: string; note?: string; scope?: string }> } }

let pending: Promise<[Payload, Coverage | null]> | undefined
const json = (name: string) => fetch(import.meta.env.BASE_URL + name, { cache: 'no-store' }).then(r => { if (!r.ok || !r.headers.get('content-type')?.includes('json')) throw Error('Not published'); return r.json() })
function load() {
  pending ??= Promise.all([json('v10-research.json'), json('v10-personnel.json').catch(() => null)]).then(([p, c]) => {
    if (p.schema !== 'v10-research/1' || !Array.isArray(p.studies)) throw Error('Invalid contract')
    return [p as Payload, c as Coverage | null] as [Payload, Coverage | null]
  }).catch(error => { pending = undefined; throw error })
  return pending
}
const capital = (s: string) => s.replace(/\b\w/g, c => c.toUpperCase())
const verdict: Record<string, string> = { supported: 'Supported (Reused Holdout)', confirmed: 'Independently Confirmed', 'not supported': 'Not Supported (Null)', inconclusive: 'Inconclusive', descriptive: 'Descriptive', 'awaiting data': 'Awaiting Data', 'not run': 'Not Run' }

function StudyTable({ table, label }: { table: Table; label: string }) {
  if (!table) return null
  return <div className="table-wrap" tabIndex={0} role="region" aria-label={label}><table><thead><tr>{table.columns.map(c => <th key={c}>{c}</th>)}</tr></thead><tbody>{table.rows.map((row, i) => <tr key={i}>{row.map((cell, j) => j === 0 ? <th scope="row" key={j}>{cell}</th> : <td key={j}>{cell ?? '—'}</td>)}</tr>)}</tbody></table></div>
}

export default function ResearchLab() {
  const [data, setData] = useState<[Payload, Coverage | null] | null>(null)
  const [error, setError] = useState('')
  useEffect(() => { let active = true; load().then(p => { if (active) setData(p) }).catch(e => { if (active) setError(String(e.message || e)) }); return () => { active = false } }, [])
  if (error) return <p role="status">Research laboratory results are not published yet.</p>
  if (!data) return <p role="status">Loading research laboratory…</p>
  const [p, personnel] = data
  return <section className="notice research-lab" aria-label="Research Laboratory">
    <h2>Research Laboratory · {p.completed} Completed Studies</h2>
    <Takeaway>Each study states its hypothesis and decision rule before it runs. Null results are kept. “Supported” means the study met its rule on 2022–2025 games that earlier versions had already examined (a reused holdout): a supported historical finding, not an independently confirmed predictive rule. None is independently confirmed yet; confirmation needs a frozen study and a fresh season. {Object.entries(p.counts).map(([k, v]) => `${v} ${verdict[k] ?? capital(k)}`).join(' · ')}.</Takeaway>
    <div className="table-wrap" tabIndex={0} role="region" aria-label="Registered studies"><table><thead><tr><th>Study</th><th>Title</th><th>Result</th><th>Type</th></tr></thead><tbody>{p.studies.map(s => <tr key={s.id}><th scope="row">{s.id}</th><td>{s.title}</td><td>{verdict[s.conclusion] ?? capital(s.conclusion)}</td><td>{capital(s.kind)}</td></tr>)}</tbody></table></div>
    {p.studies.map(s => <details className="profile-more" key={s.id}><summary>{s.id} · {s.title} · {verdict[s.conclusion] ?? capital(s.conclusion)}</summary>
      <p><strong>Finding:</strong> {s.finding || 'Not run yet.'}</p>
      <StudyTable table={s.table} label={`${s.id} results`} />
      <dl className="team-outlook-answers">
        <div><dt>Hypothesis</dt><dd>{s.hypothesis}</dd></div>
        <div><dt>Decision Rule</dt><dd>{s.decision_rule}</dd></div>
        <div><dt>Baseline</dt><dd>{s.baseline}</dd></div>
        {typeof s.holdout_status === 'string' && <div><dt>Holdout</dt><dd>{s.holdout_status}</dd></div>}
        <div><dt>Alternative Explanations</dt><dd>{s.alternatives.join(' ') || 'None recorded.'}</dd></div>
        <div><dt>Limitations</dt><dd>{s.limitations.join(' ')}</dd></div>
        <div><dt>Next Research</dt><dd>{s.next_research.join(' ') || 'None.'}</dd></div>
        <div><dt>Data</dt><dd>{s.data.join(', ')}</dd></div>
      </dl>
    </details>)}
    <details className="profile-more"><summary>Continuing Research Agenda · {p.agenda.items.length} Items</summary>
      <p>{p.agenda.policy}</p>
      <div className="table-wrap" tabIndex={0} role="region" aria-label="Research agenda"><table><thead><tr><th>Source</th><th>Question</th><th>Status</th><th>Result</th></tr></thead><tbody>{p.agenda.items.map(a => <tr key={a.id}><th scope="row">{capital(a.origin)}</th><td>{a.question}</td><td>{capital(a.status)}</td><td>{a.result?.reading ? capital(a.result.reading.split(':')[0]) : '—'}</td></tr>)}</tbody></table></div>
    </details>
    {personnel && <details className="profile-more"><summary>Personnel &amp; Coaching Coverage</summary>
      <p>Head-coach continuity and observed roster retention are retained; unknown values stay unknown and nothing adjusts predictions.</p>
      <div className="table-wrap" tabIndex={0} role="region" aria-label="Personnel coverage"><table><thead><tr><th>Season</th><th>Programs</th><th>Head Coach Known</th><th>New Head Coach</th><th>Roster Retention Known</th></tr></thead><tbody>{personnel.coverage.by_season.map(r => <tr key={r.season}><th scope="row">{r.season}</th><td>{r.programs}</td><td>{r.head_coach_known}</td><td>{r.new_head_coach}</td><td>{r.roster_retention_known}</td></tr>)}</tbody></table></div>
      <ul>{Object.entries(personnel.coverage.domains).map(([k, d]) => <li key={k}><strong>{capital(k.replace(/_/g, ' '))}:</strong> {capital(d.status)}{d.note ? ` — ${d.note}` : d.scope ? ` — ${d.scope}` : ''}</li>)}</ul>
    </details>}
    <StatExplain label="How Studies Are Protected Against False Findings"><p>Models are fitted on 2016–2019 and 2021, tested on 2022–2025, then checked on completed 2026 games. {p.protocol.holdout_status}.</p><p>Intervals resample whole seasons. Studies testing several measures control the false-discovery rate. Agenda items explore only within the training seasons and become confirmed findings only after registration and a fresh season.</p><p>Holdout uses recorded: {p.holdout_ledger.map(h => `${h.use} (${h.when})`).join('; ')}.</p></StatExplain>
  </section>
}
