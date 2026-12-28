/** Prepared, NOT ACTIVE: one fixed-height, labelled ad unit. Renders nothing unless the loader allowed ads. */
import { useEffect, useRef } from 'react'
import { AD_CLIENT } from './adsLoader'
import type { Placement } from './placements'

export default function AdSlot({ placement, slot, allowed }: { placement: Placement; slot: string; allowed: boolean }) {
  const ref = useRef<HTMLModElement>(null)
  useEffect(() => {
    if (!allowed || !ref.current) return
    try { ((window as unknown as { adsbygoogle?: unknown[] }).adsbygoogle ||= []).push({}) } catch { /* never affects the page */ }
  }, [allowed])
  if (!allowed) return null
  const phone = typeof innerWidth === 'number' && innerWidth < 768
  return <aside className="ad-slot" aria-label="Advertisement" style={{ minHeight: phone ? placement.minHeight.phone : placement.minHeight.desktop, margin: '24px 0' }}>
    <small style={{ display: 'block', opacity: .7, textTransform: 'uppercase', letterSpacing: '.08em' }}>Advertisement</small>
    <ins ref={ref} className="adsbygoogle" style={{ display: 'block' }} data-ad-client={AD_CLIENT} data-ad-slot={slot} data-ad-format="auto" data-full-width-responsive="true" />
  </aside>
}
