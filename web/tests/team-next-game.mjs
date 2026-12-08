// Browser acceptance: the Team page shows the selected team's next game near the top (official seeds, round, location,
// kickoff/TV, Official win probability and the Standard and Momentum projected scores), opens the matchup analysis and the
// Championship & Playoff Paths, and its tiles, schedule explanations and Model Projections include postseason games.
// Home and the Team page show the same forecast. Bye, eliminated and outside-the-field teams are covered. Controlled
// postseason and projection fixtures built from the staged report's official field (Android Pixel 7, 390px and 1536px).
import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { spawn } from 'node:child_process'
import { setTimeout as delay } from 'node:timers/promises'
import { chromium, devices } from 'playwright'
import { startAsDeclinedVisitor } from './consent-prompt.mjs'
import { chooseSection, openDestination } from './section-navigation.mjs'
import { knowledgeGeneration, legacyOnly, serveKnowledge, withGames } from './knowledge-fixture.mjs'

const PORT = 4216, base = `http://127.0.0.1:${PORT}/`
const report = JSON.parse(await readFile('web/dist/season-report.json', 'utf8'))
const dual = JSON.parse(await readFile('web/dist/dual-projections.json', 'utf8'))
const seeds = report.official_cfp_selections?.seeds?.length === 12 ? [...report.official_cfp_selections.seeds].sort((a, b) => a.seed - b.seed) : null
if (!seeds) { console.log('No official field staged; Team page postseason card not applicable'); process.exit(0) }
const team = s => seeds[s - 1].team
const rank = t => report.rankings.find(r => r.team === t)?.rank
const KICKOFF = '2026-12-19T20:00:00Z'
const cfp = (h, a, extra = {}) => ({ game_id: `cfp-${h}-${a}`, home: team(h), away: team(a), neutral_site: false, start_date: null, label: `CFP First Round (official) · No. ${a} at No. ${h}`,
  completed: false, home_score: null, away_score: null, prediction: { home_margin: 6.9, home_win_probability: 0.707, predicted_winner: team(h) }, ...extra })
const POST = { season: report.season, retrieved_at: report.retrieved_at, games: [cfp(5, 12), cfp(6, 11), cfp(7, 10, { start_date: KICKOFF }), cfp(8, 9)] }
const proj = (hp, ap, prob) => ({ home_points: hp, away_points: ap, home_margin: +(hp - ap).toFixed(2), home_win_probability: prob })
const DUAL = { ...dual, postseason_games: POST.games.map(g => ({ game_id: g.game_id, label: g.label, start_date: g.start_date, home: g.home, away: g.away, neutral_site: false,
  standard: proj(38.5, 27.4, 0.7624), momentum: proj(36.1, 28.0, 0.6866), official: { home_win_probability: 0.707, home_margin: 6.9 } })) }
// An eliminated team: No. 12 lost its completed first-round game.
const LOST = { ...POST, games: POST.games.map(g => g.game_id === 'cfp-5-12' ? { ...g, completed: true, home_score: 31, away_score: 17 } : g) }
// The same postseason files as Records Room generations filed by the real importers (catalog-format fixtures).
const generation = p => knowledgeGeneration({ overlay: {
  'data/cfbd-2026-postseason.json': withGames('data/cfbd-2026-postseason.json', p.games.map(({ prediction, ...g }) => g)),
  'data/postseason-announced-2026.json': withGames('data/postseason-announced-2026.json', []),
  'web/public/postseason-2026.json': withGames('web/public/postseason-2026.json', p.games) } })
const GEN = new Map([[POST, generation(POST)], [LOST, generation(LOST)]])
const outside = report.rankings.map(r => r.team).find(t => !seeds.some(s => s.team === t))
const clean = t => t.replace(/\s+/g, ' ')

