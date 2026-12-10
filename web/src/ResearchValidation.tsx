// Research › Research Validation: what the Records Room's validation studies found about its own earlier findings
// (src/cfa_knowledge/eighth_studies.py and the blue-chip cross-check). Read from the same verified generation every
// destination uses. Fails closed: without a verified generation (production today) nothing renders.
import { useEffect, useState } from 'react'
import { loadManifest, verifiedFile } from './knowledge'

type Row = { ref: string; title: string; payload: { question: string; conclusion: string; limitations?: string[]
  contradictions?: unknown[]; result: { practical_importance?: string; [k: string]: unknown } } | null }
type Research = { schema: 'cfa-knowledge-research/1'; finding: Row[]; null_result: Row[] }

export const VALIDATION: { key: string; label: string }[] = [
  { key: 'talent-adjusted-vs-development', label: 'Outperforming Recruiting Versus Development' },
  { key: 'trajectory-steadiness', label: 'Steady Versus Inconclusive Trajectories' },
  { key: 'out-of-sample-contributions', label: 'Out-of-Sample Contributions' },
  { key: 'blue-chip-ratio-threshold', label: 'The Blue-Chip Ratio Threshold' },
]

export default function ResearchValidation() {
  const [rows, setRows] = useState<{ key: string; label: string; row: Row; supported: boolean }[] | null>(null)
  useEffect(() => {
    let on = true
    loadManifest().then(m => verifiedFile('research.json', m)).then(raw => {
      const r = JSON.parse(new TextDecoder().decode(raw)) as Research
      if (r.schema !== 'cfa-knowledge-research/1') return
      const found = VALIDATION.flatMap(v => {
        // Study records carry permanent UUID identifiers; the registered study name is in the title.
        const name = v.key.replace(/-/g, ' ')
        const f = r.finding.find(x => x.title === 'Finding: ' + name), n = r.null_result.find(x => x.title === 'Null result: ' + name)
        const row = f ?? n
        return row?.payload ? [{ ...v, row, supported: Boolean(f) }] : []
      })
      if (on && found.length) setRows(found)
    }).catch(() => undefined)
    return () => { on = false }
  }, [])
  if (!rows) return null
  return <details className="research-topic"><summary>Research Validation · Records Room</summary>
    <section className="accuracy-summary" aria-label="Research validation">
      <p className="section-deck">Each earlier finding re-tested: held-out seasons, published figures and stricter labels. Null results and contradictions stay on the record.</p>
      {rows.map(({ key, label, row, supported }) => <details key={key} open={key === rows[0].key}><summary>{label}: {supported ? 'supported' : 'not supported'}</summary>
        <p>{row.payload!.question}</p>
        {row.payload!.result.practical_importance && <p><strong>{row.payload!.result.practical_importance}</strong></p>}
        {row.payload!.contradictions?.length ? <p className="metric-note">{row.payload!.contradictions.length} contradiction{row.payload!.contradictions.length === 1 ? '' : 's'} kept on the record.</p> : null}
        {row.payload!.limitations?.map(l => <p key={l} className="metric-note">Limitation: {l}</p>)}
        <p className="metric-note">Record <code>{row.ref}</code></p></details>)}
    </section></details>
}
