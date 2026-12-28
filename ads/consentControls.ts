/**
 * Prepared, NOT ACTIVE: links that reopen Google's Privacy & messaging choices (the Google-certified CMP).
 *
 * - "Privacy and cookie settings" reopens the EEA/UK/Switzerland consent message (googlefc.showRevocationMessage).
 * - "Do not sell or share my personal information" opens the US state opt-out dialog
 *   (googlefc.usstatesoptout.openConfirmationDialog).
 * Google's message also offers its own floating link; these give the same choice inside the About & Privacy panel.
 * Each control appears only when Google's script has loaded and offers that function, so nothing shows (and nothing
 * breaks) before activation, outside the regions the message covers, or if Google renames the API. Confirm both
 * function names against Google's Privacy & messaging JavaScript API documentation at activation.
 */
type Googlefc = {
  callbackQueue?: unknown[]
  showRevocationMessage?: () => void
  usstatesoptout?: { openConfirmationDialog?: (done: (optedOut: boolean) => void) => void }
}
type Win = { googlefc?: Googlefc }

export type ConsentControl = { id: 'privacy-settings' | 'us-opt-out'; label: string; open: () => void }

export function consentControls(win: Win = window as unknown as Win): ConsentControl[] {
  const fc = win.googlefc
  if (!fc) return []
  const controls: ConsentControl[] = []
  if (typeof fc.showRevocationMessage === 'function')
    controls.push({ id: 'privacy-settings', label: 'Privacy and cookie settings', open: () => fc.showRevocationMessage!() })
  const optOut = fc.usstatesoptout?.openConfirmationDialog
  if (typeof optOut === 'function')
    controls.push({ id: 'us-opt-out', label: 'Do not sell or share my personal information', open: () => optOut(() => undefined) })
  return controls
}

/** Runs `ready` once Google's consent script has initialised (its documented callback queue), or never if it never loads. */
export function whenConsentReady(ready: () => void, win: Win = window as unknown as Win) {
  win.googlefc = win.googlefc || {}
  win.googlefc.callbackQueue = win.googlefc.callbackQueue || []
  win.googlefc.callbackQueue.push({ CONSENT_API_READY: ready })
}
