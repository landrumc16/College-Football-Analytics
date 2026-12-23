// Issue #230: a new verified score stays visible when the Records Room library is delayed, unavailable or disabled.
// The app merges the library generation with the other approved publication paths game by game (nextGame.ts
// mergePostseason) and never prefers older library information over a newer verified result.
// Scenarios, at a phone width and the desktop width, on the staged build (web/dist):
//   - library current: the generation already holds the final (control);
//   - library delayed or switched off (RECORDS_ROOM_PUBLIC=off leaves the last release in place): the served
//     generation is older and still lists the game unplayed, while the postseason file and rapid results have the final;
//   - library delayed and bracket calculation behind: only the rapid results feed has the score;
//   - library unavailable: no generation (404);
//   - library failed verification: facts that do not match their manifest (fails closed).
// In each: Playoffs shows the result with the winner advancing, Teams adds it to the loser's record, and no page errors.
import assert from 'node:assert/strict'
import { spawn } from 'node:child_process'
import { createHash } from 'node:crypto'
import { readFile } from 'node:fs/promises'
import { setTimeout as delay } from 'node:timers/promises'
import { chromium } from 'playwright'
import { startAsDeclinedVisitor } from './consent-prompt.mjs'
import { chooseSchool, chooseSection, openDestination } from './section-navigation.mjs'
import { knowledgeGeneration, legacyOnly, serveKnowledge } from './knowledge-fixture.mjs'

const PORT = 4398, base = `http://127.0.0.1:${PORT}/`
const fast = JSON.parse(await readFile('web/dist/fast-results.json', 'utf8'))
const postseason = JSON.parse(await readFile('web/dist/postseason-2026.json', 'utf8'))
const current = knowledgeGeneration({})
const facts = JSON.parse(current['facts.json'])
const manifest = JSON.parse(current['manifest.json'])

// A CFP game with a verified, undisputed rapid result that names the same teams as the filed game.
const shown = fast.events.filter(e => e.status !== 'disputed')
const game = facts.games.find(g => g.season_type === 'postseason' && g.round && shown.some(e => String(e.game_id) === String(g.provider_game_id) && e.home === g.home && e.away === g.away))
assert.ok(game, 'the staged data needs a CFP game with a verified rapid result')
const result = shown.find(e => String(e.game_id) === String(game.provider_game_id))
const winner = result.home_score > result.away_score ? result.home : result.away
const loser = winner === result.home ? result.away : result.home
const line = `${result.away} ${result.away_score}, ${result.home} ${result.home_score} · ${winner} advances`

// The same generation as it was before the result was filed: the game unplayed and still each school's next game.
function generation(transform) {
  const f = structuredClone(facts), m = structuredClone(manifest)
  transform(f, m)
  const raw = Buffer.from(JSON.stringify(f))
  m.files['facts.json'] = { ...m.files['facts.json'], bytes: raw.length, sha256: createHash('sha256').update(raw).digest('hex') }
  return { ...current, 'manifest.json': Buffer.from(JSON.stringify(m)), 'facts.json': raw }
}
const older = generation((f, m) => {
  const g = f.games.find(x => x.id === game.id)
  Object.assign(g, { completed: false, home_score: null, away_score: null }); delete g.result_status; delete g.result_source
  for (const school of Object.values(f.by_school)) if ([g.home_id, g.away_id].includes(school.id) || [g.home, g.away].includes(school.name)) school.next_game = g.id
  m.published_at = new Date(Date.parse(result.observed_at) - 3_600_000).toISOString()
})
// The library after filing the result (control): the final with its standing and source.
const filed = generation(f => Object.assign(f.games.find(x => x.id === game.id), { completed: true, home_score: result.home_score, away_score: result.away_score,
  result_status: result.status, result_source: result.source }))
const tampered = { ...older, 'facts.json': Buffer.concat([older['facts.json'].subarray(0, older['facts.json'].length - 1), Buffer.from(' ')]) }
// The postseason file before the bracket calculation applied the result.
const behind = { ...postseason, games: postseason.games.map(g => String(g.game_id) === String(game.provider_game_id) ? { ...g, completed: false, home_score: null, away_score: null } : g) }

const scenarios = [
  ['library current', filed, null],
  ['library delayed or switched off', older, null],
  ['library delayed, bracket calculation behind', older, behind],
  ['library unavailable', null, behind],
  ['library failed verification', tampered, behind]]

const server = spawn('npx', ['vite', 'preview', '--host', '127.0.0.1', '--port', String(PORT), '--strictPort'], { cwd: 'web', stdio: 'ignore', detached: true })
let browser
try {
  for (let i = 0; i < 60; i++) { try { if ((await fetch(base)).ok) break } catch {} await delay(300) }
  browser = startAsDeclinedVisitor(await chromium.launch())
  for (const [name, knowledge, file] of scenarios) for (const width of [390, 1536]) {
    const context = await browser.newContext({ viewport: { width, height: width === 1536 ? 900 : 844 } })
    await context.route('**/*', r => ['127.0.0.1', 'localhost'].includes(new URL(r.request().url()).hostname) ? r.continue() : r.abort())
    if (knowledge) await serveKnowledge(context, knowledge); else await legacyOnly(context)
    if (file) await context.route('**/postseason-2026.json', r => r.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(file) }))
    const page = await context.newPage(); page.setDefaultTimeout(20000)
    const errors = []; page.on('pageerror', e => errors.push(e.message))
    await page.goto(base, { waitUntil: 'networkidle' })
    await openDestination(page, 'Playoffs'); await chooseSection(page, 'Playoffs sections', 'CFP Projections')
    const table = page.locator('section', { has: page.getByRole('heading', { name: 'Official Opening-Round Matchups' }) })
    await table.getByText(line, { exact: true }).waitFor()
    await openDestination(page, 'Teams'); await chooseSection(page, 'Teams sections', 'Team Profiles')
    await chooseSchool(page, 'Choose School', loser)
    const record = page.locator('#profile-panel > .team-profile-grid .team-profile-tile', { hasText: 'Record' }).locator('strong')
    await page.waitForFunction(() => /postseason \d+–[1-9]/.test(document.querySelector('#profile-panel > .team-profile-grid')?.textContent || ''))
    assert.match(await record.first().innerText(), /\(postseason \d+–[1-9]\d*\)/, `${name}: ${loser}'s record includes the result`)
    assert.deepEqual(errors, [], `${name}: page errors`)
    console.log(`${width}px, ${name}: "${line}" shown; ${loser} record ${await record.first().innerText()}`)
    await context.close()
  }
  console.log('LIBRARY FALLBACK: PASSED (new scores stay visible when the library is delayed, unavailable, switched off or fails verification)')
} finally {
  if (browser) await browser.close()
  try { process.kill(-server.pid, 'SIGTERM') } catch { server.kill() }
}
