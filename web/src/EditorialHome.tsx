import { titleCase } from './titleCase'
import { IntelligenceBrief } from './Intelligence'
import { HomeResearch } from './ResearchNotes'
import type { ReactNode } from 'react'
import { primaryDestinations } from './Navigation'
import { useReportCards } from './ProgramReportCard'
import './editorial-home.css'
import { byeOpponents, kickoff, nextGameFor, nextPlayoffOpponent, postseasonStatus, seeded, teamForecast, upcomingPostseason, type NextGame, type Postseason } from './nextGame'
import { scoresCheckedAt, statisticsCheckedAt } from './dataFreshness'

type Team = { team: string; rank: number; wins: number; losses: number }
type Game = { game_id: number; week: number; home: string; away: string; predicted_winner: string; home_win_probability: number; home_margin: number }
type HomeReport = {
  season: number; retrieved_at?: string | null; rankings: Team[];
  projected_bracket?: { seeds: { seed: number; team: string }[] };
  official_cfp_selections?: { seeds: { seed: number; team: string }[] };
  cfp?: { teams: { team: string; cfp_field: number }[] };
}
const percent = (value: number) => `${(100 * value).toFixed(1)}%`

function DestinationIcon({ destination }: { destination: string }) {
  const paths: Record<string, string> = {
    home: 'M3 10 12 3l9 7v11h-6v-7H9v7H3Z',
    rankings: 'M4 21V12h4v9M10 21V3h4v18M16 21V8h4v13',
    teams: 'M12 3 4 6v6c0 5 8 9 8 9s8-4 8-9V6ZM8 11h8M12 7v8',
    playoffs: 'M8 3h8v7a4 4 0 0 1-8 0ZM8 5H4v3a4 4 0 0 0 4 4m8-7h4v3a4 4 0 0 1-4 4m-4 2v6m-4 1h8',
    research: 'M12 5C9 3 5 3 3 4v15c3-1 6-1 9 1m0-15c3-2 7-2 9-1v15c-3-1-6-1-9 1Z',
    market: 'M4 19h16M6 16l4-5 3 3 5-7m0 0h-3m3 0v3',
  }
  return <svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round"><path d={paths[destination]} /></svg>
}

export function EditorialMasthead({ children }: { children: ReactNode }) {
  return <header className="editorial-masthead">
    <img src={`${import.meta.env.BASE_URL}icons/icon-192.png`} alt="College Football Analytics collegiate logo" width="48" height="48" />
    <h1>College Football <span>Analytics</span></h1>
    <details className="editorial-menu"><summary aria-label="App menu">Menu <span aria-hidden="true">☰</span></summary><div>{children}</div></details>
  </header>
}

export function EditorialNavigation({ destination, onChange }: { destination: string; onChange: (id: string) => void }) {
  return <nav className="editorial-navigation" aria-label="Main navigation">
    {primaryDestinations.map(item => <button key={item.id} type="button" aria-current={destination === item.id ? 'page' : undefined} onClick={() => onChange(item.id)}>
      <DestinationIcon destination={item.id} /><span>{titleCase(item.label)}</span>
    </button>)}
  </nav>
}

