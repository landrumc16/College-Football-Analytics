// Browser acceptance: a fan finds the favorite team's next game, including CFP games, on Home, Teams and Game Predictions,
// and Home follows a change of favorite (Android Pixel 7, 390px and 1536px). The postseason file is a controlled fixture built
// from the staged report's official field (one game with a confirmed kickoff); before selections only Home's regular-season
// behaviour is asserted.
import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { spawn } from 'node:child_process'
import { setTimeout as delay } from 'node:timers/promises'
import { chromium, devices } from 'playwright'
import { startAsDeclinedVisitor } from './consent-prompt.mjs'
import { chooseSection, openDestination } from './section-navigation.mjs'
import { knowledgeGeneration, legacyOnly, serveKnowledge, withGames } from './knowledge-fixture.mjs'

const PORT = 4215, base = `http://127.0.0.1:${PORT}/`
const report = JSON.parse(await readFile('web/dist/season-report.json', 'utf8'))
const seeds = report.official_cfp_selections?.seeds?.length === 12 ? [...report.official_cfp_selections.seeds].sort((a, b) => a.seed - b.seed) : null
const team = s => seeds[s - 1].team
const KICKOFF = '2026-12-19T20:00:00Z'
const game = (h, a, start = null) => ({ game_id: `cfp-${h}-${a}`, home: team(h), away: team(a), neutral_site: false, start_date: start, label: `CFP First Round (official) · No. ${a} at No. ${h}`,
  completed: false, home_score: null, away_score: null, prediction: { home_margin: 6.9, home_win_probability: 0.707, predicted_winner: team(h) } })
const POST = seeds && { season: report.season, retrieved_at: report.retrieved_at, games: [
  { game_id: 'bowl-1', home: 'Arizona', away: 'Duke', neutral_site: true, start_date: '2026-12-28T22:00:00Z', label: 'Arizona: #14 AP / #16 CFP · San Diego', completed: false, home_score: null, away_score: null,
    prediction: { home_margin: 3.1, home_win_probability: 0.64, predicted_winner: 'Arizona' } },
  game(5, 12), game(6, 11), game(7, 10, KICKOFF), game(8, 9)] }
const outside = report.rankings.map(r => r.team).find(t => seeds && !seeds.some(s => s.team === t) && !POST.games.some(g => [g.home, g.away].includes(t)))

// The same postseason files as a Records Room generation filed by the real importers, and one with no postseason games.
const GEN = POST && knowledgeGeneration({ overlay: {
  'data/cfbd-2026-postseason.json': withGames('data/cfbd-2026-postseason.json', POST.games.map(({ prediction, ...g }) => g)),
  'data/postseason-announced-2026.json': withGames('data/postseason-announced-2026.json', []),
  'web/public/postseason-2026.json': withGames('web/public/postseason-2026.json', POST.games) } })
const EMPTY = POST && knowledgeGeneration({ withdraw: ['postseason_games'] })

async function setFavorite(page, from, to) {
  await openDestination(page, 'Home')
  const editor = page.locator('summary', { hasText: 'Edit Teams' })
  if (!(await editor.evaluate(s => s.parentElement.open))) await editor.click()
  await page.getByRole('button', { name: `Remove ${from} from favorites`, exact: true }).click()
  const add = page.locator('summary', { hasText: '+ Add Team' })
  if (!(await add.evaluate(s => s.parentElement.open))) await add.click()
  await page.getByLabel('Add Favorite Team').fill(to)
  const option = page.getByRole('option', { name: to, exact: true })
  if (await option.count()) await option.first().click()
  await page.getByRole('button', { name: 'Save Team', exact: true }).click()
}

