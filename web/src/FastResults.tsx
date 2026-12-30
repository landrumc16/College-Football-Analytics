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
  // A final two independent official publishers state is verified without CFBD; only its statistics still wait for CFBD.
  const pending = feed.events.filter(g => g.status === 'provisional').length
  const confirmed = feed.events.filter(g => g.status === 'confirmed' && g.verified_by === 'two_official_sources').length
  // Collapsed by default: on game days the list grows past the two-phone-screen homepage (Nov 29 production).
  return <section aria-label="Rapid game results"><details className="stat-explain" >
    <summary>Game Results · {feed.events.length} finals{pending ? ` (${pending} provisional)` : ''}</summary>
    <div className="stat-explain-body"><p>A final is verified when two independent official sources (school, conference or NCAA) report the same score; a final with one official source is provisional until a second agrees.{confirmed ? ` ${confirmed} ${confirmed === 1 ? 'final is' : 'finals are'} verified this way; ${confirmed === 1 ? 'its' : 'their'} game statistics follow from CFBD.` : ''}</p>
    <p><small>Updated: {feed.generated_at}</small></p>
    {feed.events.map(g => <div key={g.game_id}>
      <h3>{g.away} {g.away_score} · {g.home} {g.home_score}</h3>
      <p><strong>{g.display.label}</strong> · <a href={g.source}>Source</a></p>
      <p>{g.display.note}</p>{g.display.lines.map(l => <p key={l}>{l}</p>)}
    </div>)}</div>
  </details></section>
}
