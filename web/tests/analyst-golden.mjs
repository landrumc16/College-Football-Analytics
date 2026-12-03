// V10 M9 golden-question acceptance for the Structured Football Analyst (V10-9.5): every supported question form maps to
// exactly the expected intent and schools, and its answer states exactly the expected published facts with evidence,
// uncertainty, freshness and a link to an existing section. Unsupported forms are declined with the reason. Then every
// FBS team in the staged production data receives a briefing and an answer in every category (or an explicit
// "nothing is estimated" for missing evidence).
// Usage: node web/tests/analyst-golden.mjs [--published web/dist]
import assert from 'node:assert/strict'
import { existsSync, readFileSync } from 'node:fs'
import { buildSync } from 'esbuild'

const bundle = buildSync({ entryPoints: ['web/src/analyst.ts'], bundle: true, format: 'cjs', platform: 'node', write: false, logLevel: 'silent', resolveExtensions: ['.ts', '.js'] })
const mod = { exports: {} }
new Function('module', 'exports', bundle.outputFiles[0].text)(mod, mod.exports)
const { parse, ask, SUPPORTED_FORMS } = mod.exports
const brief = buildSync({ entryPoints: ['web/src/briefing.ts'], bundle: true, format: 'cjs', platform: 'node', write: false, logLevel: 'silent', resolveExtensions: ['.ts', '.js'] })
const bmod = { exports: {} }
new Function('module', 'exports', brief.outputFiles[0].text)(bmod, bmod.exports)
const { briefing, answer, QUESTIONS, snapshot } = bmod.exports

const schools = ['Texas Tech', 'Utah', 'Georgia', 'Texas', 'Indiana', 'Miami (FL)', 'Miami (OH)', 'Oregon', 'BYU', 'Alabama',
  'Ohio State', 'Oklahoma State', 'Ole Miss', 'Texas A&M', 'Notre Dame', 'UCLA']
const rating = { 'Texas Tech': 18.7, Utah: 21.0, Georgia: 31.5, Texas: 24.0, Indiana: 20.0, 'Miami (FL)': 23.3, 'Miami (OH)': 2.0, Oregon: 17.0,
  BYU: 16.0, Alabama: 22.0, 'Ohio State': 19.0, 'Oklahoma State': 5.0, 'Ole Miss': 15.0, 'Texas A&M': 14.0, 'Notre Dame': 26.0, UCLA: 12.0 }
const report = { generated_at: '2026-12-03T13:40:00Z', retrieved_at: '2026-12-03T13:33:50Z', data_changed_at: '2026-12-02T09:00:00Z',
  model_metadata: { prediction_scale: 18, home_field_advantage: 3 },
  rankings: schools.map((team, i) => ({ team, rank: i + 1, rating: rating[team], wins: 10, losses: 2 })),
  schedule: [{ game_id: 1, week: 1, home: 'Texas Tech', away: 'Oregon', completed: true, home_score: 30, away_score: 20 },
             { game_id: 2, week: 14, home: 'Utah', away: 'Texas Tech', completed: false, home_score: null, away_score: null },
             { game_id: 3, week: 14, home: 'Georgia', away: 'Texas', completed: false, home_score: null, away_score: null }],
  predictions: [{ game_id: 2, week: 14, home: 'Utah', away: 'Texas Tech', home_win_probability: 0.5735, home_margin: 2.3, confidence: 'Lean', neutral_site: true },
                { game_id: 3, week: 14, home: 'Georgia', away: 'Texas', home_win_probability: 0.81, home_margin: 10.4, confidence: 'Strong', neutral_site: true }],
  cfp: { teams: schools.map(team => ({ team, cfp_field: team === 'Texas Tech' ? 1 : team === 'BYU' ? 0.747 : team === 'Ole Miss' ? 0 : 0.5 })) } }
