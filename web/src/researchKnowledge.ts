// Reviewed research knowledge (research-knowledge.json, produced by research_publication.py). Only findings that a
// different research session independently reviewed are published. Fails closed: when the file is missing or does not
// match this contract, every research panel renders nothing and the rest of the application is unchanged.
import { useEffect, useState } from 'react'

export type ResearchClaim = { text: string; label: string; period: string; teams: string[]; evidence: string[] }
export type ResearchNote = {
  id: string; headline: string; summary: string; question: string; categories: string[]; teams: string[]
  scope: 'team' | 'league'; period: string; finished_at: string | null; verdict: string; confidence: string | null
  verification: string; reviewed_at: string | null; qualifications: string[]; claims: ResearchClaim[]
  method: string | null; limitations: string[]; open_questions: string[]; record_url: string; version: number
}
export type ResearchKnowledge = {
  schema_version: 1; generated_at: string; journal_commit: string; governance_tree: string; policy: string
  notes: ResearchNote[]; withdrawn: { id: string; question: string; reason: string | string[] }[]; held: { id: string; reason: string }[]
}

export const CATEGORY_LABEL: Record<string, string> = {
  identity: 'Identity & Style', offense: 'Offense', defense: 'Defense', coaching: 'Coaching', personnel: 'Personnel',
  evolution: 'Program Evolution', trajectory: 'Trajectory', matchup: 'Matchups', history: 'History', accountability: 'Forecast Accountability',
}

export function validKnowledge(doc: unknown): doc is ResearchKnowledge {
  const d = doc as ResearchKnowledge
  return !!d && d.schema_version === 1 && Array.isArray(d.notes) && Array.isArray(d.withdrawn) &&
    d.notes.every(n => typeof n.id === 'string' && typeof n.headline === 'string' && Array.isArray(n.claims) && Array.isArray(n.teams))
}

let pending: Promise<ResearchKnowledge | null> | undefined
export function loadResearchKnowledge(): Promise<ResearchKnowledge | null> {
  pending ??= fetch(import.meta.env.BASE_URL + 'research-knowledge.json', { cache: 'no-store' })
    .then(r => r.ok && r.headers.get('content-type')?.includes('json') ? r.json() : null)
    .then(d => validKnowledge(d) ? d : null)
    .catch(() => null)
  return pending
}

export function useResearchKnowledge() {
  const [data, setData] = useState<ResearchKnowledge | null>(null)
  useEffect(() => { let active = true; loadResearchKnowledge().then(d => { if (active) setData(d) }); return () => { active = false } }, [])
  return data
}

export const forTeam = (k: ResearchKnowledge | null, team: string) => (k?.notes ?? []).filter(n => n.teams.includes(team))
export const forMatchup = (k: ResearchKnowledge | null, a: string, b: string) =>
  (k?.notes ?? []).filter(n => n.teams.includes(a) || n.teams.includes(b) || (n.scope === 'league' && n.categories.some(c => ['identity', 'matchup', 'offense', 'defense', 'coaching'].includes(c))))
export const recent = (k: ResearchKnowledge | null, count = 3) => (k?.notes ?? []).slice(0, count)
export function search(k: ResearchKnowledge | null, query: string) {
  const words = query.toLowerCase().split(/\s+/).filter(Boolean)
  return (k?.notes ?? []).filter(n => {
    const text = [n.headline, n.summary, n.question, n.teams.join(' '), n.categories.map(c => CATEGORY_LABEL[c] ?? c).join(' '), ...n.claims.map(c => c.text)].join(' ').toLowerCase()
    return words.every(w => text.includes(w))
  })
}
// Claims about a specific team come first in that team's view; league-wide findings keep every claim.
export const claimsFor = (note: ResearchNote, team?: string) =>
  team ? [...note.claims.filter(c => c.teams.includes(team)), ...note.claims.filter(c => !c.teams.includes(team) && c.teams.length === 0)] : note.claims
