/**
 * Prepared, NOT ACTIVE: Google AdSense loader for College Football Analytics.
 *
 * This file lives outside web/src, so the site build never includes it and no ad code is shipped. Activation (owner
 * approval, then docs/commercial/ADS-ACTIVATION.md) copies it into web/src. Until then tests exercise it in isolation.
 *
 * Rules (owner direction, 2026-12-28):
 * - Non-personalized ads only at first (requestNonPersonalizedAds = 1).
 * - Consent for EEA/UK/CH is collected by Google's own Privacy & messaging tool (a Google-certified CMP configured in
 *   the AdSense account), which runs with the AdSense script; this loader adds no consent logic of its own and never
 *   bypasses it. Global Privacy Control keeps ads non-personalized and opts out of any later personalized mode.
 * - Ads never load for automated or test traffic, previews, the workers.dev mirror or local builds.
 * - The script loads only after the page is interactive, so football content and the 4x CPU budget come first.
 * - This module imports nothing from the site: it cannot read or influence rankings, forecasts, research or analytics.
 */
export const AD_CLIENT = 'ca-pub-2940814737914585'
export const AD_SCRIPT = `https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=${AD_CLIENT}`
export const AD_HOSTS = ['collegefbanalytics.com', 'www.collegefbanalytics.com']

export type AdEnvironment = {
  enabled: boolean                    // build flag VITE_ADS_ENABLED === 'true', set only at activation
  hostname: string
  search: string
  webdriver?: boolean                 // navigator.webdriver: automation (Playwright, Selenium, crawlers that declare it)
  userAgent?: string
  testBuild?: boolean                 // VITE_POSTHOG_TRAFFIC === 'test' and other test builds
  globalPrivacyControl?: boolean
  personalizedApproved?: boolean      // a later owner decision; false at launch
}

const AUTOMATION = /HeadlessChrome|Playwright|Puppeteer|Lighthouse|bot\b|crawler|spider|Chrome-Lighthouse/i

/** Why ads would not load here, or null when they may. Pure, so it is fully testable. */
export function adsBlockedReason(env: AdEnvironment): string | null {
  if (!env.enabled) return 'advertising not activated'
  if (!AD_HOSTS.includes(env.hostname)) return 'not the commercial domain'
  if (env.testBuild) return 'test build'
  if (env.webdriver) return 'automated browser'
  if (env.userAgent && AUTOMATION.test(env.userAgent)) return 'automated or crawler traffic'
  if (new URLSearchParams(env.search).get('analytics_test') === '1') return 'test traffic'
  return null
}

/** Non-personalized unless the owner later approves personalized ads and the visitor has not sent GPC. */
export function nonPersonalized(env: AdEnvironment) {
  return !env.personalizedApproved || env.globalPrivacyControl === true
}

type AdsQueue = unknown[] & { requestNonPersonalizedAds?: number; pauseAdRequests?: number }

/** Loads the AdSense script once, after the page is idle. Returns the reason when it does not. */
export function loadAds(env: AdEnvironment, doc: Document = document, win: Window & { adsbygoogle?: AdsQueue } = window) {
  const blocked = adsBlockedReason(env)
  if (blocked) return blocked
  const queue: AdsQueue = (win.adsbygoogle = win.adsbygoogle || [])
  if (nonPersonalized(env)) queue.requestNonPersonalizedAds = 1
  if (doc.querySelector(`script[src="${AD_SCRIPT}"]`)) return null
  const start = () => {
    const script = doc.createElement('script')
    script.async = true
    script.src = AD_SCRIPT
    script.crossOrigin = 'anonymous'
    doc.head.appendChild(script)
  }
  const idle = (win as unknown as { requestIdleCallback?: (cb: () => void, o?: { timeout: number }) => void }).requestIdleCallback
  if (idle) idle(start, { timeout: 4000 }); else setTimeout(start, 2500)
  return null
}
