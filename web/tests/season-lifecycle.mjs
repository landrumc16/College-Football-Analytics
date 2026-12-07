// V10 season lifecycle (Dec 2026): every destination stays usable in whatever season phase the staged data is in:
// games remaining, championship weekend, Selection Sunday, bowls, national championship complete, offseason and the
// next preseason. Run on the staged build; SIM_TIME (ISO) sets the browser clock for controlled-date fixtures. It only
// reads the staged files and never contacts a data source.
import assert from 'node:assert/strict'
import {spawn} from 'node:child_process'
import {readFile} from 'node:fs/promises'
import {setTimeout as delay} from 'node:timers/promises'
import {chromium} from 'playwright'
import {startAsDeclinedVisitor} from './consent-prompt.mjs'
import {openDestination, chooseSection, chooseSchool} from './section-navigation.mjs'
const PORT=4431, base=`http://127.0.0.1:${PORT}/`
const report=JSON.parse(await readFile('web/dist/season-report.json','utf8'))
const postseason=JSON.parse(await readFile('web/dist/postseason-2026.json','utf8').catch(()=>'null'))
const now=process.env.SIM_TIME?Date.parse(process.env.SIM_TIME):Date.now()
assert.ok(Number.isFinite(now),'SIM_TIME must be an ISO time')
const remaining=report.schedule.filter(g=>!g.completed)
const official=report.official_cfp_selections?.status==='official'
const ranked=new Set(report.rankings.map(r=>r.team))
const team=ranked.has('Texas Tech')?'Texas Tech':report.rankings[0].team
const record=report.rankings.find(r=>r.team===team)
const teamRemaining=remaining.filter(g=>g.home===team||g.away===team)
const phase=`${remaining.length} remaining regular-season games, ${postseason?.games?.filter(g=>g.completed).length??0}/${postseason?.games?.length??0} postseason finals, official selections: ${official}, clock ${new Date(now).toISOString()}`
const server=spawn('npm',['run','preview','--','--host','127.0.0.1','--port',String(PORT),'--strictPort'],{cwd:'web',stdio:'ignore',detached:true})
let browser
const fits=async page=>assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'no horizontal overflow')
try {
 for(let i=0;i<40;i++){try{if((await fetch(base)).ok)break}catch{}await delay(250)}
 browser=startAsDeclinedVisitor(await chromium.launch())
 for(const width of [390,1536]){
  const context=await browser.newContext({viewport:{width,height:900}})
  await context.route('**/*',r=>['127.0.0.1','localhost'].includes(new URL(r.request().url()).hostname)?r.continue():r.abort())
  await context.addInitScript(t=>{if(localStorage.getItem('cfba-favorites-v1')===null)localStorage.setItem('cfba-favorites-v1',JSON.stringify([t]))},team)
  const page=await context.newPage(), errors=[]
  page.on('pageerror',e=>errors.push(e.message))
  if(process.env.SIM_TIME)await page.clock.install({time:now})
  // A quiet rapid-results feed, as between games or in the offseason.
  await page.route('**/fast-results.json',r=>r.fulfill({json:{schema_version:1,revision:1,generated_at:new Date(now-300_000).toISOString(),events:[],records:{}}}))
  await page.goto(base,{waitUntil:'networkidle'})
  // Home: featured games or the explicit empty state; the favorite keeps the report's record and never lists a past game.
  await page.locator('.editorial-home').waitFor()
  const home=await page.locator('.editorial-home').innerText()
  if(!remaining.length)assert.match(home,/No upcoming games in the published report\./)
  else assert.ok(await page.locator('.editorial-game').count()>0,'featured games while games remain')
  const row=page.locator('.editorial-team-row').filter({hasText:team}).first()
  assert.match(await row.innerText(),new RegExp(`${record.wins}–${record.losses}`))
  if(!teamRemaining.length)assert.match(await row.innerText(),/No upcoming game listed/)
  assert.equal(await page.locator('.provisional-final').count(),0,'no provisional line from a quiet feed')
  if(official)assert.match(home,/OFFICIAL CFP FIELD/)
  await fits(page)
  // Game Predictions: regular-season forecasts or none, and every postseason final with its score.
  await page.getByRole('button',{name:'All Games',exact:false}).first().click()
  await page.getByRole('heading',{name:'Game Predictions',level:2}).waitFor()
  if(postseason?.games?.length){
   const section=page.locator('section.postseason')
   await section.waitFor()
   const text=await section.innerText()
   for(const g of postseason.games.filter(g=>g.completed))assert.ok(text.includes(`${g.away} ${g.away_score}`)&&text.includes(`${g.home} ${g.home_score}`),`${g.label}: final score shown`)
   assert.equal((text.match(/· FINAL/g)||[]).length,postseason.games.filter(g=>g.completed).length)
  }
  await fits(page)
  // Playoffs: the scenario explorer opens against its paired snapshot and offers only games still to be played.
  await openDestination(page,'Playoffs')
  await page.getByRole('button',{name:'Explore Scenarios',exact:true}).click()
  const match=page.getByLabel('Scenario matchup',{exact:true}).locator('visible=true').first()
  await match.waitFor()
  assert.equal(await page.getByText('Scenario snapshot differs from the current report',{exact:false}).count(),0)
  const offered=await match.locator('option').count()-1
  if(!remaining.length)assert.equal(offered,0,'no scenario game once the regular season is complete')
  assert.equal(await page.getByLabel('Scenario winner',{exact:true}).count(),0,'no forced outcome before a game is chosen')
  await fits(page)
  // Team profile: the season record and schedule load with no remaining-game forecast once none remain.
  await openDestination(page,'Teams');await chooseSection(page,'Teams sections','Team Profiles')
  await chooseSchool(page,'Choose School',team)
  await chooseSection(page,'Team Profile Sections','Schedule & Predictions')
  const schedule=page.locator('section.matchup-panel').filter({has:page.getByRole('heading',{name:'Full Season Schedule and Model Outlook'})})
  await schedule.waitFor()
  assert.match(await schedule.innerText(),new RegExp(`CURRENT RECORD\\s*${record.wins}–${record.losses}`))
  await fits(page)
  for(const destination of ['Rankings','Research','Home']){await openDestination(page,destination);await delay(200);await fits(page)}
  assert.deepEqual(errors,[])
  await context.close()
 }
 console.log(`Season lifecycle (${phase}): Home, favorite team, Game Predictions and postseason finals, scenario explorer and team profile passed at 390 and 1536 px`)
}finally{await browser?.close();try{process.kill(-server.pid,'SIGTERM')}catch{}}
