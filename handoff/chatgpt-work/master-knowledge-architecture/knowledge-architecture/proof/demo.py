from __future__ import annotations
import json,shutil,time,hashlib,resource,sys,uuid
from pathlib import Path
from catalog import Catalog,canonical,digest,now
from filing import FilingService
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results';RUNTIME=OUT/'runtime'
def ident(kind,key):return 'urn:cfa:'+kind+':'+str(uuid.uuid5(uuid.NAMESPACE_URL,'cfa-knowledge-proof/'+key))
def link(predicate,target,version=1,dependency=False):return {'predicate':predicate,'target':target,'version':version,'dependency':dependency}

def build():
 OUT.mkdir(exist_ok=True);shutil.rmtree(RUNTIME,ignore_errors=True);RUNTIME.mkdir()
 c=Catalog(RUNTIME/'catalog.sqlite',RUNTIME/'objects');f=FilingService(c);start=time.perf_counter();trace=[]
 c.register_source('owner:synthetic',{s:['store','read','analyze','publish'] for s in ['facts','metadata','media']},'owner-synthetic')
 c.register_source('repo:retained',{s:['store','read','analyze'] for s in ['facts','metadata']},'cfbd-retained-owner-repo')
 c.register_source('link:metadata',{'metadata':['store','read','analyze','publish'],'media':[]},'synthetic-link-only')
 def put(rid,kind,title,payload,facets=None,links=None,source='owner:synthetic',**kw):
  e={'record_id':rid,'kind':kind,'title':title,'payload':payload,'source_ids':[source],'facets':facets or {},'links':links or [],'synthetic':source=='owner:synthetic','observation_key':rid+':'+str(kw.get('expected_version',0)),**kw}
  r=f.file(e)
  if r['outcome']!='filed':raise AssertionError(r)
  return r['result']
 sample=json.loads((ROOT/'retained-sample.json').read_text());names=set()
 for t in sample['teams']:names.add(t['team'])
 for g in sample['games']:names.update([g['home'],g['away']])
 ranking=sample['ranking_release']
 def find_arrays(x):
  out=[]
  if isinstance(x,dict):
   for k,v in x.items():
    if k=='team' and isinstance(v,str):out.append(v)
    else:out+=find_arrays(v)
  elif isinstance(x,list):
   for v in x:out+=find_arrays(v)
  return out
 names.update(find_arrays(ranking));names.update(find_arrays(sample['official_field']));names.update(['Texas Tech','Miami (FL)'])
 team={name:ident('program',name) for name in sorted(names)}
 for name,rid in team.items():put(rid,'identity',name,{'entity_kind':'program','label':name,'identity_basis':'retained repository name; demo mapping only; not a production canonical-ID migration'},facets={'school':[rid],'subject':['program']},source='repo:retained',verification='registered')
 # Real retained evidence is imported once without turning import time into historical knowledge time.
 evidence=ident('evidence','retained-source-manifest');put(evidence,'evidence','Pinned Repository Source Evidence',{'commit':sample['commit'],'provenance':sample['provenance'],'scope':sample['scope']},source='repo:retained',scope='metadata')
 for g in sample['games']:
  rid=ident('game','cfbd:2026:'+str(g['game_id']));payload=dict(g,home_id=team[g['home']],away_id=team[g['away']],season=2026)
  put(rid,'game','Retained Game '+str(g['game_id']),payload,{'school':[payload['home_id'],payload['away_id']],'game':[rid],'season':['2026'],'competition':['college-football'],'subject':['retained-results']},[link('documents',evidence,dependency=True)],source='repo:retained',verification='provisional',event_at=None,observed_at=None)
 put(ident('ranking','retained-release'),'ranking_release','Retained Complete Ranking Release',{'ordered_teams':[team[x] for x in find_arrays(ranking)[:25]],'expected_size':25,'retained_payload':ranking,'retained_qualifier':'not independently reverified during catalog import'}, {'season':['2026'],'subject':['rankings','retained-source']},[link('documents',evidence,dependency=True)],source='repo:retained',verification='provisional')
 # Source publication qualifiers remain intact in payload, rather than silently upgraded.
 put(ident('history','retained-field'),'historical_record','Retained Official Field And Qualification',sample['official_field'],{'season':['2026'],'subject':['official-field','retained-source']},[link('documents',evidence,dependency=True)],source='repo:retained')
 put(ident('finding','retained-r9'),'finding','Retained R9 Research Finding',sample['research_finding'],{'season':['2026'],'discipline':['Predictive Research'],'subject':['calibration','retained-research']},[link('documents',evidence,dependency=True)],source='repo:retained',epistemic='analytical_conclusion',verification='registered')
 a,b=team['Texas Tech'],team['Miami (FL)'];season=ident('season','synthetic-2026');put(season,'season','Synthetic Season Contract',{'season':2026,'rules_version':'fixture-rules/1','phase':'postseason','methodology':'unchanged; no engines run'}, {'season':['2026'],'subject':['season-rules']})
 game=ident('game','seven-case-fixture');game_payload={'home_id':a,'away_id':b,'season':2026,'completed':False,'start_date':None,'sequence':1,'label':'Synthetic Postseason Demonstration'}
 facets={'school':[a,b],'game':[game],'season':['2026'],'competition':['fixture-cfp'],'subject':['postseason','game']}
 first=put(game,'game','Synthetic Newly Announced Game',game_payload,facets,[link('scheduled_for',season)],observed_at='2026-01-01T00:00:00Z',verification='provisional');trace.append({'scenario':'newly announced game','outcome':'one GE record; Home and Teams request identical ID/version; kickoff remains unknown','record_id':game,'version':1})
 announced_home=c.bundle('Home',school=a,season=2026);announced_teams=c.bundle('Teams',school=a,season=2026)
 assert announced_home['next_game']['record_id']==announced_teams['next_game']['record_id']==game
 assert announced_home['next_game']['version']==announced_teams['next_game']['version']==1
 assert announced_home['next_game']['payload']['start_date'] is None
 methodology=ident('methodology','existing-protected');put(methodology,'methodology','Protected Analytical Runtime Reference',{'validated_runtime':'CPython3.11.18','methodology_changed':False,'prior_validated_revision':'793f150bb2c9998db44df019641c97a1fe3e42bc','proof_executes_model':False}, {'subject':['protected-methodology']})
 forecast=ident('forecast','as-issued-fixture');put(forecast,'forecast','Synthetic Issued Forecast Archive',{'forecast_role':'authentic-issue-contract-fixture','issued_at':'2026-01-01T01:00:00Z','illustrative_probability':0.6,'not_a_real_forecast':True},facets,[link('forecasts',game,1,True),link('uses_methodology',methodology,1,True)],epistemic='prediction',verification='registered')
 stats=ident('statistics','stale-view-fixture');put(stats,'statistics','Synthetic Derived View Awaiting Rebuild',{'description':'fixture derived view pinned to scheduled-game version; no model arithmetic run'},facets,[link('derived_from',game,1,True)],epistemic='derived_statistic',verification='registered')
 forecast_hash=c.resolve(forecast)['sha256'];completed=dict(game_payload,completed=True,home_score=31,away_score=24)
 put(game,'game','Synthetic Completed Game',completed,facets,[link('scheduled_for',season)],expected_version=1,observed_at='2026-01-02T00:00:00Z',verification='verified');trace.append({'scenario':'completed game','outcome':'GE version2 replaces current pointer; version1/forecast remain immutable; slower statistics marked input-changed','record_id':game,'version':2})
 ranking_id=ident('ranking','synthetic-selection');field=list(team.values())[:12];put(ranking_id,'ranking_release','Synthetic Whole Ranking Release',{'ordered_teams':field,'expected_size':12,'ranking_type':'fixture selection; not official real rankings'}, {'season':['2026'],'school':field,'subject':['rankings'],'competition':['fixture-cfp']},verification='verified');trace.append({'scenario':'new ranking release','outcome':'whole RA release atomically filed once; multiple page paths discover same version','record_id':ranking_id,'version':1})
 person=ident('person','synthetic-coach');put(person,'identity','Fictional Coach Person',{'entity_kind':'person','label':'Fictional Coach','synthetic':True},{'coach':[person],'subject':['coach']})
 appointment=ident('appointment','synthetic-coach-change');put(appointment,'coach_appointment','Synthetic Coaching Appointment',{'person_id':person,'program_id':a,'role':'Head Coach','effective_at':None,'departure_motivation':None},{'school':[a],'coach':[person],'season':['2026'],'subject':['coaching-change']},[link('employed_by',a),link('related_to',person)]);trace.append({'scenario':'coaching change','outcome':'CO appointment links existing person and program; unknown dates/motivation remain unknown','record_id':appointment,'version':1})
 player=ident('person','synthetic-player');put(player,'identity','Fictional Player Person',{'entity_kind':'person','label':'Fictional Player','synthetic':True},{'player':[player],'subject':['player']})
 transfer=ident('transfer','synthetic-transfer');put(transfer,'transfer','Synthetic Player Transfer',{'person_id':player,'from_program':b,'to_program':a,'transaction_stage':'announced','enrollment_confirmed':False,'reason':None},{'school':[a,b],'player':[player],'season':['2026'],'subject':['transfer']},[link('transferred_from',b),link('transferred_to',a),link('related_to',player)]);trace.append({'scenario':'player transfer','outcome':'RE transaction preserves both program relationships; announcement is not enrollment or inferred motive','record_id':transfer,'version':1})
 history=ident('history','synthetic-history');put(history,'historical_record','Synthetic Historical Period Reference',{'historical_period':'1940s','claim':'Illustrative historical-system reference, not a factual discovery'}, {'period':['1940s'],'subject':['football-history']},epistemic='hypothesis',valid_from='1940-01-01T00:00:00Z')
 study=ident('study','synthetic-history');put(study,'study','Synthetic Historical Research Registration',{'question':'How can a period record be connected to a documented tactical concept?','protocol':'fixture protocol/1','independent_reproduction':'not yet performed','method':'deterministic catalog demonstration'}, {'period':['1940s'],'discipline':['Football History and Evolution'],'subject':['historical-investigation']},[link('derived_from',history,1,True)],epistemic='hypothesis',verification='registered');trace.append({'scenario':'historical investigation','outcome':'RS study links period evidence and protocol; historical event period is not backdated known_at','record_id':study,'version':1})
 scheme=ident('scheme','synthetic-concept');put(scheme,'scheme','Synthetic Tactical Concept',{'name':'Fixture Motion Concept','definition':'Illustrative ontology entry, not a real scouting judgment'}, {'scheme':[scheme],'subject':['motion','scheme']},epistemic='hypothesis')
 media=ident('media','synthetic-link');put(media,'media_reference','Synthetic Link-Only Coaching Resource',{'url':'https://example.invalid/fictional-coaching-resource','permission_status':'metadata only; media download/process forbidden','footage_downloaded':False}, {'school':[a],'scheme':[scheme],'subject':['film-reference']},source='link:metadata',scope='metadata',synthetic=True)
 finding=ident('finding','synthetic-tactical');put(finding,'finding','Synthetic Film-Based Tactical Hypothesis',{'claim':'Illustrative motion pattern merits investigation; not a validated real-film observation','annotation_cue':'fixture only','confidence':'unvalidated','predictive_integration':'none'}, {'school':[a],'scheme':[scheme],'discipline':['Scheme Intelligence'],'subject':['tactical-finding']},[link('observed_in',media,1,True),link('uses_scheme',scheme,1,True)],epistemic='hypothesis',verification='unresolved');trace.append({'scenario':'film-based tactical finding','outcome':'ME metadata linked to SC concept and RS hypothesis; media rights not enlarged; no footage acquired','record_id':finding,'version':1})
 contradiction=ident('finding','synthetic-counterevidence');put(contradiction,'finding','Synthetic Contradictory Tactical Evidence',{'claim':'Fixture counterexample means the apparent pattern is unresolved'}, {'school':[a],'scheme':[scheme],'discipline':['Scheme Intelligence'],'subject':['tactical-finding']},[link('contradicts',finding,1)],epistemic='contradictory_evidence',verification='unresolved')
 assert c.resolve(forecast)['sha256']==forecast_hash
 snapshots={page:c.bundle(page,school=a if page in {'Home','Teams'} else None,season='2026' if page in {'Home','Rankings','Teams','Playoffs'} else None) for page in ['Home','Rankings','Teams','Playoffs','Research']}
 all_records=c.query(limit=1000)['records'];public=c.query(audience='public',limit=1000)
 # Concrete physical-store move: same ID, version/hash and page-level retrieval remain unchanged.
 before=c.resolve(game);c.relocate(game,2,'sqlite');after=c.resolve(game);assert before==after;c.relocate(game,2,'file')
 with c.connect() as db:versions=[(r[0],r[1]) for r in db.execute('SELECT record_id,version FROM versions ORDER BY record_id,version')]
 version_store={rid+'@'+str(v):c.resolve(rid,v) for rid,v in versions}
 manifests={page:{'records':[r['record_id']+'@'+str(r['version']) for r in value['records']],'catalog_generation':value['catalog_generation'],'facts_ahead_of_analytics':value['facts_ahead_of_analytics'],'next_game':value['next_game']['record_id']+'@'+str(value['next_game']['version']) if value['next_game'] else None} for page,value in snapshots.items()}
 export={'schema':'catalog-proof-export/1','scope':'PRIVATE local owner review; retained imports plus explicitly synthetic scenarios; not new public publication','source_commit':sample['commit'],'records_by_version':version_store,'current_index':{r['record_id']:r['version'] for r in all_records},'pages':manifests,'scenarios':trace,'favorite_program':a}
 (OUT/'catalog-snapshot.json').write_bytes(canonical(export))
 (OUT/'scenario-receipts.json').write_bytes(canonical(trace))
 total_files=sum(p.stat().st_size for p in RUNTIME.rglob('*') if p.is_file())
 receipt={'status':'Passed bounded catalog demonstration','original_question':'Can one authoritative versioned catalog serve multiple classifications/pages while separating evidence, rights and storage?','source_commit':sample['commit'],'retained_games_imported':len(sample['games']),'retained_sources':sample['provenance'],'synthetic_scenarios':7,'records':len(all_records),'record_versions':None,'public_visible_records':public['returned'],'public_retained_records':sum(not r['synthetic'] and r['record_id']!=media for r in public['records']),'storage_relocation_identity_and_hash_preserved':True,'forecast_sha256_unchanged':forecast_hash,'wall_seconds':time.perf_counter()-start,'peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,'prototype_storage_bytes':total_files,'external_source_calls':0,'service_fees_usd':0,'code_hashes':{p.name:digest(p.read_bytes()) for p in Path(__file__).parent.glob('*.py')},'limits':['Catalog code is a prototype; not all162 target record schemas implemented.','Retained data permissions are local review/analyze only; public reader hides it.','No actual film analysis, transfer data, new coaching fact or research finding asserted.','No model execution, methodology change, hosted deployment or real-event latency acceptance.']}
 with c.connect() as db:receipt['record_versions']=db.execute('SELECT count(*) FROM versions').fetchone()[0]
 (OUT/'Proof-Receipt.json').write_text(json.dumps(receipt,indent=2));return c,receipt
if __name__=='__main__':
 _,receipt=build();print(json.dumps({k:v for k,v in receipt.items() if k not in {'retained_sources','code_hashes'}},indent=2))
