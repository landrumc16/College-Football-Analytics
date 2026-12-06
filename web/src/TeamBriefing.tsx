import { createContext, useContext, useEffect, useId, useMemo, useState } from 'react'
import { ask, SUPPORTED_FORMS } from './analyst'
import { briefing, changesSince, snapshot, type AccountabilityLike, type Link, type NationalLike, type OutlookLike, type PathsLike,
  type PersonnelLike, type PollLike, type ReportLike, type Snapshot, type Sources } from './briefing'
import { usePublished } from './usePublished'
import { ProvisionalFinal, teamFinal, useProvisionalFinals } from './provisionalFinals'
import './team-briefing.css'

// V10 M9: the compact favorite-team briefing on Home (inside the existing My Teams intelligence brief), what changed
// since the last visit, and the Structured Football Analyst (free-text questions; also reached from the school search).
// Last-visit snapshots live under their own keys; the saved-team list and its storage are unchanged.
const LAST_VISIT = 'cfb-last-visit-v1'
const BASELINE = 'cfb-last-visit-baseline-v1'     // this session's comparison point, so a reload keeps showing changes
const SCOPE = 'cfb-briefing-scope-v1'
const read = (store: 'localStorage' | 'sessionStorage', key: string) => { try { return JSON.parse(window[store].getItem(key) || 'null') } catch { return null } }
const write = (store: 'localStorage' | 'sessionStorage', key: string, value: unknown) => { try { window[store].setItem(key, JSON.stringify(value)) } catch { /* storage unavailable */ } }

export type BriefingValue = { report: ReportLike; poll: PollLike; saved: string[]; onOpen: (link: Link, team: string) => void }
export const BriefingContext = createContext<BriefingValue | null>(null)

function useBaseline(): Record<string, Snapshot> {
  const [baseline] = useState<Record<string, Snapshot>>(() => {
    const session = read('sessionStorage', BASELINE)
    if (session) return session
    const saved = read('localStorage', LAST_VISIT) || {}
    write('sessionStorage', BASELINE, saved)
    return saved
  })
  return baseline
}

function useSources(value: BriefingValue | null): Sources | null {
  const [paths] = usePublished<NonNullable<PathsLike>>('v10-playoff-paths.json', p => Array.isArray(p?.teams))
  return useMemo(() => value ? { report: value.report, poll: value.poll, paths } : null, [value, paths])
}

/** Home > My Teams: one compact line per saved team's playoff picture, changes since the last visit, and the Analyst. */
export function HomeBriefing({ team, strength, onUnderstand }: { team: string; strength?: string; onUnderstand: () => void }) {
  const value = useContext(BriefingContext)
  const sources = useSources(value)
  const baseline = useBaseline()
  const [scope, setScope] = useState<'all' | 'first'>(() => read('localStorage', SCOPE) === 'first' ? 'first' : 'all')
  const [open, setOpen] = useState(false)
  const saved = value?.saved ?? []
  // A favorite's newest final appears in its line at once (provisional or verified), before the report includes it.
  const finals = useProvisionalFinals(value?.report.schedule)
  const current = useMemo(() => sources ? Object.fromEntries(saved.map(t => [t, snapshot(t, sources)]).filter(([, s]) => s)) as Record<string, Snapshot> : {}, [saved, sources])
  useEffect(() => { if (Object.keys(current).length) write('localStorage', LAST_VISIT, { ...(read('localStorage', LAST_VISIT) || {}), ...current }) }, [current])
  if (!value || !sources) return null
  const lead = briefing(team, sources)
  const changeCount = saved.reduce((n, t) => n + changesSince(baseline[t], current[t], value.report).length, 0)
  const followed = scope === 'first' ? saved.slice(0, 1) : saved
  // One collapsed line on Home: the summary carries the lead team's headline (its strength opens with the briefing); the existing team row below already opens
  // its profile, so the brief adds no second profile button and no extra lines until it is opened.
  return <div className="intelligence-brief home-briefing" aria-label={`${team} briefing`} role="group">
    <details className="team-briefing" onToggle={e => setOpen((e.target as HTMLDetailsElement).open)}>
      <summary aria-label={`${team}: ${lead.headline}. My Teams Briefing: ${changeCount ? `${changeCount} change${changeCount === 1 ? '' : 's'} since your last visit` : 'no changes since your last visit'}`}>
        <span><strong>{team}</strong> · {lead.headline}</span>
        {teamFinal(finals, team) && <ProvisionalFinal event={teamFinal(finals, team)!} team={team} compact inline />}
        {' · '}<span className="briefing-open">Briefing{changeCount ? <span className="briefing-count"> · {changeCount} New</span> : null}</span></summary>
      {open && <div className="briefing-body">
        {saved.length > 1 && <label className="briefing-scope">Brief <select aria-label="Teams to brief" value={scope} onChange={e => { const v = e.target.value as 'all' | 'first'; setScope(v); write('localStorage', SCOPE, v) }}><option value="all">All My Teams</option><option value="first">First Team Only</option></select></label>}
        {followed.map(t => {
          const b = briefing(t, sources)
          const changes = changesSince(baseline[t], current[t], value.report)
          return <article key={t} className="briefing-card" aria-label={`${t} briefing details`}>
            {t !== team ? <p><strong>{t}</strong> · {b.headline}</p> : strength && <p className="briefing-strength"><strong>Strength {strength}</strong></p>}
            {t !== team && teamFinal(finals, t) && <ProvisionalFinal event={teamFinal(finals, t)!} team={t} />}
            {b.path && <p>{b.path}</p>}
            <p className="briefing-changes"><strong>Since Your Last Visit:</strong> {!baseline[t] ? 'First visit saved in this browser; changes appear next time.' : changes.length ? changes.map(c => c.text).join(' · ') : 'No changes.'}</p>
            <p className="briefing-links"><button type="button" onClick={() => t === team ? onUnderstand() : value.onOpen({ label: 'Profile', tab: 'profile' }, t)}>{t === team ? 'Understand This Team' : 'Team Profile'}</button> <button type="button" onClick={() => value.onOpen({ label: 'Paths', tab: 'cfp' }, t)}>Playoff Path</button></p>
          </article>
        })}
        <p className="briefing-note">Strength is the official model rating. Recent samples describe current play; they do not change the official forecast.</p>
        <FootballAnalyst />
      </div>}
    </details>
  </div>
}

