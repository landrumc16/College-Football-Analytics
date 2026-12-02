import type { MonitorStatus } from './dataFreshness'

// Research → Data Sources: application health from monitor-status.json (V10-2.3). Integrity audit results and the
// publication-latency objective with its full denominator; missed and unmeasured publications are shown, never hidden.
const label: Record<string, string> = {
  contracts: 'Published Files Match Their Data Contracts', records_vs_results: 'Team Records Match Game Results',
  polls_complete: 'Published Polls Are Complete', rapid_results_valid: 'Fast Results Refer to Known Games',
  postseason_unique: 'Postseason Games Are Not Duplicated', live_deploy_record: 'Live Deployment Record Is Valid',
  live_is_current: 'Live Site Shows the Latest Data', live_data_matches_repository: 'Live Data Matches the Repository',
}
const pct = (v: number | null | undefined) => v == null ? '—' : `${Math.round(v * 1000) / 10}%`

export default function ApplicationHealth({ status }: { status?: MonitorStatus }) {
  const health = status?.health
  if (!health) return null
  const checks = health.integrity?.checks ?? []
  const failing = checks.filter(c => !c.ok)
  const lat = health.latency
  return <details className="research-topic">
    <summary>Application Health</summary>
    <section className="accuracy-summary" aria-label="Application health">
      <strong>Data Integrity · {health.integrity?.ok == null ? 'Not Checked' : failing.length ? `${failing.length} of ${checks.length} Checks Failing` : `All ${checks.length} Checks Passing`}</strong>
      <ul>{checks.map(c => <li key={c.id}>{c.ok ? '✓' : '✗'} {label[c.id] ?? c.id}{!c.ok && c.detail ? ` — ${c.detail}` : ''}</li>)}</ul>
      {lat && !lat.error && <>
        <strong>Publication Speed · Last {lat.window_days ?? 14} Days</strong>
        <p>Objective: at least 95% of completed FBS results and new ranking releases live within {Math.round((lat.target_seconds ?? 300) / 60)} minutes of official availability.
          Status: {lat.objective_status === 'met' ? 'Met' : lat.objective_status === 'not met' ? 'Not Met' : 'Not Yet Verified (insufficient evidence)'}.</p>
        <div className="table-wrap"><table><thead><tr><th>Items</th><th>Due</th><th>Within 5 Min</th><th>Late</th><th>Unmeasured</th><th>Missed</th></tr></thead>
          <tbody>{(['game', 'ranking'] as const).map(kind => { const c = lat.by_kind?.[kind]; return c && <tr key={kind}>
            <td>{kind === 'game' ? 'Game Results' : 'Ranking Releases'}</td><td>{c.within + c.late + c.unbounded + (c.unmeasured ?? 0) + c.missed}</td>
            <td>{c.within}</td><td>{c.late}</td><td>{c.unbounded + (c.unmeasured ?? 0)}</td><td>{c.missed}</td></tr> })}</tbody></table></div>
        <small>Within 5 minutes: {pct(lat.within_share)} of {lat.denominator ?? 0} due items. Missed and unmeasured items stay in the count.
          {lat.outages ? ` Source outages recorded: ${lat.outages}.` : ''}</small>
      </>}
    </section>
  </details>
}
