import { useEffect, useState } from 'react'

// V10 personnel context (v10-personnel.json): descriptive and within documented coverage; unknown stays unknown.
type Team = { head_coach: 'continuing' | 'new' | 'unknown'; roster_retention: number | null; starting_quarterback: string | null; availability: string | null }
type Payload = { schema: string; season: number; teams: Record<string, Team> }
let pending: Promise<Payload> | undefined
function load() {
  pending ??= fetch(import.meta.env.BASE_URL + 'v10-personnel.json', { cache: 'no-store' }).then(async r => {
    if (!r.ok || !r.headers.get('content-type')?.includes('json')) throw Error('Not published')
    const p = await r.json()
    if (p.schema !== 'v10-personnel/1' || !p.teams) throw Error('Invalid contract')
    return p as Payload
  }).catch(error => { pending = undefined; throw error })
  return pending
}
const coach = { continuing: 'Continuing Head Coach', new: 'First-Season Head Coach', unknown: 'Head Coach Status Unknown' }

export default function PersonnelContext({ team }: { team: string }) {
  const [data, setData] = useState<Payload | null>(null)
  useEffect(() => { let active = true; load().then(p => { if (active) setData(p) }).catch(() => undefined); return () => { active = false } }, [])
  const t = data?.teams[team]
  if (!t) return null
  return <details className="profile-more personnel-context"><summary>Personnel · {coach[t.head_coach]}</summary>
    <dl className="team-outlook-answers">
      <div><dt>Head Coach</dt><dd>{coach[t.head_coach]} ({data!.season}, by the coach credited with most of the season).</dd></div>
      <div><dt>Roster Retention</dt><dd>{t.roster_retention == null ? 'Unknown' : `${Math.round(t.roster_retention * 100)}% of last season's listed roster returned (membership, not playing production).`}</dd></div>
      <div><dt>Starting Quarterback</dt><dd>{t.starting_quarterback ?? 'Unknown — no verified official source is retained; passing attempts alone do not establish a starter.'}</dd></div>
      <div><dt>Availability</dt><dd>{t.availability ?? 'Unknown — official availability reports are not retained.'}</dd></div>
    </dl>
    <p><small>Context only: personnel never adjusts a prediction without a completed study and owner approval.</small></p>
  </details>
}
