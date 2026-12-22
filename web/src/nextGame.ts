// A team's next game across the regular season and the published postseason file (bowls and CFP), and its next
// possible playoff opponent from the official bracket. Display only: forecasts are the published ones, never recomputed.
import { useEffect, useState } from 'react'
import { loadKnowledge, postseasonFromFacts, selectedNextGame } from './knowledge'

export type PostseasonGame = { game_id: number | string; home: string; away: string; neutral_site: boolean; start_date: string | null; label: string
  completed: boolean; home_score: number | null; away_score: number | null
  // Present when the game comes from the Records Room: the structured round and the official seeds filed with it.
  round?: string | null; home_seed?: number | null; away_seed?: number | null; record?: string
  prediction?: { home_margin: number; home_win_probability: number; predicted_winner: string } }
// cfp_advancement (postseason.cfp_advancement): later-round chances for the official field with verified CFP results fixed.
export type CfpAdvancement = { results_applied: number; basis: string
  teams: Record<string, { seed: number; quarterfinal: number; semifinal: number; final: number; national_title: number; status: 'alive' | 'eliminated' }> }
export type Postseason = { season: number; retrieved_at: string; games: PostseasonGame[]; cfp_advancement?: CfpAdvancement | null
  // Set when verified CFP finals are newer than the published later-round calculation (it catches up separately).
  advancement_pending?: boolean }
export type Seed = { seed: number; team: string }
type RegularGame = { game_id: number; week: number; home: string; away: string; neutral_site?: boolean; home_margin: number; home_win_probability: number; predicted_winner: string }

export type NextGame = {
  key: string; home: string; away: string; neutral: boolean; label: string; start: string | null
  homeSeed: number | null; awaySeed: number | null; cfp: boolean
  forecast: { homeWin: number; homeMargin: number; winner: string } | null
  regular: RegularGame | null
}

/** The postseason games: from the verified Records Room generation when one is published, otherwise the published
 *  postseason file, fetched once per page like the Bowls and CFP section; null until it lists games. */
export function usePostseason(): Postseason | null {
  const [data, setData] = useState<Postseason | null>(null)
  useEffect(() => {
    let on = true
    const file = fetch(import.meta.env.BASE_URL + 'postseason-2026.json', { cache: 'no-store' })
      .then(r => (r.ok && r.headers.get('content-type')?.includes('json') ? r.json() as Promise<Postseason> : null)).catch(() => null)
    void Promise.all([loadKnowledge(), file]).then(([k, published]) => {
      if (!on) return
      const facts = k ? postseasonFromFacts(k) : null
      if (facts?.games.length) setData(withAdvancement(facts, published))
      else if (published?.games?.length) setData(published)
    }).catch(() => {})
    return () => { on = false }
  }, [])
  return data
}

/** Verified facts decide which games are final; the later-round chances are a separate calculation published in the
 *  postseason file. They are shown with the facts, and flagged as catching up when the facts hold more CFP finals than
 *  the calculation has applied (a slow or failed calculation never hides a verified score). */
export function withAdvancement(facts: Postseason, published: Postseason | null): Postseason {
  const advancement = published?.cfp_advancement
  if (!advancement) return facts
  const cfpFinals = facts.games.filter(g => g.completed && isCfp(g)).length
  return { ...facts, cfp_advancement: advancement, advancement_pending: cfpFinals > advancement.results_applied }
}

// A playoff game: the round filed in the Records Room when present; otherwise (legacy files) a playoff round in the
// label ("CFP First Round", "Rose Bowl - CFP Quarterfinal", or the provider's spelled-out "College Football Playoff
// First Round Game"), not a ranking such as "#16 CFP".
export const isCfp = (g: { label?: string | null; round?: string | null }) =>
  g.round !== undefined ? !!g.round : /\b(CFP|College Football Playoff) (First Round|Quarterfinal|Semifinal|National Championship)\b/i.test(g.label || '')