export default function EditorialHome({ report, games, postseason, favorites, poll, favoriteControls, onGame, onMatchup, onTeam, onRankings, onPlayoffs, onSpotlight, onAllGames, onResearch }: {
  report: HomeReport; games: Game[]; postseason: Postseason | null; favorites: (string | null)[];
  onMatchup: (home: string, away: string, neutral: boolean) => void;
  poll: { season: number; ap_top25: { team: string; rank: number }[] } | null;
  favoriteControls: ReactNode; onGame: (game: Game) => void; onTeam: (team: string) => void;
  onRankings: () => void; onPlayoffs: () => void; onSpotlight: (team: string) => void; onAllGames: () => void; onResearch?: () => void;
}) {
  const cards = useReportCards()
  const nextWeek = games.length ? Math.min(...games.map(game => game.week)) : null
  const rank = (team: string) => report.rankings.find(row => row.team === team)?.rank
  const featured = games.filter(game => game.week === nextWeek)
    .sort((a,b) => Number((rank(b.home) ?? 999) <= 25 && (rank(b.away) ?? 999) <= 25) - Number((rank(a.home) ?? 999) <= 25 && (rank(a.away) ?? 999) <= 25)
      || Math.abs(a.home_win_probability - .5) - Math.abs(b.home_win_probability - .5)).slice(0,3)
  const topFive = [...report.rankings].sort((a,b) => a.rank-b.rank).slice(0,5)
  const disagreement = poll?.season === report.season ? poll.ap_top25.map(row => ({ ...row, model: rank(row.team) }))
    .filter((row): row is typeof row & { model: number } => row.model !== undefined)
    .sort((a,b) => Math.abs(b.rank-b.model)-Math.abs(a.rank-a.model))[0] : null
  // After Selection Sunday the official field replaces the projection: no projected seeds or bubble against a retired field.
  const official = report.official_cfp_selections?.seeds?.length === 12 ? [...report.official_cfp_selections.seeds].sort((a,b) => a.seed-b.seed) : null
  const seeds = official || [...(report.projected_bracket?.seeds || [])].sort((a,b) => a.seed-b.seed)
  const bubble = official ? undefined : report.cfp?.teams.filter(team => !seeds.some(seed => seed.team === team.team)).sort((a,b) => b.cfp_field-a.cfp_field)[0]
  // Choose an existing reviewed finding; do not create a score or a new classification.
  const spotlight = cards?.coverage.trajectory.national_grades_available ? cards.programs.filter(program => program.trajectory?.direction === 'rising' && program.categories.trajectory.score !== null)
    .sort((a,b) => Number(favorites.includes(b.team))-Number(favorites.includes(a.team)) || (b.trajectory?.value ?? 0)-(a.trajectory?.value ?? 0))[0] : null
  const saved = favorites.filter((team): team is string => team !== null)
  // The primary favorite's next game, regular season or postseason (bowls and CFP), leads Featured Matchups.
  const officialSeeds = official ? official.map(s => ({ seed: s.seed, team: s.team })) : null
  const nextFor = (team: string) => nextGameFor(team, games, postseason, officialSeeds)
  const yourGame = saved[0] ? nextFor(saved[0]) : null
  const regularFeatured = featured.filter(game => !yourGame?.regular || yourGame.regular.game_id !== game.game_id)
  // With no regular-season games left, the featured slots show the upcoming playoff games.
  const postseasonFeatured = regularFeatured.length ? [] : upcomingPostseason(postseason, officialSeeds).filter(g => g.cfp && g.key !== yourGame?.key).slice(0, 3 - (yourGame || (saved[0] && byeOpponents(saved[0], officialSeeds, postseason)) ? 1 : 0))
  const openGame = (game: NextGame) => game.regular ? onGame(game.regular) : onMatchup(game.home, game.away, game.neutral)
  const shortLabel = (game: NextGame) => game.label.split(' · ')[0].replace(/\s*\(official\)/i, '')
  // Featured Matchups keeps its three slots (two on phones): the favorite's next game, or its bye-week quarterfinal, takes the first.
  const bye = !yourGame && saved[0] ? byeOpponents(saved[0], officialSeeds, postseason) : null
  const yourCard = yourGame && saved[0] ? <NextGameCard game={yourGame} team={saved[0]} kicker={`NEXT GAME · ${shortLabel(yourGame).toUpperCase()}`} rank={rank}
    note={nextPlayoffOpponent(saved[0], officialSeeds, postseason, true)} onOpen={() => openGame(yourGame)} />
    : bye && saved[0] ? <button className="editorial-game editorial-next-game" onClick={onPlayoffs} aria-label={`Your next game: ${saved[0]} in the CFP quarterfinals. Open the official bracket`}>
      <span className="editorial-game-kicker">NEXT GAME · CFP QUARTERFINAL</span>
      <strong><span><SeedName team={saved[0]} seed={bye.seed} /></span><small>vs.</small><span>Winner of No. {bye.high.seed} {bye.high.team} / No. {bye.low.seed} {bye.low.team}</span></strong>
      <span className="editorial-game-note">First-round bye · date, kickoff and TV TBA</span>
      <span className="editorial-pick">Official bracket<span aria-hidden="true"> →</span></span>
    </button> : null
  // Scores: the CFBD check, or newer verified postseason results (#207). Statistics, ratings and forecasts keep their own
  // date: a newer score never makes them look current.
  const checkedAt = scoresCheckedAt(report, postseason), statsAt = statisticsCheckedAt(report)
  const shortDay = (iso: string) => new Date(iso).toLocaleDateString(undefined, { month: 'short', day: 'numeric' })
  const checkedLine = !checkedAt ? '' : statsAt && shortDay(statsAt) !== shortDay(checkedAt)
    ? ` · Scores checked ${shortDay(checkedAt)} · Statistics ${shortDay(statsAt)}` : ` · Checked ${shortDay(checkedAt)}`
  const lead = yourCard ? 1 : 0
  const third = (index: number) => index === 2 ? 'editorial-third-game' : ''
  const officialPositions = official ? saved.map(name => { const s = official.find(seed => seed.team === name); return `${name} ${s ? `No. ${s.seed} seed${s.seed <= 4 ? ' (bye)' : ''}` : 'not selected'}` }) : []
  return <div className="editorial-home">
    <div className="editorial-lede"><p className="editorial-kicker">THE WEEK AHEAD</p><h2>This Week in College Football.</h2>
      <p>{report.season} season{nextWeek !== null ? ` · Week ${nextWeek}` : ''}{checkedLine}</p>
    </div>
    <section className="editorial-featured" aria-labelledby="featured-heading">
      <div className="editorial-section-heading"><h2 id="featured-heading">Featured Matchups</h2><button type="button" onClick={onAllGames}>All Games <span aria-hidden="true">↗</span></button></div>
      <div className="editorial-game-grid">{yourCard}
        {postseasonFeatured.map((game, i) => <NextGameCard key={game.key} game={game} kicker={shortLabel(game).toUpperCase()} rank={rank} third={third(lead + i)} onOpen={() => openGame(game)} />)}
        {regularFeatured.slice(0, 3 - lead).map((game,index0) => { const index = lead + index0; return <button className={`editorial-game ${third(index)}`} key={game.game_id} onClick={() => onGame(game)}>
        <span className="editorial-game-kicker">{rank(game.home) && rank(game.home)! <= 25 && rank(game.away) && rank(game.away)! <= 25 ? 'MODEL TOP 25 MATCHUP' : `WEEK ${game.week}`}</span>
        <strong><span>#{rank(game.away) ?? '—'} {game.away}</span><small>at</small><span>#{rank(game.home) ?? '—'} {game.home}</span></strong>
        <span className="editorial-pick">{game.predicted_winner} <b>{percent(game.predicted_winner === game.home ? game.home_win_probability : 1-game.home_win_probability)}</b><span aria-hidden="true"> →</span></span>
        <span className="editorial-game-note">{Math.abs(game.home_margin).toFixed(1)}-point projected margin</span>
      </button> })}</div>
      {!featured.length && !yourCard && !postseasonFeatured.length && <p>No upcoming games in the published report.</p>}
    </section>
    <div className="editorial-news-grid">
      <section className="editorial-my-teams" aria-labelledby="my-teams-heading"><div className="editorial-section-heading"><h2 id="my-teams-heading">My Teams</h2><details className="editorial-favorite-editor"><summary>Edit Teams</summary><div>{favoriteControls}</div></details></div>
        {saved[0] && <IntelligenceBrief team={saved[0]} onOpen={() => onTeam(saved[0])} />}<div>{saved.map(name => {
          const team = report.rankings.find(team => team.team === name)
          const game = nextFor(name)
          const opponent = game ? game.home === name ? game.away : game.home : null
          const probability = game ? teamForecast(game, name)?.win ?? null : null
          const line = game && opponent ? game.regular ? `W${game.regular.week} · ${game.home === name ? 'vs.' : 'at'} ${opponent} · #${rank(opponent) ?? '—'}`
            : `${shortLabel(game)} · ${game.neutral ? 'vs.' : game.home === name ? 'vs.' : 'at'} ${seeded(opponent, game.home === name ? game.awaySeed : game.homeSeed)}` : postseasonStatus(name, officialSeeds, postseason) ?? 'No upcoming game listed'
          return <button className="editorial-team-row" key={name} onClick={() => onTeam(name)} aria-label={`Open ${name} Team Profile`}>
            <span className="editorial-team-identity"><strong>{name}</strong><small>{line}</small></span>
            <span className="editorial-team-numbers"><strong>{team ? `#${team.rank} · ${team.wins}–${team.losses}` : 'Unranked'}</strong><small>{probability !== null ? `${percent(probability)} to win` : 'Forecast unavailable'}</small></span><span className="editorial-row-arrow" aria-hidden="true">›</span>
          </button>
        })}</div>
        {!saved.length && <p className="editorial-empty">Save up to three schools using Edit teams.</p>}
      </section>
      <section className="editorial-rankings" aria-labelledby="rankings-heading"><div className="editorial-section-heading"><h2 id="rankings-heading">Rankings Snapshot</h2><button onClick={onRankings}>Full Rankings ↗</button></div>
        <ol>{topFive.map(team => <li key={team.team}><button onClick={() => onTeam(team.team)}><span className="editorial-rank">{team.rank}</span><strong>{team.team}</strong><span>{team.wins}–{team.losses}</span></button></li>)}</ol>
        {disagreement && <p className="editorial-disagreement"><strong>Different reads.</strong> {disagreement.team}: AP #{disagreement.rank}, model #{disagreement.model}.</p>}
      </section>
      <section className="editorial-playoffs" aria-labelledby="playoffs-heading"><div className="editorial-section-heading"><h2 id="playoffs-heading">Playoff Watch</h2><button onClick={onPlayoffs}>{official ? 'Official Bracket' : 'CFP Outlook'} ↗</button></div>
        <button className="editorial-story-link" onClick={onPlayoffs}><small>{official ? 'OFFICIAL CFP FIELD · TOP SEEDS' : 'PROJECTED LEADING SEEDS'}</small><strong>{seeds.slice(0,4).map(seed => seed.team).join(' · ') || 'Projection unavailable'}</strong>
          {official && officialPositions.length > 0 && <span>Official: {officialPositions.join(' · ')}.</span>}
          {bubble && <span>{bubble.team} leads teams outside the projected field at {percent(bubble.cfp_field)} to qualify.</span>}</button>
      </section>
      <section className="editorial-spotlight" aria-labelledby="spotlight-heading"><div className="editorial-section-heading"><h2 id="spotlight-heading">Program Spotlight</h2><span className="editorial-verified">VERIFIED HISTORY</span></div>
        {spotlight?.trajectory ? <button className="editorial-story-link" onClick={() => onSpotlight(spotlight.team)}><strong>{spotlight.team} is trending up.</strong><span>FBS win rate: {percent(spotlight.trajectory.windows['3'])} over 3 years, compared with {percent(spotlight.trajectory.windows['10'])} over 10 years.</span><small>2016–2025 archive · 2020 excluded <span aria-hidden="true">↗</span></small></button> : <p className="editorial-empty">No reviewed rising-program finding is available.</p>}
        {onResearch && <HomeResearch favorites={saved} onOpen={onResearch} />}
      </section>
    </div>
  </div>
}

/** An official CFP seed on its own compact line above the name (phones), so the larger team-name font keeps one line. */
function SeedName({ team, seed }: { team: string; seed: number }) {
  return <><small className="editorial-seed">No. {seed} </small>{team}</>
}

/** The Featured Matchups card for a game that may be in the postseason: official seeds, kickoff and the published forecast. */
function NextGameCard({ game, team, kicker, note, rank, third = '', onOpen }: { game: NextGame; team?: string; kicker: string; note?: string | null; rank: (team: string) => number | undefined; third?: string; onOpen: () => void }) {
  const f = game.forecast
  const pick = f ? (f.winner === game.home ? f.homeWin : 1 - f.homeWin) : null
  const mine = team ? teamForecast(game, team) : null
  const label = (name: string, seed: number | null) => seed ? <SeedName team={name} seed={seed} /> : `#${rank(name) ?? '—'} ${name}`
  return <button className={`editorial-game${team ? ' editorial-next-game' : ''} ${third}`} onClick={onOpen} aria-label={`${kicker}: ${game.away} ${game.neutral ? 'vs.' : 'at'} ${game.home}.${mine && team ? ` ${team} ${percent(mine.win)} to win.` : ''} Open the matchup`}>
    <span className="editorial-game-kicker">{kicker}</span>
    <strong><span>{label(game.away, game.awaySeed)}</span><small>{game.neutral ? 'vs.' : 'at'}</small><span>{label(game.home, game.homeSeed)}</span></strong>
    {f && pick !== null ? <span className="editorial-pick">{f.winner} <b>{percent(pick)}</b><span aria-hidden="true"> →</span></span> : <span className="editorial-game-note">No published forecast for this game.</span>}
    {/* The two-screen Home keeps one detail line: the next playoff opponent when known, otherwise the margin. */}
    {f && !note && <span className="editorial-game-note">{Math.abs(f.homeMargin).toFixed(1)}-point projected margin</span>}
    {!game.regular && <span className="editorial-game-note">{game.start ? `${kickoff(game.start)} · TV TBA` : 'Date, kickoff and TV TBA'}</span>}
    {note && <span className="editorial-game-note">{note}</span>}
  </button>
}
