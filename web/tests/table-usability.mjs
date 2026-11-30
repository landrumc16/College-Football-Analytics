// Application-wide table usability standard (owner directive, Nov 30, 2026), checked in every section that shows a
// data table, at phone portrait, phone landscape, tablet and desktop widths:
// - a long table shows at most 12 rows and scrolls internally; a shorter table keeps its natural height;
// - column headings stay visible from the first team to the last; the team column stays pinned when scrolling
//   sideways; the top-left heading cell stays pinned both ways;
// - a subtle indicator shows that more rows are available.
// Writes page heights (for before/after comparison) to web/mobile-evidence/table-usability.json.
import { chooseSection, openDestination } from './section-navigation.mjs';
import { chromium } from 'playwright';
import { startAsDeclinedVisitor } from './consent-prompt.mjs';
import { spawn } from 'node:child_process';
import { mkdir, writeFile } from 'node:fs/promises';
import { setTimeout as delay } from 'node:timers/promises';

const baseUrl = process.env.DASHBOARD_URL ? new URL('./', process.env.DASHBOARD_URL).href : 'http://127.0.0.1:4179/';
const label = process.env.TABLE_USABILITY_LABEL || 'current';
const enforce = process.env.TABLE_USABILITY_ENFORCE !== 'false';
const server = process.env.DASHBOARD_URL ? null : spawn('npm', ['run', 'preview', '--', '--host', '127.0.0.1', '--port', '4179', '--strictPort'],
  { cwd: 'web', stdio: 'ignore', detached: true });
const SECTIONS = [
  ['Home', null], ['Rankings', 'Model Rankings'], ['Rankings', 'Poll Rankings'], ['Rankings', 'Team Stock Watch'],
  ['Teams', 'Program Directory'], ['Teams', 'Hype Index'], ['Teams', 'Program Trajectory'],
  ['Playoffs', 'CFP Projections'], ['Playoffs', 'Conference Races'], ['Playoffs', 'Contenders & Pretenders'],
  ['Research', 'Prediction Accuracy'], ['Research', 'Historical Research'], ['Research', 'Model Validation'], ['Research', 'Data Sources'],
];
const VIEWPORTS = { portrait: [390, 844], landscape: [844, 390], tablet: [768, 1024], desktop: [1536, 900] };
const MAX_ROWS = 12;

async function ready() {
  if (!server) return;
  for (let i = 0; i < 40; i++) { try { if ((await fetch(baseUrl)).ok) return } catch {} await delay(500) }
  throw new Error('preview server did not start');
}

// Every data table frame on the page, checked in place (no page-level scrolling of the frame itself).
async function checkTables(page) {
  return page.evaluate(async ({ MAX_ROWS }) => {
    const frames = [...document.querySelectorAll('.table-wrap')].filter(w => w.querySelector(':scope > table > tbody tr') && w.offsetParent);
    const out = [];
    for (const wrap of frames) {
      const table = wrap.querySelector(':scope > table'), head = table.querySelector('thead th');
      const rows = [...table.querySelectorAll(':scope > tbody > tr')].filter(r => r.offsetParent);
      if (!head || rows.length === 0) continue;
      const frame = () => wrap.getBoundingClientRect();
      const visible = () => rows.filter(r => { const b = r.getBoundingClientRect(), f = frame(); return b.top >= f.top - 1 && b.bottom <= f.bottom + 1 }).length;
      // Headings visible inside the frame; once the table has scrolled, held at its top edge (a caption may sit above
      // them at the first row).
      const headPinned = () => { const b = head.getBoundingClientRect(), f = frame();
        return b.top >= f.top - 1 && b.bottom <= f.bottom + 1 && (wrap.scrollTop === 0 || b.top <= f.top + wrap.clientTop + 2) };
      wrap.scrollTop = 0; wrap.scrollLeft = 0; await new Promise(r => requestAnimationFrame(r));
      const scrollable = wrap.scrollHeight > wrap.clientHeight + 2;
      const screenFrame = innerHeight - (innerHeight <= 500 && innerWidth > innerHeight ? 72 : innerWidth < 768 ? 104 : 48);
      const r = { heading: head.textContent.trim().slice(0, 30), rows: rows.length, frameHeight: Math.round(wrap.clientHeight), screenFrame,
        visibleRowsAtTop: visible(), scrollable, headerAtFirst: headPinned(),
        indicator: getComputedStyle(wrap).backgroundImage.includes('gradient') };
      wrap.scrollTop = wrap.scrollHeight; await new Promise(r => requestAnimationFrame(r));
      const last = rows[rows.length - 1].getBoundingClientRect();
      r.headerAtLast = headPinned();
      r.lastRowVisible = last.bottom <= frame().bottom + 1 && last.top >= head.getBoundingClientRect().bottom - 2;
      if (wrap.scrollWidth > wrap.clientWidth + 2) {
        wrap.scrollLeft = wrap.scrollWidth; await new Promise(r => requestAnimationFrame(r));
        const cell = rows[rows.length - 1].cells[0].getBoundingClientRect(), corner = head.getBoundingClientRect();
        r.teamColumnPinned = Math.abs(cell.left - frame().left - wrap.clientLeft) <= 2;
        r.cornerPinned = Math.abs(corner.left - frame().left - wrap.clientLeft) <= 2 && headPinned();
      }
      wrap.scrollTop = 0; wrap.scrollLeft = 0;
      out.push(r);
    }
    return out;
  }, { MAX_ROWS });
}

