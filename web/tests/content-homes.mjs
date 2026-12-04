// Pass E content consolidation: every analytical capability has one primary home; other destinations link to it rather
// than repeating it. Uses the staged build (web/dist).
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { setTimeout as delay } from 'node:timers/promises';
import { chromium } from 'playwright';
import { startAsDeclinedVisitor } from './consent-prompt.mjs';
import { openDestination, chooseSection } from './section-navigation.mjs';

const PORT = 4398, base = `http://127.0.0.1:${PORT}/`;
const server = spawn('npx', ['vite', 'preview', '--host', '127.0.0.1', '--port', String(PORT), '--strictPort'], { cwd: 'web', stdio: 'ignore', detached: true });
let browser;
try {
  for (let i = 0; i < 60; i++) { try { if ((await fetch(base)).ok) break; } catch {} await delay(300); }
  browser = startAsDeclinedVisitor(await chromium.launch());
  for (const width of [390, 1536]) {
    const context = await browser.newContext({ viewport: { width, height: width === 1536 ? 900 : 844 } });
    await context.route('**/*', r => ['127.0.0.1', 'localhost'].includes(new URL(r.request().url()).hostname) ? r.continue() : r.abort());
    const page = await context.newPage();
    const errors = []; page.on('pageerror', e => errors.push(e.message));
    await page.goto(base, { waitUntil: 'networkidle' });

    // Rankings: National Intelligence keeps only measures published nowhere else; strength and record are in Model
    // Rankings (same page) and opponent-adjusted units in Offense & Defense (linked from the Model Rankings intro).
    await openDestination(page, 'Rankings');
    const national = page.locator('section', { has: page.getByRole('heading', { name: 'National Intelligence', exact: true }) });
    await national.waitFor();
    assert.deepEqual(await national.getByLabel('Evaluation').locator('option').allInnerTexts(), ['Current Playing Level · Last Three', 'Played Schedule Context']);
    await page.getByRole('button', { name: 'Offense and Defense Rankings' }).waitFor();
    await page.getByRole('heading', { name: 'Model Rankings', exact: true }).waitFor();

    // Rankings > Poll Rankings is the home of Poll Movement.
    await chooseSection(page, 'Rankings sections', 'Poll Rankings');
    await page.getByRole('region', { name: 'Poll Movement', exact: true }).waitFor();

    // Playoffs > Conference Races holds the single Conference Strength table, with the cross-conference record joined in.
    await openDestination(page, 'Playoffs');
    await chooseSection(page, 'Playoffs sections', 'Conference Races');
    // Header cells are matched as th elements: Playwright 1.56 (pinned in CI) gives an unscoped th no columnheader role.
    const strength = page.locator('table', { has: page.locator('th', { hasText: /^Best Team$/ }) });
    await strength.waitFor();
    // The cross-conference record arrives with v10-national.json, after the table first renders.
    await strength.locator('tbody td', { hasText: /\d+% of \d+/ }).first().waitFor();
    assert.deepEqual(await strength.locator('thead th').allInnerTexts(), ['Conference', 'Teams', 'Average Rating', 'Best Team', 'Vs Other FBS', 'Avg. Margin']);
    assert.ok(await strength.locator('tbody tr').count() > 5);
    assert.ok((await strength.locator('tbody').innerText()).match(/\d+% of \d+/), 'cross-conference record shown');

    // Contenders keeps the contender classifications only: no second Poll Movement or Conference Strength.
    await chooseSection(page, 'Playoffs sections', 'Contenders & Pretenders');
    const classifications = page.getByRole('region', { name: 'Contender Classifications', exact: true });
    await classifications.waitFor();
    const views = await classifications.getByLabel('National intelligence view').locator('option').allInnerTexts();
    assert.ok(views.length >= 5 && !views.includes('Poll Movement') && !views.includes('Conference Strength'), views.join(', '));
    assert.equal(await page.getByRole('heading', { name: 'National Intelligence', exact: true }).count(), 0);

    // CFP Projections: the seeds appear once (bracket cards); methods expand on demand.
    await chooseSection(page, 'Playoffs sections', 'CFP Projections');
    const cards = page.getByRole('region', { name: /12-Team CFP Bracket$/ });
    await cards.waitFor();
    assert.equal(await cards.locator('.bracket-team').count(), 12);
    assert.equal(await page.locator('main th', { hasText: /^Seed \/ Team$/ }).count(), 0, 'no second seed table');
    for (const label of ['How the CFP Simulations Work']) await page.locator('details.stat-explain > summary', { hasText: label }).waitFor();
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth) <= 1, 'no horizontal overflow');
    assert.deepEqual(errors, []);
    await context.close();
    console.log(`${width}px: one primary home per capability`);
  }
  console.log('CONTENT HOMES: PASSED');
} finally {
  await browser?.close();
  try { process.kill(-server.pid); } catch {}
}
