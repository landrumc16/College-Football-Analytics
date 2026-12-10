// Research › Football Expertise: the ninth-pass expertise departments (data/knowledge/expertise), the indicator registry
// that connects concepts to measured statistics, and the national studies behind each lens. Read from the same verified
// generation every destination uses. Fails closed: without a verified generation (production today) nothing renders.
import { useEffect, useState } from 'react'
import { loadManifest, verifiedFile } from './knowledge'

type Entry = { ref: string; id: string; kind: string; topic: string; title: string; definition: string; explanation: string
  evidence_status: string; indicators?: string[]; sources?: string[]; responsibilities?: string[]; techniques?: string[]
  evaluation?: string[]; development?: string[]; profile?: Profile }
type Profile = { purpose: string; responsibilities: string; strengths: string; weaknesses: string; situations: string
  versus: { entry: string; dynamic: string }[]; countermeasures: string; statistics: string; evaluation: string; predictive: string }
type Indicator = { label: string; can_show: string; cannot_show: string }
type Study = { ref: string; study: string; supported: boolean; question: string; practical_importance: string | null; limitations: string[] }
type Expertise = { schema: 'cfa-knowledge-expertise/1'; departments: Record<string, { title: string; entries: Entry[] }>
  indicators: Record<string, Indicator>; not_in_catalog: string[]; indicator_note: string; studies: Study[]
  lenses: { id: string; title: string; question: string; unknown: string }[]; sources: { id: string; title: string; url: string }[] }

const ORDER = ['offense', 'defense', 'positions', 'special_teams', 'coaching', 'recruiting']
const byTopic = (entries: Entry[]) => entries.reduce<Record<string, Entry[]>>((m, e) => ((m[e.topic] ??= []).push(e), m), {})
// Plain-language headings for the nine aspects of an in-depth profile (tenth pass).
const ASPECTS: [keyof Profile, string][] = [['purpose', "What It's For"], ['responsibilities', 'Who Does What'], ['strengths', 'Where It Wins'],
  ['weaknesses', 'Where It Struggles'], ['situations', "When You'll See It"], ['countermeasures', 'How Each Side Adjusts'],
  ['statistics', 'What the Numbers Can and Cannot Show'], ['evaluation', 'How to Judge It'], ['predictive', 'What It Means for Predictions']]
function InDepth({ p, titles }: { p: Profile; titles: Map<string, string> }) {
  return <details className="concept-profile"><summary>In Depth</summary>
    {ASPECTS.slice(0, 5).map(([k, label]) => <p key={k}><strong>{label}.</strong> {p[k] as string}</p>)}
    <p><strong>Against Other Systems.</strong></p>
    <ul>{p.versus.map(v => <li key={v.entry}><strong>{titles.get(v.entry) ?? v.entry}:</strong> {v.dynamic}</li>)}</ul>
    {ASPECTS.slice(5).map(([k, label]) => <p key={k}><strong>{label}.</strong> {p[k] as string}</p>)}
  </details>
}
const list = (label: string, xs?: string[]) => xs?.length ? <p className="metric-note"><strong>{label}:</strong> {xs.join('; ')}</p> : null

export default function ExpertiseLibrary() {
  const [x, setX] = useState<Expertise | null>(null)
  useEffect(() => {
    let on = true
    loadManifest().then(m => verifiedFile('expertise.json', m)).then(raw => {
      const r = JSON.parse(new TextDecoder().decode(raw)) as Expertise
      if (on && r.schema === 'cfa-knowledge-expertise/1' && Object.keys(r.departments).length) setX(r)
    }).catch(() => undefined)
    return () => { on = false }
  }, [])
  if (!x) return null
  const total = Object.values(x.departments).reduce((n, d) => n + d.entries.length, 0)
  const sources = new Map(x.sources.map(s => [s.id, s]))
  const all = Object.values(x.departments).flatMap(d => d.entries)
  const titles = new Map(all.map(e => [e.id, e.title]))
  const deep = all.filter(e => e.profile)
  return <details className="research-topic"><summary>Football Expertise · {total} Entries</summary>
    <section className="accuracy-summary" aria-label="Football expertise">
      <p className="section-deck">General football knowledge by department, independently written. Statistical indicators are measured from the catalog; expertise explains what they can and cannot show. Nothing here is an observation of a particular team's scheme.</p>
      {deep.length ? <details className="concept-start"><summary>Start Here: {deep.length} Concepts Explained In Depth</summary>
        <p className="metric-note">The ideas fans hear most, each explained the same way: what it is for, who does what, where it wins and struggles, how opponents answer it, and what the numbers can and cannot tell you.</p>
        {deep.map(e => <details key={e.id}><summary>{e.title}</summary><p><strong>{e.definition}</strong></p><InDepth p={e.profile!} titles={titles} /></details>)}
      </details> : null}
      {Object.entries(x.departments).sort(([a], [b]) => ORDER.indexOf(a) - ORDER.indexOf(b)).map(([key, d]) => <details key={key}><summary>{d.title} · {d.entries.length}</summary>
        {Object.entries(byTopic(d.entries)).map(([topic, es]) => <details key={topic}><summary>{topic} · {es.length}</summary>
          {es.map(e => <details key={e.id}><summary>{e.title}</summary>
            <p><strong>{e.definition}</strong></p><p>{e.explanation}</p>
            {e.profile ? <InDepth p={e.profile} titles={titles} /> : null}
            {list('Responsibilities', e.responsibilities)}{list('Techniques', e.techniques)}{list('Evaluation', e.evaluation)}{list('Development', e.development)}
            {e.indicators?.length ? <p className="metric-note"><strong>Related statistics:</strong> {e.indicators.map(i => x.indicators[i]?.label ?? i).join(', ')}</p> : null}
            {e.sources?.length ? <p className="metric-note"><strong>Sources:</strong> {e.sources.map(id => sources.get(id)).filter(Boolean).map(s => <a key={s!.id} href={s!.url} target="_blank" rel="noopener noreferrer">{s!.title} </a>)}</p> : null}
          </details>)}
        </details>)}
      </details>)}
      <details><summary>Concepts and Statistics · {Object.keys(x.indicators).length} Indicators</summary>
        <p className="metric-note">{x.indicator_note}</p>
        <div className="table-wrap"><table aria-label="Indicator registry">
          <thead><tr><th>Indicator</th><th>Can Show</th><th>Cannot Show</th></tr></thead>
          <tbody>{Object.entries(x.indicators).map(([key, i]) => <tr key={key}><th scope="row">{i.label}</th><td>{i.can_show}</td><td>{i.cannot_show}</td></tr>)}</tbody>
        </table></div>
        <p className="metric-note"><strong>Not in the catalog:</strong> {x.not_in_catalog.join('; ')}</p>
      </details>
      {x.studies.length ? <details><summary>Concept Studies · {x.studies.length}</summary>
        {x.studies.map(s => <details key={s.ref}><summary>{s.study}: {s.supported ? 'supported' : 'not supported'}</summary>
          <p>{s.question}</p>{s.practical_importance && <p>{s.practical_importance}</p>}
          {s.limitations.map(l => <p key={l} className="metric-note">{l}</p>)}
        </details>)}
      </details> : null}
      <details><summary>Team Lenses · {x.lenses.length}</summary>
        <p className="metric-note">Each program file in Teams reads its numbers through these lenses, combining several departments.</p>
        <ul>{x.lenses.map(l => <li key={l.id}><strong>{l.title}</strong>: {l.question} <span className="metric-note">Unknown: {l.unknown}</span></li>)}</ul>
      </details>
    </section>
  </details>
}
