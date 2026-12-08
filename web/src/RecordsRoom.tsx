// Research › Records Room: the master catalog, read from the same verified generation every destination uses.
// The cabinet index and record search load only when this section is opened (catalog.json is the largest file).
import { useEffect, useMemo, useState } from 'react'
import { loadManifest, verifiedFile, type Manifest } from './knowledge'
import { StatExplain, Takeaway } from './StatExplain'
import './records-room.css'

type Row = { id: string; v: number; kind: string; cabinet: string; drawer: string; title: string; epistemic: string; verification: string
  synthetic: boolean; known_at: string; schools: string[]; sha256: string; stale: boolean }
type Cabinet = { code: string; name: string; records: number; drawers: { drawer: string; record_types: string[]; records: Record<string, number> }[] }
type Catalog = { schema: 'cfa-knowledge-catalog/1'; cabinets: Cabinet[]; records: Row[]; listing?: { season: number; listed: number; counted: number }; sources: { id: string; description: string | null; revoked: number }[] }

const label = (s: string) => s.replace(/_/g, ' ')

export default function RecordsRoom() {
  const [manifest, setManifest] = useState<Manifest | null>(null)
  const [catalog, setCatalog] = useState<Catalog | null>(null)
  const [status, setStatus] = useState('Loading the Records Room…')
  const [query, setQuery] = useState('')
  const [cabinet, setCabinet] = useState('')
  const [open, setOpen] = useState<Row | null>(null)
  useEffect(() => {
    let on = true
    loadManifest().then(async m => {
      const c = JSON.parse(new TextDecoder().decode(await verifiedFile('catalog.json', m))) as Catalog
      if (on && c.schema === 'cfa-knowledge-catalog/1') { setManifest(m); setCatalog(c) }
    }).catch(() => { if (on) setStatus('No verified Records Room generation is published with this build. The application is reading its existing published files.') })
    return () => { on = false }
  }, [])
  const matches = useMemo(() => {
    if (!catalog) return []
    const q = query.trim().toLowerCase()
    if (!q && !cabinet) return []
    return catalog.records.filter(r => (!cabinet || r.cabinet === cabinet) && (!q || r.title.toLowerCase().includes(q) || r.kind.includes(q) || r.id === q)).slice(0, 60)
  }, [catalog, query, cabinet])
  if (!catalog || !manifest) return <section className="notice records-room"><h3>Records Room</h3><p>{status}</p></section>
  const total = catalog.cabinets.reduce((n, c) => n + c.records, 0)
  const filled = catalog.cabinets.filter(c => c.records > 0).length
  return <section className="records-room" aria-label="Records Room">
    <Takeaway>{`Generation ${manifest.generation} · ${total.toLocaleString()} current public records in ${filled} of 15 cabinets · every file verified against its manifest`}</Takeaway>
    <p>Published {new Date(manifest.published_at).toLocaleString()} · catalog fingerprint <code>{manifest.catalog_fingerprint.slice(0, 12)}</code> · filings through #{manifest.outbox_through.toLocaleString()}.
      Home, Rankings, Teams, Playoffs and Research read this same generation.</p>
    {catalog.listing && catalog.listing.listed < catalog.listing.counted && <p>Search lists the {catalog.listing.season} season and records without a season ({catalog.listing.listed.toLocaleString()} of {catalog.listing.counted.toLocaleString()}). Earlier seasons are filed and counted above.</p>}
    <div className="table-wrap"><table><thead><tr><th>Cabinet</th><th>Records</th><th>Drawers in use</th><th>Record types in use</th></tr></thead><tbody>
      {catalog.cabinets.map(c => <tr key={c.code}><th scope="row">{c.code} · {c.name}</th>
        <td>{c.records ? c.records.toLocaleString() : 'None yet'}</td>
        <td>{c.drawers.filter(d => Object.keys(d.records).length).length} of {c.drawers.length}</td>
        <td>{c.drawers.flatMap(d => Object.entries(d.records)).map(([k, n]) => `${label(k)} (${n.toLocaleString()})`).join(', ') || '—'}</td></tr>)}
    </tbody></table></div>
    <label className="records-search">Cabinet <select value={cabinet} onChange={e => { setCabinet(e.target.value); setOpen(null) }}>
      <option value="">All cabinets</option>
      {catalog.cabinets.map(c => <option key={c.code} value={c.code}>{c.code} · {c.name}</option>)}
    </select></label>
    <label className="records-search">Find a record <input type="search" value={query} placeholder="School, game, poll, study…" onChange={e => { setQuery(e.target.value); setOpen(null) }} /></label>
    {(query || cabinet) && <ul className="records-results" aria-label="Matching records">
      {matches.length ? matches.map(r => <li key={r.id}><button type="button" className="link-button" onClick={() => setOpen(r)}>{r.title}</button> <small>{r.cabinet} › {label(r.drawer)} › {label(r.kind)}{r.synthetic ? ' · synthetic' : ''}{r.stale ? ' · update pending' : ''}</small></li>)
        : <li>No public record matches.</li>}
    </ul>}
    {open && <dl className="records-detail" aria-label="Record details">
      <dt>Record</dt><dd><code>{open.id}</code> · version {open.v}</dd>
      <dt>Filed in</dt><dd>{catalog.cabinets.find(c => c.code === open.cabinet)?.name} › {label(open.drawer)} › {label(open.kind)}</dd>
      <dt>Information type</dt><dd>{label(open.epistemic)} · {open.verification}{open.synthetic ? ' · synthetic demonstration fixture' : ''}</dd>
      <dt>Known since</dt><dd>{new Date(open.known_at).toLocaleString()}</dd>
      <dt>Content hash</dt><dd><code>{open.sha256.slice(0, 16)}…</code></dd>
      {open.stale && <><dt>Status</dt><dd>Update Pending: a fact this record depends on has a newer version.</dd></>}
    </dl>}
    <StatExplain label="How the Records Room Works"><p>Every fact, forecast and finding is filed once, with a permanent ID, in one of 15 cabinets. Each change adds an immutable version; nothing is overwritten. Publication reads the current versions, writes a numbered generation, reads it back and checks every file's hash before any page uses it.</p>
      <p>Essential facts (games, kickoffs, results, rankings, the official field) publish without waiting for models or research. A forecast computed for an earlier version of a game is marked Update Pending instead of being silently reused. Restricted source material is never published; empty cabinets stay empty until a permitted source fills them.</p>
      <p>Sources: {catalog.sources.filter(s => !s.revoked).map(s => s.description || s.id).join('; ')}.</p></StatExplain>
  </section>
}
