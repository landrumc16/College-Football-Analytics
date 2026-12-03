// V10 Pass D (M8 + M9): Home briefings for saved teams, since-last-visit changes, the Structured Football Analyst and the
// Championship & Playoff Paths panel, at five widths. Uses the staged build data (web/dist); no production source.
// Usage: node web/tests/team-briefing.mjs   (after a web build with the generated V10 evidence and team-intelligence.json staged)
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { readFile } from 'node:fs/promises';
import { setTimeout as delay } from 'node:timers/promises';
import { chromium } from 'playwright';
import { startAsDeclinedVisitor } from './consent-prompt.mjs';
import { chooseSchool } from './section-navigation.mjs';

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
    // Home > My Teams: one collapsed line for the first saved team; the summary counts changes since the last visit.
    const summary = page.locator('.home-briefing details.team-briefing > summary');
    await summary.waitFor();
    assert.match(await summary.getAttribute('aria-label'), new RegExp(`^${first}: .*My Teams Briefing: \\d+ changes? since your last visit$`));
    assert.match(await summary.textContent(), new RegExp(`^${first} · .*Briefing · \\d+ New$`));
    const height = await page.locator('.home-briefing').evaluate(e => e.getBoundingClientRect().height);
    assert.ok(height <= 96, `${width}px collapsed Home briefing is ${height}px tall`);
    assert.equal(await page.getByText('Understand This Team').count(), 0, 'no duplicate profile button while collapsed');
    await summary.focus(); await page.keyboard.press('Enter');          // keyboard opens it
    const card = page.getByRole('article', { name: `${first} briefing details` });
    await card.waitFor();
    const text = await card.textContent();
    assert.match(text, new RegExp(`Since Your Last Visit:.*Model rank #${row.rank + 3} → #${row.rank}`), text);
    assert.match(await page.getByRole('article', { name: `${second} briefing details` }).textContent(), /Playoff chance.*First visit saved in this browser/s);
    // Optional multi-team following: brief only the first team, remembered in this browser.
    await page.getByLabel('Teams to brief').selectOption('first');
    assert.equal(await page.getByRole('article', { name: `${second} briefing details` }).count(), 0);
    await page.getByLabel('Teams to brief').selectOption('all');
    // Structured Football Analyst: typed questions; each answer names evidence, uncertainty and freshness and links onward.
    const analyst = page.getByRole('region', { name: 'Football Analyst' });
    const input = analyst.getByLabel('Ask the Football Analyst');
    for (const q of [`Will ${first} make the playoff?`, `Who does ${first} play next?`, `Is ${first}'s record misleading?`, `How good is ${first} really?`,
      'What changed since my last visit?', 'How accurate are your predictions?', `How does ${first} match up with ${second}?`]) {
      await input.fill(q); await input.press('Enter');
      const answer = await analyst.locator('.analyst-answer').textContent();
      assert.match(answer, /Answer:.*Uncertainty:.*Freshness:/s, q);
    }
    await input.fill('Who should I bet on this week?'); await input.press('Enter');
    assert.match(await analyst.locator('.analyst-answer').textContent(), /Not Supported: Betting advice is not provided/);
    await input.fill(`Will ${first} make the playoff?`); await input.press('Enter');
    await analyst.locator('.analyst-answer button').click();
    const panel = page.getByRole('region', { name: 'Championship and Playoff Paths' });
    await panel.waitFor();
    assert.equal(await panel.getByLabel('Playoff path team').inputValue(), first);
    assert.match(await panel.textContent(), /not the committee's ranking|committee/);
    assert.match(await panel.textContent(), /Rules Check \(All [\d,]+ Outcomes\)|no deterministic claims/);
    for (const view of ['bubble', 'bracket', 'accountability', 'path']) {
      await panel.getByLabel('Playoff path view').selectOption(view);
      await delay(100);
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
      assert.ok(overflow <= 1, `${width}px ${view}: page overflows by ${overflow}px`);
    }
    // The existing site search also takes questions (Teams > Team Profile).
    await page.getByRole('button', { name: 'Teams', exact: true }).first().click();
    const search = page.getByRole('combobox', { name: 'Choose School' });
    await search.fill(`How does ${first} match up with ${second}?`);
    const askOption = page.locator('[role=option].school-search-ask');
    await askOption.waitFor();
    await search.press('ArrowUp'); await search.press('Enter');          // keyboard: the Ask option is last
    const profileAnalyst = page.locator('.profile-analyst');
    await profileAnalyst.waitFor();
    assert.match(await profileAnalyst.textContent(), /Answer:.*Uncertainty:.*Freshness:/s);
    await profileAnalyst.getByRole('button', { name: 'Close the Analyst' }).click();
    assert.equal(await page.locator('.profile-analyst').count(), 0);
    // The profile shortcut opens the specific school, not the primary favorite or the previous path.
    await chooseSchool(page, 'Choose School', second);
    const directPath = page.getByRole('group', { name: 'Team Profile Shortcuts' }).getByRole('button', { name: 'Playoff Path', exact: true });
    await directPath.focus();
    await page.keyboard.press('Enter');
    await panel.getByLabel('Playoff path team').waitFor();
    assert.equal(await panel.getByLabel('Playoff path team').inputValue(), second);
    assert.ok(await panel.evaluate(element => document.activeElement === element), 'keyboard focus moves to the path section');
    await page.goBack();
    await page.getByRole('heading', { name: 'Team Profile', exact: true }).waitFor();
    assert.equal(await search.inputValue(), second);
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth) <= 1);
    // A reload in the same session keeps this visit's comparison point.
    await page.goto(base, { waitUntil: 'networkidle' });
    await page.locator('.home-briefing details.team-briefing > summary').click();
    assert.match(await page.getByRole('article', { name: `${first} briefing details` }).textContent(), /Model rank/);
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth) <= 1);
    assert.deepEqual(errors, [], `${width}px console errors`);
    await context.close();
    console.log(`${width}px: briefings, analyst and playoff paths passed`);
  }
  // A favorite outside the published shortlist must not silently display someone else's path.
  const outside = report.rankings.find(r => !paths.teams.some(t => t.team === r.team)
    && !['Miami (FL)', 'Appalachian State', 'Sam Houston State', 'ULM'].includes(r.team)).team
  const context = await browser.newContext({ viewport: { width: 390, height: 844 } })
  await context.addInitScript(team => localStorage.setItem('cfba-favorites-v1', JSON.stringify([team])), outside)
  const page = await context.newPage()
  await page.goto(base + '#/cfp', { waitUntil: 'networkidle' })
  const panel = page.getByRole('region', { name: 'Championship and Playoff Paths' })
  await panel.getByText(`No detailed playoff path is published for ${outside} in this report.`, { exact: true }).waitFor()
  const picker = panel.getByLabel('Playoff path team')
  assert.equal(await picker.inputValue(), outside)
  await picker.selectOption(first)
  assert.equal(await picker.inputValue(), first)
  assert.match(await panel.textContent(), /Model Chances:/)
  await context.close()
  console.log('TEAM BRIEFING AND PLAYOFF PATHS: PASSED');
} finally {
  await browser?.close();
  try { process.kill(-server.pid); } catch {}
}
