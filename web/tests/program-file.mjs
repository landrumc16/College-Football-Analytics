// Teams › Team Profiles › Historical Intelligence shows the verified program file for any FBS program from the published
// Records Room generation, at five widths, and shows nothing when no verified generation is available.
// Requires a built app (npm run build) and a populated catalog: PYTHONPATH=src python -m cfa_knowledge build --root build/knowledge
// The production catalog is never modified (published from a restored scratch copy); web/dist/knowledge is restored afterwards.
import assert from 'node:assert/strict'
import { execFileSync, spawn } from 'node:child_process'
import { cp, mkdtemp, readFile, rm } from 'node:fs/promises'
import { existsSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { setTimeout as delay } from 'node:timers/promises'
import { chromium } from 'playwright'
import { startAsDeclinedVisitor } from './consent-prompt.mjs'
import { openDestination, chooseSection, chooseSchool } from './section-navigation.mjs'

const ROOT = process.env.KNOWLEDGE_ROOT || 'build/knowledge'
const PORT = 4433, base = `http://127.0.0.1:${PORT}/`, DIST = 'web/dist/knowledge'
const run = (...args) => execFileSync(process.env.PYTHON || 'python3', ['-m', 'cfa_knowledge', ...args], { env: { ...process.env, PYTHONPATH: 'src' }, encoding: 'utf8' })
const clean = s => s.replace(/\s+/g, ' ').trim()
const L = (title, sentence) => new RegExp(`^(${title}|${sentence})$`)

assert.ok(existsSync(join(ROOT, 'catalog.sqlite')), `populated catalog required at ${ROOT}`)
const work = await mkdtemp(join(tmpdir(), 'cfa-program-file-'))
const saved = existsSync(DIST) ? join(work, 'dist-knowledge') : null
if (saved) await cp(DIST, saved, { recursive: true })
run('backup', '--root', ROOT, '--to', join(work, 'backup'))
run('restore', '--from', join(work, 'backup'), '--to', join(work, 'scratch'))
await rm(DIST, { recursive: true, force: true })
run('publish', '--root', join(work, 'scratch'), '--publish', DIST)
const manifest = JSON.parse(await readFile(join(DIST, 'manifest.json'), 'utf8'))
// One file per FBS program; each partition's index.json is a directory, not a program file.
const programFiles = Object.keys(manifest.files).filter(n => n.startsWith('programs-') && !n.endsWith('/index.json'))
assert.ok(programFiles.length >= 130, `one program file per FBS member expected, found ${programFiles.length}`)

const server = spawn('npm', ['run', 'preview', '--', '--host', '127.0.0.1', '--port', String(PORT), '--strictPort'], { cwd: 'web', stdio: 'ignore', detached: true })
let browser
try {
  for (let i = 0; i < 60; i++) { try { if ((await fetch(base)).ok) break } catch {} await delay(500) }
  browser = startAsDeclinedVisitor(await chromium.launch())
  const profile = async (team, width) => {
    const ctx = await browser.newContext({ viewport: { width, height: 844 }, timezoneId: 'UTC', locale: 'en-US' })
    await ctx.addInitScript(() => localStorage.setItem('cfba-favorites-v1', JSON.stringify(['Texas Tech', null, null])))
    const page = await ctx.newPage()
    const errors = []; page.on('pageerror', e => errors.push(e.message))
    await page.goto(base, { waitUntil: 'networkidle' })
    await openDestination(page, 'Teams'); await chooseSection(page, 'Teams sections', 'Team Profiles')
    await chooseSchool(page, L('Choose School', 'Choose school'), team)
    await chooseSection(page, L('Team Profile Sections', 'Team Profile sections'), 'Historical Intelligence')
    return { ctx, page, errors, region: page.getByRole('region', { name: `Program intelligence for ${team}`, exact: true }) }
  }

  for (const width of [375, 390, 430, 768, 1536]) {
    const { ctx, page, errors, region } = await profile('Texas Tech', width)
    await region.getByRole('heading', { name: 'Texas Tech by the Records' }).waitFor()
    const seasons = region.getByRole('table', { name: 'Season by season, Texas Tech' })
    const rows = await seasons.locator('tbody tr').allInnerTexts()
    assert.ok(rows.length >= 10, `seasons shown: ${rows.length}`)
    assert.match(clean(rows[rows.length - 1]), /^2014 /)  // the owner-approved 2014-2015 backfill
    assert.ok(rows.some(r => /^2025\s+12-2\b/.test(clean(r))), 'filed 2025 record 12-2')
    const trend = clean(await region.locator('.team-profile-tile').nth(1).innerText())
    assert.match(trend, /95%: .* to .*within noise/, `trend tile states its interval: ${trend}`)
    // Eighth pass: an interval that includes zero but extends beyond +/-1.5 points a season is inconclusive, not steady.
    assert.match(trend, /^Strength Trend 2021–25 Inconclusive\b/, `label follows the interval and the equivalence margin: ${trend}`)
    // Eighth-pass football questions: seven answers, the first open, each stating that no tactical observation is used.
    const questions = region.locator('.program-file-questions details')
    assert.equal(await questions.count(), 7)
    assert.equal(await questions.first().evaluate(d => d.open), true)
    assert.match(clean(await questions.first().innerText()), /succeeding or struggling.*Best national ranks/)
    assert.match(clean(await region.locator('.program-file-questions').innerText()), /0 verified tactical observations/)
    await questions.nth(4).locator('summary').click()
    assert.match(clean(await questions.nth(4).innerText()), /not a scouting report/)
    // Sixth-pass sections: ranks-based strengths and weaknesses, and the expandable development, special-teams,
    // comparison and research sections (lengthy material stays collapsed).
    assert.match(clean(await region.innerText()), /Strengths: .*Net starting field position: 1 of \d+ \(2025\)/)
    for (const name of [/^Offense and Defense Development, 2014–2025$/, /^Special Teams, Returning Production and Transfers$/,
      /^Historical Comparisons and Recruiting Effectiveness$/]) {
      const summary = region.locator('summary').filter({ hasText: name })
      assert.equal(await summary.count(), 1, String(name))
      await summary.click()
    }
    const dev = await region.getByRole('table', { name: 'Unit development, Texas Tech' }).locator('tbody tr').allInnerTexts()
    assert.equal(dev.length, 12)
    const st = await region.getByRole('table', { name: 'Special teams and roster, Texas Tech' }).locator('tbody tr').allInnerTexts()
    assert.match(clean(st[0]), /^2026 .* 23\/20$/, 'portal counts only for the 2026 transfer year')
    const units = region.getByRole('table', { name: 'Unit measures and FBS ranks' })
    assert.equal(await units.count(), 1)
    // Shared table standard: more than 12 rows are framed and scroll internally; 12 or fewer keep natural height.
    const frame = await units.evaluate(t => ({ rows: t.tBodies[0].rows.length, inner: t.parentElement.clientHeight, full: t.parentElement.scrollHeight }))
    if (frame.rows > 12) assert.ok(frame.inner < frame.full, `framed unit table ${JSON.stringify(frame)}`)
    else assert.ok(frame.inner >= frame.full - 1, `natural height ${JSON.stringify(frame)}`)
    // Ninth pass: football expertise lenses, collapsed by default; each combines departments and claims no observation.
    const expertise = region.locator('.program-file-expertise')
    assert.equal(await expertise.count(), 1)
    assert.equal(await expertise.evaluate(d => d.open), false)
    await expertise.locator(':scope > summary').click()
    const lenses = expertise.locator(':scope > details')
    assert.equal(await lenses.count(), 6)
    await lenses.first().locator('summary').click()
    const lensText = clean(await lenses.first().innerText())
    assert.match(lensText, /Football reading \((Offense|Defense|Positions|Coaching|Recruiting|Special Teams), /)
    assert.match(lensText, /Verified tactical observations for Texas Tech: 0\./)
    assert.match(lensText, /National evidence · /)
    assert.ok(await lenses.first().getByRole('table').locator('tbody tr').count() >= 3)
    // Tenth pass: the program file sorted into five evidence classes, collapsed by default. Facts and indicators are filled;
    // coaching statements and tactical observations are empty and say why; interpretations name their study.
    const evidence = region.locator('.program-file-evidence')
    assert.equal(await evidence.count(), 1)
    assert.equal(await evidence.evaluate(d => d.open), false)
    await evidence.locator(':scope > summary').click()
    const classes = evidence.locator(':scope > details')
    assert.deepEqual((await classes.locator(':scope > summary').allInnerTexts()).map(t => clean(t).replace(/ · \d+$/, '')),
      ['Established public facts', 'Documented coaching statements', 'Statistical indicators', 'Direct tactical observations',
       'Interpretations and hypotheses'])
    assert.match(clean(await classes.nth(3).locator(':scope > summary').innerText()), / · 0$/)
    await classes.nth(3).locator(':scope > summary').click()
    assert.match(clean(await classes.nth(3).innerText()), /None held\. Requires authorized film or charting/)
    await classes.nth(0).locator(':scope > summary').click()
    assert.match(clean(await classes.nth(0).innerText()), /Texas Tech plays in the Big 12 conference in 2026\./)
    assert.match(clean(await evidence.innerText()), /a scheme is never inferred from statistics alone/)
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)
    assert.ok(overflow <= 1, `page overflow ${overflow}px at ${width}`)
    // Favorites and navigation are untouched by the new section.
    assert.equal(await page.evaluate(() => JSON.parse(localStorage.getItem('cfba-favorites-v1'))[0]), 'Texas Tech')
    assert.deepEqual(errors, [])
    await ctx.close()
  }
  // The same interface serves any FBS program.
  for (const team of ['Georgia', 'Alabama', 'Boise State']) {
    const { ctx, region, errors } = await profile(team, 390)
    await region.getByRole('heading', { name: `${team} by the Records` }).waitFor()
    assert.ok(await region.getByRole('table', { name: `Season by season, ${team}` }).locator('tbody tr').count() >= 10)
    assert.deepEqual(errors, [])
    await ctx.close()
  }
  // Research › Historical Research: the validation panel reads research.json from the same verified generation.
  const research = async (width) => {
    const ctx = await browser.newContext({ viewport: { width, height: 844 }, timezoneId: 'UTC', locale: 'en-US' })
    const page = await ctx.newPage()
    const errors = []; page.on('pageerror', e => errors.push(e.message))
    await page.goto(base, { waitUntil: 'networkidle' })
    await openDestination(page, 'Research'); await chooseSection(page, 'Research sections', 'Historical Research')
    await page.locator('summary').filter({ hasText: 'Research Laboratory' }).first().waitFor()
    return { ctx, page, errors, panel: page.locator('summary').filter({ hasText: /^Research Validation · Records Room$/ }) }
  }
  for (const width of [390, 1536]) {
    const { ctx, page, errors, panel } = await research(width)
    await panel.waitFor()
    await panel.click()
    const region = page.getByRole('region', { name: 'Research validation', exact: true })
    const text = clean(await region.innerText())
    assert.match(text, /Outperforming Recruiting Versus Development: supported/)
    assert.match(text, /Steady Versus Inconclusive Trajectories: not supported/)
    assert.match(text, /Out-of-Sample Contributions: supported/)
    assert.match(text, /The Blue-Chip Ratio Threshold: not supported/)
    // Ninth pass: the Football Expertise library from expertise.json in the same verified generation.
    const library = page.locator('summary').filter({ hasText: /^Football Expertise · \d+ Entries$/ })
    await library.click()
    const lib = page.getByRole('region', { name: 'Football expertise', exact: true })
    const libText = clean(await lib.innerText())
    // Departments in a fixed order: offense, defense, positions, special teams, coaching, recruiting.
    assert.match(libText, /Offensive Football · \d+ Defensive Football · \d+ Position Expertise · \d+ Special Teams · \d+ Coaching Intelligence · \d+ Recruiting and Talent Development · \d+/)
    assert.match(libText, /Concepts and Statistics · \d+ Indicators/)
    assert.match(libText, /Concept Studies · 11/)
    // Tenth pass: concepts explained in depth for fans, nine aspects each, including how other systems answer them.
    const start = lib.locator('summary').filter({ hasText: /^Start Here: \d+ Concepts Explained In Depth$/ })
    assert.equal(await start.count(), 1)
    assert.ok(Number((await start.innerText()).match(/\d+/)[0]) >= 30)
    await start.click()
    const first = lib.locator('.concept-start > details').first()
    await first.locator(':scope > summary').click()
    await first.locator('.concept-profile > summary').click()
    const deep = clean(await first.locator('.concept-profile').innerText())
    for (const h of ["What It's For.", 'Who Does What.', 'Where It Wins.', 'Where It Struggles.', "When You'll See It.",
      'Against Other Systems.', 'How Each Side Adjusts.', 'What the Numbers Can and Cannot Show.', 'How to Judge It.',
      'What It Means for Predictions.']) assert.ok(deep.includes(h), `in-depth aspect ${h}`)
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth) <= 1)
    assert.deepEqual(errors, [])
    await ctx.close()
  }
  // Fails closed: with no verified generation the section shows nothing, and the rest of the profile still works.
  await rm(DIST, { recursive: true, force: true })
  {
    const { ctx, page, region, errors } = await profile('Texas Tech', 390)
    await page.getByRole('region', { name: 'Program context for Texas Tech', exact: true }).waitFor()
    assert.equal(await region.count(), 0, 'no program file without a verified generation')
    assert.deepEqual(errors, [])
    await ctx.close()
  }
  {
    const { ctx, page, panel, errors } = await research(390)
    await page.waitForTimeout(500)
    assert.equal(await panel.count(), 0, 'no validation panel without a verified generation')
    assert.equal(await page.locator('summary').filter({ hasText: /^Football Expertise · / }).count(), 0, 'no expertise library without a verified generation')
    assert.deepEqual(errors, [])
    await ctx.close()
  }
  console.log(JSON.stringify({ program_files: programFiles.length, widths: [375, 390, 430, 768, 1536], teams: 4, research_validation: [390, 1536], expertise_lenses: 6, evidence_classes: 5, expertise_library: [390, 1536], in_depth: true, fail_closed: true }))
} finally {
  await browser?.close()
  try { process.kill(-server.pid) } catch {}
  await rm(DIST, { recursive: true, force: true })
  if (saved) await cp(saved, DIST, { recursive: true })
  await rm(work, { recursive: true, force: true })
}
