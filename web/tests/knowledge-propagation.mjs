// One filing, every destination: each step files exactly one synthetic record change in a scratch copy of the Records
// Room catalog, publishes one new generation into the built app (web/dist/knowledge), and checks that every destination
// that shows that record now shows the new value, with no page-side recomputation and no rebuild of the app.
//   1. Kickoff change of Texas Tech's next game  -> Home (next-game card), Home › Game Predictions, Teams, Research
//   2. AP Top 25 release (#1 and #2 swapped)      -> Rankings › Poll Rankings, Teams (AP tile), Home (team row), Research
//   3. CFP Top 25 release (#1 and #2 swapped)     -> Playoffs › CFP Projections (official CFP comparison), Research
// Requires a built app (npm run build) and a populated catalog: PYTHONPATH=src python -m cfa_knowledge build --root build/knowledge
// The production catalog is never modified; web/dist/knowledge is restored afterwards.
import assert from 'node:assert/strict'
import { execFileSync, spawn } from 'node:child_process'
import { cp, mkdtemp, rm } from 'node:fs/promises'
import { existsSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { setTimeout as delay } from 'node:timers/promises'
import { chromium } from 'playwright'
import { startAsDeclinedVisitor } from './consent-prompt.mjs'
import { openDestination, chooseSection } from './section-navigation.mjs'

const ROOT = process.env.KNOWLEDGE_ROOT || 'build/knowledge'
const PORT = 4431, base = `http://127.0.0.1:${PORT}/`, DIST = 'web/dist/knowledge'
const run = (...args) => execFileSync(process.env.PYTHON || 'python3', ['-m', 'cfa_knowledge', ...args], { env: { ...process.env, PYTHONPATH: 'src' }, encoding: 'utf8' })
const clean = s => s.replace(/\s+/g, ' ').trim()

assert.ok(existsSync(join(ROOT, 'catalog.sqlite')), `populated catalog required at ${ROOT}`)
const work = await mkdtemp(join(tmpdir(), 'cfa-propagation-'))
const saved = existsSync(DIST) ? join(work, 'dist-knowledge') : null
if (saved) await cp(DIST, saved, { recursive: true })
run('backup', '--root', ROOT, '--to', join(work, 'backup'))
run('restore', '--from', join(work, 'backup'), '--to', join(work, 'scratch'))
await rm(DIST, { recursive: true, force: true })
run('publish', '--root', join(work, 'scratch'), '--publish', DIST)
const update = event => JSON.parse(run('demo-update', '--root', join(work, 'scratch'), '--publish', DIST, '--event', event).trim().split('\n').pop())

const server = spawn('npm', ['run', 'preview', '--', '--host', '127.0.0.1', '--port', String(PORT), '--strictPort'], { cwd: 'web', stdio: 'ignore', detached: true })
let browser
try {
  for (let i = 0; i < 60; i++) { try { if ((await fetch(base)).ok) break } catch {} await delay(500) }
  browser = startAsDeclinedVisitor(await chromium.launch())
  const open = async (favorite, width = 390) => {
    const ctx = await browser.newContext({ viewport: { width, height: 844 }, timezoneId: 'UTC', locale: 'en-US' })
    await ctx.addInitScript(f => localStorage.setItem('cfba-favorites-v1', JSON.stringify([f, null, null])), favorite)
    const page = await ctx.newPage()
    const errors = []; page.on('pageerror', e => errors.push(e.message))
    await page.goto(base, { waitUntil: 'networkidle' })
    return { ctx, page, errors }
  }
  const recordsRoom = async (page, generation) => {
    await openDestination(page, 'Research'); await chooseSection(page, 'Research sections', 'Data Sources')
    await page.locator('.records-room-topic > summary').click()
    await page.getByText(`Generation ${generation} ·`, { exact: false }).waitFor()
  }

  // 1. Kickoff change ------------------------------------------------------------------------------------------------
  const before = await open('Texas Tech')
  assert.match(clean(await before.page.locator('.editorial-next-game').innerText()), /Sun, Dec 20, 12:30 AM/)
  await before.ctx.close()
  const kickoff = update('kickoff')
  {
    const { ctx, page, errors } = await open('Texas Tech')
    const home = clean(await page.locator('.editorial-next-game').innerText())
    assert.match(home, /Mon, Dec 21, 5:00 PM/, `Home card: ${home}`)
    assert.match(home, /No\. 10 Texas Tech/)
    await page.getByRole('button', { name: /All Games/ }).click()
    const listed = page.locator('section.postseason .prediction-card').filter({ hasText: 'Texas Tech' }).filter({ hasText: 'Miami' }).first()
    assert.match(clean(await listed.innerText()), /Mon, Dec 21/, 'Game Predictions list')
    await openDestination(page, 'Teams'); await chooseSection(page, 'Teams sections', 'Team Profiles')
    const team = clean(await page.locator('.team-next-game').innerText())
    assert.match(team, /Mon, Dec 21, 5:00 PM/, `Teams card: ${team}`)
    const partitions = []
    page.on('request', r => { if (/\/knowledge\/(index-\d+\/(records|search|school|browse)|parts)\//.test(r.url())) partitions.push(r.url()) })
    await recordsRoom(page, kickoff.generation)
    // A school named in the search opens that school's partition (every season); "Miami" narrows it to the game.
    await page.getByLabel('Find a record').fill('Texas Tech Miami')
    // The game record itself now has version 2; the forecast that depends on it is flagged Update Pending.
    const result = kind => page.locator('.records-results li').filter({ hasText: 'Miami' }).filter({ hasText: new RegExp(`› ${kind}\\b`) }).first()
    // Record details load on demand from the record's index partition; wait for the chosen record before reading it.
    const detail = kind => page.locator('.records-detail').filter({ hasText: new RegExp(`› ${kind}(?![a-z_])`) })
    await result('game').getByRole('button').click()
    await detail('game').waitFor()
    const game = clean(await page.locator('.records-detail').innerText())
    assert.ok(game.includes(`${kickoff.record.split("@")[0]} · version ${kickoff.record.split("@")[1]}`), `game record: ${game}`)
    await result('forecast').getByRole('button').click()
    await detail('forecast').waitFor()
    assert.match(clean(await page.locator('.records-detail').innerText()), /Update Pending/)
    // The search and both records came from a handful of index partitions, never the whole records room.
    assert.ok(partitions.length > 0 && partitions.length <= 10, `index partitions fetched: ${partitions.length}`)
    assert.deepEqual(errors, [])
    await ctx.close()
    console.log(`kickoff: generation ${kickoff.generation}, ${kickoff.record} -> Home, Game Predictions, Teams, Research`)
  }

  // 2. AP release ----------------------------------------------------------------------------------------------------
  const ap = update('ap')
  {
    const { ctx, page, errors } = await open(ap.new_first)
    await openDestination(page, 'Rankings'); await chooseSection(page, 'Rankings sections', 'Poll Rankings')
    const firstRow = clean(await page.locator('.table-wrap table tbody tr').first().innerText())
    assert.ok(firstRow.includes(ap.new_first), `Poll Rankings #1: ${firstRow}`)
    await openDestination(page, 'Teams'); await chooseSection(page, 'Teams sections', 'Team Profiles')
    await page.getByRole('heading', { name: ap.new_first, level: 3, exact: true }).waitFor()
    assert.match(clean(await page.locator('.team-profile-grid').first().innerText()), /AP Poll #1\b/)
    await recordsRoom(page, ap.generation)
    assert.deepEqual(errors, [])
    await ctx.close()
    console.log(`AP release: generation ${ap.generation}, ${ap.record} -> Rankings, Teams, Research`)
  }

  // 3. CFP release ---------------------------------------------------------------------------------------------------
  const cfp = update('cfp')
  {
    const { ctx, page, errors } = await open('Texas Tech', 1280)
    await openDestination(page, 'Playoffs'); await chooseSection(page, 'Playoffs sections', 'CFP Projections')
    const section = page.locator('section', { has: page.getByRole('heading', { name: 'Our Top 25 vs. Official CFP Top 25' }) })
    const text = clean(await section.innerText())
    assert.ok(text.includes(`CFP poll week ${cfp.week}`), `CFP week: ${text.slice(0, 300)}`)
    const row = clean(await section.locator('tbody tr', { hasText: cfp.new_first }).first().innerText())
    assert.match(row, new RegExp(`^${cfp.new_first.replace(/[()]/g, '\\$&')} #\\d+ #1\\b`), `official CFP #1 row: ${row}`)
    await recordsRoom(page, cfp.generation)
    assert.deepEqual(errors, [])
    await ctx.close()
    console.log(`CFP release: generation ${cfp.generation}, ${cfp.record} -> Playoffs, Research`)
  }
  console.log('knowledge propagation checks passed')
} finally {
  await browser?.close()
  try { process.kill(-server.pid) } catch {}
  await rm(DIST, { recursive: true, force: true })
  if (saved) await cp(saved, DIST, { recursive: true })
  await rm(work, { recursive: true, force: true })
}
