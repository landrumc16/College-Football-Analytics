// On-demand retrieval from the Records Room's partitioned index (src/cfa_knowledge/index.py). Only the partitions a
// question needs are fetched, and each one is checked against the SHA-256 in the index manifest, which is itself checked
// against the generation manifest. Nothing here downloads the whole records room. Schema 2 partitions are stored
// gzip-compressed; the stored bytes are verified, then decompressed, and the decoded JSON is verified as well.
import { verifiedFile, type Manifest } from './knowledge'

export type Row = { id: string; v: number; kind: string; cabinet: string; drawer: string; title: string; synthetic: boolean
  seasons: string[]; stale: boolean }
export type Link = { predicate: string; target?: string; source?: string; title: string; kind: string; dependency?: boolean }
export type FullRecord = Row & { sha256: string; epistemic: string; verification: string; known_at: string; facets: Record<string, string[]>; valid_from: string | null; event_at: string | null
  payload: unknown; payload_omitted?: { bytes: number; sha256: string; reason: string }
  stale_dependencies: { record_id: string; pinned_version: number; current_version: number }[]
  links: Link[]; backlinks: Link[]; backlink_count: number }
export type Cabinet = { code: string; name: string; records: number; drawers: { drawer: string; record_types: string[]; records: Record<string, number> }[] }
type Part = { sha256: string; bytes: number; path?: string; raw_sha256?: string; raw_bytes?: number }
export type IndexManifest = { schema: 'cfa-knowledge-index/1' | 'cfa-knowledge-index/2'; current_season: number; records: number; cabinets: Cabinet[]
  seasons: Record<string, number>; schools: { id: string; name: string; records: number; decades: Record<string, number> }[]
  shards: { records: number; search: number; school: number }; broad_words: Record<string, number>
  browse: Record<string, Record<string, { records: number; pages: string[] }>>; files: Record<string, Part> }
export type Query = { text: string; cabinet: string; season: string; school: string }
export type Found = { rows: Row[]; note: string | null; school: string | null; more: boolean; fetched: string[] }

const encoder = new TextEncoder(), decoder = new TextDecoder()
const hex = (buf: ArrayBuffer) => [...new Uint8Array(buf)].map(b => b.toString(16).padStart(2, '0')).join('')

const sha = async (buf: ArrayBuffer) => hex(await crypto.subtle.digest('SHA-256', buf))

/** One partition's decoded JSON bytes, fetched once. Schema 2 stores gzip: the stored bytes must match `sha256`, then the
 *  decompressed bytes `raw_sha256`. A host that decodes gzip in transit (Content-Encoding) delivers the JSON itself, which
 *  must then match `raw_sha256`. Schema 1 partitions are plain JSON matching `sha256`. Anything else is refused. */
