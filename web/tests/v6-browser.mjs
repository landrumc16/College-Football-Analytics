import { cpus } from 'node:os'
import assert from 'node:assert/strict'
import {readFile,mkdir,writeFile} from 'node:fs/promises'
import {spawn} from 'node:child_process'
import {setTimeout as delay} from 'node:timers/promises'
import {chromium} from 'playwright'
import {startAsDeclinedVisitor} from './consent-prompt.mjs'
import ts from 'typescript'
import {chooseSection,assertNavigationFits,openDestination,chooseSchool} from './section-navigation.mjs'
import {stageFor,serveStage,futureScenarioGames} from './season-stage.mjs'
// A what-if game still to be played: live while one remains, otherwise the controlled championship-week stage.
const stage=await stageFor(s=>futureScenarioGames(s.scenario,s.now).length>0)
const server=spawn('npm',['run','preview','--','--host','127.0.0.1','--port','4180','--strictPort'],{cwd:'web',stdio:'ignore',detached:true})
const url='http://127.0.0.1:4180/'
let browser,page
await mkdir('web/v6-evidence',{recursive:true})
const results=[]
try {
 for(let i=0;i<40;i++){try{if((await fetch(url)).ok)break}catch{}await delay(500)}
 browser=startAsDeclinedVisitor(await chromium.launch({headless:true}))
 const source=await readFile('web/src/scenarios.ts','utf8')
 const js=ts.transpileModule(source,{compilerOptions:{module:ts.ModuleKind.ESNext,target:ts.ScriptTarget.ES2022}}).outputText
 const fixture=JSON.parse(await readFile('research/v6/scenario-python-fixtures.json','utf8'))
 for(const width of [375,390,430,768,1536]) {
  const context=await browser.newContext({viewport:{width,height:width===1536?900:844},deviceScaleFactor:1})
  await serveStage(context,stage)
  page=await context.newPage();page.setDefaultTimeout(20000)
  const errors=[];page.on('pageerror',e=>errors.push(e.message))
  await page.goto(url,{waitUntil:'networkidle'})
  const nav=page.getByRole('navigation',{name:'Main navigation',exact:true})
  await nav.getByRole('button',{name:'Teams',exact:true}).click()
  await chooseSection(page,'Teams sections','Team Profiles')
  await chooseSchool(page, 'Choose School', 'Texas Tech')
  await chooseSection(page,'Team Profile Sections','Historical Intelligence')
  const program=()=>page.getByRole('region',{name:'Program context for Texas Tech',exact:true})
  await program().getByText('FBS Win-Rate Change',{exact:true}).waitFor()
  const metrics=await program().locator('.team-profile-tile strong').allTextContents()
  assert.equal(metrics.length,4);assert.ok(!metrics.includes('Unavailable'))
  await assertNavigationFits(page,'Team Profile Sections',width)
  await program().scrollIntoViewIfNeeded()
  await page.screenshot({path:`web/v6-evidence/profile-context-${width}.png`})
  await chooseSection(page,'Teams sections','Program Directory')
  await page.getByLabel('Find a program',{exact:true}).fill('Texas Tech')
  await program().getByText('FBS Win-Rate Change',{exact:true}).waitFor()
  assert.deepEqual(await program().locator('.team-profile-tile strong').allTextContents(),metrics)
  await chooseSection(page,'Teams sections','Compare & What If')
  await chooseSchool(page, 'First School', 'Texas Tech')
  await chooseSchool(page, 'Second School', 'Texas A&M')
  await program().getByText('FBS Win-Rate Change',{exact:true}).waitFor()
  assert.deepEqual(await program().locator('.team-profile-tile strong').allTextContents(),metrics)
  await openDestination(page,'Research')
  const research=page.getByRole('region',{name:'Experimental prediction research',exact:true})
  await research.getByRole('heading',{name:'Why We Kept the Current Model'}).waitFor()
  assert.ok((await research.innerText()).includes('3,059'))
  await page.screenshot({path:`web/v6-evidence/research-${width}.png`})
  await nav.getByRole('button',{name:'Playoffs',exact:true}).click()
  const scenario=page.getByRole('region',{name:'Playoff what-if scenarios',exact:true})
  await scenario.getByRole('button',{name:'Explore Scenarios',exact:true}).click()
  await page.getByRole('combobox',{name:'Scenario matchup',exact:true}).waitFor()
  await page.waitForFunction(()=>{const s=document.querySelector('select[aria-label="Scenario matchup"]');return s&&!s.disabled})
  const baseline=await scenario.locator('tbody').innerText()
  const future=futureScenarioGames(stage.scenario,stage.now)
  const g=future.find(g=>g.home==='Army')||future[0]
  assert.ok(g,'Need an actually future scheduled game for scenario acceptance')
  await page.getByRole('combobox',{name:'Scenario matchup',exact:true}).selectOption(String(g.game_id))
  await page.getByRole('combobox',{name:'Scenario winner',exact:true}).selectOption(g.away)
  await page.waitForFunction(()=>{const s=document.querySelector('select[aria-label="Scenario winner"]');return s&&!s.disabled})
  assert.ok((await scenario.getByRole('status').innerText()).includes('1 pick applied'))
  await scenario.scrollIntoViewIfNeeded();await page.screenshot({path:`web/v6-evidence/scenario-${width}.png`})
  await scenario.getByRole('button',{name:'Reset to Baseline',exact:true}).click()
  await page.waitForFunction(baseline=>{const s=document.querySelector('[aria-label="Playoff what-if scenarios"]');return s.querySelector('.table-wrap[aria-busy="false"]')&&s.querySelector('tbody').innerText===baseline},baseline)
  assert.equal(await scenario.locator('tbody').innerText(),baseline,'Reset must exactly restore seeded baseline')
  let benchmark=null,benchmarkSamples=null,calibrationMs=null
  if(width===390){
   const cdp=await context.newCDPSession(page);await cdp.send('Emulation.setCPUThrottlingRate',{rate:4})
   // Median of five runs against the same predeclared 3,000 ms budget (unchanged). Fifteen CI runs of identical code
   // (Nov 29 - Dec 2, 2026) measured 1.7-3.5 s; the samples and runner CPU are recorded so slow-runner effects can be
   // told apart from regressions without relaxing the standard.
   const runs=[];for(let i=0;i<5;i++)runs.push(await page.evaluate(async({js,fixture})=>{const{simulate}=await import('data:text/javascript,'+encodeURIComponent(js));return simulate(fixture.input,{},fixture.now)},{js,fixture}))
   runs.sort((a,b)=>a.milliseconds-b.milliseconds)
   benchmark=runs[2]
   benchmarkSamples=runs.map(r=>Math.round(r.milliseconds))
   console.log(`4x CPU benchmark samples (ms): ${benchmarkSamples.join(', ')}; median ${Math.round(benchmark.milliseconds)}; runner CPU: ${cpus()[0]?.model ?? 'unknown'} x${cpus().length}`)
   // Calibration (log-only; the budget assertion below is unchanged): a fixed, app-independent workload timed under the same
   // throttle, so the benchmark can later be expressed relative to this runner's speed. See docs/operations/PERFORMANCE-NORMALIZATION.md.
   const calib=[];for(let i=0;i<5;i++)calib.push(await page.evaluate(()=>{const t=performance.now();let x=0x9e3779b9,s=0;const a=new Float64Array(100000)
    for(let r=0;r<2;r++){for(let j=0;j<a.length;j++){x^=x<<13;x^=x>>>17;x^=x<<5;a[j]=(x>>>0)/4294967296}const b=Array.from(a).sort((p,q)=>p-q);s+=b[1000]
     const o={};for(let j=0;j<20000;j++)o['k'+(j%977)]=(o['k'+(j%977)]||0)+a[j];s+=JSON.parse(JSON.stringify(o)).k1}
    return{ms:performance.now()-t,check:s}}))
   calib.sort((a,b)=>a.ms-b.ms);calibrationMs=Math.round(calib[2].ms)
   console.log(`4x CPU calibration samples (ms): ${calib.map(c=>Math.round(c.ms)).join(', ')}; median ${calibrationMs}; benchmark/calibration ${(benchmark.milliseconds/calibrationMs).toFixed(3)}`)
   await cdp.send('Emulation.setCPUThrottlingRate',{rate:1})
   assert.ok(benchmark.milliseconds<=3000,`Predeclared 4x CPU budget exceeded: ${benchmark.milliseconds} ms`)
   assert.deepEqual(benchmark.teams,fixture.cases[0].teams)
  }
  const scroll=await page.evaluate(()=>({page:document.documentElement.scrollWidth,viewport:innerWidth}))
  assert.ok(scroll.page<=scroll.viewport+1,JSON.stringify(scroll));assert.deepEqual(errors,[])
  results.push({width,crossPageContext:'exact',scenarioReset:'exact',benchmarkMs4x:benchmark?.milliseconds??null,benchmarkSamplesMs4x:benchmarkSamples,calibrationMs4x:calibrationMs,runnerCpu:cpus()[0]?.model??null,overflow:false,pageErrors:errors})
  await context.close()
 }
 await writeFile('web/v6-evidence/results.json',JSON.stringify(results,null,2)+'\n')
 console.log(JSON.stringify(results))
} catch(error){if(page)await page.screenshot({path:'web/v6-evidence/failure.png',fullPage:true}).catch(()=>{});throw error}
finally {if(browser)await browser.close();try{process.kill(-server.pid,'SIGTERM')}catch{server.kill()}}
