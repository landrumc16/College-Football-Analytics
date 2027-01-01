import { isCfp, type Postseason, type PostseasonGame } from './nextGame'

const pct = (p: number) => `${Math.round(100 * p)}%`
const when = (iso: string | null) => iso ? new Date(iso).toLocaleDateString(undefined, { weekday: 'short', month: 'short', day: 'numeric' }) : 'Date TBA'
const time = (iso: string | null) => (iso ? Date.parse(iso) : Number.POSITIVE_INFINITY)

/** Conference championships filed as postseason, bowls and CFP games. Hidden until CFBD lists postseason games.
 *  Playoff games come first; with a school chosen (`team`), only its games are listed; a partial search (`query`) matches
 *  school names the same way as the regular-season search (trimmed, case-insensitive substring). */
export default function PostseasonGames({ data, team, query, onCompare }: { data: Postseason | null; team?: string; query?: string; onCompare?: (game: PostseasonGame) => void }) {
  if (!data) return null
  const q = team ? '' : (query || '').trim().toLowerCase()
  const mine = (g: PostseasonGame) => team ? g.home === team || g.away === team : !q || [g.home, g.away].some(n => n.toLowerCase().includes(q))
  const order = (a: PostseasonGame, b: PostseasonGame) => Number(isCfp(b)) - Number(isCfp(a)) || time(a.start_date) - time(b.start_date)
  const upcoming = data.games.filter(g => !g.completed && mine(g)).sort(order), finals = data.games.filter(g => g.completed && mine(g))
  if ((team || q) && !upcoming.length && !finals.length) return null
  return <section className="predictions-intro postseason" aria-labelledby="postseason-title">
    <h2 id="postseason-title">{team ? `${team} in the Postseason` : q ? `Postseason Games Matching “${query!.trim()}”` : 'Bowls and College Football Playoff'}</h2>
    <p>Results update as games become final. Picks use the same model ratings as the regular season; postseason results are shown but do not change the ratings. Updated {new Date(data.retrieved_at).toLocaleString()}.</p>
    <div className="prediction-cards">
      {upcoming.map(g => { const p = g.prediction; const prob = p ? (p.predicted_winner === g.home ? p.home_win_probability : 1 - p.home_win_probability) : null
        return <article key={g.game_id} className="prediction-card">
          <div className="prediction-meta">{(g.label || 'Postseason').toUpperCase()} · {when(g.start_date)}</div>
          <div className="prediction-matchup"><span>{g.away}</span><span className="prediction-at">{g.neutral_site ? 'vs' : '@'}</span><span>{g.home}</span></div>
          {p && prob != null ? <div className="prediction-metrics"><div><small>Model Pick</small><strong>{p.predicted_winner}</strong></div><div><small>Win Probability</small><strong>{pct(prob)}</strong></div></div>
            : <p className="muted">No model pick: one team is outside the rated FBS field.</p>}
          {p && onCompare && <div className="prediction-actions"><button type="button" onClick={() => onCompare(g)}>Compare Teams</button></div>}
        </article> })}
      {finals.map(g => <article key={g.game_id} className="prediction-card">
        <div className="prediction-meta">{(g.label || 'Postseason').toUpperCase()} · FINAL</div>
        <div className="prediction-matchup"><span>{g.away} {g.away_score}</span><span className="prediction-at">{g.neutral_site ? 'vs' : '@'}</span><span>{g.home} {g.home_score}</span></div>
        {(g.home_score == null || g.away_score == null) && <p className="muted">Final. The score is not shown on this site.</p>}
      </article>)}
    </div>
  </section>
}
