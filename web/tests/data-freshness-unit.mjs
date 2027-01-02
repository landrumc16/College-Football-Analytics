// Per-area freshness: each area keeps its own timestamp and an honest state (current, delayed, awaiting, unavailable).
import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import vm from 'node:vm'
import ts from 'typescript'
const m = { exports: {} }
vm.runInNewContext(ts.transpileModule(await readFile('web/src/dataFreshness.ts', 'utf8'), { compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 } }).outputText, { exports: m.exports, Date, Math, Number, Object, String })
const f = m.exports.freshness
const polls = { poll_weeks: { ap_top25: 12, coaches_top25: 12 }, ap_published_at: '2026-11-16', coaches_published_at: '2026-11-15', cfp_published_at: '2026-11-10', cfp_week: 11 }
const report = { retrieved_at: '2026-11-22T18:34:29Z', generated_at: '2026-11-22T18:35:00Z', data_freshness: { retrieved_at: '2026-11-22T18:34:29Z' } }
const by = items => Object.fromEntries(items.map(i => [i.area, i]))
const results = []

// Sunday afternoon: scores current; polls week 12; the Nov 17 CFP release is due but unverified.
let s = by(f(report, polls, new Date('2026-11-22T20:00:00Z')))
assert.equal(s['Scores and records'].state, 'current')
assert.equal(s['AP Poll'].text, 'week 12, published Nov 16')
assert.equal(s['CFP rankings'].state, 'awaiting'); assert.match(s['CFP rankings'].text, /Nov 10 release shown; Nov 17 release awaiting verification/)
results.push('Sunday: per-area states, CFP awaiting verification')

// Before the Nov 17 release time the Nov 10 release is current and verified.
s = by(f(report, polls, new Date('2026-11-17T20:00:00Z')))
assert.equal(s['CFP rankings'].state, 'current'); assert.match(s['CFP rankings'].text, /Nov 10 release \(verified\)/)
results.push('CFP current between releases')

// Scores older than the daily baseline plus margin are labelled delayed, not current.
s = by(f(report, polls, new Date('2026-11-24T00:00:00Z')))
assert.equal(s['Scores and records'].state, 'delayed'); assert.match(s['Scores and records'].text, /update delayed/)
results.push('stale scores flagged as delayed')

// Missing inputs are unavailable, never invented.
s = by(f({}, null, new Date('2026-11-01T00:00:00Z')))
assert.equal(s['Scores and records'].state, 'unavailable'); assert.equal(s['AP Poll'].text, 'not yet published'); assert.equal(s['CFP rankings'].state, 'unavailable')
assert.equal(f(report, polls, new Date()).length, 5)
results.push('missing data unavailable; five independent areas')
// The one-line summary names only the areas that need attention.
assert.equal(m.exports.statusSummary(f(report, polls, new Date('2026-11-22T20:00:00Z'))), 'CFP rankings awaiting verification')
assert.equal(m.exports.statusSummary(f(report, polls, new Date('2026-11-17T20:00:00Z'))), 'all current')
assert.equal(m.exports.statusSummary(f(report, polls, new Date('2026-11-24T00:00:00Z'))), 'Scores and records update delayed; Model rankings and projections update delayed; CFP rankings awaiting verification')
results.push('one-line summary flags only areas needing attention')

// The 24 November incident: the release aired at 18:00 Central (00:00 UTC on the 25th). Fifteen minutes later the
// footer must stop saying "all current" (it previously waited until 06:00 UTC, six hours after the release).
const nov17 = { ...polls, cfp_published_at: '2026-11-17', cfp_week: 12 }
s = by(f(report, nov17, new Date('2026-11-25T00:10:00Z')))
assert.equal(s['CFP rankings'].state, 'current')
s = by(f(report, nov17, new Date('2026-11-25T00:16:00Z')))
assert.equal(s['CFP rankings'].state, 'awaiting'); assert.match(s['CFP rankings'].text, /Nov 24 release awaiting verification/)
assert.notEqual(m.exports.statusSummary(f(report, nov17, new Date('2026-11-25T00:16:00Z'))), 'all current')
// Selection day (Sunday 6 December) airs at 11:00 Central (17:00 UTC).
assert.equal(new Date(m.exports.cfpOverdueAt('2026-12-06')).toISOString(), '2026-12-06T17:15:00.000Z')
assert.equal(new Date(m.exports.cfpOverdueAt('2026-11-24')).toISOString(), '2026-11-25T00:15:00.000Z')
results.push('an aired CFP release is flagged 15 minutes after its scheduled time, not six hours')

