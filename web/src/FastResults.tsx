import { parseFastResults, type FastScheduleGame } from './fastResults'
import { pendingFinals, ProvisionalFinal, useFastFeed, type ScheduleGame } from './provisionalFinals'

// Presentation strings (status label, statistics note, statistics and record lines) are prepared by the publisher
// (rapid_results.display); the page validates the feed and renders text only.
const VISIBLE = 4                                   // keeps Home within two phone screens on a busy Saturday
export default function FastResults({ schedule }: { schedule: (FastScheduleGame & Partial<ScheduleGame>)[] }) {
  const raw = useFastFeed()                         // one shared feed for every card on the page (60-second refresh)
  const feed = parseFastResults(raw, schedule)
  if (!feed?.events.length) return null
  const pending = feed.events.filter(g => g.status === 'provisional').length
  // Finals the season report does not include yet are shown at once, without opening the panel (V10 recovery B).
  const fresh = [...pendingFinals(raw, schedule).values()]
  // The full list stays collapsed by default: on game days it grows past the two-phone-screen homepage (Nov 29).
  return <section aria-label="Rapid game results">
    {fresh.length > 0 && <div className="provisional-finals-home" aria-label="Latest finals">
      {fresh.slice(0, VISIBLE).map(g => <ProvisionalFinal key={g.game_id} event={g} compact />)}
      <p><small>{fresh.length > VISIBLE ? `+${fresh.length - VISIBLE} more in Game Results. ` : ''}Provisional finals await verification; records, standings and rankings update once verified.</small></p>
    </div>}
    <details className="stat-explain" >
    <summary>Game Results · {feed.events.length} finals{pending ? ` (${pending} provisional)` : ''}</summary>
    <div className="stat-explain-body"><p>Provisional scores await CFBD verification.</p>
    <p><small>Updated: {feed.generated_at}</small></p>
    {feed.events.map(g => <div key={g.game_id}>
      <h3>{g.away} {g.away_score} · {g.home} {g.home_score}</h3>
      <p><strong>{g.display.label}</strong> · <a href={g.source}>Source</a></p>
      <p>{g.display.note}</p>{g.display.lines.map(l => <p key={l}>{l}</p>)}
    </div>)}</div>
  </details></section>
}
