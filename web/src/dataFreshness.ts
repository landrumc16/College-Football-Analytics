// Per-area data freshness (unit-tested). Each area reports its own timestamp and an honest state instead of one
// global "last updated" time. Values come from the published report and poll snapshot, plus the deployed
// monitor-status.json (event watcher state and the automatic freshness monitor's open alerts).

export type FreshnessState = 'current' | 'delayed' | 'awaiting' | 'unavailable'
export type FreshnessItem = { area: string; text: string; state: FreshnessState }
type Report = { rankings?: { team?: string }[]; retrieved_at?: string | null; generated_at?: string | null; data_freshness?: { retrieved_at?: string | null; source?: string; official_finals_applied?: number; ratings_inputs_verified_at?: string | null; ratings_inputs_status?: string | null
    ratings_inputs_provisional?: boolean; missing_games?: GameRef[]; disputed_scores?: (GameRef & { cfbd?: number[]; used?: number[] })[]; unresolved_conflicts?: GameRef[] }
  summary?: { upcoming_games?: number } }
type GameRef = { game_id?: number | string; home?: string; away?: string }
type Polls = { poll_weeks?: Record<string, number>; ap_published_at?: string; coaches_published_at?: string
  cfp_published_at?: string; cfp_week?: number } | null
export type MonitorAlert = { key?: string; area: string; severity: 'critical' | 'warning'; text: string }
// monitor-status.json, written at each deployment and whenever the monitor's alerts change.
export type HealthCounts = { within: number; late: number; unbounded: number; unmeasured?: number; missed: number }
export type AppHealth = {
  integrity?: { ok: boolean | null; checks?: { id: string; ok: boolean; detail: string }[]; error?: string }
  latency?: { window_days?: number; window_start?: string; denominator?: number; counts?: HealthCounts
    by_kind?: { game: HealthCounts; ranking: HealthCounts }; within_share?: number | null; representative?: boolean
    objective_status?: string; target_seconds?: number; outages?: number; error?: string }
}
export type MonitorStatus = { generated_at?: string; watcher?: { state?: 'active' | 'stopped' | 'idle' | 'unknown'; last_run_at?: string | null }
  alerts: MonitorAlert[]; health?: AppHealth }

// Official 2026 CFP release dates (matches poll_refresh.CFP_DATES). Weekly releases air at 18:00 Central (00:00 UTC
// the next day); selection day (Sunday 6 December) at 11:00 Central (17:00 UTC).
export const CFP_RELEASES = ['2026-11-10', '2026-11-17', '2026-11-24', '2026-12-01', '2026-12-06']
const CFP_GRACE_MINUTES = 15    // publication target is five minutes; flag a release still missing after 15
const STALE_HOURS = 26          // the daily baseline refresh plus margin; event-driven runs are far more frequent

