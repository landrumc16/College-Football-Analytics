// Browser acceptance: the Teams page Season Recap (current and archived seasons) on phone and desktop with published data.
import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { readFileSync } from 'node:fs'
import { spawn } from 'node:child_process'
import { setTimeout as delay } from 'node:timers/promises'
import { chromium, devices } from 'playwright'
import { startAsDeclinedVisitor } from './consent-prompt.mjs'
import { chooseSection, openDestination } from './section-navigation.mjs'

// DASHBOARD_URL checks a published site (e.g. the Cloudflare mirror) against its own published recaps.
const live = process.env.DASHBOARD_URL
const PORT = 4231, base = live ? new URL('./', live).href : `http://127.0.0.1:${PORT}/`
const published = async path => live ? (await fetch(new URL(`${path}?check=${Date.now()}`, base))).json() : JSON.parse(await readFile(`web/dist/${path}`, 'utf8'))
const index = await published('season-recaps/index.json')
const cache = {}
for (const s of index.seasons.map(x => x.season)) cache[s] = await published(`season-recaps/${s}.json`)
const season = s => cache[s] ?? JSON.parse(readFileSync(`web/dist/season-recaps/${s}.json`, 'utf8'))
const latest = index.seasons[0].season, TEAM = 'Texas Tech', OLDER = 2024
const now = season(latest).schools[TEAM], older = season(OLDER).schools[TEAM]

async function openProfile(page, name) {
  await openDestination(page, 'Teams'); await chooseSection(page, 'Teams sections', 'Team Profiles')
  const choose = page.getByLabel('Choose School')
  await choose.fill(name)
  const option = page.getByRole('option', { name, exact: true })
  if (await option.count()) await option.first().click(); else await choose.press('Enter')
  await page.getByRole('heading', { name, level: 3, exact: true }).waitFor()
}

const server = live ? null : spawn('npm', ['run', 'preview', '--', '--host', '127.0.0.1', '--port', String(PORT), '--strictPort'], { cwd: 'web', stdio: 'ignore', detached: true })
let browser
try {
  for (let i = 0; i < 40; i++) { try { if ((await fetch(base)).ok) break } catch {} await delay(500) }
  browser = startAsDeclinedVisitor(await chromium.launch())
  for (const [label, options] of [['Android Pixel 7', { ...devices['Pixel 7'] }], ['390px', { viewport: { width: 390, height: 844 } }], ['1536px', { viewport: { width: 1536, height: 900 } }]]) {
    const page = await (await browser.newContext(options)).newPage()
    const errors = []; page.on('pageerror', e => errors.push(e.message))
    await page.goto(base, { waitUntil: 'networkidle' })
    await openProfile(page, TEAM)
    const recap = page.locator('section.season-recap')
    await recap.getByRole('heading', { name: 'Season Recap', level: 3 }).waitFor()
    await recap.getByText(now.headline.text, { exact: true }).waitFor()
    const facts = await recap.locator('.season-recap-facts').innerText()
    assert.match(facts, new RegExp(`${now.regular_season.wins}–${now.regular_season.losses}`), `${label}: regular-season record`)
    assert.match(facts, /Postseason/i, `${label}: postseason kept separately`)
    // The explanation and the week-by-week expectations are collapsed until opened.
    const why = recap.locator('details', { hasText: 'Why the Season Rates This Way' })
    assert.equal(await why.evaluate(d => d.open), false)
    await why.locator('summary').click()
    await why.getByText(now.summary[0], { exact: true }).waitFor()
    const timeline = recap.locator('details', { hasText: 'Expectations Through the Season' })
    await timeline.locator('summary').click()
    const rows = await timeline.locator('tbody tr').count()
    assert.equal(rows, now.in_season.points.length, `${label}: one row per expectation point`)
    const frame = await timeline.locator('.table-wrap').evaluate(e => ({ h: e.clientHeight, sh: e.scrollHeight }))
    if (rows > 12) assert.ok(frame.h < frame.sh, `${label}: a long timeline scrolls inside its frame`)
    // An archived season.
    await recap.getByLabel('Recap Season').selectOption(String(OLDER))
    // Wait for the archived file itself (a headline can read the same in two seasons).
    await recap.locator('.season-recap-status', { hasText: 'Final · archived' }).waitFor()
    await recap.getByText(older.headline.text, { exact: true }).waitFor()
    assert.match(await recap.locator('.season-recap-facts').innerText(), new RegExp(`${older.regular_season.wins}–${older.regular_season.losses}`), `${label}: archived season record`)
    // The reserved 2025 season shows results and history, with model expectations withheld.
    await recap.getByLabel('Recap Season').selectOption('2025')
    await recap.getByText('Withheld', { exact: true }).waitFor()
    await recap.getByText(/reserved validation sample/).waitFor()
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth > document.documentElement.clientWidth)
    assert.equal(overflow, false, `${label}: no horizontal overflow`)
    if (process.env.EVIDENCE) await recap.screenshot({ path: `${process.env.EVIDENCE}/season-recap-${label.replace(/\W+/g, '-')}.png` })
    assert.deepEqual(errors, [], `${label}: page errors`)
    await page.context().close()
    console.log(`Season Recap passed at ${label}`)
  }
  console.log('Season Recap acceptance passed')
} finally {
  await browser?.close()
  if (server) try { process.kill(-server.pid) } catch {}
}
