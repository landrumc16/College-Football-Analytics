import { useEffect, useState } from 'react'

type Grade = { grade: string; score: number; n?: number }
type PollStats = { weeks: number; weeks_ranked: number; pct_weeks_ranked: number | null; top5: number; top10: number; avg_rank_ranked: number | null; best: [number, number] | null; worst: [number, number] | null; largest_fall: number[] | null; largest_rise: number[] | null; entries: number; exits: number; volatility: number | null; elite_seasons: number; elite_met: number; movement: number; seasons: number }
type Entry = { grades?: { expectation?: Grade; standing?: Grade }; rows?: Record<string, (number | null)[][]> } & Record<string, PollStats>
export type Depth = { method: string; status: string; latest_week: Record<string, string>; views: Record<string, { period: number[]; programs: Record<string, Entry> }> }

export function useDepth() {
  const [depth, setDepth] = useState<Depth | null>(null)
  useEffect(() => {
    fetch(import.meta.env.BASE_URL + 'hype-ranking-depth.json', { cache: 'no-store' }).then(r => r.ok ? r.json() : null).then(setDepth).catch(() => setDepth(null))
  }, [])
  return depth
}
const g = (x?: Grade) => x ? `${x.grade} (${x.score.toFixed(0)})` : 'N/A'
const rk = (v: number | null | undefined) => v == null ? 'NR' : `No. ${v}`
export const depthCells = (e: Entry | undefined, poll: string) => <><td>{g(e?.grades?.expectation)}</td><td>{g(e?.grades?.standing)}</td><td>{e?.[poll]?.pct_weeks_ranked == null ? 'N/A' : `${Math.round(100 * e[poll].pct_weeks_ranked!)}%`}</td></>

export function DepthPanel({ team, depth, mode, poll }: { team: string; depth: Depth; mode: string; poll: string }) {
  const view = depth.views[mode] ?? depth.views.completed
  const e = view.programs[team]
  const s = e?.[poll]
  if (!s) return null
  const pct = s.pct_weeks_ranked == null ? 0 : Math.round(100 * s.pct_weeks_ranked)
  const ex = e.grades?.expectation
  const rows = (e.rows ?? depth.views.current.programs[team]?.rows)?.[poll]?.filter(r => r[0]! <= view.period[1]) ?? []
  return <section className="accuracy-summary" aria-label={`Ranking depth for ${team}`}>
    <h3>{team} · Ranking Depth ({poll}, {view.period[0]}–{view.period[1]})</h3>
    <p><strong>Ranked in {pct}% of {s.weeks} poll weeks</strong>, {s.top10} in the Top 10 and {s.top5} in the Top 5. Expectation {g(ex)}{ex ? ` from ${ex.n} preseason-ranked season-polls` : ' (too few preseason rankings)'}; Poll Standing {g(e.grades?.standing)}.</p>
    <div className="team-profile-grid">
      {([['Average rank when ranked', s.avg_rank_ranked ?? 'N/A'], ['Best / worst ranking', s.best ? `${rk(s.best[0])} (${s.best[1]}) / ${rk(s.worst![0])} (${s.worst![1]})` : 'Never ranked'],
        ['Elite expectations met', s.elite_seasons ? `${s.elite_met} of ${s.elite_seasons}` : 'No preseason Top 10'], ['Top 25 entries / exits', `${s.entries} / ${s.exits}`]] as [string, string | number][]).map(([k, v]) =>
        <div className="team-profile-tile" key={k}><small>{k}</small><strong>{v}</strong></div>)}
    </div>
    <details><summary>Season-by-Season Rankings</summary>
      <p>Largest fall: {s.largest_fall ? `${s.largest_fall[0]} places (${s.largest_fall[1]}: ${rk(s.largest_fall[2])} to ${rk(s.largest_fall[3])})` : 'none'}. Largest rise: {s.largest_rise ? `${s.largest_rise[0]} places (${s.largest_rise[1]}: ${rk(s.largest_rise[2])} to ${rk(s.largest_rise[3])})` : 'none'}. Average weekly move while ranked: {s.volatility ?? 'N/A'} places.</p>
      <div className="table-wrap"><table><thead><tr><th>Season</th><th>Preseason</th><th>End</th><th>Best</th><th>Worst</th><th>Weeks Ranked</th></tr></thead><tbody>{rows.map(r => <tr key={r[0]}><td>{r[0]}{r[0] === depth.views.current.period[1] && depth.status !== 'final' ? '*' : ''}</td><td>{rk(r[1])}</td><td>{rk(r[2])}</td><td>{rk(r[3])}</td><td>{rk(r[4])}</td><td>{r[5]} of {r[6]}</td></tr>)}</tbody></table></div>
      {mode === 'current' && depth.status !== 'final' && <p>* Provisional: end rank is the latest poll ({depth.latest_week[poll]}).</p>}
    </details>
    <details><summary>How Ranking Depth Is Measured</summary><p>{depth.method}</p></details>
  </section>
}
