"""Nonproduction knowledge catalog. Standard library, no provider/network acquisition.
Cabinets classify authority; record IDs, versions and policy-filtered resolvers are the retrieval boundary.
"""
from __future__ import annotations
import hashlib,json,os,sqlite3,tempfile,uuid
from datetime import datetime,timezone
from pathlib import Path

CABINETS={'ID','SE','GE','ST','RA','PL','RE','CO','PR','HI','SC','ME','AN','RS','EV'}
EPISTEMIC={'fact','derived_statistic','analytical_conclusion','prediction','hypothesis','contradictory_evidence','unresolved_question'}
KINDS={'identity':'ID','season':'SE','competition':'SE','game':'GE','statistics':'ST','ranking_release':'RA','championship':'RA','player_roster':'PL','recruiting':'RE','transfer':'RE','coach_appointment':'CO','professional_outcome':'PR','historical_record':'HI','scheme':'SC','media_reference':'ME','methodology':'AN','forecast':'AN','evaluation':'AN','study':'RS','finding':'RS','evidence':'EV','permission':'EV'}
PREDICATES={'related_to','played_by','scheduled_for','member_of','employed_by','transferred_from','transferred_to','observed_in','uses_scheme','supports','contradicts','qualifies','derived_from','forecasts','evaluated_against','uses_methodology','supersedes','documents'}

def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode('utf-8')
def digest(b):return hashlib.sha256(b).hexdigest()
def now():return datetime.now(timezone.utc).isoformat(timespec='microseconds')
def timestamp(s):
 if s is None:return None
 d=datetime.fromisoformat(s.replace('Z','+00:00'))
 if d.tzinfo is None:raise ValueError('timezone required')
 return d.astimezone(timezone.utc).isoformat(timespec='microseconds')

