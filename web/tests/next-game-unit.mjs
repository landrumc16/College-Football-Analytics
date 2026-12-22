// A favorite's next game across the regular season and postseason, and its next possible playoff opponent
// (web/src/nextGame.ts): fixtures, plus every official seed in the published report and postseason file.
import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import ts from 'typescript'

const source = (await readFile('web/src/nextGame.ts', 'utf8')).replace(/^import \{ useEffect, useState \} from 'react'$/m, 'const useEffect = () => {}, useState = () => [null, () => {}]')
  // No Records Room generation in this fixture: the published-file path (production today). knowledge-unit.mjs covers the catalog path.
  .replace(/^import \{ loadKnowledge, postseasonFromFacts, selectedNextGame \} from '\.\/knowledge'$/m, 'const loadKnowledge = async () => null, postseasonFromFacts = () => null, selectedNextGame = () => undefined')
const js = ts.transpileModule(source, { compilerOptions: { module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2022 } }).outputText
const n = await import('data:text/javascript,' + encodeURIComponent(js.replace(/import\.meta\.env\.BASE_URL/g, "'/'")))

const seeds = ['Georgia', 'Utah', 'Notre Dame', 'Wake Forest', 'Texas', 'Tennessee', 'Miami (FL)', 'BYU', 'Indiana', 'Texas Tech', 'Iowa', 'Boise State'].map((team, i) => ({ seed: i + 1, team }))
const cfp = (h, a, extra = {}) => ({ game_id: `cfp-${h}-${a}`, home: seeds[h - 1].team, away: seeds[a - 1].team, neutral_site: false, start_date: null, label: `CFP First Round (official) · No. ${a} at No. ${h}`,
  completed: false, home_score: null, away_score: null, prediction: { home_margin: 6.87, home_win_probability: 0.7066, predicted_winner: seeds[h - 1].team }, ...extra })
const post = { season: 2026, retrieved_at: '2026-12-06T19:22:35Z', games: [
  { game_id: 'bowl', home: 'Arizona', away: 'Duke', neutral_site: true, start_date: '2026-12-28T22:00:00Z', label: 'Arizona: #14 AP / #16 CFP · San Diego', completed: false, home_score: null, away_score: null, prediction: { home_margin: 3, home_win_probability: 0.64, predicted_winner: 'Arizona' } },
  cfp(5, 12), cfp(6, 11), cfp(7, 10), cfp(8, 9)] }
const regular = [{ game_id: 9, week: 15, home: 'Army', away: 'Navy', neutral_site: true, home_margin: 4, home_win_probability: 0.626, predicted_winner: 'Army' }]

// A ranking that mentions "CFP" is not a playoff game; playoff rounds are.
assert.equal(n.isCfp(post.games[0]), false)
assert.equal(n.isCfp({ label: 'Rose Bowl - CFP Quarterfinal' }), true)
assert.equal(n.isCfp({ label: 'CFP First Round (official) · No. 10 at No. 7' }), true)
// The provider's spelled-out round names (published postseason file since Dec 7, 2026) are playoff games too.
assert.equal(n.isCfp({ label: 'College Football Playoff First Round Game' }), true)
assert.equal(n.isCfp({ label: 'College Football Playoff Semifinal at the Cotton Bowl' }), true)
assert.equal(n.isCfp({ label: 'College Football Playoff National Championship' }), true)
assert.equal(n.isCfp({ label: 'Lockheed Martin Armed Forces Bowl' }), false)
assert.equal(n.shortCfpLabel('College Football Playoff First Round Game'), 'CFP First Round')
assert.equal(n.shortCfpLabel('College Football Playoff Semifinal at the Cotton Bowl'), 'CFP Semifinal at the Cotton Bowl')
assert.equal(n.shortCfpLabel('Rose Bowl - CFP Quarterfinal'), 'Rose Bowl - CFP Quarterfinal')
{
  const provider = { ...post, games: post.games.map(g => g.label.startsWith('CFP') ? { ...g, label: 'College Football Playoff First Round Game' } : g) }
  const t = n.nextGameFor('Texas Tech', [], provider, seeds)
  assert.deepEqual([t.homeSeed, t.awaySeed, t.cfp], [7, 10, true], 'provider-labelled playoff games carry the official seeds')
  assert.equal(t.label, 'CFP First Round', 'provider-labelled playoff games use the short playoff wording')
}

