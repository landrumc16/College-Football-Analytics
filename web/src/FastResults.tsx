import { useEffect, useState } from 'react'
import { parseFastResults, type FastResults as Feed, type FastScheduleGame } from './fastResults'

// Presentation strings (status label, statistics note, statistics and record lines) are prepared by the publisher
// (rapid_results.display); the page validates the feed and renders text only.
export default function FastResults({ schedule }: { schedule: FastScheduleGame[] }) {
  const [feed, setFeed] = useState<Feed | null>(null)
  const identity = JSON.stringify(schedule)
  useEffect(() => {
    let active = true
    const load = () => fetch(import.meta.env.BASE_URL + 'fast-results.json', { cache: 'no-store' }).then(r => r.json())
      .then(value => { if (active) setFeed(parseFastResults(value, JSON.parse(identity))) }).catch(() => { if (active) setFeed(null) })
    void load()
    const timer = window.setInterval(load, 60_000)
    return () => { active = false; window.clearInterval(timer) }
  }, [identity])
  if (!feed?.events.length) return null
  // A score two independent official publishers state is confirmed; only its statistics still wait for CFBD.
  const pending = feed.events.filter(g => g.status === 'provisional' && !g.score_confirmation).length
  const confirmed = feed.events.filter(g => g.status === 'provisional' && g.score_confirmation).length
  // Collapsed by default: on game days the list grows past the two-phone-screen homepage (Nov 29 production).
  return <section aria-label="Rapid game results"><details className="stat-explain" >
    <summary>Game Results · {feed.events.length} finals{pending ? ` (${pending} provisional)` : ''}</summary>
    <div className="stat-explain-body"><p>Provisional scores await CFBD verification.{confirmed ? ` ${confirmed} ${confirmed === 1 ? 'score is' : 'scores are'} confirmed by two independent official sources; ${confirmed === 1 ? 'its' : 'their'} statistics await CFBD.` : ''}</p>
    <p><small>Updated: {feed.generated_at}</small></p>
    {feed.events.map(g => <div key={g.game_id}>
      <h3>{g.away} {g.away_score} · {g.home} {g.home_score}</h3>
      <p><strong>{g.display.label}</strong> · <a href={g.source}>Source</a></p>
      <p>{g.display.note}</p>{g.display.lines.map(l => <p key={l}>{l}</p>)}
    </div>)}</div>
  </details></section>
}