const poll = { cfp_top25: [{ team: 'Georgia', rank: 1 }, { team: 'Texas Tech', rank: 9 }], ap_top25: [{ team: 'Texas Tech', rank: 9 }], cfp_published_at: '2026-12-01' }
const paths = { generated_at: '2026-12-03T17:00:00Z', status: 'projection', teams: [
  { team: 'Texas Tech', cfp_field: 1, conference_path: { status: 'in championship game', statement: 'Plays Utah for the Big 12 title; model chance to win 42.8%.' },
    cfp_path: { status: 'undecided', statement: 'Model chance to make the field 100.0%; selection is decided by the committee.' },
    own_games: [{ game: 'Texas Tech vs Utah (Big 12 Championship)', opponent: 'Utah', win: { cfp_field: 1, first_round_bye: 0.4 }, loss: { cfp_field: 1, first_round_bye: 0 } }], other_results: [] },
  { team: 'BYU', cfp_field: 0.747, conference_path: { status: 'eliminated', statement: 'Not in the Big 12 Championship (Utah vs Texas Tech); only its two participants can win the title.' },
    cfp_path: { status: 'undecided', statement: 'Model chance to make the field 74.7%; selection is decided by the committee.' }, own_games: [],
    other_results: [{ helps: 'Indiana beats UCLA', measure: 'cfp_field', if_helps: 1, if_hurts: 0 }] },
  { team: 'Ole Miss', cfp_field: 0, conference_path: { status: 'eliminated', statement: 'Not in the SEC Championship.' },
    cfp_path: { status: 'undecided', statement: '0 of 10,000 simulated seasons, not mathematical elimination: the committee ranks the teams, and the model does not decide its ranking.' }, own_games: [], other_results: [] }] }
const outlook = { generated_at: '2026-12-03T17:36:57Z', teams: [
  { team: 'Texas Tech', quality: { offense_epa: { adjusted: 0.16, rank: 36 }, defense_epa: { adjusted: 0.0, rank: 15 } }, direction: { overall: 'steady' },
    answers: { how_good: '14th of 138 in model strength; offense 36th, defense 15th after adjusting for opponents; schedule faced 58th toughest.',
      direction: 'Steady: the last four games are within normal variation of the season.',
      record: '11–1 against 9.1 wins expected from points scored and allowed: record flatters this team.',
      strengths: 'defense running game (6th); offense explosive plays (12th)', weaknesses: 'No unit ranks in the bottom 25.',
      next_matchup: 'vs Utah: 43% official win chance. Utah is 9th in model strength (12–0).' },
    upcoming: [{ opponent: 'Utah', advantages: [{ label: 'takeaways', context: 'on defense', team_rank: 20, opponent_rank: 96, clear: false }],
      concerns: [{ label: 'red-zone touchdowns', context: 'when it has the ball', team_rank: 65, opponent_rank: 20, clear: false }] }] },
  { team: 'Utah', quality: { offense_epa: { adjusted: 0.2, rank: 10 }, defense_epa: { adjusted: -0.05, rank: 20 } }, answers: { direction: 'Improving: offense EPA is clearly above its season level.' } },
  { team: 'Oregon', quality: { offense_epa: { adjusted: 0.1, rank: 40 }, defense_epa: { adjusted: 0.1, rank: 70 } }, answers: { weaknesses: 'defense pass rush (120th); defense third downs (118th)' } },
  { team: 'Georgia', quality: { offense_epa: { adjusted: 0.3, rank: 4 }, defense_epa: { adjusted: -0.2, rank: 5 } }, answers: { strengths: 'offense overall efficiency (EPA per play) (4th); defense overall efficiency (EPA per play) (5th)' } }] }
const accountability = { generated_at: '2026-12-03T17:00:00Z', outcomes_as_of: '2026-12-03T13:00:00Z', incumbent_baseline: { games: 259, winner_accuracy: 0.6795, brier: 0.20175 } }
const national = { history: { comparisons: { rule: 'three nearest 2016-2025 regular seasons by adjusted offense rank, defense rank and win rate', evidence: { finding: 'Similarity is descriptive context, not a forecast.' },
  teams: [{ team: 'Texas Tech', offense_rank: 36, defense_rank: 15, record: [11, 1], comparables: [{ season: 2018, team: 'Notre Dame', offense_rank: 32, defense_rank: 11, final_ap: 5 },
    { season: 2023, team: 'Florida State', offense_rank: 33, defense_rank: 9, final_ap: null }, { season: 2021, team: 'Baylor', offense_rank: 38, defense_rank: 21, final_ap: 5 }] }] } } }