const seedOf = (seeds: Seed[] | null, team: string) => seeds?.find(s => s.team === team)?.seed ?? null
// The app's short playoff wording for the provider's spelled-out label ("College Football Playoff First Round Game" →
// "CFP First Round"), so a playoff card reads the same whichever source named the round.
export const shortCfpLabel = (label: string) => label.replace(/\bCollege Football Playoff\b/i, 'CFP').replace(/^(CFP (?:First Round|Quarterfinal|Semifinal|National Championship)) Game\b/i, '$1')

export function fromPostseason(g: PostseasonGame, seeds: Seed[] | null): NextGame {
  const filed = g.round !== undefined
  const cfp = isCfp(g)
  return { key: `post-${g.game_id}`, home: g.home, away: g.away, neutral: g.neutral_site, label: cfp ? shortCfpLabel(g.label || '') : g.label || 'Postseason', start: g.start_date,
    homeSeed: cfp ? (filed ? g.home_seed ?? null : seedOf(seeds, g.home)) : null, awaySeed: cfp ? (filed ? g.away_seed ?? null : seedOf(seeds, g.away)) : null, cfp,
    forecast: g.prediction ? { homeWin: g.prediction.home_win_probability, homeMargin: g.prediction.home_margin, winner: g.prediction.predicted_winner } : null, regular: null }
}

function fromRegular(g: RegularGame): NextGame {
  return { key: `reg-${g.game_id}`, home: g.home, away: g.away, neutral: !!g.neutral_site, label: `Week ${g.week}`, start: null, homeSeed: null, awaySeed: null, cfp: false,
    forecast: { homeWin: g.home_win_probability, homeMargin: g.home_margin, winner: g.predicted_winner }, regular: g }
}

const time = (iso: string | null) => (iso ? Date.parse(iso) : Number.POSITIVE_INFINITY)

/** The team's next game: its earliest remaining regular-season game, otherwise its earliest unplayed postseason game. */
export function nextGameFor(team: string, regular: RegularGame[], postseason: Postseason | null, seeds: Seed[] | null): NextGame | null {
  // The Records Room's shared selector decided this once at publication; every page shows the same game.
  const chosen = selectedNextGame(team)
  if (chosen === null) return null
  if (chosen) {
    const reg = chosen.season_type === 'regular' && regular.find(g => g.game_id === chosen.provider_game_id)
    if (reg) return fromRegular(reg)
    const post = (postseason?.games || []).find(g => g.record === chosen.ref)
    if (post) return fromPostseason(post, seeds)
  }
  const reg = regular.filter(g => g.home === team || g.away === team).sort((a, b) => a.week - b.week || a.game_id - b.game_id)[0]
  if (reg) return fromRegular(reg)
  const post = (postseason?.games || []).filter(g => !g.completed && (g.home === team || g.away === team)).sort((a, b) => time(a.start_date) - time(b.start_date))[0]
  return post ? fromPostseason(post, seeds) : null
}

/** Upcoming postseason games, playoff games first, then by date. */
export const upcomingPostseason = (postseason: Postseason | null, seeds: Seed[] | null) =>
  (postseason?.games || []).filter(g => !g.completed).sort((a, b) => Number(isCfp(b)) - Number(isCfp(a)) || time(a.start_date) - time(b.start_date)).map(g => fromPostseason(g, seeds))

/** The team's win probability and the published projected margin from its own side. */
export function teamForecast(game: NextGame, team: string) {
  if (!game.forecast) return null
  const home = game.home === team
  return { win: home ? game.forecast.homeWin : 1 - game.forecast.homeWin, margin: home ? game.forecast.homeMargin : -game.forecast.homeMargin, winner: game.forecast.winner }
}

