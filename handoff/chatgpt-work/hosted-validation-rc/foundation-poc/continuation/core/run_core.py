"""Bounded continuation regression and reusable-bundle demonstration, no external network."""
import concurrent.futures,copy,hashlib,json,os,resource,shutil,sys,threading,time
from datetime import datetime,timezone
from pathlib import Path
from foundation_core import FoundationStore,canonical,digest
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent;OUT=HERE/'results'
AUTH='https://api.collegefootballdata.com/games';SCHOOL='https://school.example.test/facts';SELECT='https://selection.example.test/official'
ALLOW={AUTH:'cfbd',SCHOOL:'synthetic_school',SELECT:'official_selection'}
checks={}
def check(name,value):
 checks[name]=bool(value)
 if not value:raise AssertionError(name)
def rejects(name,fn):
 try:fn()
 except (ValueError,RuntimeError):check(name,True)
 else:check(name,False)
def cfg(season,ids,priors):
 dates=[f'{season}-08-01',f'{season}-09-01',f'{season}-12-04',f'{season}-12-06',f'{season}-12-07',f'{season+1}-01-01',f'{season+1}-02-01',f'{season+1}-07-01',f'{season+1}-08-01']
 phases=['preseason','regular','conference_championships','selection_sunday','bowl_season','cfp_postseason','offseason','new_season_initialization']
 return {'season':season,'membership':ids,'rules_version':f'synthetic-rules-{season}','methodology_version':'retained-methodology-unchanged','prior_version':priors,'playoff_size':12,'baseline_due_utc':'11:23:00','phases':[{'name':n,'from':a+'T00:00:00+00:00','until':b+'T00:00:00+00:00'} for n,a,b in zip(phases,dates,dates[1:])]}
def setup(directory):
 data=json.loads((ROOT/'upstream/research/v6/identities.json').read_text())['seasons']['2026'];ids=['team:ncaa:'+x['ncaa_team_id'] for x in data];names={x['team']:i for x,i in zip(data,ids)}
 store=FoundationStore(directory/'state.sqlite',allowed_sources=ALLOW);store.register_season(cfg(2026,ids,'retained-2026'))
 for row,ident in zip(data,ids):store.register_team(ident,[row['team']],2026)
 games=json.loads((ROOT/'upstream/data/cfbd-2026-games.json').read_text())['games']
 source=next(g for g in games if g['home'] in names and g['away'] in names)
 game={'game_id':'game:2026:'+str(source['game_id']),'season':2026,'home':names[source['home']],'away':names[source['away']],'start_date':source['start_date'],'competition':'regular'};store.register_game(game)
 postseason={'game_id':'game:2026:synthetic-cfp','season':2026,'home':ids[7],'away':ids[8],'start_date':'2027-01-02T20:00:00+00:00','competition':'cfp'};store.register_game(postseason)
 return store,ids,names,game,postseason

def final(game,published='2026-12-01T00:02:00+00:00',observed='2026-12-01T00:02:01+00:00',**extra):
 return {'kind':'game_final','season':game['season'],'game_id':game['game_id'],'home':game['home'],'away':game['away'],'home_score':28,'away_score':21,'status':'final','source':SCHOOL,'published_at':published,'observed_at':observed,'authoritative':False}|extra

def models(store,rev):
 objects=[]
 for model,n in [('official',.7),('standard',.6),('momentum',.8)]:
  job='analytics:'+str(rev)+':'+model;p=store.pin_analytics(job,model,rev)
  r=store.run_job(job,lambda _,p=p,n=n:{'outcome':'succeeded','artifact':store.store_analytics(p,{'example_probability':n})})
  check(job+'_succeeded',r['outcome']=='succeeded');objects.append(r['result']['artifact'])
 return objects