class Catalog:
 def __init__(self,db_path,object_dir):
  self.path=Path(db_path);self.path.parent.mkdir(parents=True,exist_ok=True)
  self.objects=Path(object_dir);self.objects.mkdir(parents=True,exist_ok=True)
  with self.connect() as c:c.executescript('''
PRAGMA journal_mode=WAL;PRAGMA synchronous=FULL;
CREATE TABLE IF NOT EXISTS sources(id TEXT PRIMARY KEY,grants TEXT NOT NULL,independence_group TEXT NOT NULL,expires_at TEXT,revoked INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS records(id TEXT PRIMARY KEY,kind TEXT NOT NULL,cabinet TEXT NOT NULL,current_version INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS versions(record_id TEXT REFERENCES records(id),version INTEGER,title TEXT,sha256 TEXT,epistemic TEXT,verification TEXT,scope TEXT,synthetic INTEGER,known_at TEXT,valid_from TEXT,event_at TEXT,observed_at TEXT,sources TEXT,PRIMARY KEY(record_id,version));
CREATE TABLE IF NOT EXISTS locations(record_id TEXT,version INTEGER,backend TEXT,locator TEXT,PRIMARY KEY(record_id,version),FOREIGN KEY(record_id,version) REFERENCES versions(record_id,version));
CREATE TABLE IF NOT EXISTS blobs(sha256 TEXT PRIMARY KEY,payload BLOB NOT NULL);
CREATE TABLE IF NOT EXISTS facets(record_id TEXT,version INTEGER,facet TEXT,value TEXT,PRIMARY KEY(record_id,version,facet,value),FOREIGN KEY(record_id,version) REFERENCES versions(record_id,version));
CREATE INDEX IF NOT EXISTS facet_lookup ON facets(facet,value,record_id,version);
CREATE TABLE IF NOT EXISTS edges(record_id TEXT,version INTEGER,predicate TEXT,target TEXT,target_version INTEGER,dependency INTEGER,PRIMARY KEY(record_id,version,predicate,target,target_version),FOREIGN KEY(record_id,version) REFERENCES versions(record_id,version),FOREIGN KEY(target,target_version) REFERENCES versions(record_id,version));
CREATE TABLE IF NOT EXISTS observations(key TEXT PRIMARY KEY,input_hash TEXT,record_id TEXT,version INTEGER);
CREATE TABLE IF NOT EXISTS outbox(seq INTEGER PRIMARY KEY AUTOINCREMENT,topic TEXT,record_id TEXT,version INTEGER,at TEXT,payload TEXT);
CREATE TABLE IF NOT EXISTS control(seq INTEGER PRIMARY KEY AUTOINCREMENT,record_id TEXT,action TEXT,at TEXT,reason TEXT);
CREATE VIRTUAL TABLE IF NOT EXISTS search USING fts5(record_id UNINDEXED,version UNINDEXED,title,body);
CREATE TRIGGER IF NOT EXISTS version_no_update BEFORE UPDATE ON versions BEGIN SELECT RAISE(ABORT,'immutable version');END;
CREATE TRIGGER IF NOT EXISTS version_no_delete BEFORE DELETE ON versions BEGIN SELECT RAISE(ABORT,'append control event; rights-aware purge is separate');END;
''')
 def connect(self):
  c=sqlite3.connect(self.path,timeout=10,isolation_level=None);c.row_factory=sqlite3.Row;c.execute('PRAGMA foreign_keys=ON');c.execute('PRAGMA busy_timeout=10000');return c
 def register_source(self,source_id,grants,independence_group,expires_at=None):
  if not source_id or not independence_group or not isinstance(grants,dict):raise ValueError('explicit source, grants and independence group required')
  allowed={'store','read','analyze','publish'}
  if any(scope not in {'facts','metadata','media'} or not isinstance(actions,list) or set(actions)-allowed for scope,actions in grants.items()):raise ValueError('unsupported action grant')
  with self.connect() as c:
   c.execute('BEGIN IMMEDIATE');old=c.execute('SELECT * FROM sources WHERE id=?',(source_id,)).fetchone()
   data=(canonical(grants).decode(),independence_group,timestamp(expires_at))
   if old:
    if (old['grants'],old['independence_group'],old['expires_at'])!=data:raise ValueError('source permission changes require an explicit reviewed control event')
   else:c.execute('INSERT INTO sources VALUES(?,?,?,?,0)',(source_id,*data))
   c.commit()
 def _source_allowed(self,c,source_ids,scope,action,at=None):
  for sid in source_ids:
   s=c.execute('SELECT * FROM sources WHERE id=?',(sid,)).fetchone()
   if not s or s['revoked'] or s['expires_at'] and s['expires_at']<=(at or now()) or action not in json.loads(s['grants']).get(scope,[]):return False
  return bool(source_ids)
 def _allowed(self,c,rid,version,audience,seen=None):
  seen=set() if seen is None else seen
  if (rid,version) in seen:return False
  seen=seen|{(rid,version)}
  v=c.execute('SELECT * FROM versions WHERE record_id=? AND version=?',(rid,version)).fetchone()
  if not v:return False
  action='publish' if audience=='public' else 'analyze' if audience=='research' else 'read'
  if not self._source_allowed(c,json.loads(v['sources']),v['scope'],action):return False
  tomb=c.execute("SELECT action FROM control WHERE record_id=? AND action IN ('withdraw','restore') ORDER BY seq DESC LIMIT 1",(rid,)).fetchone()
  if tomb and tomb[0]=='withdraw':return False
  for edge in c.execute('SELECT target,target_version FROM edges WHERE record_id=? AND version=? AND dependency=1',(rid,version)):
   if not self._allowed(c,edge[0],edge[1],audience,seen):return False
  return True
 def _stage(self,raw):
  h=digest(raw);path=self.objects/(h+'.json')
  if path.exists():
   if digest(path.read_bytes())!=h:raise ValueError('existing content object corrupt')
   return h
  fd,tmp=tempfile.mkstemp(dir=self.objects,prefix='staged-')
  try:
   with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
   os.replace(tmp,path)
  finally:
   if os.path.exists(tmp):os.unlink(tmp)
  return h
 def put(self,record_id,kind,cabinet,title,payload,source_ids,facets,links=None,epistemic='fact',verification='provisional',valid_from=None,event_at=None,observed_at=None,expected_version=0,observation_key=None,scope='facts',synthetic=False,fail_before_commit=False):
  links=[] if links is None else links
  if not isinstance(record_id,str) or not record_id.startswith('urn:cfa:') or len(record_id)>200:raise ValueError('stable namespaced ID required')
  if cabinet not in CABINETS or KINDS.get(kind)!=cabinet:raise ValueError('record type has exactly one owning cabinet')
  if epistemic not in EPISTEMIC or verification not in {'provisional','verified','registered','unresolved'} or scope not in {'facts','metadata','media'}:raise ValueError('explicit information class and verification required')
  if not isinstance(payload,dict) or not isinstance(facets,dict) or not title or type(synthetic) is not bool or not source_ids:raise ValueError('invalid filing envelope')
  if kind=='forecast' and epistemic!='prediction':raise ValueError('forecast is prediction, never established fact')
  if kind=='finding' and epistemic=='fact':raise ValueError('finding needs conclusion/hypothesis/evidence class')
  if kind=='game':
   scores=[payload.get('home_score'),payload.get('away_score')]
   if type(payload.get('completed')) is not bool:raise ValueError('completed status must be boolean')
   if any(v is not None and (type(v) is not int or v<0) for v in scores):raise ValueError('invalid score field')
   if payload.get('completed') is True and (any(type(v) is not int or v<0 for v in scores) or scores[0]==scores[1]):raise ValueError('invalid completed scores')
   if payload.get('home_id')==payload.get('away_id') or not payload.get('home_id') or not payload.get('away_id'):raise ValueError('distinct canonical teams required')
  if kind=='ranking_release':
   order=payload.get('ordered_teams');size=payload.get('expected_size')
   if type(size) is not int or size<1 or not isinstance(order,list) or len(order)!=size or len(set(order))!=size:raise ValueError('ranking release must be whole, ordered and unique')
  valid_from,event_at,observed_at=map(timestamp,(valid_from,event_at,observed_at))
  if observed_at and observed_at>now():raise ValueError('future observation not evidence')
  for facet,values in facets.items():
   if facet not in {'subject','information_type','school','player','coach','game','season','period','competition','scheme','discipline','source','related_record'} or not isinstance(values,list) or any(not isinstance(x,str) or not x for x in values):raise ValueError('unsupported facet')
  envelope={'record_id':record_id,'kind':kind,'cabinet':cabinet,'title':title,'payload':payload,'source_ids':source_ids,'facets':facets,'links':links,'epistemic':epistemic,'verification':verification,'valid_from':valid_from,'event_at':event_at,'observed_at':observed_at,'scope':scope,'synthetic':synthetic}
  input_hash=digest(canonical(envelope));raw=canonical(payload)
  if len(raw)>2_000_000:raise ValueError('bounded prototype payload')
  with self.connect() as c:
   c.execute('BEGIN IMMEDIATE')
   if not self._source_allowed(c,source_ids,scope,'store'):raise ValueError('storage permission unavailable')
   if observation_key:
    old=c.execute('SELECT * FROM observations WHERE key=?',(observation_key,)).fetchone()
    if old:
     if old['input_hash']!=input_hash:raise ValueError('idempotency key collision')
     return {'record_id':old['record_id'],'version':old['version'],'duplicate':True}
   old=c.execute('SELECT * FROM records WHERE id=?',(record_id,)).fetchone();current=old['current_version'] if old else 0
   if type(expected_version) is not int or expected_version!=current:raise ValueError('concurrent or stale version; re-read before update')
   if old and (old['kind']!=kind or old['cabinet']!=cabinet):raise ValueError('authority/type cannot be silently changed')
   if kind=='forecast' and current:raise ValueError('authentic forecast is immutable; issue a separately identified forecast')
   if old and observed_at:
    prev=c.execute('SELECT observed_at FROM versions WHERE record_id=? AND version=?',(record_id,current)).fetchone()[0]
    if prev and observed_at<prev:raise ValueError('stale observation cannot overwrite new information')
    if prev and observed_at==prev and kind=='game':
     prior=json.loads(self._raw(c,record_id,current,c.execute('SELECT sha256 FROM versions WHERE record_id=? AND version=?',(record_id,current)).fetchone()[0]))
     if any(prior.get(k)!=payload.get(k) for k in ['home_id','away_id','home_score','away_score','completed']):raise ValueError('same-time conflicting game claim requires separate review; canonical state preserved')
   if kind=='game':
    for entity in (payload['home_id'],payload['away_id']):
     identity=c.execute("SELECT v.* FROM records r JOIN versions v ON v.record_id=r.id AND v.version=r.current_version WHERE r.id=? AND r.kind='identity'",(entity,)).fetchone()
     if not identity or identity['verification'] not in {'registered','verified'}:raise ValueError('unverified team identity')
     obj=json.loads(self._raw(c,entity,identity['version'],identity['sha256']))
     if obj.get('entity_kind') not in {'program','team'}:raise ValueError('identity is not a football team/program')
   if kind=='ranking_release':
    for entity in payload['ordered_teams']:
     identity=c.execute("SELECT v.* FROM records r JOIN versions v ON v.record_id=r.id AND v.version=r.current_version WHERE r.id=? AND r.kind='identity'",(entity,)).fetchone()
     if not identity or identity['verification'] not in {'registered','verified'}:raise ValueError('unverified ranking identity')
     obj=json.loads(self._raw(c,entity,identity['version'],identity['sha256']))
     if obj.get('entity_kind') not in {'program','team'}:raise ValueError('ranking identity is not a football team/program')
   for edge in links:
    if set(edge)!={'predicate','target','version','dependency'} or edge['predicate'] not in PREDICATES or type(edge['version']) is not int or type(edge['dependency']) is not bool:raise ValueError('version-pinned relationship required')
    if edge['target']==record_id and edge['dependency']:raise ValueError('self-dependent record refused')
    if not c.execute('SELECT 1 FROM versions WHERE record_id=? AND version=?',(edge['target'],edge['version'])).fetchone():raise ValueError('unresolved relation target')
   h=self._stage(raw);version=current+1;known=now()
   c.execute('INSERT OR IGNORE INTO records VALUES(?,?,?,0)',(record_id,kind,cabinet))
   c.execute('INSERT INTO versions VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)',(record_id,version,title,h,epistemic,verification,scope,int(synthetic),known,valid_from,event_at,observed_at,canonical(source_ids).decode()))
   c.execute('INSERT INTO locations VALUES(?,?,?,?)',(record_id,version,'file',h+'.json'))
   merged={k:set(v) for k,v in facets.items()};merged.setdefault('information_type',set()).add(kind);merged.setdefault('source',set()).update(source_ids)
   for k,values in merged.items():
    for value in values:c.execute('INSERT INTO facets VALUES(?,?,?,?)',(record_id,version,k,value))
   for edge in links:c.execute('INSERT INTO edges VALUES(?,?,?,?,?,?)',(record_id,version,edge['predicate'],edge['target'],edge['version'],int(edge['dependency'])))
   c.execute('INSERT INTO search VALUES(?,?,?,?)',(record_id,version,title,raw.decode()))
   c.execute('UPDATE records SET current_version=? WHERE id=?',(version,record_id))
   c.execute('INSERT INTO outbox(topic,record_id,version,at,payload) VALUES(?,?,?,?,?)',('record.accepted',record_id,version,known,canonical({'cabinet':cabinet,'kind':kind,'sha256':h}).decode()))
   if observation_key:c.execute('INSERT INTO observations VALUES(?,?,?,?)',(observation_key,input_hash,record_id,version))
   if fail_before_commit:raise RuntimeError('controlled interruption before atomic catalog commit')
   c.commit();return {'record_id':record_id,'version':version,'sha256':h,'known_at':known,'duplicate':False}
 def _version(self,c,rid,version=None,as_of=None):
  if version is not None:
   row=c.execute('SELECT * FROM versions WHERE record_id=? AND version=?',(rid,version)).fetchone()
   return None if row and as_of and row['known_at']>timestamp(as_of) else row
  if as_of is not None:return c.execute('SELECT * FROM versions WHERE record_id=? AND known_at<=? ORDER BY version DESC LIMIT 1',(rid,timestamp(as_of))).fetchone()
  return c.execute('SELECT v.* FROM versions v JOIN records r ON r.id=v.record_id AND r.current_version=v.version WHERE r.id=?',(rid,)).fetchone()
 def _raw(self,c,rid,version,h):
  loc=c.execute('SELECT * FROM locations WHERE record_id=? AND version=?',(rid,version)).fetchone()
  if loc['backend']=='sqlite':
   row=c.execute('SELECT payload FROM blobs WHERE sha256=?',(h,)).fetchone();raw=bytes(row[0]) if row else b''
  elif loc['backend']=='file' and loc['locator']==h+'.json':raw=(self.objects/loc['locator']).read_bytes()
  else:raise ValueError('unsupported logical location')
  if digest(raw)!=h:raise ValueError('payload corruption; do not publish or silently fall back')
  return raw
 def resolve(self,record_id,version=None,audience='internal',as_of=None):
  if audience not in {'internal','research','public'}:raise ValueError('unsupported audience')
  with self.connect() as c:
   v=self._version(c,record_id,version,as_of)
   if not v:return {'available':False,'reason':'not_found_or_not_known_at_cutoff','record_id':record_id}
   if not self._allowed(c,record_id,v['version'],audience):return {'available':False,'reason':'withheld_by_current_policy','record_id':record_id}
   r=c.execute('SELECT * FROM records WHERE id=?',(record_id,)).fetchone();raw=self._raw(c,record_id,v['version'],v['sha256'])
   facets={}
   for f in c.execute('SELECT facet,value FROM facets WHERE record_id=? AND version=? ORDER BY facet,value',(record_id,v['version'])):facets.setdefault(f[0],[]).append(f[1])
   stale=[]
   for e in c.execute('SELECT * FROM edges WHERE record_id=? AND version=? AND dependency=1',(record_id,v['version'])):
    current=c.execute('SELECT current_version FROM records WHERE id=?',(e['target'],)).fetchone()[0]
    if current!=e['target_version']:stale.append({'record_id':e['target'],'pinned_version':e['target_version'],'current_version':current})
   return {'available':True,'record_id':record_id,'version':v['version'],'kind':r['kind'],'cabinet':r['cabinet'],'title':v['title'],'sha256':v['sha256'],'epistemic':v['epistemic'],'verification':v['verification'],'synthetic':bool(v['synthetic']),'known_at':v['known_at'],'valid_from':v['valid_from'],'event_at':v['event_at'],'observed_at':v['observed_at'],'facets':facets,'payload':json.loads(raw),'stale_dependencies':stale,'logical_locator':f"cfa://record/{record_id}@{v['version']}"}
 def query(self,filters=None,text='',audience='internal',as_of=None,limit=100):
  if not 1<=limit<=1000 or len(text)>200:raise ValueError('bounded query required')
  filters=filters or {}
  if any(not isinstance(v,list) or not v for v in filters.values()):raise ValueError('nonempty facet value lists required')
  with self.connect() as c:
   c.execute('BEGIN')
   generation=c.execute('SELECT coalesce(max(seq),0) FROM outbox').fetchone()[0]
   predicates=[];params=[]
   if as_of is None:predicates.append('v.version=r.current_version')
   else:
    predicates.append('v.known_at<=? AND v.version=(SELECT max(v2.version) FROM versions v2 WHERE v2.record_id=v.record_id AND v2.known_at<=?)');params.extend([timestamp(as_of),timestamp(as_of)])
   if text:
    predicates.append('(v.record_id,v.version) IN (SELECT record_id,CAST(version AS INTEGER) FROM search WHERE search MATCH ?)');params.append(text)
   for facet,values in filters.items():
    predicates.append('EXISTS(SELECT 1 FROM facets f WHERE f.record_id=v.record_id AND f.version=v.version AND f.facet=? AND f.value IN ('+','.join('?' for _ in values)+'))');params.extend([facet,*values])
   sql='SELECT v.record_id,v.version FROM versions v JOIN records r ON r.id=v.record_id WHERE '+' AND '.join(predicates)+' ORDER BY v.record_id'
   candidates=[(v[0],v[1]) for v in c.execute(sql,params) if self._allowed(c,v[0],v[1],audience)]

  results=[]
  for rid,version in candidates[:limit]:
   item=self.resolve(rid,version,audience,as_of)
   if item['available']:results.append(item)
  return {'records':results,'returned':len(results),'truncated':len(candidates)>limit,'audience':audience,'as_of':as_of,'catalog_schema':'cfa-catalog/1','catalog_generation':generation}
 def relocate(self,record_id,version,backend):
  if backend not in {'file','sqlite'}:raise ValueError('unsupported storage adapter')
  with self.connect() as c:
   c.execute('BEGIN IMMEDIATE');v=self._version(c,record_id,version)
   if not v:raise ValueError('unknown version')
   raw=self._raw(c,record_id,version,v['sha256'])
   if backend=='sqlite':c.execute('INSERT OR IGNORE INTO blobs VALUES(?,?)',(v['sha256'],raw));locator=v['sha256']
   else:locator=self._stage(raw)+'.json'
   c.execute('UPDATE locations SET backend=?,locator=? WHERE record_id=? AND version=?',(backend,locator,record_id,version));c.commit()
  return {'record_id':record_id,'version':version,'sha256':v['sha256'],'backend':backend}
 def revoke_source(self,source_id,reason):
  if not reason:raise ValueError('revocation evidence/reason required')
  with self.connect() as c:
   c.execute('BEGIN IMMEDIATE');r=c.execute('UPDATE sources SET revoked=1 WHERE id=?',(source_id,))
   if r.rowcount!=1:raise ValueError('unknown source')
   t=now();c.execute('INSERT INTO control(record_id,action,at,reason) VALUES(?,?,?,?)',(source_id,'source_revoked',t,reason));c.execute('INSERT INTO outbox(topic,record_id,version,at,payload) VALUES(?,?,?,?,?)',('rights.changed',source_id,None,t,canonical({'reason':reason}).decode()));c.commit()
 def withdraw(self,record_id,reason):
  if not reason:raise ValueError('reason required')
  with self.connect() as c:
   if not c.execute('SELECT 1 FROM records WHERE id=?',(record_id,)).fetchone():raise ValueError('unknown record')
   c.execute('INSERT INTO control(record_id,action,at,reason) VALUES(?,?,?,?)',(record_id,'withdraw',now(),reason))
 def bundle(self,page,school=None,season=None,audience='internal'):
  contracts={'Home':{'game','ranking_release','coach_appointment','forecast'},'Rankings':{'ranking_release','championship','statistics'},'Teams':{'identity','game','statistics','player_roster','transfer','coach_appointment','forecast','professional_outcome'},'Playoffs':{'competition','ranking_release','game','forecast'},'Research':{'study','finding','historical_record','scheme','media_reference','evidence','methodology'}}
  if page not in contracts:raise ValueError('unknown application destination')
  filters={'information_type':sorted(contracts[page])}
  if school and page=='Research':filters['school']=[school]
  if season:filters['season']=[str(season)]
  result=self.query(filters,audience=audience)
  if school and page in {'Home','Teams','Playoffs'}:
   result['records']=[r for r in result['records'] if r['kind'] in {'ranking_release','championship','competition'} or school in r['facets'].get('school',[])]
   result['returned']=len(result['records'])
  result['school_identity']=self.resolve(school,audience=audience) if school else None
  result.update({'page':page,'retrieval_contract':'cfa-page/1','school':school,'season':season,'prediction_methodology_changed':False})
  # One centrally shared selector. Completed records cannot be mistaken for upcoming schedules.
  games=[r for r in result['records'] if r['kind']=='game' and r['payload'].get('completed') is False and r['payload'].get('status') not in {'canceled','cancelled'} and r['payload'].get('canceled') is not True]
  def schedule_key(r):
   p=r['payload'];order=p.get('schedule_order');kickoff=p.get('start_date') or p.get('kickoff_at')
   if type(order) is int:return (0,order,r['record_id'])
   return (1 if kickoff else 2,timestamp(kickoff) if kickoff else '',r['record_id'])
  games.sort(key=schedule_key)
  result['next_game']=games[0] if games else None
  result['facts_ahead_of_analytics']=any(r['stale_dependencies'] for r in result['records'] if r['cabinet'] in {'AN','ST','RS'})
  return result
