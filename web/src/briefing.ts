// V10 M9 (unit-tested): favorite-team briefings, since-last-visit changes and the Structured Football Analyst.
// Every value is read from a published file (season report, poll snapshot, v10-playoff-paths, v10-team-outlook,
// v10-model-accountability). Nothing is predicted or recalculated here; each answer names its evidence.

export type ReportLike = {
  generated_at?: string | null; retrieved_at?: string | null; data_changed_at?: string | null
  rankings: { team: string; rank: number; rating: number; wins: number; losses: number; projected_wins?: number }[]
  schedule?: { game_id: number; week: number; home: string; away: string; completed?: boolean; home_score?: number | null; away_score?: number | null }[]
  predictions?: { game_id: number; week: number; home: string; away: string; home_win_probability: number; home_margin: number; confidence?: string; neutral_site?: boolean }[]
  cfp?: { teams: { team: string; cfp_field: number; conference_title?: number; first_round_bye?: number }[] }
}
export type PollLike = { ap_top25?: { team: string; rank: number }[]; cfp_top25?: { team: string; rank: number }[]; cfp_published_at?: string } | null
type Chances = { cfp_field: number; first_round_bye: number }
export type PathsLike = { generated_at?: string; status: string; teams: { team: string; cfp_field: number; conference_path: { status: string; statement: string }
  cfp_path: { status: string; statement: string }; own_games: { game: string; opponent: string; win: Chances; loss: Chances }[]
  other_results: { helps: string; measure: string; if_helps: number; if_hurts: number }[] }[] } | null
export type OutlookLike = { generated_at?: string; teams: { team: string; answers: Record<string, string> }[] } | null
export type AccountabilityLike = { generated_at?: string; outcomes_as_of?: string; incumbent_baseline?: { games: number; winner_accuracy: number; brier: number; expected_calibration_error?: number } } | null
export type Sources = { report: ReportLike; poll?: PollLike; paths?: PathsLike; outlook?: OutlookLike; accountability?: AccountabilityLike }

export type Snapshot = { team: string; at: string; rank: number | null; rating: number | null; wins: number; losses: number
  cfp_field: number | null; committee_rank: number | null; ap_rank: number | null; completed: number }
export type Change = { kind: 'result' | 'rank' | 'cfp' | 'committee' | 'ap'; text: string }
export type Evidence = { source: string; field: string; value: string }
export type Link = { label: string; tab: 'profile' | 'cfp' | 'predictions' | 'validation' }
export type Answer = { question: QuestionId; team: string; answer: string; evidence: Evidence[]; uncertainty: string; freshness: string; link: Link; available: boolean }
export type QuestionId = 'playoff' | 'next' | 'record' | 'strength' | 'changes' | 'reliability'

export const QUESTIONS: { id: QuestionId; label: string }[] = [
  { id: 'playoff', label: 'What Are the Playoff Chances, and What Would Change Them?' },
  { id: 'next', label: 'What Happens in the Next Game?' },
  { id: 'record', label: 'Is the Record Misleading?' },
  { id: 'strength', label: 'How Good Is This Team Really?' },
  { id: 'changes', label: 'What Changed Since My Last Visit?' },
  { id: 'reliability', label: 'How Reliable Are These Forecasts?' },
]

