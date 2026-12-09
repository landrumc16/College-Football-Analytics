"""Independent contract checks: lifecycle leakage, rights, unsafe facts and selectors.
These tests do not recompute production predictions or contact sources/services.
Run: python -m unittest discover -s knowledge-architecture/proof -p test_independent.py -v
"""
import hashlib,json,pathlib,tempfile,unittest
from datetime import datetime,timezone
from catalog import Catalog

def instant():return datetime.now(timezone.utc).isoformat(timespec='microseconds')
class IndependentContracts(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=pathlib.Path(self.tmp.name);self.c=Catalog(self.root/'catalog.sqlite',self.root/'objects')
  self.c.register_source('fixture-public',{'facts':['store','read','analyze','publish'],'metadata':['store','read','analyze','publish']},'fixture-family-A')
  self.c.register_source('fixture-other',{'facts':['store','read','analyze','publish']},'fixture-family-B')
  self.c.register_source('fixture-private',{'facts':['store','read','analyze']},'fixture-private-family')
 def tearDown(self):self.tmp.cleanup()
 def put(self,suffix,kind,cabinet,payload,**kw):
  args={'record_id':'urn:cfa:'+suffix,'kind':kind,'cabinet':cabinet,'title':'Controlled '+suffix,'payload':payload,'source_ids':['fixture-public'],'facets':{},'synthetic':True};args.update(kw);return self.c.put(**args)
 def identity(self,name,verification='verified'):
  return self.put('school:'+name,'identity','ID',{'entity_kind':'program','canonical_name':'Fictional '+name},verification=verification,facets={'school':['urn:cfa:school:'+name]})
 def game(self,name,**overrides):
  payload={'home_id':'urn:cfa:school:A','away_id':'urn:cfa:school:B','completed':True,'home_score':24,'away_score':17};payload.update(overrides)
  return self.put('game:'+name,'game','GE',payload,verification='verified',facets={'school':['urn:cfa:school:A'],'season':['2026']},observed_at='2026-01-01T00:00:00Z')
 def test_public_query_and_bundle_do_not_return_private_payload(self):
  self.put('private-stat','statistics','ST',{'confidential_fixture':'must not reach public'},source_ids=['fixture-private'],facets={'school':['urn:cfa:school:A']})
  self.assertEqual(self.c.query(text='confidential_fixture',audience='public')['records'],[])
  self.assertEqual(self.c.bundle('Teams',school='urn:cfa:school:A',audience='public')['records'],[])
  self.assertTrue(self.c.resolve('urn:cfa:private-stat',audience='internal')['available'])
 def test_explicit_version_cannot_bypass_known_at_cutoff(self):
  first=self.put('history','historical_record','HI',{'claim':'earlier'},observed_at='2000-01-01T00:00:00Z');cutoff=instant()
  later=self.put('history','historical_record','HI',{'claim':'later'},expected_version=1,observed_at='2000-01-01T00:00:00Z')
  self.assertGreater(later['known_at'],cutoff)
  self.assertFalse(self.c.resolve('urn:cfa:history',version=2,as_of=cutoff)['available'],'Pinned later version leaked into an earlier knowledge cutoff')
  self.assertEqual(self.c.resolve('urn:cfa:history',as_of=cutoff)['payload'],{'claim':'earlier'})
 def test_historical_text_search_uses_the_correct_version(self):
  self.put('versioned','historical_record','HI',{'claim':'earlyword'},title='earlyword');cutoff=instant()
  self.put('versioned','historical_record','HI',{'claim':'laterword'},title='laterword',expected_version=1)
  self.assertEqual(self.c.query(text='laterword',as_of=cutoff)['records'],[])
  self.assertEqual(len(self.c.query(text='earlyword',as_of=cutoff)['records']),1)
 def test_revocation_applies_to_pinned_versions_and_dependencies_without_mutating_forecast(self):
  evidence=self.put('evidence','evidence','EV',{'assertion':'controlled fixture evidence'})
  forecast=self.put('forecast','forecast','AN',{'home_margin':3,'issued_before_fixture_kickoff':True},epistemic='prediction',source_ids=['fixture-other'],links=[{'predicate':'derived_from','target':'urn:cfa:evidence','version':1,'dependency':True}])
  original=(self.root/'objects'/(forecast['sha256']+'.json')).read_bytes();cutoff=instant();self.c.revoke_source('fixture-public','controlled permission withdrawal')
  for audience in ['public','internal','research']:
   self.assertFalse(self.c.resolve('urn:cfa:evidence',version=1,audience=audience,as_of=cutoff)['available'])
   self.assertFalse(self.c.resolve('urn:cfa:forecast',audience=audience)['available'])
  self.assertEqual((self.root/'objects'/(forecast['sha256']+'.json')).read_bytes(),original)
  self.assertEqual(hashlib.sha256(original).hexdigest(),forecast['sha256'])
 def test_atomic_interruption_has_no_accepted_record_search_or_outbox(self):
  with self.assertRaises(RuntimeError):self.put('interrupted','statistics','ST',{'marker':'uniqueuncommittedtoken'},facets={'school':['fixture-school']},fail_before_commit=True)
  self.assertFalse(self.c.resolve('urn:cfa:interrupted')['available'])
  self.assertEqual(self.c.query(text='uniqueuncommittedtoken')['records'],[])
  with self.c.connect() as db:
   for table,col in [('records','id'),('versions','record_id'),('facets','record_id'),('edges','record_id'),('outbox','record_id')]:self.assertEqual(db.execute('SELECT count(*) FROM '+table+' WHERE '+col+'=?',('urn:cfa:interrupted',)).fetchone()[0],0)
 def test_relocation_changes_neither_public_identity_nor_payload(self):
  self.put('portable','statistics','ST',{'rows':[{'value':0,'missing':None}]})
  before=self.c.resolve('urn:cfa:portable',audience='public');self.c.relocate('urn:cfa:portable',1,'sqlite');after=self.c.resolve('urn:cfa:portable',audience='public')
  self.assertEqual(before,after)
  self.assertNotIn(str(self.root),json.dumps(after))
 def test_new_fact_marks_existing_forecast_stale_without_reissuing_it(self):
  first=self.put('fact','statistics','ST',{'value':1});prediction=self.put('dependent','forecast','AN',{'probability':0.5},epistemic='prediction',links=[{'predicate':'derived_from','target':'urn:cfa:fact','version':1,'dependency':True}]);self.put('fact','statistics','ST',{'value':2},expected_version=1)
  current=self.c.resolve('urn:cfa:dependent');self.assertTrue(current['stale_dependencies']);self.assertEqual(current['version'],1);self.assertEqual(current['sha256'],prediction['sha256'])
 def test_verified_game_cannot_rely_on_unresolved_school_identity(self):
  self.identity('A',verification='unresolved');self.identity('B')
  try:self.game('unresolved-school')
  except ValueError:return
  r=self.c.resolve('urn:cfa:game:unresolved-school',audience='public');self.assertTrue(not r['available'] or r['verification']!='verified','A merely existing unresolved identity was treated as verified')
 def test_completed_flag_is_a_boolean_not_truthy_text(self):
  self.identity('A');self.identity('B')
  try:self.game('bad-flag',completed='False',home_score=-2,away_score=None)
  except ValueError:return
  r=self.c.resolve('urn:cfa:game:bad-flag',audience='public');self.assertFalse(r['available'],'Malformed status and invalid present score reached a public fact')
 def test_conflicting_verified_same_event_does_not_silently_replace_fact(self):
  self.identity('A');self.identity('B');self.game('conflict')
  payload={'home_id':'urn:cfa:school:A','away_id':'urn:cfa:school:B','completed':True,'home_score':41,'away_score':0}
  try:self.put('game:conflict','game','GE',payload,verification='verified',source_ids=['fixture-other'],expected_version=1,observed_at='2026-01-01T00:00:00Z')
  except ValueError:return
  r=self.c.resolve('urn:cfa:game:conflict',audience='public')
  self.assertTrue(not r['available'] or r['verification']!='verified' or r['payload']['home_score']==24,'A conflict with no correction lineage became the new verified truth')
 def test_unknown_or_canceled_kickoff_does_not_beat_next_known_game(self):
  self.identity('A');self.identity('B')
  for name,sequence,kickoff,status in [('unknown',0,None,'scheduled'),('canceled',1,'2027-01-01T00:00:00Z','canceled'),('known',2,'2027-01-02T00:00:00Z','scheduled')]:
   self.put('game:'+name,'game','GE',{'home_id':'urn:cfa:school:A','away_id':'urn:cfa:school:B','completed':False,'home_score':None,'away_score':None,'sequence':sequence,'kickoff_at':kickoff,'status':status},verification='verified',facets={'school':['urn:cfa:school:A'],'season':['2026']})
  bundle=self.c.bundle('Teams',school='urn:cfa:school:A',season=2026,audience='public')
  self.assertEqual(bundle['next_game']['record_id'],'urn:cfa:game:known','Sequence order chose an unknown/canceled candidate over a known future game')

 def test_ranking_cannot_publish_unresolved_person_as_team(self):
  self.put('person','identity','ID',{'entity_kind':'person'},verification='unresolved')
  with self.assertRaises(ValueError):
   self.put('ranking','ranking_release','RA',{'ordered_teams':['urn:cfa:person'],'expected_size':1},verification='verified')
  self.assertFalse(self.c.resolve('urn:cfa:ranking',audience='public')['available'])

if __name__=='__main__':unittest.main(verbosity=2)
