import { chooseSection, assertSection, assertNavigationFits, openDestination, PRIMARY } from './section-navigation.mjs';
import assert from 'node:assert/strict';
import { mkdir, writeFile } from 'node:fs/promises';
import { spawn } from 'node:child_process';
import { chromium } from 'playwright';
import { startAsDeclinedVisitor } from './consent-prompt.mjs';
import { setTimeout as delay } from 'node:timers/promises';
import { stageFor, serveStage } from './season-stage.mjs';

// Featured Matchups need a published upcoming game: live while one remains, otherwise the controlled championship-week
// stage (which also exercises the pre-selection CFP Outlook). The live stage's own Home is checked below either way.
const upcomingIn = report => { const remaining = new Set(report.schedule.filter(g => !g.completed).map(g => g.game_id)); return report.predictions.filter(p => remaining.has(p.game_id)); };
const stage = await stageFor(s => upcomingIn(s.report).length > 0);

const server = spawn('npm', ['run', 'preview', '--', '--host', '127.0.0.1', '--port', '4179', '--strictPort'], { cwd: 'web', stdio: 'ignore', detached: true });
const url = 'http://127.0.0.1:4179/';
let browser;
let activePage;
try {
  for (let i = 0; i < 40; i++) { try { if ((await fetch(url)).ok) break; } catch {} await delay(500); }
  browser = startAsDeclinedVisitor(await chromium.launch({ headless: true }));
  await mkdir('web/editorial-evidence', { recursive: true });
  const results = [];
  for (const width of [375,390,430,768,1536]) {
    const context = await browser.newContext({ viewport: { width, height: width === 1536 ? 900 : 844 }, deviceScaleFactor: 1 });
    await serveStage(context, stage);
    const page = await context.newPage();
    activePage = page;
    page.setDefaultTimeout(10000);
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    await page.goto(url, { waitUntil: 'networkidle' });
    await page.getByRole('heading', { name: 'Featured Matchups', exact: true }).waitFor();
    const editor = page.locator('.editorial-favorite-editor');
    await editor.locator(':scope > summary').click();
    for (const team of ['Texas Tech','Texas A&M','Georgia']) {
      const add = editor.locator('.favorite-add');
      if (!(await add.evaluate(element => element.open))) await add.locator('summary').click();
      await editor.getByLabel('Add Favorite Team').fill(team);
      await editor.getByRole('button', { name: 'Save Team', exact: true }).click();
      await editor.getByRole('button', { name: `Remove ${team} from favorites`, exact: true }).waitFor();
    }
    await page.reload({ waitUntil: 'networkidle' });
    await page.getByText('Texas Tech is trending up.', { exact: true }).waitFor();
    for (const name of ['Featured Matchups','My Teams','Rankings Snapshot','Playoff Watch','Program Spotlight']) await page.getByRole('heading', { name, exact: true }).waitFor();
    const nav = page.getByRole('navigation', { name: 'Main navigation', exact: true });
    assert.deepEqual(await nav.getByRole('button').allTextContents(), PRIMARY);
    assert.equal(await page.getByRole('tab', { name: 'This Week', exact: true }).count(), 0);
    assert.equal(await page.getByRole('tab', { name: 'Game Predictions', exact: true }).count(), 0);
    const data = await page.evaluate(async () => ({ season: await (await fetch('./season-report.json')).json(), cards: await (await fetch('./v5-program-report-cards.json')).json(),
      postseason: await fetch('./postseason-2026.json').then(r => r.ok ? r.json() : null).catch(() => null) }));
    const remaining = new Set(data.season.schedule.filter(game => !game.completed).map(game => game.game_id));
    const upcoming = data.season.predictions.filter(game => remaining.has(game.game_id));
    const nextWeek = Math.min(...upcoming.map(game => game.week));
    const availableFeatured = upcoming.filter(game => game.week === nextWeek);
    assert.ok(availableFeatured.length > 0, 'Need a published upcoming matchup for featured-link acceptance');
    // The primary favorite's next game leads Featured Matchups: an extra card when it is not a game of that week (a later
    // regular-season game, a bowl or CFP game, or a bye seed's quarterfinal).
    const primary = 'Texas Tech', plays = g => [g.home, g.away].includes(primary)
    const officialSeed = data.season.official_cfp_selections?.seeds?.length === 12 ? data.season.official_cfp_selections.seeds.find(s => s.team === primary)?.seed : undefined
    const favoriteElsewhere = !availableFeatured.some(plays) && (upcoming.some(plays) || (data.postseason?.games || []).some(g => !g.completed && plays(g)) || (officialSeed ?? 99) <= 4)
    const featuredCount = availableFeatured.length + (favoriteElsewhere ? 1 : 0)
    assert.equal(await page.locator('.editorial-game').count(), Math.min(3, featuredCount));
    assert.equal(await page.locator('.editorial-game:visible').count(), Math.min(width < 768 ? 2 : 3, featuredCount));
    if (upcoming.some(plays) || (data.postseason?.games || []).some(g => !g.completed && plays(g))) assert.match(await page.locator('.editorial-game').first().innerText(), /^NEXT GAME · /);
    assert.equal(await page.locator('.editorial-team-row').count(), 3);
    assert.equal(await page.locator('.editorial-rankings li').count(), 5);
    const tech = data.cards.programs.find(row => row.team === 'Texas Tech');
    const spotlight = await page.locator('.editorial-spotlight').innerText();
    for (const window of ['3','10']) assert.ok(spotlight.includes((100*tech.trajectory.windows[window]).toFixed(1)+'%'));
    const dimensions = await page.evaluate(() => ({ width: innerWidth, height: innerHeight, scrollWidth: document.documentElement.scrollWidth, scrollHeight: document.documentElement.scrollHeight, homeHeight: document.querySelector('.editorial-home').getBoundingClientRect().height }));
    assert.ok(dimensions.scrollWidth <= width+1, JSON.stringify(dimensions));
    if (width < 768) {
      const position = await nav.evaluate(element => ({ position: getComputedStyle(element).position, bottom: element.getBoundingClientRect().bottom }));
      assert.equal(position.position, 'fixed'); assert.ok(Math.abs(position.bottom-dimensions.height)<=1);
      assert.ok(dimensions.scrollHeight <= 2*844, 'Homepage exceeds two phone screens: '+JSON.stringify(dimensions));
    }
    await page.evaluate(() => window.scrollTo(0,0));
    await page.mouse.move(0,0);
    await page.screenshot({ path: `web/editorial-evidence/home-${width}.png`, fullPage: false });
    await page.screenshot({ path: `web/editorial-evidence/home-${width}-full.png`, fullPage: true });
    if (width < 768) {
      await page.evaluate(() => window.scrollTo(0,document.documentElement.scrollHeight));
      await page.screenshot({ path: `web/editorial-evidence/home-bottom-${width}.png` });
      await page.evaluate(() => window.scrollTo(0,0));
    }
    // Keyboard operation of primary destinations and scrollable secondary tabs.
    const rankingsButton = nav.getByRole('button', { name: 'Rankings', exact: true });
    await rankingsButton.focus(); await page.keyboard.press('Enter');
    await assertSection(page, 'Rankings sections', 'Model Rankings');
    await nav.getByRole('button', { name: 'Teams', exact: true }).click();
    for (const label of ['Overview','Schedule & Predictions','Historical Intelligence','Program Report Card']) {
      await chooseSection(page, 'Team Profile Sections', label);
      await assertNavigationFits(page, 'Team Profile Sections', width);
      await page.screenshot({ path: `web/editorial-evidence/profile-${label.split(' ')[0].toLowerCase()}-${width}.png`, fullPage: true });
    }
    for (const destination of ['Rankings','Teams','Playoffs','Research']) {
      await openDestination(page, destination);
      const group = `${destination} sections`;
      const dropdown = await assertNavigationFits(page, group, width);
      if (width === 1536) assert.equal(dropdown, false, 'Desktop tabs should fit');
      const lastLabel = dropdown ? await page.getByRole('combobox', { name: group, exact: true }).locator('option').last().textContent()
        : await page.getByRole('tablist', { name: group, exact: true }).getByRole('tab').last().textContent();
      await chooseSection(page, group, lastLabel);
      await page.evaluate(() => window.scrollTo(0,0));
      await page.screenshot({ path: `web/editorial-evidence/secondary-${destination.toLowerCase()}-${width}.png` });
    }
    await nav.getByRole('button', { name: 'Home', exact: true }).click();
    // Links open the existing, actual detailed application views.
    // A favorite's bowl or CFP game opens the matchup analysis for that game; scheduled regular-season games open Game Predictions.
    const playoffCard = page.locator('.editorial-game:visible', { hasText: /^NEXT GAME · (CFP|COLLEGE FOOTBALL PLAYOFF|.*BOWL)/ });
    if (await playoffCard.count()) {
      await playoffCard.first().click();
      await page.getByRole('heading', { name: 'Compare Teams', exact: true }).waitFor();
      assert.match(await page.locator('.matchup-inputs').innerText(), /Selected: Texas Tech/);
      await nav.getByRole('button', { name: 'Home', exact: true }).click();
    }
    const featured = page.locator('.editorial-game:visible').filter({ hasNotText: /^NEXT GAME · (CFP|COLLEGE FOOTBALL PLAYOFF|.*BOWL)/ }).first();
    const matchupText = await featured.innerText();
    await featured.click();
    await page.getByRole('heading', { name: 'Game Predictions', exact: true }).waitFor();
    assert.ok(await page.locator('.prediction-card').count());
    await nav.getByRole('button', { name: 'Home', exact: true }).click();
    await page.getByRole('button', { name: 'Open Texas Tech Team Profile', exact: true }).click();
    await page.getByRole('heading', { name: 'Team Profile', exact: true }).waitFor();
    assert.equal(await page.getByLabel('Choose School').inputValue(), 'Texas Tech');
    await nav.getByRole('button', { name: 'Home', exact: true }).click();
    await page.getByRole('button', { name: 'Full Rankings', exact: false }).click();
    await page.getByRole('heading', { name: 'Model Rankings', exact: true }).waitFor();
    await nav.getByRole('button', { name: 'Home', exact: true }).click();
    // Season stage: once the committee's 12 seeds are published, Home links to the official bracket instead of the projection.
    const officialField = data.season.official_cfp_selections?.seeds?.length === 12;
    await page.getByRole('button', { name: officialField ? 'Official Bracket' : 'CFP Outlook', exact: false }).click();
    await page.getByRole('heading', { name: officialField ? 'Official 12-Team CFP Field' : 'Projected 12-Team CFP Field', exact: true }).waitFor();
    assert.equal(await page.getByRole('heading', { name: officialField ? 'Projected 12-Team CFP Field' : 'Official 12-Team CFP Field', exact: true }).count(), 0);
    await nav.getByRole('button', { name: 'Home', exact: true }).click();
    await page.locator('.editorial-spotlight .editorial-story-link').click();
    await assertSection(page, 'Team Profile Sections', 'Historical Intelligence');
    if (width === 390) {
      await page.setViewportSize({ width: 1536, height: 900 });
      await page.getByRole('tablist', { name: 'Team Profile Sections', exact: true }).waitFor();
      await assertSection(page, 'Team Profile Sections', 'Historical Intelligence');
      await page.setViewportSize({ width: 390, height: 844 });
      await page.getByRole('combobox', { name: 'Team Profile Sections', exact: true }).waitFor();
      await assertSection(page, 'Team Profile Sections', 'Historical Intelligence');
    }
    assert.equal(await page.getByLabel('Choose School').inputValue(), 'Texas Tech');
    if (width === 1536) {
      // Constrained desktop containers must also use a picker, regardless of viewport.
      const constrained = await page.addStyleTag({ content: '.team-profile{max-width:420px}' });
      await page.getByRole('combobox', { name: 'Team Profile Sections', exact: true }).waitFor();
      await assertSection(page, 'Team Profile Sections', 'Historical Intelligence');
      await assertNavigationFits(page, 'Team Profile Sections', width);
      await page.screenshot({ path: 'web/editorial-evidence/secondary-narrow-container-1536.png' });
      await constrained.evaluate(element => element.remove());
      await page.getByRole('tablist', { name: 'Team Profile Sections', exact: true }).waitFor();
      await assertSection(page, 'Team Profile Sections', 'Historical Intelligence');
    }
    await nav.getByRole('button', { name: 'Home', exact: true }).click();
    await page.locator('summary[aria-label="App menu"]').click();
    const about = page.getByLabel('About, privacy and getting started');
    await about.locator('summary').click();
    await about.getByText('Favorites are stored only in this browser', { exact: false }).waitFor();
    assert.deepEqual(errors, []);
    results.push({ width, dimensions, featured: matchupText, spotlight, favoriteTeams: ['Texas Tech','Texas A&M','Georgia'], detailedLinks: 'passed', browserErrors: errors });
    console.log(`Editorial homepage acceptance passed at ${width}px: ${dimensions.scrollHeight}px document`);
    await context.close();
  }
  // The live stage's own Home: its featured games (or the no-games notice) and the bracket link matching its CFP stage.
  if (stage.controlled) {
    const live = stage.live.report, upcoming = upcomingIn(live), nextWeek = Math.min(...upcoming.map(g => g.week));
    const context = await browser.newContext({ viewport: { width: 390, height: 844 } }), page = activePage = await context.newPage();
    await page.goto(url, { waitUntil: 'networkidle' });
    await page.getByRole('heading', { name: 'Featured Matchups', exact: true }).waitFor();
    // Without saved teams: that week's games; once the regular season is over, the upcoming playoff games.
    const postseason = await page.evaluate(() => fetch('./postseason-2026.json').then(r => r.ok ? r.json() : null).catch(() => null))
    // Playoff games as the site identifies them: a playoff label in the postseason file, or a round in the Records Room
    // library (announced listings carry only the venue as their label), one per pairing.
    const facts = await page.evaluate(() => fetch('./knowledge/facts.json').then(r => r.ok ? r.json() : null).catch(() => null))
    const pair = g => [g.home, g.away].sort().join('|')
    const playoffGames = [...new Map([
      ...(postseason?.games || []).filter(g => !g.completed && /\b(CFP|College Football Playoff) (First Round|Quarterfinal|Semifinal|National Championship)\b/i.test(g.label || '')),
      ...(facts?.games || []).filter(g => g.round && !g.completed),
    ].map(g => [pair(g), g])).values()]
    assert.equal(await page.locator('.editorial-game').count(), Math.min(3, upcoming.length ? upcoming.filter(g => g.week === nextWeek).length : playoffGames.length));
    if (!upcoming.length && !playoffGames.length) await page.getByText('No upcoming games in the published report.', { exact: true }).waitFor();
    const official = live.official_cfp_selections?.seeds?.length === 12;
    await page.getByRole('button', { name: official ? 'Official Bracket' : 'CFP Outlook', exact: false }).waitFor();
    await context.close();
    console.log(`Live Home: ${upcoming.length} upcoming game(s), ${official ? 'official bracket' : 'CFP outlook'} link`);
  }
  await writeFile('web/editorial-evidence/preview-checks.json', JSON.stringify(results,null,2));
} catch (error) {
  if (activePage && !activePage.isClosed()) await activePage.screenshot({ path: 'web/editorial-evidence/preview-failure.png', fullPage: true });
  throw error;
} finally {
  await browser?.close();
  try { process.kill(-server.pid, 'SIGTERM'); } catch (error) { if (error.code !== 'ESRCH') throw error; }
}