/** Date and kickoff time in the reader's time zone, or a plain statement that they are not yet published. */
export function kickoff(start: string | null) {
  if (!start) return 'Date and kickoff time not yet announced'
  return new Date(start).toLocaleString(undefined, { weekday: 'short', month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit', timeZoneName: 'short' })
}

/** "No. 10 Texas Tech" with an official seed, otherwise the name. */
export const seeded = (team: string, seed: number | null) => (seed ? `No. ${seed} ${team}` : team)

// 12-team format (official_cfp_selections.format): seeds 1-4 have byes; No. 5-8 host No. 12-9, and seed s (1-4) meets the
// winner of the first-round game hosted by No. 9 - s in the quarterfinals.
/** The team's next possible playoff opponent from the official bracket, while it is still in its first-round stage. */
export function nextPlayoffOpponent(team: string, seeds: Seed[] | null, postseason: Postseason | null, short = false): string | null {
  if (seeds?.length !== 12) return null
  const seed = seedOf(seeds, team)
  if (!seed) return null
  const name = (s: number) => seeds.find(x => x.seed === s)?.team ?? `No. ${s} seed`
  const host = seed <= 4 ? 9 - seed : seed <= 8 ? seed : 17 - seed
  const firstRound = (postseason?.games || []).find(g => isCfp(g) && [g.home, g.away].includes(name(host)) && [g.home, g.away].includes(name(17 - host)))
  if (firstRound?.completed) return null
  if (seed <= 4) return short ? `Bye · QF vs. No. ${host}/${17 - host} winner` : `First-round bye. Quarterfinal opponent: the winner of No. ${host} ${name(host)} vs. No. ${17 - host} ${name(17 - host)}.`
  return short ? `Next with a win: No. ${9 - host} ${name(9 - host)}` : `With a first-round win: No. ${9 - host} ${name(9 - host)} in the quarterfinals.`
}

/** For a seed 1-4 still waiting on its first-round opponent: the two teams whose winner it meets in the quarterfinals. */
export function byeOpponents(team: string, seeds: Seed[] | null, postseason: Postseason | null) {
  const seed = seeds?.length === 12 ? seedOf(seeds, team) : null
  if (!seed || seed > 4 || !nextPlayoffOpponent(team, seeds, postseason)) return null
  const name = (s: number) => seeds!.find(x => x.seed === s)!.team
  return { seed, high: { seed: 9 - seed, team: name(9 - seed) }, low: { seed: 8 + seed, team: name(8 + seed) } }
}

/** True only when the team has lost a completed CFP game (a fact, never inferred from a simulated probability). */
export function lostCfpGame(team: string, seeds: Seed[] | null, postseason: Postseason | null) {
  if (seeds?.length !== 12) return false
  return (postseason?.games || []).some(g => g.completed && isCfp(g) && (g.home === team || g.away === team) && g.home_score != null && g.away_score != null
    && (g.home === team ? g.home_score < g.away_score : g.away_score < g.home_score))
}

/** A saved team's postseason status when it has no listed next game. Field membership comes from the official seeds,
 *  never from whether a game is listed (the postseason file may be missing or the next round not yet scheduled). */
export function postseasonStatus(team: string, seeds: Seed[] | null, postseason: Postseason | null): string | null {
  if (seeds?.length !== 12) return null
  const mine = (postseason?.games || []).filter(g => g.completed && (g.home === team || g.away === team))
  const won = (g: PostseasonGame) => g.home_score != null && g.away_score != null && (g.home === team ? g.home_score > g.away_score : g.away_score > g.home_score)
  const cfpPlayed = mine.filter(isCfp)
  const seed = seedOf(seeds, team)
  if (cfpPlayed.length) return cfpPlayed.some(g => !won(g)) ? 'Eliminated from the CFP' : 'Advanced · next CFP game not yet listed'
  if (seed && byeOpponents(team, seeds, postseason)) return 'First-round bye · CFP quarterfinal next'
  if (seed) return `No. ${seed} seed · CFP game not yet listed`
  return mine.length ? 'Postseason game completed' : 'Not in the CFP field · no bowl game listed yet'
}
