// Any-two-schools matchup analysis (pure; unit-tested). Combines what the application already publishes into one
// explanation: the incumbent's current-ratings outcome (winner, margin, probability), the phase-by-phase unit edges from
// v8-team-stats.json (v8Stats.matchupEdges), and independently reviewed research findings. It explains; it never
// changes a forecast, adds an expected score or turns a description into an adjustment. Unknowns are stated, not filled.

export type Outcome = { winner: string; margin: number; homeProbability: number; confidence: string }
export type UnitEdge = { metric: string; label: string; offense: string; defense: string; size: number; favours: string }
export type Finding = { id: string; headline: string; teams: string[]; scope: string; categories: string[] }
export type AnalysisInput = {
  home: string; away: string; neutral: boolean; outcome: Outcome; edges: UnitEdge[] | null
  games: Record<string, number | null | undefined>; findings: Finding[]
}
export type DecisiveMatchup = { metric: string; unit: 'offense' | 'defense'; title: string; favours: string; strength: 'Clear' | 'Modest'; text: string }
export type Analysis = {
  headline: string; summary: string; howItUnfolds: string[]; decisive: DecisiveMatchup[]; upsetPath: string
  uncertainty: string[]; research: { teamSpecific: Finding[]; leagueWide: Finding[] }; unknowns: string[]
}

// What each measured phase means on the field, for an offense that wins it and a defense that wins it.
const PHASE: Record<string, { offense: string; defense: string; title: string; area: string }> = {
  epa: { area: 'down-to-down efficiency', title: 'Down-to-down efficiency', offense: 'gaining more value per play than this defense usually allows', defense: 'holding this offense below its usual value per play' },
  sr: { area: 'staying on schedule', title: 'Staying on schedule', offense: 'staying ahead of the chains', defense: 'putting this offense behind the chains' },
  rush_sr: { area: 'the running game', title: 'Running game', offense: 'running the ball successfully', defense: 'stopping the run' },
  rush_expl: { area: 'long runs', title: 'Long runs', offense: 'breaking long runs', defense: 'preventing long runs' },
  pass_sr: { area: 'the passing game', title: 'Passing game', offense: 'completing efficient passes', defense: 'disrupting the passing game' },
  pass_expl: { area: 'big pass plays', title: 'Big pass plays', offense: 'hitting big pass plays', defense: 'taking away big pass plays' },
  expl: { area: 'explosive plays', title: 'Explosive plays', offense: 'creating explosive plays', defense: 'limiting explosive plays' },
  sack: { area: 'the pass-rush battle', title: 'Pass protection vs. pass rush', offense: 'protecting the quarterback', defense: 'pressuring the quarterback into sacks' },
  third: { area: 'third downs', title: 'Third downs', offense: 'converting third downs', defense: 'getting off the field on third down' },
  rz_td: { area: 'the red zone', title: 'Red-zone finishing', offense: 'finishing red-zone trips with touchdowns', defense: 'holding red-zone trips to field goals' },
  ppd: { area: 'scoring per possession', title: 'Scoring per possession', offense: 'scoring on its possessions', defense: 'limiting points per possession' },
}

const pct = (p: number) => `${Math.round(100 * p)}%`
const exact = (p: number) => `${(100 * p).toFixed(1)}%`  // as the Compare result shows it
const points = (m: number) => { const r = Math.round(Math.abs(m)); return `${r} point${r === 1 ? '' : 's'}` }
const unitOf = (e: UnitEdge) => (e.size >= 0 ? 'offense' : 'defense') as 'offense' | 'defense'
const strengthOf = (e: UnitEdge): 'Clear' | 'Modest' => (Math.abs(e.size) >= 1 ? 'Clear' : 'Modest')

/** Notable edges (at least half a national standard deviation), largest first, one per phase and side. */
// Overall measures restate the specific phases; they are named only when no specific phase stands out.
const SUMMARY = new Set(['epa', 'sr', 'ppd'])

export function notable(edges: UnitEdge[], limit = 4): UnitEdge[] {
  const seen = new Set<string>(), out: UnitEdge[] = []
  const candidates = edges.filter(e => Math.abs(e.size) >= 0.5 && PHASE[e.metric])
  const specific = candidates.filter(e => !SUMMARY.has(e.metric))
  for (const e of (specific.length ? specific : candidates).sort((a, b) => Math.abs(b.size) - Math.abs(a.size))) {
    const key = `${e.favours}|${unitOf(e)}|${e.metric}`
    if (seen.has(key)) continue
    seen.add(key); out.push(e)
    if (out.length === limit) break
  }
  return out
}

const action = (e: UnitEdge, opponent: string) => unitOf(e) === 'offense'
  ? PHASE[e.metric].offense.replace('this defense', `${opponent}'s defense`)
  : PHASE[e.metric].defense.replace('this offense', `${opponent}'s offense`)

