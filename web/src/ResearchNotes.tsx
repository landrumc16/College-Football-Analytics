// Research notes: reviewed autonomous research shown where fans already look (Home, Teams, Rankings, Compare,
// Research). A note is a headline and one or two sentences; evidence, method, limits and open questions sit behind
// one expandable control. Nothing renders when no reviewed knowledge is published.
import { useState } from 'react'
import { CATEGORY_LABEL, claimsFor, forMatchup, forTeam, recent, search, useResearchKnowledge } from './researchKnowledge'
import type { ResearchNote } from './researchKnowledge'
import './research-notes.css'

const EVIDENCE: Record<string, string> = { V: 'official document', D: 'retained game data', C: 'master catalog', P: 'unopened report', I: 'researcher inference', U: 'unknown' }

export function NoteCard({ note, team }: { note: ResearchNote; team?: string }) {
  const claims = claimsFor(note, team)
  return <article className="research-note" aria-label={note.headline}>
    <p className="research-note-headline">{note.headline}</p>
    <p className="research-note-summary">{note.summary}</p>
    <p className="research-note-meta"><span>{note.verification}</span><span>{note.period}</span>{note.confidence && <span>{note.confidence} confidence</span>}</p>
    <details className="research-note-more"><summary>Evidence & Limits</summary>
      {note.qualifications.length > 0 && <p><strong>Reviewer qualification:</strong> {note.qualifications.join(' ')}</p>}
      <ul className="research-note-claims">{claims.map(c => <li key={c.text}><span className="research-note-label">{c.label}</span> {c.text} <small>({c.period}{c.evidence.length ? ' · ' + c.evidence.map(e => EVIDENCE[e] ?? e).join(', ') : ''})</small></li>)}</ul>
      {note.method && <p><strong>How we checked:</strong> {note.method}</p>}
      {note.limitations.length > 0 && <><p><strong>What could make this wrong</strong></p><ul>{note.limitations.slice(0, 4).map(l => <li key={l}>{l}</li>)}</ul></>}
      {note.open_questions.length > 0 && <><p><strong>Still unknown</strong></p><ul>{note.open_questions.map(q => <li key={q}>{q}</li>)}</ul></>}
      <p><small>Question studied: {note.question} · <a href={note.record_url} target="_blank" rel="noreferrer">Full research record</a></small></p>
    </details>
  </article>
}

function Group({ notes, team }: { notes: ResearchNote[]; team?: string }) {
  return <div className="research-notes">{notes.map(n => <NoteCard key={n.id} note={n} team={team} />)}</div>
}

/** Home: one line inside Program Spotlight (the homepage has almost no room left within two phone screens), favorite
 * schools' findings first. The line opens Research, where the finding, its evidence and its limits are shown. */
export function HomeResearch({ favorites, onOpen }: { favorites: string[]; onOpen: () => void }) {
  const k = useResearchKnowledge()
  if (!k?.notes.length) return null
  const mine = k.notes.find(n => n.teams.some(t => favorites.includes(t)))
  const lead = mine ?? recent(k, 1)[0]
  const count = `${k.notes.length} reviewed ${k.notes.length === 1 ? 'finding' : 'findings'}`
  return <button className="editorial-research" onClick={onOpen} aria-label={`Research Desk: ${lead.headline}. ${count}.`}>
    <small>RESEARCH DESK</small><span>{lead.headline}</span><span aria-hidden="true">↗</span></button>
}

/** Teams: reviewed findings about this school, grouped by football category. */
export function TeamResearch({ team }: { team: string }) {
  const k = useResearchKnowledge(); const notes = forTeam(k, team)
  if (!notes.length) return null
  const groups = [...new Set(notes.flatMap(n => n.categories))]
  return <details className="profile-more research-team" open><summary>What Our Research Says · {notes.length}</summary>
    {groups.map(g => <div key={g}><h4>{CATEGORY_LABEL[g] ?? g}</h4><Group notes={notes.filter(n => n.categories.includes(g))} team={team} /></div>)}
  </details>
}

