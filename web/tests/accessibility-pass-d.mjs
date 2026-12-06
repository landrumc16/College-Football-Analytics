// V10 Pass D accessibility review: the Home briefing, the Structured Football Analyst (Home and Teams search) and the
// Championship & Playoff Paths panel. axe-core WCAG 2.1 A/AA rules scoped to these components (no violations allowed),
// whole-page axe counts recorded as evidence, keyboard operation, visible focus, 44px touch targets, 200% text size and
// phone/desktop widths. Writes web/accessibility-evidence/pass-d.json.
// Usage: node web/tests/accessibility-pass-d.mjs   (after a web build with V10 evidence and team-intelligence.json staged)
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { createRequire } from 'node:module';
import { setTimeout as delay } from 'node:timers/promises';
import { chromium } from 'playwright';
import { startAsDeclinedVisitor } from './consent-prompt.mjs';

const require = createRequire(new URL('../package.json', import.meta.url));
const axeSource = await readFile(require.resolve('axe-core/axe.min.js'), 'utf8');
// BASE=<live url> runs the same journeys against production (no local server; data read from the site).
const PORT = 4396, base = process.env.BASE || `http://127.0.0.1:${PORT}/`;
const published = async name => process.env.BASE ? (await fetch(new URL(name, base)).then(r => r.text())) : readFile(`web/dist/${name}`, 'utf8');
const server = process.env.BASE ? { pid: 0 } : spawn('npx', ['vite', 'preview', '--host', '127.0.0.1', '--port', String(PORT), '--strictPort'], { cwd: 'web', stdio: 'ignore', detached: true });
const paths = JSON.parse(await published('v10-playoff-paths.json'));
const first = (paths.teams.find(t => t.own_games.length) || paths.teams[0]).team;
const second = paths.teams.find(t => t.team !== first).team;
const TAGS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'];

async function axe(page, include) {
  await page.addScriptTag({ content: axeSource });
  return page.evaluate(async ([include, tags]) => {
    const r = await window.axe.run(include ? { include: include.map(s => [s]) } : document, { runOnly: { type: 'tag', values: tags } });
    return r.violations.map(v => ({ id: v.id, impact: v.impact, nodes: v.nodes.length, sample: v.nodes[0]?.target?.join(' ') }));
  }, [include, TAGS]);
}

/** Visible interactive controls inside the selectors that are smaller than 44px in either dimension. */
const smallTargets = (page, selectors) => page.evaluate(selectors => [...document.querySelectorAll(selectors.map(s => `${s} button, ${s} summary, ${s} select, ${s} input`).join(','))]
  .filter(e => e.offsetParent !== null).map(e => ({ e, r: e.getBoundingClientRect() }))
  .filter(({ r }) => r.height < 44 || r.width < 44).map(({ e, r }) => `${e.tagName.toLowerCase()} "${(e.textContent || e.getAttribute('aria-label') || '').trim().slice(0, 40)}" ${Math.round(r.width)}x${Math.round(r.height)}`), selectors);

const focusRing = page => page.evaluate(() => { const s = getComputedStyle(document.activeElement); return s.outlineStyle !== 'none' && parseFloat(s.outlineWidth) >= 2 || s.boxShadow !== 'none' });
const overflow = page => page.evaluate(() => document.documentElement.scrollWidth - innerWidth);

