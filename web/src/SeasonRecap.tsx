import { useEffect, useId, useState } from 'react'
import { usePublished } from './usePublished'
import './season-recap.css'

// Season Recap on the Teams page: the season against its preseason expectation, its in-season expectations, the
// program's recent standard and the actual results (regular season and postseason apart). Built by
// src/cfb_analytics/season_recap.py; completed seasons are archived and never rebuilt.
type Verdict = 'above' | 'below' | 'in_line' | null
type PostGame = { label: string | null; opponent: string; result: 'W' | 'L' | null; score?: string }
export type Recap = {
  team: string; season: number; conference: string
  regular_season: { wins: number; losses: number; games: number; scheduled: number; average_margin: number | null }
  postseason: { wins: number; losses: number; pending: number; games: PostGame[] }
  preseason: { withheld?: boolean; provenance?: string; expected_wins?: number; expected_wins_sd?: number; rating_rank?: number;
    expected_margin?: number | null; verdict?: Verdict; chance_at_least_actual?: number | null; chance_at_most_actual?: number | null }
  in_season: { withheld?: boolean; provenance?: string; points?: [number, number, number, number][]
    archived_forecasts?: { games: number; expected_wins: number; actual_wins: number }; published?: [string, number, number, number][] }
  history: { seasons?: number[]; win_pct?: number; expected_wins?: number; verdict?: Verdict; available?: boolean }
  quality?: { preseason_rank: number; final_rank: number; teams: number }
  schedule?: { difficulty_rank: number | null; teams: number }
  headline: { verdict: string | null; text: string }
  summary: string[]; context_notes: string[]
}
type SeasonFile = { season: number; status: 'final' | 'in_progress'; archived_at: string | null; generated_at: string; withheld: string | null
  provenance: Record<string, string>; tail_probability: number; schools: Record<string, Recap> }
type Index = { seasons: { season: number; status: string; input_status?: { state: 'verified' | 'incomplete'; reasons?: string[] } }[] }

const cache = new Map<number, Promise<SeasonFile | null>>()
function loadSeason(season: number): Promise<SeasonFile | null> {
  if (!cache.has(season)) cache.set(season, fetch(`${import.meta.env.BASE_URL}season-recaps/${season}.json`, { cache: 'no-store' })
    .then(r => r.ok && r.headers.get('content-type')?.includes('json') ? r.json() as Promise<SeasonFile> : null).catch(() => null))
  return cache.get(season)!
}

const word: Record<string, string> = { above: 'Better than expected', below: 'Worse than expected', in_line: 'In line' }
const record = (w: number, l: number) => `${w}–${l}`
// Earlier seasons are consecutive except for the excluded 2020 season.
const range = (s: number[]) => !s.length ? '' : `${s[0]}–${s[s.length - 1]}${s[s.length - 1] - s[0] + 1 === s.length ? '' : ', 2020 excluded'}`

export function postseasonLine(p: Recap['postseason']): string {
  if (!p.games.length) return 'No postseason games'
  const decided = p.games.filter(g => g.result).map(g => `${g.result} ${g.score?.replace('-', '–')} vs. ${g.opponent}${g.label ? ` (${g.label.replace(/College Football Playoff (.*?) Game$/, 'CFP $1')})` : ''}`)
  return [record(p.wins, p.losses), ...decided].join(' · ') + (p.pending ? ` · ${p.pending} still to play` : '')
}