/** Compare / Playoffs matchups: findings about either school plus league-wide findings about style and matchups. */
export function MatchupResearch({ home, away }: { home: string; away: string }) {
  const k = useResearchKnowledge(); const notes = forMatchup(k, home, away)
  if (!notes.length || home === away) return null
  const team = notes.filter(n => n.teams.includes(home) || n.teams.includes(away)); const league = notes.filter(n => !team.includes(n))
  return <details className="profile-more research-matchup"><summary>Research Behind This Matchup · {notes.length}</summary>
    {team.length > 0 && <Group notes={team} />}
    {league.length > 0 && <><h4>League-wide findings that apply</h4><Group notes={league} /></>}
  </details>
}

/** Playoffs: reviewed findings behind the opening-round matchups (official or projected), school-specific findings per
 *  game and league-wide findings once. Findings are context; seeds, odds and forecasts are unchanged by them. */
export function PlayoffResearch({ matchups }: { matchups: { home: string; away: string; home_seed: number; away_seed: number }[] }) {
  const k = useResearchKnowledge()
  if (!k?.notes.length || !matchups.length) return null
  const games = matchups.map(m => ({ ...m, notes: k.notes.filter(n => n.teams.includes(m.home) || n.teams.includes(m.away)) })).filter(g => g.notes.length)
  const league = forMatchup(k, '', '').filter(n => n.scope === 'league')
  const total = new Set([...games.flatMap(g => g.notes), ...league]).size
  if (!total) return null
  return <details className="profile-more research-playoffs"><summary>Research Behind These Matchups · {total}</summary>
    <p className="page-deck">Context for reading the bracket. Seeds, playoff odds and forecasts are unchanged by research findings.</p>
    {games.map(g => <div key={g.home_seed}><h4>No. {g.away_seed} {g.away} at No. {g.home_seed} {g.home}</h4><Group notes={g.notes} /></div>)}
    {league.length > 0 && <><h4>League-wide findings that apply</h4><Group notes={league} /></>}
  </details>
}

/** Rankings: research context for the selected school, or league-wide trajectory and identity findings. */
export function RankingResearch({ team }: { team?: string }) {
  const k = useResearchKnowledge()
  const notes = team ? forTeam(k, team) : (k?.notes ?? []).filter(n => n.scope === 'league' && n.categories.some(c => ['trajectory', 'identity', 'evolution', 'coaching'].includes(c)))
  if (!notes.length) return null
  return <details className="profile-more research-rankings"><summary>Research Context{team ? ` · ${team}` : ''} · {notes.length}</summary>
    <p className="page-deck">Context for reading the table. Rankings and ratings are unchanged by research findings.</p><Group notes={notes.slice(0, 4)} team={team} /></details>
}

/** Research: the searchable library of reviewed findings, plus withdrawn findings and what is awaiting review. */
export function ResearchLibrary() {
  const k = useResearchKnowledge(); const [query, setQuery] = useState('')
  if (!k) return null
  const results = query ? search(k, query) : k.notes
  return <section className="notice research-library" aria-label="Research discoveries"><h2>Research Discoveries</h2>
    <p className="page-deck">{k.notes.length} reviewed {k.notes.length === 1 ? 'finding' : 'findings'} · {k.held.length} awaiting independent review · updated {new Date(k.generated_at).toLocaleString()}</p>
    <label className="research-search">Search findings<input type="search" value={query} onChange={e => setQuery(e.target.value)} placeholder="Team, topic or question" /></label>
    {results.length ? <Group notes={results} /> : <p role="status">No reviewed findings match.</p>}
    {k.withdrawn.length > 0 && <details className="profile-more"><summary>Withdrawn After Review · {k.withdrawn.length}</summary><ul>{k.withdrawn.map(w => <li key={w.id}>{w.question} — {Array.isArray(w.reason) ? w.reason.join(' ') : w.reason}</li>)}</ul></details>}
    <details className="profile-more"><summary>How Research Reaches This Page</summary><p>{k.policy}</p><p>Research desks choose questions, investigate retained data and official documents, and file findings. A different desk then re-runs and challenges each finding. Only findings that pass that review appear in the app. Each one is labelled as a documented fact, a pattern in the data, a disputed claim or an open question.</p></details>
  </section>
}
