// Partitioned Records Room retrieval (web/src/recordsIndex.ts) against a real published generation with full history:
//   PYTHONPATH=src python -m cfa_knowledge build --root build/knowledge --publish <dir>; KNOWLEDGE_DIR=<dir> node web/tests/records-index-unit.mjs
// Checks that each question opens only the partitions it needs (never the whole records room), that every historical
// record is individually retrievable, that related-record navigation works, and that a tampered partition is refused.
import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { build } from 'esbuild'

const dir = process.env.KNOWLEDGE_DIR || 'web/public/knowledge'
const out = await build({ stdin: { contents: "export * from './recordsIndex'; export * as K from './knowledge'", resolveDir: 'web/src', loader: 'ts' },
  bundle: true, write: false, format: 'esm', platform: 'neutral', define: { 'import.meta.env.BASE_URL': '"/"' },
  plugins: [{ name: 'react-stub', setup(b) {
    b.onResolve({ filter: /^react$/ }, () => ({ path: 'react', namespace: 'stub' }))
    b.onLoad({ filter: /.*/, namespace: 'stub' }, () => ({ contents: 'export const useEffect = () => {}, useState = v => [v, () => {}]' }))
  } }] })
const code = out.outputFiles[0].text
const fresh = async () => import('data:text/javascript,' + encodeURIComponent(code + `\n//${Math.random()}`))

let bytes = 0, requests = 0, tamper = null
globalThis.fetch = async url => {
  const name = String(url).replace(/^\/knowledge\//, '')
  let raw
  try { raw = await readFile(`${dir}/${name}`) } catch { return new Response('missing', { status: 404 }) }
  if (tamper && name.endsWith(tamper)) raw = Buffer.concat([raw.subarray(0, raw.length - 1), Buffer.from(' ')])
  bytes += raw.length; requests++
  return new Response(raw, { status: 200, headers: { 'content-type': 'application/json' } })
}
const measure = async (label, fn) => {
  bytes = 0; requests = 0
  const result = await fn()
  console.log(`${label}: ${requests} files, ${(bytes / 1e6).toFixed(2)} MB stored`)
  return { result, bytes, requests }
}

const m = await fresh()
const generation = await m.K.loadManifest()
assert.ok(generation.index, 'the generation names its index')
const indexDir = generation.index.replace(/manifest\.json$/, '')
const { result: idx, bytes: openBytes } = await measure('open index', () => m.RecordsIndex.open(generation))
assert.ok(idx.manifest.records > 50_000, 'every public record is counted')
assert.ok(openBytes < 400_000, `the index manifest is small (${openBytes})`)
// Stored bytes of the record, search and school partitions, from the verified manifest (they may live in shared parts/).
const total = Object.entries(idx.manifest.files).filter(([n]) => /^(records|search|school)\//.test(n)).reduce((t, [, m]) => t + m.bytes, 0)

// A school named in the text opens that school's partition (all seasons); another word narrows it.
const tech = idx.manifest.schools.find(s => s.name === 'Texas Tech')
const q = (patch) => ({ text: '', cabinet: '', season: '', school: '', ...patch })
const { result: miami, bytes: b1, requests: r1 } = await measure('"Texas Tech Miami"', () => idx.find(q({ text: 'Texas Tech Miami' }), 60))
assert.equal(miami.school, tech.id)
assert.ok(miami.rows.length > 0 && miami.rows.every(r => /miami/i.test(r.title)), 'every row names Miami')
const decades = Object.keys(tech.decades).length
assert.ok(r1 <= 1 + decades && b1 < total / 20, `one posting partition plus at most one partition per decade of the school, a small share of the index (${r1} files, ${b1} of ${total} bytes)`)

// Historical records are individually discoverable: a 2016 Texas Tech game, by school + season.
const { result: hist } = await measure('Texas Tech, 2016 season', () => idx.find(q({ school: tech.id, season: '2016' }), 200))
const game2016 = hist.rows.find(r => r.kind === 'game')
assert.ok(game2016 && hist.rows.every(r => r.seasons.includes('2016')), '2016 games of Texas Tech are listed')
const { result: rec, requests: r2 } = await measure('open one 2016 record', () => idx.record(game2016.id))
assert.equal(rec.id, game2016.id); assert.ok(r2 <= 1)
assert.ok(rec.payload && rec.sha256 && rec.facets.season.includes('2016'))

// Related-record navigation: links and backlinks resolve to records in their own shards.
const linked = rec.links[0]
assert.ok(linked, 'the game links to related records')
const target = await idx.record(linked.target)
assert.equal(target.id, linked.target)
assert.ok(target.backlink_count >= 1)

// Exact ID lookup, cabinet × season browsing, and broad words.
assert.equal((await idx.find(q({ text: game2016.id }), 10)).rows[0].id, game2016.id)
const { result: browse, requests: r3 } = await measure('browse ST 2019', () => idx.find(q({ cabinet: 'ST', season: '2019' }), 60))
assert.ok(browse.rows.length === 60 && browse.more && browse.rows.every(r => r.cabinet === 'ST' && r.seasons.includes('2019')))
assert.ok(r3 <= 2, 'browsing opens one page at a time')
const broad = await idx.find(q({ text: 'game' }), 60)
assert.ok(broad.note?.includes('“game” appears in') && broad.rows.length === 0, 'a very common word alone asks for a narrower question')
const narrowed = await idx.find(q({ text: 'game', season: '2025', cabinet: 'ST' }), 60)
assert.ok(narrowed.rows.length > 0 && narrowed.rows.every(r => /\bgame\b/i.test(r.title)))

// A partition that does not match its manifest is never used.
const fresh2 = await fresh()
const idx2 = await fresh2.RecordsIndex.open(await fresh2.K.loadManifest())
const shard = `records/r${String(await fresh2.bucket(game2016.id, idx2.manifest.shards.records)).padStart(3, '0')}.json`
tamper = idx2.manifest.files[shard].path ?? shard
await assert.rejects(idx2.record(game2016.id), /does not match/)
tamper = null
console.log(`records index checks passed (${idx.manifest.records.toLocaleString()} records; ${(total / 1e6).toFixed(0)} MB of record, search and school partitions, none downloaded whole)`)
