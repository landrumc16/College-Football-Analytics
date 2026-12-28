/**
 * Prepared, NOT ACTIVE: the only places an ad unit may appear (nonintrusive, within the approved design).
 * Each slot sits between two complete sections, reserves its height before the ad arrives (no layout shift) and is
 * labelled "Advertisement". Units never appear inside tables, sticky headers, navigation, the My Teams picker, the
 * consent dialog, the scenario tool, forecasts, betting-market comparisons, or the install, update and offline screens.
 */
export type Placement = { id: string; view: 'home' | 'rankings' | 'research' | 'profile'; after: string; minHeight: { phone: number; desktop: number } }

export const PLACEMENTS: Placement[] = [
  { id: 'home-after-lead', view: 'home', after: 'editorial-featured', minHeight: { phone: 280, desktop: 250 } },
  { id: 'rankings-between-sections', view: 'rankings', after: 'rankings-table-section', minHeight: { phone: 280, desktop: 250 } },
  { id: 'research-between-findings', view: 'research', after: 'research-notes', minHeight: { phone: 280, desktop: 250 } },
  { id: 'profile-after-overview', view: 'profile', after: 'profile-overview', minHeight: { phone: 280, desktop: 250 } },
]

/** Contexts that may never hold or neighbour an ad unit. */
export const FORBIDDEN_CONTEXTS = ['table', 'thead', 'nav', '.primary-navigation', '.secondary-navigation', '.favorite-panel',
  '.analytics-prompt', '.scenario', '.prediction', '.market', '.forecast', '.offline', '.pwa-update', 'dialog']

/** At most one unit per view at launch; Home's unit stays below the first screen. */
export const MAX_UNITS_PER_VIEW = 1