await ready();
const browser = startAsDeclinedVisitor(await chromium.launch());
const report = { label, generated_at: new Date().toISOString(), viewports: {} };
const failures = [];
try {
  for (const [name, [width, height]] of Object.entries(VIEWPORTS)) {
    const context = await browser.newContext({ viewport: { width, height } });
    const page = await context.newPage();
    await page.goto(baseUrl, { waitUntil: 'networkidle' });
    report.viewports[name] = {};
    for (const [destination, section] of SECTIONS) {
      await openDestination(page, destination);
      if (section) await chooseSection(page, `${destination} sections`, section);
      await page.waitForTimeout(400);
      const key = section ? `${destination} / ${section}` : destination;
      const pageHeight = await page.evaluate(() => document.documentElement.scrollHeight);
      const tables = await checkTables(page);
      report.viewports[name][key] = { pageHeight, tables };
      for (const t of tables) {
        const where = `${name} ${key} [${t.heading}]`;
        if (!t.headerAtFirst || !t.headerAtLast) failures.push(`${where}: column headings not visible from first to last row`);
        if (!t.lastRowVisible) failures.push(`${where}: last row not reachable below the headings`);
        if (t.teamColumnPinned === false || t.cornerPinned === false) failures.push(`${where}: team column or corner not pinned`);
        if (t.visibleRowsAtTop > MAX_ROWS) failures.push(`${where}: ${t.visibleRowsAtTop} rows visible (limit ${MAX_ROWS})`);
        // A short table keeps its natural height unless it is taller than the screen frame (a phone on its side).
        if (t.rows <= MAX_ROWS - 2 && t.scrollable && t.frameHeight < t.screenFrame - 4) failures.push(`${where}: a ${t.rows}-row table lost its natural height`);
        if (t.scrollable && !t.indicator) failures.push(`${where}: no indicator for more rows`);
      }
    }
    await context.close();
  }
} finally {
  await browser.close();
  if (server) process.kill(-server.pid);
}
await mkdir('web/mobile-evidence', { recursive: true });
await writeFile(`web/mobile-evidence/table-usability-${label}.json`, JSON.stringify(report, null, 1));
const heights = Object.fromEntries(Object.entries(report.viewports).map(([v, s]) => [v, Object.values(s).reduce((a, x) => a + x.pageHeight, 0)]));
console.log(`Table usability (${label}): total page height by viewport ${JSON.stringify(heights)}; ${failures.length} issue(s)`);
if (failures.length) {
  console.log(failures.slice(0, 40).join('\n'));
  if (enforce) process.exit(1);
}
