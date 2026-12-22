// Same real data, same journeys, both builds. Capture presentation; compare behavior.
import assert from 'node:assert/strict'
import {readFile,mkdir,writeFile} from 'node:fs/promises'
import {spawn} from 'node:child_process'
import {setTimeout as delay} from 'node:timers/promises'
import {createHash} from 'node:crypto'
import {chromium} from 'playwright'
import {chooseSection,assertNavigationFits,openDestination,PRIMARY,chooseSchool} from './section-navigation.mjs'
import {stageFor,serveStage,futureScenarioGames} from './season-stage.mjs'
// A what-if game still to be played: live while one remains, otherwise the controlled championship-week stage, served
// identically to both phases so they still compare the same data.
const stage=await stageFor(s=>futureScenarioGames(s.scenario,s.now).length>0)
const phase=process.env.EDITORIAL_PHASE
const SAVED=['Texas Tech','Texas A&M','Georgia']
// The postseason wordings of a saved-team row (web/src/EditorialHome.tsx, nextGame.ts postseasonStatus), never a week.
const POSTSEASON_LINE=/ · (vs\.|at) |^First-round bye · CFP quarterfinal next$|^No\. \d+ seed · CFP game not yet listed$|^Not in the CFP field · no bowl game listed yet$|^Eliminated from the CFP$|^Advanced · next CFP game not yet listed$|^Postseason game completed$/
// V9 Title Cases visible labels; the 'before' phase runs against the released V6 source, which predates it.
const L=(v9,released)=>phase==='before'?released:v9
assert.ok(['before','after'].includes(phase))
const directory=`web/polish-evidence/${phase}`
await mkdir(directory,{recursive:true})
const server=spawn('npm',['run','preview','--','--host','127.0.0.1','--port','4182','--strictPort'],{cwd:'web',stdio:'ignore',detached:true})
const url='http://127.0.0.1:4182/'
const hashes={}
for(const name of ['season-report.json','v6-program-context.json','v6-prediction-research.json','v6-scenario-input.json','v5-program-report-cards.json','v5-forecast-evaluation.json'])hashes[name]=createHash('sha256').update(await readFile('web/public/'+name)).digest('hex')
let browser,page
const records=[]
try {
 for(let i=0;i<40;i++){try{if((await fetch(url)).ok)break}catch{}await delay(500)}
 browser=await chromium.launch({headless:true})
 for(const width of [375,390,430,768,1536]) {
  const context=await browser.newContext({viewport:{width,height:width===1536?900:844},deviceScaleFactor:1})
  await serveStage(context,stage)
  await context.addInitScript(saved=>localStorage.setItem('cfba-favorites-v1',JSON.stringify(saved)),SAVED)
  page=await context.newPage();page.setDefaultTimeout(20000)
  const errors=[];page.on('pageerror',e=>errors.push(e.message))
  const proof={width,layout:{}}
  await page.goto(url,{waitUntil:'networkidle'})
  const nav=page.getByRole('navigation',{name:'Main navigation',exact:true})
  proof.navigation=await nav.getByRole('button').allTextContents()
  // Owner-approved V7 information architecture: Market replaces Research in the bottom bar; Research & Data moves to the menu.
  assert.deepEqual(proof.navigation,phase==='before'?['Home','Rankings','Teams','Playoffs','Research']:PRIMARY)
  const capture=async(name,{full=false,region=null}={})=>{
   if(region)await region.scrollIntoViewIfNeeded();else await page.evaluate(()=>scrollTo(0,0))
   const dimensions=await page.evaluate(()=>({width:innerWidth,scrollWidth:document.documentElement.scrollWidth,height:document.documentElement.scrollHeight}))
   assert.ok(dimensions.scrollWidth<=width+1,`${name}: page overflow ${JSON.stringify(dimensions)}`)
   proof.layout[name]=dimensions
   await page.screenshot({path:`${directory}/${name}-${width}.png`})
   if(full)await page.screenshot({path:`${directory}/${name}-${width}-full.png`,fullPage:true})
  }
  await page.getByRole('heading',{name:'Featured Matchups',exact:true}).waitFor()
  proof.favorites=await page.locator('.editorial-team-row').allTextContents()
  assert.equal(proof.favorites.length,3,'Three real saved-team rows must be visible')
  await capture('home',{full:true})
  if(width<768)assert.ok(proof.layout.home.height<=1688,'Home must remain within two phone screens')
  await nav.getByRole('button',{name:'Rankings',exact:true}).click()
  proof.rankings=await page.locator('#dashboard-panel tbody tr').evaluateAll(rows=>rows.slice(0,5).map(r=>[...r.querySelectorAll('td')].slice(0,5).map(c=>c.textContent.trim())))
  await capture('rankings')
  await nav.getByRole('button',{name:'Teams',exact:true}).click()
  await chooseSection(page,'Teams sections','Team Profiles')
  await chooseSchool(page, L('Choose School','Choose school'), 'Texas Tech')
  proof.profile=await page.locator('#profile-panel > .team-profile-grid .team-profile-tile strong').allTextContents()
  assert.equal(proof.profile.length,6)
  await capture('profile')
  await chooseSection(page,L('Team Profile Sections','Team Profile sections'),'Historical Intelligence')
  await assertNavigationFits(page,L('Team Profile Sections','Team Profile sections'),width)
  const program=page.getByRole('region',{name:'Program context for Texas Tech',exact:true})
  await program.getByText(L('FBS Win-Rate Change','FBS win-rate change'),{exact:true}).waitFor()
  proof.context=(await program.locator('.team-profile-tile strong').allTextContents()).map(s=>parseFloat(s))
  assert.ok(proof.context.every(Number.isFinite))
  await capture('program',{region:program})
  await program.locator('summary').click()
  await program.getByText('Roster retention is returning observed members',{exact:false}).waitFor()
  await program.getByRole('link').first().waitFor()
  await chooseSection(page,'Teams sections','Compare & What If')
  await chooseSchool(page, L('First School','First school'), 'Texas Tech')
  await chooseSchool(page, L('Second School','Second school'), 'Texas A&M')
  await page.locator('.matchup-result').waitFor()
  proof.matchup=await page.locator('.matchup-result').textContent()
  await capture('compare',{full:true})
  if(phase==='after')await page.getByText(L('Program Histories and Report Cards','Program histories and report cards'),{exact:true}).click()
  await page.getByRole('region',{name:'CFA Program Report Card for Texas Tech',exact:true}).getByRole('heading').waitFor()
  await page.getByRole('region',{name:'Historical FBS results',exact:true}).getByRole('heading',{name:'Historical FBS results comparison'}).waitFor()
  if(phase==='before')await nav.getByRole('button',{name:'Research',exact:true}).click();else await openDestination(page,'Research')
  const archive=page.getByRole('region',{name:'Independent pregame forecast verification',exact:true})
  await archive.getByRole('heading').waitFor()
  const research=page.getByRole('region',{name:'Experimental prediction research',exact:true})
  await research.getByText('3,059',{exact:false}).waitFor()
  if(phase==='after')assert.equal(await archive.locator('.research-scoreline strong').evaluate(el=>{const r=document.createRange();r.selectNodeContents(el);return new Set([...r.getClientRects()].map(rect=>Math.round(rect.top))).size}),1,'Accuracy percentage must stay on one line')
  await capture('research',{full:true})
  if(phase==='after')await archive.getByText(L('Scores, Sample and Publication Record','Scores, sample and publication record'),{exact:true}).click()
  await archive.locator('thead th').filter({hasText:L('Predicted Winner Confidence','Predicted winner confidence')}).waitFor()
  proof.verifiedScores=await archive.locator('tbody').textContent()
  assert.equal(await archive.locator('tbody tr').count(),3)
  await research.locator('details > summary').click()
  proof.researchTables=await research.locator('tbody').allTextContents()
  assert.ok((await research.innerText()).includes('95% interval'))
  if(phase==='after')await page.getByText(L('Full Tracked-Season Results','Full tracked-season results'),{exact:true}).click()
  proof.ledger=await page.getByRole('region',{name:'Historical Prediction Accuracy',exact:true}).textContent()
  await nav.getByRole('button',{name:'Playoffs',exact:true}).click()
  const scenario=page.getByRole('region',{name:'Playoff what-if scenarios',exact:true})
  await scenario.getByRole('button',{name:L('Explore Scenarios','Explore scenarios'),exact:true}).click()
  await page.waitForFunction(()=>{const s=document.querySelector('[aria-label="Scenario matchup"]');return s&&!s.disabled})
  const baseline=await scenario.locator('tbody').textContent()
  // A genuinely future scheduled game from the staged data (a fixed game id goes stale once it is played).
  const scenarioInput=stage.scenario
  const future=futureScenarioGames(scenarioInput,stage.now)
  const pick=future.find(g=>g.home==='Army')||future[0]
  assert.ok(pick,'Need a future scheduled game for scenario parity')
  proof.pick=`${pick.away} beats ${pick.home} (game ${pick.game_id})`
  await page.getByRole('combobox',{name:'Scenario matchup',exact:true}).selectOption(String(pick.game_id))
  await page.getByRole('combobox',{name:'Scenario winner',exact:true}).selectOption(pick.away)
  // Applied pick, confirmed by the scenario's own status (any future game, whether or not it moves the visible rows).
  await page.waitForFunction(()=>{const s=document.querySelector('[aria-label="Playoff what-if scenarios"]');return s.querySelector('.table-wrap[aria-busy="false"]')&&/1 pick applied|· 1 selected outcomes/.test(s.querySelector('[role="status"]')?.textContent||'')})
  proof.scenario=await scenario.locator('tbody').textContent()
  await capture('scenarios',{region:scenario})
  await scenario.getByRole('button',{name:L('Reset to Baseline','Reset to baseline'),exact:true}).click()
  await page.waitForFunction(baseline=>{const s=document.querySelector('[aria-label="Playoff what-if scenarios"]');return s.querySelector('.table-wrap[aria-busy="false"]')&&s.querySelector('tbody').textContent===baseline},baseline)
  assert.equal(await scenario.locator('tbody').textContent(),baseline)
  if(phase==='after'){
   // Attribution of the owner-approved amendments (A1 #119 and #121: verified conference title games and the official
   // 2026 selection rules; A2 #122: first-round home field). They act only through the packet's title_games and
   // selection_rules; after Selection Sunday also official_field, the committee's announced field and seeds, #160). The
   // same build, with only those fields removed from the same packet, must reproduce the frozen V6 result exactly
   // (compared below), so any remaining scenario difference comes solely from the approved amendments.
   await context.route('**/v6-scenario-input.json',async route=>{const {title_games,selection_rules,official_field,...plain}=scenarioInput;await route.fulfill({contentType:'application/json',body:JSON.stringify(plain)})})
   await page.reload({waitUntil:'networkidle'})
   await nav.getByRole('button',{name:'Playoffs',exact:true}).click()
   await scenario.getByRole('button',{name:L('Explore Scenarios','Explore scenarios'),exact:true}).click()
   await page.waitForFunction(()=>{const s=document.querySelector('[aria-label="Scenario matchup"]');return s&&!s.disabled})
   await page.getByRole('combobox',{name:'Scenario matchup',exact:true}).selectOption(String(pick.game_id))
   await page.getByRole('combobox',{name:'Scenario winner',exact:true}).selectOption(pick.away)
   await page.waitForFunction(()=>{const s=document.querySelector('[aria-label="Playoff what-if scenarios"]');return s.querySelector('.table-wrap[aria-busy="false"]')&&/1 pick applied|· 1 selected outcomes/.test(s.querySelector('[role="status"]')?.textContent||'')})
   proof.scenarioWithoutAmendments=await scenario.locator('tbody').textContent()
   await context.unroute('**/v6-scenario-input.json')
  }
  assert.deepEqual(errors,[])
  proof.errors=errors
  records.push(proof)
  await context.close()
 }
 await writeFile(`${directory}/proof.json`,JSON.stringify({hashes,records},null,2)+'\n')
 if(phase==='after'){
  const before=JSON.parse(await readFile('web/polish-evidence/before/proof.json','utf8'))
  assert.deepEqual(hashes,before.hashes,'Before/after must use identical real data bytes')
  const authorized=[],authorizedFavorites=[],authorizedRecords=[],scenarioInput=stage.scenario
  for(let i=0;i<records.length;i++){
   // Navigation is asserted per phase above; every other visible metric and behaviour must stay identical.
   const {layout:beforeLayout,navigation:beforeNavigation,scenario:beforeScenario,favorites:beforeFavorites,...a}=before.records[i],{layout:afterLayout,navigation:afterNavigation,scenario:afterScenario,scenarioWithoutAmendments,favorites:afterFavorites,...b}=records[i]
   // Profile Record tile: identical, except that published bowl and CFP finals are added and stated separately (owner
   // direction, issue #230: "season records with postseason explicitly accounted for"). The regular-season record the
   // released build showed must be exactly the record minus those postseason results; nothing else may change.
   const RECORD=2,recordWas=a.profile?.[RECORD],recordNow=b.profile?.[RECORD]
   if(recordNow!==recordWas){
    const was=recordWas.match(/^(\d+)–(\d+)$/),now=recordNow.match(/^(\d+)–(\d+) \(postseason (\d+)–(\d+)\)$/)
    assert.ok(was&&now&&+now[1]-+now[3]===+was[1]&&+now[2]-+now[4]===+was[2]&&+now[3]+ +now[4]>0,`Only postseason results may be added to the record: ${recordWas} -> ${recordNow}`)
    authorizedRecords.push({width:records[i].width,released:recordWas,with_postseason:recordNow})
    b.profile=b.profile.map((v,j)=>j===RECORD?recordWas:v)
   }
   assert.deepEqual(b,a,'Visible metrics, model output, favorites and research must remain identical')
   // Saved-team rows: identical, except that where the released Home had no regular-season game to name ("No upcoming
   // game listed", "Forecast unavailable") a row may name the published postseason status instead (owner correction
   // 2026-12-07, #164). Team, rank and record stay identical; a regular-season row may not change at all.
   assert.equal(afterFavorites.length,beforeFavorites.length,'Saved-team rows must remain identical')
   afterFavorites.forEach((row,j)=>{
    const was=beforeFavorites[j]
    if(row===was)return
    const name=SAVED[j],m=was.match(/^(.*)No upcoming game listed(#\d+ · \d+–\d+|Unranked)Forecast unavailable›$/)
    assert.ok(m&&m[1]===name,`Only a saved team without a regular-season game may change: ${was} -> ${row}`)
    const rest=row.startsWith(name)&&row.slice(name.length),tail=rest&&rest.match(new RegExp(`^(.+)${m[2]}(Forecast unavailable|\\d+\\.\\d% to win)›$`))
    assert.ok(tail&&!/^W\d+ · /.test(tail[1])&&POSTSEASON_LINE.test(tail[1]),`A changed saved-team row may only name its postseason status: ${row}`)
    authorizedFavorites.push({width:records[i].width,released:was,with_postseason:row})
   })
   // Scenario: exact V6 parity without the amendment inputs; a difference with them only when the packet carries them.
   assert.equal(scenarioWithoutAmendments,beforeScenario,'Without the approved amendment inputs the scenario must match the frozen V6 result exactly')
   if(afterScenario!==beforeScenario){
    assert.ok((scenarioInput.title_games&&scenarioInput.selection_rules)||scenarioInput.official_field,'A scenario difference is authorized only by the approved amendment inputs')
    authorized.push({width:records[i].width,pick:records[i].pick,frozen_v6:beforeScenario,with_amendments:afterScenario})
   }
  }
  await writeFile('web/polish-evidence/behavior-parity.json',JSON.stringify({status:'passed',viewports:records.map(r=>r.width),sameData:true,unchanged:['navigation','favorites (team, rank and record; regular-season rows exactly)','rankings','profile metrics','program metrics','matchup probabilities','verified scoring','research tables','tracked ledger','scenario results without amendment inputs (exact)','scenario reset'],authorized_amendment_differences:authorized,authorized_postseason_status_rows:authorizedFavorites,authorized_postseason_records:authorizedRecords,reference:'docs/VISUAL-PARITY-AMENDMENTS.md'},null,2)+'\n')
 }
 console.log(`${phase}: seven pages captured at all five widths; data and functionality verified`)
} catch(error){if(page)await page.screenshot({path:`${directory}/failure.png`,fullPage:true}).catch(()=>{});throw error}
finally {if(browser)await browser.close();try{process.kill(-server.pid,'SIGTERM')}catch{server.kill()}}
