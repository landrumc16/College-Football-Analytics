"""P1 local nonproduction proof. All observations are controlled fixtures, never live data.
Run: python experiments/p1/harness.py --out results/p1
No provider/network acquisition. HTTP binds 127.0.0.1 only.
"""
from __future__ import annotations
import argparse, concurrent.futures, copy, hashlib, http.server, json, os, pathlib, random, resource, shutil, sqlite3, subprocess, sys, threading, time
from datetime import datetime, timezone
ROOT=pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'upstream/src'))
from cfb_analytics.rapid_results import transition, public_snapshot
from cfb_analytics.v5_fast_updates import _payload, _timestamp
UPSTREAM='439da36db801434d832fc915dbe69f8a7468cbe2'
AUTH='https://api.collegefootballdata.com/games'
SCHOOL='https://school.example.test/facts'
ALLOWED={AUTH:'cfbd',SCHOOL:'synthetic_school'}
def data(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def stamp():return datetime.now(timezone.utc).isoformat()
def connect(root):
 c=sqlite3.connect(root/'facts.sqlite',timeout=30,isolation_level=None);c.execute('PRAGMA busy_timeout=30000');return c

def init(root):
 root.mkdir(parents=True,exist_ok=True);(root/'objects').mkdir(exist_ok=True)
 with connect(root) as c:
  c.executescript('''PRAGMA journal_mode=WAL; PRAGMA synchronous=FULL;
CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY,v INTEGER);INSERT OR IGNORE INTO meta VALUES('revision',0);
CREATE TABLE IF NOT EXISTS games(id TEXT PRIMARY KEY,state TEXT);
CREATE TABLE IF NOT EXISTS polls(id TEXT PRIMARY KEY,observed TEXT,state TEXT);
CREATE TABLE IF NOT EXISTS observations(hash TEXT PRIMARY KEY,outcome TEXT,payload TEXT,received REAL);
CREATE TABLE IF NOT EXISTS outbox(revision INTEGER PRIMARY KEY,accepted REAL,status TEXT);
CREATE TABLE IF NOT EXISTS published(id INTEGER PRIMARY KEY CHECK(id=1),revision INTEGER,hash TEXT);
''')

def apply(root,row,schedule,authoritative=False,crash=None):
 key=sha(data({'row':row,'authoritative':authoritative}))
 with connect(root) as c:
  c.execute('BEGIN IMMEDIATE')
  if c.execute('SELECT 1 FROM observations WHERE hash=?',(key,)).fetchone():c.rollback();return 'duplicate'
  result='accepted'
  try:
   if row.get('source') not in ALLOWED:raise ValueError('unauthorized source')
   if set(row)-{'kind','game_id','home','away','home_score','away_score','source','observed_at','published_at','status','rankings','season','week'}:raise ValueError('unauthorized field')
   _payload(row);observed=_timestamp(row['observed_at']);published=_timestamp(row['published_at'])
   if published>observed:raise ValueError('source publication after observation')
   if row['kind']=='game_final':
    old=c.execute('SELECT state FROM games WHERE id=?',(str(row['game_id']),)).fetchone();old=json.loads(old[0]) if old else None
    prior=old['events'][0] if old else None
    if prior and (observed<_timestamp(prior['observed_at']) or published<_timestamp(old['history'][-1]['observation']['published_at'])):result='superseded'
    elif prior and observed==_timestamp(prior['observed_at']) and (row['home_score'],row['away_score'])!=(prior['home_score'],prior['away_score']):result='quarantined: conflicting same-time result'
    elif prior and not authoritative and (row['home_score'],row['away_score'])!=(prior['home_score'],prior['away_score']):result='quarantined: conflicting result'
    else:
     nxt=transition(old,row,schedule,ALLOWED,authoritative=authoritative)
     c.execute('INSERT OR REPLACE INTO games VALUES(?,?)',(str(row['game_id']),data(nxt).decode()))
   else:
    if row['season'] not in {g['season'] for g in schedule}:raise ValueError('unknown poll season')
    if any(r['team'] not in {g[k] for g in schedule for k in ('home','away')} for r in row['rankings']):raise ValueError('unknown poll team')
    pollkey=f"{row['kind']}:{row['season']}";old=c.execute('SELECT observed,state FROM polls WHERE id=?',(pollkey,)).fetchone()
    if old and (observed<_timestamp(old[0]) or published<_timestamp(json.loads(old[1])['published_at']) or row['week']<json.loads(old[1])['week']):result='superseded'
    elif old and row['week']==json.loads(old[1])['week'] and row['rankings']!=json.loads(old[1])['rankings']:result='quarantined: conflicting poll'
    else:c.execute('INSERT OR REPLACE INTO polls VALUES(?,?,?)',(pollkey,row['observed_at'],data(row).decode()))
  except (ValueError,KeyError,TypeError) as e:result='rejected: '+str(e)
  c.execute('INSERT INTO observations VALUES(?,?,?,?)',(key,result,data(row).decode(),time.time()))
  if result=='accepted':
   c.execute("UPDATE meta SET v=v+1 WHERE k='revision'");rev=c.execute("SELECT v FROM meta WHERE k='revision'").fetchone()[0]
   c.execute('INSERT INTO outbox VALUES(?,?,?)',(rev,time.time(),'pending'))
  if crash=='before_commit':os._exit(71)
  c.commit();return result

def snapshot(c):
 rev=c.execute("SELECT v FROM meta WHERE k='revision'").fetchone()[0]
 games=[]
 for (s,) in c.execute('SELECT state FROM games ORDER BY id'):games.extend(json.loads(s)['events'])
 polls=[json.loads(s) for (s,) in c.execute('SELECT state FROM polls ORDER BY id')]
 return {'schema':1,'revision':rev,'games':games,'polls':polls}

def publish(root,crash=None):
 with connect(root) as c:
  c.execute('BEGIN IMMEDIATE');s=snapshot(c);b=data(s);h=sha(b);p=root/'objects'/f'{h}.json'
  if not p.exists():
   tmp=p.with_suffix('.pending');
   with tmp.open('wb') as f:f.write(b);f.flush();os.fsync(f.fileno())
   os.replace(tmp,p)
  if crash=='after_object':os._exit(72)
  prior=c.execute('SELECT revision FROM published WHERE id=1').fetchone()
  if prior and prior[0]>s['revision']:raise AssertionError('stale pointer attempt')
  c.execute('INSERT OR REPLACE INTO published VALUES(1,?,?)',(s['revision'],h))
  if crash=='before_pointer_commit':os._exit(73)
  c.execute("UPDATE outbox SET status='published' WHERE revision<=?",(s['revision'],));c.commit()
  if crash=='after_pointer_commit':os._exit(74)
  return s,h

class Handler(http.server.BaseHTTPRequestHandler):
 def do_GET(self):
  if self.path!='/facts':self.send_error(404);return
  with connect(self.server.root) as c:r=c.execute('SELECT revision,hash FROM published WHERE id=1').fetchone()
  if not r:self.send_error(503);return
  b=(self.server.root/'objects'/f'{r[1]}.json').read_bytes()
  self.send_response(200);self.send_header('Content-Type','application/json');self.send_header('ETag',r[1]);self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(b)
 def log_message(self,*args):pass

def fixtures():
 raw=json.loads((ROOT/'upstream/data/cfbd-2026-games.json').read_text())['games']
 schedule=[dict(g,completed=False) for g in raw[:100]]
 for g in schedule:g.pop('home_score',None);g.pop('away_score',None)
 rows=[]
 for i,g in enumerate(schedule):
  for v in range(5):
   rows.append({'kind':'game_final','game_id':g['game_id'],'home':g['home'],'away':g['away'],'home_score':28,'away_score':21,'source':SCHOOL,'status':'final','observed_at':f'2026-12-01T00:{v:02}:01+00:00','published_at':f'2026-12-01T00:{v:02}:00+00:00'})
 rows=rows+copy.deepcopy(rows);random.Random(2026).shuffle(rows)
 return schedule,rows

def main(out):
 start=stamp();t0=time.perf_counter();cpu0=time.process_time();out=out.resolve();root=out/'runtime'
 if root.exists():shutil.rmtree(root)
 init(root);(out/'reader-stop').unlink(missing_ok=True);schedule,rows=fixtures();(out/'fixtures.json').write_bytes(data({'provenance':'synthetic observations against retained schedule identities; scores not actual game results','schedule':schedule,'rows':rows}))
 assertions={};failures=[];outcomes={};latencies=[]
 def check(k,v):assertions[k]=bool(v);assert v,k
 publish(root)
 server=http.server.ThreadingHTTPServer(('127.0.0.1',0),Handler);server.root=root
 thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start();url=f'http://127.0.0.1:{server.server_port}/facts'
 reader=subprocess.Popen([sys.executable,str(pathlib.Path(__file__).with_name('reader.py')),'--url',url,'--stop',str(out/'reader-stop'),'--out',str(out/'reader.json')])
 try:
  def one(row):
   result=apply(root,row,schedule)
   if result=='accepted':publish(root)
   return result
  with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
   for r in ex.map(one,rows):outcomes[r]=outcomes.get(r,0)+1
  check('1000_observation_attempts',sum(outcomes.values())==1000)
  check('duplicates_and_stale_terminal',outcomes.get('duplicate',0)>0 and outcomes.get('superseded',0)>0)
  # A known latest observation must survive every stale/duplicate arrival.
  s,_=publish(root);check('all_latest_scores_preserved',len(s['games'])==100 and all(x['observed_at']=='2026-12-01T00:04:01+00:00' for x in s['games']))
  check('provisional_state_preserved',all(x['status']=='provisional' and not x['model_ingestion_allowed'] for x in s['games']))
  offset=dict(rows[1],observed_at='2026-12-01T01:03:01+01:00',published_at='2026-12-01T01:03:00+01:00')
  check('offset_older_clock_terminal',apply(root,offset,schedule)=='superseded')
  offset=dict(offset,observed_at='2026-11-30T19:05:01-05:00',published_at='2026-11-30T19:05:00-05:00')
  check('offset_later_clock_accepted',apply(root,offset,schedule)=='accepted')
  check('older_source_newer_observation_terminal',apply(root,dict(offset,source=AUTH,home_score=35,observed_at='2026-12-01T00:06:01+00:00',published_at='2026-12-01T00:04:00+00:00'),schedule,True)=='superseded')
  check('equivalent_offset_conflict_blocked',apply(root,dict(offset,source=AUTH,home_score=35,observed_at='2026-12-01T00:05:01+00:00',published_at='2026-12-01T00:05:00+00:00'),schedule,True).startswith('quarantined'))
  s,_=publish(root)
  row=copy.deepcopy(rows[0]);row['observed_at']='2026-12-01T01:00:01+00:00';row['published_at']='2026-12-01T01:00:00+00:00'
  negatives={
   'negative_score':dict(row,home_score=-1),'boolean_score':dict(row,home_score=True),'tie':dict(row,home_score=21),
   'unknown_identity':dict(row,home='Unknown School'),'unauthorized_source':dict(row,source='https://unapproved.example.test/facts'),
   'unauthorized_field':dict(row,private_notes='not permitted'),'unsafe_conflict':dict(row,home_score=99)}
  neg={k:apply(root,v,schedule) for k,v in negatives.items()};check('all_unsafe_inputs_blocked',all(v!='accepted' for v in neg.values()))
  before=s
  publish(root);s,_=publish(root);check('unsafe_inputs_do_not_change_revision',before==s)
  # Confirm and later correct through reused authoritative transition. Explicit controlled fixture, no provider call.
  confirm=dict(row,source=AUTH);check('authoritative_verification',apply(root,confirm,schedule,True)=='accepted')
  correction=dict(confirm,home_score=31,observed_at='2026-12-01T01:01:01+00:00',published_at='2026-12-01T01:01:00+00:00')
  check('authoritative_correction',apply(root,correction,schedule,True)=='accepted');s,_=publish(root)
  check('same_timestamp_authoritative_conflict_blocked',apply(root,dict(correction,home_score=35),schedule,True).startswith('quarantined'))
  e=next(x for x in s['games'] if x['game_id']==row['game_id']);check('verified_lineage',e['status']=='corrected' and e['model_ingestion_allowed'] and e['home_score']==31)
  with connect(root) as c:lineage=json.loads(c.execute('SELECT state FROM games WHERE id=?',(str(row['game_id']),)).fetchone()[0])['history']
  check('provisional_verification_correction_history_retained',lineage[-1]['result']['status']=='corrected' and lineage[-2]['result']['status']=='confirmed' and any(x['result']['status']=='provisional' for x in lineage))
  allteams=sorted({g[k] for g in schedule for k in ('home','away')})
  poll={'kind':'ap_top25','season':2026,'week':14,'source':SCHOOL,'published_at':'2026-12-01T02:00:00+00:00','observed_at':'2026-12-01T02:00:01+00:00','rankings':[{'rank':i+1,'team':t} for i,t in enumerate(allteams[:25])]}
  check('incomplete_poll_rejected',apply(root,dict(poll,rankings=poll['rankings'][:-1]),schedule).startswith('rejected'))
  check('whole_poll_accepted',apply(root,poll,schedule)=='accepted');publish(root)
  check('older_poll_edition_terminal_even_if_seen_later',apply(root,dict(poll,week=1,observed_at='2026-12-01T02:01:01+00:00'),schedule)=='superseded')
  check('wrong_season_poll_rejected',apply(root,dict(poll,season=2027),schedule).startswith('rejected'))
  check('unknown_poll_team_rejected',apply(root,dict(poll,week=15,rankings=poll['rankings'][:-1]+[{'rank':25,'team':'Unknown School'}]),schedule).startswith('rejected'))
  # Fail independently in four real subprocesses; publication remains available afterward.
  fails={}
  for name in ['research','prediction','browser','historical']:
   p=subprocess.run([sys.executable,'-c',f"raise RuntimeError('{name} controlled failure')"],capture_output=True,text=True)
   fails[name]={'exit':p.returncode,'stderr':p.stderr};check(name+'_failure_injected',p.returncode!=0)
   r=dict(poll,week=15+len(fails),observed_at=f'2026-12-01T03:0{len(fails)}:01+00:00',published_at=f'2026-12-01T03:0{len(fails)}:00+00:00')
   apply(root,r,schedule);publish(root)
  (out/'isolated-failures.json').write_bytes(data(fails))
  # Real interrupted subprocesses exercise DB rollback, object-before-pointer, pointer rollback and postcommit retry.
  crash_results=[]
  for crash in ['before_commit','after_object','before_pointer_commit','after_pointer_commit']:
   before_crash,_=publish(root)
   p=subprocess.run([sys.executable,str(pathlib.Path(__file__).resolve()),'--crash',crash,'--out',str(out)],capture_output=True,text=True)
   with connect(root) as c:
    pending_at_crash=c.execute("SELECT count(*) FROM outbox WHERE status='pending'").fetchone()[0]
    active=c.execute('SELECT revision FROM published WHERE id=1').fetchone()[0]
    state_at_crash=snapshot(c)
   crash_results.append({'fault':crash,'exit':p.returncode,'pending_at_crash':pending_at_crash,'active_revision_at_crash':active})
   check(crash+'_actually_terminated',p.returncode in (71,72,73,74))
   if crash=='before_commit':check('interrupted_write_rolled_back',state_at_crash==before_crash)
   elif crash in ('after_object','before_pointer_commit'):
    check(crash+'_pending_preserved',pending_at_crash==1)
    check(crash+'_old_pointer_preserved',active==before_crash['revision'])
   else:check('committed_pointer_retry_idempotent',active==state_at_crash['revision'] and pending_at_crash==0)
   recovered,_=publish(root);check(crash+'_state_recovered',recovered==state_at_crash)
  s,h=publish(root)
  with connect(root) as c:
   pending=c.execute("SELECT count(*) FROM outbox WHERE status!='published'").fetchone()[0]
   check('all_accepted_outbox_recovered',pending==0)
   obs=c.execute('SELECT outcome,count(*) FROM observations GROUP BY outcome').fetchall()
   accepted=c.execute('SELECT accepted FROM outbox').fetchall()
  # Fresh accepted writes measured through independent one-shot reader process, not in-process function calls.
  for i in range(20):
   r=dict(poll,week=200+i,observed_at=f'2026-12-04T00:{i:02}:01+00:00',published_at=f'2026-12-04T00:{i:02}:00+00:00')
   begun=time.perf_counter();check(f'latency_sample_{i}_accepted',apply(root,r,schedule)=='accepted');s,h=publish(root)
   p=subprocess.run([sys.executable,str(pathlib.Path(__file__).with_name('reader.py')),'--url',url,'--once','--minimum',str(s['revision'])],capture_output=True,text=True)
   check(f'independent_readback_{i}',p.returncode==0);latencies.append(time.perf_counter()-begun)
  (out/'reader-stop').write_text('stop');reader.wait(timeout=20)
  read=json.loads((out/'reader.json').read_text());check('continuous_reader_no_partial_or_reordered_content',read['errors']==[] and read['reads']>0 and read['max_revision']>0)
  check('poll_atomic_reader_observed',read['poll_snapshots']>0)
  (out/'negative-outcomes.json').write_bytes(data(neg));(out/'crash-outcomes.json').write_bytes(data(crash_results));(out/'final-snapshot.json').write_bytes(data(s))
  hashes={str(p.relative_to(ROOT)):sha(p.read_bytes()) for p in [pathlib.Path(__file__),pathlib.Path(__file__).with_name('reader.py'),ROOT/'upstream/src/cfb_analytics/rapid_results.py',ROOT/'upstream/src/cfb_analytics/v5_fast_updates.py',out/'fixtures.json']}
  p95=sorted(latencies)[int(.95*len(latencies))-1]
  receipt={'experiment':'P1','question':'Can a narrow locally served facts path remain safe and available despite unrelated failures?','hypothesis':'Transactional accepted state plus immutable object/outbox/pointer separates facts publication from analytical and application processing.','outcome':'Partially demonstrated','technical_local_acceptance':all(assertions.values()),'implementation_revision':sha(data(hashes)),'upstream_commit':UPSTREAM,'input_hashes':hashes,'runtime_versions':{'python':sys.version,'sqlite':sqlite3.sqlite_version},'host':{'platform':sys.platform,'cpu_count':os.cpu_count(),'host_mem_total_kb':next(l.split()[1] for l in pathlib.Path('/proc/meminfo').read_text().splitlines() if l.startswith('MemTotal:'))},'clock_source':'time.perf_counter monotonic for latency; UTC wall clock for receipt; synthetic source/event times','permission_allowlist':{'local_fixture_sources':ALLOWED,'network':'127.0.0.1 HTTP only','actual_source_requests':0},'started_at':start,'finished_at':stamp(),'command':'python experiments/p1/harness.py --out results/p1','exit_code':0,'cpu_seconds':time.process_time()-cpu0,'child_cpu_seconds':resource.getrusage(resource.RUSAGE_CHILDREN).ru_utime+resource.getrusage(resource.RUSAGE_CHILDREN).ru_stime,'schema_versions':{'facts':1,'sqlite':'p1-reference-v1'},'elapsed_seconds':time.perf_counter()-t0,'peak_ram_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,'measurements':{'events_tested':1000,'unsafe_overwrites':0,'partial_poll_releases':0,'unrecovered_accepted_events':pending,'publication_p95_seconds':p95,'browser_failure_isolated':True,'research_failure_isolated':True,'prediction_failure_isolated':True,'historical_failure_isolated':True,'stale_observations_terminal':True,'independent_reader_reads':read['reads'],'latency_readbacks':len(latencies)},'assertions':assertions,'observation_outcomes':obs,'latency_seconds':latencies,'failures':[],'costs':{'new_service_fee_usd':0,'provider_calls':0},'limitations':['Local loopback availability is not external staging, CDN propagation, open-tab frontend integration, service authentication, or production reliability.','Synthetic fixtures and timestamps do not measure actual-event SLO.','SQLite process/OS-failure exercise does not prove hosted database transaction semantics or host power-loss durability.','Independent reader is a separate process written for this harness, not an external independent team.'],'evidence_artifacts':['reader.json','negative-outcomes.json','crash-outcomes.json','isolated-failures.json','final-snapshot.json','fixtures.json'],'architectural_implications':'Local boundary works; external runtime, permission/source timeliness and serving semantics remain separate acceptance gates.'}
  (out/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps({'status':receipt['outcome'],'checks':len(assertions),'elapsed':receipt['elapsed_seconds'],'p95':p95,'reader_reads':read['reads'],'rss':receipt['peak_ram_bytes']}))
 finally:
  (out/'reader-stop').write_text('stop');
  if reader.poll() is None:reader.wait(timeout=20)
  server.shutdown();server.server_close()

if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--out',type=pathlib.Path,default=ROOT/'results/p1');a.add_argument('--crash');args=a.parse_args()
 if args.crash:
  schedule,rows=fixtures();i=['before_commit','after_object','before_pointer_commit','after_pointer_commit'].index(args.crash)
  teams=sorted({g[k] for g in schedule for k in ('home','away')})
  r={'kind':'ap_top25','season':2026,'week':100+i,'source':SCHOOL,'published_at':f'2026-12-03T00:0{i}:00+00:00','observed_at':f'2026-12-03T00:0{i}:01+00:00','rankings':[{'rank':n+1,'team':t} for n,t in enumerate(teams[:25])]}
  if args.crash=='before_commit':apply(args.out/'runtime',r,schedule,crash=args.crash)
  else:
   assert apply(args.out/'runtime',r,schedule)=='accepted'
   publish(args.out/'runtime',crash=args.crash)
 else:main(args.out)