const personnel = { policy: 'Descriptive context. Personnel never adjusts predictions without a study and owner approval. Unknown values are shown as unknown.',
  teams: { 'Texas Tech': { head_coach: 'continuing', roster_retention: 0.5625, starting_quarterback: null, availability: null }, Alabama: { head_coach: 'new', roster_retention: 0.61, starting_quarterback: null, availability: null } } }
const sources = { report, poll, paths, outlook, accountability, national, personnel }
const previous = { 'Texas Tech': { team: 'Texas Tech', at: '2026-11-25T00:00:00Z', rank: 4, rating: 17, wins: 10, losses: 2, cfp_field: 0.62, committee_rank: null, ap_rank: 12, completed: 0 } }

// [question, favorite, intent, teams, facts that must all appear in the answer]
const GOLDEN = [
  ['Will Texas Tech make the playoff?', null, 'playoff', ['Texas Tech'], ['Model chance to make the field 100.0%', 'Plays Utah for the Big 12 title', 'Beat Utah: 100%; lose: 100%.']],
  ["What are Texas Tech's playoff chances?", null, 'playoff', ['Texas Tech'], ['100.0%']],
  ['Can TTU still get a first round bye?', null, 'playoff', ['Texas Tech'], ['Beat Utah: 100%']],
  ['What results help BYU get in?', null, 'playoff', ['BYU'], ['Results that help: Indiana beats UCLA (0% → 100%)', '74.7%']],
  ['Is Ole Miss eliminated from the CFP?', null, 'playoff', ['Ole Miss'], ['not mathematical elimination']],
  ['Will we make the playoff?', 'Texas Tech', 'playoff', ['Texas Tech'], ['100.0%']],
  ['Can Texas Tech win the Big 12 title game?', null, 'playoff', ['Texas Tech'], ['model chance to win 42.8%']],
  ['How does Texas Tech match up with Utah?', null, 'matchup', ['Texas Tech', 'Utah'], ['Scheduled: Week 14', 'Texas Tech 43% to win', "Texas Tech's offense (36th) meets Utah's defense (20th)", 'edge in takeaways (20th vs 96th, within the uncertainty)', 'concern in red-zone touchdowns (65th vs 20th, within the uncertainty)']],
  ['Texas Tech vs Utah', null, 'matchup', ['Texas Tech', 'Utah'], ['Texas Tech 43% to win']],
  ['Would Georgia beat Texas?', null, 'matchup', ['Georgia', 'Texas'], ['Georgia 81% to win']],
  ['Who would win Texas Tech versus Georgia?', null, 'matchup', ['Texas Tech', 'Georgia'], ['Not scheduled', 'Texas Tech 16%', 'margin -12.8']],
  ['How would we do against Oregon?', 'Texas Tech', 'matchup', ['Texas Tech', 'Oregon'], ['Not scheduled', 'Texas Tech 55%', 'margin +1.7', "Oregon's defense (70th)"]],
  ['Who does Texas Tech play next?', null, 'next', ['Texas Tech'], ['Week 14 vs. Utah: 43% official win chance, projected margin -2.3.', 'Utah is 9th in model strength (12–0).']],
  ['Who do they play next?', 'Texas Tech', 'next', ['Texas Tech'], ['Week 14 vs. Utah']],
  ["What's Georgia's next game?", null, 'next', ['Georgia'], ['Week 14 vs. Texas: 81% official win chance, projected margin +10.4.']],
  ['How good is Texas Tech really?', null, 'strength', ['Texas Tech'], ['14th of 138 in model strength']],
  ['How strong is TTU?', null, 'strength', ['Texas Tech'], ['14th of 138']],
  ['Where does Texas Tech rank?', null, 'strength', ['Texas Tech'], ['14th of 138']],
  ['Is Texas Tech trending up?', null, 'momentum', ['Texas Tech'], ['Steady: the last four games are within normal variation of the season.']],
  ['Is Utah getting better lately?', null, 'momentum', ['Utah'], ['Improving: offense EPA is clearly above its season level.']],
  ['How has our recent form been?', 'Texas Tech', 'momentum', ['Texas Tech'], ['Steady']],
  ["What are Oregon's weaknesses?", null, 'weaknesses', ['Oregon'], ['Weakest units (opponent-adjusted national ranks): defense pass rush (120th); defense third downs (118th)']],
  ['Where is Texas Tech vulnerable?', null, 'weaknesses', ['Texas Tech'], ['No unit ranks in the bottom 25.']],
  ['What does Georgia do best?', null, 'strengths', ['Georgia'], ['Best units (opponent-adjusted national ranks): offense overall efficiency (EPA per play) (4th)']],
  ["What are Texas Tech's strengths?", null, 'strengths', ['Texas Tech'], ['defense running game (6th); offense explosive plays (12th)']],
  ["Is Texas Tech's record misleading?", null, 'record', ['Texas Tech'], ['record flatters this team']],
  ['Is TTU lucky?', null, 'record', ['Texas Tech'], ['9.1 wins expected']],
  ['Which past teams resemble Texas Tech?', null, 'history', ['Texas Tech'], ['2018 Notre Dame (offense 32th, defense 11th, final AP #5)', '2023 Florida State (offense 33th, defense 9th, final AP unranked)']],
  ['Has there been a historically similar team to Texas Tech?', null, 'history', ['Texas Tech'], ['most resembles']],
  ['Which past teams are similar to Oregon?', null, 'history', ['Oregon'], ['published only for the national top 25', 'nothing is estimated']],
  ["Who is Texas Tech's quarterback?", null, 'personnel', ['Texas Tech'], ['Starting quarterback: unknown (no verified official source)']],
  ['Does Alabama have a new coach?', null, 'personnel', ['Alabama'], ['Head coach: new this season', 'Roster retention: 61%']],
  ['Any injuries for Texas Tech?', null, 'personnel', ['Texas Tech'], ['Player availability: unknown (no official reports retained)']],
  ['How accurate are your predictions?', null, 'reliability', [], ['Across 259 completed games forecast before kickoff, the official model picked 68% of winners (Brier score 0.202; 0.25 is a coin flip).']],
  ['Can I trust the model?', null, 'reliability', [], ['259 completed games']],
  ['What changed since my last visit?', 'Texas Tech', 'changes', ['Texas Tech'], ['Won 30–20 vs. Oregon', 'Model rank #4 → #1', 'Committee rank unranked → #9', 'AP rank #12 → #9', 'Playoff chance 62% → 100%']],
  ["What's new with Texas Tech?", null, 'changes', ['Texas Tech'], ['Won 30–20 vs. Oregon']],
  ['Is Miami (FL) trending up?', null, 'momentum', ['Miami (FL)'], ['Not published for Miami (FL)', 'Nothing is estimated']],
  ['How good is Texas A&M?', null, 'strength', ['Texas A&M'], ['Not published for Texas A&M']],
  // A shorter name inside a longer one: the second mention is still found, in either order.
  ['How does Texas Tech match up with Texas?', 'Georgia', 'matchup', ['Texas Tech', 'Texas'], ['gives Texas Tech 34% (margin -5.3)']],
  ['How does Texas match up with Texas Tech?', 'Georgia', 'matchup', ['Texas', 'Texas Tech'], ['gives Texas 66% (margin +5.3)']],
]
const DECLINED = [
  ['Should I bet on Texas Tech against the spread?', 'Betting advice is not provided'],
  ['What channel is the Big 12 game on?', 'not in the published analytics'],
  ['Is Miami good?', 'Which school: Miami (FL) or Miami (OH)?'],
  ['Tell me a joke', 'outside the supported forms'],
  ['Will they make the playoff?', 'Name a school, or save a favorite team'],
  ['How does Texas Tech match up?', 'Name two different schools'],
]

