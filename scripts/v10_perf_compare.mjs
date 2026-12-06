// V10 performance comparison (Pass E): median of 5 runs after one warm-up, Chromium 375x844, 4x CPU throttling, three saved
// teams, loopback network (excludes real network latency). Usage, from the repository root:
//   node scripts/v10_perf_compare.mjs <label> <dist-dir relative to web/> <port>
import { spawn } from 'node:child_process'; import { setTimeout as delay } from 'node:timers/promises'; import { chromium } from 'playwright'
const [label, outDir, port] = process.argv.slice(2)
const base = `http://127.0.0.1:${port}/`
const s = spawn('npx', ['vite', 'preview', '--outDir', outDir, '--host', '127.0.0.1', '--port', port, '--strictPort'], { cwd: 'web', stdio: 'ignore', detached: true })
const median = a => { const b = [...a].sort((x, y) => x - y); return b[Math.floor(b.length / 2)] }
try {
  for (let i = 0; i < 60; i++) { try { if ((await fetch(base)).ok) break } catch {} await delay(300) }
  const b = await chromium.launch(); const lcp = [], teams = [], cfp = []
  for (let run = 0; run < 6; run++) {
    const c = await b.newContext({ viewport: { width: 375, height: 844 } })
    await c.addInitScript(() => { localStorage.setItem('cfb-analytics-consent-v1', '"declined"'); localStorage.setItem('cfba-favorites-v1', JSON.stringify(['Texas Tech', 'Georgia', 'Indiana'])) })
    const p = await c.newPage(); const cdp = await c.newCDPSession(p); await cdp.send('Emulation.setCPUThrottlingRate', { rate: 4 })
    const t0 = Date.now(); await p.goto(base); await p.locator('section.editorial-my-teams').waitFor(); const tTeams = Date.now() - t0
    await p.waitForLoadState('networkidle')
    const l = await p.evaluate(() => new Promise(r => new PerformanceObserver(list => { const e = list.getEntries(); r(e[e.length - 1].startTime) }).observe({ type: 'largest-contentful-paint', buffered: true })))
    const t1 = Date.now(); await p.goto(base + '#/cfp'); await p.locator('.bracket-team').first().waitFor(); const tCfp = Date.now() - t1
    if (run) { lcp.push(Math.round(l)); teams.push(tTeams); cfp.push(tCfp) }
    await c.close()
  }
  console.log(JSON.stringify({ label, runs: 5, median_lcp_ms: median(lcp), median_my_teams_ms: median(teams), median_cfp_bracket_ms: median(cfp), lcp, teams, cfp }))
  await b.close()
} finally { try { process.kill(-s.pid) } catch {} }