async function openProfile(page, name) {
  await openDestination(page, 'Teams'); await chooseSection(page, 'Teams sections', 'Team Profiles')
  const choose = page.getByLabel('Choose School')
  await choose.fill(name)
  const option = page.getByRole('option', { name, exact: true })
  if (await option.count()) await option.first().click(); else await choose.press('Enter')
  await page.getByRole('heading', { name, level: 3, exact: true }).waitFor()
}

const server = spawn('npm', ['run', 'preview', '--', '--host', '127.0.0.1', '--port', String(PORT), '--strictPort'], { cwd: 'web', stdio: 'ignore', detached: true })
let browser
try {
  for (let i = 0; i < 40; i++) { try { if ((await fetch(base)).ok) break; } catch {} await delay(500) }
  browser = startAsDeclinedVisitor(await chromium.launch())
  for (const mode of ['existing files', 'Records Room']) for (const [label, options] of [['Android Pixel 7', { ...devices['Pixel 7'] }], ['390px', { viewport: { width: 390, height: 844 } }], ['1536px', { viewport: { width: 1536, height: 900 } }]]) {
    const ctx = await browser.newContext(options)
    await ctx.addInitScript(f => { if (localStorage.getItem('cfba-favorites-v1') === null) localStorage.setItem('cfba-favorites-v1', JSON.stringify([f, null, null])) }, team(10))
    let post = POST
    await ctx.route('**/postseason-2026.json', r => r.fulfill({ contentType: 'application/json', body: JSON.stringify(post) }))
    if (mode === 'Records Room') await serveKnowledge(ctx, () => GEN.get(post)); else await legacyOnly(ctx)
    await ctx.route('**/dual-projections.json', r => r.fulfill({ contentType: 'application/json', body: JSON.stringify(DUAL) }))
    const page = await ctx.newPage(); await page.clock.setFixedTime(Date.parse(report.retrieved_at) + 60_000)
    const errors = []; page.on('pageerror', e => errors.push(e.message))
    await page.goto(base, { waitUntil: 'networkidle' })
    const homeRow = clean(await page.locator('.editorial-team-row').first().innerText())
    // Team page: defaults to the primary favorite and leads with its next game.
    await openDestination(page, 'Teams'); await chooseSection(page, 'Teams sections', 'Team Profiles')
    await page.getByRole('heading', { name: team(10), level: 3, exact: true }).waitFor()
    const card = page.locator('.team-next-game')
    const text = clean(await card.innerText())
    assert.match(text, /NEXT GAME · CFP FIRST ROUND/)
    assert.ok(text.includes(`No. 10 ${team(10)}`) && text.includes(`No. 7 ${team(7)}`), text)
    assert.ok(text.includes(`${team(7)} home field`), `location: ${text}`)
    assert.ok(/Dec/.test(text) && text.includes('TV network TBA'), `kickoff/TV: ${text}`)
    assert.ok(/Official\s*29% to win · projected to lose by 6\.9/i.test(text), `official: ${text}`)
    assert.ok(text.includes(`24% to win · ${team(10)} 27, ${team(7)} 39`) || text.includes(`24% to win · ${team(10)} 27, ${team(7)} 38`), `standard: ${text}`)
    assert.ok(text.includes(`31% to win · ${team(10)} 28, ${team(7)} 36`), `momentum: ${text}`)
    assert.ok(text.includes(`With a first-round win: No. 2 ${team(2)} in the quarterfinals.`), text)
    // The card directly follows the headline tiles (which keep their first-screen place) and leads Schedule & Predictions.
    assert.ok(await card.evaluate(el => el.previousElementSibling?.classList.contains('team-profile-grid')), 'card follows the headline tiles')
    // Home and the Team page show the same official forecast.
    assert.ok(homeRow.includes('29.3% to win'), homeRow)
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth) <= 1, `overflow at ${label}`)
    // Tiles and schedule explanations include the postseason game.
    const more = page.locator('summary', { hasText: 'Form, Conference and Postseason Details' })
    await more.click()
    const tiles = clean(await page.locator('details.profile-more', { hasText: 'Form, Conference and Postseason Details' }).locator('.team-profile-grid').textContent())
    assert.ok(tiles.includes('70.7% strongest pick confidence'), tiles)
    if (rank(team(7))) assert.ok(tiles.includes(`#${rank(team(7))} ${team(7)}`), tiles)
    assert.ok(tiles.includes('Selected: No. 10 seed'), tiles)
    await chooseSection(page, 'Team Profile Sections', 'Schedule & Predictions')
    assert.ok(await page.locator('#profile-panel > .team-next-game').evaluate(el => el === el.parentElement.firstElementChild), 'card leads Schedule & Predictions')
    const explain = page.locator('summary', { hasText: 'Upcoming Prediction Explanations' })
    await explain.click()
    const row = clean(await page.locator('tr', { hasText: 'CFP First Round' }).first().innerText())
    assert.ok(row.includes(`${team(10)} at ${team(7)}`) && row.includes('29.3%'), row)
    await chooseSection(page, 'Team Profile Sections', 'Overview')
    // Matchup analysis opens the existing comparison for this game.
    await card.getByRole('button', { name: 'Detailed Matchup Analysis' }).click()
    await page.getByRole('heading', { name: 'Compare Teams', exact: true }).waitFor()
    assert.equal(await page.getByLabel('Game location').inputValue(), 'home')
    // Championship & Playoff Paths opens on the same team.
    await openProfile(page, team(10))
    await page.locator('.team-next-game').getByRole('button', { name: 'Championship & Playoff Paths' }).click()
    const paths = page.locator('.playoff-paths')
    await paths.waitFor()
    const pathTeam = paths.getByLabel('Playoff path team')
    if (await pathTeam.count()) assert.equal(await pathTeam.inputValue(), team(10))
    // Model Projections lists the favorite's playoff game with both models instead of "No remaining games".
    await openDestination(page, 'Teams'); await chooseSection(page, 'Teams sections', 'Model Projections')
    const mp = page.locator('.model-projections')
    await mp.locator('.mp-post-game').first().waitFor()
    const mpText = clean(await mp.locator('.mp-post-game').first().innerText())
    assert.ok(mpText.includes(`${team(10)} at ${team(7)}`) && /CFP First Round/.test(mpText) && /Official forecast: .*71%/.test(mpText), mpText)
    assert.equal(await mp.getByText('No remaining games match this selection.').count(), 0)
    // A first-round bye seed, a team outside the field and an eliminated team.
    await openProfile(page, team(1))
    const bye = clean(await page.locator('.team-next-game').innerText())
    assert.ok(bye.includes('NEXT GAME · CFP QUARTERFINAL') && bye.includes(`Winner of No. 8 ${team(8)} / No. 9 ${team(9)}`) && /First-round bye/.test(bye), bye)
    if (outside) {
      await openProfile(page, outside)
      assert.match(clean(await page.locator('.team-next-game').innerText()), /Not in the CFP field|Postseason game completed|NEXT GAME ·/)
    }
    post = LOST
    await page.reload({ waitUntil: 'networkidle' })
    await openProfile(page, team(12))
    assert.match(clean(await page.locator('.team-next-game').innerText()), /Eliminated from the CFP/)
    await page.locator('summary', { hasText: 'Form, Conference and Postseason Details' }).click()
    const out = clean(await page.locator('details.profile-more', { hasText: 'Form, Conference and Postseason Details' }).locator('.team-profile-grid').textContent())
    assert.ok(out.includes('Eliminated from the CFP (No. 12 seed)') && /National Title Odds\s*Eliminated from the CFP/.test(out), out)
    assert.deepEqual(errors, [])
    console.log(`Team page next game passed at ${label} (${mode})`)
    await ctx.close()
  }
} finally {
  await browser?.close()
  try { process.kill(-server.pid, 'SIGTERM') } catch {}
}