export function describe(e: UnitEdge): DecisiveMatchup {
  const phase = PHASE[e.metric], unit = unitOf(e)
  const act = unit === 'offense' ? action(e, e.defense) : action(e, e.offense)
  const text = unit === 'offense'
    ? `${e.offense}'s offense against ${e.defense}'s defense: ${e.offense} projects to be better at ${act}.`
    : `${e.defense}'s defense against ${e.offense}'s offense: ${e.defense} projects to be better at ${act}.`
  return { metric: e.metric, unit, title: phase.title, favours: e.favours, strength: strengthOf(e), text }
}

const phaseList = (items: string[]) => items.length <= 1 ? items.join('') : `${items.slice(0, -1).join(', ')} and ${items[items.length - 1]}`

/** "on offense by running the ball successfully, and on defense by stopping the run" */
function plan(edges: UnitEdge[], opponent: string) {
  const parts: string[] = []
  for (const unit of ['offense', 'defense'] as const) {
    const acts = edges.filter(e => unitOf(e) === unit).map(e => action(e, opponent))
    if (acts.length) parts.push(`on ${unit} by ${phaseList(acts)}`)
  }
  return parts.join(', and ')
}

export function analyse(input: AnalysisInput): Analysis {
  const { home, away, outcome, neutral } = input
  const winner = outcome.winner, loser = winner === home ? away : home
  const p = winner === home ? outcome.homeProbability : 1 - outcome.homeProbability
  const site = neutral ? 'on a neutral field' : `at ${home}`
  const headline = `${winner} by about ${points(outcome.margin)} (${exact(p)} win chance, ${outcome.confidence.toLowerCase()})`
  const summary = outcome.confidence === 'Toss-up'
    ? `${site[0].toUpperCase() + site.slice(1)}, the model sees this as close to even, with ${winner} only fractionally ahead on current ratings.`
    : `${site[0].toUpperCase() + site.slice(1)}, the model favors ${winner} on current ratings. The matchups below explain how that edge would most likely show up on the field.`

  const edges = input.edges ?? []
  const top = notable(edges)
  const forWinner = notable(edges.filter(e => e.favours === winner), 3)
  const forLoser = notable(edges.filter(e => e.favours === loser), 3)

  const howItUnfolds: string[] = []
  if (!input.edges) howItUnfolds.push('Unit-level play data is not available for both schools, so this explanation is limited to the overall ratings.')
  else if (forWinner.length) howItUnfolds.push(`${winner} most likely wins ${plan(forWinner, loser)}.`)
  else howItUnfolds.push(`${winner} has no single unit edge large enough to call decisive; its advantage comes from being slightly better across many phases and over a full schedule.`)
  if (input.edges && forLoser.length) howItUnfolds.push(`${loser} can keep it competitive ${plan(forLoser, winner)}.`)

  // When the unit edges lean the other way from the ratings, say so rather than hide it.
  const lean = (team: string) => notable(edges.filter(e => e.favours === team), 6).reduce((s, e) => s + Math.abs(e.size), 0)
  const uncertainty: string[] = []
  if (input.edges && lean(loser) > lean(winner) * 1.25 && lean(loser) - lean(winner) >= 1) {
    uncertainty.push(`The phase-by-phase matchups lean toward ${loser}, even though the overall ratings favor ${winner}. Ratings cover every game and schedule strength, so the projection stands, but this is a reason for less confidence.`)
  }
  if (p < 0.65) uncertainty.push(`${loser} wins this game in roughly ${pct(1 - p)} of cases at the current ratings; a result either way would not be surprising.`)
  else uncertainty.push(`Even at ${exact(p)}, ${loser} is expected to win about ${Math.max(1, Math.round(10 * (1 - p)))} time${Math.round(10 * (1 - p)) > 1 ? 's' : ''} in 10.`)
  const small = [home, away].filter(t => (input.games[t] ?? 0) > 0 && (input.games[t] ?? 0) < 6)
  if (small.length) uncertainty.push(`${phaseList(small)} ${small.length > 1 ? 'have' : 'has'} fewer than six games of play data, so the unit measures are less settled.`)

  const upsetPath = forLoser.length
    ? `For ${loser} to win, its clearest edge has to decide the game: ${action(forLoser[0], winner)}${forWinner.length ? `, while limiting ${winner}'s advantage in ${PHASE[forWinner[0].metric].area}` : ''}.`
    : `${loser} has no notable unit edge here. An upset would most likely come from what season measures capture poorly: turnovers, special teams, or an unusual game plan.`

  const teamSpecific = input.findings.filter(f => f.teams.includes(home) || f.teams.includes(away))
  const leagueWide = input.findings.filter(f => !teamSpecific.includes(f))
  const unknowns = [
    'Injuries, availability and depth-chart changes are not inferred.',
    'Weather, travel and game-specific plans are not modeled.',
    'The margin is the incumbent model\'s current-ratings calculation, not a published game forecast or an expected final score.',
  ]
  return { headline, summary, howItUnfolds: howItUnfolds.filter(Boolean), decisive: top.map(describe), upsetPath, uncertainty, research: { teamSpecific, leagueWide }, unknowns }
}