export default function SeasonRecap({ team }: { team: string }) {
  const id = useId()
  const [index, failed] = usePublished<Index>('season-recaps/index.json', v => Array.isArray(v?.seasons) && v.seasons.length > 0)
  const [season, setSeason] = useState<number | null>(null)
  const [file, setFile] = useState<SeasonFile | null | undefined>(undefined)
  const chosen = season ?? index?.seasons[0]?.season ?? null
  useEffect(() => {
    if (chosen == null) return
    let active = true
    setFile(undefined)
    loadSeason(chosen).then(f => { if (active) setFile(f) })
    return () => { active = false }
  }, [chosen])
  if (failed) return <section className="season-recap" aria-labelledby={id}><h3 id={id}>Season Recap</h3><p role="status">Season recaps are not available right now.</p></section>
  if (!index || chosen == null) return null
  const inputStatus = index.seasons.find(s => s.season === chosen)?.input_status
  const r = file?.schools[team]
  const pre = r?.preseason, hist = r?.history
  return <section className="season-recap" aria-labelledby={id}>
    <div className="season-recap-head"><h3 id={id}>Season Recap</h3>
      <label>Season <select aria-label="Recap Season" value={chosen} onChange={e => setSeason(Number(e.target.value))}>
        {index.seasons.map(s => <option key={s.season} value={s.season}>{s.season}{s.status === 'in_progress' ? ' (In Progress)' : ''}</option>)}
      </select></label></div>
    {inputStatus?.state === 'incomplete' && <p role="status" className="season-recap-note">Regular-season inputs are awaiting verification. The last published recap is shown if available.</p>}
    {file === undefined ? <p role="status">Loading the {chosen} recap…</p>
      : !file ? <p role="status">The {chosen} recap is not available right now.</p>
      : !r ? <p role="status">{team} has no {chosen} recap: it was not an FBS program that season.</p>
      : <>
        <p className={`season-recap-headline verdict-${r.headline.verdict ?? 'none'}`}><strong>{r.headline.text}</strong></p>
        <p className="season-recap-status">{file.archived_at ? `Final · archived ${new Date(file.archived_at).toLocaleDateString()}` : file.status === 'final' ? 'Final' : `In progress · updated ${new Date(file.generated_at).toLocaleDateString()}`}</p>
        <dl className="season-recap-facts">
          <div><dt>Regular Season</dt><dd>{record(r.regular_season.wins, r.regular_season.losses)}{r.regular_season.games < r.regular_season.scheduled ? ` (${r.regular_season.scheduled - r.regular_season.games} to play)` : ''}{r.regular_season.average_margin != null ? ` · average margin ${r.regular_season.average_margin > 0 ? '+' : ''}${r.regular_season.average_margin}` : ''}</dd></div>
          <div><dt>Preseason Expectation</dt><dd>{pre?.withheld ? 'Withheld' : `${pre?.expected_wins?.toFixed(1)} wins · rated No. ${pre?.rating_rank}${pre?.verdict ? ` · ${word[pre.verdict]}` : ''}`}</dd></div>
          <div><dt>Program Standard</dt><dd>{hist?.win_pct != null ? `${hist.expected_wins != null ? hist.expected_wins.toFixed(1) + ' wins · ' : ''}${Math.round(100 * hist.win_pct)}% over ${range(hist.seasons || [])}${hist.verdict ? ` · ${word[hist.verdict]}` : ''}` : 'Fewer than three earlier seasons in the archive'}</dd></div>
          <div><dt>Postseason</dt><dd>{postseasonLine(r.postseason)}</dd></div>
        </dl>
        {file.withheld && <p className="season-recap-note">{file.withheld}</p>}
        <details className="season-recap-more"><summary>Why the Season Rates This Way</summary>
          <ul>{r.summary.map(s => <li key={s}>{s}</li>)}</ul>
          {r.in_season.archived_forecasts && <p>Archived pregame forecasts ({r.in_season.archived_forecasts.games} games recorded before kickoff): {r.in_season.archived_forecasts.expected_wins.toFixed(1)} expected wins, {r.in_season.archived_forecasts.actual_wins} actual.</p>}
          {r.context_notes.length > 0 && <><h4>Context</h4><ul>{r.context_notes.map(s => <li key={s}>{s}</li>)}</ul></>}
          <h4>How This Is Measured</h4>
          <p>Each comparison uses its own probability: a season is better or worse than an expectation when a record at least that good, or at least that poor, had at most a {Math.round(100 * file.tail_probability)}% chance. There is no composite score or grading weight, and the postseason is reported separately.</p>
          {pre?.provenance && <p>{file.provenance[pre.provenance]}</p>}
          {r.in_season.provenance && <p>{file.provenance[r.in_season.provenance]}</p>}
          <p>{file.archived_at ? 'Archived recaps are never rewritten.' : 'This recap updates with each data refresh and is archived when the season is complete.'}</p>
        </details>
        {r.in_season.points && r.in_season.points.length > 1 && <details className="season-recap-more"><summary>Expectations Through the Season</summary>
          <div className="table-wrap"><table><thead><tr><th scope="col">Point</th><th scope="col">Projected Wins</th><th scope="col">Rank by Rating</th></tr></thead>
            <tbody>{r.in_season.points.map(([w, wins, , rank]) => <tr key={w}><th scope="row">{w === 0 ? 'Preseason' : `After Week ${w}`}</th><td>{wins.toFixed(1)}</td><td>{rank}</td></tr>)}</tbody></table></div>
          {r.in_season.published?.length ? <p>Published projections recorded on {r.in_season.published.length} day{r.in_season.published.length > 1 ? 's' : ''}, most recently {r.in_season.published[r.in_season.published.length - 1][0]}: {r.in_season.published[r.in_season.published.length - 1][1].toFixed(1)} projected wins, model rank No. {r.in_season.published[r.in_season.published.length - 1][3]}.</p> : null}
        </details>}
      </>}
  </section>
}
