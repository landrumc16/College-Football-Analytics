// The Team page's next-game card: the same next game, official seeds, kickoff and published forecast as Home (nextGame.ts),
// plus the Standard and Momentum projections already published for that game (dual-projections.json). Display only.
import { useDualProjections } from './ModelProjections'
import { pct, points, type GameProjection } from './modelProjections'
import { byeOpponents, kickoff, nextGameFor, nextPlayoffOpponent, postseasonStatus, seeded, teamForecast, type NextGame, type Postseason, type Seed } from './nextGame'
import './team-next-game.css'

type RegularGame = Parameters<typeof nextGameFor>[1][number]

export const roundLabel = (game: NextGame) => game.regular ? game.label : game.label.split(' · ')[0].replace(/\s*\(official\)/i, '')

/** Where the game is played, from published facts only: CFP first-round games are on the higher seed's campus. */
export function gameLocation(game: NextGame) {
  if (!game.neutral) return `${game.home} home field${game.cfp ? ' (first-round games are played at the higher seed)' : ''}`
  const detail = game.cfp ? '' : game.label.split(' · ').slice(1).join(' · ').replace(/\s*\([^)]*\)\s*$/, '')
  return detail ? `Neutral site · ${detail}` : 'Neutral site'
}

/** One model's predicted score and the team's win probability, from the team's side. */
export function modelLine(p: GameProjection, game: { home: string; away: string }, team: string) {
  const home = game.home === team
  const mine = home ? p.home_points : p.away_points, theirs = home ? p.away_points : p.home_points
  const opponent = home ? game.away : game.home
  return { score: `${team} ${points(mine)}, ${opponent} ${points(theirs)}`, win: home ? p.home_win_probability : 1 - p.home_win_probability }
}

export default function TeamNextGame({ team, rank, regular, postseason, seeds, onMatchup, onPaths }: {
  team: string; rank: (team: string) => number | undefined; regular: RegularGame[]; postseason: Postseason | null; seeds: Seed[] | null
  onMatchup: (home: string, away: string, neutral: boolean) => void; onPaths: (team: string) => void
}) {
  const { data } = useDualProjections()
  const game = nextGameFor(team, regular, postseason, seeds)
  const bye = !game ? byeOpponents(team, seeds, postseason) : null
  const paths = seeds?.some(s => s.team === team) ? <button type="button" className="tng-link" onClick={() => onPaths(team)}>Championship &amp; Playoff Paths</button> : null
  if (!game) {
    const status = postseasonStatus(team, seeds, postseason) ?? 'No remaining scheduled games'
    return <section className="team-next-game" aria-labelledby="tng-title">
      <p className="tng-kicker" id="tng-title">{bye ? 'NEXT GAME · CFP QUARTERFINAL' : 'NEXT GAME'}</p>
      {bye ? <>
        <h4 className="tng-matchup">{seeded(team, bye.seed)} <small>vs.</small> Winner of No. {bye.high.seed} {bye.high.team} / No. {bye.low.seed} {bye.low.team}</h4>
        <p className="tng-meta">First-round bye · Neutral site · Date, kickoff and TV network TBA</p>
        <p className="tng-note">The quarterfinal forecast is published once the opponent is known.</p>
      </> : <p className="tng-status">{status}</p>}
      {paths && <div className="tng-actions">{paths}</div>}
    </section>
  }
  const mine = teamForecast(game, team)
  const projected = data?.postseason_games?.find(g => !game.regular && `post-${g.game_id}` === game.key && g.home === game.home && g.away === game.away)
    ?? (game.regular ? data?.games.find(g => g.game_id === game.regular!.game_id && g.home === game.home && g.away === game.away) : undefined)
  const name = (t: string, seed: number | null) => seed ? seeded(t, seed) : `${rank(t) ? `#${rank(t)} ` : ''}${t}`
  const next = nextPlayoffOpponent(team, seeds, postseason)
  return <section className="team-next-game" aria-labelledby="tng-title">
    <p className="tng-kicker" id="tng-title">NEXT GAME · {roundLabel(game).toUpperCase()}</p>
    <h4 className="tng-matchup">{name(game.away, game.awaySeed)} <small>{game.neutral ? 'vs.' : 'at'}</small> {name(game.home, game.homeSeed)}</h4>
    <p className="tng-meta">{gameLocation(game)}</p>
    <p className="tng-meta">{game.start ? kickoff(game.start) : 'Date and kickoff time TBA'} · TV network TBA</p>
    <dl className="tng-models">
      <div><dt>Official</dt><dd>{mine ? <><b>{pct(mine.win)}</b> {team} win probability · {Math.abs(mine.margin).toFixed(1)}-point projected {mine.margin >= 0 ? 'win' : 'loss'}</> : 'No published forecast'}</dd></div>
      {(['standard', 'momentum'] as const).map(k => { const line = projected ? modelLine(projected[k], game, team) : null
        return <div key={k}><dt>{k === 'standard' ? 'Standard' : 'Momentum'}</dt><dd>{line ? <><b>{pct(line.win)}</b> {line.score}</> : 'Projection unavailable'}</dd></div> })}
    </dl>
    {next && <p className="tng-note">{next}</p>}
    <div className="tng-actions"><button type="button" className="tng-link" onClick={() => onMatchup(game.home, game.away, game.neutral)}>Detailed Matchup Analysis</button>{paths}</div>
    <p className="tng-fine">Official is the published forecast; Standard and Momentum are the preview models' projected scores. Team logos are not published in the app's data.</p>
  </section>
}
