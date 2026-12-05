import { useEffect, useMemo, useState } from 'react'
import { parseFastResults, type FastEvent, type FastScheduleGame } from './fastResults'
import './provisional-finals.css'

// V10 recovery authorization B (Dec 5 2026): a final published by the rapid path appears where fans already look (the
// game's own prediction card, the team schedule row, the favorite-team briefing line and Home) without opening a
// panel. It is display only: records, standings, rankings and forecasts still come from the season report, and the
// line disappears by itself once the season report includes the verified final.
export type ScheduleGame = FastScheduleGame & { completed?: boolean | null; home_score?: number | null; away_score?: number | null }

const REFRESH_MS = 60_000
let latest: unknown = null
let timer: number | undefined
const listeners = new Set<() => void>()
function poll() {
  fetch(import.meta.env.BASE_URL + 'fast-results.json', { cache: 'no-store' }).then(r => r.ok ? r.json() : null)
    .then(value => { latest = value }, () => { latest = null }).finally(() => listeners.forEach(l => l()))
}

/** The raw rapid-results feed, fetched once a minute for every consumer on the page together. */
export function useFastFeed(): unknown {
  const [, rerender] = useState(0)
  useEffect(() => {
    const listener = () => rerender(n => n + 1)
    listeners.add(listener)
    if (timer === undefined) { poll(); timer = window.setInterval(poll, REFRESH_MS) }
    return () => { listeners.delete(listener); if (!listeners.size && timer !== undefined) { window.clearInterval(timer); timer = undefined } }
  }, [])
  return latest
}

/** Finals in a valid feed that the season report does not show yet (game id -> event). A disputed result is never
 * shown as a score outside the Game Results panel. Once the report has the final, the game drops out. */
export function pendingFinals(feed: unknown, schedule: readonly ScheduleGame[], now = Date.now()): Map<string, FastEvent> {
  const parsed = parseFastResults(feed, schedule, now)
  const out = new Map<string, FastEvent>()
  if (!parsed) return out
  const reported = new Set(schedule.filter(g => g.completed && Number.isFinite(g.home_score) && Number.isFinite(g.away_score)).map(g => String(g.game_id)))
  for (const e of parsed.events) if (e.status !== 'disputed' && !reported.has(String(e.game_id))) out.set(String(e.game_id), e)
  return out
}

export function useProvisionalFinals(schedule: readonly ScheduleGame[] | undefined): Map<string, FastEvent> {
  const feed = useFastFeed()
  return useMemo(() => pendingFinals(feed, schedule ?? []), [feed, schedule])
}

export const isVerified = (e: FastEvent) => e.status === 'confirmed' || e.status === 'corrected'

/** The newest final for `team` that the report does not include yet. */
export const teamFinal = (finals: Map<string, FastEvent>, team: string) =>
  [...finals.values()].filter(e => e.home === team || e.away === team).sort((a, b) => b.observed_at.localeCompare(a.observed_at))[0]

/** One line: status, score (and the team's result when given) and what it does not change yet. */
export function ProvisionalFinal({ event, team, compact = false, inline = false }: { event: FastEvent; team?: string; compact?: boolean; inline?: boolean }) {
  const verified = isVerified(event)
  const label = verified ? 'Verified Final' : 'Provisional Final'
  const side = team === event.home ? 'home' : team === event.away ? 'away' : null
  const result = side ? ((side === 'home') === (event.home_score > event.away_score) ? 'W' : 'L') : null
  const note = verified ? 'Records and standings update with the next full refresh.' : 'Awaiting verification; records, standings and rankings are unchanged until verified.'
  const Tag = inline ? 'span' : 'p'                // inline inside a <summary>, which takes phrasing content only
  return <Tag className={`provisional-final ${verified ? 'is-verified' : 'is-provisional'}`} role="status" data-game={String(event.game_id)}>
    <span className="provisional-label">{label}</span>{' '}
    <strong>{result ? `${result} ` : ''}{event.away} {event.away_score}, {event.home} {event.home_score}</strong>
    {!compact && <small> · {note}</small>}
  </Tag>
}
