import {Miniflare} from 'miniflare';
import {readFile,mkdir,writeFile} from 'node:fs/promises';
import {performance} from 'node:perf_hooks';
import {createHash} from 'node:crypto';
import worker,{canonical,signedHeaders,tick,sha} from './worker.mjs';
import {seed} from './seed.mjs';
const started=new Date().toISOString(),start=performance.now(),usageStart=process.cpuUsage(),secret='local-test-only-not-a-real-credential-000000000000';
const env={ROLE:'publisher',START_AT:new Date(Date.now()-60000).toISOString(),STOP_AT:new Date(Date.now()+13*86400000).toISOString(),REAL_SOURCES_ENABLED:'false',ENABLE_FIXTURE_INGESTION:'true',SEASON:'2026',READER_ORIGIN:'https://cfa-proof-reader.example.test',INGEST_SECRET:secret};
const mf=new Miniflare({scriptPath:new URL('./worker.mjs',import.meta.url).pathname,modules:true,compatibilityDate:'2026-07-01',d1Databases:['STATE'],bindings:env,cf:false,host:'127.0.0.1'});
const assertions={};function check(n,v){assertions[n]=!!v;if(!v)throw new Error(n);}
const db=await mf.getD1Database('STATE');const fixture=await seed(db);env.STATE=db;
let nonce=0;const observation=(id,extra={})=>({id,kind:'game_final',season:2026,source_id:'fixture:school',observed_at:new Date(Date.now()-10000).toISOString(),source_published_at:new Date(Date.now()-11000).toISOString(),source_available_at:new Date(Date.now()-10500).toISOString(),actual_event_at:null,actual_event_evidence:null,provenance:'synthetic',game_id:'game:2026:proof-1',home:fixture.teams[0].id,away:fixture.teams[1].id,home_score:28,away_score:21,...extra});
const bat=(id,revision,rows)=>({batch_id:id,season:2026,expected_revision:revision,observations:rows});
async function post(input,options={}){
 const body=canonical(input),headers=await signedHeaders(secret,'POST','/v1/ingest',body,options.at,newNonce());
 Object.assign(headers,options.headers||{});const response=await mf.dispatchFetch('http://proof/v1/ingest',{method:'POST',headers,body});return {response,result:await response.json(),body,headers};
}
function newNonce(){return 'nonce:local-test:'+String(++nonce).padStart(8,'0');}
async function current(){const r=await mf.dispatchFetch('http://proof/v1/manifest');return r.json();}
async function rejection(name,input){const a=await post(input);check(name,a.response.status===200&&['rejected','superseded'].includes(a.result.outcome));return a;}
try{
 let fm=await current();check('genesis_revision_zero',fm.facts_revision===0);
 const a=await post(bat('first',0,[observation('obs:first')]));check('signed_ingest_accepted',a.response.status===200&&a.result.outcome==='accepted');
 const replay=await mf.dispatchFetch('http://proof/v1/ingest',{method:'POST',headers:a.headers,body:a.body});check('nonce_replay_blocked',replay.status===409);
 const dup=await post(JSON.parse(a.body));check('batch_duplicate_terminal',dup.result.redelivery===true&&dup.result.outcome==='accepted');
 fm=await current();check('duplicate_does_not_advance',fm.facts_revision===1);
 let r=await mf.dispatchFetch('http://proof'+fm.artifact.path,{headers:{Origin:env.READER_ORIGIN}}),b=await r.text();check('actual_immutable_read_hash',await sha(b)===fm.facts_sha256&&r.headers.get('ETag')===fm.facts_sha256);check('exact_cors',r.headers.get('Access-Control-Allow-Origin')===env.READER_ORIGIN);
 r=await mf.dispatchFetch('http://proof/v1/manifest',{headers:{Origin:'https://unapproved.example.test'}});check('unapproved_origin_no_cors',r.headers.get('Access-Control-Allow-Origin')===null);
 r=await mf.dispatchFetch('http://proof/v1/ingest',{method:'POST',body:'{}'});check('unsigned_write_rejected',r.status===400);
 const invalid=await post(bat('bad-signature',1,[observation('obs:bad-signature')]),{headers:{'X-Proof-Signature':'0'.repeat(64)}});check('bad_mac_rejected',invalid.response.status===400);
 const expired=await post(bat('expired',1,[observation('obs:expired')]),{at:new Date(Date.now()-120000).toISOString()});check('expired_signature_rejected',expired.response.status===410);
 await rejection('negative_score_rejected',bat('negative',1,[observation('obs:negative',{home_score:-1})]));
 await rejection('unknown_team_rejected',bat('identity',1,[observation('obs:identity',{home:'unknown'})]));
 await rejection('real_source_stays_disabled',bat('source',1,[observation('obs:source',{source_id:'real:disabled'})]));
 await rejection('invalid_calendar_time_rejected',bat('bad-calendar',1,[observation('obs:calendar',{source_published_at:'2026-02-30T00:00:00Z'})]));
 await rejection('non_synthetic_provenance_rejected',bat('provenance',1,[observation('obs:provenance',{provenance:'live'})]));
 const poll=(id,edition,teams=fixture.teams.map(x=>x.id))=>({id,kind:'ap_top25',season:2026,source_id:'fixture:school',observed_at:new Date(Date.now()-1000).toISOString(),source_published_at:new Date(Date.now()-2000).toISOString(),source_available_at:new Date(Date.now()-1500).toISOString(),actual_event_at:null,actual_event_evidence:null,provenance:'synthetic',edition,teams});
 await rejection('partial_poll_rejected',bat('partial',1,[poll('obs:partial',1,fixture.teams.slice(0,24).map(x=>x.id))]));
 check('unsafe_rejections_no_pointer_change',(await current()).facts_revision===1);
 const simultaneous=await Promise.all([post(bat('poll-one',1,[poll('obs:poll-one',1)])),post(bat('poll-two',1,[poll('obs:poll-two',2)]))]);
 check('concurrent_revision_cas_one_winner',simultaneous.filter(x=>x.result.outcome==='accepted').length===1&&simultaneous.filter(x=>x.response.status===409).length===1);
 fm=await current();check('whole_poll_visible_only',Object.values(JSON.parse(await (await mf.dispatchFetch('http://proof'+fm.artifact.path)).text()).rankings).every(x=>x.teams.length===25));
 const sameEdition=simultaneous.find(x=>x.result.outcome==='accepted').result.details[0].id==='obs:poll-one'?1:2;
 await rejection('same_edition_conflict_quarantined',bat('poll-conflict',fm.facts_revision,[poll('obs:poll-conflict',sameEdition,[...fixture.teams.map(x=>x.id)].reverse())]));
 const older=observation('obs:old',{observed_at:new Date(Date.now()-500).toISOString(),source_published_at:new Date(Date.now()-30000).toISOString(),source_available_at:new Date(Date.now()-29000).toISOString()});
 const stale=await post(bat('stale',fm.facts_revision,[older]));check('old_source_new_observation_terminal',stale.result.outcome==='superseded');
 for(let i=0;i<3;i++){const redelivery=await post(JSON.parse(stale.body));check('stale_redelivery_'+i,redelivery.result.redelivery===true);}
 const field={...poll('obs:field',1,fixture.teams.slice(0,12).map(x=>x.id)),kind:'official_field',source_id:'fixture:selection'};
 const fieldResult=await post(bat('field',fm.facts_revision,[field]));check('official_field_atomic',fieldResult.result.outcome==='accepted'&&(await current()).official_field.length===12);
 // Race on one idempotency key with different signed bytes: at most one can win.
 const raceRevision=(await current()).facts_revision;
 const raceRows=[observation('obs:key-race-one',{source_id:'fixture:verification',home_score:31,observed_at:new Date(Date.now()-100).toISOString(),source_published_at:new Date(Date.now()-300).toISOString(),source_available_at:new Date(Date.now()-200).toISOString()}),observation('obs:key-race-two',{source_id:'fixture:verification',home_score:35,observed_at:new Date(Date.now()-100).toISOString(),source_published_at:new Date(Date.now()-300).toISOString(),source_available_at:new Date(Date.now()-200).toISOString()})];
 const keyRace=await Promise.all(raceRows.map(row=>post(bat('key-race',raceRevision,[row]))));
 check('concurrent_idempotency_collision_single_winner',keyRace.filter(x=>x.result.outcome==='accepted').length===1&&keyRace.filter(x=>x.response.status===409).length===1);
 const latestManifest=await current(),latestFacts=JSON.parse(await (await mf.dispatchFetch('http://proof'+latestManifest.artifact.path)).text());
 check('verified_correction_state_and_lineage',latestFacts.games['game:2026:proof-1'].verification_state==='verified'&&latestFacts.games['game:2026:proof-1'].correction_of==='obs:first');
 const oldFacts=await (await mf.dispatchFetch('http://proof/v1/facts?season=2026&revision=1')).json();check('earlier_provisional_revision_immutable',oldFacts.games['game:2026:proof-1'].verification_state==='provisional'&&oldFacts.games['game:2026:proof-1'].home_score===28);
 // Same canonical teams may belong to another football season without rewriting identity.
 const nextFacts={...fixture.facts,season:2027},nextPayload=canonical(nextFacts),nextHash=await sha(nextPayload);
 await db.batch([...fixture.teams.map(t=>db.prepare('INSERT INTO teams VALUES(?,?,?)').bind(t.id,2027,t.label)),db.prepare('INSERT INTO games VALUES(?,?,?,?,?)').bind('game:2027:proof-1',2027,fixture.teams[0].id,fixture.teams[1].id,'2026-01-01T00:00:00Z'),db.prepare('INSERT INTO heads VALUES(?,?,?,?)').bind(2027,0,nextPayload,nextHash),db.prepare('INSERT INTO revisions VALUES(?,?,?,?,?)').bind(2027,0,nextPayload,nextHash,new Date().toISOString())]);
 check('same_canonical_team_two_seasons',(await db.prepare('SELECT count(*) AS n FROM teams WHERE id=?').bind(fixture.teams[0].id).first()).n===2);
 const wrongSeason=await post({batch_id:'wrong-game-season',season:2027,expected_revision:0,observations:[observation('obs:wrong-season-game',{season:2027})]});check('cross_season_game_identity_rejected',wrongSeason.result.outcome==='rejected');
 const nextSeason=await post({batch_id:'next-season',season:2027,expected_revision:0,observations:[observation('obs:next-season',{season:2027,game_id:'game:2027:proof-1'})]});check('second_season_canonical_facts_independent',nextSeason.result.outcome==='accepted'&&(await current()).season===2026);
 // D1 actual batch rollback emulation: force an SQL constraint failure after a head write.
 const before=await db.prepare('SELECT payload FROM heads WHERE season=2026').first();let rolled=false;
 try{await db.batch([db.prepare("UPDATE heads SET payload='broken' WHERE season=2026"),db.prepare("INSERT INTO nonces VALUES('duplicate-force','x')"),db.prepare("INSERT INTO nonces VALUES('duplicate-force','x')")]);}catch{rolled=true;}
 check('d1_batch_rolls_back_all_statements',rolled&&(await db.prepare('SELECT payload FROM heads WHERE season=2026').first()).payload===before.payload);
 const scheduler={...env,ROLE:'scheduler'};const scheduled=Date.now()-15000;
 await tick({scheduledTime:scheduled},scheduler);await tick({scheduledTime:scheduled},scheduler);
 check('same_cron_slot_idempotent',(await db.prepare('SELECT count(*) AS n FROM ticks').first()).n===1);
 const tickrow=await db.prepare('SELECT * FROM ticks').first();check('scheduled_vs_actual_start_recorded',tickrow.lag_ms>=15000&&tickrow.source_state==='disabled:no-source-acquisition');
 // Exercise the actual Worker scheduled handler in workerd, not only imported helper code.
 const smf=new Miniflare({scriptPath:new URL('./worker.mjs',import.meta.url).pathname,modules:true,compatibilityDate:'2026-07-01',d1Databases:['STATE'],bindings:Object.fromEntries(Object.entries({...env,ROLE:'scheduler'}).filter(([k])=>k!=='STATE')),cf:false,host:'127.0.0.1'});
 try{
  const sdb=await smf.getD1Database('STATE');await seed(sdb);const sw=await smf.getWorker();
  await sw.scheduled({scheduledTime:Date.now()-15000,cron:'* * * * *'});
  const actualTick=await sdb.prepare('SELECT * FROM ticks').first();check('actual_workerd_scheduled_handler',!!actualTick&&actualTick.source_state==='disabled:no-source-acquisition');
  const dayNow=new Date().toISOString().slice(0,10),dueNow=Date.parse(dayNow+'T11:23:00Z');
  if(Date.now()>=dueNow)check('actual_baseline_catchup_without_game_window',(await sdb.prepare('SELECT count(*) AS n FROM jobs').first()).n===1);
  else check('actual_baseline_not_queued_before_due',(await sdb.prepare('SELECT count(*) AS n FROM jobs').first()).n===0);
 }finally{await smf.dispose();}
 const mutating=(await db.prepare('SELECT count(*) AS n FROM nonces').first()).n;
 let expiredBlocked=false;try{await tick({scheduledTime:Date.now()-1000},{...scheduler,STOP_AT:new Date(Date.now()-1).toISOString()});}catch{expiredBlocked=true;}
 check('expired_scheduler_no_mutations',expiredBlocked&&(await db.prepare('SELECT count(*) AS n FROM ticks').first()).n===1);
 // Actual workerd request streams across expiry: no batch may begin after its body completes.
 const deadline=Date.now()+1500,emf=new Miniflare({scriptPath:new URL('./worker.mjs',import.meta.url).pathname,modules:true,compatibilityDate:'2026-07-01',d1Databases:['STATE'],bindings:{...Object.fromEntries(Object.entries(env).filter(([k])=>k!=='STATE')),STOP_AT:new Date(deadline).toISOString()},cf:false,host:'127.0.0.1'});
 try{
  const edb=await emf.getD1Database('STATE');await seed(edb);
  const initialCounts=await edb.prepare('SELECT (SELECT count(*) FROM nonces) AS nonces,(SELECT count(*) FROM batches) AS batches,(SELECT count(*) FROM tickets) AS tickets,(SELECT revision FROM heads WHERE season=2026) AS revision').first();
  const wait=Math.max(0,deadline-Date.now()-100);if(wait)await new Promise(r=>setTimeout(r,wait));
  const requestStarted=Date.now(),slowBody=canonical(bat('slow-body',0,[observation('obs:slow-body')])),slowHeaders=await signedHeaders(secret,'POST','/v1/ingest',slowBody,new Date().toISOString(),'nonce:actual-slow-stream');
  const split=Math.floor(slowBody.length/2),slowStream=new ReadableStream({async start(controller){controller.enqueue(new TextEncoder().encode(slowBody.slice(0,split)));await new Promise(r=>setTimeout(r,250));controller.enqueue(new TextEncoder().encode(slowBody.slice(split)));controller.close();}});
  const slow=await emf.dispatchFetch('http://proof/v1/ingest',{method:'POST',headers:slowHeaders,body:slowStream,duplex:'half'}),slowResult=await slow.json();
  const afterCounts=await edb.prepare('SELECT (SELECT count(*) FROM nonces) AS nonces,(SELECT count(*) FROM batches) AS batches,(SELECT count(*) FROM tickets) AS tickets,(SELECT revision FROM heads WHERE season=2026) AS revision').first();
  check('slow_body_started_before_and_finished_after_stop',requestStarted<deadline&&Date.now()>deadline);
  check('workerd_slow_body_expiry_returns_410',slow.status===410&&/expired/.test(slowResult.error));
  check('workerd_slow_body_expiry_zero_d1_mutations',canonical(initialCounts)===canonical(afterCounts));
 }finally{await emf.dispose();}
 const inert={...env,STOP_AT:new Date(Date.now()-1).toISOString()};const denied=await worker.fetch(new Request('http://proof/v1/ingest',{method:'POST',body:'{}'}),inert);check('expired_ingestion_before_d1',denied.status===410&&(await db.prepare('SELECT count(*) AS n FROM nonces').first()).n===mutating);
 const clock={...env,START_AT:new Date(Date.now()-60000).toISOString(),STOP_AT:new Date(Date.now()+15*86400000).toISOString()};check('longer_than_14days_rejected',(await worker.fetch(new Request('http://proof/v1/manifest'),clock)).status===410);
 const stored=await db.prepare("SELECT * FROM storage_budget WHERE id='pilot'").first(),storageRevision=(await current()).facts_revision;
 const budgetRow=id=>observation(id,{source_id:'fixture:verification',home_score:42,observed_at:new Date(Date.now()-1).toISOString(),source_published_at:new Date(Date.now()-10).toISOString(),source_available_at:new Date(Date.now()-5).toISOString()});
 await db.prepare("UPDATE storage_budget SET revisions_bytes=? WHERE id='pilot'").bind(8*1024*1024).run();
 const revisionCap=await post(bat('revision-budget',storageRevision,[budgetRow('obs:revision-budget')]));check('snapshot_byte_budget_atomic_rejection',revisionCap.response.status===429&&revisionCap.result.outcome==='storage_cap'&&(await current()).facts_revision===storageRevision);
 await db.prepare("UPDATE storage_budget SET revisions_bytes=?,observation_bytes=? WHERE id='pilot'").bind(stored.revisions_bytes,8*1024*1024).run();
 const observationCap=await post(bat('observation-budget',storageRevision,[budgetRow('obs:observation-budget')]));check('observation_byte_budget_atomic_rejection',observationCap.response.status===429&&observationCap.result.outcome==='storage_cap'&&(await current()).facts_revision===storageRevision);
 await db.prepare("UPDATE storage_budget SET observation_bytes=?,physical_stop=1 WHERE id='pilot'").bind(stored.observation_bytes).run();
 const noncesBeforeStop=(await db.prepare('SELECT count(*) AS n FROM nonces').first()).n;
 const physicalStop=await post(bat('physical-stop',storageRevision,[budgetRow('obs:physical-stop')]));check('physical_stop_blocks_nonce_and_fact_writes',physicalStop.response.status===429&&(await db.prepare('SELECT count(*) AS n FROM nonces').first()).n===noncesBeforeStop);
 const ticksBeforeStop=(await db.prepare('SELECT count(*) AS n FROM ticks').first()).n;
 await tick({scheduledTime:Date.now()-1000},scheduler);check('physical_stop_blocks_scheduler_writes',(await db.prepare('SELECT count(*) AS n FROM ticks').first()).n===ticksBeforeStop);
 await db.prepare("UPDATE storage_budget SET physical_stop=0 WHERE id='pilot'").run();
 const day=new Date().toISOString().slice(0,10);await db.prepare('UPDATE usage SET ingests=128 WHERE day=?').bind(day).run();
 const quota=await post(bat('quota',(await current()).facts_revision,[observation('obs:quota')]));check('daily_write_cap_fail_closed',quota.response.status===429);
 const count=(await db.prepare('SELECT count(*) AS n FROM nonces').first()).n;
 await post(JSON.parse(stale.body));check('redelivery_cannot_bypass_daily_cap',(await db.prepare('SELECT count(*) AS n FROM nonces').first()).n===count);
 const ledger=await db.prepare('SELECT * FROM usage').all(),physicalMetadata=(await db.prepare('SELECT 1').run()).meta;const files=['worker.mjs','reader-worker.mjs','schema.sql','seed.mjs','test.mjs','package-lock.json'];const hashes={};for(const f of files)hashes[f]=createHash('sha256').update(await readFile(new URL(f,import.meta.url))).digest('hex');
 await mkdir(new URL('./results/',import.meta.url),{recursive:true});
 const receipt={status:'Passed local workerd/Miniflare D1 emulation checks; NOT hosted acceptance',started_at:started,finished_at:new Date().toISOString(),assertions,metrics:{checks:Object.keys(assertions).length,wall_ms:performance.now()-start,node_cpu_us:process.cpuUsage(usageStart),node_peak_rss_bytes:process.resourceUsage().maxRSS*1024},runtime:{node:process.version,miniflare:'4.20260730.0'},source_hashes:hashes,d1_usage:ledger.results,d1_physical_metadata:physicalMetadata,limits:{MAX_BODY:16384,MAX_OBSERVATIONS:8,MAX_SNAPSHOT:65536,MAX_INGESTS_DAY:128,MAX_TICKS_DAY:1500,MAX_TOTAL_REVISION_BYTES:8*1024*1024,MAX_TOTAL_OBSERVATION_BYTES:8*1024*1024,PHYSICAL_STOP_OBSERVED_BYTES:40*1024*1024},source_acquisition:'disabled',new_service_accounts:0,external_deployments:0,additional_service_fees_usd:0,limitations:['Emulation does not enforce or prove Cloudflare Free CPU 10ms fit, edge scheduling, public availability, network latency or production SLO.','STOP_AT rejects execution before D1; removing cron control-plane trigger still requires verified external teardown before actual deployment.','Source requests and real data-provider latency untested; all ingest observations synthetic.','Node resource metrics exclude workerd child process; hosted CPU/RAM not measured.','Only one cron belongs to scheduler; reader and facts have none.','Storage counters enforce UTF-8 payload byte limits. A returned size_after>=40MiB latches future writes; emulation and current fixtures do not establish a universal physical 50MiB ceiling.']};
 const finalManifest=await current(),finalRaw=await (await mf.dispatchFetch('http://proof'+finalManifest.artifact.path)).text();
 await writeFile(new URL('./results/reader-fixture.manifest.json',import.meta.url),JSON.stringify(finalManifest,null,2));
 await writeFile(new URL('./results/reader-fixture.facts.json',import.meta.url),finalRaw);
 await writeFile(new URL('./results/receipt.json',import.meta.url),JSON.stringify(receipt,null,2));console.log(JSON.stringify({checks:Object.keys(assertions).length,wall_ms:receipt.metrics.wall_ms,status:receipt.status}));
}finally{await mf.dispose();}
