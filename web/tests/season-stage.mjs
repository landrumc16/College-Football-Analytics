// Season stages for browser tests. A test that needs games still to be played uses the live staged publication when it
// has them (regular season, championship week) and otherwise the committed controlled stage: the genuine Dec 4, 2026
// pre-championship publication (regular season final, ten conference championship games pending, no official CFP
// selections), with the files the browser reads derived by scripts/stage_season_fixture.py, served at that moment's
// clock. Every assertion runs in every stage; only the data source changes, and each test also checks what the live
// stage itself shows.
import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { pendingGames } from './schedule-data.mjs'

const CONTROLLED = 'tests/fixtures/pre-championship-2026'
const text = path => readFile(path, 'utf8').catch(() => null)
const parse = body => body === null ? null : JSON.parse(body)

// Stage of a publication, from its own data (never from the calendar).
export function seasonStage(report) {
  if (!report.schedule.some(g => g.completed)) return 'new-season'
  if (report.official_cfp_selections?.seeds?.length === 12) return 'official-selections'
  return pendingGames(report, { fbsOnly: true }).length ? 'fbs-games-pending' : 'no-pending-fbs-games'
}

// What-if games a visitor can still pick at `now` (the app offers only unplayed games that start later).
export const futureScenarioGames = (packet, now) => (packet?.games || []).filter(g => !g.completed && g.start_date && Date.parse(g.start_date) > now)

async function load(files, now) {
  const body = { report: await text(files.report), explanations: await text(files.explanations), scenario: await text(files.scenario) }
  return { report: parse(body.report), explanations: parse(body.explanations), scenario: parse(body.scenario), body, now }
}

// The live staged files when `qualifies(stage)` holds, otherwise the controlled stage (which must qualify).
// SEASON_STAGE=controlled forces the controlled stage, to exercise that path in any season.
// A stage is { report, explanations, scenario, now }: `now` is the clock the browser runs at.
export async function stageFor(qualifies, files = {}) {
  const live = await load({ report: 'web/public/season-report.json', explanations: 'web/public/prediction-explanations.json', scenario: 'web/public/v6-scenario-input.json', ...files }, Date.now())
  if (process.env.SEASON_STAGE !== 'controlled' && qualifies(live)) return { ...live, controlled: false, stage: seasonStage(live.report), live }
  const files_ = { report: `${CONTROLLED}/season-2026-report.json`, explanations: `${CONTROLLED}/prediction-explanations.json`, scenario: `${CONTROLLED}/v6-scenario-input.json` }
  const report = JSON.parse(await readFile(files_.report, 'utf8'))
  const controlled = await load(files_, Date.parse(report.retrieved_at) + 60_000)    // one minute after the frozen refresh
  assert.ok(qualifies(controlled), 'controlled pre-championship stage must satisfy the test')
  console.log(`${process.env.SEASON_STAGE === 'controlled' ? 'SEASON_STAGE=controlled' : `Live publication (${seasonStage(live.report)}) lacks what this test needs`}; using the controlled pre-championship stage`)
  return { ...controlled, controlled: true, stage: seasonStage(controlled.report), live }
}

// Serve the chosen stage's exact files and clock to a page or context (no-op for the live stage).
export async function serveStage(target, stage) {
  if (!stage.controlled) return
  const json = body => route => route.fulfill({ contentType: 'application/json', body })
  await target.route('**/season-report.json', json(stage.body.report))
  await target.route('**/prediction-explanations.json', json(stage.body.explanations))
  await target.route('**/v6-scenario-input.json', json(stage.body.scenario))
  // A staged Records Room generation is built from the live publication, not the frozen stage (it may already hold the
  // official selections), so the controlled stage withholds it and the app reads the stage's files, as it does whenever
  // no verified generation is published.
  await target.route('**/knowledge/manifest.json', route => route.fulfill({ status: 404, body: 'controlled stage' }))
  await target.clock.setFixedTime(stage.now)
}
