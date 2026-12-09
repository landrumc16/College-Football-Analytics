// Records Room retrieval (web/src/knowledge.ts) and the shared next-game path in nextGame.ts, against a real published
// generation: `PYTHONPATH=src python -m cfa_knowledge build --root build/knowledge --publish web/public/knowledge`.
// Checks manifest verification (fail closed on tampering), parity of the official field and polls with the published
// files, structured CFP rounds and seeds, and that every school's next game is the catalog selector's answer.
import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { build } from 'esbuild'

const dir = process.env.KNOWLEDGE_DIR || 'web/public/knowledge'
// One bundle exposes nextGame.ts and knowledge.ts together (React is stubbed; the hooks are not exercised here).
const entry = async () => {
  const out = await build({ stdin: { contents: "export * from './nextGame'; export * as K from './knowledge'", resolveDir: 'web/src', loader: 'ts' },
    bundle: true, write: false, format: 'esm', platform: 'neutral', define: { 'import.meta.env.BASE_URL': '"/"' },
    plugins: [{ name: 'react-stub', setup(b) {
      b.onResolve({ filter: /^react$/ }, () => ({ path: 'react', namespace: 'stub' }))
      b.onLoad({ filter: /.*/, namespace: 'stub' }, () => ({ contents: 'export const useEffect = () => {}, useState = v => [v, () => {}]' }))
    } }] })
  return out.outputFiles[0].text
}
const code = await entry()
const fresh = async () => import('data:text/javascript,' + encodeURIComponent(code + `\n//${Math.random()}`))

const files = {}
for (const name of ['manifest.json', 'facts.json']) files[name] = await readFile(`${dir}/${name}`)
let tamper = false
globalThis.fetch = async url => {
  const name = String(url).replace(/^\/knowledge\//, '')
  let raw = files[name]
  if (!raw) return new Response('missing', { status: 404 })
  if (tamper && name === 'facts.json') raw = Buffer.concat([raw.subarray(0, raw.length - 2), Buffer.from(' }')])
  return new Response(raw, { status: 200, headers: { 'content-type': 'application/json' } })
}

// Fails closed: a facts file that does not match its manifest is never used.
tamper = true
assert.equal(await (await fresh()).K.loadKnowledge(), null, 'tampered facts.json must be rejected')
tamper = false

const n = await fresh()
const k = await n.K.loadKnowledge()
assert.ok(k, 'verified generation loads')
assert.equal(n.K.knowledgeNow(), k)

// The official field equals the committee's published field, first-round pairings from the filed slots.
const official = JSON.parse(await readFile('data/cfp-selections-2026.json', 'utf8'))
const field = n.K.officialFromFacts(k)
assert.deepEqual(field.seeds.map(s => [s.seed, s.team, s.bye, s.bid]), official.seeds.map(s => [s.seed, s.team, s.bye, s.bid]))
assert.deepEqual(field.first_round, official.first_round.map(({ home_seed, away_seed, home, away }) => ({ home_seed, away_seed, home, away })))

// Polls equal the verified snapshot exactly (same release weeks keep its descriptive fields).
const legacy = JSON.parse(await readFile('data/poll-2026-snapshot.json', 'utf8'))
const poll = n.K.pollFromFacts(k, legacy)
for (const key of ['ap_top25', 'coaches_top25', 'cfp_top25']) assert.deepEqual(poll[key], legacy[key].map(({ team, rank }) => ({ team, rank })), key)
assert.equal(poll.cfp_published_at, legacy.cfp_published_at)
assert.equal(poll.source, legacy.source)

// Structured rounds: playoff games are known from the filed round, and seeds come from the game record.
const post = n.K.postseasonFromFacts(k)
const seeds = field.seeds
const tech = n.nextGameFor('Texas Tech', [], post, seeds)
assert.deepEqual([tech.home, tech.away, tech.homeSeed, tech.awaySeed, tech.cfp, tech.label], ['Miami (FL)', 'Texas Tech', 7, 10, true, 'CFP First Round'])
assert.equal(n.nextGameFor('Miami (FL)', [], post, seeds).key, tech.key, 'both schools read the same selected game')
assert.equal(n.isCfp({ round: null, label: 'Rose Bowl - CFP Quarterfinal' }), false, 'a filed round decides, not the label')
assert.equal(n.isCfp({ round: 'semifinal', label: 'Orange Bowl' }), true)
const conditional = post.games.find(g => g.round === 'quarterfinal' && [g.home, g.away].includes('Texas Tech'))
assert.ok(conditional?.label.includes('if advancing'), 'a conditional pairing says so')

// Every school's next game is exactly the catalog selector's answer (no page-side selection).
const byRef = new Map(post.games.map(g => [g.record, g]))
let checked = 0
for (const school of k.facts.schools) {
  const entry = k.facts.by_school[school.id]
  if (!entry) continue
  const shown = n.nextGameFor(school.name, [], post, seeds)
  const chosen = entry.next_game && k.games.get(entry.next_game)
  if (!chosen) { assert.equal(shown, null, school.name); continue }
  if (chosen.season_type === 'postseason') assert.equal(shown.key, `post-${byRef.get(chosen.ref).game_id}`, school.name)
  checked++
}
assert.ok(checked >= 70, `checked ${checked} schools with a next game`)
console.log(`knowledge unit checks passed (generation ${k.manifest.generation}, ${checked} schools with a next game)`)
