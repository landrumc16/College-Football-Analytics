// Shared retrieval from the Records Room (src/cfa_knowledge/publish.py). One verified generation is fetched once per
// page load and adapted into the shapes every destination already reads: postseason games, the official CFP field, the
// poll snapshot and each school's next game. Pages never choose games, seeds or labels themselves.
//
// Fails closed: if knowledge/manifest.json is missing, or facts.json does not match the manifest's SHA-256, nothing is
// returned and the application keeps reading its existing published files unchanged (production today).
import { useEffect, useState } from 'react'
import type { Postseason, PostseasonGame, Seed } from './nextGame'

export type FactGame = {
  id: string; ref: string; provider_game_id: number | null; week: number | null; season_type: string; home_id: string; away_id: string
  home: string; away: string; neutral_site: boolean; start_date: string | null; completed: boolean; home_score: number | null; away_score: number | null
  label: string | null; display_label: string | null; competition: string | null; round: string | null; home_seed: number | null; away_seed: number | null
  venue: string | null; participation?: string | null; condition?: string | null; verification: string; synthetic: boolean; schedule_note?: string | null
  forecast?: { ref: string; home_win_probability: number; home_margin: number; predicted_winner: string; issued_at: string; update_pending: boolean }
  // An open conflict case: the accepted score is shown, labelled as under review, until the case is resolved.
  review?: { status: 'under_review'; cases: string[] }
}
type Entry = { rank: number; team: string; team_id: string; points?: number; record?: string }
type Release = { ref: string; poll: string; season: number; week: number; published_at: string | null; entries: Entry[]; synthetic: boolean; verification_note?: string | null }
export type Facts = {
  schema: 'cfa-knowledge-facts/1'; season: number; fingerprint: string
  schools: { id: string; name: string; aliases: string[]; conference?: string; head_coach?: { name: string | null; continuity?: string; ref: string } }[]
  games: FactGame[]
  rankings: { latest: Record<string, Release>; history: { ref: string; poll: string; week: number; published_at: string | null }[] }
  selection: null | { ref: string; synthetic: boolean; season: number; announced_at: string; status: string
    seeds: { seed: number; team: string; team_id: string; cfp_rank: number | null; bye: boolean; bid: string }[]
    slots: { ref: string; home_seed: number; away_seed: number; home_id: string; away_id: string; game_id?: string }[] }
  championships: unknown[]
  transfers: { ref: string; person: string | null; from_program: string; to_program: string; season: number; transaction_stage: string; synthetic: boolean }[]
  by_school: Record<string, { next_game: string | null; next_game_label: string | null; unscheduled_games: string[]; seed?: number }>
}
export type Manifest = { schema: 'cfa-knowledge-manifest/1'; generation: number; published_at: string; outbox_through: number
  catalog_fingerprint: string; files: Record<string, { sha256: string; bytes: number }>; index?: string }
export type Knowledge = { manifest: Manifest; facts: Facts; schoolId: Map<string, string>; games: Map<string, FactGame> }

const hex = (buf: ArrayBuffer) => [...new Uint8Array(buf)].map(b => b.toString(16).padStart(2, '0')).join('')

export async function verifiedFile(name: string, manifest: Manifest): Promise<ArrayBuffer> {
  const meta = manifest.files[name]
  const r = await fetch(import.meta.env.BASE_URL + 'knowledge/' + name, { cache: 'no-store' })
  if (!meta || !r.ok) throw Error(name + ' unavailable')
  const raw = await r.arrayBuffer()
  if (raw.byteLength !== meta.bytes || hex(await crypto.subtle.digest('SHA-256', raw)) !== meta.sha256) throw Error(name + ' does not match its manifest')
  return raw
}

export async function loadManifest(): Promise<Manifest> {
  const r = await fetch(import.meta.env.BASE_URL + 'knowledge/manifest.json', { cache: 'no-store' })
  if (!r.ok || !r.headers.get('content-type')?.includes('json')) throw Error('No Records Room publication')
  const m = await r.json() as Manifest
  if (m.schema !== 'cfa-knowledge-manifest/1' || !m.files?.['facts.json']) throw Error('Unknown manifest')
  return m
}

let pending: Promise<Knowledge | null> | null = null
let loaded: Knowledge | null = null

export function loadKnowledge(): Promise<Knowledge | null> {
  pending ??= (async () => {
    try {
      const manifest = await loadManifest()
      const facts = JSON.parse(new TextDecoder().decode(await verifiedFile('facts.json', manifest))) as Facts
      if (facts.schema !== 'cfa-knowledge-facts/1') return null
      const schoolId = new Map<string, string>()
      for (const s of facts.schools) for (const n of [s.name, ...s.aliases]) schoolId.set(n, s.id)
      loaded = { manifest, facts, schoolId, games: new Map(facts.games.map(g => [g.id, g])) }
      return loaded
    } catch { return null }
  })()
  return pending
}

/** The current generation once loaded (null while loading or when no verified generation is published). */
export const knowledgeNow = () => loaded

