// Render share-card HTML (cfb_analytics.share_cards) to 1200x630 JPEGs with the deploy's Chromium. No network:
// cards are self-contained, and every request other than the card file itself is refused.
//   node scripts/render_share_cards.mjs CARD_HTML_DIR OUTPUT_DIR
import { readdir, mkdir } from 'node:fs/promises'
import { resolve, join } from 'node:path'
import { pathToFileURL } from 'node:url'
import { createRequire } from 'node:module'

const [src, out] = process.argv.slice(2).map(p => resolve(p))
if (!src || !out) { console.error('usage: render_share_cards.mjs CARD_HTML_DIR OUTPUT_DIR'); process.exit(2) }
const require = createRequire(resolve('web/package.json'))
const { chromium } = require('playwright')
await mkdir(out, { recursive: true })
const files = (await readdir(src)).filter(f => f.endsWith('.html')).sort()
const browser = await chromium.launch()
const page = await browser.newPage({ viewport: { width: 1200, height: 630 }, deviceScaleFactor: 1 })
await page.route('**/*', route => route.request().url().startsWith('file:') ? route.continue() : route.abort())
let rendered = 0
for (const f of files) {
  await page.goto(pathToFileURL(join(src, f)).href)
  await page.screenshot({ path: join(out, f.replace(/\.html$/, '.jpg')), type: 'jpeg', quality: 86, clip: { x: 0, y: 0, width: 1200, height: 630 } })
  rendered++
}
await browser.close()
console.log(JSON.stringify({ rendered }))
if (rendered !== files.length) process.exit(1)