// Deployed monitor status: active monitoring adds a current row; a stopped chain or a critical alert is never "all current".
const fresh = { ...report, retrieved_at: '2026-11-25T00:00:00Z', data_freshness: { retrieved_at: '2026-11-25T00:00:00Z' } }
const at = new Date('2026-11-25T01:00:00Z'), cfp24 = { ...polls, cfp_published_at: '2026-11-24', cfp_week: 13 }
const active = { watcher: { state: 'active', last_run_at: '2026-11-25T00:50:00Z' }, alerts: [] }
s = by(f(fresh, cfp24, at, active))
assert.equal(s['Live monitoring'].state, 'current'); assert.equal(m.exports.statusSummary(f(fresh, cfp24, at, active)), 'all current')
const stopped = { watcher: { state: 'stopped', last_run_at: '2026-11-24T19:51:00Z' }, alerts: [] }
s = by(f(fresh, cfp24, at, stopped))
assert.equal(s['Live monitoring'].state, 'delayed'); assert.match(s['Live monitoring'].text, /interrupted since/)
assert.equal(m.exports.statusSummary(f(fresh, cfp24, at, stopped)), 'Live monitoring interrupted')
const games = { watcher: { state: 'active' }, alerts: [
  { key: 'games-awaiting', area: 'Scores and records', severity: 'critical', text: '2 finished game(s) not yet published (A at B, C at D)' },
  { key: 'missed-schedule:refresh-data.yml', area: 'Scheduling', severity: 'warning', text: 'late cron' },
  { key: 'deploy-failed', area: 'Publishing', severity: 'critical', text: 'The latest site deployment failed' }] }
