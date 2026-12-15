// Any-two-schools matchup analysis: built from the real published unit data and the incumbent's current-ratings
// calculation, it explains without changing the outcome, states uncertainty and unknowns, and never invents edges.
import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import vm from 'node:vm'
import ts from 'typescript'
const load = async file => {
  const m = { exports: {} }
  vm.runInNewContext(ts.transpileModule(await readFile(file, 'utf8'), { compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 } }).outputText, { exports: m.exports, Math, Number, Object, String, Set, Array })
  return m.exports
}
const a = await load('web/src/matchupAnalysis.ts'), v8 = await load('web/src/v8Stats.ts'), hyp = await load('web/src/hypothetical.ts')
const stats = JSON.parse(await readFile('web/public/v8-team-stats.json', 'utf8'))
const report = JSON.parse(await readFile('web/public/season-report.json', 'utf8'))
const rated = Object.fromEntries(report.rankings.map(t => [t.team, t]))
const results = []
const check = (name, fn) => { fn(); results.push(name) }

function build(home, away, neutral = false, findings = []) {
  const outcome = hyp.hypothetical(rated[home], rated[away], neutral, report.model_metadata?.prediction_scale, report.model_metadata?.home_field_advantage)
  const edges = stats.teams[home] && stats.teams[away] ? v8.matchupEdges(stats, home, away) : null
  return { outcome, result: a.analyse({ home, away, neutral, outcome, edges, findings, games: { [home]: stats.teams[home]?.games_with_play_data, [away]: stats.teams[away]?.games_with_play_data } }) }
}
const teams = Object.keys(stats.teams).filter(t => rated[t]).sort((x, y) => rated[y].rating - rated[x].rating)

check('the outcome is the incumbent calculation, unchanged', () => {
  const [home, away] = [teams[0], teams[40]]
  const { outcome, result } = build(home, away)
  assert.ok(result.headline.startsWith(`${outcome.winner} by about ${Math.round(Math.abs(outcome.margin))} point`))
  const p = outcome.winner === home ? outcome.homeProbability : 1 - outcome.homeProbability
  assert.ok(result.headline.includes(`${(100 * p).toFixed(1)}% win chance`))
  assert.ok(!/final score|expected score of|\d+-\d+/.test(result.headline + result.summary), 'no expected final score is introduced')
})

check('every decisive matchup is a real notable edge from the published data', () => {
  for (const [home, away] of [[teams[0], teams[1]], [teams[5], teams[60]], [teams[20], teams[21]], [teams[100], teams[3]]]) {
    const { result } = build(home, away, true)
    const edges = v8.matchupEdges(stats, home, away)
    assert.ok(result.decisive.length <= 4)
    for (const d of result.decisive) {
      const match = edges.find(e => e.metric === d.metric && e.favours === d.favours && (e.size >= 0 ? 'offense' : 'defense') === d.unit && Math.abs(e.size) >= 0.5)
      assert.ok(match, `${d.metric} for ${d.favours} is backed by a published edge`)
      assert.equal(d.strength, Math.abs(match.size) >= 1 ? 'Clear' : 'Modest')
      assert.ok(d.text.includes(home) && d.text.includes(away))
    }
  }
})

check('how it unfolds names the favorite, and the upset path names the underdog', () => {
  const { outcome, result } = build(teams[2], teams[70])
  const loser = outcome.winner === teams[2] ? teams[70] : teams[2]
  assert.ok(result.howItUnfolds[0].startsWith(outcome.winner))
  assert.ok(result.upsetPath.startsWith(`For ${loser} to win`) || result.upsetPath.startsWith(`${loser} has no notable unit edge`))
})

check('uncertainty is always stated, more strongly for close games', () => {
  const close = build(teams[10], teams[11], true).result.uncertainty.join(' ')
  assert.match(close, /would not be surprising|time.? in 10/)
  for (const [h, w] of [[teams[0], teams[120]], [teams[30], teams[31]]]) assert.ok(build(h, w).result.uncertainty.length >= 1)
})

