// Research › Records Room: the master catalog, read from the same verified generation every destination uses.
// Nothing loads until this section is opened. Then only the index manifest (counts, seasons, schools) and the small
// catalog.json (sources) are fetched; each search, browse page or record opens just the partitions it needs.
import { useEffect, useRef, useState } from 'react'
import { loadManifest, verifiedFile, type Manifest } from './knowledge'
import { RecordsIndex, type Found, type FullRecord, type Query } from './recordsIndex'
import { StatExplain, Takeaway } from './StatExplain'
import './records-room.css'

type Catalog = { schema: 'cfa-knowledge-catalog/1'; sources: { id: string; description: string | null; revoked: number }[] }

const label = (s: string) => s.replace(/_/g, ' ')
const PAGE = 60

export default function RecordsRoom() {
  const [manifest, setManifest] = useState<Manifest | null>(null)
  const [catalog, setCatalog] = useState<Catalog | null>(null)
  const [index, setIndex] = useState<RecordsIndex | null>(null)
  const [status, setStatus] = useState('Loading the Records Room…')
  const [q, setQ] = useState<Query>({ text: '', cabinet: '', season: '', school: '' })
  const [limit, setLimit] = useState(PAGE)
  const [found, setFound] = useState<Found | null>(null)
  const [open, setOpen] = useState<FullRecord | null>(null)
  const [problem, setProblem] = useState<string | null>(null)
  const asked = useRef(0)
  useEffect(() => {
    let on = true
    loadManifest().then(async m => {
      const [c, idx] = await Promise.all([verifiedFile('catalog.json', m).then(raw => JSON.parse(new TextDecoder().decode(raw)) as Catalog), RecordsIndex.open(m)])
      if (on && c.schema === 'cfa-knowledge-catalog/1') { setManifest(m); setCatalog(c); setIndex(idx) }
    }).catch(() => { if (on) setStatus('No verified Records Room generation is published with this build. The application is reading its existing published files.') })
    return () => { on = false }
  }, [])
  useEffect(() => {
    if (!index) return
    const ask = ++asked.current
    if (!q.text.trim() && !q.cabinet && !q.season && !q.school) { setFound(null); return }
    const t = setTimeout(() => {
      index.find(q, limit).then(f => { if (ask === asked.current) { setFound(f); setProblem(null) } })
        .catch(() => { if (ask === asked.current) setProblem('A partition of the index could not be verified, so no results are shown.') })
    }, 200)
    return () => clearTimeout(t)
  }, [index, q, limit])
  const show = async (id: string) => {
    try { setOpen(await index!.record(id)) } catch { setProblem('The record’s partition could not be verified.') }
  }
  const change = (patch: Partial<Query>) => { setQ({ ...q, ...patch }); setLimit(PAGE); setOpen(null) }
  if (!catalog || !manifest || !index) return <section className="notice records-room"><h3>Records Room</h3><p>{status}</p></section>
  const im = index.manifest
  const filled = im.cabinets.filter(c => c.records > 0).length
  const seasons = Object.keys(im.seasons).filter(s => s !== 'none').sort().reverse()
  const decades = [...new Set(seasons.map(s => s.slice(0, 3) + '0s'))]
  const schoolName = (id: string | null) => im.schools.find(s => s.id === id)?.name
  return <section className="records-room" aria-label="Records Room">
    <Takeaway>{`Generation ${manifest.generation} · ${im.records.toLocaleString()} current public records in ${filled} of 15 cabinets · every file verified against its manifest`}</Takeaway>
    <p>Published {new Date(manifest.published_at).toLocaleString()} · catalog fingerprint <code>{manifest.catalog_fingerprint.slice(0, 12)}</code> · filings through #{manifest.outbox_through.toLocaleString()}.
      Home, Rankings, Teams, Playoffs and Research read this same generation.</p>
    <p>Every season is searchable ({seasons.at(-1)}–{seasons[0]}). Each question opens only the index partitions it needs.</p>
    <div className="table-wrap"><table><thead><tr><th>Cabinet</th><th>Records</th><th>Drawers in use</th><th>Record types in use</th></tr></thead><tbody>
      {im.cabinets.map(c => <tr key={c.code}><th scope="row">{c.code} · {c.name}</th>
        <td>{c.records ? c.records.toLocaleString() : 'None yet'}</td>
        <td>{c.drawers.filter(d => Object.keys(d.records).length).length} of {c.drawers.length}</td>
        <td>{c.drawers.flatMap(d => Object.entries(d.records)).map(([k, n]) => `${label(k)} (${n.toLocaleString()})`).join(', ') || '—'}</td></tr>)}
    </tbody></table></div>
    <div className="records-filters">
      <label className="records-search">Cabinet <select value={q.cabinet} onChange={e => change({ cabinet: e.target.value })}>
        <option value="">All cabinets</option>
        {im.cabinets.filter(c => c.records).map(c => <option key={c.code} value={c.code}>{c.code} · {c.name}</option>)}
      </select></label>
      <label className="records-search">Season <select value={q.season} onChange={e => change({ season: e.target.value })}>
        <option value="">All seasons</option>
        {decades.map(d => <optgroup key={d} label={d}>{seasons.filter(s => s.slice(0, 3) + '0s' === d).map(s => <option key={s} value={s}>{s} ({im.seasons[s].toLocaleString()})</option>)}</optgroup>)}
        {im.seasons.none ? <option value="none">No season ({im.seasons.none.toLocaleString()})</option> : null}
      </select></label>
      <label className="records-search">School <select value={q.school} onChange={e => change({ school: e.target.value })}>
        <option value="">Any school</option>
        {im.schools.map(s => <option key={s.id} value={s.id}>{s.name}</option>)}
      </select></label>
    </div>
    <label className="records-search">Find a record <input type="search" value={q.text} placeholder="School, player, coach, game, poll, study…" onChange={e => change({ text: e.target.value })} /></label>
    {problem && <p role="alert">{problem}</p>}
    {found && <>
      {found.note && <p>{found.note}</p>}
      {found.school && !q.school && <p>School: {schoolName(found.school)} (all seasons).</p>}
      <ul className="records-results" aria-label="Matching records">
        {found.rows.length ? found.rows.map(r => <li key={r.id}><button type="button" className="link-button" onClick={() => void show(r.id)}>{r.title}</button> <small>{r.cabinet} › {label(r.drawer)} › {label(r.kind)}{r.seasons.length ? ` · ${r.seasons.join(', ')}` : ''}{r.synthetic ? ' · synthetic' : ''}{r.stale ? ' · update pending' : ''}</small></li>)
          : !found.note && <li>No public record matches.</li>}
      </ul>
      {found.more && <button type="button" className="link-button" onClick={() => setLimit(limit + PAGE)}>Show more records</button>}
      <small className="records-fetched">Index partitions opened for this question: {found.fetched.length || 'none (already loaded)'}.</small>
    </>}
    {open && <dl className="records-detail" aria-label="Record details">
      <dt>Record</dt><dd><code>{open.id}</code> · version {open.v}</dd>
      <dt>Title</dt><dd>{open.title}</dd>
      <dt>Filed in</dt><dd>{im.cabinets.find(c => c.code === open.cabinet)?.name} › {label(open.drawer)} › {label(open.kind)}</dd>
      <dt>Information type</dt><dd>{label(open.epistemic)} · {open.verification}{open.synthetic ? ' · synthetic demonstration fixture' : ''}</dd>
      {open.seasons.length > 0 && <><dt>Season</dt><dd>{open.seasons.join(', ')}</dd></>}
      <dt>Known since</dt><dd>{new Date(open.known_at).toLocaleString()}</dd>
      <dt>Content hash</dt><dd><code>{open.sha256.slice(0, 16)}…</code></dd>
      {open.stale && <><dt>Status</dt><dd>Update Pending: a fact this record depends on has a newer version.</dd></>}
      {open.payload_omitted && <><dt>Document</dt><dd>{open.payload_omitted.bytes.toLocaleString()} bytes, hash <code>{open.payload_omitted.sha256.slice(0, 16)}…</code>; not embedded in the browse index.</dd></>}
      {open.links.length > 0 && <><dt>Related records</dt><dd><ul className="records-links">{open.links.map(l => <li key={l.predicate + l.target}>{label(l.predicate)}: <button type="button" className="link-button" onClick={() => void show(l.target!)}>{l.title}</button></li>)}</ul></dd></>}
      {open.backlink_count > 0 && <><dt>Referenced by</dt><dd><ul className="records-links">{open.backlinks.map(l => <li key={l.predicate + l.source}>{label(l.predicate)}: <button type="button" className="link-button" onClick={() => void show(l.source!)}>{l.title}</button></li>)}</ul>
        {open.backlink_count > open.backlinks.length && <small>{open.backlinks.length} of {open.backlink_count.toLocaleString()} shown. Search by school, season or cabinet for the rest.</small>}</dd></>}
    </dl>}
    <StatExplain label="How the Records Room Works"><p>Every fact, forecast and finding is filed once, with a permanent ID, in one of 15 cabinets. Each change adds an immutable version; nothing is overwritten. Publication reads the current versions, writes a numbered generation, reads it back and checks every file's hash before any page uses it.</p>
      <p>The index is split into small partitions: by record ID, by search word, by school and by cabinet and season. A search opens only the partitions it needs and checks each one's hash, so the amount downloaded stays small as the archive grows. Very common words such as “game” narrow results from a school, season, cabinet or another word.</p>
      <p>Essential facts (games, kickoffs, results, rankings, the official field) publish without waiting for models or research. A forecast computed for an earlier version of a game is marked Update Pending instead of being silently reused. Restricted source material is never published; empty cabinets stay empty until a permitted source fills them.</p>
      <p>Sources: {catalog.sources.filter(s => !s.revoked).map(s => s.description || s.id).join('; ')}.</p></StatExplain>
  </section>
}