let passed = 0
const failures = []
for (const [question, favorite, intent, teams, facts] of GOLDEN) try {
  const { parsed, result } = ask(question, schools, favorite, sources, team => previous[team])
  assert.equal(parsed.declined, null, `${question}: declined (${parsed.declined})`)
  assert.equal(parsed.intent, intent, `${question}: intent`)
  if (teams.length) assert.deepEqual([...parsed.teams], teams, `${question}: schools`)
  assert.equal(parsed.usedFavorite, !!favorite && !teams.every(t => question.includes(t)) && !/TTU/.test(question), `${question}: favorite context`)
  for (const fact of facts) assert.ok(result.answer.includes(fact), `${question}\n  expected: ${fact}\n  got: ${result.answer}`)
  assert.ok(result.uncertainty && result.freshness && result.link?.tab, `${question}: disclosures`)
  if (result.available) assert.ok(result.evidence.length > 0, `${question}: evidence`)
  else assert.match(result.answer + result.uncertainty, /Nothing is estimated|nothing is estimated|Unknown information remains unknown|Name two/, question)
  passed++
} catch (error) { failures.push(error.message) }
for (const [question, reason] of DECLINED) try {
  const { parsed, result } = ask(question, schools, null, sources, () => null)
  assert.equal(result, null, `${question}: must be declined`)
  assert.ok(parsed.declined.includes(reason), `${question}: ${parsed.declined}`)
  passed++
} catch (error) { failures.push(error.message) }
assert.deepEqual(failures, [], `${failures.length} golden question(s) failed:\n${failures.join('\n')}`)
// Every supported form shown to fans is itself answered (none declined).
for (const form of SUPPORTED_FORMS) assert.equal(parse(form, [...schools, 'Indiana'], 'Texas Tech').declined, null, form)
const categories = new Set(GOLDEN.map(g => g[2]))
for (const q of QUESTIONS) assert.ok(categories.has(q.id), `golden set covers ${q.id}`)
for (const id of ['matchup', 'history', 'personnel', 'momentum', 'weaknesses', 'strengths', 'reliability', 'playoff']) assert.ok(categories.has(id))
console.log(`analyst golden questions: ${passed}/${GOLDEN.length + DECLINED.length} exact`)