export const pct = (x: number | null | undefined) => typeof x === 'number' ? `${(x * 100).toFixed(x > 0 && x < 0.01 ? 1 : 0)}%` : 'unavailable'
const date = (iso?: string | null) => iso ? new Date(iso).toLocaleString(undefined, { month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit', timeZone: 'UTC', timeZoneName: 'short' }) : 'unknown'
const rankIn = (rows: { team: string; rank: number }[] | undefined, team: string) => rows?.find(r => r.team === team)?.rank ?? null
const completedGames = (report: ReportLike, team: string) => (report.schedule ?? [])
  .filter(g => g.completed && (g.home === team || g.away === team) && g.home_score != null && g.away_score != null)
  .sort((a, b) => a.week - b.week)

export function snapshot(team: string, s: Sources): Snapshot | null {
  const row = s.report.rankings.find(r => r.team === team)
  if (!row) return null
  return { team, at: s.report.generated_at ?? s.report.retrieved_at ?? '', rank: row.rank, rating: row.rating, wins: row.wins, losses: row.losses,
    cfp_field: s.report.cfp?.teams.find(t => t.team === team)?.cfp_field ?? null,
    committee_rank: rankIn(s.poll?.cfp_top25, team), ap_rank: rankIn(s.poll?.ap_top25, team), completed: completedGames(s.report, team).length }
}

const move = (label: string, before: number | null, after: number | null) => before === after ? null
  : `${label} ${before == null ? 'unranked' : `#${before}`} → ${after == null ? 'unranked' : `#${after}`}`

/** Changes between the snapshot saved at the previous visit and now. Empty when nothing changed or no baseline. */
export function changesSince(previous: Snapshot | null | undefined, current: Snapshot | null, report: ReportLike): Change[] {
  if (!previous || !current || previous.team !== current.team) return []
  const out: Change[] = []
  for (const g of completedGames(report, current.team).slice(previous.completed)) {
    const home = g.home === current.team, us = home ? g.home_score! : g.away_score!, them = home ? g.away_score! : g.home_score!
    out.push({ kind: 'result', text: `${us > them ? 'Won' : 'Lost'} ${us}–${them} ${home ? 'vs.' : 'at'} ${home ? g.away : g.home}` })
  }
  const r = move('Model rank', previous.rank, current.rank); if (r) out.push({ kind: 'rank', text: r })
  const c = move('Committee rank', previous.committee_rank, current.committee_rank); if (c) out.push({ kind: 'committee', text: c })
  const a = move('AP rank', previous.ap_rank, current.ap_rank); if (a) out.push({ kind: 'ap', text: a })
  if (previous.cfp_field != null && current.cfp_field != null && Math.abs(previous.cfp_field - current.cfp_field) >= 0.01)
    out.push({ kind: 'cfp', text: `Playoff chance ${pct(previous.cfp_field)} → ${pct(current.cfp_field)}` })
  return out
}

export function freshness(s: Sources): string {
  return `Report checked ${date(s.report.retrieved_at)}; football data last changed ${date(s.report.data_changed_at)}.`
}

/** One compact briefing per saved team for Home. Record, model rank and the next game already appear in the My Teams
 * row, so the briefing adds only the committee rank, playoff chance and what would change it. */
export function briefing(team: string, s: Sources): { headline: string; path: string | null } {
  const path = s.paths?.teams.find(t => t.team === team)
  const committee = rankIn(s.poll?.cfp_top25, team)
  const chance = s.report.cfp?.teams.find(t => t.team === team)?.cfp_field
  const own = path?.own_games[0]
  const helps = path?.other_results.find(o => o.measure === 'cfp_field')
  return {
    headline: `${committee ? `Committee #${committee}` : 'Not in the committee Top 25'} · Playoff chance ${pct(chance)}`,
    path: own ? `${own.game}: a win means ${pct(own.win.cfp_field)} to make the field, a loss ${pct(own.loss.cfp_field)}.`
      : helps ? `Result that helps most: ${helps.helps} (${pct(helps.if_hurts)} → ${pct(helps.if_helps)}).`
      : path ? path.cfp_path.status === 'undecided' ? null : path.cfp_path.statement : null,
  }
}

function nextGame(team: string, report: ReportLike) {
  const g = (report.predictions ?? []).filter(p => p.home === team || p.away === team).sort((a, b) => a.week - b.week)[0]
  if (!g) return null
  const home = g.home === team
  return { label: `Week ${g.week} ${home || g.neutral_site ? 'vs.' : 'at'} ${home ? g.away : g.home}`,
    p: home ? g.home_win_probability : 1 - g.home_win_probability, margin: home ? g.home_margin : -g.home_margin, confidence: g.confidence ?? 'unrated', game: g }
}

const unavailable = (question: QuestionId, team: string, s: Sources, source: string, link: Link): Answer => ({
  question, team, available: false, answer: `Not published for ${team} right now (${source} has no entry). Nothing is estimated in its place.`,
  evidence: [], uncertainty: 'Unknown information remains unknown.', freshness: freshness(s), link })

/** The Structured Football Analyst: a fixed question set answered only from published evidence. */
export function answer(question: QuestionId, team: string, s: Sources, previous?: Snapshot | null): Answer {
  const row = s.report.rankings.find(r => r.team === team)
  const fresh = freshness(s)
  if (question === 'playoff') {
    const link: Link = { label: 'Open Championship & Playoff Paths', tab: 'cfp' }
    const p = s.paths?.teams.find(t => t.team === team)
    if (!p) return unavailable(question, team, s, 'v10-playoff-paths.json', link)
    const own = p.own_games.map(g => `Beat ${g.opponent}: ${pct(g.win.cfp_field)}; lose: ${pct(g.loss.cfp_field)}.`).join(' ')
    const helps = p.other_results.filter(o => o.measure === 'cfp_field').slice(0, 2).map(o => `${o.helps} (${pct(o.if_hurts)} → ${pct(o.if_helps)})`).join('; ')
    return { question, team, available: true, link, freshness: `${fresh} Paths built ${date(s.paths?.generated_at)}.`,
      answer: `${p.cfp_path.statement} ${p.conference_path.statement}${own ? ` ${own}` : ''}${helps ? ` Results that help: ${helps}.` : ''}`,
      evidence: [{ source: 'v10-playoff-paths.json', field: 'cfp_path.status', value: p.cfp_path.status },
        { source: 'season-report.json', field: 'cfp.teams.cfp_field', value: pct(p.cfp_field) },
        { source: 'v10-playoff-paths.json', field: 'conference_path.status', value: p.conference_path.status }],
      uncertainty: s.paths?.status === 'official' ? 'Official selections: no uncertainty about the field.'
        : "Simulated chances; the committee's ranking is not modeled, and a simulated 0% is not elimination." }
  }
  if (question === 'next') {
    const link: Link = { label: 'Open Game Predictions', tab: 'predictions' }
    const n = nextGame(team, s.report)
    if (!n) return { ...unavailable(question, team, s, 'season-report.json predictions', link), answer: `No upcoming game for ${team} is in the published schedule.` }
    // The outlook restates the official chance first; keep only its matchup detail.
    const outlook = s.outlook?.teams.find(t => t.team === team)?.answers?.next_matchup?.replace(/^[^.]*official win chance\.\s*/, '')
    return { question, team, available: true, link, freshness: fresh,
      answer: `${n.label}: ${pct(n.p)} official win chance, projected margin ${n.margin > 0 ? '+' : ''}${n.margin.toFixed(1)}.${outlook ? ` ${outlook}` : ''}`,
      evidence: [{ source: 'season-report.json', field: 'predictions.home_win_probability', value: pct(n.p) },
        { source: 'season-report.json', field: 'predictions.confidence', value: n.confidence }],
      uncertainty: `${n.p >= 0.5 ? `A ${pct(n.p)} favorite would still lose about ${Math.round((1 - n.p) * 100)}` : `A ${pct(n.p)} underdog would still win about ${Math.round(n.p * 100)}`} of 100 such games. Unit matchup edges carry their own ranges.` }
  }
  if (question === 'record' || question === 'strength') {
    const link: Link = { label: 'Open Team Profile', tab: 'profile' }
    const a = s.outlook?.teams.find(t => t.team === team)?.answers
    const text = a?.[question === 'record' ? 'record' : 'how_good']
    if (!text) return unavailable(question, team, s, 'v10-team-outlook.json', link)
    return { question, team, available: true, link, freshness: `${fresh} Outlook built ${date(s.outlook?.generated_at)}.`, answer: text,
      evidence: [{ source: 'v10-team-outlook.json', field: `answers.${question === 'record' ? 'record' : 'how_good'}`, value: 'published answer' },
        ...(row ? [{ source: 'season-report.json', field: 'rankings.rating', value: row.rating.toFixed(1) }] : [])],
      uncertainty: question === 'record' ? 'Points-based and pregame expectations are descriptive; they do not predict future results.'
        : 'Unit ranks are opponent-adjusted estimates with sampling error; nearby ranks are not clearly different.' }
  }
  if (question === 'changes') {
    const link: Link = { label: 'Open Team Profile', tab: 'profile' }
    const changes = changesSince(previous, snapshot(team, s), s.report)
    return { question, team, available: !!previous, link, freshness: fresh,
      answer: !previous ? `No earlier visit is saved in this browser for ${team}; changes appear from your next visit.`
        : changes.length ? changes.map(c => c.text).join('. ') + '.' : `Nothing has changed for ${team} since your last visit.`,
      evidence: previous ? [{ source: 'this browser', field: 'last visit', value: date(previous.at) }] : [],
      uncertainty: 'Compared with the published report you last saw; nothing is reconstructed between visits.' }
  }
  const link: Link = { label: 'Open Model Validation', tab: 'validation' }
  const b = s.accountability?.incumbent_baseline
  if (!b) return unavailable(question, team, s, 'v10-model-accountability.json', link)
  return { question, team, available: true, link, freshness: `Scored through ${date(s.accountability?.outcomes_as_of)}.`,
    answer: `Across ${b.games} completed games forecast before kickoff, the official model picked ${pct(b.winner_accuracy)} of winners (Brier score ${b.brier.toFixed(3)}; 0.25 is a coin flip).`,
    evidence: [{ source: 'v10-model-accountability.json', field: 'incumbent_baseline.games', value: String(b.games) },
      { source: 'v10-model-accountability.json', field: 'incumbent_baseline.brier', value: b.brier.toFixed(3) }],
    uncertainty: 'Only forecasts archived before kickoff are scored; earlier weeks without an archive are excluded, not estimated.' }
}