const day = (iso: string) => new Date(`${iso}T12:00:00Z`).toLocaleDateString(undefined, { month: 'short', day: 'numeric', timeZone: 'UTC' })
const when = (iso: string) => new Date(iso).toLocaleString(undefined, { month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' })

/** When scores and records were last verified: the report's CFBD check, or, once the postseason has a verified final
 *  (so the regular season is over), the newer of that check and the verified postseason results (issue #207:
 *  official-calendar finals and the Records Room keep scores current when CFBD cannot be called). */
export function scoresCheckedAt(report: Report, postseason?: { verified_at?: string; games?: { completed?: boolean }[] } | null): string | null {
  const checked = statisticsCheckedAt(report)
  const post = postseason?.verified_at
  if (!post || !postseason?.games?.some(g => g.completed)) return checked
  return !checked || Date.parse(post) > Date.parse(checked) ? post : checked
}

/** When the detailed statistics behind the model rankings, team statistics and forecasts were last checked: the report's
 *  own data check only. A newer verified score never makes them current (owner directive, 2026-12-23): ratings and
 *  forecasts are recalculated from that data, not from scores published since. */
export function statisticsCheckedAt(report: Report): string | null {
  return report.data_freshness?.retrieved_at || report.retrieved_at || null
}

/** When the ratings inputs (game results) were last verified. While CFBD is unavailable the report can be rebuilt from
 *  its retained results plus verified official finals (official_results.py); those results then carry their own
 *  verification time, separate from the detailed statistics, which keep the CFBD date. Otherwise the two are the same. */
export function ratingsInputsAt(report: Report): string | null {
  return report.data_freshness?.ratings_inputs_verified_at || statisticsCheckedAt(report)
}

/** The freshness warning's text: scores, ratings inputs and detailed statistics, each with its own date. */
export function freshnessWarningText(report: Report, scoresAt: string | null, now = Date.now()): string {
  const stats = statisticsCheckedAt(report)
  const inputs = report.data_freshness?.ratings_inputs_verified_at
  const at = (iso: string) => new Date(iso).toLocaleString()
  const scoresCurrent = !!scoresAt && !!stats && Date.parse(scoresAt) > Date.parse(stats) && now - Date.parse(scoresAt) <= 72 * 36e5
  if (!scoresCurrent) return 'This report was retrieved more than 72 hours ago (or has a future timestamp). Rankings and forecasts may be outdated.'
  const scores = `Scores and results are current (verified ${at(scoresAt as string)}).`
  if (inputs && now - Date.parse(inputs) <= 72 * 36e5)
    return `${scores} Rankings and forecasts were recalculated from game results verified complete on ${at(inputs)}. Detailed team statistics use data checked ${at(stats as string)} and may be outdated.`
  return `${scores} Rankings, team statistics and forecasts use data checked ${at(stats as string)} and may be outdated.`
}

/** Disclosure of provisional ratings inputs (owner decisions, 2026-12-30): games left out while their result is
 *  unreported, and finals where CFBD disagrees with two official sources (the verified official score is used). */
export function provisionalInputsText(report: Report): string | null {
  const f = report.data_freshness
  if (!f?.ratings_inputs_provisional) return null
  const name = (g: GameRef) => `${g.away ?? '?'} at ${g.home ?? '?'}`
  const parts: string[] = []
  if (f.missing_games?.length) parts.push(`recalculated without ${f.missing_games.length} unreported game${f.missing_games.length > 1 ? 's' : ''} (${f.missing_games.map(name).join(', ')}); included automatically once verified`)
  if (f.disputed_scores?.length) parts.push(`${f.disputed_scores.length} final${f.disputed_scores.length > 1 ? 's' : ''} under review use the score two official sources verified, not CFBD's (${f.disputed_scores.map(name).join(', ')})`)
  if (f.unresolved_conflicts?.length) parts.push(`${f.unresolved_conflicts.length} final${f.unresolved_conflicts.length > 1 ? 's' : ''} with conflicting official reports (${f.unresolved_conflicts.map(name).join(', ')})`)
  return parts.length ? `Provisional: ${parts.join('; ')}.` : null
}

/** When a CFP release counts as overdue if it is still not published (release time + grace). */
export function cfpOverdueAt(release: string): number {
  const d = new Date(`${release}T00:00:00Z`)
  const sunday = d.getUTCDay() === 0
  return d.getTime() + (sunday ? 17 * 36e5 : 24 * 36e5) + CFP_GRACE_MINUTES * 6e4
}

/** Live monitoring state from the deployed monitor status, or null when it is unknown. */
export function monitoringItem(status: MonitorStatus | undefined): FreshnessItem | null {
  if (!status) return null
  const stopped = status.alerts.some(a => a.key === 'watcher-stopped' && a.severity === 'critical')
  if (stopped || status.watcher?.state === 'stopped') {
    const since = status.watcher?.last_run_at ? ` since ${when(status.watcher.last_run_at)}` : ''
    return { area: 'Live monitoring', text: `interrupted${since}; automatic updates may be delayed`, state: 'delayed' }
  }
  if (status.watcher?.state === 'active') return { area: 'Live monitoring', text: 'active', state: 'current' }
  if (status.watcher?.state === 'idle') return { area: 'Live monitoring', text: 'idle (no games left to watch)', state: 'current' }
  return null
}

/** Hours after kickoff by which a game is expected to be final (bowl games run about 3.5 hours; overtime allowed). */
export const GAME_FINAL_HOURS = 4

/** Whether any FBS game that should have finished by `now` is still unrecorded (not marked complete). A game still in
 *  progress has nothing to record yet, so it is not a delay until GAME_FINAL_HOURS after kickoff. Games between other
 *  divisions (FCS, Division II and III championships) are outside what the site records. With none, an old check is not
 *  a delay: there was nothing new to record. Without a team list every game counts. */
function unrecordedGameDue(now: Date, games: { completed?: boolean; start_date?: string | null; home?: string; away?: string }[], fbs: Set<string>) {
  return games.some(g => {
    if (g.completed || (fbs.size && !fbs.has(g.home ?? '') && !fbs.has(g.away ?? ''))) return false
    const t = g.start_date ? Date.parse(g.start_date) : NaN
    return Number.isFinite(t) && t + GAME_FINAL_HOURS * 36e5 <= now.getTime()
  })
}

export function freshness(report: Report, polls: Polls, now: Date, status?: MonitorStatus,
  postseason?: { verified_at?: string; games?: { completed?: boolean; start_date?: string | null; home?: string; away?: string }[] } | null): FreshnessItem[] {
  const items: FreshnessItem[] = []
  const checked = scoresCheckedAt(report, postseason)
  if (!checked) items.push({ area: 'Scores and records', text: 'not published', state: 'unavailable' })
  else {
    const hours = (now.getTime() - new Date(checked).getTime()) / 36e5
    // In the postseason a quiet stretch (every started game recorded) is not a delay; any unrecorded game keeps the rule.
    const quiet = hours > STALE_HOURS && checked !== statisticsCheckedAt(report) && !!postseason?.games?.length &&
      !unrecordedGameDue(now, postseason.games, new Set((report.rankings || []).flatMap(r => r.team ? [r.team] : [])))
    const late = hours > STALE_HOURS && !quiet
    items.push({ area: 'Scores and records', text: `checked ${when(checked)}${late ? ' (update delayed)' : quiet ? ' (no games since)' : ''}`, state: late ? 'delayed' : 'current' })
  }
  const stats = statisticsCheckedAt(report)
  const inputs = ratingsInputsAt(report)
  const lateAt = (iso: string) => (now.getTime() - new Date(iso).getTime()) / 36e5 > STALE_HOURS
  if (!report.generated_at || !stats || !inputs) items.push({ area: 'Model rankings and projections', text: 'not published', state: 'unavailable' })
  else if (report.data_freshness?.ratings_inputs_verified_at) {
    // Rebuilt from the retained CFBD results plus verified official finals: judged by when those results were verified
    // complete; the detailed statistics are a separate row with their own (older) date.
    const late = lateAt(inputs)
    const season = report.data_freshness.ratings_inputs_status === 'complete_regular_season' ? ', complete regular season' : ''
    const complete = report.data_freshness.ratings_inputs_status === 'provisional_missing_games' ? 'verified' : 'verified complete'
    items.push({ area: 'Model rankings and projections', text: `game results ${complete} ${when(inputs)} (official finals, ${report.data_freshness.official_finals_applied ?? 0} applied to the retained CFBD results${season})${late ? ' (update delayed)' : ''}; recalculated ${when(report.generated_at)}`,
      state: late ? 'delayed' : 'current' })
    items.push({ area: 'Detailed team statistics', text: `data checked ${when(stats)}${lateAt(stats) ? ' (update delayed)' : ''}`, state: lateAt(stats) ? 'delayed' : 'current' })
  } else {
    // Judged by the data they use, never by the recalculation time or by scores published since.
    const late = lateAt(stats)
    items.push({ area: 'Model rankings and projections', text: `based on data checked ${when(stats)}${late ? ' (update delayed)' : ''}; recalculated ${when(report.generated_at)}`,
      state: late ? 'delayed' : 'current' })
  }
  const provisional = provisionalInputsText(report)
  if (provisional) items.push({ area: 'Provisional rating inputs', text: provisional, state: 'delayed' })
  for (const [area, key, published] of [['AP Poll', 'ap_top25', polls?.ap_published_at], ['Coaches Poll', 'coaches_top25', polls?.coaches_published_at]] as const) {
    const week = polls?.poll_weeks?.[key]
    items.push(week ? { area, text: `week ${week}${published ? `, published ${day(published)}` : ''}`, state: 'current' }
      : { area, text: 'not yet published', state: 'unavailable' })
  }
  const verified = polls?.cfp_published_at
  const due = CFP_RELEASES.filter(d => cfpOverdueAt(d) <= now.getTime()).pop()
  if (!verified) items.push({ area: 'CFP rankings', text: due ? `awaiting verification of the ${day(due)} release` : 'first release not yet due', state: due ? 'awaiting' : 'unavailable' })
  else if (due && due > verified) items.push({ area: 'CFP rankings', text: `${day(verified)} release shown; ${day(due)} release awaiting verification`, state: 'awaiting' })
  else items.push({ area: 'CFP rankings', text: `${day(verified)} release (verified)`, state: 'current' })
  // Problems the automatic monitor has found (critical only): they override the area's own state.
  for (const alert of status?.alerts.filter(a => a.severity === 'critical' && a.key !== 'watcher-stopped') ?? []) {
    const item = items.find(i => i.area === alert.area)
    if (item) { item.text = alert.text; item.state = 'delayed' }
    else items.push({ area: alert.area, text: alert.text, state: 'delayed' })
  }
  const monitoring = monitoringItem(status)
  if (monitoring) items.push(monitoring)
  return items
}

const SHORT_AREA: Record<string, string> = { 'Scores and records': 'scores', 'Model rankings and projections': 'rankings',
  'Detailed team statistics': 'statistics', 'Provisional rating inputs': 'rating inputs', 'Live monitoring': 'monitoring',
  'CFP rankings': 'CFP rankings', 'AP and Coaches polls': 'polls', Publishing: 'publishing' }

/** The collapsed Data Status line. One area needing attention reads exactly as statusSummary. Several fit on one phone
 *  line by naming each area briefly ("Updates delayed: statistics, rankings"); every area and its full explanation stay
 *  in the expanded list, and the line still names every area that needs attention. */
export function statusHeadline(items: FreshnessItem[]): string {
  const flagged = items.filter(i => i.state !== 'current')
  if (flagged.length <= 1) return statusSummary(items)
  const short = (i: FreshnessItem) => SHORT_AREA[i.area] ?? i.area.toLowerCase()
  const states = new Set(flagged.map(i => i.area === 'Live monitoring' ? 'delayed' : i.state))
  const head = states.size > 1 ? 'Attention needed' : { delayed: 'Updates delayed', awaiting: 'Awaiting verification', unavailable: 'Unavailable', current: '' }[[...states][0]]
  return `${head}: ${flagged.map(short).join(', ')}`
}

/** One-line summary: "all current", or the areas that are delayed, awaiting verification or unavailable. */
export function statusSummary(items: FreshnessItem[]): string {
  const label: Record<FreshnessState, string> = { current: '', delayed: 'update delayed', awaiting: 'awaiting verification', unavailable: 'unavailable' }
  const flagged = items.filter(i => i.state !== 'current').map(i => i.area === 'Live monitoring' ? 'Live monitoring interrupted' : `${i.area} ${label[i.state]}`)
  return flagged.length ? flagged.join('; ') : 'all current'
}
