import { titleCase } from './titleCase'
import { useEffect, useState, type ReactNode } from 'react'
import { rich } from './richText'
import './stat-explain.css'

/** One-sentence plain-English takeaway shown above a group of visible statistics. */
export function Takeaway({ children }: { children: ReactNode }) {
  return <p className="stat-takeaway">{children}</p>
}

/** The standard collapsed explanation shown below a group of statistics. */
export function StatExplain({ children, label = 'What Do These Numbers Mean?' }: { children: ReactNode; label?: string }) {
  return <details className="stat-explain"><summary>{titleCase(label)}</summary><div className="stat-explain-body">{children}</div></details>
}

let explanations: Promise<Record<string, string[]>> | undefined
/** A standard explanation whose paragraphs are published data (explanations.json), loaded once per page. */
export function Explain({ id, vars }: { id: string; vars?: Record<string, string | number> }) {
  const [text, setText] = useState<string[]>()
  useEffect(() => {
    let active = true
    ;(explanations ??= fetch(import.meta.env.BASE_URL + 'explanations.json').then(r => r.json()).catch(() => ({}))).then(c => { if (active) setText(c[id]) })
    return () => { active = false }
  }, [id])
  return text ? <StatExplain>{text.map(p => <p key={p}>{rich(p, vars)}</p>)}</StatExplain> : null
}