// Production data: every FBS team gets a briefing and an answer in every category.
const dir = process.argv.includes('--published') ? process.argv[process.argv.indexOf('--published') + 1] : 'web/dist'
if (existsSync(`${dir}/season-report.json`) && existsSync(`${dir}/v10-playoff-paths.json`)) {
  const load = name => existsSync(`${dir}/${name}`) ? JSON.parse(readFileSync(`${dir}/${name}`, 'utf8')) : null
  const live = { report: load('season-report.json'), poll: load('poll-snapshot.json'), paths: load('v10-playoff-paths.json'), outlook: load('v10-team-outlook.json'),
    accountability: load('v10-model-accountability.json'), national: load('v10-national.json'), personnel: load('v10-personnel.json') }
  const teams = live.report.rankings.map(r => r.team)
  let answered = 0
  for (const team of teams) {
    const b = briefing(team, live)
    assert.ok(b.headline.includes('Playoff chance'), team)
    assert.ok(snapshot(team, live), team)
    for (const q of QUESTIONS) {
      const a = answer(q.id, team, live, null, q.id === 'matchup' ? teams.find(t => t !== team) : null)
      assert.ok(a.answer && a.uncertainty && a.freshness && a.link.tab, `${team} ${q.id}`)
      if (!a.available) assert.match(a.answer + a.uncertainty, /[Nn]othing is estimated|remains unknown|No earlier visit|No upcoming game/, `${team} ${q.id}: ${a.answer}`)
      answered++
    }
  }
  console.log(`published data: ${teams.length} FBS teams briefed; ${answered} answers across ${QUESTIONS.length} categories`)
} else console.log(`published data: ${dir} not staged; production-data coverage skipped`)
console.log('ANALYST GOLDEN QUESTIONS: PASSED')