async function verifiedPart(path: string, meta: Part | undefined): Promise<ArrayBuffer> {
  const r = await fetch(import.meta.env.BASE_URL + 'knowledge/' + path, { cache: 'no-store' })
  if (!meta || !r.ok) throw Error(path + ' unavailable')
  const got = await r.arrayBuffer()
  const rawOk = async (raw: ArrayBuffer) => !!meta.raw_sha256 && raw.byteLength === meta.raw_bytes && await sha(raw) === meta.raw_sha256
  if (got.byteLength === meta.bytes && await sha(got) === meta.sha256) {
    if (!meta.path?.endsWith('.gz')) return got
    if (typeof DecompressionStream === 'undefined') throw Error('This browser cannot open compressed Records Room partitions')
    const raw = await new Response(new Blob([got]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()
    if (await rawOk(raw)) return raw
    throw Error(path + ' does not decode to its manifest')
  }
  if (await rawOk(got)) return got
  throw Error(path + ' does not match its manifest')
}

/** The builder's word rule: lower-case [a-z0-9]+ (apostrophe suffix kept), two or more characters, '&' read as 'and'. */
export const words = (text: string) => [...new Set(text.toLowerCase().replace(/&/g, ' and ').match(/[a-z0-9]+(?:'[a-z]+)?/g) ?? [])].filter(w => w.length >= 2)

export async function bucket(key: string, n: number) {
  const hex = [...new Uint8Array(await crypto.subtle.digest('SHA-256', encoder.encode(key)))].slice(0, 4).map(b => b.toString(16).padStart(2, '0')).join('')
  return parseInt(hex, 16) % n
}

export class RecordsIndex {
  readonly fetched: string[] = []
  private parts = new Map<string, Promise<unknown>>()
  private constructor(private generation: Manifest, private dir: string, readonly manifest: IndexManifest) {}

  static async open(generation: Manifest & { index?: string }) {
    if (!generation.index) throw Error('This generation has no partitioned index')
    const manifest = JSON.parse(decoder.decode(await verifiedFile(generation.index, generation))) as IndexManifest
    if (manifest.schema !== 'cfa-knowledge-index/1' && manifest.schema !== 'cfa-knowledge-index/2') throw Error('Unknown index')
    return new RecordsIndex(generation, generation.index.replace(/manifest\.json$/, ''), manifest)
  }

  /** One partition, verified against the index manifest; fetched at most once per page view. */
  part<T>(name: string): Promise<T> {
    if (!this.parts.has(name)) {
      const meta = this.manifest.files[name]
      const load = async () => {
        if (!meta) throw Error(name + ' unavailable')
        const raw = await verifiedPart(this.dir + (meta.path ?? name), meta)
        this.fetched.push(name)
        return JSON.parse(decoder.decode(raw))
      }
      this.parts.set(name, load())
    }
    return this.parts.get(name) as Promise<T>
  }

  async record(id: string): Promise<FullRecord | null> {
    const shard = `records/r${String(await bucket(id, this.manifest.shards.records)).padStart(3, '0')}.json`
    return (await this.part<Record<string, FullRecord>>(shard))[id] ?? null
  }

  /** A school named in the text (longest whole-word name match), so "Texas Tech Miami" reads as Texas Tech + "miami". */
  schoolIn(text: string): { id: string; rest: string[] } | null {
    const ws = words(text)
    let best: { id: string; size: number; at: number } | null = null
    for (const s of this.manifest.schools) {
      const name = words(s.name)
      if (!name.length) continue
      for (let at = 0; at + name.length <= ws.length; at++)
        if (name.every((w, i) => ws[at + i] === w) && (!best || name.length > best.size)) best = { id: s.id, size: name.length, at }
    }
    return best && { id: best.id, rest: ws.filter((_, i) => i < best!.at || i >= best!.at + best!.size) }
  }

  /** One school's rows for one decade ("2010s", or "none" for records without a season). */
  private async schoolRows(id: string, decade: string) {
    const key = `${id}|${decade}`
    const f = await this.part<{ schools: Record<string, string[]>; rows: Record<string, Row> }>(`school/s${String(await bucket(key, this.manifest.shards.school)).padStart(3, '0')}.json`)
    return (f.schools[key] ?? []).map(i => f.rows[i])
  }

  /** IDs posted under every one of the words (null when no word is given). */
  private async postedIds(ws: string[]): Promise<Set<string> | null> {
    let ids: string[] | null = null
    for (const w of ws) {
      const hit = new Set((await this.posted(w)).map(r => r.id))
      ids = ids === null ? [...hit] : (ids as string[]).filter((i: string) => hit.has(i))
    }
    return ids && new Set(ids)
  }

  private async posted(word: string) {
    const f = await this.part<{ terms: Record<string, string[]>; rows: Record<string, Row> }>(`search/t${String(await bucket(word, this.manifest.shards.search)).padStart(3, '0')}.json`)
    return (f.terms[word] ?? []).map(i => f.rows[i])
  }

  /** Answer a question from the fewest partitions: a school's partition, word postings, or cabinet × season pages. */
  async find(q: Query, limit: number): Promise<Found> {
    const start = this.fetched.length
    const named = q.school ? { id: q.school, rest: words(q.text) } : this.schoolIn(q.text)
    const ws = named ? named.rest : words(q.text)
    const selective = ws.filter(w => !(w in this.manifest.broad_words)), broad = ws.filter(w => w in this.manifest.broad_words)
    const keep = (r: Row) => (!q.cabinet || r.cabinet === q.cabinet)
      && (!q.season || (q.season === 'none' ? !r.seasons.length : r.seasons.includes(q.season)))
      && (!broad.length || broad.every(w => words(r.title).includes(w)))
    let rows: Row[] | null = null, more = false, note: string | null = null
    if (/^urn:cfa:/.test(q.text.trim())) {
      const r = await this.record(q.text.trim())
      rows = r ? [r] : []
    } else if (named) {
      // The school's decades, newest first (only the season's decade when one is chosen), until enough rows match.
      const ids = await this.postedIds(selective)
      const decades = Object.keys(this.manifest.schools.find(s => s.id === named.id)?.decades ?? {})
        .filter(d => !q.season || d === (q.season === 'none' ? 'none' : q.season.slice(0, 3) + '0s')).sort((a, b) => b.localeCompare(a))
      const seen = new Set<string>()
      rows = []
      for (let i = 0; i < decades.length; i++) {
        for (const r of await this.schoolRows(named.id, decades[i])) if (!seen.has(r.id) && (!ids || ids.has(r.id)) && keep(r)) { seen.add(r.id); rows.push(r) }
        if (rows.length > limit) { more = true; break }
      }
    } else if (selective.length) {
      for (const w of selective) {
        const hits = await this.posted(w), ids = new Set(hits.map(r => r.id))
        rows = rows ? rows.filter(r => ids.has(r.id)) : hits
      }
      rows = rows!.filter(keep)
    } else if (q.cabinet || q.season) {
      // Browse: page through cabinet × season partitions until enough rows match.
      const cabinets = q.cabinet ? [q.cabinet] : Object.keys(this.manifest.browse)
      const pages = cabinets.flatMap(c => Object.entries(this.manifest.browse[c] ?? {})
        .filter(([s]) => !q.season || s === q.season).sort(([a], [b]) => b.localeCompare(a)).flatMap(([, p]) => p.pages))
      const seen = new Set<string>()
      rows = []
      for (let i = 0; i < pages.length; i++) {
        const page = await this.part<{ rows: Row[] }>(pages[i])
        for (const r of page.rows) if (!seen.has(r.id) && keep(r)) { seen.add(r.id); rows.push(r) }
        if (rows.length > limit) { more = i < pages.length - 1 || rows.length > limit; break }
      }
    } else if (broad.length) {
      note = `${broad.map(w => `“${w}” appears in ${this.manifest.broad_words[w].toLocaleString()} records`).join('; ')}. Add a school, season, cabinet or a more specific word.`
      rows = []
    } else rows = []
    const order = (r: Row) => r.seasons.length ? r.seasons[r.seasons.length - 1] : '0000'
    rows.sort((a, b) => order(b).localeCompare(order(a)) || a.title.localeCompare(b.title) || a.id.localeCompare(b.id))
    more ||= rows.length > limit
    return { rows: rows.slice(0, limit), note, school: named?.id ?? null, more, fetched: this.fetched.slice(start) }
  }
}
