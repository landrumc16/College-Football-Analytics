// Browser acceptance: the Compare matchup analysis at five widths with the real published data. The analysis restates
// the existing current-ratings outcome exactly, shows decisive matchups and uncertainty, and fits every width.
import assert from 'node:assert/strict';
import { mkdir, readFile } from 'node:fs/promises';
import { spawn } from 'node:child_process';
import { setTimeout as delay } from 'node:timers/promises';
import { chromium } from 'playwright';
import { startAsDeclinedVisitor } from './consent-prompt.mjs';
import { chooseSection, chooseSchool, openDestination } from './section-navigation.mjs';

const PORT = 4207, base = `http://127.0.0.1:${PORT}/`, evidence = 'docs/evidence/matchup-analysis';
await mkdir(evidence, { recursive: true });
const report = JSON.parse(await readFile('web/public/season-report.json', 'utf8'));
const stats = JSON.parse(await readFile('web/public/v8-team-stats.json', 'utf8'));
const rated = report.rankings.filter(t => stats.teams[t.team]);
const [HOME, AWAY] = [rated[0].team, rated[12].team];

const server = spawn('npm', ['run', 'preview', '--', '--host', '127.0.0.1', '--port', String(PORT), '--strictPort'], { cwd: 'web', stdio: 'ignore', detached: true });
let browser;
try {
  for (let i = 0; i < 40; i++) { try { if ((await fetch(base)).ok) break; } catch {} await delay(500); }
  browser = startAsDeclinedVisitor(await chromium.launch());
  for (const width of [375, 390, 430, 768, 1536]) {
    const page = await browser.newPage({ viewport: { width, height: width === 1536 ? 900 : 844 }, deviceScaleFactor: width === 390 || width === 1536 ? 2 : 1 });
    const errors = []; page.on('pageerror', e => errors.push(e.message));
    await page.goto(base, { waitUntil: 'networkidle' });
    await openDestination(page, 'Teams');
    await chooseSection(page, 'Teams sections', 'Compare & What If');
    await chooseSchool(page, 'First School', HOME);
    await chooseSchool(page, 'Second School', AWAY);
    await page.getByLabel('Game location').selectOption('neutral');
    const winner = (await page.locator('.matchup-result h3').innerText()).trim();
    const odds = await page.locator('.matchup-odds strong').allInnerTexts();
    const region = page.getByRole('region', { name: `Matchup analysis: ${HOME} vs ${AWAY}` });
    await region.waitFor();
    const headline = await region.locator('.matchup-analysis-headline').innerText();
    const winnerOdds = winner === HOME ? odds[0] : odds[1];
    assert.ok(headline.startsWith(`${winner} by about`), `${headline} names the model winner ${winner}`);
    assert.ok(headline.includes(`${winnerOdds} win chance`), `${headline} restates ${winnerOdds}`);
    for (const heading of ['How the Game Most Likely Unfolds', 'What Could Change the Outcome']) await region.getByRole('heading', { name: heading }).waitFor();
    assert.ok(await region.locator('.matchup-analysis-list li').count() >= 2, 'decisive matchups or uncertainty listed');
    await region.getByText('Evidence, Research and What Is Not Known').click();
    await region.getByText('Injuries, availability and depth-chart changes are not inferred.').waitFor();
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    assert.ok(overflow <= 1, `horizontal overflow ${overflow}px at ${width}`);
    const box = await region.boundingBox();
    assert.ok(box && box.x >= 0 && box.x + box.width <= width + 1, `analysis fits at ${width}`);
    await region.screenshot({ path: `${evidence}/compare-${width}.png` });
    assert.deepEqual(errors, [], `page errors at ${width}`);
    await page.close();
    console.log(`matchup analysis ${width}px: ${headline}`);
  }
} finally {
  await browser?.close();
  try { process.kill(-server.pid); } catch {}
}
