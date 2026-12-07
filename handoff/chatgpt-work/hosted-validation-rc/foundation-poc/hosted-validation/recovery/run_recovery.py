"""Prepare bounded encrypted export; delete local primary; restore with kernel denial.
No external backup write or credentials. All random encryption keys remain in memory.
"""
import argparse,base64,collections,gzip,hashlib,importlib.util,json,os,pathlib,shutil,socket,sqlite3,subprocess,sys,tempfile,time
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.exceptions import InvalidTag
ROOT=pathlib.Path(__file__).resolve().parents[2];HERE=pathlib.Path(__file__).resolve().parent;UP=ROOT/'upstream'
def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def digest(b):return hashlib.sha256(b).hexdigest()
def model_outputs(method,facts):
 import types
 m=types.ModuleType('original_method');sys.modules[m.__name__]=m;exec(compile(method,'<retained-methodology>','exec'),m.__dict__);rows=json.loads(facts)['rankings'];out=[]
 for a,b in zip(rows[:16],rows[1:17]):
  for neutral in [False,True]:
   margin=m.model_home_margin(a['rating'],b['rating'],neutral=neutral);out.append({'home':a['team'],'away':b['team'],'neutral':neutral,'margin':margin,'probability':m.win_probability_from_rating_gap(margin)})
 return out

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--server-mode',choices=['sequential','concurrent'],default='concurrent');ap.add_argument('--timeout',type=float,default=10);args=ap.parse_args()
 began=time.perf_counter();runout=HERE/'runs'/args.server_mode;runout.mkdir(parents=True,exist_ok=True);work=runout/'runtime'
 if work.exists():shutil.rmtree(work)
 primary=work/'primary';backup=work/'backup-candidate-local';output=work/'restored';
 for p in [primary,backup,output]:p.mkdir(parents=True)
 paths={'facts.json':'data/season-2026-report.json','statistics.json.gz':'research/v8/team-games/2025.json.gz','team-identities.json':'research/v6/identities.json','forecasts.json':'data/pregame-2026-history.json','research.json':'research/v10/studies/R9.json','methodology.py':'src/cfb_analytics/model.py','contracts.json':'operations/data-contracts.json'}
 original={}
 for name,path in paths.items():b=(UP/path).read_bytes();(primary/name).write_bytes(b);original[name]=digest(b)
 facts=(primary/'facts.json').read_bytes();baseline_model=model_outputs((primary/'methodology.py').read_bytes(),facts)
 stats=json.loads(gzip.decompress((primary/'statistics.json.gz').read_bytes()))['rows'];agg=collections.defaultdict(lambda:[0,0,0])
 for r in stats:a=agg[(r['season'],r['team'])];a[0]+=1;a[1]+=r['pf'];a[2]+=r['pa']
 expected_stats=[[s,t,*v] for (s,t),v in sorted(agg.items())]
 (primary/'player-identities.json').write_bytes(canonical({'scope':'explicit synthetic identity record; not verified real player matching','people':[{'id':'fixture-athlete-1','provider_ids':{'fixture':'p1'},'episodes':[{'season':2026,'school':'Texas Tech'},{'season':2027,'school':'Synthetic Transfer Destination'}]}]}))
 c=sqlite3.connect(primary/'hotfacts.sqlite');c.execute('create table games(game_id text primary key,home text,away text,home_score integer,away_score integer,state text,sequence integer)');rows=json.loads(facts)['schedule'];c.executemany('insert into games values(?,?,?,?,?,?,?)',[(str(r['game_id']),r['home'],r['away'],r['home_score'],r['away_score'],'verified' if r['completed'] else 'scheduled',1) for r in rows]);c.commit();c.close()
 journal=[{'game_id':'synthetic-journal-game','home':'Texas Tech','away':'Synthetic Replay Opponent','home_score':24,'away_score':17,'state':'verified','sequence':2,'event_time':'2026-12-07T12:00:30Z'}];(primary/'facts-journal.json').write_bytes(canonical(journal))
 (primary/'publication-state.json').write_bytes(canonical({'sequence':1,'facts_file':'facts.json','facts_sha256':digest(facts),'issued_at':'2026-12-07T12:00:00Z'}))
 names=sorted(p.name for p in primary.iterdir());objects={name:base64.b64encode((primary/name).read_bytes()).decode() for name in names};manifest={name:{'sha256':digest((primary/name).read_bytes()),'bytes':(primary/name).stat().st_size} for name in names};pack=canonical({'manifest':manifest,'objects':objects});compressed=gzip.compress(pack,mtime=0)
 key1,key2=os.urandom(32),os.urandom(32)
 def encrypt(key,key_id):
  header={'schema':'encrypted-recovery/1','key_id':key_id,'manifest_sha256':digest(canonical(manifest))};nonce=os.urandom(12);return {'header':header,'nonce':base64.b64encode(nonce).decode(),'ciphertext':base64.b64encode(AESGCM(key).encrypt(nonce,compressed,canonical(header))).decode()}
 e1=encrypt(key1,'local-ephemeral-k1');e2=encrypt(key2,'local-ephemeral-k2');
 def decrypt(e,key):return AESGCM(key).decrypt(base64.b64decode(e['nonce']),base64.b64decode(e['ciphertext']),canonical(e['header']))
 assert decrypt(e1,key1)==decrypt(e2,key2)==compressed
 failures={}
 for label,e,key in [('wrong_old_key_after_rotation',e2,key1),('tampered_ciphertext',dict(e2,ciphertext=base64.b64encode(base64.b64decode(e2['ciphertext'])[:-1]+bytes([base64.b64decode(e2['ciphertext'])[-1]^1])).decode()),key2)]:
  try:decrypt(e,key);raise AssertionError('unauthenticated backup admitted')
  except InvalidTag:failures[label]='InvalidTag'
 (backup/'backup.enc.json').write_bytes(canonical(e2));(backup/'manifest.json').write_bytes(canonical(manifest));assert sum(p.stat().st_size for p in backup.iterdir())<100_000_000
 # Incomplete export never replaces the committed encrypted envelope.
 committed=digest((backup/'backup.enc.json').read_bytes());(backup/'backup.enc.json.tmp').write_bytes(b'{"incomplete":');assert digest((backup/'backup.enc.json').read_bytes())==committed;(backup/'backup.enc.json.tmp').unlink()
 (primary/'uncheckpointed-research.json').write_bytes(canonical({'synthetic':True,'event_time':'2026-12-07T12:00:45Z','finding':'deliberately not backed up'}))
 shutil.rmtree(primary);assert not primary.exists()
 # Preopen only allowed backup/output FDs; child will close all others then deny any future open syscall.
 bfd=os.open(backup/'backup.enc.json',os.O_RDONLY);writes={};reads={}
 for name in names+['current-facts.json','public-manifest.json']:
  writes[name]=os.open(output/name,os.O_CREAT|os.O_TRUNC|os.O_WRONLY,0o600);reads[name]=os.open(output/name,os.O_RDONLY)
 listener=socket.socket(socket.AF_INET,socket.SOCK_STREAM);listener.bind(('127.0.0.1',0));listener.listen(8);clients={}
 for route in ['/manifest.json','/current-facts.json','/forecasts.json','/research.json','/identities.json']:
  client=socket.socket(socket.AF_INET,socket.SOCK_STREAM);client.connect(listener.getsockname());clients[route]=client
 cfg={'server_mode':args.server_mode,'key':base64.b64encode(key2).decode(),'backup_fd':bfd,'listener_fd':listener.fileno(),'write_fds':writes,'read_fds':reads,'server_address':listener.getsockname(),'reader_fds':{route:s.fileno() for route,s in clients.items()},'denied_paths':[str(primary/'facts.json'),str(UP/'data/season-2026-report.json')],'expected_model_outputs':baseline_model,'expected_stat_aggregates':expected_stats}
 fds=sorted(set([bfd,listener.fileno(),*writes.values(),*reads.values(),*[s.fileno() for s in clients.values()]]));t=time.perf_counter()
 try:r=subprocess.run([sys.executable,str(HERE/'restore_worker.py')],input=canonical(cfg)+b'\n',pass_fds=fds,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=args.timeout)
 except subprocess.TimeoutExpired as e:
  (runout/'restore-stdout.json').write_bytes(e.stdout or b'');(runout/'restore-stderr.txt').write_bytes(e.stderr or b'');(runout/'Failure-Receipt.json').write_bytes(canonical({'outcome':'Failed — independent readback timeout','server_mode':args.server_mode,'timeout_seconds':args.timeout,'elapsed_seconds':time.perf_counter()-t,'stderr_sha256':digest(e.stderr or b''),'implementation_hashes':{p.name:digest(p.read_bytes()) for p in [HERE/'run_recovery.py',HERE/'restore_worker.py']}}));raise
 elapsed=time.perf_counter()-t
 for fd in [bfd,*writes.values(),*reads.values()]:os.close(fd)
 listener.close()
 for client in clients.values():client.close()
 (runout/'restore-stdout.json').write_bytes(r.stdout);(runout/'restore-stderr.txt').write_bytes(r.stderr)
 if r.returncode:raise RuntimeError('restore subprocess failed: '+r.stderr.decode())
 result=json.loads(r.stdout);assert result['passed'];assert result['forecast_sha256']==original['forecasts.json']
 receipt={'experiment':'P7 hosted-validation recovery mechanics','status':'Passed — local end-to-end mechanics; external backup dimensions remain blocked','upstream_revision':'439da36db801434d832fc915dbe69f8a7468cbe2','implementation_hashes':{p.name:digest(p.read_bytes()) for p in [HERE/'run_recovery.py',HERE/'restore_worker.py']},'source_hashes':{path:digest((UP/path).read_bytes()) for path in paths.values()},'source_scope':'retained authorized snapshot plus explicitly synthetic identity/journal/player fixture','original_checksums':manifest,'measurements':result,'actual_subprocess_wall_seconds':elapsed,'total_preparation_and_restore_wall_seconds':time.perf_counter()-began,'encrypted_export_bytes':(backup/'backup.enc.json').stat().st_size,'unencrypted_manifest_bytes':(backup/'manifest.json').stat().st_size,'plaintext_original_bytes':sum(x['bytes'] for x in manifest.values()),'crypto':{'algorithm':'AES-256-GCM','library':'cryptography 50.0.0','keys':'two random local ephemeral 256-bit keys; held only in memory/stdin pipe; no persisted key or external credentials','rotation_same_plaintext_sha256':digest(compressed),'rotation_and_corruption_rejections':failures,'key_custody_real_backup':'not established; owner approval required'},'rpo':{'kind':'controlled timestamps, not observed recurring cadence','failure_time':'2026-12-07T12:01:00Z','facts_journal_time':'2026-12-07T12:00:30Z','institution_snapshot_time':'2026-12-07T12:00:00Z','facts_seconds':30,'institution_seconds':60,'journaled_facts_lost':0,'uncheckpointed_synthetic_research_findings_lost':1},'remaining_blockers':['No external destination has been written or restored.','Same host/filesystem copy is not provider/account disaster resilience.','No persistent owner key custody or independent backup writer ACL configured.'],'costs':{'additional_service_fees_usd':0,'external_data_calls':0,'external_writes':0,'new_accounts':0,'recurring_jobs':0},'commands':['python hosted-validation/recovery/run_recovery.py --server-mode '+args.server_mode],'initial_unsupported_isolation':['bwrap network namespace EPERM','Landlock create_ruleset ENOSYS','AF_UNIX socket creation denied by existing host policy; used only preconnected loopback TCP descriptors'],'receipt_scope':'Local mechanics and kernel path/IP denial only; not a security certification, hosted backup SLA, source completeness or production migration approval.'}
 # Verify no ephemeral encryption key bytes/base64 appear in evidence records.
 raw=canonical(receipt);assert base64.b64encode(key1) not in raw and base64.b64encode(key2) not in raw
 (runout/'Recovery-Receipt.json').write_bytes(raw+b'\n');print(json.dumps({'status':receipt['status'],'export_bytes':receipt['encrypted_export_bytes'],'rto_seconds':elapsed,'kernel_checks':result['kernel_denials'],'model_cases':result['model_cases'],'reader_pid':result['independent_reader']['pid'],'writer_pid':result['restore_pid']}))
if __name__=='__main__':main()