/** The Structured Football Analyst: type a question; answers come only from published evidence. */
export function FootballAnalyst({ initialQuestion = '', onClose }: { initialQuestion?: string; onClose?: () => void }) {
  const value = useContext(BriefingContext)
  const base = useSources(value)
  const baseline = useBaseline()
  const [outlook] = usePublished<NonNullable<OutlookLike>>('v10-team-outlook.json', o => Array.isArray(o?.teams))
  const [accountability] = usePublished<NonNullable<AccountabilityLike>>('v10-model-accountability.json', a => !!a)
  const [national] = usePublished<NonNullable<NationalLike>>('v10-national.json', n => !!n?.history)
  const [personnel] = usePublished<NonNullable<PersonnelLike>>('v10-personnel.json', p => !!p?.teams)
  const [draft, setDraft] = useState(initialQuestion)
  const [question, setQuestion] = useState(initialQuestion)
  useEffect(() => { setDraft(initialQuestion); setQuestion(initialQuestion) }, [initialQuestion])
  const id = useId()
  if (!value || !base) return null
  const sources: Sources = { ...base, outlook, accountability, national, personnel }
  const schools = value.report.rankings.map(r => r.team)
  const reply = question.trim() ? ask(question, schools, value.saved[0] ?? null, sources, t => baseline[t]) : null
  const r = reply?.result
  return <section className="football-analyst" aria-label="Football Analyst">
    <form className="analyst-form" onSubmit={e => { e.preventDefault(); setQuestion(draft) }}>
      <label htmlFor={`${id}-q`}>Ask the Football Analyst</label>
      <div className="analyst-row">
        <input id={`${id}-q`} type="text" value={draft} onChange={e => setDraft(e.target.value)} placeholder="How does Texas Tech match up with Utah?" autoComplete="off" enterKeyHint="search" />
        <button type="submit">Ask</button>
      </div>
    </form>
    {reply && <div className="analyst-answer" aria-live="polite">
      {reply.parsed.declined ? <><p><strong>Not Supported:</strong> {reply.parsed.declined}</p><p>Try a supported question below.</p></>
        : r && <>
          {reply.parsed.usedFavorite && <p className="analyst-context">Using your saved team, {reply.parsed.teams[0]}.</p>}
          <p><strong>Answer:</strong> {r.answer}</p>
          {r.evidence.length > 0 && <p><strong>Evidence:</strong> {r.evidence.map(e => `${e.source} · ${e.field}: ${e.value}`).join('; ')}</p>}
          <p><strong>Uncertainty:</strong> {r.uncertainty}</p>
          <p><strong>Freshness:</strong> {r.freshness}</p>
          <button type="button" onClick={() => { onClose?.(); value.onOpen(r.link, r.team) }}>{r.link.label}</button>
        </>}
    </div>}
    <details className="analyst-forms"><summary>Supported Questions</summary><ul>{SUPPORTED_FORMS.map(f => <li key={f}><button type="button" onClick={() => { setDraft(f); setQuestion(f) }}>{f}</button></li>)}</ul>
      <p>Answers use only published data: forecasts, playoff paths, team outlooks, historical comparisons, personnel records and accountability. Anything not published stays unknown.</p></details>
  </section>
}
