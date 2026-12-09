import assert from 'node:assert/strict';
import {Reader,digest,attachFreshness,homeNextGame,teamsNextGame} from './reader.mjs';
import {writeFile} from 'node:fs/promises';
const files=new Map(); let checks=0;
const check=(name,fn)=>{fn();checks++;console.log('PASS',name)};
function bundle(revision) {
 const facts={games:[{game_id:'cfp-7-10',home:'team:miami',away:'team:ttu',completed:false,sequence:1,start_date:null}],official_field:['team:miami','team:ttu']};
 const artifact=data=>{const bytes=JSON.stringify(data), sha256=digest(bytes),path=`objects/${sha256}.json`; files.set(path,bytes);return {path,sha256}};
 const f=artifact(facts),fm={schema:'foundation-facts/1',facts_revision:revision,facts_sha256:f.sha256,official_field:facts.official_field,artifact:f};
 const m={schema:'foundation-public/1',generation:revision,facts_revision:revision,facts_sha256:f.sha256,official_field:facts.official_field,artifacts:{facts:f}};
 for(const k of ['official','standard','momentum'])m.artifacts[k]=artifact({facts_revision:revision,official_field:facts.official_field,model:k});
 files.set('facts-manifest.json',JSON.stringify(fm));files.set('manifest.json',JSON.stringify(m));return {fm,m,facts};
}
const started=performance.now(); const get=async p=>{if(!files.has(p))throw Error('offline');return files.get(p)};
const r=new Reader(get);let b=bundle(1);await r.refresh();check('complete generation independently verified',()=>assert.equal(r.state.status,'Current'));
const old=r.state.analytics;b=bundle(2);files.delete('manifest.json');await r.refresh();check('new facts visible despite analytical failure',()=>{assert.equal(r.state.facts.revision,2);assert.equal(r.state.analytics,old);assert.equal(r.state.status,'Analytics Pending')});
b=bundle(2);files.set(b.m.artifacts.standard.path,'corrupt');await r.refresh();check('corrupt model cannot replace last coherent generation',()=>assert.equal(r.state.analytics,old));
b=bundle(2);b.m.official_field=['wrong'];files.set('manifest.json',JSON.stringify(b.m));await r.refresh();check('mixed official field rejected',()=>assert.equal(r.state.status,'Analytics Pending'));
b=bundle(2);const forged=JSON.stringify({facts_revision:1,official_field:b.fm.official_field});const forgedPath='objects/forged.json';files.set(forgedPath,forged);b.m.artifacts.standard={path:forgedPath,sha256:digest(forged)};files.set('manifest.json',JSON.stringify(b.m));await r.refresh();check('valid hash cannot hide stale model facts',()=>assert.equal(r.state.status,'Analytics Pending'));
b=bundle(2);b.fm.artifact.path='../secret.json';files.set('facts-manifest.json',JSON.stringify(b.fm));await r.refresh();check('unsafe object path rejected',()=>assert.match(r.state.status,/Invalid/));
b=bundle(2);await r.refresh();check('recovery promotes complete generation',()=>assert.equal(r.state.status,'Current'));
bundle(1);await r.refresh();check('rollback rejected and last verified facts labeled',()=>{assert.equal(r.state.facts.revision,2);assert.match(r.state.status,/Last Verified/)});
files.clear();await r.refresh();check('offline never reported current',()=>assert.match(r.state.status,/Offline/));
b=bundle(3);let unblock;const gate=new Promise(x=>unblock=x);let first=true;const rr=new Reader(async p=>{if(first){first=false;const captured=files.get(p);await gate;return captured}return get(p)});const slow=rr.refresh();bundle(4);await rr.refresh();unblock();await slow;check('late request cannot overwrite newer refresh',()=>assert.equal(rr.state.facts.revision,4));
for(const team of ['team:ttu','team:miami','team:unknown'])check('Home and Teams share next-game selection '+team,()=>assert.deepEqual(homeNextGame(team,b.facts),teamsNextGame(team,b.facts)));
check('unknown kickoff remains unknown',()=>assert.match(homeNextGame('team:ttu',b.facts).kickoff,/Not Yet Announced/));
check('official field survives missing schedule',()=>assert.match(homeNextGame('team:ttu',{games:[],official_field:['team:ttu']}).status,/CFP/));
const events=new EventTarget();let polls=0,callback,cleared=false;const detach=attachFreshness({refresh:()=>{polls++}},events,{setInterval:f=>(callback=f,1),clearInterval:()=>cleared=true});events.dispatchEvent(new Event('visibilitychange'));callback();detach();events.dispatchEvent(new Event('visibilitychange'));check('foreground refresh, polling, teardown',()=>{assert.equal(polls,3);assert.ok(cleared)});
await writeFile(new URL('./results.json',import.meta.url),JSON.stringify({checks,passed:true,wall_ms:performance.now()-started,node:process.version,evidence_kind:'local controlled fixtures; no browser or installed PWA demonstration',production_spec_revision:'793f150bb2c9998db44df019641c97a1fe3e42bc'},null,2));
