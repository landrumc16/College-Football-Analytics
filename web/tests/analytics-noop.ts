/** Same exports as web/src/analytics.ts with no behaviour: the beta-analytics workflow builds the candidate with this in
 * place of analytics.ts to measure analytics' own total gzip footprint, independent of unrelated feature growth. */
export type Consent = 'off' | 'session' | 'returning'
type Page = { view: string; section: string; profile_section?: string; team?: string; opponent?: string; venue?: string }
export function privacyRequested() { return false }
export function analyticsStatus() { return { mode: 'off' as Consent, configured: false, privacyRequested: false } }
export function analyticsConsentUndecided() { return false }
export function setAnalyticsConsent(_mode: Consent) {}
export function setAnalyticsSchools(_names: string[]) {}
export function observePage(_page: Page) {}
export function analyticsError(_kind: string) {}
export function scenarioStarted(_picks: number): string | undefined { return undefined }
export function scenarioCompleted(_id: string | undefined) {}
