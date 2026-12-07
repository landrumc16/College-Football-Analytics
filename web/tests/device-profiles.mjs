// Cross-browser device-profile acceptance (preserved from V9): the owner's device checklist automated on WebKit (Safari
// engine: iPhone SE, 13, 14 Pro Max, iPad Mini) and Chromium (Pixel 7, Galaxy S9+) profiles. EMULATION: real browser
// engines with device viewports, touch and mobile user agents; not physical hardware. Offline-app steps are recorded
// but not asserted on WebKit, whose headless Linux build crashes after a service worker registers (a test-engine
// limitation; see docs/V9-DEVICE-TESTING.md). Exits non-zero on any journey defect, overflow or page error.
// Usage: node web/tests/device-profiles.mjs <evidence-dir>   (after node scripts/v9_preview.mjs)
import { writeFile, readFile } from 'node:fs/promises';
import { spawn } from 'node:child_process';
import { setTimeout as delay } from 'node:timers/promises';
import { chromium, webkit, devices } from 'playwright';
import { startAsDeclinedVisitor } from './consent-prompt.mjs';
import { chooseSection, openDestination } from './section-navigation.mjs';
import { stageFor, serveStage } from './season-stage.mjs';

const out = process.argv[2];
const PORT = 4391, base = `http://127.0.0.1:${PORT}/`;
const DEST = ['Home', 'Rankings', 'Teams', 'Playoffs', 'Research'];
const PROFILES = process.env.DEVICE_PROFILES === 'chromium' ? [['Pixel 7', chromium]] : [['iPhone SE', webkit], ['iPhone 13', webkit], ['iPhone 14 Pro Max', webkit], ['iPad Mini', webkit], ['Pixel 7', chromium], ['Galaxy S9+', chromium]];
const server = spawn('npx', ['vite', 'preview', '--host', '127.0.0.1', '--port', String(PORT), '--strictPort'], { cwd: 'web', stdio: 'ignore', detached: true });
// Freeze the clock to the actual staged data; choose only games it still lists as unplayed.
const fixtureReport = JSON.parse(await readFile('web/dist/season-report.json', 'utf8'));
const fixtureIntelligence = JSON.parse(await readFile('web/dist/team-intelligence.json', 'utf8'));
const fixtureAccountability = JSON.parse(await readFile('web/dist/v9-accountability.json', 'utf8'));
const fixtureEvaluation = JSON.parse(await readFile('web/dist/v10-model-accountability.json', 'utf8'));
const fixtureOutlook = JSON.parse(await readFile('web/dist/v10-team-outlook.json', 'utf8'));
// Choose only games the staged data still lists as unplayed: Texas Tech's game while its playoff place is still open
// (once a team's place is settled, e.g. Nov 28 data with both championship teams at 100%, overriding its game cannot
// change the table), otherwise the most bubble-sensitive game.
function scenarioChoice(report, now = Date.parse(report.retrieved_at)) {
  const pendingIds = new Set(report.schedule.filter(g => !g.completed && (!g.start_date || Date.parse(g.start_date) > now)).map(g => g.game_id));
  const fieldChance = new Map((report.cfp?.teams || []).map(t => [t.team, t.cfp_field]));
  const pending = report.predictions.filter(p => pendingIds.has(p.game_id));
  const open = t => { const c = fieldChance.get(t) ?? 0; return c > 0 && c < 1; };
  const bubbleDistance = g => Math.min(...[g.home, g.away].map(t => Math.abs((fieldChance.get(t) ?? 0) - 0.5)));
  const techOpen = (fieldChance.get('Texas Tech') ?? 0) > 0.02 && (fieldChance.get('Texas Tech') ?? 0) < 0.98;
  const game = (techOpen && pending.find(g => [g.home, g.away].includes('Texas Tech'))) || [...pending].sort((a, b) => bubbleDistance(a) - bubbleDistance(b))[0];
  // A pick can move the playoff table only while some unplayed game involves a team whose field place is undecided.
  return { game, consequential: pending.some(g => open(g.home) || open(g.away)) };
}
const liveChoice = scenarioChoice(fixtureReport), scenarioGame = liveChoice.game;
// Once no pick can move the table (official field, or only games between teams already in or out), the override that
// must change it runs on the controlled pre-championship stage; the live stage must then apply a pick without change.
const scenarioStage = await stageFor(s => scenarioChoice(s.report, s.now).consequential,
  { report: 'web/dist/season-report.json', explanations: 'web/dist/prediction-explanations.json', scenario: 'web/dist/v6-scenario-input.json' });