const evidence = { generated_at: new Date().toISOString(), target: base, standard: 'axe-core WCAG 2.1 A/AA', components: ['.home-briefing', '.football-analyst', '.playoff-paths', '.school-search', '.profile-analyst'], widths: [] };
let browser;
try {
  for (let i = 0; i < 60; i++) { try { if ((await fetch(base)).ok) break; } catch {} await delay(300); }
  browser = startAsDeclinedVisitor(await chromium.launch());
  for (const width of [375, 390, 768, 1536]) {
    const row = { width, scoped_violations: {}, page_violations: {}, small_targets: [], keyboard: {}, text_200: {} };
    const context = await browser.newContext({ viewport: { width, height: width === 1536 ? 900 : 844 } });
    await context.route('**/*', r => ['127.0.0.1', 'localhost', new URL(base).hostname].includes(new URL(r.request().url()).hostname) ? r.continue() : r.abort());
    await context.addInitScript(favorites => localStorage.setItem('cfba-favorites-v1', JSON.stringify(favorites)), [first, second]);
    const page = await context.newPage();
    await page.goto(base, { waitUntil: 'networkidle' });

    // Home: keyboard reaches the briefing summary, shows focus, opens it, and reaches the Analyst input.
    const summary = page.locator('.home-briefing details.team-briefing > summary');
    await summary.waitFor();
    await page.keyboard.press('Tab');
    for (let i = 0; i < 80 && !(await summary.evaluate(e => e === document.activeElement)); i++) await page.keyboard.press('Tab');
    row.keyboard.briefing_summary_reachable = await summary.evaluate(e => e === document.activeElement);
    row.keyboard.briefing_focus_visible = await focusRing(page);
    await page.keyboard.press('Enter');
    await page.locator('.football-analyst input').waitFor();
    let reached = false;
    for (let i = 0; i < 40 && !reached; i++) { await page.keyboard.press('Tab'); reached = await page.evaluate(() => document.activeElement?.matches('.football-analyst input')); }
    row.keyboard.analyst_input_reachable = reached;
    row.keyboard.analyst_focus_visible = await focusRing(page);
    await page.keyboard.type(`Will ${first} make the playoff?`); await page.keyboard.press('Enter');
    await page.locator('.analyst-answer').waitFor();
    row.keyboard.answer_announced = await page.locator('.analyst-answer').getAttribute('aria-live') === 'polite';
    row.scoped_violations.home = await axe(page, ['.home-briefing']);
    row.small_targets.push(...await smallTargets(page, ['.home-briefing']));
    row.page_violations.home = await axe(page, null);
    // 200% text: no horizontal page overflow and the answer stays readable.
    await page.evaluate(() => { document.documentElement.style.fontSize = '200%' });
    await delay(150);
    row.text_200.home_overflow_px = await overflow(page);
    await page.evaluate(() => { document.documentElement.style.fontSize = '' });

    // Playoff paths via the answer's link.
    await page.locator('.analyst-answer button').click();
    const panel = page.getByRole('region', { name: 'Championship and Playoff Paths' });
    await panel.waitFor();
    for (const view of ['path', 'bubble', 'bracket', 'accountability']) {
      await panel.getByLabel('Playoff path view').selectOption(view); await delay(100);
      row.scoped_violations[`paths_${view}`] = await axe(page, ['.playoff-paths']);
      row.small_targets.push(...await smallTargets(page, ['.playoff-paths']));
    }
    await page.evaluate(() => { document.documentElement.style.fontSize = '200%' }); await delay(150);
    row.text_200.paths_overflow_px = await overflow(page);
    await page.evaluate(() => { document.documentElement.style.fontSize = '' });

    // Teams search: a question is offered as a keyboard-selectable option and answered in place.
    await page.getByRole('button', { name: 'Teams', exact: true }).first().click();
    const search = page.getByRole('combobox', { name: 'Choose School' });
    await search.focus();
    await page.keyboard.type(`How does ${first} match up with ${second}?`);
    await page.locator('[role=option].school-search-ask').waitFor();
    row.keyboard.search_ask_option = true;
    await search.press('ArrowUp'); await search.press('Enter');
    await page.locator('.profile-analyst .analyst-answer').waitFor();
    row.scoped_violations.teams_analyst = await axe(page, ['.profile-analyst', '.school-search']);
    row.small_targets.push(...await smallTargets(page, ['.profile-analyst']));
    row.page_violations.teams = await axe(page, null);
    await context.close();

    for (const [where, list] of Object.entries(row.scoped_violations)) assert.deepEqual(list, [], `${width}px ${where}: axe violations ${JSON.stringify(list)}`);
    assert.deepEqual([...new Set(row.small_targets)], [], `${width}px touch targets under 44px`);
    for (const [k, v] of Object.entries(row.keyboard)) assert.equal(v, true, `${width}px keyboard: ${k}`);
    for (const [k, v] of Object.entries(row.text_200)) assert.ok(v <= 1, `${width}px 200% text: ${k} ${v}px`);
    row.small_targets = [...new Set(row.small_targets)];
    evidence.widths.push(row);
    console.log(`${width}px: Pass D components accessible (axe scoped 0; keyboard, focus, 44px targets, 200% text)`);
  }
  await mkdir('web/accessibility-evidence', { recursive: true });
  await writeFile(process.env.BASE ? 'web/accessibility-evidence/pass-d-live.json' : 'web/accessibility-evidence/pass-d.json', JSON.stringify(evidence, null, 2) + '\n');
  console.log('PASS D ACCESSIBILITY: PASSED');
} finally {
  await browser?.close();
  if (server.pid) try { process.kill(-server.pid); } catch {}
}
