import { useState } from 'react'
import { useFavoriteSelection } from './FavoriteDefaults'
import { StatExplain } from './StatExplain'
import { usePublished } from './usePublished'
import { usePostseason } from './nextGame'

// V10 M8 championship and playoff paths (v10-playoff-paths.json). Every number comes from the published simulation,
// the verified title-game registry, the official rules or the official selections; nothing is recalculated here.
type Chances = { cfp_field: number; first_round_bye: number }
type OwnGame = { game: string; opponent: string; win: Chances; loss: Chances; win_share: number }
type Other = { game: string; measure: 'cfp_field' | 'first_round_bye'; helps: string; hurts: string; if_helps: number; if_hurts: number }
type Path = { status: string; statement: string; basis: string; routes?: string[] }
type Rules = { conference_title: string; automatic_bid: string; automatic_bid_condition: string | null; field: string; field_basis: string
  outcomes_with_conference_title?: number; fixed_committee_order?: { in_field: number; first_round_bye: number; outcomes: number } }
type Team = { team: string; conference: string; committee_rank: number | null; model_rank: number | null; conference_title: number; cfp_field: number;
  first_round_bye: number; conference_path: Path; cfp_path: Path; rules_check?: Rules; own_games: OwnGame[]; other_results: Other[] }
type Qualification = { outcomes: number | null; enumerated: boolean; basis: string | null; fixed_committee_order: string; committee_limit: string
  simulation_cross_check: { passed: boolean; contradictions: string[] } }
type Game = { opponent: string; score: string; opponent_committee_rank: number | null }
type Resume = { team: string; committee_rank: number | null; model_rank: number | null; record: string; wins_vs_committee_top25: number;
  losses: Game[]; best_win: Game | null; worst_loss: Game | null; average_opponent_rating: number | null; cfp_field: number }
type Profile = { team: string; record: string; model_rank: number | null; committee_rank: number | null; strengths: string[]; weaknesses: string[] }
type Result = { winner: string; home_score: number; away_score: number; status: string }
type Matchup = { home_seed: number; away_seed: number; home: string; away: string; venue: string; home_win_probability: number | null; teams: Profile[]; result?: Result | null; result_withheld?: string }
type Bye = { seed: number; team: string; awaits: string; quarterfinal_win_probability: Record<string, number | null> }
type Packet = { schema_version: number; status: string; method: { assumptions: string; impacts: string; deterministic: string; zero: string }
  teams: Team[]; qualification?: Qualification; bubble: { rule: string; teams: Resume[] }; bracket: { status: string; method?: string; matchups: Matchup[]; byes: Bye[] }
  accountability: Record<string, unknown> & { status: string; statement: string }; limitations: string[]; sources: { committee_rankings: { cfp_published_at?: string } } }

