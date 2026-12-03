// Team Outlook freshness notice (V10 Pass B, PR #114 follow-up): rapid finals the full analysis does not yet include are
// named, with mixed string/numeric game ids, after a selected-team change and on the 60-second periodic refresh.
// Controlled fixtures only: fast-results.json and v10-team-outlook.json are intercepted; no production source is contacted.
// Usage: node web/tests/team-outlook-freshness.mjs   (after node scripts/v9_preview.mjs or a web build with staged data)
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { readFile } from 'node:fs/promises';
import { setTimeout as delay } from 'node:timers/promises';
import { chromium } from 'playwright';
import { startAsDeclinedVisitor } from './consent-prompt.mjs';
import { chooseSection, openDestination } from './section-navigation.mjs';

const PORT = 4393, base = `http://127.0.0.1:${PORT}/`;
const server = spawn('npx', ['vite', 'preview', '--host', '127.0.0.1', '--port', String(PORT), '--strictPort'], { cwd: 'web', stdio: 'ignore', detached: true });
const staged = JSON.parse(await readFile('web/dist/v10-team-outlook.json', 'utf8'));
const row = name => staged.teams.find(t => t.team === name) || { ...staged.teams[0], team: name };
const game = (game_id, opponent) => ({ game_id, opponent, site: 'home', official_win_probability: 0.6, official_margin: 3.5, opponent_rating_rank: 20, opponent_record: [8, 4], advantages: [], concerns: [] });
// Texas Tech: two pending games; Baylor: one. Retained ids are numeric (as team_outlook publishes them).
const outlook = { ...staged, sources: { ...staged.sources, report_retrieved_at: '2026-12-05T18:00:00Z' },
  teams: [{ ...row('Texas Tech'), upcoming: [game(9001, 'Utah'), game(9002, 'BYU')] }, { ...row('Baylor'), upcoming: [game(9003, 'TCU')] }] };
const final = (game_id, home, away, home_score, away_score, status = 'provisional') => ({ game_id, home, away, home_score, away_score, status, observed_at: '2026-12-05T21:00:00Z' });
let feed = { schema_version: 1, revision: 1, generated_at: '2026-12-05T20:00:00Z', events: [] }, feedRequests = 0;
let browser;
try {
  for (let i = 0; i < 60; i++) { try { if ((await fetch(base)).ok) break; } catch {} await delay(300); }
  browser = startAsDeclinedVisitor(await chromium.launch());
  for (const width of [390, 1536]) {
    const context = await browser.newContext({ viewport: { width, height: 900 } });
    await context.route('**/*', r => ['127.0.0.1', 'localhost'].includes(new URL(r.request().url()).hostname) ? r.continue() : r.abort());
    const page = await context.newPage(), errors = [];
    page.on('pageerror', e => errors.push(e.message));
    await page.clock.install({ time: new Date('2026-12-05T20:30:00Z') });
    await page.route('**/v10-team-outlook.json', r => r.fulfill({ json: outlook }));
    await page.route('**/fast-results.json', r => { feedRequests++; return r.fulfill({ json: feed }); });
    feed = { ...feed, events: [final('9999', 'Ohio State', 'Michigan', 24, 17)] };   // unrelated final: never named
    await page.goto(base, { waitUntil: 'networkidle' });
    await openDestination(page, 'Teams'); await chooseSection(page, 'Teams sections', 'Team Profiles');
    const field = page.getByLabel(/^Choose School$/i).locator('visible=true').first();
    const choose = async team => {
      if (await field.evaluate(e => e.tagName) === 'SELECT') await field.selectOption(team);
      else { await field.fill(team); const list = await field.getAttribute('aria-controls');
        await page.locator(`#${list.replace(/:/g, '\\:')}`).getByRole('option', { name: team, exact: true }).click(); }
    };
    await choose('Texas Tech');
    const panel = page.locator('details.team-outlook').first();
    await panel.locator(':scope > summary').click();
    const notice = panel.locator('.team-outlook-stale');
    assert.match(await panel.locator('.team-outlook-freshness').innerText(), /Results through Dec 5/);
    assert.equal(await notice.count(), 0, 'a final for another game must not be named');

    // Periodic refresh: a final published after the profile opened (string id vs numeric retained id) is named.
    feed = { ...feed, revision: 2, events: [...feed.events, final('9001', 'Texas Tech', 'Utah', 31, 20)] };
    const before = feedRequests;
    await page.clock.runFor(60_000);
    await notice.waitFor();
    assert.ok(feedRequests > before, 'the 60-second refresh must re-read fast-results.json');
    assert.equal(await notice.getAttribute('role'), 'status');
    assert.match(await notice.innerText(), /^Utah 20, Texas Tech 31 \(provisional\): this final is published in Game Results but not yet included here/);
    assert.doesNotMatch(await notice.innerText(), /Ohio State/);

    // Rapid successive results: a second final (numeric id) and a verified correction arrive in one refresh.
    feed = { ...feed, revision: 3, events: [final('9999', 'Ohio State', 'Michigan', 24, 17), final('9001', 'Texas Tech', 'Utah', 31, 21, 'corrected'), final(9002, 'Texas Tech', 'BYU', 27, 24)] };
    await page.clock.runFor(60_000);
    await page.waitForFunction(() => /these finals are/.test(document.querySelector('details.team-outlook .team-outlook-stale')?.textContent || ''));
    const both = await notice.innerText();
    assert.match(both, /^Utah 21, Texas Tech 31; BYU 24, Texas Tech 27 \(provisional\): these finals are published/);

    // Selected-team change: Baylor's numeric-id final is named; Texas Tech's are not carried over.
    feed = { ...feed, revision: 4, events: [...feed.events, final(9003, 'Baylor', 'TCU', 14, 28, 'confirmed')] };
    await choose('Baylor');
    const baylor = page.locator('details.team-outlook').first();
    if (!(await baylor.evaluate(d => d.open))) await baylor.locator(':scope > summary').click();
    await page.waitForFunction(() => /TCU 28, Baylor 14/.test(document.querySelector('details.team-outlook .team-outlook-stale')?.textContent || ''));
    const baylorText = await baylor.locator('.team-outlook-stale').innerText();
    assert.match(baylorText, /^TCU 28, Baylor 14: this final is published/);
    assert.doesNotMatch(baylorText, /Texas Tech|Utah|BYU/);

    // Once the full analysis includes the game (no longer upcoming), the notice clears on the next refresh.
    outlook.teams[1] = { ...outlook.teams[1], upcoming: [] };
    await page.reload({ waitUntil: 'networkidle' });
    await openDestination(page, 'Teams'); await chooseSection(page, 'Teams sections', 'Team Profiles'); await choose('Baylor');
    await page.locator('details.team-outlook').first().locator(':scope > summary').click();
    await page.clock.runFor(60_000);
    assert.equal(await page.locator('details.team-outlook .team-outlook-stale').count(), 0, 'an included final must not be named');
    outlook.teams[1] = { ...outlook.teams[1], upcoming: [game(9003, 'TCU')] };

    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth) <= 1, `overflow at ${width}px`);
    assert.deepEqual(errors, []);
    await context.close();
    console.log(`team outlook freshness ${width}px: ok`);
  }
} finally {
  await browser?.close();
  try { process.kill(-server.pid); } catch {}
}
