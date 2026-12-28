// Prepared (inactive) AdSense loader: who may see ads, non-personalized defaults, one deferred script, no site coupling.
import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import vm from 'node:vm'
import ts from 'typescript'
const m = { exports: {} }
const src = await readFile('ads/adsLoader.ts', 'utf8')
vm.runInNewContext(ts.transpileModule(src, { compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 } }).outputText, { exports: m.exports, module: m, URLSearchParams, setTimeout })
const { adsBlockedReason: why, nonPersonalized, loadAds, AD_SCRIPT } = m.exports
const live = { enabled: true, hostname: 'collegefbanalytics.com', search: '', userAgent: 'Mozilla/5.0 (Linux; Android 14) Chrome/131 Mobile' }
const results = []
assert.equal(why({ ...live, enabled: false }), 'advertising not activated')
assert.equal(why(live), null); assert.equal(why({ ...live, hostname: 'www.collegefbanalytics.com' }), null)
for (const hostname of ['landrumc16.github.io', 'cfb-analytics.landrumc16.workers.dev', 'collegefbanalytics.com.evil.example', 'localhost', '127.0.0.1'])
  assert.equal(why({ ...live, hostname }), 'not the commercial domain', hostname)
results.push('only the commercial domain, and only once activated')
assert.equal(why({ ...live, testBuild: true }), 'test build')
assert.equal(why({ ...live, webdriver: true }), 'automated browser')
for (const userAgent of ['Mozilla/5.0 HeadlessChrome/131', 'Googlebot/2.1 (+http://www.google.com/bot.html)', 'Chrome-Lighthouse'])
  assert.equal(why({ ...live, userAgent }), 'automated or crawler traffic', userAgent)
assert.equal(why({ ...live, search: '?analytics_test=1' }), 'test traffic')
results.push('automated, crawler and test traffic excluded')
assert.equal(nonPersonalized(live), true)
assert.equal(nonPersonalized({ ...live, personalizedApproved: true }), false)
assert.equal(nonPersonalized({ ...live, personalizedApproved: true, globalPrivacyControl: true }), true)
results.push('non-personalized by default; GPC always non-personalized')
// One deferred script; the queue asks for non-personalized ads before the script exists.
const appended = []
const doc = { querySelector: () => (appended.length ? {} : null), createElement: () => ({}), head: { appendChild: s => appended.push(s) } }
let idle; const win = { requestIdleCallback: cb => { idle = cb } }
assert.equal(loadAds(live, doc, win), null); assert.equal(appended.length, 0, 'deferred until idle')
assert.equal(win.adsbygoogle.requestNonPersonalizedAds, 1)
idle(); assert.equal(appended.length, 1); assert.equal(appended[0].src, AD_SCRIPT); assert.equal(appended[0].async, true)
assert.equal(loadAds(live, doc, win), null); assert.equal(appended.length, 1, 'never twice')
assert.equal(loadAds({ ...live, enabled: false }, doc, { }), 'advertising not activated')
results.push('one deferred script, never loaded when blocked')
// Consent controls appear only when Google's CMP offers them, and call Google's own functions.
{
  const cm = { exports: {} }
  vm.runInNewContext(ts.transpileModule(await readFile('ads/consentControls.ts', 'utf8'), { compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 } }).outputText, { exports: cm.exports, module: cm, window: {} })
  const { consentControls, whenConsentReady } = cm.exports
  assert.equal(consentControls({}).length, 0, 'nothing before Google loads')
  assert.equal(consentControls({ googlefc: {} }).length, 0, 'nothing if the API is absent')
  const calls = []
  const both = consentControls({ googlefc: { showRevocationMessage: () => calls.push('revoke'), usstatesoptout: { openConfirmationDialog: cb => { calls.push('optout'); cb(true) } } } })
  assert.equal(JSON.stringify(both.map(c => c.label)), JSON.stringify(['Privacy and cookie settings', 'Do not sell or share my personal information']))
  both.forEach(c => c.open()); assert.equal(calls.join(), 'revoke,optout')
  const win = {}; let ran = false; whenConsentReady(() => { ran = true }, win)
  assert.equal(win.googlefc.callbackQueue.length, 1); win.googlefc.callbackQueue[0].CONSENT_API_READY(); assert.ok(ran)
  results.push('consent controls only when Google offers them; they call Google functions')
}
// No coupling: the prepared files import nothing from the site.
for (const f of ['ads/adsLoader.ts', 'ads/placements.ts', 'ads/AdSlot.tsx', 'ads/consentControls.ts']) {
  const imports = [...(await readFile(f, 'utf8')).matchAll(/from\s+'([^']+)'/g)].map(x => x[1])
  assert.ok(imports.every(i => i === 'react' || i.startsWith('./')), `${f} imports ${imports}`)
}
results.push('prepared ad code imports nothing from rankings, forecasts, research or analytics')
console.log(JSON.stringify({ status: 'PASS', cases: results.length, results }, null, 2))
