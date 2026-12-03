import { useEffect, useMemo, useState } from 'react'
import { answer, briefing, changesSince, QUESTIONS, snapshot, type AccountabilityLike, type Link, type OutlookLike, type PathsLike, type PollLike,
  type QuestionId, type ReportLike, type Snapshot, type Sources } from './briefing'
import { usePublished } from './usePublished'
import './team-briefing.css'

// V10 M9: compact briefings for saved teams, what changed since the last visit, and the Structured Football Analyst.
// Last-visit snapshots live under their own key; the saved-team list and its storage are unchanged.
const LAST_VISIT = 'cfb-last-visit-v1'
const BASELINE = 'cfb-last-visit-baseline-v1'     // this session's comparison point, so a reload keeps showing changes
const SCOPE = 'cfb-briefing-scope-v1'
const read = (store: 'localStorage' | 'sessionStorage', key: string) => { try { return JSON.parse(window[store].getItem(key) || 'null') } catch { return null } }
const write = (store: 'localStorage' | 'sessionStorage', key: string, value: unknown) => { try { window[store].setItem(key, JSON.stringify(value)) } catch { /* storage unavailable */ } }

function useLastVisit(teams: string[], sources: Sources) {
  const current = useMemo(() => Object.fromEntries(teams.map(t => [t, snapshot(t, sources)]).filter(([, s]) => s)) as Record<string, Snapshot>, [teams, sources])
  const [baseline] = useState<Record<string, Snapshot>>(() => {
    const session = read('sessionStorage', BASELINE)
    if (session) return session
    const saved = read('localStorage', LAST_VISIT) || {}
    write('sessionStorage', BASELINE, saved)
    return saved
  })
  useEffect(() => { if (Object.keys(current).length) write('localStorage', LAST_VISIT, { ...(read('localStorage', LAST_VISIT) || {}), ...current }) }, [current])
  return baseline
}

export default function TeamBriefing({ report, poll, saved, onOpen }: { report: ReportLike; poll: PollLike; saved: string[]; onOpen: (link: Link, team: string) => void }) {
  const [paths] = usePublished<NonNullable<PathsLike>>('v10-playoff-paths.json', p => Array.isArray(p?.teams))
  const [scope, setScope] = useState<'all' | 'first'>(() => read('localStorage', SCOPE) === 'first' ? 'first' : 'all')
  const [asking, setAsking] = useState(false)
  const [open, setOpen] = useState(false)
  const followed = scope === 'first' ? saved.slice(0, 1) : saved
  const sources: Sources = useMemo(() => ({ report, poll, paths }), [report, poll, paths])
  const baseline = useLastVisit(saved, sources)
  const changeCount = saved.reduce((n, team) => n + changesSince(baseline[team], snapshot(team, sources), report).length, 0)
  // Lives in the app menu: available from every destination and adds no height to the approved Home (two phone screens).
  return <details className="team-briefing" onToggle={e => setOpen((e.target as HTMLDetailsElement).open)}>
    <summary aria-label={saved.length ? `Team briefings and analyst: ${changeCount ? `${changeCount} change${changeCount === 1 ? '' : 's'} since your last visit` : 'no changes since your last visit'}` : 'Ask the Football Analyst'}>{saved.length ? <>My Teams Briefing{changeCount ? <span className="briefing-count"> · {changeCount} New</span> : null}</> : 'Ask the Football Analyst'}</summary>
    {open && saved.length > 0 && <section aria-label="Team Briefings">
      {saved.length > 1 && <label className="briefing-scope">Brief <select aria-label="Teams to brief" value={scope} onChange={e => { const v = e.target.value as 'all' | 'first'; setScope(v); write('localStorage', SCOPE, v) }}><option value="all">All My Teams</option><option value="first">First Team Only</option></select></label>}
      {followed.map(team => {
        const b = briefing(team, sources)
        const changes = changesSince(baseline[team], snapshot(team, sources), report)
        return <article key={team} className="briefing-card" aria-label={`${team} briefing`}>
          <p><strong>{team}</strong> · {b.headline}</p>
          {b.path && <p>{b.path}</p>}
          <p className="briefing-changes"><strong>Since Your Last Visit:</strong> {!baseline[team] ? 'First visit saved in this browser; changes appear next time.' : changes.length ? changes.map(c => c.text).join(' · ') : 'No changes.'}</p>
          <p className="briefing-links"><button type="button" onClick={() => onOpen({ label: 'Profile', tab: 'profile' }, team)}>Team Profile</button> <button type="button" onClick={() => onOpen({ label: 'Paths', tab: 'cfp' }, team)}>Playoff Path</button></p>
        </article>
      })}
    </section>}
    {open && (saved.length ? <details className="football-analyst" onToggle={e => setAsking((e.target as HTMLDetailsElement).open)}>
      <summary>Ask the Football Analyst</summary>
      {asking && <Analyst report={report} poll={poll} paths={paths} saved={saved} baseline={baseline} onOpen={onOpen} />}
    </details> : <Analyst report={report} poll={poll} paths={paths} saved={saved} baseline={baseline} onOpen={onOpen} />)}
  </details>
}

function Analyst({ report, poll, paths, saved, baseline, onOpen }: { report: ReportLike; poll: PollLike; paths: PathsLike; saved: string[]; baseline: Record<string, Snapshot>; onOpen: (link: Link, team: string) => void }) {
  const [outlook] = usePublished<NonNullable<OutlookLike>>('v10-team-outlook.json', o => Array.isArray(o?.teams))
  const [accountability] = usePublished<NonNullable<AccountabilityLike>>('v10-model-accountability.json', a => !!a)
  const teams = useMemo(() => [...saved, ...report.rankings.map(r => r.team).filter(t => !saved.includes(t)).sort((a, b) => a.localeCompare(b))], [report, saved])
  const [team, setTeam] = useState(teams[0] ?? '')
  const [question, setQuestion] = useState<QuestionId>('playoff')
  const result = team ? answer(question, team, { report, poll, paths, outlook, accountability }, baseline[team]) : null
  return <div className="analyst-body">
    <p>Choose a team and a question. Answers come only from published evidence; anything not published stays unknown.</p>
    <div className="analyst-controls">
      <label>Team <select aria-label="Analyst team" value={team} onChange={e => setTeam(e.target.value)}>{teams.map(t => <option key={t}>{t}</option>)}</select></label>
      <label>Question <select aria-label="Analyst question" value={question} onChange={e => setQuestion(e.target.value as QuestionId)}>{QUESTIONS.map(q => <option key={q.id} value={q.id}>{q.label}</option>)}</select></label>
    </div>
    {result && <div className="analyst-answer" aria-live="polite">
      <p><strong>Answer:</strong> {result.answer}</p>
      {result.evidence.length > 0 && <p><strong>Evidence:</strong> {result.evidence.map(e => `${e.source} · ${e.field}: ${e.value}`).join('; ')}</p>}
      <p><strong>Uncertainty:</strong> {result.uncertainty}</p>
      <p><strong>Freshness:</strong> {result.freshness}</p>
      <button type="button" onClick={() => onOpen(result.link, team)}>{result.link.label}</button>
    </div>}
  </div>
}
