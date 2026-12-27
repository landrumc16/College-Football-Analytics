import { chooseSection, assertSection, openDestination, PRIMARY, chooseSchool } from './section-navigation.mjs';
import { mkdir } from 'node:fs/promises';
import { chromium } from 'playwright';
import { startAsDeclinedVisitor } from './consent-prompt.mjs';
import { spawn } from 'node:child_process';
import { setTimeout as delay } from 'node:timers/promises';
import { createServer } from 'node:http';
import { connect } from 'node:net';
import { pendingSchools } from './schedule-data.mjs';

// The same journeys validate the local build and the actual published app.
const liveUrl = process.env.DASHBOARD_URL;
const baseUrl = liveUrl ? new URL('./', liveUrl).href : 'http://127.0.0.1:4178/';
let denyNetwork = false;
const connections = new Set();
const networkGate = liveUrl ? createServer() : null;
if (networkGate) {
  // Closing these browser-only tunnels makes the live origin truly unreachable
  // to service-worker fetches without affecting the public site or other users.
  networkGate.on('connect', (request, socket, head) => {
    if (denyNetwork) { socket.destroy(); return; }
    const destination = new URL(`https://${request.url}`);
    const upstream = connect(Number(destination.port) || 443, destination.hostname);
    for (const connection of [socket, upstream]) {
      connections.add(connection);
      connection.on('close', () => connections.delete(connection));
      connection.on('error', () => { socket.destroy(); upstream.destroy(); });
    }
    upstream.once('connect', () => {
      socket.write('HTTP/1.1 200 Connection Established\r\n\r\n');
      if (head.length) upstream.write(head);
      socket.pipe(upstream); upstream.pipe(socket);
    });
  });
  await new Promise(resolve => networkGate.listen(0, '127.0.0.1', resolve));
}
// STATIC_SITE=<folder> runs the same journeys against a packaged static site served at the root of a host
// (hosting portability, e.g. the Cloudflare package) instead of the Vite preview of web/dist.
// CLOUDFLARE_DEV=<wrangler binary> serves it with Cloudflare's own asset handling (wrangler dev, cloudflare/wrangler.jsonc).
const startServer = () => process.env.STATIC_SITE && process.env.CLOUDFLARE_DEV
  ? spawn(process.env.CLOUDFLARE_DEV, ['dev', '--config', 'cloudflare/wrangler.jsonc', '--assets', process.env.STATIC_SITE, '--port', '4178', '--ip', '127.0.0.1'], { stdio: 'ignore', detached: true })
  : process.env.STATIC_SITE
  ? spawn('python3', ['scripts/static_host.py', process.env.STATIC_SITE, '4178'], { stdio: 'ignore', detached: true })
  : spawn('npm', ['run', 'preview', '--', '--host', '127.0.0.1', '--port', '4178', '--strictPort'], { cwd: 'web', stdio: 'ignore', detached: true });
let server = liveUrl ? null : startServer();
let browser;
async function waitForPreview() {
  if (liveUrl) return;
  let ready = false;
  for (let attempt = 0; attempt < 40; attempt++) {
    try {
      const response = await fetch('http://127.0.0.1:4178/');
      if (response.ok) { ready = true; break; }
    } catch {}
    await delay(500);
  }
  if (!ready) throw new Error('Dashboard development server did not start');
}

const sections = {
  home: ['Home', 'This Week'], predictions: ['Home', 'Game Predictions'],
  rankings: ['Rankings', 'Model Rankings'], ap: ['Rankings', 'Poll Rankings'], stock: ['Rankings', 'Team Stock Watch'],
  market: ['Market', 'Market Intelligence'],
  profile: ['Teams', 'Team Profiles'], compare: ['Teams', 'Compare & What If'], programs: ['Teams', 'Program Directory'], hype: ['Teams', 'Hype Index'], trajectory: ['Teams', 'Program Trajectory'],
  cfp: ['Playoffs', 'CFP Projections'], conferences: ['Playoffs', 'Conference Races'], contenders: ['Playoffs', 'Contenders & Pretenders'],
  research: ['Research', 'Prediction Accuracy'], history: ['Research', 'Historical Research'], methods: ['Research', 'Methodology'], sources: ['Research', 'Data Sources'], validation: ['Research', 'Model Validation'],
};
async function navigate(page, view) {
  const [destination, label] = sections[view];
  await openDestination(page, destination);
  if (view === 'home') return;
  if (view === 'market') { await page.getByRole('heading', { name: 'Market Analysis', exact: true, level: 2 }).waitFor(); return; }
  if (view === 'predictions') { await page.getByRole('button', { name: 'All Games', exact: false }).click(); return; }
  await chooseSection(page, `${destination} sections`, label);
}
async function profileTab(page, label) {
  await chooseSection(page, 'Team Profile Sections', label);
}

async function assertReportCard(page, team) {
  const published = await page.evaluate(async () => (await fetch('./v5-program-report-cards.json')).json());
  const program = published.programs.find(p => p.team === team);
  if (!program) throw new Error('Missing eligible report card: ' + team);
  const card = page.getByRole('region', { name: `CFA Program Report Card for ${team}`, exact: true }).first();
  await card.getByRole('heading', { name: `${team} · CFA Program Report Card` }).waitFor();
  // Default view includes the current season (provisional until final polls); completed seasons stay selectable.
  const select = card.getByLabel('Report Card seasons');
  const views = published.current_season && program.current ? [['current', { ...program, ...program.current }], ['completed', program]] : [['completed', program]];
  for (const [mode, record] of views) {
  if (mode === 'completed' && published.current_season) { if (!await select.count()) break; await select.selectOption('completed'); }
  for (const key of ['hype', 'trajectory', 'strength']) {
    const c = record.categories[key];
    const label = key === 'hype' ? 'Hype Index' : key === 'trajectory' ? 'Program Trajectory' : 'Program Strength';
    const tile = card.locator('.team-profile-tile').filter({ has: page.getByText(label, { exact: true }) });
    await tile.getByText(c.score === null ? 'N/A' : `${c.grade} (${c.score.toFixed(1)})`, { exact: true }).waitFor();
  }
  if (record.overall_score !== null) await card.getByText(`${record.overall_grade} (${record.overall_score.toFixed(1)}/100)`, { exact: true }).waitFor();
  }
  if (published.current_season && await select.count()) await select.selectOption('current');
}

