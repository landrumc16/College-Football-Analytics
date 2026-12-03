// V10 Pass D (M8 + M9): Home briefings for saved teams, since-last-visit changes, the Structured Football Analyst and the
// Championship & Playoff Paths panel, at five widths. Uses the staged build data (web/dist); no production source.
// Usage: node web/tests/team-briefing.mjs   (after a web build with the generated V10 evidence staged)
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { readFile } from 'node:fs/promises';
import { setTimeout as delay } from 'node:timers/promises';
import { chromium } from 'playwright';
import { startAsDeclinedVisitor } from './consent-prompt.mjs';

const PORT = 4394, base = `http://127.0.0.1:${PORT}/`;
const server = spawn('npx', ['vite', 'preview', '--host', '127.0.0.1', '--port', String(PORT), '--strictPort'], { cwd: 'web', stdio: 'ignore', detached: true });
const report = JSON.parse(await readFile('web/dist/season-report.json', 'utf8'));
const paths = JSON.parse(await readFile('web/dist/v10-playoff-paths.json', 'utf8'));
// Two saved teams from the published data: a title-game participant (own-game conditionals) and another contender.
const first = (paths.teams.find(t => t.own_games.length) || paths.teams[0]).team;
const second = paths.teams.find(t => t.team !== first).team;
const row = report.rankings.find(r => r.team === first);
const earlier = { team: first, at: '2026-11-25T00:00:00Z', rank: row.rank + 3, rating: row.rating - 1, wins: row.wins, losses: row.losses, cfp_field: null, committee_rank: null, ap_rank: null, completed: 0 };
const completed = report.schedule.filter(g => g.completed && (g.home === first || g.away === first) && g.home_score != null).length;
earlier.completed = completed;          // no new results: the comparison shows exactly the rank change
let browser;
try {
  for (let i = 0; i < 60; i++) { try { if ((await fetch(base)).ok) break; } catch {} await delay(300); }
  browser = startAsDeclinedVisitor(await chromium.launch());
  for (const width of [375, 390, 430, 768, 1536]) {
    const context = await browser.newContext({ viewport: { width, height: width === 1536 ? 900 : 844 } });
    await context.route('**/*', r => ['127.0.0.1', 'localhost'].includes(new URL(r.request().url()).hostname) ? r.continue() : r.abort());
    await context.addInitScript(([favorites, last]) => { if (!sessionStorage.getItem('briefing-seeded')) { sessionStorage.setItem('briefing-seeded', '1');
      localStorage.setItem('cfba-favorites-v1', JSON.stringify(favorites)); localStorage.setItem('cfb-last-visit-v1', JSON.stringify(last)) } },
      [[first, second, null], { [first]: earlier }]);
    const page = await context.newPage(), errors = [];
    page.on('pageerror', e => errors.push(e.message));
    page.on('console', m => { if (m.type() === 'error' && !/404|Failed to load resource/.test(m.text())) errors.push(m.text()) });
    await page.goto(base, { waitUntil: 'networkidle' });
    // In the app menu (the approved Home keeps its two-screen height); the briefing summary counts the changes.
    await page.locator('.editorial-menu > summary').click();
    const summary = page.locator('details.team-briefing > summary');
    assert.match(await summary.getAttribute('aria-label'), /Team briefings and analyst: \d+ changes? since your last visit/);
    assert.match(await summary.textContent(), /^My Teams Briefing · \d+ New$/);
    await summary.click();
    const card = page.getByRole('article', { name: `${first} briefing` });
    await card.waitFor();
    const text = await card.textContent();
    assert.match(text, new RegExp(`Since Your Last Visit:.*Model rank #${row.rank + 3} → #${row.rank}`), text);
    assert.match(text, /Playoff chance/);
    assert.match(await page.getByRole('article', { name: `${second} briefing` }).textContent(), /First visit saved in this browser/);
    // Optional multi-team following: brief only the first team, remembered in this browser.
    await page.getByLabel('Teams to brief').selectOption('first');
    assert.equal(await page.getByRole('article', { name: `${second} briefing` }).count(), 0);
    await page.getByLabel('Teams to brief').selectOption('all');
    // Structured Football Analyst: every question names evidence, uncertainty and freshness, and links to an existing section.
    await page.getByText('Ask the Football Analyst').click();
    await page.getByLabel('Analyst team').selectOption(first);
    for (const q of ['playoff', 'next', 'record', 'strength', 'changes', 'reliability']) {
      await page.getByLabel('Analyst question').selectOption(q);
      const answer = await page.locator('.analyst-answer').textContent();
      assert.match(answer, /Answer:.*Uncertainty:.*Freshness:/s, q);
    }
    await page.getByLabel('Analyst question').selectOption('playoff');
    await page.locator('.analyst-answer button').click();
    assert.equal(await page.locator('.editorial-menu').evaluate(e => e.open), false, 'the menu closes when a link is followed');
    const panel = page.getByRole('region', { name: 'Championship and Playoff Paths' });
    await panel.waitFor();
    assert.equal(await panel.getByLabel('Playoff path team').inputValue(), first);
    assert.match(await panel.textContent(), /not the committee's ranking|committee/);
    for (const view of ['bubble', 'bracket', 'accountability', 'path']) {
      await panel.getByLabel('Playoff path view').selectOption(view);
      await delay(100);
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
      assert.ok(overflow <= 1, `${width}px ${view}: page overflows by ${overflow}px`);
    }
    // A reload in the same session keeps this visit's comparison point.
    await page.goto(base, { waitUntil: 'networkidle' });
    await page.locator('.editorial-menu > summary').click();
    await page.locator('details.team-briefing > summary').click();
    assert.match(await page.getByRole('article', { name: `${first} briefing` }).textContent(), /Model rank/);
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth) <= 1);
    assert.deepEqual(errors, [], `${width}px console errors`);
    await context.close();
    console.log(`${width}px: briefings, analyst and playoff paths passed`);
  }
  console.log('TEAM BRIEFING AND PLAYOFF PATHS: PASSED');
} finally {
  await browser?.close();
  try { process.kill(-server.pid); } catch {}
}
