import { usePublished } from './usePublished'

// Ranking depth is rendered from prepared text in hype-ranking-depth.json (built by scripts/build_ranking_depth.py),
// so the page code stays small: one panel, one table-cell helper and one guide for every program, poll and view.
type Show = { head: string; say: string; now?: string; tiles: (string | number)[]; detail: string[]; rows: string[][]; cells: string[] }
type Copy = { tiles: string[]; columns: string[]; table: string[]; details: string; method_title: string; guides: Record<string, string[]> }
export type Depth = { method: string; copy: Copy; views: Record<string, { programs: Record<string, { show: Record<string, Show> }> }> }

export const useDepth = () => usePublished<Depth>('hype-ranking-depth.json', d => !!d?.copy)[0]
const rich = (text: string, vars: Record<string, string | number>) => text.replace(/\{(\w+)\}/g, (_, k) => String(vars[k] ?? '')).split('**').map((t, i) => i % 2 ? <strong key={i}>{t}</strong> : t)
export const Guide = ({ g, vars }: { g: string[]; vars: Record<string, string | number> }) => <div className="table-guide"><p>{rich(g[0], vars)}</p><details><summary>{g[1]}</summary><p>{rich(g[2], vars)}</p></details></div>
export const depthCells = (depth: Depth, mode: string, team: string, poll: string) => (depth.views[mode]?.programs[team]?.show[poll]?.cells ?? ['N/A', 'N/A', 'N/A']).map((c, i) => <td key={i}>{c}</td>)

export function DepthPanel({ team, depth, mode, poll }: { team: string; depth: Depth; mode: string; poll: string }) {
  const d = depth.views[mode]?.programs[team]?.show[poll]
  if (!d) return null
  const c = depth.copy
  return <section className="accuracy-summary" aria-label={`Ranking depth for ${team}`}>
    <h3>{team} · {d.head}</h3><p><strong>{d.say}</strong></p>{d.now && <p>{d.now}</p>}
    <div className="team-profile-grid">{c.tiles.map((k, i) => <div className="team-profile-tile" key={k}><small>{k}</small><strong>{d.tiles[i]}</strong></div>)}</div>
    <details><summary>{c.details}</summary>{d.detail.map(t => <p key={t}>{t}</p>)}
      <div className="table-wrap"><table><thead><tr>{c.columns.map(h => <th key={h}>{h}</th>)}</tr></thead><tbody>{d.rows.map(r => <tr key={r[0]}>{r.map((v, i) => <td key={i}>{v}</td>)}</tr>)}</tbody></table></div>
</details>
    <details><summary>{c.method_title}</summary><p>{depth.method}</p></details>
  </section>
}