const server = spawn('npm', ['run', 'preview', '--', '--host', '127.0.0.1', '--port', String(PORT), '--strictPort'], { cwd: 'web', stdio: 'ignore', detached: true })
let browser
try {
  for (let i = 0; i < 40; i++) { try { if ((await fetch(base)).ok) break; } catch {} await delay(500) }
  browser = startAsDeclinedVisitor(await chromium.launch())
  for (const mode of ['existing files', 'Records Room']) for (const [label, options] of [['Android Pixel 7', { ...devices['Pixel 7'] }], ['390px', { viewport: { width: 390, height: 844 } }], ['1536px', { viewport: { width: 1536, height: 900 } }]]) {
    const ctx = await browser.newContext(options)
    if (mode === 'Records Room') await serveKnowledge(ctx, GEN); else await legacyOnly(ctx)
    const favorite = seeds ? team(10) : report.rankings[0].team
    await ctx.addInitScript(f => { if (localStorage.getItem('cfba-favorites-v1') === null) localStorage.setItem('cfba-favorites-v1', JSON.stringify([f, null, null])) }, favorite)
    if (POST) await ctx.route('**/postseason-2026.json', r => r.fulfill({ contentType: 'application/json', body: JSON.stringify(POST) }))
    const page = await ctx.newPage(); await page.clock.setFixedTime(Date.parse(report.retrieved_at) + 60_000)
    const errors = []; page.on('pageerror', e => errors.push(e.message))
    await page.goto(base, { waitUntil: 'networkidle' })
    const row = page.locator('.editorial-team-row').first()
    if (!seeds) {
      // Before selections: the favorite's row keeps naming its next regular-season game when it has one.
      const next = report.predictions.find(p => [p.home, p.away].includes(favorite) && report.schedule.some(g => g.game_id === p.game_id && !g.completed))
      if (next) assert.match(await row.innerText(), new RegExp(`W${next.week}`))
      console.log(`${label} (${mode}): no official field staged; regular-season Home row checked`)
      await ctx.close(); continue
    }
    // Home: the favorite's playoff game leads Featured Matchups with official seeds, kickoff, forecast and next opponent.
    const card = page.locator('.editorial-next-game')
    await card.waitFor()
    const text = (await card.innerText()).replace(/\s+/g, ' ')
    assert.match(text, /NEXT GAME · CFP FIRST ROUND/)
    assert.ok(text.includes(`No. 10 ${team(10)}`) && text.includes(`No. 7 ${team(7)}`), text)
    assert.ok(/Dec/.test(text) && !/Date, kickoff and TV TBA/.test(text), `confirmed kickoff shown: ${text}`)
    assert.match(text, /TV TBA/)
    assert.ok(text.includes(`${team(7)} 70.7%`), text)
    assert.ok(text.includes(`Next with a win: No. 2 ${team(2)}`), text)
    assert.match(await card.getAttribute('aria-label'), new RegExp(`${team(10).replace(/[()]/g, '\\$&')} 29\\.3% to win`))
    const rowText = (await row.innerText()).replace(/\s+/g, ' ')
    assert.ok(rowText.includes(`CFP First Round · at No. 7 ${team(7)}`) && rowText.includes('29.3% to win'), rowText)
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth) <= 1, `overflow at ${label}`)
    // The card opens the existing matchup analysis for that game (home team and venue as scheduled).
    await card.click()
    await page.getByRole('heading', { name: 'Compare Teams', exact: true }).waitFor()
    assert.ok((await page.locator('.matchup-inputs').innerText()).includes(`Selected: ${team(7)}`) && (await page.locator('.matchup-inputs').innerText()).includes(`Selected: ${team(10)}`))
    assert.equal(await page.getByLabel('Game location').inputValue(), 'home')
    // Teams: the profile's schedule lists the postseason game.
    await openDestination(page, 'Teams'); await chooseSection(page, 'Teams sections', 'Team Profiles')
    await chooseSection(page, 'Team Profile Sections', 'Schedule & Predictions')
    await page.getByRole('heading', { name: `${team(10)} in the Postseason` }).waitFor()
    // Game Predictions: playoff games first; searching the school narrows the postseason list to its games.
    await openDestination(page, 'Home'); await page.getByRole('button', { name: /All Games/ }).click()
    const first = (await page.locator('section.postseason .prediction-card').first().innerText()).replace(/\s+/g, ' ')
    assert.match(first, /CFP FIRST ROUND/)
    await page.getByLabel('Search teams').fill(team(10))
    await page.getByRole('heading', { name: `${team(10)} in the Postseason` }).waitFor()
    assert.equal(await page.locator('section.postseason .prediction-card').count(), 1)
    // The same school typed in lower case, and a partial name, filter postseason games like the regular-season search.
    await page.getByLabel('Search teams').fill(team(10).toLowerCase())
    await page.getByRole('heading', { name: `${team(10)} in the Postseason` }).waitFor()
    const part = team(10).slice(0, 4).toLowerCase()
    await page.getByLabel('Search teams').fill(part)
    await page.getByRole('heading', { name: `Postseason Games Matching “${part}”` }).waitFor()
    const listed = await page.locator('section.postseason .prediction-matchup').allInnerTexts()
    assert.ok(listed.length && listed.every(t => t.toLowerCase().includes(part)), listed.join(' | '))
    await page.getByLabel('Search teams').fill('')
    // A change of favorite updates Home at once: a bye seed, then a team outside the field.
    await setFavorite(page, team(10), team(1))
    await page.locator('.editorial-next-game', { hasText: 'NEXT GAME · CFP QUARTERFINAL' }).waitFor()
    const bye = (await page.locator('.editorial-next-game').innerText()).replace(/\s+/g, ' ')
    assert.ok(bye.includes(`No. 1 ${team(1)}`) && bye.includes(`Winner of No. 8 ${team(8)} / No. 9 ${team(9)}`) && /First-round bye/.test(bye), bye)
    assert.match(await page.locator('.editorial-team-row').first().innerText(), /First-round bye/)
    if (outside) {
      await setFavorite(page, team(1), outside)
      await page.locator('.editorial-team-row', { hasText: outside }).getByText('Not in the CFP field').waitFor()
      assert.equal(await page.locator('.editorial-next-game').count(), 0)
    }
    // Without the postseason file the official field still says the team is in it (never "Not in the CFP field").
    if (label === 'Android Pixel 7') {
      const offline = await browser.newContext(options)
      await offline.addInitScript(f => localStorage.setItem('cfba-favorites-v1', JSON.stringify([f, null, null])), team(10))
      await offline.route('**/postseason-2026.json', r => r.fulfill({ status: 404, body: '' }))
      if (mode === 'Records Room') await serveKnowledge(offline, EMPTY); else await legacyOnly(offline)
      const p2 = await offline.newPage(); await p2.clock.setFixedTime(Date.parse(report.retrieved_at) + 60_000)
      await p2.goto(base, { waitUntil: 'networkidle' })
      await p2.locator('.editorial-team-row').first().getByText('No. 10 seed · CFP game not yet listed').waitFor()
      await offline.close()
    }
    assert.deepEqual(errors, [])
    console.log(`Favorite next game passed at ${label} (${mode})`)
    await ctx.close()
  }
} finally {
  await browser?.close()
  try { process.kill(-server.pid, 'SIGTERM') } catch {}
}
