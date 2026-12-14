// Reviewed research knowledge reaches Home, Teams, Compare, Rankings and Research, and fails closed when absent.
// A fixed fixture replaces research-knowledge.json so the journeys do not depend on what the desks have filed.
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { chromium } from 'playwright';
import { setTimeout as delay } from 'node:timers/promises';
import { startAsDeclinedVisitor } from './consent-prompt.mjs';
import { chooseSection, openDestination, chooseSchool } from './section-navigation.mjs';
import { stageFor, serveStage } from './season-stage.mjs';

const note = (id, overrides) => ({
  id, question: 'Fixture question', categories: ['offense'], teams: ['Iowa'], scope: 'team', period: '2016–2026',
  finished_at: '2026-12-14T02:40:00Z', verdict: 'mixed', confidence: 'moderate', verification: 'Independently reviewed',
  reviewed_at: '2026-12-14T04:20:00Z', qualifications: [], method: 'Season-to-season correlation over 534 pairs.',
  limitations: ['Fixture limitation text.'], open_questions: ['Fixture open question.'],
  record_url: 'https://github.com/landrumc16/College-Football-Analytics/blob/research/journal/fixture.json', version: 1,
  claims: [{ text: 'Fixture claim text.', label: 'Pattern in the data', period: '2016–2024', teams: ['Iowa'], evidence: ['retained data'] }],
  ...overrides,
});
const fixture = {
  schema_version: 1, generated_at: '2026-12-14T05:00:00Z', journal_commit: 'f'.repeat(40), governance_tree: 'b'.repeat(40),
  policy: 'Fixture policy.',
  notes: [
    note('C-fixture-team', { headline: 'Iowa close-game run rate is mostly stable', summary: 'Fixture team summary.' }),
    note('C-fixture-league', { headline: 'Run share in close games carries over', summary: 'Fixture league summary.', teams: [], scope: 'league',
      categories: ['identity'], claims: [] }),
  ],
  withdrawn: [{ id: 'C-fixture-withdrawn', question: 'Withdrawn fixture question', reason: 'Failed review.' }],
  held: [{ id: 'C-fixture-held', reason: 'awaiting independent review' }],
};

