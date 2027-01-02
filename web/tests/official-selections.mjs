// Selection Sunday display: once official CFP selections are applied to the report (cfp_selections.apply: the field
// replaces projected_bracket, which is kept as archived_projected_bracket), the CFP page and Home show the official
// field, seeds and first-round matchups, label them official, point to the permanently archived projection for accountability, and
// never present a projection as official (or the official field as projected). Home moves from projected seeds (before)
// to the official top seeds and the saved teams' official positions (after), within two phone screens. Uses the staged
// build (web/dist) and restores it afterwards.
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { readFile, writeFile } from 'node:fs/promises';
import { setTimeout as delay } from 'node:timers/promises';
import { chromium } from 'playwright';
import { startAsDeclinedVisitor } from './consent-prompt.mjs';
import { openDestination, chooseSection } from './section-navigation.mjs';
import { knowledgeGeneration, legacyOnly, serveKnowledge } from './knowledge-fixture.mjs';

const PORT = 4397, base = `http://127.0.0.1:${PORT}/`, file = 'web/dist/season-report.json';
const original = await readFile(file, 'utf8');
// Measure Home at a fixed moment: just before the first FBS postseason game the built data has not recorded. The built
// data's scores are days old, so once such a game kicks off the footer correctly reports a scores delay (dataFreshness
// tests cover that); measured then, this selections check would depend on the wall-clock time of the CI run.
const clockFor = async () => {
  const fbs = new Set(JSON.parse(original).rankings.map(t => t.team));
  const games = JSON.parse(await readFile('web/dist/postseason-2026.json', 'utf8')).games || [];
  const kick = g => Date.parse(g.start_date);
  const fbsGames = games.filter(g => (fbs.has(g.home) || fbs.has(g.away)) && Number.isFinite(kick(g)));
  const lastFinal = Math.max(0, ...fbsGames.filter(g => g.completed).map(kick));
  const nextUnrecorded = Math.min(...fbsGames.filter(g => !g.completed && kick(g) > lastFinal).map(kick));
  // Likewise before the staged ratings inputs pass the footer's staleness threshold (dataFreshness.ts STALE_HOURS = 26):
  // the fresh state. The delayed state is measured separately below (delayedNow), against the same limit.
  const inputs = Date.parse(JSON.parse(original).data_freshness?.ratings_inputs_verified_at || '');
  const fresh = Number.isFinite(inputs) ? inputs + 26 * 3_600_000 - 60_000 : Date.now();
  return Math.min(Date.now(), Number.isFinite(nextUnrecorded) ? nextUnrecorded - 60_000 : Date.now(), fresh);
};
const fixedNow = await clockFor();
// The delayed state, just as deterministic: five minutes after the staged ratings inputs pass the 26-hour threshold, so
// the footer legitimately reports the model-rankings delay (with any other delay that applies at that moment). Home
// must still fit two phone screens, with the delay named in the Data Status line (independent re-review, 2027-01-01).
const inputsAt = Date.parse(JSON.parse(original).data_freshness?.ratings_inputs_verified_at || '');
const delayedNow = Number.isFinite(inputsAt) ? inputsAt + 26 * 3_600_000 + 5 * 60_000 : null;
// Works before and after Selection Sunday: start from the pre-selection shape whichever the staged report holds.
const staged = JSON.parse(original);
const { official_cfp_selections: _o, archived_projected_bracket: archivedBracket, ...report } = staged;
report.projected_bracket ||= archivedBracket;
assert.ok(report.projected_bracket?.seeds?.length === 12, 'the staged report needs a projected (or archived projected) bracket');
const projected = [...report.projected_bracket.seeds].sort((a, b) => a.seed - b.seed);
// An official field that differs from the projection: the projected No. 12 is replaced by the best team outside it.
const outside = [...(report.cfp?.teams || [])].filter(t => !projected.some(s => s.team === t.team)).sort((a, b) => b.cfp_field - a.cfp_field)[0];
assert.ok(outside, 'need a team outside the projected field');
const seeds = projected.map(s => ({ seed: s.seed, team: s.seed === 12 ? outside.team : s.team, cfp_rank: s.seed, bye: s.seed <= 4, bid: s.bid === 'automatic' ? 'automatic' : 'at_large' }));
const team = n => seeds.find(s => s.seed === n).team;
const official = { season: report.season, status: 'official', announced: '2026-12-06', verification: 'two_publisher_verified', seeds,
  first_round: [[5, 12], [6, 11], [7, 10], [8, 9]].map(([h, a]) => ({ home_seed: h, away_seed: a, home: team(h), away: team(a) })) };