try {
  await waitForPreview();
  browser = await chromium.launch({ headless: true,
    ...(networkGate ? { proxy: { server: `http://127.0.0.1:${networkGate.address().port}` } } : {}) });
  startAsDeclinedVisitor(browser);
  await mkdir('web/mobile-evidence', { recursive: true });
  for (const width of [375, 390, 430, 768, 1536]) {
    const page = await browser.newPage({ viewport: { width, height: width === 1536 ? 900 : 844 }, deviceScaleFactor: 1 });
    page.setDefaultTimeout(10000);
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    await page.goto(baseUrl, { waitUntil: 'networkidle' });
    await page.getByRole('heading', { name: /College Football Analytics/i }).waitFor();
    await page.getByRole('navigation', { name: 'Main navigation', exact: true }).waitFor();
    const mainLabels = await page.getByRole('navigation', { name: 'Main navigation', exact: true }).getByRole('button').allTextContents();
    if (JSON.stringify(mainLabels) !== JSON.stringify(PRIMARY)) throw new Error('Primary navigation must contain exactly five ordered destinations');
    if (await page.getByRole('navigation', { name: 'Main navigation' }).getByRole('button', { name: 'Home', exact: true }).getAttribute('aria-current') !== 'page') throw new Error('This Week is not the default homepage');
    await page.getByRole('heading', { name: 'Playoff Watch', exact: true }).waitFor();
    // Tabs must be operable by keyboard as well as touch.
    await navigate(page, 'rankings');
    const picker = page.getByRole('combobox', { name: 'Rankings sections', exact: true });
    if (await picker.isVisible()) {
      await picker.focus(); await picker.press('ArrowDown');
      await assertSection(page, 'Rankings sections', 'Poll Rankings');
      await picker.press('End'); await assertSection(page, 'Rankings sections', 'Team Stock Watch');
      await picker.press('Home'); await assertSection(page, 'Rankings sections', 'Model Rankings');
    } else {
      const modelTab = page.getByRole('tab', { name: 'Model Rankings', exact: true });
      await modelTab.press('ArrowRight'); await assertSection(page, 'Rankings sections', 'Poll Rankings');
      await page.getByRole('tab', { name: 'Poll Rankings', exact: true }).press('End');
      await assertSection(page, 'Rankings sections', 'Team Stock Watch');
      await page.getByRole('tab', { name: 'Team Stock Watch', exact: true }).press('Home');
      await assertSection(page, 'Rankings sections', 'Model Rankings');
    }
    if (width < 768) {
      await navigate(page, 'validation');
      await page.getByRole('navigation', { name: 'Main navigation' }).getByRole('button', { name: 'Teams', exact: true }).click();
      await assertSection(page, 'Teams sections', 'Team Profiles');
      await navigate(page, 'rankings');
    }
    await page.getByLabel('Search teams').fill('Georgia');
    // The V9 intelligence table is independent of the legacy ranking search.
    const rankingNames = await page.locator('.rankings-table table tbody tr td:first-child').allTextContents();
    if (!rankingNames.length || rankingNames.some(name => !name.includes('Georgia'))) throw new Error('Model ranking search failed');
    await navigate(page, 'home');
    // V5 public onboarding and privacy disclosure must be available at every viewport.
    await page.locator('summary[aria-label="App menu"]').click();
    const about = page.getByLabel('About, privacy and getting started');
    await about.locator('summary').click();
    await about.getByText('Favorites are stored only in this browser', { exact: false }).waitFor();
    await about.getByText('No account or cross-device synchronization', { exact: false }).waitFor();
    const feedback = about.getByRole('link', { name: 'the project issue form' });
    if (!(await feedback.getAttribute('href'))?.endsWith('/issues/new')) throw new Error('Public feedback destination missing');
    await about.locator('summary').click();

    if (await page.getByText('Waiting for Live Data').count()) throw new Error('Dashboard failed to load season report');
    await page.locator('summary[aria-label="App menu"]').click();
    // Guard the approved five concise editorial sections.
    for (const title of ['My Teams', 'Featured Matchups', 'Rankings Snapshot', 'Playoff Watch', 'Program Spotlight']) {
      await page.getByRole('heading', { name: title, exact: true }).waitFor();
    }
    if (await page.getByRole('heading', { name: 'Competitive Games', exact: true }).count()) throw new Error('Redundant Competitive Games section returned');
    if (await page.getByText('Prediction model:', { exact: false }).count()) throw new Error('Redundant model notice returned');
    if (await page.getByRole('tablist').count()) throw new Error('Homepage has redundant secondary tabs');
    await page.screenshot({ path: `web/mobile-evidence/home-${width}.png`, fullPage: true });
    // Exercise favorites persistence without changing the user's actual browser storage.
    await page.evaluate(() => localStorage.removeItem('cfba-favorites-v1'));
    await page.reload({ waitUntil: 'networkidle' });
    await page.locator('.editorial-favorite-editor > summary').click();
    await page.getByText('+ Add Team', { exact: true }).first().click();
    const firstTeam = await page.evaluate(async () => {
      const response = await fetch('./season-report.json');
      if (!response.ok || !response.headers.get('content-type')?.includes('json')) throw new Error('Season report JSON not served at ' + response.url);
      return (await response.json()).rankings[0].team;
    });
    await page.getByLabel('Add Favorite Team').fill(firstTeam);
    await page.getByRole('button', { name: 'Save Team' }).click();
    await page.getByRole('button', { name: `Remove ${firstTeam} from favorites` }).waitFor();
    await page.reload({ waitUntil: 'networkidle' });
    // A separate browser profile must not inherit another user's local favorites.
    const isolatedContext = await browser.newContext({ viewport: { width, height: 844 } });
    try {
      const isolatedPage = await isolatedContext.newPage();
      await isolatedPage.goto(baseUrl, { waitUntil: 'networkidle' });
      await isolatedPage.getByRole('heading', { name: 'My Teams' }).waitFor();
      if (await isolatedPage.getByRole('button', { name: `Remove ${firstTeam} from favorites` }).count()) {
        throw new Error('Favorite leaked into a separate browser profile');
      }
      const isolatedFavorites = await isolatedPage.evaluate(() => JSON.parse(localStorage.getItem('cfba-favorites-v1') || '[]'));
      if (isolatedFavorites.some(Boolean)) throw new Error('New browser profile inherited favorites');
    } finally {
      await isolatedContext.close();
    }
    await page.getByRole('button', { name: `Open ${firstTeam} Team Profile`, exact: true }).click();
    await profileTab(page, 'Schedule & Predictions');
    await page.getByRole('heading', { name: 'Full Season Schedule and Model Outlook', exact: true }).waitFor();
    if (await page.getByLabel('Choose School').inputValue() !== firstTeam) throw new Error('Favorite schedule shortcut lost its school');
    await assertSection(page, 'Team Profile Sections', 'Schedule & Predictions');
    await profileTab(page, 'Historical Intelligence');
    await page.getByRole('region', { name: 'Historical FBS results', exact: true }).waitFor();
    await navigate(page, 'home');
    // A saved school must open its complete Team Profile, not just its schedule.
    await page.getByRole('button', { name: `Open ${firstTeam} Team Profile`, exact: true }).click();
    await page.getByRole('heading', { name: 'Team Profile', exact: true }).waitFor();
    if (await page.getByLabel('Choose School').inputValue() !== firstTeam) throw new Error('Favorite-to-profile navigation lost the selected team');
    await navigate(page, 'home');
    await page.locator('.editorial-favorite-editor > summary').click();
    await page.getByRole('button', { name: `Remove ${firstTeam} from favorites` }).waitFor();
    await page.getByRole('button', { name: `Remove ${firstTeam} from favorites` }).click();
    await page.reload({ waitUntil: 'networkidle' });
    if (await page.getByRole('button', { name: `Remove ${firstTeam} from favorites` }).count()) throw new Error('Favorite removal did not persist');

    const report = await page.evaluate(async () => { const response = await fetch('./season-report.json'); return response.ok && response.headers.get('content-type')?.includes('json') ? response.json() : null; });
    if (!report?.rankings?.length || !report?.predictions?.length) throw new Error('Published report missing usable rankings or predictions');
    // Opening Team Profile directly from navigation must select a real school.
    await navigate(page, 'profile');
    if (await page.getByLabel('Choose School').inputValue() !== report.rankings[0].team) {
      throw new Error('Direct Team Profile navigation did not select the first available school');
    }
    await navigate(page, 'home');
    for (const section of ['rankings', 'ap', 'predictions', 'market', 'conferences', 'cfp', 'compare', 'programs', 'hype', 'trajectory', 'stock', 'contenders', 'profile', 'history', 'methods', 'sources', 'validation']) {
      await navigate(page, section);
      if (section === 'ap') {
        // Consolidated AP + Coaches poll view: sortable, accessible headings, NR for unranked, mobile fit.
        await page.getByRole('heading', { name: 'Poll Rankings', exact: true }).waitFor();
        const unavailable = await page.getByText('Verified AP and Coaches Poll data is unavailable.', { exact: false }).count();
        if (!unavailable) {
          const pollTable = page.locator('.poll-rankings-table table');
          const headers = await pollTable.locator('thead th').allTextContents();
          if (headers.map(h => h.replace(/[▲\s]/g, '')).join('|') !== 'Team|AP|Coaches') throw new Error(`Unexpected poll columns: ${headers}`);
          for (const [label, column] of [['Coaches', 2], ['AP', 1]]) {
            const button = page.getByRole('button', { name: `Sort by ${label} Poll ranking`, exact: true });
            await button.focus(); await page.keyboard.press('Enter');
            if (await button.locator('xpath=..').getAttribute('aria-sort') !== 'ascending') throw new Error(`Poll sort did not select ${label}`);
            const values = await pollTable.locator('tbody tr').evaluateAll((rows, index) => rows.map(row => row.children[index]?.textContent?.trim() || ''), column);
            const ranks = values.map(v => v === 'NR' ? Infinity : Number(v.replace('T-', '')));
            if (ranks.some(Number.isNaN) || ranks.some((rank, i) => i > 0 && rank < ranks[i - 1])) throw new Error(`${label} poll is not sorted (NR last)`);
            // NR and tie rendering are verified deterministically in web/tests/poll-rankings.mjs (real weeks may have neither).
          }
          const fitsPoll = await page.locator('.poll-rankings-table').evaluate(el => el.scrollWidth <= el.clientWidth + 1 && el.getBoundingClientRect().right <= document.documentElement.clientWidth + 1);
          if (!fitsPoll) throw new Error('Poll rankings table requires horizontal scrolling');
          const allRows = await pollTable.locator('tbody tr').count();
          await page.getByLabel('Filter polls by conference').selectOption('SEC');
          const secRows = await pollTable.locator('tbody th').allTextContents();
          if (!secRows.length || secRows.length >= allRows) throw new Error('Poll conference filter did not narrow the table');
          await page.getByLabel('Search poll teams').fill(secRows[0]);
          if ((await pollTable.locator('tbody th').allTextContents()).some(t => !t.toLowerCase().includes(secRows[0].toLowerCase()))) throw new Error('Poll team search failed');
          await page.getByLabel('Search poll teams').fill('');
          await page.getByLabel('Filter polls by conference').selectOption('all');
        }
      }
      if (section === 'predictions') {
        await page.getByRole('heading', { name: 'Game Predictions' }).waitFor();
        // Use a school that still has a scheduled game: suggestions list only schools with pending predictions, and
        // late in the season a fixed school (e.g. Georgia after its finale, Nov 28) has none until a title game is set.
        const school = pendingSchools(report)[0];
        // The school search filters regular-season forecasts only. Postseason cards (bowls and CFP, listed from Dec 6) share
        // the card styling but are a separate, unfiltered section (covered by postseason.mjs), so they are excluded here.
        const regularCards = page.locator('.prediction-card:not(section.postseason .prediction-card)');
        // After the last regular-season game no school has a pending forecast: the page must then show no regular-season
        // cards, and the school-search and card-to-Compare journeys have nothing to act on until next season.
        if (!school) {
          if (await regularCards.count()) throw new Error('Regular-season prediction cards shown with no pending games');
          if (errors.length) throw new Error(`Browser error in ${section}: ${errors.join('; ')}`);
          continue;
        }
        await page.getByLabel('Search teams').fill(school.slice(0, 5));
        await page.getByRole('listbox', { name: 'Suggested schools' }).getByRole('option', { name: school, exact: true }).click();
        if (!(await regularCards.count()) || (await regularCards.locator('.prediction-matchup').allTextContents()).some(name => !name.includes(school))) throw new Error('Prediction autocomplete failed');
        await page.getByLabel('Search teams').fill('');
        // Compare is offered only when both schools are rated FBS programs; use the first such card.
        const fbsNames = new Set(report.rankings.map(t => t.team));
        const cardTexts = await regularCards.locator('.prediction-matchup').allInnerTexts();
        const comparable = cardTexts.map(t => t.split('@').every(part => fbsNames.has(part.trim())));
        for (const [i, ok] of comparable.entries()) {
          const offered = await regularCards.nth(i).getByRole('button', { name: 'Compare Teams' }).count();
          if (offered !== (ok ? 1 : 0)) throw new Error(`Compare action must appear only for FBS-vs-FBS cards (card ${i})`);
        }
        if (!comparable.includes(true)) throw new Error('No FBS-vs-FBS prediction card available to verify Compare');
        const firstCard = regularCards.nth(comparable.indexOf(true));
        const matchup = (await firstCard.locator('.prediction-matchup').innerText()).split('@').map(part => part.trim());
        if (matchup.length !== 2 || !matchup.every(Boolean)) throw new Error('Prediction card lacks a valid matchup');
        await firstCard.getByRole('button', { name: 'Compare Teams' }).click();
        await page.getByRole('heading', { name: 'Compare Teams', exact: true }).waitFor();
        if (await page.getByLabel('First School').inputValue() !== matchup[1] || await page.getByLabel('Second School').inputValue() !== matchup[0]) {
          throw new Error('Prediction-to-Compare did not preserve the visible card matchup');
        }
        await page.getByRole('region', { name: 'Side-by-Side Team Comparison' }).waitFor();
        await navigate(page, 'predictions');
      }
      if (section === 'hype') await page.getByRole('heading', { name: 'Historical Hype Index', exact: true }).waitFor();
      if (section === 'hype') {
        await page.getByText('Current-Season Poll Disagreement', { exact: true }).click();
        await page.getByRole('region', { name: 'Current-season poll perception', exact: true }).waitFor();
        await page.getByLabel('Choose AP or Coaches Poll').selectOption('Coaches');
        await page.getByLabel('Sort current poll perception').selectOption('disagreement');
        await page.getByLabel('Filter current poll perception by conference').selectOption('all');
        await page.getByText('Current-Season Poll Disagreement', { exact: true }).click();
      }
      if (section === 'hype' || section === 'trajectory') {
        await page.getByRole('region', { name: 'Verified national historical intelligence' }).waitFor();
        await chooseSchool(page, 'Choose Historical Program', firstTeam);
        await assertReportCard(page, firstTeam);
        await page.getByLabel('Search historical programs').fill(firstTeam);
        const historical = page.getByRole('region', { name: 'Verified national historical intelligence' });
        const expectedNames = await page.evaluate(async ({ query, category }) => {
          const published = await (await fetch('./v5-program-report-cards.json')).json();
          const view = p => (published.current_season && p.current) || p;   // default view includes the current season
          return published.programs.filter(p => p.team.toLowerCase().includes(query.toLowerCase()))
            .sort((a, b) => (view(b).categories[category].score ?? -1) - (view(a).categories[category].score ?? -1) || a.team.localeCompare(b.team)).slice(0, 25).map(p => p.team);
        }, { query: firstTeam, category: section === 'hype' ? 'hype' : 'trajectory' });
        await page.waitForFunction(count => document.querySelector('[aria-label="Verified national historical intelligence"] > .table-wrap tbody')?.children.length === count, expectedNames.length);
        const actualNames = await historical.locator('tbody tr td:first-child button').allTextContents();
        if (JSON.stringify(actualNames) !== JSON.stringify(expectedNames)) throw new Error('Verified historical search differs from source-backed results');
      }
      if (section === 'trajectory') await page.getByRole('heading', { name: 'Program Trajectory & Momentum', exact: true }).waitFor();
      if (['programs', 'stock', 'contenders'].includes(section)) {
        await page.getByRole('heading', { name: section === 'stock' ? 'Team Stock Watch' : section === 'contenders' ? 'Contenders & Pretenders' : 'Program Intelligence', exact: true }).waitFor();
        // Contenders loads the National Intelligence panel (withheld when its evidence is unavailable) above the filters;
        // let it settle so its arrival cannot disturb the scroll measurements below.
        if (section === 'contenders') await page.waitForLoadState('networkidle');
        await page.locator('.program-intelligence-table th').filter({ hasText: 'Last 5' }).waitFor({ state: 'attached' });
        await page.locator('.program-intelligence-table th').filter({ hasText: 'Vs Forecast' }).waitFor({ state: 'attached' });
        await page.locator('.program-intelligence-table th').filter({ hasText: 'Top 25 wins' }).waitFor({ state: 'attached' });
        await page.locator('.program-intelligence-table th').filter({ hasText: 'Rating' }).waitFor({ state: 'attached' });
        await page.locator('.program-intelligence-table th').filter({ hasText: 'Conf. Record' }).waitFor({ state: 'attached' });
        await page.locator('.program-intelligence-table th').filter({ hasText: 'Season trend' }).waitFor({ state: 'attached' });
        await page.locator('.program-intelligence-table th').filter({ hasText: 'Coaches Poll' }).waitFor({ state: 'attached' });
        if (await page.locator('.program-intelligence-table tbody tr:first-child td').count() !== await page.locator('.program-intelligence-table thead th').count()) {
          throw new Error('Program Intelligence comparison columns are out of sync with mobile cards');
        }
        if (await page.getByText('Verified Historical Program Development').count()) {
          await page.getByText('Verified Historical Program Development').click();
          await page.getByLabel('Choose Historical Program').waitFor();
        }
        const rows = page.locator('.program-intelligence-table tbody tr');
        if (await rows.count() === 0) throw new Error('Program Intelligence has no current-season comparisons');
        if (await rows.count() > 10) throw new Error('Initial Program Intelligence view exceeds ten teams');
        const firstRow = await rows.first().innerText();
        if (/Too Early to Tell|Insufficient verified snapshots/.test(firstRow)) throw new Error('Legacy placeholders returned');
        if (width <= 390) {
          const fits = await page.locator('.program-intelligence-table').evaluate(el => {
            const rect = el.getBoundingClientRect();
            return rect.left >= -1 && rect.right <= document.documentElement.clientWidth + 1;
          });
          if (!fits) throw new Error('Program Intelligence table exceeds mobile viewport');
        }
        await page.getByLabel('Sort program intelligence').selectOption('recent');
        await page.getByLabel('Sort program intelligence').selectOption('rank');
        await page.getByLabel('Filter programs by conference').selectOption('all');
        // In Contenders the National Intelligence panel can place the search box below a phone's fold; bring it into view
        // first so the measurement covers what selection does, not Playwright's own scroll to reach the input.
        await page.getByLabel('Find a program').scrollIntoViewIfNeeded();
        const scrollBefore = await page.evaluate(() => window.scrollY);
        await page.getByLabel('Find a program').fill(firstTeam);
        await assertReportCard(page, firstTeam);
        // Selected team appears directly below the controls and above the full rankings list, without a scroll jump.
        const order = await page.evaluate(() => {
          const top = (selector) => document.querySelector(selector)?.getBoundingClientRect().top ?? NaN;
          return { filters: top('.program-filters'), selected: top('.selected-program'), table: top('.program-intelligence-table') };
        });
        if (!(order.filters < order.selected && order.selected < order.table)) throw new Error(`Selected program is not between controls and list: ${JSON.stringify(order)}`);
        if (Math.abs((await page.evaluate(() => window.scrollY)) - scrollBefore) > 1) throw new Error('Selecting a program scrolled the page');
        const overlaps = await page.locator('.program-filters label').evaluateAll(labels => labels.some((a, i) => labels.some((b, j) => {
          if (i >= j) return false; const x = a.getBoundingClientRect(), y = b.getBoundingClientRect();
          return x.left < y.right && y.left < x.right && x.top < y.bottom && y.top < x.bottom; })));
        if (overlaps) throw new Error('Program filter controls overlap');
        if (await page.locator('.program-intelligence-table tbody tr').count() < 2) throw new Error('Full rankings list must remain below the selected team');
        const row = page.locator('.program-intelligence-table').getByRole('row').filter({ hasText: firstTeam }).first();   // not National Intelligence rows
        const overviewTrend = (await row.locator('td').nth(7).textContent() || '').trim();
        await row.getByRole('button', { name: `Compare ${firstTeam} with another school` }).click();
        await page.getByRole('heading', { name: 'Compare Teams', exact: true }).waitFor();
        if (await page.getByLabel('First School').inputValue() !== firstTeam) throw new Error('Program-to-comparison navigation lost the selected team');
        await navigate(page, 'programs');
        await page.getByLabel('Find a program').fill(firstTeam);
        await page.getByRole('row').filter({ hasText: firstTeam }).first().getByRole('button', { name: 'View Team' }).click();
        await page.getByRole('heading', { name: 'Team Profile', exact: true }).waitFor();
        await page.getByText('Form, Conference and Postseason Details', { exact: true }).click();
        // Owner-approved (PR #38): the Team Profile shows ONE trend label, the opponent-adjusted strength indicator.
        // The win-based season trend remains on Program Intelligence (checked above via overviewTrend).
        if (!overviewTrend) throw new Error(`Program Intelligence season trend missing for ${firstTeam}`);
        { const s = page.locator('details.profile-more > summary', { hasText: 'Existing Strength Rankings & Blended Score' }).first(); if (!(await s.evaluate(e => e.parentElement.open))) await s.click(); }   // V9: collapsed by design
        await page.getByRole('region', { name: 'Strength Breakdown', exact: true }).locator('.strength-headline').waitFor();
        if (await page.locator('.team-profile-tile').filter({ hasText: 'Current-Season Form Trend' }).count() !== 0) {
          throw new Error('Team Profile must not show a second, win-based trend label');
        }
        if (await page.getByLabel('Choose School').inputValue() !== firstTeam) {
          throw new Error(`Program Intelligence did not preserve selected team for ${section}`);
        }
        await navigate(page, section);
      }
      if (section === 'profile') {
        await page.getByRole('heading', { name: 'Team Profile', exact: true }).waitFor();
        await chooseSchool(page, 'Choose School', firstTeam);
        if (width <= 390) {
          await page.evaluate(() => window.scrollTo(0, 0));
          const metric = page.locator('.team-profile-tile').filter({ has: page.getByText('Current Model Rank', { exact: true }) });
          const bounds = await metric.boundingBox();
          if (!bounds || bounds.y + bounds.height > 844) throw new Error('Profile metrics require an initial phone scroll');
        }
        await profileTab(page, 'Program Report Card');
        await assertReportCard(page, firstTeam);
        await profileTab(page, 'Historical Intelligence');
        const verifiedProfile = await page.evaluate(async team => (await (await fetch('./v5-program-report-cards.json')).json()).programs.find(p => p.team === team), firstTeam);
        if (verifiedProfile.trajectory) await page.getByText(`Long-term trajectory: ${verifiedProfile.trajectory.direction}`, { exact: false }).waitFor();
        if (await page.getByText('Not published with verified multi-season coverage', { exact: false }).count() || await page.getByText('Historical research has not passed the publication gate', { exact: false }).count()) throw new Error('Legacy missing-history message contradicts verified publication');
        await profileTab(page, 'Schedule & Predictions');
        await page.getByText('Full Season Schedule and Model Outlook').waitFor();
        const explanations = page.locator('details').filter({ has: page.locator('summary').getByText('Upcoming Prediction Explanations', { exact: true }) });
        if (!(await explanations.evaluate(element => element.open))) await explanations.locator('summary').click();
        try {
          await explanations.getByRole('columnheader').filter({ hasText: 'Team Win Probability' }).waitFor();
        } catch (error) {
          console.log('Schedule disclosure diagnostic:', await explanations.evaluate(element => ({ open: element.open, headers: [...element.querySelectorAll('th')].map(th => ({ text: th.textContent, display: getComputedStyle(th).display, visibility: getComputedStyle(th).visibility })) })));
          console.log('Exposed header roles:', await explanations.getByRole('columnheader').allTextContents());
          await page.screenshot({ path: `web/mobile-evidence/schedule-failure-${width}.png`, fullPage: true });
          throw error;
        }
        await page.getByRole('button', { name: 'Compare This School' }).click();
        await page.getByRole('heading', { name: 'Compare Teams', exact: true }).waitFor();
        if (await page.getByLabel('First School').inputValue() !== firstTeam) throw new Error('Profile-to-Compare lost selected school');
        await navigate(page, 'profile');
      }
      if (section === 'cfp') {
        // From Selection Sunday the committee's official field replaces the projection (cfp_selections.apply): the official
        // field and opening-round matchups are shown, and the projected field and Playoff Bubble are no longer displayed.
        if (report.official_cfp_selections) {
          await page.getByRole('heading', { name: 'Official 12-Team CFP Field' }).waitFor();
          await page.getByRole('heading', { name: 'Official Opening-Round Matchups' }).waitFor();
          for (const projected of ['Projected 12-Team CFP Field', 'Playoff Bubble'])
            if (await page.getByRole('heading', { name: projected }).count()) throw new Error(`${projected} shown beside the official field`);
          const seeds = await page.getByRole('region', { name: 'Official 12-Team CFP Bracket' }).locator('.bracket-team').count();
          if (seeds !== 12) throw new Error(`Official bracket shows ${seeds} of 12 seeds`);
        } else {
          await page.getByRole('heading', { name: 'Projected 12-Team CFP Field' }).waitFor();
          await page.getByRole('heading', { name: 'Playoff Bubble' }).waitFor();
        }
        await page.getByRole('heading', { name: 'Our Top 25 vs. Official CFP Top 25' }).waitFor();
        const poll = await page.evaluate(async () => { try { const response = await fetch('./poll-snapshot.json'); return response.ok && response.headers.get('content-type')?.includes('json') ? response.json() : null; } catch { return null; } });
        if (!poll?.cfp_published_at || !poll?.cfp_top25?.length) {
          await page.getByText('A verified, publication-dated official CFP Top 25 is not available', { exact: false }).waitFor();
        } else if (poll.cfp_week != null) {
          await page.getByText(`CFP poll week ${poll.cfp_week}`, { exact: false }).waitFor();
        }
      }
      if (section === 'compare') {
        await page.getByRole('heading', { name: 'Compare Teams', exact: true }).waitFor();
        const secondTeam = report.rankings.find(team => team.team !== firstTeam)?.team;
        if (!secondTeam) throw new Error('Need two distinct teams for comparison');
        await chooseSchool(page, 'First School', firstTeam);
        await chooseSchool(page, 'Second School', secondTeam);
        await page.getByText('Program Histories and Report Cards', { exact: true }).click();
        await assertReportCard(page, firstTeam);
        await assertReportCard(page, secondTeam);
        const comparison = page.getByRole('region', { name: 'Side-by-Side Team Comparison' });
        await comparison.getByRole('heading', { name: 'Side-by-Side Team Comparison' }).waitFor();
        const historicalComparison = comparison.getByRole('region', { name: 'Historical FBS results' });
        await historicalComparison.getByRole('heading', { name: 'Historical FBS results comparison' }).waitFor();
        await historicalComparison.getByLabel('Historical results window').selectOption('3');
        const historicalResponse = await page.evaluate(async () => {
          const r = await fetch('./v5-historical-results.json');
          return r.ok ? r.json() : null;
        });
        if (!historicalResponse || historicalResponse.status !== 'independently_corroborated_results' || historicalResponse.source_review_attested !== true) {
          throw new Error('Historical comparison is missing its reviewed source provenance');
        }
        if (historicalResponse.programs.length < 120) throw new Error('Historical source is not national in coverage');
        const historicalAliases = { 'Miami (FL)': 'Miami', 'Appalachian State': 'App State', ULM: 'UL Monroe', 'Sam Houston State': 'Sam Houston' };
        const historicalName = name => historicalAliases[name] || name;
        for (const name of [firstTeam, secondTeam]) {
          const record = historicalResponse.programs.find(p => historicalName(p.team) === historicalName(name));
          if (!record) {
            await historicalComparison.getByText('No independently documented historical results for ' + name, { exact: false }).waitFor();
          } else if (!record.windows['3']) {
            await historicalComparison.getByText(name + ' has insufficient verified season coverage', { exact: false }).waitFor();
          }
        }
        const historicalRows = historicalComparison.locator('tbody tr');
        if (await historicalRows.count() !== [firstTeam, secondTeam].filter(name => historicalResponse.programs.some(p => historicalName(p.team) === historicalName(name))).length) throw new Error('Historical Compare rows do not match documented source coverage');
        for (const teamName of [firstTeam, secondTeam]) {
          if (historicalResponse.programs.some(p => p.team === historicalName(teamName)) && !await historicalRows.filter({ hasText: historicalName(teamName) }).count()) throw new Error('Historical Compare missing ' + teamName);
        }
        if (!await historicalComparison.getByText('unadjusted win percentages', { exact: false }).count()) {
          throw new Error('Historical comparison is missing its metric limitations');
        }
        await page.getByLabel('Game Location').selectOption('neutral');
        await page.locator('.matchup-result').waitFor();
        await page.getByRole('button', { name: 'Swap Schools', exact: true }).click();
        if (await page.getByLabel('First School').inputValue() !== secondTeam) throw new Error('What If swap failed');
        await page.getByRole('button', { name: 'Swap Schools', exact: true }).click();
        await comparison.getByRole('columnheader', { name: firstTeam }).waitFor();
        await comparison.getByRole('columnheader', { name: secondTeam }).waitFor();
        await comparison.getByRole('button', { name: `View ${firstTeam} profile` }).click();
        await page.getByRole('heading', { name: 'Team Profile', exact: true }).waitFor();
        if (await page.getByLabel('Choose School').inputValue() !== firstTeam) throw new Error('Compare-to-profile navigation lost team selection');
        await navigate(page, 'compare');
      }
      // V9: Market Intelligence is a Research section; Research must be the current bottom-navigation item.
      if (section === 'market' ? await page.getByRole('navigation', { name: 'Main navigation', exact: true }).getByRole('button', { name: 'Research', exact: true }).getAttribute('aria-current') !== 'page'
          : await page.locator(`#dashboard-panel-${section}`).getAttribute('aria-selected') !== 'true') {
        throw new Error(`Navigation failed for ${section} at ${width}px`);
      }
      if (section === 'history') {
        await page.getByText('Multi-Season Historical Research', { exact: true }).click();
        await page.getByRole('region', { name: 'V2 Multi-season Research', exact: true }).waitFor();
      }
      if (section === 'methods') await page.getByRole('heading', { name: 'Model and Historical Methods', exact: true }).waitFor();
      if (section === 'sources') await page.getByRole('heading', { name: 'Published Data and Provenance', exact: true }).waitFor();
      if (section === 'validation') await page.getByRole('region', { name: 'Retrospective Weekly Backtest', exact: true }).waitFor();
      // Only the CFP page may display the CFP projection's full statistical table.
      if (section !== 'cfp' && await page.getByRole('columnheader', { name: 'Avg Seed If Selected' }).count()) {
        throw new Error(`Unrelated CFP projection table leaked into ${section}`);
      }
      const horizontalOverflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 2);
      if (horizontalOverflow) throw new Error(`Page-wide horizontal overflow in ${section} at ${width}px`);
      if (['rankings', 'predictions', 'compare', 'cfp', 'profile', 'stock', 'contenders', 'programs', 'hype', 'trajectory'].includes(section)) {
        await page.screenshot({ path: `web/mobile-evidence/${section}-${width}.png`, fullPage: true });
      }
      if (errors.length) throw new Error(`Browser error in ${section}: ${errors.join('; ')}`);
    }
    // Sharing the richer schedule must preserve the Profile's original fail-closed
    // behavior for missing finals and forecasts whose opponent identity conflicts.
    if (width === 390) {
      const fixture = structuredClone(report);
      // Needs a school with both a completed game and an upcoming forecast; late in the season the top-ranked school
      // may have finished its schedule (Nov 28), so use the highest-ranked school that still has a game.
      const hasBoth = team => fixture.schedule.some(g => g.completed && [g.home, g.away].includes(team)) &&
        fixture.schedule.some(g => !g.completed && [g.home, g.away].includes(team) && fixture.predictions.some(p => p.game_id === g.game_id));
      // After the last regular-season game no school has an upcoming forecast; the missing-final half still runs.
      const seasonOver = !fixture.schedule.some(g => !g.completed && fixture.predictions.some(p => p.game_id === g.game_id));
      const guardTeam = hasBoth(firstTeam) ? firstTeam : seasonOver ? firstTeam : fixture.rankings.map(t => t.team).find(hasBoth);
      const completed = fixture.schedule.find(game => game.completed && [game.home, game.away].includes(guardTeam));
      const pending = seasonOver ? null : fixture.schedule.find(game => !game.completed && [game.home, game.away].includes(guardTeam));
      if (!completed || (!pending && !seasonOver)) throw new Error('Need real completed/upcoming games for schedule guard regression');
      completed.home_score = null;
      if (pending) {
        const forecast = fixture.predictions.find(prediction => prediction.game_id === pending.game_id);
        if (!forecast) throw new Error('Need real upcoming forecast for schedule guard regression');
        forecast.home = 'Browser-only mismatched opponent fixture';
      }
      const guardPage = await browser.newPage({ viewport: { width, height: 844 } });
      await guardPage.route('**/season-report.json', route => route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(fixture) }));
      try {
        await guardPage.goto(baseUrl, { waitUntil: 'networkidle' });
        await navigate(guardPage, 'profile');
        await chooseSchool(guardPage, 'Choose School', guardTeam);
        await profileTab(guardPage, 'Schedule & Predictions');
        const scheduleRows = guardPage.locator('.matchup-panel tbody tr');
        const completedOpponent = completed.home === guardTeam ? completed.away : completed.home;
        await scheduleRows.filter({ has: guardPage.getByRole('cell', { name: completedOpponent, exact: true }) }).getByText('Final score unavailable', { exact: true }).waitFor();
        if (pending) {
          const pendingOpponent = pending.home === guardTeam ? pending.away : pending.home;
          await scheduleRows.filter({ has: guardPage.getByRole('cell', { name: pendingOpponent, exact: true }) }).getByText('Prediction unavailable', { exact: true }).waitFor();
        }
      } finally { await guardPage.close(); }
    }
    // A correctly dated official CFP snapshot must render, rather than being
    // discarded by the poll-date format gate. This fixture is browser-test-only.
    if (width === 390) {
      const pollPage = await browser.newPage({ viewport: { width, height: 844 } });
      const topTeam = report.rankings[0].team;
      await pollPage.route('**/poll-snapshot.json', route => route.fulfill({
        status: 200, contentType: 'application/json',
        body: JSON.stringify({ season: report.season, week: 10,
          source: 'Browser test fixture — not published research',
          ap_top25: [{ team: topTeam, rank: 1 }],
          coaches_top25: [{ team: topTeam, rank: 1 }],
          cfp_top25: [{ team: topTeam, rank: 1 }],
          cfp_published_at: `${report.season}-11-01` }),
      }));
      try {
        await pollPage.goto(baseUrl, { waitUntil: 'networkidle' });
        await navigate(pollPage, 'cfp');
        await pollPage.getByText('Official CFP snapshot:', { exact: false }).waitFor();
        const official = pollPage.locator('section.predictions-intro').filter({ hasText: 'Official CFP snapshot:' });
        await official.getByRole('row').filter({ hasText: topTeam }).locator('td').nth(2).getByText('#1').waitFor();
      } finally { await pollPage.close(); }
    }
    // V10-2.3: Application Health in Research → Data Sources, from monitor-status.json. Missed and unmeasured
    // publications and failing integrity checks must be visible; the objective stays unverified without evidence.
    if (width === 390) {
      const healthPage = await browser.newPage({ viewport: { width, height: 844 } });
      const counts = (w, l, u, m) => ({ within: w, late: l, unbounded: u, missed: m });
      await healthPage.route('**/monitor-status.json', route => route.fulfill({ status: 200, contentType: 'application/json',
        body: JSON.stringify({ generated_at: '2026-12-06T06:00:00+00:00', watcher: { state: 'active' }, alerts: [],
          health: { integrity: { ok: false, checks: [{ id: 'contracts', ok: true, detail: '' },
                                                     { id: 'records_vs_results', ok: false, detail: 'Browser fixture: one record differs' }] },
            latency: { window_days: 14, denominator: 5, counts: counts(2, 1, 1, 1), by_kind: { game: counts(2, 1, 1, 0), ranking: counts(0, 0, 0, 1) },
              within_share: 0.4, representative: false, objective_status: 'unverified: insufficient evidence', target_seconds: 300, outages: 1 } } }) }));
      try {
        await healthPage.goto(baseUrl, { waitUntil: 'networkidle' });
        await navigate(healthPage, 'sources');
        await healthPage.getByText('Application Health', { exact: true }).click();
        const health = healthPage.getByRole('region', { name: 'Application health' });
        await health.getByText('Data Integrity · 1 of 2 Checks Failing', { exact: true }).waitFor();
        await health.getByText('Browser fixture: one record differs', { exact: false }).waitFor();
        await health.getByText('Not Yet Verified (insufficient evidence)', { exact: false }).waitFor();
        const ranking = health.getByRole('row').filter({ hasText: 'Ranking Releases' });
        await ranking.locator('td').nth(5).getByText('1', { exact: true }).waitFor();            // the missed release is counted
        await health.getByText('Source outages recorded: 1', { exact: false }).waitFor();
      } finally { await healthPage.close(); }
    }
    await navigate(page, 'research');
    const archive = page.getByRole('region', { name: 'Independent pregame forecast verification' });
    await archive.getByRole('heading', { name: 'Verified Pregame Picks' }).waitFor();
    await archive.getByText('65 predictions', { exact: false }).waitFor();
    await page.screenshot({ path: `web/mobile-evidence/forecast-evidence-${width}.png`, fullPage: true });
    console.log(`Browser navigation smoke passed at ${width}px`);
    await page.close();
    const failedPage = await browser.newPage({ viewport: { width, height: 844 } });
    await failedPage.route('**/season-report.json', route => route.fulfill({ status: 503, body: 'Unavailable' }));
    await failedPage.goto(baseUrl);
    await failedPage.getByText('Waiting for Live Data').waitFor();
    // A transient refresh failure must recover without requiring an app reinstall.
    await failedPage.unroute('**/season-report.json');
    await failedPage.getByRole('button', { name: 'Retry Loading Data' }).click();
    await failedPage.getByRole('heading', { name: 'My Teams' }).waitFor();
    if (await failedPage.getByText('Waiting for Live Data').count()) throw new Error('Refresh retry did not clear the failure');
    await failedPage.close();
  }
  const android = await browser.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true,
    userAgent: 'Mozilla/5.0 (Linux; Android 15; Pixel 9) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Mobile Safari/537.36' });
  const app = await android.newPage();
  await app.goto(baseUrl, { waitUntil: 'networkidle' });
  await app.evaluate(() => navigator.serviceWorker.ready);
  await app.reload({ waitUntil: 'networkidle' });
  await app.waitForFunction(() => navigator.serviceWorker.controller !== null);
  const cdp = await android.newCDPSession(app);
  const installability = await cdp.send('Page.getInstallabilityErrors');
  if (installability.installabilityErrors.length) throw new Error('Android PWA installability: ' + JSON.stringify(installability.installabilityErrors));
  await app.getByRole('heading', { name: 'My Teams' }).waitFor();
  await app.screenshot({ path: 'web/mobile-evidence/android-pwa-online.png', fullPage: true });
  await app.evaluate(async () => {
    await navigator.serviceWorker.register('./sw.js?acceptance-update', { scope: './' });
  });
  await app.getByText('App Update Available', { exact: true }).waitFor();
  await app.getByRole('button', { name: 'Reload App', exact: true }).click();
  await app.getByRole('heading', { name: 'My Teams' }).waitFor();
  await app.waitForFunction(async () => {
    const registration = await navigator.serviceWorker.getRegistration();
    return registration?.active?.state === 'activated' && !registration.installing && !registration.waiting && registration.active.scriptURL.endsWith('/sw.js') && navigator.serviceWorker.controller?.scriptURL === registration.active.scriptURL;
  });
  await android.setOffline(true);
  // A real unavailable server also covers Chromium builds whose emulated
  // offline flag does not consistently reach service-worker fetches.
  if (networkGate) {
    denyNetwork = true;
    for (const connection of connections) connection.destroy();
  } else {
    const stopped = new Promise(resolve => server.once('exit', resolve));
    process.kill(-server.pid, 'SIGTERM');
    await stopped;
  }
  await app.reload({ waitUntil: 'load' });
  await app.getByRole('heading', { name: 'You are offline' }).waitFor();
  await app.screenshot({ path: 'web/mobile-evidence/android-pwa-offline.png', fullPage: true });
  const cached = await app.evaluate(async () => {
    const keys = await caches.keys();
    return (await Promise.all(keys.map(async key => (await (await caches.open(key)).keys()).map(r => r.url)))).flat();
  });
  if (cached.some(url => /\.json(?:$|\?)/.test(url))) throw new Error('PWA cached live JSON as current data');
  if (networkGate) denyNetwork = false;
  else server = startServer();
  await waitForPreview();
  await android.setOffline(false);
  await app.getByRole('link', { name: 'Try again' }).click();
  await app.getByRole('heading', { name: 'My Teams' }).waitFor();
  await android.close();
  console.log('Android Chrome emulation: installability, update, offline and recovery passed');
} finally {
  await browser?.close();
  if (networkGate) {
    for (const connection of connections) connection.destroy();
    await new Promise(resolve => networkGate.close(resolve));
  }
  // npm launches Vite as a child; terminate the entire process group so
  // inherited handles cannot keep the GitHub Actions job alive.
  if (server?.pid) {
    try { process.kill(-server.pid, 'SIGTERM'); } catch (error) {
      if (error.code !== 'ESRCH') throw error;
    }
  }
}