def main():
 started=datetime.now(timezone.utc).isoformat();t=time.perf_counter();cpu=time.process_time();OUT.mkdir(parents=True,exist_ok=True)
 for name in ['runtime','public','public-stale','public-unapproved']:
  shutil.rmtree(OUT/name,ignore_errors=True)
 store,ids,names,game,post=setup(OUT/'runtime');check('canonical_alias_resolves',store.resolve_team(next(iter(names)),2026)==next(iter(names.values())))
 rejects('ambiguous_alias_rejected',lambda:store.register_team(ids[1],[next(iter(names))],2026))
 rejects('unverified_game_identity_rejected',lambda:store.register_game(dict(game,game_id='bad-game',home='unknown')))
 rejects('identity_rewrite_rejected',lambda:store.register_game(dict(game,away=ids[-1])))
 check('january_football_season_preserved',store.phase(2026,'2027-01-02T00:00:00+00:00')=='cfp_postseason')
 check('baseline_not_due_early',store.ensure_baseline('2026-12-07','2026-12-07T11:22:00+00:00',False,2026)['outcome']=='not_due')
 job=store.ensure_baseline('2026-12-07','2026-12-07T12:05:00+00:00',False,2026);calls=[]
 result=store.run_job(job['job_id'],lambda p:calls.append(p) or {'outcome':'succeeded'})
 check('missed_baseline_caught_outside_game_window',result['executed'] and len(calls)==1)
 store.ensure_baseline('2026-12-07','2026-12-07T13:00:00+00:00',False,2026);again=store.run_job(job['job_id'],lambda p:calls.append(p) or {'outcome':'succeeded'})
 check('baseline_no_duplicate_execution',not again['executed'] and len(calls)==1)
 newest=final(game);check('valid_final_accepted',store.ingest_batch('newest',[newest])['outcome']=='succeeded')
 stale=final(game,published='2026-12-01T00:01:00+00:00',observed='2026-12-01T00:01:01+00:00');dispatches=[]
 for _ in range(4):
  store.enqueue_job('rapid:stale-batch',{'kind':'batch','batch_id':'stale-batch','rows':[stale]})
  dispatches.append(store.run_job('rapid:stale-batch',lambda p:{'outcome':store.ingest_batch(p['batch_id'],p['rows'])['outcome']}))
 check('four_stale_dispatches_execute_once',sum(x['executed'] for x in dispatches)==1 and all(x['outcome']=='superseded' for x in dispatches))
 rejects('batch_id_payload_collision',lambda:store.ingest_batch('newest',[dict(newest,home_score=29)]))
 bad=store.ingest_batch('mixed',[dict(newest,home_score=-2),dict(newest,home='unknown'),dict(newest,observed_at='2026-12-01T00:03:00+00:00',published_at='2026-12-01T00:01:00+00:00'),dict(newest,source='https://unapproved.example.test')])
 check('invalid_identity_score_source_and_stale_terminal',all(x!='accepted' for x in bad['observations']))
 offset=store.ingest_batch('offset',[dict(newest,observed_at='2026-11-30T19:03:01-05:00',published_at='2026-11-30T19:03:00-05:00')]);check('normalized_timezone_accepted',offset['outcome']=='succeeded')
 check('string_season_rejected',store.ingest_batch('string-season',[dict(newest,season='2026')])['outcome']=='rejected')
 fm=store.publish_facts(2026,'2026-12-01T00:03:01+00:00');check('fact_manifest_hash_matches',fm['facts_sha256']==fm['artifact']['sha256'])
 # Two simultaneous different whole-release editions serialize in SQLite; highest edition wins regardless of order.
 def poll(edition):return {'kind':'ap_top25','season':2026,'edition':edition,'source':SCHOOL,'published_at':f'2026-12-02T00:0{edition}:00+00:00','observed_at':f'2026-12-02T00:0{edition}:01+00:00','teams':ids[:25]}
 with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:poll_results=list(ex.map(lambda n:store.ingest_batch('poll:'+str(n),[poll(n)]),[1,2]))
 check('concurrent_polls_serialize_no_conflict',all(r['outcome'] in ('succeeded','superseded') for r in poll_results))
 incomplete=store.ingest_batch('incomplete-poll',[dict(poll(3),teams=ids[:24])]);check('partial_poll_rejected',incomplete['outcome']=='rejected')
 selection={'kind':'cfp_selection','season':2026,'edition':1,'source':SELECT,'published_at':'2026-12-06T18:00:00+00:00','observed_at':'2026-12-06T18:00:01+00:00','teams':ids[:12]}
 check('secondary_source_cannot_claim_official_selection',store.ingest_batch('bad-official',[dict(selection,source=SCHOOL)])['outcome']=='rejected')
 check('whole_canonical_field_accepted',store.ingest_batch('official-field',[selection])['outcome']=='succeeded')
 fm=store.publish_facts(2026,'2026-12-06T18:00:01+00:00');rev=fm['facts_revision']
 fact=json.loads((store.object_dir/Path(fm['artifact']['path']).name).read_bytes());check('latest_whole_poll_not_lower_concurrent_edition',next(x for x in fact['releases'] if x['kind']=='ap_top25')['edition']==2)
 rejects('dual_before_official_rejected',lambda:store.pin_analytics('wrong-order','standard',rev))
 official=store.pin_analytics('initial-official','official',rev)
 rejects('unknown_or_mutated_methodology_rejected',lambda:store.store_analytics(dict(official,methodology_version='changed'),{'example_probability':.7}))
 store.store_analytics(official,{'example_probability':.7})
 rejects('partial_generation_not_published',lambda:store.publish_generation(facts_revision=rev))
 rejects('no_pointer_after_partial_generation',lambda:store.readback_manifest())
 objs=models(store,rev)
 rejects('wrong_canonical_field_rejected',lambda:store.store_analytics(dict(objs[1],official_field=ids[1:13]),{'example_probability':.6}))
 generation=store.publish_generation(objs);check('all_models_share_same_canonical_field',all(x['official_field']==generation['official_field']==ids[:12] for x in objs))
 check('models_may_keep_distinct_numbers',len({x['metrics']['example_probability'] for x in objs})==3)
 check('identical_revision_and_hash_all_models',all(x['facts_revision']==rev and x['facts_sha256']==fm['facts_sha256'] for x in objs))
 old=copy.deepcopy(generation)
 correction=final(game,published='2026-12-06T19:00:00+00:00',observed='2026-12-06T19:00:01+00:00',source=AUTH,authoritative=True,home_score=31)
 check('new_fact_correction_accepted',store.ingest_batch('correction',[correction])['outcome']=='succeeded');newfm=store.publish_facts(2026,'2026-12-06T19:00:01+00:00');newrev=newfm['facts_revision']
 check('facts_advance_without_model_processing',newrev>rev and store.status(2026)['update_pending'])
 check('prior_complete_generation_preserved',store.readback_manifest()==old)
 store.export_public(OUT/'public-stale',2026)
 rejects('old_base_cannot_satisfy_new_dual_dependency',lambda:store.pin_analytics('new-dual-too-early','momentum',newrev))
 newobjs=models(store,newrev)
 rejects('interrupted_generation_does_not_activate',lambda:store.publish_generation(newobjs,crash='before_pointer'))
 check('pointer_preserved_after_interruption',store.readback_manifest()==old)
 current=store.publish_generation(newobjs);check('complete_generation_recovered',current['facts_revision']==newrev and not store.status(2026)['update_pending'])
 rejects('older_generation_cannot_replace_latest',lambda:store.publish_generation(facts_revision=rev))
 # Missing statistics/models or failing unrelated work never takes the facts pointer lock.
 entered=threading.Event();release=threading.Event();store.enqueue_job('research:slow',{'kind':'research'})
 def slow(p):entered.set();release.wait(2);raise RuntimeError('controlled research failure')
 with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
  future=ex.submit(store.run_job,'research:slow',slow);entered.wait(1)
  visible=store.facts_manifest(2026);check('research_handler_does_not_hold_facts_lock',visible['facts_revision']==newrev);release.set();check('research_failure_recorded_retryable',future.result()['outcome']=='retryable')
 for _ in range(2):store.run_job('research:slow',lambda _:(_ for _ in ()).throw(RuntimeError('controlled repeat failure')))
 check('retry_budget_becomes_dead_letter',store.run_job('research:slow',lambda _:{'outcome':'succeeded'})['outcome']=='dead_letter')
 # Interrupted handlers leave a durable running lease; expired reclaim is still bounded.
 store.enqueue_job('worker:interrupted',{'kind':'controlled-interrupted-job'});interrupted=[]
 def interrupted_handler(p):interrupted.append(p);raise SystemExit('controlled interruption after claim commit')
 for minute in [0,2,4]:
  try:store.run_job('worker:interrupted',interrupted_handler,now=f'2026-12-01T00:{minute:02}:00+00:00')
  except SystemExit:pass
 fourth=store.run_job('worker:interrupted',lambda p:interrupted.append(p) or {'outcome':'succeeded'},now='2026-12-01T00:06:00+00:00')
 check('expired_claims_bounded_at_three',len(interrupted)==3 and fourth['outcome']=='dead_letter' and not fourth['executed'])
 with store.connect() as c:claim=c.execute('SELECT attempts,claim FROM jobs WHERE id=\'worker:interrupted\'').fetchone()
 check('exhausted_lease_token_revoked',claim==(3,None))
 store.export_public(OUT/'public',2026)
 # Content corruption cannot advance a visible manifest; original bytes restored after the negative test.
 protected={str(p.relative_to(OUT/'public')):hashlib.sha256(p.read_bytes()).hexdigest() for p in (OUT/'public').rglob('*') if p.is_file()}
 obj=store.object_dir/Path(current['artifacts']['standard']['path']).name;original=obj.read_bytes();obj.write_bytes(b'controlled corruption')
 rejects('corrupted_source_object_blocks_export',lambda:store.export_public(OUT/'public',2026));obj.write_bytes(original)
 after={str(p.relative_to(OUT/'public')):hashlib.sha256(p.read_bytes()).hexdigest() for p in (OUT/'public').rglob('*') if p.is_file()}
 check('failed_export_preserves_all_public_hashes',protected==after)
 with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:duplicates=list(ex.map(lambda _:store.publish_generation(facts_revision=newrev),range(2)))
 check('concurrent_generation_publication_idempotent',duplicates==[current,current])
 # Historical and next seasons coexist; unknown next-season priors block analytics, not verified facts.
 store.register_season(cfg(2027,ids,None))
 futuregame=dict(game,game_id='game:2027:synthetic',season=2027,start_date='2027-09-05T16:00:00+00:00');store.register_game(futuregame)
 newer=store.publish_facts(2027,'2027-09-05T16:00:00+00:00');rejects('new_season_forecast_blocked_without_priors',lambda:store.pin_analytics('no-priors','official',newer['facts_revision']))
 check('historical_generation_still_addressable',store.readback_manifest(2026)==current)
 check('unknown_priors_facts_available',newer['season']==2027 and newer['facts_revision']>newrev)
 rejects('cross_season_export_reuse_rejected',lambda:store.export_public(OUT/'public',2027))
 store.export_public(OUT/'public-unapproved',2027)
 for p in cfg(2027,ids,None)['phases']:check('phase:'+p['name'],store.phase(2027,p['from'])==p['name'])
 inputs={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in [ROOT/'upstream/research/v6/identities.json',ROOT/'upstream/data/cfbd-2026-games.json',*sorted((ROOT.parent/'continuation-inputs').glob('*.md'))]}
 source={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in HERE.glob('*.py')}
 receipt={'experiment':'Continuation-Core','outcome':'Passed bounded local contract and regression cases; nonproduction','started_at':started,'finished_at':datetime.now(timezone.utc).isoformat(),'command':'python continuation/core/run_core.py','source_snapshot':'439da36db801434d832fc915dbe69f8a7468cbe2','implementation_revision':'sha256:'+digest(source),'source_hashes':source,'input_hashes':inputs,'runtime':{'python':sys.version,'sqlite':__import__('sqlite3').sqlite_version,'cpu_count':os.cpu_count()},'tests':checks,'metrics':{'assertions_passed':len(checks),'elapsed_seconds':time.perf_counter()-t,'cpu_seconds':time.process_time()-cpu,'main_peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,'stale_dispatches':4,'stale_batch_executions':sum(x['executed'] for x in dispatches),'model_generations':current['generation'],'external_requests':0,'new_service_fees_usd':0},'artifacts':['public/','public-stale/','public-unapproved/'],'limitations':['Fixture model metrics demonstrate dependency/field contracts, not new forecasts or changed methodology.','A supplied caller must perform actual baseline source retrieval; watchdog tested with controlled handler.','SQLite local transactions do not establish remote D1 semantics, distributed lease durability or public internet uptime.','Stable identities reuse retained NCAA keys but do not demonstrate nationwide cross-provider player matching.','Earlier source observations/protocol receipts are immutable and were not modified.']}
 (OUT/'receipt.json').write_bytes(canonical(receipt));(OUT/'fixture-provenance.json').write_bytes(canonical({'label':'SYNTHETIC REGRESSION FIXTURES ONLY','canonical_teams':'retained NCAA school identifiers','scores':'controlled 28–21 then31–21','official_field':'first12 retained alphabetical teams; NOT real CFP selections','model_metrics':'different controlled example probabilities, NOT football predictions'}))
 print(json.dumps({'checks':len(checks),'metrics':receipt['metrics'],'revision':receipt['implementation_revision'],'public_bundle':str(OUT/'public')}))
if __name__=='__main__':main()
