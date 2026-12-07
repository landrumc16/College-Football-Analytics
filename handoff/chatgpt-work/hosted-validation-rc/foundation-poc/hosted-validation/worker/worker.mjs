/* Thin nonproduction Worker/D1 runtime. No production bindings, source fetches or model code. */
const MAX_BODY=16384,MAX_OBSERVATIONS=8,MAX_SNAPSHOT=65536,MAX_INGESTS_DAY=128,MAX_TICKS_DAY=1500,MAX_AGE=90000;
const MAX_REVISION_BYTES=8*1024*1024,MAX_OBSERVATION_BYTES=8*1024*1024,PHYSICAL_STOP_BYTES=40*1024*1024;
const encoder=new TextEncoder();
export function canonical(v){
 if(v===null||typeof v!=='object')return JSON.stringify(v);
 if(Array.isArray(v))return '['+v.map(canonical).join(',')+']';
 return '{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}';
}
export async function sha(text){return [...new Uint8Array(await crypto.subtle.digest('SHA-256',encoder.encode(text)))].map(x=>x.toString(16).padStart(2,'0')).join('');}
function exact(v,keys){if(!v||Array.isArray(v)||Object.keys(v).sort().join('|')!==[...keys].sort().join('|'))throw new Error('contract fields mismatch');}
function time(v){
 const m=typeof v==='string'&&v.match(/^(\d{4})-(\d\d)-(\d\d)T(\d\d):(\d\d):(\d\d)(?:\.(\d{1,9}))?(Z|[+-]\d\d:\d\d)$/);
 if(!m)throw new Error('invalid timezone timestamp');
 const [y,month,day,hour,minute,second]=m.slice(1,7).map(Number),local=new Date(Date.UTC(y,month-1,day,hour,minute,second));
 if(local.getUTCFullYear()!==y||local.getUTCMonth()!==month-1||local.getUTCDate()!==day||local.getUTCHours()!==hour||local.getUTCMinutes()!==minute||local.getUTCSeconds()!==second||m[8]!=='Z'&&(Number(m[8].slice(1,3))>23||Number(m[8].slice(4,6))>59)||!Number.isFinite(Date.parse(v)))throw new Error('invalid timezone timestamp');
 return Date.parse(v);
}
function enabled(env,now=Date.now()){
 const start=time(env.START_AT),stop=time(env.STOP_AT);
 if(stop<=start||stop-start>14*86400000)throw new Error('invalid maximum 14-day pilot window');
 if(now<start||now>=stop)throw new Error('pilot inactive or expired');
 if(env.ROLE!=='publisher'&&env.ROLE!=='scheduler')throw new Error('invalid role');
 if(env.REAL_SOURCES_ENABLED!=='false')throw new Error('real sources must stay disabled in this proof');
}
function allowedOrigin(request,env){const origin=request.headers.get('Origin');return origin&&origin===env.READER_ORIGIN?origin:null;}
function response(request,env,value,status=200,extra={}){
 const headers={'Content-Type':'application/json; charset=utf-8','Cache-Control':'no-store','X-Content-Type-Options':'nosniff',...extra};
 const origin=allowedOrigin(request,env);if(origin){headers['Access-Control-Allow-Origin']=origin;headers.Vary='Origin';}
 return new Response(status===204?null:typeof value==='string'?value:canonical(value),{status,headers});
}
async function signature(secret,message){
 if(typeof secret!=='string'||secret.length<32)throw new Error('ingestion signing key unavailable');
 const key=await crypto.subtle.importKey('raw',encoder.encode(secret),{name:'HMAC',hash:'SHA-256'},false,['sign']);
 return [...new Uint8Array(await crypto.subtle.sign('HMAC',key,encoder.encode(message)))].map(x=>x.toString(16).padStart(2,'0')).join('');
}
export async function signedHeaders(secret,method,path,body,at=new Date().toISOString(),nonce=crypto.randomUUID()){
 return {'Content-Type':'application/json','X-Proof-Time':at,'X-Proof-Nonce':nonce,'X-Proof-Signature':await signature(secret,[method,path,at,nonce,await sha(body)].join('\n'))};
}
async function authorize(request,env,body,now){
 const at=request.headers.get('X-Proof-Time'),nonce=request.headers.get('X-Proof-Nonce'),sig=request.headers.get('X-Proof-Signature');
 if(Math.abs(time(at)-now)>MAX_AGE||typeof nonce!=='string'||!/^[A-Za-z0-9:_-]{16,96}$/.test(nonce)||typeof sig!=='string'||!/^[a-f0-9]{64}$/.test(sig))throw new Error('invalid or expired signature envelope');
 const u=new URL(request.url);
 if(typeof env.INGEST_SECRET!=='string'||env.INGEST_SECRET.length<32)throw new Error('ingestion signing key unavailable');
 // WebCrypto verification avoids application-level MAC comparisons; never log secrets.
 const key=await crypto.subtle.importKey('raw',encoder.encode(env.INGEST_SECRET),{name:'HMAC',hash:'SHA-256'},false,['verify']);
 const mac=Uint8Array.from(sig.match(/../g),x=>parseInt(x,16));
 const message=[request.method,u.pathname,at,nonce,await sha(body)].join('\n');
 if(!await crypto.subtle.verify('HMAC',key,mac,encoder.encode(message)))throw new Error('invalid signature');return {at,nonce};
}
function stmt(db,sql,...args){return db.prepare(sql).bind(...args);}
function manifest(head){
 const facts=JSON.parse(head.payload);
 return {schema:'hosted-facts-manifest/1',season:head.season,facts_revision:head.revision,facts_sha256:head.sha,artifact:{path:`/v1/facts?season=${head.season}&revision=${head.revision}`,sha256:head.sha},official_field:facts.official_field,synthetic:true,phase:facts.phase,methodology_version:facts.methodology_version,source_snapshot:'439da36db801434d832fc915dbe69f8a7468cbe2'};
}
function applyObservation(state,row,known,sources,now){
 const common=['id','kind','season','source_id','observed_at','source_published_at','source_available_at','actual_event_at','actual_event_evidence','provenance'];
 const fields=row.kind==='game_final'?[...common,'game_id','home','away','home_score','away_score']:[...common,'edition','teams'];exact(row,fields);
 if(typeof row.id!=='string'||!/^[A-Za-z0-9:_-]{1,96}$/.test(row.id)||row.provenance!=='synthetic'||row.season!==state.season)throw new Error('invalid observation identity or provenance');
 const source=sources.get(row.source_id);if(!source||!source.enabled||!source.fixture_only)throw new Error('source disabled or not fixture-authorized');
 const observed=time(row.observed_at),published=time(row.source_published_at);
 if(published>observed||observed>now||time(row.source_available_at)>observed||time(row.source_available_at)<published)throw new Error('invalid source timing');
 if(row.actual_event_at!==null){if(time(row.actual_event_at)>published||typeof row.actual_event_evidence!=='string'||!row.actual_event_evidence.startsWith('fixture:'))throw new Error('actual event needs explicit fixture evidence');}
 else if(row.actual_event_evidence!==null)throw new Error('unknown event time cannot have invented evidence');
 const payload=row.kind==='game_final'?state.games[row.game_id]:state.rankings[row.kind];
 if(payload){
  if(observed<time(payload.observed_at)||published<time(payload.source_published_at))return 'superseded';
  if(row.kind==='game_final'&&observed===time(payload.observed_at)&&(row.home_score!==payload.home_score||row.away_score!==payload.away_score))return 'quarantined';
 }
 const timing={actual_event_at:row.actual_event_at,actual_event_evidence:row.actual_event_evidence,source_available_at:row.source_available_at,source_published_at:row.source_published_at,observed_at:row.observed_at,received_at:new Date(now).toISOString(),validated_at:new Date().toISOString(),public_verified_at:null};
 if(row.kind==='game_final'){
  const game=known.games.get(row.game_id);
  if(!game||game.season!==row.season||game.home!==row.home||game.away!==row.away||!known.teams.has(row.home)||!known.teams.has(row.away)||observed<time(game.kickoff_at))throw new Error('unverified game/team identity or pre-kickoff final');
  if(!Number.isSafeInteger(row.home_score)||!Number.isSafeInteger(row.away_score)||row.home_score<0||row.away_score<0||row.home_score===row.away_score)throw new Error('invalid final scores');
  if(payload&&source.authority!=='verified'&&(row.home_score!==payload.home_score||row.away_score!==payload.away_score))return 'quarantined';
  const changed=payload&&(row.home_score!==payload.home_score||row.away_score!==payload.away_score);
  if(payload?.verification_state==='verified'&&source.authority!=='verified')return 'superseded';
  state.games[row.game_id]={game_id:row.game_id,home:row.home,away:row.away,home_score:row.home_score,away_score:row.away_score,source_id:row.source_id,verification_state:source.authority==='verified'?'verified':'provisional',correction_of:changed?payload.observation_id:null,observation_id:row.id,...timing};
 }else{
  if(!['ap_top25','coaches_top25','cfp_top25','official_field'].includes(row.kind))throw new Error('unsupported fact kind');
  const size=row.kind==='official_field'?12:25;
  if(!Array.isArray(row.teams)||row.teams.length!==size||new Set(row.teams).size!==size||row.teams.some(x=>!known.teams.has(x))||!Number.isInteger(row.edition)||row.edition<0)throw new Error('incomplete ranking/unknown identity');
  if(row.kind==='official_field'&&source.authority!=='official_selection')throw new Error('official selection authority required');
  if(payload&&row.edition<payload.edition)return 'superseded';
  if(payload&&row.edition===payload.edition&&canonical(payload.teams)!==canonical(row.teams))return 'quarantined';
  state.rankings[row.kind]={teams:row.teams,edition:row.edition,source_id:row.source_id,observation_id:row.id,verification_state:source.authority==='official_selection'?'verified':'provisional',...timing};
  if(row.kind==='official_field')state.official_field=row.teams;
 }
 return 'accepted';
}
async function ingest(request,env,body,auth,now){
 const input=JSON.parse(body);exact(input,['batch_id','season','expected_revision','observations']);
 if(typeof input.batch_id!=='string'||!/^[A-Za-z0-9:_-]{1,96}$/.test(input.batch_id)||!Number.isInteger(input.expected_revision)||input.expected_revision<0||!Number.isInteger(input.season)||!Array.isArray(input.observations)||!input.observations.length||input.observations.length>MAX_OBSERVATIONS)throw new Error('invalid batch contract');
 const inputSha=await sha(body),db=env.STATE,day=new Date(now).toISOString().slice(0,10),token=crypto.randomUUID();
 if(new Set(input.observations.map(x=>x?.id)).size!==input.observations.length)throw new Error('duplicate observation id within batch');
 // Every valid mutation attempt, including idempotent redelivery, shares the durable cap.
 const storage=await db.prepare("SELECT physical_stop FROM storage_budget WHERE id='pilot'").first();if(!storage||storage.physical_stop)return response(request,env,{outcome:'physical_storage_stop'},429);
 enabled(env);await db.batch([stmt(db,'INSERT OR IGNORE INTO usage(day) VALUES(?)',day),stmt(db,'INSERT INTO tickets SELECT ?,? WHERE (SELECT ingests FROM usage WHERE day=?)<?',token,'ingest',day,MAX_INGESTS_DAY),stmt(db,'INSERT INTO nonces SELECT ?,? WHERE EXISTS(SELECT 1 FROM tickets WHERE id=?)',auth.nonce,auth.at,token),stmt(db,'UPDATE usage SET ingests=ingests+1 WHERE day=? AND EXISTS(SELECT 1 FROM tickets WHERE id=?)',day,token)]);
 if(!await stmt(db,'SELECT 1 AS granted FROM tickets WHERE id=?',token).first())return response(request,env,{outcome:'daily_ingestion_cap'},429);
 // Signature freshness is checked before any database mutation; nonce uniqueness is transactional below.
 const duplicate=await stmt(db,'SELECT input_sha,status,details FROM batches WHERE id=?',input.batch_id).first();
 if(duplicate){
  if(duplicate.input_sha!==inputSha)throw new Error('idempotency key collision');
  return response(request,env,{batch_id:input.batch_id,outcome:duplicate.status,redelivery:true,details:JSON.parse(duplicate.details)});
 }
 const head=await stmt(db,'SELECT * FROM heads WHERE season=?',input.season).first();if(!head)throw new Error('unregistered season');
 if(input.expected_revision!==head.revision)return response(request,env,{outcome:'revision_conflict',current_revision:head.revision},409);
 const teams=await stmt(db,'SELECT id FROM teams WHERE season=?',input.season).all(),games=await stmt(db,'SELECT * FROM games WHERE season=?',input.season).all(),src=await db.prepare('SELECT * FROM sources').all();
 const known={teams:new Set(teams.results.map(x=>x.id)),games:new Map(games.results.map(x=>[x.id,x]))},sources=new Map(src.results.map(x=>[x.id,x]));
 const state=JSON.parse(head.payload),decisions=[];
 for(const row of input.observations){
  const prior=await stmt(db,'SELECT outcome,payload FROM observations WHERE id=?',row.id).first();
  if(prior){if(prior.payload!==canonical(row))throw new Error('observation id collision');decisions.push({id:row.id,outcome:'duplicate',row});continue;}
  let outcome;try{outcome=applyObservation(state,row,known,sources,now);}catch(error){outcome='rejected:'+error.message;}
  decisions.push({id:row.id,outcome,row});
 }
 const accepted=decisions.some(d=>d.outcome==='accepted'),next=head.revision+(accepted?1:0),payload=canonical(state),hash=await sha(payload);
 if(encoder.encode(payload).length>MAX_SNAPSHOT)throw new Error('bounded snapshot size exceeded');
 const outcome=accepted?'accepted':decisions.every(d=>['superseded','duplicate'].includes(d.outcome))?'superseded':'rejected';
 const details=canonical(decisions.map(({id,outcome})=>({id,outcome}))),preparedAt=new Date().toISOString();
 const q=[stmt(db,'INSERT OR IGNORE INTO batches SELECT ?,?,?,?,?,? WHERE EXISTS(SELECT 1 FROM tickets WHERE id=?)',input.batch_id,inputSha,'revision_conflict',token,new Date(now).toISOString(),details,token)];
 const gate='EXISTS(SELECT 1 FROM batches WHERE id=? AND token=?)';
 const revisionBytes=accepted?encoder.encode(payload).byteLength:0,observationBytes=decisions.filter(d=>d.outcome!=='duplicate').reduce((n,d)=>n+encoder.encode(canonical(d.row)).byteLength,0);
 q.push(stmt(db,`INSERT INTO storage_tickets SELECT ?,?,? WHERE ${gate} AND EXISTS(SELECT 1 FROM heads WHERE season=? AND revision=?) AND EXISTS(SELECT 1 FROM storage_budget WHERE id='pilot' AND physical_stop=0 AND revisions_bytes+?<=? AND observation_bytes+?<=?)`,token,revisionBytes,observationBytes,input.batch_id,token,input.season,head.revision,revisionBytes,MAX_REVISION_BYTES,observationBytes,MAX_OBSERVATION_BYTES));
 q.push(stmt(db,`UPDATE storage_budget SET revisions_bytes=revisions_bytes+?,observation_bytes=observation_bytes+? WHERE id='pilot' AND EXISTS(SELECT 1 FROM storage_tickets WHERE id=?)`,revisionBytes,observationBytes,token));
 q.push(stmt(db,`UPDATE batches SET status='storage_cap' WHERE id=? AND token=? AND NOT EXISTS(SELECT 1 FROM storage_tickets WHERE id=?) AND EXISTS(SELECT 1 FROM heads WHERE season=? AND revision=?)`,input.batch_id,token,token,input.season,head.revision));
 if(accepted){
  q.push(stmt(db,`UPDATE heads SET revision=?,payload=?,sha=? WHERE season=? AND revision=? AND ${gate} AND EXISTS(SELECT 1 FROM storage_tickets WHERE id=?)`,next,payload,hash,input.season,head.revision,input.batch_id,token,token));
  q.push(stmt(db,`INSERT OR IGNORE INTO revisions SELECT ?,?,?,?,? WHERE ${gate} AND EXISTS(SELECT 1 FROM storage_tickets WHERE id=?) AND EXISTS(SELECT 1 FROM heads WHERE season=? AND revision=? AND sha=?)`,input.season,next,payload,hash,preparedAt,input.batch_id,token,token,input.season,next,hash));
 }
 q.push(stmt(db,`UPDATE batches SET status=? WHERE id=? AND token=? AND EXISTS(SELECT 1 FROM storage_tickets WHERE id=?) AND EXISTS(SELECT 1 FROM heads WHERE season=? AND revision=? AND sha=?)`,outcome,input.batch_id,token,token,input.season,next,hash));
 for(const d of decisions)q.push(stmt(db,`INSERT OR IGNORE INTO observations SELECT ?,?,?,? WHERE ${gate} AND EXISTS(SELECT 1 FROM batches WHERE id=? AND status IN('accepted','superseded','rejected'))`,d.id,input.batch_id,d.outcome,canonical(d.row),input.batch_id,token,input.batch_id));
 enabled(env);const commitStarted=new Date().toISOString();const committed=await db.batch(q);const sizes=committed.map(r=>r.meta?.size_after).filter(Number.isFinite);
 if(sizes.length&&Math.max(...sizes)>=PHYSICAL_STOP_BYTES&&Date.now()<time(env.STOP_AT))await db.prepare("UPDATE storage_budget SET physical_stop=1 WHERE id='pilot'").run();
 const commitReturned=new Date().toISOString();
 const result=await stmt(db,'SELECT input_sha,token,status,details FROM batches WHERE id=?',input.batch_id).first();
 if(!result)return response(request,env,{outcome:'daily_ingestion_cap'},429);
 if(result.input_sha!==inputSha)return response(request,env,{outcome:'idempotency_key_collision'},409);
 if(result.status==='storage_cap')return response(request,env,{outcome:'storage_cap'},429);
 if(result.status==='revision_conflict')return response(request,env,{outcome:'revision_conflict',redelivery:false},409);
 return response(request,env,{batch_id:input.batch_id,outcome:result.status,facts_revision:next,redelivery:result.token!==token,details:JSON.parse(result.details),publication_commit_started_at:commitStarted,publication_commit_returned_at:commitReturned,public_verified_at:null});
}
export async function tick(controller,env){
 const now=Date.now();enabled(env,now);if(env.ROLE!=='scheduler')throw new Error('only scheduler role may tick');
 const scheduled=Number(controller.scheduledTime);if(!Number.isFinite(scheduled)||scheduled<time(env.START_AT)||scheduled>=time(env.STOP_AT)||scheduled>now+1000)throw new Error('invalid scheduler timestamp');
 const budget=await env.STATE.prepare("SELECT physical_stop FROM storage_budget WHERE id='pilot'").first();if(!budget||budget.physical_stop)return {outcome:'storage_stop',source_acquisition:'disabled'};
 const slot=new Date(Math.floor(scheduled/60000)*60000).toISOString(),day=new Date(now).toISOString().slice(0,10),token='tick:'+slot;
 // Cron does not acquire sources or call the publisher. It records/reconciles bounded scheduler jobs only.
 const due=new Date(day+'T11:23:00Z').getTime(),job='baseline:'+day;
 const q=[stmt(env.STATE,'INSERT OR IGNORE INTO usage(day) VALUES(?)',day),stmt(env.STATE,'INSERT OR IGNORE INTO tickets SELECT ?,? WHERE (SELECT ticks FROM usage WHERE day=?)<?',token,'tick',day,MAX_TICKS_DAY),stmt(env.STATE,'INSERT OR IGNORE INTO ticks SELECT ?,?,?,?,? WHERE EXISTS(SELECT 1 FROM tickets WHERE id=?)',slot,new Date(scheduled).toISOString(),new Date(now).toISOString(),now-scheduled,'disabled:no-source-acquisition',token),stmt(env.STATE,'UPDATE usage SET ticks=ticks+1 WHERE day=? AND changes()=1',day)];
 if(now>=due)q.push(stmt(env.STATE,'INSERT OR IGNORE INTO jobs SELECT ?,?,?,? WHERE EXISTS(SELECT 1 FROM tickets WHERE id=?)',job,'queued',0,canonical({kind:'baseline',due_at:new Date(due).toISOString(),catchup_without_game_window:true,source_acquisition:'disabled'}),token));
 enabled(env);const writes=await env.STATE.batch(q),sizes=writes.map(r=>r.meta?.size_after).filter(Number.isFinite);
 if(sizes.length&&Math.max(...sizes)>=PHYSICAL_STOP_BYTES&&Date.now()<time(env.STOP_AT))await env.STATE.prepare("UPDATE storage_budget SET physical_stop=1 WHERE id='pilot'").run();
 return {slot,source_acquisition:'disabled',stop_at:env.STOP_AT};
}
export default {
 async fetch(request,env){
  const u=new URL(request.url),now=Date.now();
  try{
   enabled(env,now);
   if(request.method==='OPTIONS'){
    if(!allowedOrigin(request,env))return response(request,env,{error:'origin not allowed'},403);
    return response(request,env,'',204,{'Access-Control-Allow-Methods':'GET, OPTIONS','Access-Control-Allow-Headers':'Content-Type'});
   }
   if(request.method==='GET'&&['/v1/manifest','/v1/facts','/v1/status'].includes(u.pathname)){
    const season=Number(u.searchParams.get('season')||env.SEASON);if(!Number.isInteger(season))throw new Error('integer season required');
    if(u.pathname==='/v1/status'){
     const tickrow=await env.STATE.prepare('SELECT * FROM ticks ORDER BY started_at DESC LIMIT 1').first(),head=await stmt(env.STATE,'SELECT revision FROM heads WHERE season=?',season).first();
     return response(request,env,{schema:'hosted-proof-status/1',role:env.ROLE,season,current_revision:head?.revision??null,last_tick:tickrow??null,source_acquisition:'disabled',stop_at:env.STOP_AT,cpu_free_tier_verified:false});
    }
    const rev=u.searchParams.get('revision');
    const head=rev===null?await stmt(env.STATE,'SELECT * FROM heads WHERE season=?',season).first():await stmt(env.STATE,'SELECT * FROM revisions WHERE season=? AND revision=?',season,Number(rev)).first();
    if(!head)return response(request,env,{error:'unknown revision'},404);
    if(u.pathname==='/v1/manifest')return response(request,env,manifest(head));
    return response(request,env,head.payload,200,{ETag:head.sha});
   }
   if(request.method==='POST'&&u.pathname==='/v1/ingest'&&env.ROLE==='publisher'){
    if(env.ENABLE_FIXTURE_INGESTION!=='true')return response(request,env,{error:'fixture ingestion disabled'},403);
    if(u.search)throw new Error('query not allowed on signed ingestion');
    const declared=request.headers.get('Content-Length');if(declared!==null&&Number(declared)>MAX_BODY)return response(request,env,{error:'body too large'},413);
    const chunks=[],reader=request.body?.getReader();let size=0;
    if(reader)while(true){const {value,done}=await reader.read();if(done)break;size+=value.byteLength;if(size>MAX_BODY){await reader.cancel();return response(request,env,{error:'body too large'},413);}chunks.push(value);}
    const bytes=new Uint8Array(size);let offset=0;for(const chunk of chunks){bytes.set(chunk,offset);offset+=chunk.byteLength;}const body=new TextDecoder('utf-8',{fatal:true}).decode(bytes);
    // Body streaming can cross STOP_AT. A fresh clock must gate authorization and every new mutation batch.
    const freshNow=Date.now();enabled(env,freshNow);
    const auth=await authorize(request,env,body,freshNow);return await ingest(request,env,body,auth,freshNow);
   }
   return response(request,env,{error:'not found'},404);
  }catch(error){const message=String(error.message);return response(request,env,{error:message},/inactive|expired|pilot window/.test(message)?410:/nonce|UNIQUE|idempotency.*collision/.test(message)?409:400);}
 },
 async scheduled(controller,env,ctx){ctx.waitUntil(tick(controller,env));}
};
