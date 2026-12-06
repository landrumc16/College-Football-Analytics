// V10 recovery B (Dec 5 2026): a newly published final is visible without opening a panel, in the game's own Home card,
// the favorite's My Teams row and briefing line, the Game Predictions card and the team schedule row; it is marked
// provisional or verified, never changes records, and disappears once the season report includes the final.
// Controlled fixtures only; never contact or impersonate a production data source.
import assert from 'node:assert/strict'
import {spawn} from 'node:child_process'
import {readFile} from 'node:fs/promises'
import {setTimeout as delay} from 'node:timers/promises'
import {chromium} from 'playwright'
import {startAsDeclinedVisitor} from './consent-prompt.mjs'
const server=spawn('npm',['run','preview','--','--host','127.0.0.1','--port','4199','--strictPort'],{cwd:'web',stdio:'ignore',detached:true})
let browser, briefed=false
try {
 for(let i=0;i<40;i++){try{if((await fetch('http://127.0.0.1:4199/')).ok)break}catch{}await delay(250)}
 browser=startAsDeclinedVisitor(await chromium.launch({headless:true,...(process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH ? {executablePath:process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH} : {})}))
 const report=JSON.parse(await readFile('web/dist/season-report.json','utf8'))
 // The first remaining game in the published predictions (the Home featured week): any season phase with games left.
 const open=new Set(report.schedule.filter(g=>!g.completed).map(g=>g.game_id))
 // Home features the earliest week's games, top-25 pairings first, then the closest (EditorialHome): take its first card.
 const rank=t=>report.rankings.find(r=>r.team===t)?.rank??999, both=p=>Number(rank(p.home)<=25&&rank(p.away)<=25)
 const remaining=report.predictions.filter(p=>open.has(p.game_id)), week=Math.min(...remaining.map(p=>p.week))
 const forecast=remaining.filter(p=>p.week===week).sort((a,b)=>both(b)-both(a)||Math.abs(a.home_win_probability-.5)-Math.abs(b.home_win_probability-.5))[0]
 if(!forecast){console.log('Provisional visibility: no remaining game in the staged report; nothing to show (season complete)');process.exit(0)}
 const ago=m=>new Date(Date.now()-m*60_000).toISOString()   // the feed rejects future times
 const g=report.schedule.find(s=>s.game_id===forecast.game_id), team=g.home
 const record=report.rankings.find(r=>r.team===team)
 const event={game_id:g.game_id,home:g.home,away:g.away,home_score:31,away_score:24,status:'provisional',observed_at:ago(10),verified_at:null,
   statistics_pending:true,source:'https://authorized.example/game/1',model_ingestion_allowed:false,display:{label:'Provisional Final',note:'Statistics pending.',lines:[]}}
 const feed=()=>({schema_version:1,revision:1,generated_at:ago(9),events:[{...event}],records:{}})
 for(const width of [390,1536]) {
  Object.assign(event,{status:'provisional',verified_at:null,model_ingestion_allowed:false})
  const context=await browser.newContext({viewport:{width,height:900}})
  await context.route('**/*',r=>['127.0.0.1','localhost'].includes(new URL(r.request().url()).hostname)?r.continue():r.abort())
  await context.addInitScript(t=>localStorage.setItem('cfba-favorites-v1',JSON.stringify([t])),team)
  const page=await context.newPage();const errors=[];page.on('pageerror',e=>errors.push(e.message))
  await page.route('**/fast-results.json',r=>r.fulfill({json:feed()}))
  await page.goto('http://127.0.0.1:4199/',{waitUntil:'networkidle'})
  const esc=t=>t.replace(/[.*+?^${}()|[\]\\]/g,'\\$&'), score=esc(`${g.away} 24, ${g.home} 31`)
  // Home: visible at once (no panel opened): the latest-finals list, the featured card and the favorite's row.
  const latest=page.locator('.provisional-finals-home')
  await latest.waitFor()
  assert.ok(await latest.isVisible())
  assert.match(await latest.innerText(),new RegExp(`Provisional Final[\\s\\S]*${score}`,'i'))
  assert.equal(await page.locator('section[aria-label="Rapid game results"] details').evaluate(d=>d.open),false)
  const card=page.locator(`.editorial-game .provisional-final[data-game="${g.game_id}"]`)
  assert.equal(await card.count(),1,'featured matchup card shows the final')
  assert.ok(await card.isVisible())
  const row=page.locator(`.editorial-team-row .provisional-final[data-game="${g.game_id}"]`)
  assert.match(await row.innerText(),new RegExp(`W ${score}`))
  // The briefing line needs the V10 intelligence files; where a build stages them, the final is in its summary too.
  briefed=(await page.locator('.team-briefing > summary').count())>0
  if(briefed) assert.match(await page.locator('.team-briefing > summary').innerText(),new RegExp(`Provisional Final[\\s\\S]*W ${score}`,'i'))
  // Distinct from a verified result, and records untouched: the row still shows the season report's record.
  assert.equal(await row.evaluate(e=>e.classList.contains('is-provisional')),true)
  assert.match(await page.locator('.editorial-team-row').first().innerText(),new RegExp(`${record.wins}–${record.losses}`))
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1))
  // Game Predictions: the forecast card keeps its pregame prediction and shows the final in the same card.
  await page.locator('.editorial-game').filter({has:page.locator(`.provisional-final[data-game="${g.game_id}"]`)}).click()
  await page.getByRole('heading',{name:'Game Predictions',exact:true}).waitFor()
  const prediction=page.locator('.prediction-card').filter({has:page.locator(`.provisional-final[data-game="${g.game_id}"]`)})
  assert.equal(await prediction.count(),1)
  assert.match(await prediction.innerText(),new RegExp(`Predicted Winner[\\s\\S]*${esc(forecast.predicted_winner)}`,'i'))
  assert.match(await prediction.innerText(),/records, standings and rankings are unchanged until verified/)
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1))
  // Verified by CFBD before the next full refresh: the same places switch to Verified Final on the next poll.
  event.status='confirmed';event.verified_at=ago(5);event.model_ingestion_allowed=true
  await page.reload({waitUntil:'networkidle'})
  await page.locator(`.provisional-final.is-verified[data-game="${g.game_id}"]`).first().waitFor()
  assert.match(await page.locator(`.provisional-final[data-game="${g.game_id}"]`).first().innerText(),/Verified Final/i)
  // Once the season report includes the final, every provisional line disappears (the report is authoritative).
  const included=structuredClone(report)
  Object.assign(included.schedule.find(s=>s.game_id===g.game_id),{completed:true,home_score:31,away_score:24})
  await page.route('**/season-report.json',r=>r.fulfill({json:included}))
  await page.goto('http://127.0.0.1:4199/',{waitUntil:'networkidle'})
  await page.locator('.editorial-home').waitFor()
  assert.equal(await page.locator('.provisional-final').count(),0,'no provisional line once the report has the final')
  assert.deepEqual(errors,[])
  await context.close()
 }
 console.log(`Provisional visibility: Home, favorite row${briefed?' and briefing':' (briefing not staged in this build)'}, prediction card, verified switch and automatic replacement passed at 390 and 1536 px`)
}finally{await browser?.close();try{process.kill(-server.pid,'SIGTERM')}catch{}}