const valid = (p: Packet) => p?.schema_version === 1 && Array.isArray(p.teams) && !!p.bubble && !!p.bracket && !!p.accountability
const pct = (x: number | null | undefined) => typeof x === 'number' ? `${(x * 100).toFixed(x > 0 && x < 0.01 ? 1 : 0)}%` : '—'
const rank = (x: number | null) => x == null ? 'NR' : `#${x}`
const game = (g: Game | null) => g ? `${g.opponent}${g.opponent_committee_rank ? ` (#${g.opponent_committee_rank})` : ''} ${g.score}` : '—'
const views = [{ id: 'path', label: 'Team Path' }, { id: 'bubble', label: 'Bubble Résumés' }, { id: 'bracket', label: 'Bracket & Opponents' }, { id: 'accountability', label: 'Playoff Accountability' }] as const
const label = (s: string) => s.replace(/\b\w/g, c => c.toUpperCase())
const shortDate = (d?: string) => d && /^\d{4}-\d{2}-\d{2}/.test(d) ? new Date(`${d.slice(0, 10)}T12:00:00Z`).toLocaleDateString('en-US', { month: 'short', day: 'numeric', timeZone: 'UTC' }) : undefined
const count = (n: number) => n.toLocaleString('en-US')
function RulesCheck({ rules, q, published }: { rules: Rules; q: Qualification; published?: string }) {
  const n = q.outcomes ?? 0
  const title = rules.conference_title === 'possible' && rules.outcomes_with_conference_title != null ? `Possible (${count(rules.outcomes_with_conference_title)} of ${count(n)})` : label(rules.conference_title)
  const bid = rules.automatic_bid === 'possible' && rules.automatic_bid_condition ? rules.automatic_bid_condition : label(rules.automatic_bid)
  const fixed = rules.fixed_committee_order
  return <>
    <p><strong>Rules Check ({q.enumerated ? `All ${count(n)} Outcomes` : 'Not Enumerated'}):</strong> Conference Title {title} · Automatic Bid {bid} · Field {label(rules.field)}</p>
    {fixed && <p><strong>If the Committee's {published ? `${published} ` : ''}Order Held:</strong> in the field in {count(fixed.in_field)} of {count(fixed.outcomes)} outcomes; a first-round bye in {count(fixed.first_round_bye)}. An assumption, not a projection.</p>}
  </>
}

export default function PlayoffPaths({ initialTeam = '' }: { initialTeam?: string }) {
  const [data, failed] = usePublished<Packet>('v10-playoff-paths.json', valid)
  const postseason = usePostseason()
  // The paths packet is rebuilt by the full refresh; a verified final published since then (library facts or the
  // postseason file) is shown here as soon as it is published, never held back for that rebuild.
  const resultOf = (m: Matchup): Result | undefined => {
    if (m.result) return m.result
    const g = postseason?.games.find(x => x.completed && x.home_score != null && x.away_score != null && x.home === m.home && x.away === m.away)
    if (!g) return undefined
    return { winner: g.home_score! > g.away_score! ? g.home : g.away, home_score: g.home_score!, away_score: g.away_score!, status: 'final' }
  }
  // A final whose score this copy of the site does not show (the commercial copy withholds results its sources do
  // not permit there): it is reported as final, never as not yet played.
  const playedUnscored = (m: Matchup) => !!m.result_withheld || !!postseason?.games.some(x => x.completed && x.home === m.home && x.away === m.away)
  const names = data?.teams.map(t => t.team) ?? []
  const [team, setTeam] = useFavoriteSelection({ scope: 'playoff-path', eligible: names, fallback: names[0] || '', initial: initialTeam })
  const [view, setView] = useState<typeof views[number]['id']>('path')
  if (failed) return null
  if (!data) return null
  const t = data.teams.find(x => x.team === team) ?? data.teams[0]
  return <section className="notice playoff-paths" aria-label="Championship and Playoff Paths">
    <h3>Championship &amp; Playoff Paths</h3>
    <p>{data.status === 'official' ? 'Official selections are published; selection statuses below are official.' : 'Projection: the committee has not announced the field.'} Clinch and elimination statements come only from official facts and rules.</p>
    <label>View <select aria-label="Playoff path view" value={view} onChange={e => setView(e.target.value as typeof view)}>{views.map(v => <option key={v.id} value={v.id}>{v.label}</option>)}</select></label>
    {view === 'path' && t && <>
      <label>Team <select aria-label="Playoff path team" value={t.team} onChange={e => setTeam(e.target.value)}>{names.map(n => <option key={n}>{n}</option>)}</select></label>
      <p><strong>Conference Title · {label(t.conference_path.status)}:</strong> {t.conference_path.statement}</p>
      <p><strong>CFP Field · {label(t.cfp_path.status)}:</strong> {t.cfp_path.statement}</p>
      {!!t.cfp_path.routes?.length && <StatExplain label="Routes Into the Field"><ul>{t.cfp_path.routes.map(r => <li key={r}>{r}</li>)}</ul></StatExplain>}
      {t.rules_check && data.qualification && <RulesCheck rules={t.rules_check} q={data.qualification} published={shortDate(data.sources.committee_rankings.cfp_published_at)} />}
      <p><strong>Model Chances:</strong> Conference Title {pct(t.conference_title)} · CFP Field {pct(t.cfp_field)} · First-Round Bye {pct(t.first_round_bye)} · Committee {rank(t.committee_rank)} · Model {rank(t.model_rank)}</p>
      {t.own_games.map(g => <p key={g.game}><strong>{g.game}:</strong> with a win, CFP Field {pct(g.win.cfp_field)} and Bye {pct(g.win.first_round_bye)}; with a loss, CFP Field {pct(g.loss.cfp_field)} and Bye {pct(g.loss.first_round_bye)}.</p>)}
      {t.other_results.length ? <div className="table-wrap" tabIndex={0} role="region" aria-label="Results that help or hurt"><table><thead><tr><th scope="col">Result That Helps</th><th scope="col">Measure</th><th scope="col">If It Happens</th><th scope="col">If Not</th></tr></thead><tbody>
        {t.other_results.map(o => <tr key={o.game + o.measure}><th scope="row">{o.helps}</th><td>{o.measure === 'cfp_field' ? 'CFP Field' : 'Bye'}</td><td>{pct(o.if_helps)}</td><td>{pct(o.if_hurts)}</td></tr>)}
      </tbody></table></div> : <p>No other remaining result clearly changes this team’s chances.</p>}
    </>}
    {view === 'bubble' && <>
      <p>{data.bubble.rule}</p>
      <div className="table-wrap" tabIndex={0} role="region" aria-label="Bubble résumés"><table><thead><tr><th scope="col">Team</th><th scope="col">Committee</th><th scope="col">Model</th><th scope="col">Record</th><th scope="col">Top-25 Wins</th><th scope="col">Best Win</th><th scope="col">Worst Loss</th><th scope="col">Avg. Opponent Rating</th><th scope="col">Model Chance</th></tr></thead><tbody>
        {data.bubble.teams.map(r => <tr key={r.team}><th scope="row">{r.team}</th><td>{rank(r.committee_rank)}</td><td>{rank(r.model_rank)}</td><td>{r.record}</td><td>{r.wins_vs_committee_top25}</td><td>{game(r.best_win)}</td><td>{game(r.worst_loss)}</td><td>{r.average_opponent_rating ?? '—'}</td><td>{pct(r.cfp_field)}</td></tr>)}
      </tbody></table></div>
    </>}
    {view === 'bracket' && <>
      <p>{label(data.bracket.status)}. {data.bracket.method}</p>
      <div className="table-wrap" tabIndex={0} role="region" aria-label="First-round matchups"><table><thead><tr><th scope="col">First Round</th><th scope="col">Venue</th><th scope="col">Higher Seed Wins</th><th scope="col">Result</th><th scope="col">Strengths (Home / Away)</th></tr></thead><tbody>
        {data.bracket.matchups.map(m => <tr key={m.home_seed}><th scope="row">No. {m.away_seed} {m.away} at No. {m.home_seed} {m.home}</th><td>{m.venue}</td><td>{pct(m.home_win_probability)}</td><td>{(r => r ? `Final: ${m.away} ${r.away_score}, ${m.home} ${r.home_score} · ${r.winner} advances` : playedUnscored(m) ? 'Final (score not shown on this site)' : 'Not yet played')(resultOf(m))}</td><td>{m.teams.map(p => p.strengths.join(', ') || '—').join(' / ')}</td></tr>)}
      </tbody></table></div>
      <div className="table-wrap" tabIndex={0} role="region" aria-label="Quarterfinal byes"><table><thead><tr><th scope="col">Bye</th><th scope="col">Awaits</th><th scope="col">Quarterfinal Chance by Opponent (Neutral)</th></tr></thead><tbody>
        {data.bracket.byes.map(b => <tr key={b.seed}><th scope="row">No. {b.seed} {b.team}</th><td>{b.awaits}</td><td>{Object.entries(b.quarterfinal_win_probability).map(([o, p]) => `vs ${o} ${pct(p)}`).join(' · ')}</td></tr>)}
      </tbody></table></div>
    </>}
    {view === 'accountability' && <>
      <p><strong>{label(data.accountability.status)}:</strong> {data.accountability.statement}</p>
      {data.accountability.status === 'scored' && <ul>
        <li>Field Brier Score: {String(data.accountability.field_brier_score)}</li>
        <li>Projected and Selected: {(data.accountability.projected_teams_selected as string[]).join(', ') || 'None'}</li>
        <li>Projected but Not Selected: {(data.accountability.projected_not_selected as string[]).join(', ') || 'None'}</li>
        <li>Selected but Not Projected: {(data.accountability.selected_not_projected as string[]).join(', ') || 'None'}</li>
        <li>Exact Seeds: {(data.accountability.exact_seeds as string[]).join(', ') || 'None'}</li>
      </ul>}
    </>}
    <StatExplain label="How These Paths Are Built"><p>{data.method.assumptions}</p><p>{data.method.impacts}</p><p>{data.method.deterministic}</p><p>{data.method.zero}</p>{data.qualification && <><p>{data.qualification.basis}. {data.qualification.fixed_committee_order}</p><p>Simulation cross-check: {data.qualification.simulation_cross_check.passed ? 'every proven statement agrees with the simulated seasons.' : `${data.qualification.simulation_cross_check.contradictions.length} disagreement(s) found.`}</p></>}{data.limitations.map(l => <p key={l}>{l}</p>)}<a href={`${import.meta.env.BASE_URL}v10-playoff-paths.json`}>Supporting Paths Data</a></StatExplain>
  </section>
}