const results = {}, defects = [];
const overflow = p => p.evaluate(() => document.documentElement.scrollWidth - innerWidth);
async function pick(page, label, team) {
  const field = page.getByLabel(new RegExp('^' + label + '$', 'i')).locator('visible=true').first();
  if (await field.evaluate(e => e.tagName) === 'SELECT') return field.selectOption(team);
  await field.fill(team); await page.waitForTimeout(250);
  const list = await field.getAttribute('aria-controls');
  const option = list ? page.locator(`#${list.replace(/:/g, '\\:')}`).getByRole('option', { name: team, exact: true }) : null;
  if (option && await option.count()) await option.tap();
}
async function openScenarios(page) {
  await openDestination(page, 'Playoffs'); await page.getByRole('button', { name: 'Explore Scenarios' }).tap();
  await page.waitForFunction(() => document.querySelector('[aria-label="Playoff what-if scenarios"] .table-wrap[aria-busy="false"]'), null, { timeout: 60000 });
}
// Force the non-predicted winner of `game`, record the table, then require Reset to restore the baseline exactly.
async function scenarioJourney(page, game, name) {
  await openScenarios(page);
  const sc = page.locator('[aria-label="Playoff what-if scenarios"]');
  const baseline = await sc.locator('tbody').innerText();
  await page.getByRole('combobox', { name: 'Scenario matchup', exact: true }).selectOption(String(game.game_id));
  const forcedWinner = game.predicted_winner === game.home ? game.away : game.home;
  await page.getByRole('combobox', { name: 'Scenario winner', exact: true }).selectOption(forcedWinner);
  await page.waitForFunction(() => { const s = document.querySelector('[aria-label="Playoff what-if scenarios"]'); return /1 pick applied/.test(s.innerText) && s.querySelector('.table-wrap[aria-busy="false"]') }, null, { timeout: 60000 });
  await page.waitForTimeout(500);
  const changed = await sc.locator('tbody').innerText();
  const debug = { gameId: game.game_id, forcedWinner, status: (await sc.getByRole('status').first().innerText().catch(() => '')).slice(0, 120), baselineHead: baseline.slice(0, 120), changedHead: changed.slice(0, 120), techBaseline: (baseline.split('\n').find(l => l.includes('Texas Tech')) || '').slice(0, 120), techChanged: (changed.split('\n').find(l => l.includes('Texas Tech')) || '').slice(0, 120) };
  await sc.scrollIntoViewIfNeeded(); await page.screenshot({ path: `${out}/${name.replace(/\W+/g, '-').toLowerCase()}-scenario.png` });
  await sc.getByRole('button', { name: 'Reset to Baseline', exact: true }).tap();
  await page.waitForFunction(b => document.querySelector('[aria-label="Playoff what-if scenarios"] tbody')?.innerText === b, baseline, { timeout: 60000 });
  return { baseline, changed, debug };
}
const openDetails = async (loc) => { if (!(await loc.evaluate(s => s.parentElement.open))) await loc.tap(); };
try {
  for (let i = 0; i < 60; i++) { try { if ((await fetch(base)).ok) break; } catch {} await delay(300); }
  for (const [name, engine] of PROFILES) {
    const browser = startAsDeclinedVisitor(await engine.launch());
    const ctx = await browser.newContext({ ...devices[name] });
    const page = await ctx.newPage(); await page.clock.setFixedTime(fixtureReport.retrieved_at); const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    const R = { engine: engine.name(), viewport: devices[name].viewport, destinations: {}, journeys: {} };
    await page.goto(base, { waitUntil: 'networkidle' });
    for (const d of DEST) {
      await page.getByRole('navigation', { name: 'Main navigation', exact: true }).getByRole('button', { name: d, exact: true }).tap();
      await page.waitForTimeout(700);
      R.destinations[d] = { overflow: await overflow(page) };
      if (R.destinations[d].overflow > 1) defects.push(`${name}: ${d} overflow ${R.destinations[d].overflow}px`);
      await page.evaluate(() => window.scrollTo(0, 0));
      await page.screenshot({ path: `${out}/${name.replace(/\W+/g, '-').toLowerCase()}-${d.toLowerCase()}.png` });
    }
    const J = R.journeys;
    // Favorites: save, browse another school, persists across reload.
    await openDestination(page, 'Home'); await page.waitForTimeout(300);
    await openDetails(page.locator('summary', { hasText: 'Edit Teams' }));
    await openDetails(page.locator('summary', { hasText: '+ Add Team' }));
    await pick(page, 'Add Favorite Team', 'Texas Tech');
    await page.getByRole('button', { name: 'Save Team', exact: true }).tap(); await page.waitForTimeout(500);
    await openDestination(page, 'Teams'); await chooseSection(page, 'Teams sections', 'Team Profiles');
    await pick(page, 'Choose School', 'Baylor'); await page.waitForTimeout(400);
    await openDestination(page, 'Home'); await page.waitForTimeout(400);
    await page.reload({ waitUntil: 'networkidle' });
    J.favoritePersistsAndIndependent = /Texas Tech/.test(await page.locator('section.editorial-my-teams').innerText());
    // Rankings evaluation filter.
    await openDestination(page, 'Rankings'); await chooseSection(page, 'Rankings sections', 'Model Rankings');
    await page.getByLabel(/^Evaluation/).locator('visible=true').first().selectOption({ label: 'Current Playing Level · Last Three' });
    await pick(page, 'Find School in Intelligence', 'Texas Tech');
    await openDetails(page.locator('main details > summary', { hasText: 'Current Playing Level · Last Three' }).first());
    J.rankingsFilter = (await page.locator('main').innerText()).includes(fixtureIntelligence.teams.find(t => t.team === 'Texas Tech').current_level.value.toFixed(1));
    // Teams: trajectory, matchup, projections.
    await openDestination(page, 'Teams'); await chooseSection(page, 'Teams sections', 'Team Profiles'); await pick(page, 'Choose School', 'Texas Tech');
    const traj = page.locator('details.profile-more', { hasText: 'Team Trajectory' }).first();
    await openDetails(traj.locator(':scope > summary'));
    { // One retained observation: no trend claimed. Several: retained-observation wording, one plotted point each.
      const n = await traj.locator('select option').count(), text = await traj.innerText();
      const points = await traj.locator('svg.intelligence-chart circle').count();
      J.trajectory = n === 1 ? /cannot establish a trend/i.test(text) : n > 1 && /retained model observations, not a reconstructed season/i.test(text) && points === n;
      R.trajectoryObservations = n; }
    { // V10-4.4: compact evidence answers inside the existing profile (collapsed; no added scrolling until opened).
      const outlook = fixtureOutlook.teams.find(t => t.team === 'Texas Tech');
      const panel = page.locator('details.team-outlook').first();
      J.teamOutlookCollapsed = !(await panel.evaluate(d => d.open));
      await openDetails(panel.locator(':scope > summary'));
      const text = await panel.innerText();
      J.teamOutlook = text.includes(outlook.answers.how_good) && text.includes(outlook.answers.record) && await overflow(page) <= 1; }
    await chooseSection(page, 'Teams sections', 'Compare & What If');
    await pick(page, 'First School', 'Texas Tech'); await pick(page, 'Second School', 'Baylor');
    await page.getByLabel(/^game location$/i).selectOption('neutral'); await page.waitForTimeout(300);
    J.matchup = (await page.locator('.matchup-result').innerText()).includes(Math.abs(fixtureReport.rankings.find(t => t.team === 'Texas Tech').rating - fixtureReport.rankings.find(t => t.team === 'Baylor').rating).toFixed(2));
    await chooseSection(page, 'Teams sections', 'Model Projections');
    await page.locator('label', { hasText: 'Momentum' }).first().tap(); await page.waitForTimeout(300);
    J.projections = /Momentum/.test(await page.locator('main').innerText()) && await overflow(page) <= 1;
    await chooseSection(page, 'Teams sections', 'Offense & Defense'); await page.waitForTimeout(500);
    J.offenseDefenseNoOverflow = await overflow(page) <= 1;
    // Research: calibration and Market.
    await openDestination(page, 'Research'); await chooseSection(page, 'Research sections', 'Prediction Accuracy'); await page.waitForTimeout(400);
    await openDetails(page.locator('details', { hasText: 'Three-Model Prediction Accountability' }).locator(':scope > summary', { hasText: 'Three-Model Prediction Accountability' }).first());
    const cal = page.locator('details.stat-explain', { hasText: 'Probability Calibration' }).first();
    await openDetails(cal.locator(':scope > summary'));
    await cal.getByLabel('Model').selectOption('official'); J.calibration = (await cal.innerText()).includes(`${fixtureAccountability.models.official.games} settled`);
    { // V10-3.x: continuous evaluation inside the existing accountability section.
      const ev = page.locator('details.model-evaluation').first();
      await openDetails(ev.locator(':scope > summary'));
      const text = await ev.innerText();
      J.modelEvaluation = text.includes(`${fixtureEvaluation.incumbent_baseline.games} of ${fixtureEvaluation.incumbent_baseline.eligible_completed_games}`)
        && text.includes(`${fixtureEvaluation.model_comparison.common_games} Games`) && await overflow(page) <= 1; }
    await chooseSection(page, 'Research sections', 'Market Intelligence'); await page.waitForTimeout(400);
    J.market = /Market/.test(await page.locator('main h2').first().innerText());
    // Playoffs what-if: override and exact reset.
    if (scenarioGame) {
      const live = await scenarioJourney(page, scenarioGame, name);
      R.scenarioDebug = live.debug;
      if (liveChoice.consequential) J.scenarioOverrideAndExactReset = live.changed !== live.baseline;
      else J.settledFieldPickLeavesTableExact = live.changed === live.baseline;
    } else {
      await openScenarios(page);
      const sc = page.locator('[aria-label="Playoff what-if scenarios"]'), baseline = await sc.locator('tbody').innerText();
      J.noRemainingScenarioChoices = await page.getByRole('combobox', { name: 'Scenario matchup', exact: true }).locator('option').count() === 1;
      await sc.getByRole('button', { name: 'Reset to Baseline', exact: true }).tap();
      J.emptySeasonExactReset = await sc.locator('tbody').innerText() === baseline;
      R.scenarioDebug = { reason: 'No unplayed games: override is unavailable; empty-state and exact reset verified' };
    }
    if (scenarioStage.controlled) {
      // Service workers are blocked here so the staged files are served: on WebKit, routing does not see requests a
      // worker handles. The offline app is checked on the main context above and below.
      const sctx = await browser.newContext({ ...devices[name], serviceWorkers: 'block' }); await serveStage(sctx, scenarioStage);
      const spage = await sctx.newPage(); spage.on('pageerror', e => errors.push(e.message));
      await spage.goto(base, { waitUntil: 'networkidle' });
      const staged = await scenarioJourney(spage, scenarioChoice(scenarioStage.report, scenarioStage.now).game, `${name} controlled`);
      R.controlledScenarioDebug = staged.debug;
      J.scenarioOverrideAndExactReset = staged.changed !== staged.baseline;
      await sctx.close();
    }
    // Touch targets on phones.
    R.smallTargets = await page.evaluate(() => [...document.querySelectorAll('button, select, summary, input')].filter(e => { const r = e.getBoundingClientRect(); return r.width && r.height && (r.width < 24 || r.height < 24) }).length);
    // Offline app: worker, offline page, recovery.
    try {
      R.serviceWorker = await page.evaluate(async () => !!(await Promise.race([navigator.serviceWorker.ready, new Promise(r => setTimeout(() => r(null), 8000))])));
      await page.goto(base, { waitUntil: 'load' }).catch(e => { R.reloadError = e.message.slice(0, 120) }); await page.waitForTimeout(1000);
      R.controlled = await page.evaluate(() => !!navigator.serviceWorker.controller).catch(e => { R.controlError = e.message.slice(0, 120); return null });
      await ctx.setOffline(true);
      await page.goto(base, { waitUntil: 'domcontentloaded' }).catch(e => { R.offlineNavError = e.message.slice(0, 120) }); await page.waitForTimeout(1500);
      R.offlineText = (await page.locator('body').innerText().catch(() => '')).replace(/\s+/g, ' ').slice(0, 160);
      R.offlinePage = /offline/i.test(R.offlineText);
      await page.screenshot({ path: `${out}/${name.replace(/\W+/g, '-').toLowerCase()}-offline.png` }).catch(() => {});
      await ctx.setOffline(false); await page.goto(base, { waitUntil: 'networkidle' });
      R.onlineRecovered = /College Football/.test(await page.locator('h1').first().innerText());
    } catch (e) { R.pwaError = e.message.slice(0, 160); }
    for (const [k, v] of Object.entries(J)) if (!v) defects.push(`${name}: journey ${k} failed`);
    R.errors = errors; if (errors.length) defects.push(`${name}: page errors ${errors.join(' | ').slice(0, 200)}`);
    results[name] = R;
    await browser.close();
  }
} finally {
  try { process.kill(-server.pid, 'SIGTERM'); } catch {}
  await writeFile(`${out}/device-profile-results.json`, JSON.stringify({ results, defects }, null, 1));
  if (defects.length) process.exitCode = 1;
  console.log(JSON.stringify({ defects, summary: Object.fromEntries(Object.entries(results).map(([k, v]) => [k, { engine: v.engine, journeys: v.journeys, sw: v.serviceWorker, controlled: v.controlled, controlledScenario: v.controlledScenarioDebug, offline: v.offlinePage, offlineText: v.offlineText, offlineNavError: v.offlineNavError, reloadError: v.reloadError, recovered: v.onlineRecovered, pwaError: v.pwaError, scenario: v.scenarioDebug }])) }, null, 1));
}