const applied = { ...report, official_cfp_selections: official, archived_projected_bracket: report.projected_bracket };
delete applied.projected_bracket;
const favorites = [team(1), projected[11].team, outside.team];
// Records Room: before selections no official field is filed; after, the same official field filed by the real importer
// from the repository's selections format (seeds and first-round pairings become the selection record and its slots).
const filed = JSON.parse(await readFile('data/cfp-selections-2026.json', 'utf8'));
const GEN = {
  before: knowledgeGeneration({ withdraw: ['selection'] }),
  after: knowledgeGeneration({ overlay: { 'data/cfp-selections-2026.json': { ...filed, ...official } } }) };
let phase = 'before';

const server = spawn('npx', ['vite', 'preview', '--host', '127.0.0.1', '--port', String(PORT), '--strictPort'], { cwd: 'web', stdio: 'ignore', detached: true });
let browser;
try {
  for (let i = 0; i < 60; i++) { try { if ((await fetch(base)).ok) break; } catch {} await delay(300); }
  browser = startAsDeclinedVisitor(await chromium.launch());
  for (const mode of ['existing files', 'Records Room']) for (const width of [375, 1536]) {
    const context = await browser.newContext({ viewport: { width, height: width === 1536 ? 900 : 844 } });
    await context.route('**/*', r => ['127.0.0.1', 'localhost'].includes(new URL(r.request().url()).hostname) ? r.continue() : r.abort());
    if (mode === 'Records Room') await serveKnowledge(context, () => GEN[phase]); else await legacyOnly(context);
    // Saved teams: a top seed (bye), the projected No. 12 that is not selected, and the team selected in its place.
    await context.addInitScript(f => localStorage.setItem('cfba-favorites-v1', JSON.stringify(f)), favorites);
    await context.clock.install({ time: fixedNow });
    const page = await context.newPage();
    const errors = []; page.on('pageerror', e => errors.push(e.message));
    const watch = page.locator('.editorial-playoffs');
    const homeHeight = () => page.evaluate(() => document.documentElement.scrollHeight);
    // Before selections: the projection, labelled as one, never as official.
    await writeFile(file, JSON.stringify(report, null, 2) + '\n'); phase = 'before';
    await page.goto(base, { waitUntil: 'networkidle' });
    await watch.waitFor();
    assert.match(await watch.innerText(), /PROJECTED LEADING SEEDS/);
    assert.equal(await watch.locator('strong').first().innerText(), projected.slice(0, 4).map(s => s.team).join(' · '));
    assert.doesNotMatch(await watch.innerText(), /OFFICIAL|Official:/);
    if (width < 768) assert.ok(await homeHeight() <= 1688, `pre-selection Home within two phone screens (${await homeHeight()}px)`);
    // After selections: the official top seeds and each saved team's official position; no bubble or projection.
    await writeFile(file, JSON.stringify(applied, null, 2) + '\n'); phase = 'after';
    await page.reload({ waitUntil: 'networkidle' });
    await watch.getByText('OFFICIAL CFP FIELD · TOP SEEDS').waitFor();
    assert.equal(await watch.locator('strong').first().innerText(), seeds.slice(0, 4).map(s => s.team).join(' · '));
    const homeText = await watch.innerText();
    assert.ok(homeText.includes(`${team(1)} No. 1 seed (bye)`), homeText);
    assert.ok(homeText.includes(`${projected[11].team} not selected`), homeText);
    assert.ok(homeText.includes(`${outside.team} No. 12 seed`), homeText);
    assert.doesNotMatch(homeText, /PROJECTED|outside the projected field|Projection unavailable/);
    await watch.getByRole('button', { name: /Official Bracket/ }).waitFor();
    if (width < 768) assert.ok(await homeHeight() <= 1688, `post-selection Home within two phone screens (${await homeHeight()}px)`);
    if (width < 768) {
      // The delayed state on the same page: the clock moves past the inputs' staleness threshold and Home reloads.
      assert.ok(delayedNow, 'the staged report needs ratings_inputs_verified_at for the delayed-state check');
      const fresh = await homeHeight();
      await page.clock.setFixedTime(delayedNow);
      await page.reload({ waitUntil: 'networkidle' });
      await watch.getByText('OFFICIAL CFP FIELD · TOP SEEDS').waitFor();
      const status = await page.locator('.data-status summary').innerText();
      assert.match(status, /Delayed/, `the delay is stated, not hidden: ${status}`);
      assert.match(status, /Rankings/, `the model-rankings delay is named: ${status}`);
      const delayed = await homeHeight();
      assert.ok(delayed <= 1688, `delayed-state Home within two phone screens (${delayed}px; ${status})`);
      assert.ok(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth) <= 1, 'no horizontal overflow when delayed');
      await page.locator('.data-status summary').click();
      assert.match(await page.locator('.data-status').innerText(), /Model rankings and projections:.*\(update delayed\)/s);
      console.log(`${width}px (${mode}): Home ${fresh}px fresh, ${delayed}px delayed ("${status}")`);
    }
    // Playoffs > CFP Projections: the official field, seeds and first round; the projection only as an archived record.
    await openDestination(page, 'Playoffs'); await chooseSection(page, 'Playoffs sections', 'CFP Projections');
    await page.getByRole('heading', { name: 'Official 12-Team CFP Field', exact: true }).waitFor();
    assert.equal(await page.getByRole('heading', { name: 'Projected 12-Team CFP Field', exact: true }).count(), 0);
    assert.equal(await page.getByRole('heading', { name: 'Playoff Bubble', exact: true }).count(), 0);
    const bracket = page.getByRole('region', { name: 'Official 12-Team CFP Bracket' });
    assert.deepEqual(await bracket.locator('.bracket-team strong').allInnerTexts(), seeds.map(s => s.team));
    assert.equal(await page.getByRole('region', { name: 'Projected 12-Team CFP Bracket' }).count(), 0);
    const first = page.locator('section', { has: page.getByRole('heading', { name: 'Official Opening-Round Matchups' }) });
    const rows = await first.locator('tbody tr').allInnerTexts();
    assert.equal(rows.length, 4);
    official.first_round.forEach((m, i) => { assert.ok(rows[i].includes(m.home) && rows[i].includes(m.away), rows[i]); });
    // The pre-selection projection is shown only from the permanent archive (Playoff Accountability), never from a
    // report field that a later rebuild could rewrite.
    assert.match(await first.innerText(), /archived permanently and scored against this field under Playoff Accountability/);
    assert.equal(await page.getByText('Our Final Projection (Before Selections)').count(), 0);
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth) <= 1, 'no horizontal overflow');
    assert.deepEqual(errors, []);
    await context.close();
    console.log(`${width}px (${mode}): official CFP field, seeds, first round and archived projection displayed`);
  }
  console.log('OFFICIAL SELECTIONS DISPLAY: PASSED');
} finally {
  await writeFile(file, original);
  await browser?.close();
  try { process.kill(-server.pid); } catch {}
}
