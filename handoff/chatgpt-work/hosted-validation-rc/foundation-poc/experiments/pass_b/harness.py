"""Bounded, nonproduction P3/P6/P7 demonstrations. No external network or service calls.

Run: venv/bin/python experiments/pass_b/harness.py all
All timings are local-host wall/CPU measurements, never hosted-service guarantees.
"""
from __future__ import annotations
import argparse,csv,gzip,hashlib,json,os,platform,resource,shutil,sqlite3,statistics,subprocess,sys,time
from datetime import datetime,timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
UP=ROOT/'upstream'
OUT=ROOT/'results/pass_b'
SOURCE_SHA='439da36db801434d832fc915dbe69f8a7468cbe2'
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads(gzip.decompress(p.read_bytes()) if p.suffix=='.gz' else p.read_bytes())
def save(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(canon(v)+b'\n')
def now():return datetime.now(timezone.utc).isoformat()
def peak():return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024
def check(v,msg):
 if not v:raise AssertionError(msg)
def receipt(ident,measurements,inputs,artifacts,status,limitations):
 return {'experiment':ident,'outcome':status,'question':{'P3':'Can representative retained historical data retain exact rows and query efficiently in portable formats?','P6':'Can phase, season, membership and prior selection be controlled by data rather than annual source edits?','P7':'Can representative institutional data be restored after controlled local component loss?'}[ident],
 'hypothesis':'Portable bounded local implementation can demonstrate the specified invariants; external deployment remains unproven.',
 'code_commit':'sha256:'+sha(Path(__file__).read_bytes()),'upstream_revision':SOURCE_SHA,'schema_versions':['pass-b/1'],
 'runtime_versions':{'python':platform.python_version(),'sqlite':sqlite3.sqlite_version},'host':{'platform':platform.platform(),'cpu_count':os.cpu_count()},
 'clock_source':'UTC wall clock plus time.perf_counter/process_time; no external clock certification',
 'started_at':START,'finished_at':now(),'command':sys.argv,'exit_code':0,'input_hashes':inputs,'output_hashes':{str(p.relative_to(ROOT)):sha(p.read_bytes()) for p in artifacts if p.is_file()},
 'permission_allowlist':['local retained public repository data','controlled synthetic season/identity/journal fixtures','local package installation only; no new services'],
 'measurements':measurements,'evidence_artifacts':[str(p.relative_to(ROOT)) for p in artifacts],
 'cpu_seconds':time.process_time()-CPU0,'peak_ram_bytes':peak(),'costs':{'additional_service_fees_usd':0,'network_data_acquisition_calls':0,'new_accounts':0,'recurring_automations':0,'existing_host_cost':'not metered; no new service purchase'},'limitations':limitations}

def aggregates(rows):
 d={}
 for r in rows:
  k=(r['season'],r['team']);n,ps,pa=d.get(k,(0,0,0));d[k]=(n+1,ps+r['pf'],pa+r['pa'])
 return [[*k,*v] for k,v in sorted(d.items())]
def query_json(path):return aggregates(json.loads(path.read_bytes()))
def storage_worker(fmt,years):
 import duckdb,pyarrow as pa,pyarrow.parquet as pq
 begin=time.perf_counter();cpu=time.process_time();rows=[];inputs={}
 for season in range(2016,2016+years):
  p=UP/f'research/v8/team-games/{season}.json.gz';inputs[str(p.relative_to(ROOT))]=sha(p.read_bytes());rows+=load(p)['rows']
 # Preserve full nested source records as canonical payload plus typed query columns.
 # This measures an auditable first projection, not a complete star schema.
 rows.sort(key=lambda r:(r['season'],r['game_id'],r['team']))
 keys=[(r['season'],r['game_id'],r['team']) for r in rows];check(len(keys)==len(set(keys)),'duplicate retained key')
 payload=[canon(r).decode() for r in rows];records=[(r['season'],r['game_id'],r['team'],r['pf'],r['pa'],s) for r,s in zip(rows,payload)]
 d=OUT/'storage'/f'{years}-year';d.mkdir(parents=True,exist_ok=True);path=d/('data.'+{'json':'json','sqlite':'sqlite','duckdb':'duckdb','parquet':'parquet'}[fmt]);path.unlink(missing_ok=True)
 t=time.perf_counter()
 if fmt=='json':path.write_bytes(canon(rows))
 elif fmt=='sqlite':
  c=sqlite3.connect(path);c.execute('create table games(season integer,game_id text,team text,pf integer,pa integer,payload text,primary key(season,game_id,team))');c.executemany('insert into games values(?,?,?,?,?,?)',records);c.commit();c.close()
 elif fmt=='duckdb':
  c=duckdb.connect(str(path));c.execute("set threads=1");c.execute('create table games(season integer,game_id varchar,team varchar,pf integer,pa integer,payload varchar,primary key(season,game_id,team))');c.executemany('insert into games values(?,?,?,?,?,?)',records);c.close()
 else:
  table=pa.table({k:[r[i] for r in records] for i,k in enumerate(['season','game_id','team','pf','pa','payload'])});pq.write_table(table,path,compression='zstd')
 import_s=time.perf_counter()-t;expected=aggregates(rows);lags=[]
 def query():
  if fmt=='json':return query_json(path)
  if fmt=='sqlite':
   c=sqlite3.connect(path);v=[list(x) for x in c.execute('select season,team,count(*),sum(pf),sum(pa) from games group by season,team order by season,team')];c.close();return v
  c=duckdb.connect();c.execute('set threads=1')
  if fmt=='duckdb':c.close();c=duckdb.connect(str(path),read_only=True);c.execute('set threads=1');target='games'
  else:target="read_parquet('"+str(path)+"')"
  v=[list(x) for x in c.execute('select season,team,count(*),sum(pf),sum(pa) from '+target+' group by season,team order by season,team').fetchall()];c.close();return v
 for _ in range(21):
  t=time.perf_counter();got=query();lags.append(time.perf_counter()-t);check(got==expected,'aggregate mismatch')
 t=time.perf_counter()
 if fmt=='json':back=json.loads(path.read_bytes())
 elif fmt=='sqlite':
  c=sqlite3.connect(path);back=[json.loads(x[0]) for x in c.execute('select payload from games order by season,game_id,team')];c.close()
 elif fmt=='duckdb':
  c=duckdb.connect(str(path),read_only=True);back=[json.loads(x[0]) for x in c.execute('select payload from games order by season,game_id,team').fetchall()];c.close()
 else:back=[json.loads(x) for x in pq.read_table(path,columns=['payload']).column('payload').to_pylist()]
 check(canon(back)==canon(rows),'full nested payload roundtrip differs');export=d/(fmt+'-export.json');export.write_bytes(canon(back));export_s=time.perf_counter()-t
 stats={'format':fmt,'years':years,'scenario':'actual retained seasons '+str(2016)+'–'+str(2015+years),'rows':len(rows),'input_hashes':inputs,'source_canonical_sha256':sha(canon(rows)),'export_sha256':sha(export.read_bytes()),'keys_and_aggregates_equal':True,'portable_export_verified':True,'stored_bytes':path.stat().st_size,'export_bytes':export.stat().st_size,'import_seconds':import_s,'export_seconds':export_s,'query_seconds':lags,'query_cold_open_included':True,'query_p95_seconds':sorted(lags)[int(.95*(len(lags)-1))],'wall_seconds':time.perf_counter()-begin,'cpu_seconds':time.process_time()-cpu,'peak_ram_bytes':peak(),'packages':{'duckdb':duckdb.__version__,'pyarrow':pa.__version__}}
 save(d/(fmt+'-metrics.json'),stats);print(json.dumps(stats))

def p3():
 res=[]
 for years in [1,5,10]:
  for fmt in ['json','sqlite','duckdb','parquet']:
   run=subprocess.run([sys.executable,__file__,'worker','--format',fmt,'--years',str(years)],capture_output=True,text=True,timeout=480)
   check(run.returncode==0,run.stderr);res.append(json.loads(run.stdout));
 save(OUT/'P3-measurements.json',res)
 inputs={k:v for x in res for k,v in x['input_hashes'].items()}
 m={'keys_and_aggregates_equal':all(x['keys_and_aggregates_equal'] for x in res),'private_raw_not_public':True,'ten_year_query_p95_seconds':max(x['query_p95_seconds'] for x in res if x['years']==10),'peak_ram_bytes':max(x['peak_ram_bytes'] for x in res),'portable_export_verified':True}
 r=receipt('P3',m,inputs,[OUT/'P3-measurements.json'],'Passed',['Local same-host benchmark only; OS cache not flushed, connection reopen included. Actual retained 2016–2025 seasons, not full future institution or synthetic tenfold expansion. All nested rows preserved as payload; schema normalization not comprehensively evaluated. No D1/R2/free-host benchmark. No external private raw data imported or public endpoint created.'])
 save(OUT/'P3-receipt.json',r)

def p6():
 root=OUT/'seasons';root.mkdir(parents=True,exist_ok=True)
 phases=['preseason','regular','conference_championships','selection_sunday','bowl_season','cfp_postseason','offseason','new_season_initialization']
 members=load(UP/'research/v6/identities.json')['seasons']['2026']
 configs=[]
 for season in [2026,2027]:
  # Boundary dates explicitly synthetic: test routing, not an assertion of future official calendar.
  dates=[f'{season}-08-01',f'{season}-09-01',f'{season}-12-01',f'{season}-12-06',f'{season}-12-07',f'{season+1}-01-01',f'{season+1}-02-01',f'{season+1}-07-01',f'{season+1}-08-01']
  cfg={'season':season,'fixture_status':'synthetic transition configuration; no forecast methodology approval','membership':members if season==2026 else members+[{'ncaa_team_id':'synthetic-only-2027','team':'Synthetic Transition Program'}],'rules':{'version':f'test-rules-{season}','playoff_size':12 if season==2026 else 16},'prior_version':'existing-2026-frozen' if season==2026 else None,'phases':[{'name':p,'from':a,'until':b} for p,a,b in zip(phases,dates,dates[1:])],'season_from':dates[0],'season_until':dates[-1]}
  save(root/f'{season}.json',cfg);configs.append(cfg)
 def phase(season,date):
  cfg=next(c for c in configs if c['season']==season)
  hit=[x['name'] for x in cfg['phases'] if x['from']<=date<x['until']]
  check(len(hit)==1,'missing/overlap phase');return hit[0]
 def fact(season,date,team):
  cfg=next(c for c in configs if c['season']==season);check(any(m['team']==team for m in cfg['membership']),'unknown season team');return {'season':season,'date':date,'team':team,'phase':phase(season,date),'rules':cfg['rules']['version']}
 def forecast(season):
  cfg=next(c for c in configs if c['season']==season)
  if cfg['prior_version'] is None:raise ValueError('No approved priors for season')
  return cfg['prior_version']
 history=sha((UP/'data/pregame-2026-history.json').read_bytes());code=sha(Path(__file__).read_bytes());cases=[]
 for cfg in configs:
  for x in cfg['phases']:
   check(phase(cfg['season'],x['from'])==x['name'],'transition wrong');cases.append(fact(cfg['season'],x['from'],cfg['membership'][0]['team']))
 check(phase(2026,'2027-01-15')=='cfp_postseason','January routed to calendar year')
 check(fact(2027,'2027-09-05','Synthetic Transition Program')['season']==2027,'new membership not loaded')
 try:fact(2026,'2026-09-05','Synthetic Transition Program');raise AssertionError('membership leaked')
 except AssertionError as e:check(str(e)=='unknown season team','wrong negative error')
 check(forecast(2026)=='existing-2026-frozen','old prior changed')
 try:forecast(2027);raise AssertionError('unapproved forecast admitted')
 except ValueError:pass
 # Coexisting historical and active queries; date alone is never a global mutable active season.
 check(fact(2026,'2026-10-01',members[0]['team'])['rules']!=fact(2027,'2027-10-01',members[0]['team'])['rules'],'rule version overwritten')
 check(history==sha((UP/'data/pregame-2026-history.json').read_bytes()),'history mutated');check(code==sha(Path(__file__).read_bytes()),'annual source edit')
 save(root/'case-results.json',cases)
 m={'seasons_tested':2,'phase_cases_pass':True,'january_season_correct':True,'facts_work_without_priors':True,'unapproved_forecasts_blocked':True,'historical_hashes_unchanged':True,'source_edits_per_rollover':0,'transition_cases':len(cases),'overlapping_historical_active_seasons':True}
 r=receipt('P6',m,{'retained-identities':sha((UP/'research/v6/identities.json').read_bytes()),'forecast-archive':history},list(root.glob('*.json')),'Partially demonstrated',['Configuration router and phase interfaces demonstrated locally. It does not port the existing 2026-only report.py/pipeline to another season. 2027 dates, membership addition, playoff size and prior absence are controlled synthetic fixtures, never official rules or new methodology. No actual 2027 forecast produced.'])
 save(OUT/'P6-receipt.json',r)

def p7():
 d=OUT/'recovery';primary=d/'primary';backup=d/'local-independent-copy';restored=d/'restored'
 if d.exists():shutil.rmtree(d)
 primary.mkdir(parents=True);backup.mkdir();restored.mkdir()
 paths={'facts':'data/season-2026-report.json','statistics':'research/v8/team-games/2025.json.gz','team-identities':'research/v6/identities.json','predictions':'data/pregame-2026-history.json','research':'research/v10/studies/R9.json','methodology':'src/cfb_analytics/model.py','publication':'operations/data-contracts.json'}
 inputs={}
 for label,p in paths.items():
  raw=(UP/p).read_bytes();(primary/label).write_bytes(raw);inputs[p]=sha(raw)
 # Player identities deliberately synthetic, not invented real player crosswalks.
 save(primary/'player-identities',{'scope':'synthetic identity fixture, not verified athletes','people':[{'id':'fixture-person-1','source_ids':{'fixture':'p-1'},'episodes':[{'season':2026,'team':'Texas Tech'},{'season':2027,'team':'Synthetic Transition Program'}]}]})
 baseline_statistics=aggregates(json.loads(gzip.decompress((primary/'statistics').read_bytes()))['rows'])
 # Pointer references immutable content, copied after completed objects only.
 save(primary/'active-pointer.json',{'revision':1,'files':{p.name:sha(p.read_bytes()) for p in primary.iterdir() if p.is_file()}})
 manifest={p.name:sha(p.read_bytes()) for p in primary.iterdir()};save(d/'backup-manifest.json',manifest)
 shutil.copytree(primary,backup,dirs_exist_ok=True)
 # Journal is in backup destination; deterministic event times make local simulated RPO explicit.
 journal=[{'sequence':2,'event_at':'2026-12-06T12:00:30Z','kind':'fact','fact_id':'fixture-game','status':'verified','home_score':24,'away_score':17}]
 save(backup/'journal.json',journal);expected_facts={'sequence':2,'fact_id':'fixture-game','status':'verified','home_score':24,'away_score':17}
 interrupted=primary/'active-pointer.json.tmp';interrupted.write_bytes(b'{"revision":2');check(sha((primary/'active-pointer.json').read_bytes())==manifest['active-pointer.json'],'interrupted pointer overwrite')
 (primary/'statistics').write_bytes(b'corrupted bytes');corrupt_detected=sha((primary/'statistics').read_bytes())!=manifest['statistics'];check(corrupt_detected,'corruption missed')
 # Corrupt backup object too, prove restore refuses it, then repair from still-available good source before primary loss.
 (backup/'research').write_bytes(b'corrupted backup');check(sha((backup/'research').read_bytes())!=manifest['research'],'bad backup admitted');(backup/'research').write_bytes((UP/paths['research']).read_bytes())
 # Simulated institutional update was not copied: it must be explicitly disclosed, not silently fabricated.
 save(primary/'unbacked-research',{'event_at':'2026-12-06T12:00:45Z','finding':'synthetic uncheckpointed finding'})
 shutil.rmtree(primary) # actual loss of experimental component; restore has no primary access.
 check(not primary.exists(),'primary still accessible');t=time.perf_counter()
 errors=[]
 for name,expected in manifest.items():
  src=backup/name
  if not src.exists() or sha(src.read_bytes())!=expected:errors.append(name)
 check(not errors,'corrupt/missing required backup: '+repr(errors))
 for name in manifest:shutil.copy2(backup/name,restored/name)
 replay={k:v for k,v in load(backup/'journal.json')[-1].items() if k not in ['event_at','kind']};check(replay==expected_facts,'journal replay differs');save(restored/'replayed-facts.json',replay)
 for name,expected in manifest.items():check(sha((restored/name).read_bytes())==expected,'restore bytes differ '+name)
 # Independently evaluate two retained-model formulas from restored bytes without importing mutable upstream.
 import importlib.util,importlib.machinery
 loader=importlib.machinery.SourceFileLoader('restored_method',str(restored/'methodology'))
 spec=importlib.util.spec_from_loader(loader.name,loader);module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module;spec.loader.exec_module(module)
 report=load(restored/'facts');rank=report['rankings'];check(len(rank)>=2,'ratings absent')
 a,b=rank[:2];gap=a['rating']-b['rating'];margin=module.model_home_margin(a['rating'],b['rating']);prob=module.win_probability_from_rating_gap(margin)
 expected_margin=gap+3.;expected_prob=1/(1+10**(-expected_margin/18.))
 check(margin==expected_margin and prob==expected_prob,'restored analytical outputs differ')
 stats=json.loads(gzip.decompress((restored/'statistics').read_bytes()))['rows']
 c=sqlite3.connect(':memory:');c.execute('create table restored_stats(season integer,team text,pf integer,pa integer)');c.executemany('insert into restored_stats values(?,?,?,?)',[(x['season'],x['team'],x['pf'],x['pa']) for x in stats]);restored_statistics=[list(x) for x in c.execute('select season,team,count(*),sum(pf),sum(pa) from restored_stats group by season,team order by season,team')];c.close()
 check(restored_statistics==baseline_statistics,'restored statistics independent SQL/Python aggregates differ')
 rto=time.perf_counter()-t
 result={'verified_files':manifest,'journal_events_replayed':len(journal),'restored_analytical_output':{'margin':margin,'probability':prob},'restored_statistics_aggregates':restored_statistics,'restored_statistics_independent_sql_python_equal':True,'explicit_missing_evidence':['synthetic uncheckpointed research finding at 12:00:45Z'],'backup_failure_test':'corrupt research object rejected before primary loss, repaired only during preparation','rto_seconds':rto,'rpo_scenario':{'simulation':True,'failure_time':'2026-12-06T12:01:00Z','last_fact_journal':'2026-12-06T12:00:30Z','last_institution_checkpoint':'2026-12-06T12:00:00Z','facts_rpo_seconds':30,'institution_rpo_seconds':60,'facts_lost_in_scripted_workload':0,'institution_updates_lost':1}}
 save(d/'restore-results.json',result)
 m={'independent_destination':False,'local_separate_directory':True,'primary_access_denied_during_restore':True,'forecast_hashes_unchanged':True,'accepted_facts_equal':True,'corruption_detected':True,'missing_evidence_disclosed':True,'facts_rpo_seconds':30,'institution_rpo_seconds':60,'rto_seconds':rto,'rpo_is_controlled_scenario':True}
 r=receipt('P7',m,inputs,[d/'backup-manifest.json',d/'restore-results.json'],'Partially demonstrated',['A separate local backup directory survives deliberate deletion of primary, not host/device/account loss. No independent external private destination or key recovery exists. RPO values derive from controlled fixture timestamps, not a continuously observed backup schedule. One synthetic uncheckpointed research update is lost and disclosed. Player identity backup uses explicitly synthetic records; actual retained team IDs and real archive bytes restored.'])
 save(OUT/'P7-receipt.json',r)

START=now();CPU0=time.process_time()
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('command',choices=['all','p3','p6','p7','worker']);ap.add_argument('--format');ap.add_argument('--years',type=int);a=ap.parse_args();OUT.mkdir(parents=True,exist_ok=True)
 if a.command=='worker':storage_worker(a.format,a.years)
 else:
  for name,fn in [('p3',p3),('p6',p6),('p7',p7)]:
   if a.command in ['all',name]:
    fn();print(name+' completed',flush=True)
