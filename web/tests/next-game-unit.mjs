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

// Every scheduled playoff game is listed (Playoffs page), with or without a current forecast; bowls and finals are not.
{
  const games = [...post.games, cfp(2, 7, { game_id: 'qf', label: 'CFP Quarterfinal', start_date: '2026-12-31T00:30:00Z', prediction: null }), cfp(1, 8, { completed: true })]
  const listed = n.scheduledPlayoffGames({ ...post, games }, seeds)
  assert.equal(listed.length, 5, 'four first-round games and the quarterfinal; the bowl and the completed game are left out')
  const qf = listed.find(g => g.key === 'post-qf')
  assert.equal(qf.forecast, null)
  assert.match(n.playoffGameLine(qf), /^CFP Quarterfinal · .+ · Model forecast not available for this game; matchup and schedule are verified$/)
  assert.equal(listed[0].key, 'post-qf', 'earliest kickoff first')
  assert.match(n.playoffGameLine(listed.find(g => g.home === 'Texas')), /^CFP First Round .+ · Texas 70\.7% \(published model pick\)$/)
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

// Issue #230: newer verified information from another approved path is never hidden by an older library generation.
{
  const T = (h, a, extra = {}) => ({ game_id: `g-${h}-${a}`, home: h, away: a, neutral_site: false, start_date: '2026-12-20T01:00:00Z', label: 'CFP First Round',
    completed: false, home_score: null, away_score: null, round: 'first_round', home_seed: 7, away_seed: 10, record: `game/${h}-${a}@1`, ...extra })
  const libraryAt = '2026-12-20T00:00:00Z'
  const library = { season: 2026, retrieved_at: libraryAt, games: [T('Miami (FL)', 'Texas Tech'), T('Iowa', 'Tennessee'), T('Ohio State', 'Oregon', { completed: true, home_score: 30, away_score: 20 })] }
  const fileGame = (g, extra) => ({ game_id: g.game_id, home: g.home, away: g.away, neutral_site: false, start_date: g.start_date, label: g.label, completed: false, home_score: null, away_score: null, ...extra })
  const file = (extra = [], adv = 0) => ({ season: 2026, retrieved_at: '2026-12-19T00:00:00Z', games: [...library.games.map(g => fileGame(g, {})), ...extra],
    cfp_advancement: { results_applied: adv, basis: 'test', teams: {} } })
  const event = (h, a, hs, as, extra = {}) => ({ game_id: `g-${h}-${a}`, home: h, away: a, home_score: hs, away_score: as, status: 'provisional', observed_at: '2026-12-20T04:00:00Z',
    verified_at: null, statistics_pending: true, source: 'https://www.example.edu/schedule', model_ingestion_allowed: false, display: { label: '', note: '', lines: [] }, ...extra })
  const feed = (...events) => ({ schema_version: 1, generated_at: '2026-12-20T04:01:00Z', revision: 1, events, records: {} })
  const now = Date.parse('2026-12-22T00:00:00Z')
  const game = (ps, h, id) => ps.games.find(g => g.home === h && (!id || g.game_id === id))
  // Library delayed: the postseason file already has the final; the library generation still lists the game unplayed.
  let ps = n.mergePostseason(library, file([], 1).games ? { ...file([], 1), games: file().games.map(g => g.home === 'Miami (FL)' ? { ...g, completed: true, home_score: 35, away_score: 33 } : g) } : null, null, now)
  assert.deepEqual([game(ps, 'Miami (FL)').completed, game(ps, 'Miami (FL)').home_score, game(ps, 'Miami (FL)').away_score], [true, 35, 33])
  assert.equal(game(ps, 'Miami (FL)').round, 'first_round', 'the filed round and seeds stay')
  // Library delayed and the bracket calculation behind: only the rapid results feed has the score.
  ps = n.mergePostseason(library, file(), feed(event('Miami (FL)', 'Texas Tech', 35, 33)), now)
  assert.deepEqual([game(ps, 'Miami (FL)').home_score, game(ps, 'Miami (FL)').away_score], [35, 33])
  assert.equal(ps.advancement_pending, true, 'chances flagged as catching up')
  assert.equal(n.postseasonStatus('Texas Tech', seeds, ps), 'Eliminated from the CFP')
  assert.equal(n.nextGameFor('Texas Tech', [], ps, seeds), null, 'a played game is never the next game')
  // Library unavailable or disabled: the file and the feed alone.
  ps = n.mergePostseason(null, file(), feed(event('Miami (FL)', 'Texas Tech', 35, 33)), now)
  assert.deepEqual([game(ps, 'Miami (FL)').completed, game(ps, 'Miami (FL)').home_score], [true, 35])
  assert.equal(n.mergePostseason(null, null, feed(event('Miami (FL)', 'Texas Tech', 35, 33)), now), null, 'the feed never invents a game list')
  // A rapid correction observed after the library published replaces its score; an older observation does not.
  const filedFinal = { ...library, games: library.games.map(g => g.home === 'Miami (FL)' ? { ...g, completed: true, home_score: 35, away_score: 33 } : g) }
  ps = n.mergePostseason(filedFinal, file(), feed(event('Miami (FL)', 'Texas Tech', 35, 30, { status: 'corrected', verified_at: '2026-12-21T00:00:00Z' })), now)
  assert.equal(game(ps, 'Miami (FL)').away_score, 30)
  ps = n.mergePostseason(filedFinal, file(), feed(event('Miami (FL)', 'Texas Tech', 35, 30, { observed_at: '2026-12-19T23:00:00Z' })), now)
  assert.equal(game(ps, 'Miami (FL)').away_score, 33, 'an older observation never overwrites the newer filed record')
  // Issue #207: the merged list carries its newest verification: library or file publication, or a matched shown final.
  assert.equal(n.mergePostseason(library, file(), null, now).verified_at, '2026-12-20T00:00:00.000Z')
  assert.equal(n.mergePostseason(library, file(), feed(event('Miami (FL)', 'Texas Tech', 35, 33)), now).verified_at, '2026-12-20T04:00:00.000Z')
  assert.equal(n.mergePostseason(library, file(), feed(event('Miami (FL)', 'Texas Tech', 35, 33, { observed_at: '2026-12-23T00:00:00Z' })), now).verified_at,
    '2026-12-20T00:00:00.000Z', 'a future observation is not shown and is not a verification')
  assert.equal(n.mergePostseason(library, file(), feed(event('Ohio State', 'Texas Tech', 35, 33, { observed_at: '2026-12-21T00:00:00Z' })), now).verified_at,
    '2026-12-20T00:00:00.000Z', 'an event that matches no listed game is not a verification')
  // Single elimination (Dec 23 production): a school calendar's conditional quarterfinal for the first-round loser is
  // never shown once that loss is verified, by any path; the winner's games and every other game stay.
  {
    const qf = (h, a, extra = {}) => T(h, a, { game_id: `qf-${h}-${a}`, round: 'quarterfinal', label: 'CFP Quarterfinal · if advancing', start_date: '2026-12-31T00:30:00Z', home_seed: 2, away_seed: 10, ...extra })
    const bowl = { ...fileGame({ game_id: 'bowl-1', home: 'Duke', away: 'Navy', start_date: '2026-12-27T20:00:00Z', label: 'Some Bowl' }, {}), round: null }
    const withQf = { ...library, games: [...library.games, qf('Utah', 'Texas Tech'), qf('Ohio State', 'Indiana', { home_seed: 1, away_seed: 9 }), bowl] }
    ps = n.mergePostseason(withQf, file(), feed(event('Miami (FL)', 'Texas Tech', 35, 33)), now)
    assert.ok(!ps.games.some(g => g.home === 'Utah' && g.away === 'Texas Tech'), 'the eliminated team\'s conditional game is gone')
    assert.ok(ps.games.some(g => g.home === 'Ohio State' && g.away === 'Indiana'), 'an undecided conditional game stays')
    assert.ok(ps.games.some(g => g.home === 'Duke'), 'non-playoff games are unaffected')
    assert.ok(ps.games.some(g => g.home === 'Miami (FL)' && g.completed), 'the played game itself stays')
    assert.ok(!n.upcomingPostseason(ps, seeds).some(g => g.home === 'Utah' && g.away === 'Texas Tech'))
    assert.equal(n.nextGameFor('Texas Tech', [], ps, seeds), null)
    // Before the first-round result is verified, the conditional game is still listed.
    ps = n.mergePostseason(withQf, file(), null, now)
    assert.ok(ps.games.some(g => g.home === 'Utah' && g.away === 'Texas Tech'))
    // The same loss filed in the postseason file only (library delayed) removes it too.
    ps = n.mergePostseason(withQf, { ...file(), games: file().games.map(g => g.home === 'Miami (FL)' ? { ...g, completed: true, home_score: 35, away_score: 33 } : g) }, null, now)
    assert.ok(!ps.games.some(g => g.home === 'Utah' && g.away === 'Texas Tech'))
  }
  // A library game without a forecast shows the file's published pick for the same pairing, turned to the library's
  // orientation; a library forecast is never replaced, and another pairing's pick is never applied.
  {
    const qf = T('Miami (FL)', 'Utah', { game_id: 'urn:qf', round: 'quarterfinal', start_date: '2026-12-31T00:30:00Z', home_seed: 7, away_seed: 2 })
    const pick = { home_margin: 2.02, home_win_probability: 0.5642, predicted_winner: 'Miami (FL)' }
    const lib = { ...library, games: [...library.games, qf] }
    const calendar = (h, a) => fileGame({ game_id: `calendar-${a}-${h}`, home: h, away: a, start_date: qf.start_date, label: 'Glendale' }, { prediction: pick })
    let merged = n.mergePostseason(lib, file([calendar('Miami (FL)', 'Utah')]), null, now)
    assert.equal(merged.games.filter(g => [g.home, g.away].includes('Utah')).length, 1, 'one game, not two')
    assert.deepEqual(game(merged, 'Miami (FL)', 'urn:qf').prediction, pick)
    const flippedPick = n.mergePostseason(lib, file([{ ...calendar('Utah', 'Miami (FL)'), prediction: { home_margin: -2.02, home_win_probability: 0.4358, predicted_winner: 'Miami (FL)' } }]), null, now)
    const p = flippedPick.games.find(g => g.game_id === 'urn:qf').prediction
    assert.equal(p.home_margin, 2.02); assert.ok(Math.abs(p.home_win_probability - 0.5642) < 1e-9); assert.equal(p.predicted_winner, 'Miami (FL)')
    const own = { home_margin: 1, home_win_probability: 0.53, predicted_winner: 'Miami (FL)' }
    merged = n.mergePostseason({ ...lib, games: [...library.games, { ...qf, prediction: own }] }, file([calendar('Miami (FL)', 'Utah')]), null, now)
    assert.deepEqual(merged.games.find(g => g.game_id === 'urn:qf').prediction, own, 'the library forecast stands')
    merged = n.mergePostseason(lib, file([calendar('Miami (FL)', 'Ohio State')]), null, now)
    assert.equal(merged.games.find(g => g.game_id === 'urn:qf').prediction, undefined, 'never another pairing')
  }
  // A final is never withdrawn by an older unplayed copy; disputed, swapped, tied, future and unknown results are not shown.
  ps = n.mergePostseason(library, file(), feed(event('Iowa', 'Tennessee', 25, 24, { status: 'disputed' }), event('Texas Tech', 'Miami (FL)', 33, 35, { game_id: 'g-Miami (FL)-Texas Tech' }),
    event('Ohio State', 'Oregon', 21, 21), event('Iowa', 'Tennessee', 1, 0, { observed_at: '2026-12-30T00:00:00Z' }), event('Nowhere', 'Elsewhere', 7, 3, { game_id: 'unknown' })), now)
  assert.equal(game(ps, 'Iowa').completed, false); assert.equal(game(ps, 'Miami (FL)').completed, false)
  assert.deepEqual([game(ps, 'Ohio State').home_score, game(ps, 'Ohio State').away_score], [30, 20])
  assert.equal(ps.games.length, 3)
  // The file's reverse home/away orientation keeps the scores with their teams; an alias names the same school.
  ps = n.mergePostseason(library, { ...file(), games: [{ ...fileGame(library.games[1], {}), game_id: 'other', home: 'Tennessee', away: 'Iowa', completed: true, home_score: 24, away_score: 25 }] }, null, now)
  assert.deepEqual([game(ps, 'Iowa').home_score, game(ps, 'Iowa').away_score], [25, 24])
  ps = n.mergePostseason(library, file(), feed(event('Miami', 'Texas Tech', 35, 33)), now, name => (name === 'Miami' ? 'Miami (FL)' : name))
  assert.equal(game(ps, 'Miami (FL)').home_score, 35)
  // A game the file lists after the library last published (a quarterfinal) is kept.
  ps = n.mergePostseason(library, file([{ game_id: 'qf', home: 'Utah', away: 'Miami (FL)', neutral_site: true, start_date: '2026-12-31T00:30:00Z', label: 'Fiesta Bowl - CFP Quarterfinal', completed: false, home_score: null, away_score: null }]), null, now)
  assert.ok(ps.games.some(g => g.game_id === 'qf'))
  // Unchanged when every path agrees: the library generation as filed.
  assert.deepEqual(n.mergePostseason(library, null, null, now).games, library.games)
  console.log('Newer verified results from any approved path are kept when the library is delayed, unavailable or disabled')
}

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