s = by(f(fresh, cfp24, at, games))
assert.equal(s['Scores and records'].state, 'delayed'); assert.match(s['Scores and records'].text, /not yet published/)
assert.equal(s['Publishing'].state, 'delayed'); assert.equal(s['Scheduling'], undefined)    // warnings stay in the issue
assert.equal(m.exports.statusSummary(f(fresh, cfp24, at, games)), 'Scores and records update delayed; Publishing update delayed')
// Unknown status (file missing or unreadable) adds nothing and claims nothing.
assert.equal(f(fresh, cfp24, at, undefined).length, 5)
assert.equal(f(fresh, cfp24, at, { alerts: [], watcher: { state: 'unknown' } }).length, 5)
results.push('monitor status: active/interrupted monitoring and critical alerts reflected; warnings and unknowns are not')
// Issue #207: once the postseason has a verified final, scores are as current as the newest verified postseason result,
// not the last CFBD check; before that (or without a newer verification) the CFBD check stands.
{
  const sc = m.exports.scoresCheckedAt
  const cfbd = { retrieved_at: '2026-12-15T12:25:32Z', summary: { upcoming_games: 14 } }
  const post = (completed, verified_at = '2026-12-23T12:35:02Z') => ({ verified_at, games: [{ completed }, { completed: false }] })
  assert.equal(sc(cfbd, post(true)), '2026-12-23T12:35:02Z')
  assert.equal(sc(cfbd, post(false)), '2026-12-15T12:25:32Z', 'regular season not over: the CFBD check stands')
  assert.equal(sc(cfbd, post(true, '2026-12-10T00:00:00Z')), '2026-12-15T12:25:32Z', 'never an older time')
  assert.equal(sc(cfbd, null), '2026-12-15T12:25:32Z')
  assert.equal(sc({}, post(true)), '2026-12-23T12:35:02Z')
  const day = new Date('2026-12-23T14:00:00Z')
  assert.equal(by(f(cfbd, polls, day, undefined, post(true)))['Scores and records'].state, 'current')
  assert.equal(by(f(cfbd, polls, day, undefined, post(false)))['Scores and records'].state, 'delayed')
  results.push('postseason: verified official finals keep scores current when CFBD cannot be called')
  // A quiet postseason stretch (no game since the last verified finals) is not a delay; any game since keeps the rule.
  const gap = (starts, verified_at = '2026-12-27T03:49:38Z') => ({ verified_at, games: [{ completed: true, start_date: '2026-12-27T00:30:00Z' }, ...starts.map(start_date => ({ completed: false, start_date }))] })
  const later = new Date('2026-12-28T14:00:00Z')
  let q = by(f(cfbd, polls, later, undefined, gap(['2026-12-28T19:00:00Z'])))['Scores and records']
  assert.equal(q.state, 'current'); assert.match(q.text, /\(no games since\)$/)
  q = by(f(cfbd, polls, later, undefined, gap(['2026-12-28T02:00:00Z', '2026-12-28T19:00:00Z'])))['Scores and records']
  assert.equal(q.state, 'delayed', 'a game started since the check'); assert.match(q.text, /update delayed/)
  q = by(f(cfbd, polls, later, undefined, gap(['2026-12-26T23:00:00Z'])))['Scores and records']
  assert.equal(q.state, 'delayed', 'an unrecorded game that started shortly before the check')
  q = by(f(cfbd, polls, later, undefined, gap(['2026-12-20T20:00:00Z'])))['Scores and records']
  assert.equal(q.state, 'delayed', 'any started game still unrecorded, however long ago')
  q = by(f(cfbd, polls, later, undefined, { verified_at: '2026-12-27T03:49:38Z', games: [{ completed: true, start_date: '2026-12-27T00:30:00Z' }, { completed: false, start_date: null }] }))['Scores and records']
  assert.equal(q.state, 'current', 'undated (TBA) games cannot have finished')
  assert.equal(by(f(cfbd, polls, later, undefined, post(false)))['Scores and records'].state, 'delayed', 'stale CFBD check: unchanged')
  assert.equal(by(f(cfbd, polls, later))['Scores and records'].state, 'delayed', 'no postseason data: unchanged')
  const ranked = { ...cfbd, rankings: [{ team: 'Army' }, { team: 'Virginia Tech' }] }
  const other = (home, away) => ({ verified_at: '2026-12-27T03:49:38Z', games: [{ completed: true, start_date: '2026-12-27T00:30:00Z' }, { completed: false, start_date: '2026-12-19T21:00:00Z', home, away }] })
  assert.equal(by(f(ranked, polls, later, undefined, other('South Dakota State', 'South Dakota')))['Scores and records'].state, 'current', 'FCS championship: not recorded by the site')
  assert.equal(by(f(ranked, polls, later, undefined, other('Virginia Tech', 'Army')))['Scores and records'].state, 'delayed', 'an FBS game unrecorded')
  assert.equal(by(f(cfbd, polls, later, undefined, other('South Dakota State', 'South Dakota')))['Scores and records'].state, 'delayed', 'no team list: every game counts')
  // A game in progress has nothing to record yet: delayed only once it should have finished (4 hours after kickoff).
  const kick = '2026-12-28T19:00:00Z', at = h => new Date(Date.parse(kick) + h * 36e5)
  assert.equal(by(f(cfbd, polls, at(1), undefined, gap([kick])))['Scores and records'].state, 'current', 'in progress at kickoff + 1 h')
  assert.equal(by(f(cfbd, polls, at(3.9), undefined, gap([kick])))['Scores and records'].state, 'current', 'in progress at kickoff + 3.9 h')
  assert.equal(by(f(cfbd, polls, at(4), undefined, gap([kick])))['Scores and records'].state, 'delayed', 'should be final at kickoff + 4 h')
  assert.equal(by(f(cfbd, polls, at(4), undefined, { ...gap([]), games: [{ completed: true, start_date: kick }] }))['Scores and records'].state, 'current', 'recorded final')
  results.push('postseason quiet stretch: current only when every FBS game that should have finished is recorded')
  // Owner directive (2026-12-23): a newly published score never makes outdated statistics, ratings or forecasts appear
  // current. They are judged by their own data check, whatever the recalculation time or the newest verified score.
  const recalculated = { ...cfbd, generated_at: '2026-12-23T13:00:00Z' }
  const items = by(f(recalculated, polls, day, undefined, post(true)))
  assert.equal(items['Scores and records'].state, 'current')
  assert.equal(items['Model rankings and projections'].state, 'delayed')
  assert.match(items['Model rankings and projections'].text, /^based on data checked .*\(update delayed\); recalculated /)
  assert.equal(m.exports.statisticsCheckedAt(recalculated), '2026-12-15T12:25:32Z')
  assert.match(m.exports.statusSummary(f(recalculated, polls, day, undefined, post(true))), /Model rankings and projections update delayed/)
  const daily = { ...report, generated_at: '2026-11-22T18:35:00Z' }
  assert.equal(by(f(daily, polls, new Date('2026-11-22T20:00:00Z')))['Model rankings and projections'].state, 'current')
  {
    // Rebuilt from verified official finals while CFBD is unavailable: the ratings row is judged by the verified
    // results; detailed statistics keep their own CFBD date and stay delayed (owner directive, 2026-12-24).
    const official = { retrieved_at: '2026-12-15T12:25:32Z', generated_at: '2026-12-24T06:05:00Z', summary: { upcoming_games: 14 },
      data_freshness: { retrieved_at: '2026-12-15T12:25:32Z', source: 'cfbd_retained_with_official_finals', official_finals_applied: 0,
        ratings_inputs_verified_at: '2026-12-24T06:04:00Z', ratings_inputs_status: 'complete_regular_season' } }
    const rows = by(f(official, polls, new Date('2026-12-24T07:00:00Z')))
    assert.equal(rows['Model rankings and projections'].state, 'current')
    assert.match(rows['Model rankings and projections'].text, /^game results verified complete .* \(official finals, 0 applied to the retained CFBD results, complete regular season\); recalculated /)
    assert.equal(rows['Detailed team statistics'].state, 'delayed')
    assert.match(rows['Detailed team statistics'].text, /^data checked .*\(update delayed\)$/)
    assert.equal(m.exports.statisticsCheckedAt(official), '2026-12-15T12:25:32Z')
    const warning = m.exports.freshnessWarningText(official, '2026-12-24T05:14:00Z', Date.parse('2026-12-24T07:00:00Z'))
    assert.match(warning, /^Scores and results are current .* Rankings and forecasts were recalculated from game results verified complete on .* Detailed team statistics use data checked .* and may be outdated\.$/)
    // Without the official input the warning keeps its earlier wording.
    const plain = { ...official, data_freshness: { retrieved_at: '2026-12-15T12:25:32Z' } }
    assert.match(m.exports.freshnessWarningText(plain, '2026-12-24T05:14:00Z', Date.parse('2026-12-24T07:00:00Z')), /Rankings, team statistics and forecasts use data checked /)
    results.push('verified ratings inputs and detailed statistics keep separate dates and states')
  }
  assert.equal(by(f({ retrieved_at: '2026-11-22T18:34:29Z' }, polls, new Date('2026-11-22T20:00:00Z')))['Model rankings and projections'].state, 'unavailable')
  results.push('scores and statistics are separate: a new score never makes stale ratings or forecasts current')
}
// Provisional ratings inputs (owner decisions, 2026-12-30): named missing games and disputed finals, flagged delayed.
{
  const provisional = { ...report, data_freshness: { ...report.data_freshness, ratings_inputs_verified_at: '2026-11-22T18:34:29Z',
    ratings_inputs_status: 'provisional_missing_games', official_finals_applied: 40, ratings_inputs_provisional: true,
    missing_games: [{ game_id: 1, home: 'Hawai\'i', away: 'UNLV' }],
    disputed_scores: [{ game_id: 2, home: 'Arizona', away: 'Duke', cfbd: [27, 14], used: [24, 14] }] } }
  const p = by(f(provisional, polls, new Date('2026-11-22T20:00:00Z')))
  assert.equal(p['Provisional rating inputs'].state, 'delayed')
  assert.match(p['Provisional rating inputs'].text, /without 1 unreported game \(UNLV at Hawai'i\); included automatically once verified/)
  assert.match(p['Provisional rating inputs'].text, /1 final under review use the score two official sources verified, not CFBD's \(Duke at Arizona\)/)
  assert.match(p['Model rankings and projections'].text, /^game results verified Nov/)
  assert.equal(by(f(report, polls, new Date('2026-11-22T20:00:00Z')))['Provisional rating inputs'], undefined)
  results.push('provisional ratings inputs are disclosed by game')
}
// The collapsed Data Status line (A1 frontend acceptance): one area reads as the summary; several name every area briefly.
{
  const h = m.exports.statusHeadline
  const item = (area, state) => ({ area, text: '', state })
  assert.equal(h([item('Scores and records', 'current')]), 'all current')
  assert.equal(h([item('Detailed team statistics', 'delayed'), item('Scores and records', 'current')]), 'Detailed team statistics update delayed')
  const two = [item('Detailed team statistics', 'delayed'), item('Model rankings and projections', 'delayed')]
  assert.equal(h(two), 'Updates delayed: statistics, rankings')
  assert.ok(h(two).length <= m.exports.statusSummary([two[0]]).length, 'two delays are no longer than one')
  assert.equal(h([...two, item('CFP rankings', 'awaiting')]), 'Attention needed: statistics, rankings, CFP rankings')
  assert.equal(h([item('Live monitoring', 'delayed'), item('Publishing', 'delayed')]), 'Updates delayed: monitoring, publishing')
  assert.equal(h([item('Something new', 'unavailable'), item('Other', 'unavailable')]), 'Unavailable: something new, other')
  results.push('the collapsed status line names every flagged area on one line')
}
console.log(JSON.stringify({ status: 'PASS', cases: results.length, results }, null, 2))