// The regular season comes first while a team still has a regular-season game; otherwise its postseason game.
assert.equal(n.nextGameFor('Army', regular, post, seeds).regular.game_id, 9)
const tech = n.nextGameFor('Texas Tech', regular, post, seeds)
assert.deepEqual([tech.home, tech.away, tech.homeSeed, tech.awaySeed, tech.cfp, tech.neutral, tech.regular], ['Miami (FL)', 'Texas Tech', 7, 10, true, false, null])
const f = n.teamForecast(tech, 'Texas Tech')
assert.ok(Math.abs(f.win - 0.2934) < 1e-9 && Math.abs(f.margin + 6.87) < 1e-9 && f.winner === 'Miami (FL)')
assert.equal(n.nextGameFor('Arizona', regular, post, seeds).homeSeed, null, 'bowl teams carry no playoff seed')
assert.equal(n.nextGameFor('Alabama', regular, post, seeds), null)
assert.equal(n.nextGameFor('Georgia', regular, post, seeds), null, 'a bye seed has no listed game until the quarterfinal is scheduled')
// Completed postseason games are not "next"; without a postseason file the regular season still works.
assert.equal(n.nextGameFor('Texas Tech', regular, { ...post, games: post.games.map(g => ({ ...g, completed: true })) }, seeds), null)
assert.equal(n.nextGameFor('Texas Tech', regular, null, seeds), null)

// Playoff games first, then by date.
assert.deepEqual(n.upcomingPostseason(post, seeds).map(g => g.cfp), [true, true, true, true, false])

// Next possible opponent from the official bracket: 5-12 meet seed 4-1 with a win; 1-4 meet the winner of 8/9 ... 5/12.
assert.equal(n.nextPlayoffOpponent('Texas Tech', seeds, post), 'With a first-round win: No. 2 Utah in the quarterfinals.')
assert.equal(n.nextPlayoffOpponent('Boise State', seeds, post), 'With a first-round win: No. 4 Wake Forest in the quarterfinals.')
assert.equal(n.nextPlayoffOpponent('BYU', seeds, post), 'With a first-round win: No. 1 Georgia in the quarterfinals.')
assert.equal(n.nextPlayoffOpponent('Georgia', seeds, post), 'First-round bye. Quarterfinal opponent: the winner of No. 8 BYU vs. No. 9 Indiana.')
assert.deepEqual(n.byeOpponents('Utah', seeds, post), { seed: 2, high: { seed: 7, team: 'Miami (FL)' }, low: { seed: 10, team: 'Texas Tech' } })
assert.equal(n.byeOpponents('Texas Tech', seeds, post), null)
assert.equal(n.nextPlayoffOpponent('Alabama', seeds, post), null)
assert.equal(n.nextPlayoffOpponent('Texas Tech', seeds, post, true), 'Next with a win: No. 2 Utah')
assert.equal(n.nextPlayoffOpponent('Georgia', seeds, post, true), 'Bye · QF vs. No. 8/9 winner')
assert.equal(n.nextPlayoffOpponent('Texas Tech', null, post), null, 'no official field, no bracket opponent')
const played = { ...post, games: post.games.map(g => g.away === 'Texas Tech' ? { ...g, completed: true } : g) }
assert.equal(n.nextPlayoffOpponent('Texas Tech', seeds, played), null, 'once the first-round game is played the bracket moves on')
assert.equal(n.nextPlayoffOpponent('Utah', seeds, played), null)