/** undefined while loading; null when the Records Room is unavailable (the app then uses its existing files). */
export function useKnowledge(): Knowledge | null | undefined {
  const [k, setK] = useState<Knowledge | null | undefined>(loaded ?? undefined)
  useEffect(() => { let on = true; void loadKnowledge().then(v => { if (on) setK(v) }); return () => { on = false } }, [])
  return k
}

const asPostseasonGame = (g: FactGame): PostseasonGame & { round: string | null; home_seed: number | null; away_seed: number | null; record: string } => ({
  game_id: g.provider_game_id ?? g.id, home: g.home, away: g.away, neutral_site: g.neutral_site, start_date: g.start_date,
  label: [g.display_label, g.participation === 'conditional' ? 'if advancing' : null, g.completed && g.review ? 'final under review' : null].filter(Boolean).join(' · ') || 'Postseason',
  completed: g.completed, home_score: g.home_score, away_score: g.away_score,
  ...(g.forecast ? { prediction: { home_margin: g.forecast.home_margin, home_win_probability: g.forecast.home_win_probability, predicted_winner: g.forecast.predicted_winner } } : {}),
  round: g.round, home_seed: g.home_seed, away_seed: g.away_seed, record: g.ref })

/** The postseason games, in the same shape as postseason-2026.json, from one catalog generation. */
export const postseasonFromFacts = (k: Knowledge): Postseason => ({
  season: k.facts.season, retrieved_at: k.manifest.published_at,
  games: k.facts.games.filter(g => g.season_type === 'postseason').map(asPostseasonGame) })

/** The official field in the shape of report.official_cfp_selections; first-round pairings come from the filed slots. */
export function officialFromFacts(k: Knowledge) {
  const s = k.facts.selection
  if (!s || s.seeds.length !== 12) return null
  const team = (seed: number) => s.seeds.find(x => x.seed === seed)!.team
  return { announced: s.announced_at, verification: s.status, record: s.ref,
    seeds: s.seeds.map(({ seed, team, cfp_rank, bye, bid }) => ({ seed, team, cfp_rank, bye, bid })),
    first_round: s.slots.map(x => ({ home_seed: x.home_seed, away_seed: x.away_seed, home: team(x.home_seed), away: team(x.away_seed) })) }
}

type Poll = { season: number; week: number; source: string; poll_weeks?: Record<string, number>; ap_top25: { team: string; rank: number }[]
  coaches_top25: { team: string; rank: number }[]; cfp_top25?: { team: string; rank: number }[]; cfp_published_at?: string; cfp_week?: number; [k: string]: unknown }

/** The poll snapshot from the latest filed releases. Descriptive fields from the legacy snapshot are kept only for the
 *  same release weeks; a newer filed release replaces them with the catalog's own description. */
export function pollFromFacts<T extends Poll>(k: Knowledge, legacy: T | null): T | null {
  const latest = k.facts.rankings.latest
  const ap = latest['AP Top 25'], coaches = latest['Coaches Poll'], cfp = latest['CFP Rankings']
  if (!ap || !coaches) return legacy
  // A newer release published by another approved path (the poll snapshot) is never replaced by an older filing.
  if (legacy && legacy.season === ap.season && (legacy.week > ap.week || (legacy.poll_weeks?.coaches_top25 ?? 0) > coaches.week
    || (cfp && (legacy.cfp_week ?? 0) > cfp.week))) return legacy
  const rows = (r: Release) => r.entries.map(e => ({ team: e.team, rank: e.rank }))
  const sameWeeks = legacy && legacy.week === ap.week && legacy.poll_weeks?.coaches_top25 === coaches.week && (!cfp || legacy.cfp_week === cfp.week)
  const base = (sameWeeks ? legacy : { season: k.facts.season, source: `Records Room generation ${k.manifest.generation}` }) as T
  return { ...base, season: ap.season, week: ap.week, poll_weeks: { ap_top25: ap.week, coaches_top25: coaches.week },
    ap_top25: rows(ap), coaches_top25: rows(coaches),
    ...(cfp ? { cfp_top25: rows(cfp), cfp_week: cfp.week, ...(cfp.published_at ? { cfp_published_at: cfp.published_at.slice(0, 10) } : {}) } : {}) }
}

/** The shared selector's answer for a school, computed once at publication: a game record, null (none left), or
 *  undefined when the school is not in this generation (callers then use their existing selection). */
export function selectedNextGame(team: string): FactGame | null | undefined {
  const k = loaded
  const id = k?.schoolId.get(team)
  const entry = id ? k!.facts.by_school[id] : undefined
  if (!entry) return undefined
  return entry.next_game ? k!.games.get(entry.next_game) ?? null : null
}

/** Seeds for a game come from the filed record, never from matching names against a list. */
export const seedsFrom = (g: { home_seed?: number | null; away_seed?: number | null }) => ({ home: g.home_seed ?? null, away: g.away_seed ?? null })
export type { Seed }
