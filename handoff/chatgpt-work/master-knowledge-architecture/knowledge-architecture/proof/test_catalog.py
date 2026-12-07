import unittest,tempfile,json,sqlite3,hashlib,concurrent.futures,shutil,time
from pathlib import Path
from catalog import Catalog,canonical
from filing import FilingService
class CatalogContracts(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.c=Catalog(self.root/'catalog.sqlite',self.root/'objects')
  self.c.register_source('owned',{s:['store','read','analyze','publish'] for s in ['facts','metadata','media']},'owner')
 def tearDown(self):self.tmp.cleanup()
 def put(self,id='urn:cfa:stat:a',**kw):
  v=dict(record_id=id,kind='statistics',cabinet='ST',title='Bounded Fixture',payload={'value':1},source_ids=['owned'],facets={'subject':['test'],'school':['school:a'],'season':['2026']},synthetic=True)
  v.update(kw);return self.c.put(**v)
 def test_cabinet_is_not_technology_or_multiple_owner(self):
  with self.assertRaises(ValueError):self.put(cabinet='GE')
  self.put();self.assertEqual(self.c.resolve('urn:cfa:stat:a')['cabinet'],'ST')
 def test_many_paths_one_authoritative_record(self):
  self.put(facets={'school':['school:a','school:b'],'subject':['test'],'season':['2026'],'player':['person:a'],'coach':['person:b'],'game':['game:a'],'period':['modern'],'competition':['conference:a'],'scheme':['scheme:a'],'discipline':['Statistical Data Research'],'related_record':['record:b']})
  paths=[{'school':['school:a']},{'school':['school:b'],'season':['2026']},{'player':['person:a']},{'coach':['person:b']},{'game':['game:a']},{'period':['modern']},{'competition':['conference:a']},{'scheme':['scheme:a']},{'discipline':['Statistical Data Research']},{'source':['owned']},{'related_record':['record:b']}]
  ids=[self.c.query(x)['records'][0]['record_id'] for x in paths];self.assertEqual(len(set(ids)),1)
  with self.c.connect() as c:self.assertEqual(c.execute('SELECT count(*) FROM versions').fetchone()[0],1)
 def test_idempotent_and_collision(self):
  first=self.put(observation_key='owned:event1');self.assertTrue(self.put(observation_key='owned:event1')['duplicate'])
  with self.assertRaises(ValueError):self.put(observation_key='owned:event1',payload={'value':2})
  self.assertEqual(self.c.resolve('urn:cfa:stat:a')['version'],1)
 def test_concurrent_expected_version_only_one_wins(self):
  self.put()
  def update(i):
   try:self.put(expected_version=1,payload={'value':i});return True
   except ValueError:return False
  with concurrent.futures.ThreadPoolExecutor(max_workers=6) as p:out=list(p.map(update,range(6)))
  self.assertEqual(sum(out),1);self.assertEqual(self.c.resolve('urn:cfa:stat:a')['version'],2)
 def test_new_fact_independent_of_failed_research(self):
  bad=FilingService(self.c).file(dict(record_id='urn:cfa:bad:finding',kind='finding',title='bad',payload={'claim':'not established'},source_ids=['owned'],facets={},epistemic='fact'))
  self.assertEqual(bad['outcome'],'review_required');self.put();self.assertTrue(self.c.resolve('urn:cfa:stat:a')['available'])
 def test_permissions_expiry_and_no_unauthorized_raw_storage(self):
  self.c.register_source('expired',{'facts':['store','read','publish']},'x',expires_at='2000-01-01T00:00:00Z')
  before=list((self.root/'objects').iterdir())
  with self.assertRaises(ValueError):self.put(source_ids=['expired'])
  self.assertEqual(before,list((self.root/'objects').iterdir()))
 def test_media_link_does_not_authorize_media(self):
  self.c.register_source('links',{'metadata':['store','read','publish'],'media':[]},'link-publisher')
  self.put('urn:cfa:media:1',kind='media_reference',cabinet='ME',source_ids=['links'],scope='metadata',payload={'url':'https://example.invalid/fixture'})
  self.assertTrue(self.c.resolve('urn:cfa:media:1',audience='public')['available'])
  with self.assertRaises(ValueError):self.put('urn:cfa:media:2',kind='media_reference',cabinet='ME',source_ids=['links'],scope='media',payload={'video':'forbidden'})
 def test_historical_event_not_backdated_knowledge(self):
  r=self.put(valid_from='1940-01-01T00:00:00Z',event_at='1940-01-01T00:00:00Z')
  self.assertGreater(r['known_at'],'2020');self.assertFalse(self.c.resolve('urn:cfa:stat:a',as_of='2000-01-01T00:00:00Z')['available'])
 def test_all_seven_knowledge_classes_remain_distinct(self):
  labels=['fact','derived_statistic','analytical_conclusion','prediction','hypothesis','contradictory_evidence','unresolved_question']
  for i,label in enumerate(labels):self.put('urn:cfa:class:'+str(i),epistemic=label)
  self.assertEqual({r['epistemic'] for r in self.c.query()['records']},set(labels))
 def test_forecast_never_overwritten_and_cannot_be_fact(self):
  self.put('urn:cfa:forecast:1',kind='forecast',cabinet='AN',epistemic='prediction')
  before=self.c.resolve('urn:cfa:forecast:1')
  with self.assertRaises(ValueError):self.put('urn:cfa:forecast:1',kind='forecast',cabinet='AN',epistemic='prediction',expected_version=1,payload={'value':9})
  with self.assertRaises(ValueError):self.put('urn:cfa:forecast:2',kind='forecast',cabinet='AN',epistemic='fact')
  self.assertEqual(before,self.c.resolve('urn:cfa:forecast:1'))
 def test_content_corruption_fails_closed(self):
  r=self.put();(self.root/'objects'/(r['sha256']+'.json')).write_bytes(b'corrupt')
  with self.assertRaises(ValueError):self.c.resolve('urn:cfa:stat:a')
 def test_relationships_pinned_and_contradictions_preserved(self):
  self.put('urn:cfa:finding:1',kind='finding',cabinet='RS',epistemic='hypothesis',payload={'claim':'candidate'})
  edge={'predicate':'contradicts','target':'urn:cfa:finding:1','version':1,'dependency':False}
  self.put('urn:cfa:finding:2',kind='finding',cabinet='RS',epistemic='contradictory_evidence',links=[edge])
  self.assertEqual(len(self.c.query({'information_type':['finding']})['records']),2)
  with self.assertRaises(ValueError):self.put('urn:cfa:stat:bad',links=[dict(edge,target='urn:cfa:absent')])
 def test_withdraw_hides_current_and_pinned_without_byte_erasure_claim(self):
  r=self.put();self.c.withdraw('urn:cfa:stat:a','fixture correction review')
  self.assertFalse(self.c.resolve('urn:cfa:stat:a',version=1)['available']);self.assertTrue((self.root/'objects'/(r['sha256']+'.json')).exists())
 def test_backup_covers_catalog_and_relocated_objects(self):
  self.put();self.c.relocate('urn:cfa:stat:a',1,'sqlite');before=self.c.resolve('urn:cfa:stat:a');backup=self.root/'backup';backup.mkdir()
  with self.c.connect() as src:
   with sqlite3.connect(backup/'catalog.sqlite') as dest:src.backup(dest)
  shutil.copytree(self.root/'objects',backup/'objects');self.c.path.unlink();shutil.rmtree(self.root/'objects')
  restored=Catalog(backup/'catalog.sqlite',backup/'objects');self.assertEqual(before,restored.resolve('urn:cfa:stat:a'))
 def test_person_or_partial_field_cannot_be_team_ranking(self):
  self.put('urn:cfa:person:ranking',kind='identity',cabinet='ID',payload={'entity_kind':'person','label':'Fictional'},verification='verified')
  with self.assertRaises(ValueError):self.put('urn:cfa:ranking:person',kind='ranking_release',cabinet='RA',payload={'expected_size':1,'ordered_teams':['urn:cfa:person:ranking']})
  with self.assertRaises(ValueError):self.put('urn:cfa:ranking:partial',kind='ranking_release',cabinet='RA',payload={'expected_size':25,'ordered_teams':[]})
 def test_duplicate_names_are_not_identity_merge(self):
  for i in [1,2]:self.put('urn:cfa:person:'+str(i),kind='identity',cabinet='ID',title='Same Name',payload={'entity_kind':'person','label':'Same Name'})
  self.assertEqual(len(self.c.query(text='"Same Name"')['records']),2)
if __name__=='__main__':unittest.main(verbosity=2)