check('no unit data: explanation is limited to the ratings and says so', () => {
  const r = a.analyse({ home: 'A', away: 'B', neutral: true, outcome: { winner: 'A', margin: 4.2, homeProbability: 0.62, confidence: 'Lean' }, edges: null, findings: [], games: {} })
  assert.equal(r.decisive.length, 0)
  assert.match(r.howItUnfolds[0], /not available for both schools/)
  assert.match(r.upsetPath, /no notable unit edge/)
  assert.equal(r.headline, 'A by about 4 points (62.0% win chance, lean)')
})

check('a matchup that leans against the ratings favorite is disclosed, not hidden', () => {
  const edges = [
    { metric: 'rush_sr', label: 'Rushing success rate', offense: 'B', defense: 'A', size: 1.4, favours: 'B' },
    { metric: 'pass_sr', label: 'Passing success rate', offense: 'B', defense: 'A', size: 1.1, favours: 'B' },
    { metric: 'sack', label: 'Sack rate', offense: 'A', defense: 'B', size: -0.9, favours: 'B' },
    { metric: 'third', label: 'Third-down rate', offense: 'A', defense: 'B', size: 0.6, favours: 'A' },
  ]
  const r = a.analyse({ home: 'A', away: 'B', neutral: false, outcome: { winner: 'A', margin: 2, homeProbability: 0.56, confidence: 'Lean' }, edges, findings: [], games: { A: 4, B: 12 } })
  assert.match(r.uncertainty[0], /lean toward B, even though the overall ratings favor A/)
  assert.match(r.uncertainty.join(' '), /A has fewer than six games of play data/)
  assert.equal(r.decisive[0].metric, 'rush_sr')
  assert.match(r.howItUnfolds[0], /^A most likely wins on offense by converting third downs\.$/)
  assert.match(r.howItUnfolds[1], /^B can keep it competitive on offense by running the ball successfully and completing efficient passes, and on defense by pressuring the quarterback into sacks\.$/)
  assert.equal(r.upsetPath, "For B to win, its clearest edge has to decide the game: running the ball successfully, while limiting A's advantage in third downs.")
})

check('overall measures give way to specific phases, unless nothing specific stands out', () => {
  const e = (metric, size) => ({ metric, label: metric, offense: 'A', defense: 'B', size, favours: size >= 0 ? 'A' : 'B' })
  assert.equal(a.notable([e('epa', 2), e('ppd', 1.8), e('third', 0.7), e('rush_sr', 0.9)]).map(x => x.metric).join(), 'rush_sr,third')
  assert.equal(a.notable([e('epa', 2), e('ppd', 0.6), e('third', 0.2)]).map(x => x.metric).join(), 'epa,ppd')
  assert.equal(a.describe(e('third', 0.7)).text, "A's offense against B's defense: A projects to be better at converting third downs.")
})

check('reviewed findings split into school-specific and league-wide; unknowns always listed', () => {
  const findings = [{ id: '1', headline: 'x', teams: [teams[0]], scope: 'team', categories: ['coaching'] }, { id: '2', headline: 'y', teams: [], scope: 'league', categories: ['identity'] }]
  const r = build(teams[0], teams[9], false, findings).result
  assert.deepEqual(r.research.teamSpecific.map(f => f.id), ['1'])
  assert.deepEqual(r.research.leagueWide.map(f => f.id), ['2'])
  assert.equal(r.unknowns.length, 3)
  assert.match(r.unknowns.join(' '), /Injuries.*not inferred/)
})

check('every rated FBS pair in a broad sample produces a complete explanation', () => {
  let n = 0
  for (let i = 0; i < teams.length; i += 7) for (let j = 3; j < teams.length; j += 11) {
    if (i === j) continue
    const r = build(teams[i], teams[j], (i + j) % 2 === 0).result
    assert.ok(r.headline && r.summary && r.howItUnfolds.length >= 1 && r.upsetPath && r.uncertainty.length >= 1)
    assert.ok(![r.summary, ...r.howItUnfolds, r.upsetPath, ...r.uncertainty].some(s => /undefined|NaN|\s{2}/.test(s)), `${teams[i]} vs ${teams[j]}`)
    n++
  }
  assert.ok(n > 150)
})

console.log(`matchup analysis: ${results.length} checks passed`)
