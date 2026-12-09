// Catalog-format fixtures for browser suites. A suite states its controlled data in the repository's own artifact formats;
// `knowledgeGeneration` files them with the unchanged importers into a scratch catalog (python -m cfa_knowledge fixture)
// and returns one verified generation (manifest, facts, catalog, research). `serveKnowledge` serves it to the app, and
// `legacyOnly` hides any staged generation so the existing-file path is tested on its own. Both paths run the same assertions.
import { spawnSync } from 'node:child_process'
import { mkdtempSync, readFileSync, readdirSync, statSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import path from 'node:path'

const repo = (rel) => JSON.parse(readFileSync(rel, 'utf8'))

/** A repository artifact with its rows replaced: metadata (retrieval times, sources) stays as filed. */
export const withGames = (rel, games) => ({ ...repo(rel), games })

export function knowledgeGeneration(spec) {
  const dir = mkdtempSync(path.join(tmpdir(), 'cfa-fixture-'))
  const specPath = path.join(dir, 'spec.json'), out = path.join(dir, 'out')
  writeFileSync(specPath, JSON.stringify(spec))
  const run = spawnSync(process.env.PYTHON || 'python3', ['-m', 'cfa_knowledge', 'fixture', '--spec', specPath, '--to', out],
    { env: { ...process.env, PYTHONPATH: 'src' }, encoding: 'utf8', timeout: 300_000 })
  if (run.status !== 0) throw Error(`fixture generation failed: ${run.stderr || run.error}`)
  const files = {}
  const read = (rel) => { for (const name of readdirSync(path.join(out, rel))) {
    const r = rel ? `${rel}/${name}` : name
    if (statSync(path.join(out, r)).isDirectory()) read(r); else files[r] = readFileSync(path.join(out, r))
  } }
  read('')
  return files
}

/** Serve a generation (or a function returning the current one) at knowledge/** (index partitions included). */
export async function serveKnowledge(target, generation) {
  await target.route('**/knowledge/**', r => {
    const files = typeof generation === 'function' ? generation() : generation
    const name = new URL(r.request().url()).pathname.split('/knowledge/').pop()
    if (!files?.[name]) return r.fulfill({ status: 404, body: '' })
    return r.fulfill({ status: 200, contentType: 'application/json', body: files[name] })
  })
}

/** The existing-file path: no Records Room generation, whatever is staged. */
export const legacyOnly = (target) => target.route('**/knowledge/**', r => r.fulfill({ status: 404, body: '' }))