// Postseason status without a listed game: membership comes from the official seeds, not from a listed game.
assert.equal(n.postseasonStatus('Georgia', seeds, post), 'First-round bye · CFP quarterfinal next')
assert.equal(n.postseasonStatus('Texas Tech', seeds, null), 'No. 10 seed · CFP game not yet listed', 'a missing postseason file never reads as non-selection')
assert.equal(n.postseasonStatus('Georgia', seeds, null), 'First-round bye · CFP quarterfinal next')
assert.equal(n.postseasonStatus('Alabama', seeds, post), 'Not in the CFP field · no bowl game listed yet')
assert.equal(n.postseasonStatus('Texas Tech', null, post), null, 'before selections the regular wording stays')
const lost = { ...post, games: post.games.map(g => g.away === 'Texas Tech' ? { ...g, completed: true, home_score: 31, away_score: 17 } : g) }
assert.equal(n.postseasonStatus('Texas Tech', seeds, lost), 'Eliminated from the CFP')
assert.equal(n.lostCfpGame('Texas Tech', seeds, lost), true)
assert.equal(n.lostCfpGame('Texas Tech', seeds, null), false)
assert.equal(n.lostCfpGame('Texas Tech', null, lost), false)
assert.equal(n.postseasonStatus('Miami (FL)', seeds, lost), 'Advanced · next CFP game not yet listed')
assert.equal(n.postseasonStatus('Utah', seeds, lost), 'No. 2 seed · CFP game not yet listed', 'no bye claim once its first-round opponent is decided')
const bowled = { ...post, games: post.games.map(g => g.game_id === 'bowl' ? { ...g, completed: true, home_score: 20, away_score: 10 } : g) }
assert.equal(n.postseasonStatus('Duke', seeds, bowled), 'Postseason game completed')

// Kickoff wording never invents a date.
assert.equal(n.kickoff(null), 'Date and kickoff time not yet announced')
assert.match(n.kickoff('2026-12-19T20:00:00Z'), /Dec/)
assert.equal(n.seeded('Texas Tech', 10), 'No. 10 Texas Tech')

// Every official seed in the published report has its first-round game, a bye opponent or a known result, consistent
// with the postseason file at whatever stage the real bracket has reached (issue #230: first-round games become finals).
const report = JSON.parse(await readFile('data/season-2026-report.json', 'utf8'))
const official = report.official_cfp_selections?.seeds
let file = null
try { file = JSON.parse(await readFile('web/public/postseason-2026.json', 'utf8')) } catch { /* not staged */ }
if (official?.length === 12 && file?.games?.some(n.isCfp)) {
  const team = s => official.find(x => x.seed === s).team
  const played = (a, b) => file.games.some(g => g.completed && n.isCfp(g) && [g.home, g.away].includes(a) && [g.home, g.away].includes(b))
  let finals = 0
  for (const { team: name, seed } of official) {
    const game = n.nextGameFor(name, [], file, official)
    const opponent = seed <= 4 ? null : team(17 - seed)
    if (seed <= 4) {
      // Before its feeder game: the two possible opponents; after it: the winner, as a listed game or as the known
      // opponent (a quarterfinal the calendars have not listed yet).
      const feeder = played(team(9 - seed), team(8 + seed))
      assert.ok(n.byeOpponents(name, official, file) || game || feeder, `${name}: bye opponent`)
      // Once its feeder game is final, a bye team without a listed quarterfinal says so; it never shows the two old candidates.
      if (feeder && !game) { assert.equal(n.byeOpponents(name, official, file), null, name); assert.match(n.postseasonStatus(name, official, file) || '', /CFP game not yet listed|CFP quarterfinal next/, name) }
    } else if (played(name, opponent)) {
      finals++
      if (n.lostCfpGame(name, official, file)) assert.equal(n.postseasonStatus(name, official, file), 'Eliminated from the CFP', name)
    } else { assert.ok(game?.cfp, `${name}: first-round game`); assert.equal(game.home === name ? game.homeSeed : game.awaySeed, seed) }
  }
  console.log(`Published official field: every seed has its first-round game, quarterfinal opponent or result (${finals / 2} first-round finals)`)
} else console.log('No official field with CFP games staged; fixture checks only')
console.log('next-game unit checks passed')
