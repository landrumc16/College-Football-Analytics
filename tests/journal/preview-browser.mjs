// Browser acceptance for the Journal preview (run: node tests/journal/preview-browser.mjs DIR [SHOTS_DIR]).
// Checks favorites, search, footnote navigation, narration controls (with a recording stub of speechSynthesis,
// since headless Chromium has no voices), reader-measurement events, and no horizontal overflow at four widths.
import { createRequire } from 'node:module'
const { chromium } = createRequire(import.meta.url)('playwright')
import { pathToFileURL } from 'node:url'
import path from 'node:path'
const dir = path.resolve(process.argv[2] || 'research/journal/preview'), shots = process.argv[3]
const url = p => pathToFileURL(path.join(dir, p)).href
const fail = [], ok = m => console.log('ok  ' + m), check = (c, m) => (c ? ok(m) : (fail.push(m), console.log('FAIL ' + m)))
const browser = await chromium.launch()
const STUB = () => {
  const spoken = []; window.__spoken = spoken
  class U { constructor(t) { this.text = t } }
  Object.defineProperty(window, 'SpeechSynthesisUtterance', { value: U, configurable: true })
  const voices = [['Daniel', 'en-GB', true], ['Microsoft Guy Online', 'en-US', false], ['Samantha', 'en-US', true]]
    .map(([name, lang, localService], i) => ({ name, lang, voiceURI: 'v' + i, localService }))
  let cur = null
  Object.defineProperty(window, 'speechSynthesis', { configurable: true, value: {
    getVoices: () => voices, addEventListener() {},
    speak(u) { cur = u; spoken.push({ text: u.text, rate: u.rate, pitch: u.pitch, voice: u.voice && u.voice.name }); setTimeout(() => { if (cur === u) { cur = null; u.onend && u.onend() } }, 5) },
    cancel() { if (cur) { const u = cur; cur = null; u.onerror && u.onerror({ error: 'interrupted' }) } },
  } })
}
for (const width of [375, 390, 768, 1280]) {
  const ctx = await browser.newContext({ viewport: { width, height: 900 } })
  const page = await ctx.newPage()
  const errors = []; page.on('pageerror', e => errors.push(String(e)))
  await page.goto(url('index.html'))
  const over = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)
  check(over <= 0, `${width}px front page has no horizontal overflow (${over})`)
  if (shots) await page.screenshot({ path: path.join(shots, `front-${width}.png`), fullPage: false })
  await page.goto(url('a/the-rider-before-the-rider.html'))
  const over2 = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)
  check(over2 <= 0, `${width}px article has no horizontal overflow (${over2})`)
  if (shots) await page.screenshot({ path: path.join(shots, `article-${width}.png`) })
  check(!errors.length, `${width}px no script errors ${errors.join(';')}`)
  await ctx.close()
}
// Favorites: the app's stored favorite is used until the reader picks one in the Journal.
{
  const ctx = await browser.newContext({ viewport: { width: 390, height: 900 } })
  await ctx.addInitScript(() => Object.defineProperty(window, 'speechSynthesis', { value: undefined, configurable: true }))
  const page = await ctx.newPage()
  await page.goto(url('index.html'))
  await page.evaluate(() => localStorage.setItem('cfba-favorites-v1', JSON.stringify(['Texas Tech', null, null])))
  await page.reload()
  check(await page.inputValue('#favorite') === 'Texas Tech', 'app favorite pre-selects Texas Tech')
  const n = await page.locator('#mine-list .card').count()
  check(n >= 5, `Texas Tech collection shows ${n} stories`)
  await page.selectOption('#favorite', 'Clemson')
  check(await page.locator('#mine-list .card').count() === 1, 'choosing Clemson shows its story')
  await page.reload()
  check(await page.inputValue('#favorite') === 'Clemson', 'Journal favorite persists')
  // Search
  await page.goto(url('search.html') + '?q=bevo')
  check(await page.locator('#results .card').count() >= 1, 'search for bevo finds the story')
  await page.fill('#q', 'stadium 1929')
  check((await page.locator('#results .card h3').first().textContent()).includes('Privet'), 'stadium 1929 ranks the hedges story first')
  await page.fill('#q', 'zzzz')
  check((await page.textContent('#search-count')).startsWith('No stories'), 'empty search explains itself')
  // Footnotes: marker to note and back
  await page.goto(url('a/what-the-needle-recorded.html'))
  await page.click('sup a >> nth=0')
  check(await page.evaluate(() => location.hash) === '#note-1', 'first footnote marker jumps to note 1')
  await page.click('#note-1 .back')
  check(await page.evaluate(() => location.hash) === '#ref-1-1', 'note 1 returns to its marker')
  const meta = await page.evaluate(() => ({ c: document.querySelector('link[rel=canonical]').href, r: document.querySelector('meta[name=robots]').content, ld: JSON.parse(document.querySelector('script[type="application/ld+json"]').textContent)['@type'] }))
  check(meta.c.endsWith('/journal/what-the-needle-recorded/') && meta.r.startsWith('noindex') && meta.ld === 'Article', 'canonical URL, noindex and Article metadata present')
  check(await page.locator('.listen').isHidden(), 'without speech synthesis the listen controls stay hidden')
  await ctx.close()
}
// Narration with a recording stub.
{
  const ctx = await browser.newContext({ viewport: { width: 390, height: 900 } }); await ctx.addInitScript(STUB)
  const page = await ctx.newPage(); await page.goto(url('a/the-brand-came-second.html'))
  check(await page.locator('.listen').isVisible(), 'listen controls appear when speech is available')
  await page.selectOption('.speed', '1.3')
  await page.click('.play')
  await page.waitForFunction(() => document.querySelector('.listen-status').textContent === 'Finished.', null, { timeout: 15000 })
  const spoken = await page.evaluate(() => window.__spoken)
  const all = spoken.map(s => s.text).join(' ')
  check(spoken.length > 8, `story read in ${spoken.length} chunks`)
  check(!/\[\^|\b\d+\b(?=\s*$)/.test(spoken[0].text) && !all.includes('↩'), 'footnote markers are not read')
  check(all.includes('Bee-voh') && all.includes('Texas A and M') && all.includes('13 to 0'), 'pronunciation lexicon applied (Bevo, A&M, 13-0)')
  check(spoken.every(s => Math.abs(s.rate - 0.97 * 1.3) < 0.01 || Math.abs(s.rate - 1.0 * 1.3) < 0.01), `speed applied with the writer's rate (${spoken[0].rate})`)
  check(spoken.every(s => s.text.length <= 260), 'long paragraphs are split for engines that cut off long speech')
  const ev = await page.evaluate(() => JSON.parse(sessionStorage.getItem('cfj-measure-v1')))
  check(ev.journal_article_viewed === 1 && ev.journal_listen_started === 1 && ev.journal_listen_completed === 1, 'measurement events counted locally only')
  // Pause and resume continue from the same paragraph; restart returns to the start.
  await page.evaluate(() => { const s = window.speechSynthesis; s._speak = s.speak; s.speak = u => { window.__spoken.push({ text: u.text }); window.__held = u } })
  await page.click('.play'); await page.click('.play')
  check((await page.textContent('.play')) === 'Resume' && (await page.textContent('.listen-status')).startsWith('Paused'), 'pause leaves a resume control')
  await page.click('.restart')
  check((await page.textContent('.listen-status')) === 'Reading the headline', 'restart begins at the headline')
  const voices = await page.locator('.voice option').count()
  check(voices === 3, 'device voices listed for selection')
  const chosen = await page.locator('.voice option:checked').textContent()
  check(chosen.startsWith('Microsoft Guy'), 'default voice prefers an American male device voice, never a British one: ' + chosen)
  await ctx.close()
}
await browser.close()
if (fail.length) { console.log(`${fail.length} failed`); process.exit(1) } else console.log('all browser checks passed')