const stage = await stageFor(() => true);
const server = spawn('npm', ['run', 'preview', '--', '--host', '127.0.0.1', '--port', '4183', '--strictPort'], { cwd: 'web', stdio: 'ignore', detached: true });
const url = 'http://127.0.0.1:4183/';
let browser;
try {
  for (let i = 0; i < 40; i++) { try { if ((await fetch(url)).ok) break; } catch {} await delay(500); }
  browser = startAsDeclinedVisitor(await chromium.launch({ headless: true }));
  // Phone Home with and without research published: the insight costs at most one touch target and Home stays
  // within two phone screens (the Program Spotlight is reorganized to make room, nothing else grows).
  const homeHeight = async fulfil => {
    const context = await browser.newContext({ viewport: { width: 375, height: 844 }, deviceScaleFactor: 1 });
    await serveStage(context, stage);
    await context.route('**/research-knowledge.json*', fulfil);
    const page = await context.newPage();
    await page.goto(url, { waitUntil: 'networkidle' });
    await page.locator('.editorial-spotlight').waitFor();
    await delay(300);
    const height = await page.evaluate(() => document.documentElement.scrollHeight);
    await context.close();
    return height;
  };
  const without = await homeHeight(route => route.fulfill({ status: 404, body: '' }));
  const withResearch = await homeHeight(route => route.fulfill({ json: fixture }));
  assert.ok(withResearch - without <= 52, `Phone Home research insight must cost at most one touch target (${without} → ${withResearch})`);
  assert.ok(withResearch <= 2 * 844, `Phone Home exceeds two screens with research: ${withResearch}px`);
  console.log(`Phone Home: ${without}px without research, ${withResearch}px with the Program Spotlight insight`);
  for (const width of [375, 768, 1536]) {
    const context = await browser.newContext({ viewport: { width, height: width === 1536 ? 900 : 844 }, deviceScaleFactor: 1 });
    await serveStage(context, stage);
    await context.route('**/research-knowledge.json*', route => route.fulfill({ json: fixture }));
    const page = await context.newPage();
    page.setDefaultTimeout(10000);
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    await page.goto(url, { waitUntil: 'networkidle' });

    // Home: the insight sits inside Program Spotlight at every width: one line on tablet and desktop, a touch target of
    // at most two lines on phones. It opens Research.
    const home = page.getByRole('button', { name: 'Research Desk: Iowa close-game run rate is mostly stable. 2 reviewed findings.', exact: true });
    const line = await home.boundingBox();
    assert.ok(line && line.height <= (width >= 768 ? 30 : 44) && (width >= 768 || line.height >= 44) && line.x >= 0
      && line.x + line.width <= width + 1, `Home research line ${JSON.stringify(line)}`);
    assert.equal(await page.locator('.editorial-spotlight .editorial-research').count(), 1);
    await home.click();
    // Research lists reviewed findings, the held count and withdrawn findings.
    const library = page.getByRole('region', { name: 'Research discoveries', exact: true });
    await library.getByText('2 reviewed findings · 1 awaiting independent review', { exact: false }).waitFor();
    await library.getByLabel('Search findings').fill('close-game');
    assert.equal(await library.locator('.research-note').count(), 1);
    const card = library.locator('.research-note').first();
    await card.getByText('Evidence & Limits', { exact: true }).click();
    for (const text of ['Pattern in the data', 'Fixture claim text.', 'Fixture limitation text.', 'Fixture open question.']) await card.getByText(text, { exact: false }).waitFor();
    await library.getByText('Withdrawn After Review · 1', { exact: true }).waitFor();

    // Teams: the profile groups the school's findings; league findings are not repeated there.
    await openDestination(page, 'Teams');
    await chooseSection(page, 'Teams sections', 'Team Profiles');
    await chooseSchool(page, 'Choose School', 'Iowa');
    const team = page.locator('.research-team');
    await team.getByText('What Our Research Says · 1', { exact: true }).waitFor();
    await team.getByRole('heading', { name: 'Offense', exact: true }).waitFor();

    // Compare: the school's finding plus league-wide findings that apply.
    await chooseSection(page, 'Teams sections', 'Compare & What If');
    await chooseSchool(page, 'First School', 'Iowa');
    await chooseSchool(page, 'Second School', 'Texas Tech');
    const matchup = page.locator('.research-matchup');
    await matchup.locator(':scope > summary').click();
    await matchup.getByRole('heading', { name: 'League-wide findings that apply', exact: true }).waitFor();
    await matchup.getByText('Iowa close-game run rate is mostly stable', { exact: true }).waitFor();

    // Rankings: context only; the ranking table is unchanged.
    await openDestination(page, 'Rankings');
    const context_ = page.locator('.research-rankings');
    await context_.locator(':scope > summary').click();
    await context_.getByText('Rankings and ratings are unchanged by research findings.', { exact: false }).waitFor();

    // Playoffs: the opening-round matchups (official field, or the projection before it) carry the research behind
    // them; league-wide findings apply to every game, so the panel appears whenever a bracket is published.
    await openDestination(page, 'Playoffs');
    const bracket = page.locator('.research-playoffs');
    await bracket.locator(':scope > summary').click();
    await bracket.getByText('Seeds, playoff odds and forecasts are unchanged by research findings.', { exact: false }).waitFor();
    await bracket.getByRole('heading', { name: 'League-wide findings that apply', exact: true }).waitFor();
    assert.equal(await page.locator('.research-playoffs').count(), 1);

    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
    assert.ok(overflow <= 1, `Horizontal overflow ${overflow}px at ${width}`);
    assert.deepEqual(errors, []);
    await context.close();
    console.log(`Research knowledge journeys passed at ${width}px`);
  }

  // Fails closed: a missing or malformed file leaves every page as it was.
  for (const fulfil of [route => route.fulfill({ status: 404, body: '' }), route => route.fulfill({ json: { schema_version: 2, notes: 'x' } })]) {
    const context = await browser.newContext({ viewport: { width: 390, height: 844 } });
    await serveStage(context, stage);
    await context.route('**/research-knowledge.json*', fulfil);
    const page = await context.newPage();
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    await page.goto(url, { waitUntil: 'networkidle' });
    await page.getByRole('heading', { name: 'Featured Matchups', exact: true }).waitFor({ state: 'attached' }).catch(() => {});
    assert.equal(await page.locator('.editorial-research').count(), 0);
    await openDestination(page, 'Research');
    await delay(300);
    assert.equal(await page.locator('.research-library').count(), 0);
    assert.deepEqual(errors, []);
    await context.close();
  }
  console.log('Research knowledge fails closed when missing or malformed');
} finally {
  await browser?.close();
  try { process.kill(-server.pid); } catch {}
}
