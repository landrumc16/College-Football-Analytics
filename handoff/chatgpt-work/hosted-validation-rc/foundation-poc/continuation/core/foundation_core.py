"""Reusable nonproduction domain core. Standard library + unchanged retained validators.
No networking; source observations must be supplied by an authorized caller.
"""
from __future__ import annotations
import copy,hashlib,json,math,os,sqlite3,sys,tempfile,uuid
from datetime import datetime,timezone,timedelta
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'upstream/src'))
from cfb_analytics.rapid_results import transition
from cfb_analytics.v5_fast_updates import _payload,_timestamp

def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def digest(value):return hashlib.sha256(canonical(value)).hexdigest()
def utc(value):
 d=datetime.fromisoformat(value.replace('Z','+00:00'))
 if d.tzinfo is None:raise ValueError('timezone required')
 return d.astimezone(timezone.utc)

class FoundationStore:
 def __init__(self,path,object_dir=None,allowed_sources=None):
  self.path=Path(path);self.path.parent.mkdir(parents=True,exist_ok=True)
  self.object_dir=Path(object_dir or self.path.parent/'objects');self.object_dir.mkdir(parents=True,exist_ok=True)
  self.allowed_sources=dict(allowed_sources or {})
  with self.connect() as c:c.executescript('''PRAGMA journal_mode=WAL;PRAGMA synchronous=FULL;
CREATE TABLE IF NOT EXISTS seasons(id INTEGER PRIMARY KEY,manifest TEXT);
CREATE TABLE IF NOT EXISTS teams(id TEXT PRIMARY KEY,names TEXT);
CREATE TABLE IF NOT EXISTS games(id TEXT PRIMARY KEY,season INTEGER,identity TEXT,state TEXT);
CREATE TABLE IF NOT EXISTS releases(id TEXT PRIMARY KEY,season INTEGER,edition INTEGER,observed TEXT,published TEXT,payload TEXT);
CREATE TABLE IF NOT EXISTS observations(hash TEXT PRIMARY KEY,outcome TEXT,payload TEXT);
CREATE TABLE IF NOT EXISTS batches(id TEXT PRIMARY KEY,input_hash TEXT,outcome TEXT,result TEXT);
CREATE TABLE IF NOT EXISTS facts(revision INTEGER PRIMARY KEY,hash TEXT,payload TEXT,manifest TEXT);
CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY,input_hash TEXT,payload TEXT,status TEXT,attempts INTEGER,lease_until TEXT,claim TEXT,result TEXT);
CREATE TABLE IF NOT EXISTS analytics(revision INTEGER,model TEXT,payload TEXT,hash TEXT,PRIMARY KEY(revision,model));
CREATE TABLE IF NOT EXISTS generations(id INTEGER PRIMARY KEY,manifest TEXT);
CREATE TABLE IF NOT EXISTS pointers(name TEXT PRIMARY KEY,revision INTEGER);
''')
 def connect(self):
  c=sqlite3.connect(self.path,timeout=20,isolation_level=None);c.execute('PRAGMA busy_timeout=20000');return c
 def _season(self,c,season):
  r=c.execute('SELECT manifest FROM seasons WHERE id=?',(season,)).fetchone()
  if not r:raise ValueError('unregistered season')
  return json.loads(r[0])
 def register_season(self,manifest):
  m=copy.deepcopy(manifest)
  required={'season','membership','rules_version','methodology_version','prior_version','phases','baseline_due_utc','playoff_size'}
  if set(m)!=required or type(m['season']) is not int or not m['membership'] or len(set(m['membership']))!=len(m['membership']):raise ValueError('invalid season manifest')
  if not m['rules_version'] or not m['methodology_version'] or type(m['playoff_size']) is not int or m['playoff_size']<1:raise ValueError('missing versioned season rules')
  phases=sorted(m['phases'],key=lambda p:utc(p['from']))
  for i,p in enumerate(phases):
   if set(p)!={'name','from','until'} or not p['name'] or utc(p['from'])>=utc(p['until']):raise ValueError('invalid phase')
   if i and utc(phases[i-1]['until'])!=utc(p['from']):raise ValueError('phase gap or overlap')
  with self.connect() as c:
   old=c.execute('SELECT manifest FROM seasons WHERE id=?',(m['season'],)).fetchone()
   if old and json.loads(old[0])!=m:raise ValueError('season manifest immutable; explicit migration needed')
   c.execute('INSERT OR IGNORE INTO seasons VALUES(?,?)',(m['season'],canonical(m).decode()))
 def register_team(self,team_id,names,season):
  if not team_id or not isinstance(names,list) or not names or any(not isinstance(n,str) or not n.strip() for n in names):raise ValueError('invalid team identity')
  with self.connect() as c:
   m=self._season(c,season)
   if team_id not in m['membership']:raise ValueError('team absent from season membership')
   for ident,aliases in c.execute('SELECT id,names FROM teams'):
    if ident!=team_id and set(x.casefold() for x in names)&set(x.casefold() for x in json.loads(aliases)):raise ValueError('ambiguous alias')
   old=c.execute('SELECT names FROM teams WHERE id=?',(team_id,)).fetchone()
   if old and json.loads(old[0])!=names:raise ValueError('identity aliases immutable; explicit migration needed')
   c.execute('INSERT OR IGNORE INTO teams VALUES(?,?)',(team_id,canonical(names).decode()))
 def resolve_team(self,name,season):
  with self.connect() as c:
   m=self._season(c,season);matches=[i for i,n in c.execute('SELECT id,names FROM teams') if i in m['membership'] and name.casefold() in {x.casefold() for x in json.loads(n)}]
  if len(matches)!=1:raise ValueError('unknown or ambiguous team alias')
  return matches[0]
 def register_game(self,game):
  g=copy.deepcopy(game)
  if set(g)!={'game_id','season','home','away','start_date','competition'} or g['competition'] not in ('regular','conference_championship','bowl','cfp'):raise ValueError('invalid game contract')
  if g['home']==g['away']:raise ValueError('same team')
  with self.connect() as c:
   m=self._season(c,g['season'])
   for t in [g['home'],g['away']]:
    if t not in m['membership'] or not c.execute('SELECT 1 FROM teams WHERE id=?',(t,)).fetchone():raise ValueError('unverified team identity')
   when=utc(g['start_date'])
   if not any(utc(p['from'])<=when<utc(p['until']) for p in m['phases']):raise ValueError('kickoff outside football season')
   old=c.execute('SELECT identity FROM games WHERE id=?',(g['game_id'],)).fetchone()
   if old and json.loads(old[0])!=g:raise ValueError('game identity immutable; explicit schedule revision needed')
   c.execute('INSERT OR IGNORE INTO games VALUES(?,?,?,NULL)',(g['game_id'],g['season'],canonical(g).decode()))
 def phase(self,season,at):
  with self.connect() as c:m=self._season(c,season)
  hits=[p['name'] for p in m['phases'] if utc(p['from'])<=utc(at)<utc(p['until'])]
  if len(hits)!=1:raise ValueError('no unique season phase')
  return hits[0]
 def _object(self,value):
  b=canonical(value);h=hashlib.sha256(b).hexdigest();p=self.object_dir/f'{h}.json'
  if p.exists():
   if p.read_bytes()!=b:raise ValueError('content-addressed object corrupted')
  else:
   fd,tmp=tempfile.mkstemp(dir=self.object_dir)
   try:
    with os.fdopen(fd,'wb') as f:f.write(b);f.flush();os.fsync(f.fileno())
    os.replace(tmp,p)
   finally:
    if os.path.exists(tmp):os.unlink(tmp)
  return {'path':'objects/'+p.name,'sha256':h}
 def _accept(self,c,row):
  if row.get('source') not in self.allowed_sources:raise ValueError('unauthorized source')
  observed=_timestamp(row.get('observed_at'));published=_timestamp(row.get('published_at'))
  if published>observed:raise ValueError('publication after observation')
  kind=row.get('kind');season=row.get('season')
  if type(season) is not int:raise ValueError('explicit integer football season required')
  m=self._season(c,season)
  if kind=='game_final':
   if set(row)!={'kind','season','game_id','home','away','home_score','away_score','source','observed_at','published_at','status','authoritative'} or type(row['authoritative']) is not bool:raise ValueError('invalid game observation fields')
   g=c.execute('SELECT identity,state FROM games WHERE id=?',(row.get('game_id'),)).fetchone()
   if not g or json.loads(g[0])['season']!=season:raise ValueError('unverified game identity')
   identity=json.loads(g[0]);old=json.loads(g[1]) if g[1] else None;prior=old['events'][0] if old else None
   if prior:
    po=_timestamp(prior['observed_at']);pp=_timestamp(old['history'][-1]['observation']['published_at'])
    if observed<po or published<pp:return 'superseded'
    if observed==po and (row['home_score'],row['away_score'])!=(prior['home_score'],prior['away_score']):return 'quarantined'
    if not row['authoritative'] and (row['home_score'],row['away_score'])!=(prior['home_score'],prior['away_score']):return 'quarantined'
   payload={k:v for k,v in row.items() if k not in ('season','authoritative')}
   nxt=transition(old,payload,[dict(identity,completed=False)],self.allowed_sources,authoritative=row['authoritative'])
   c.execute('UPDATE games SET state=? WHERE id=?',(canonical(nxt).decode(),row['game_id']))
  elif kind in ('ap_top25','coaches_top25','cfp_top25','cfp_selection'):
   if set(row)!={'kind','season','edition','source','observed_at','published_at','teams'} or type(row['edition']) is not int or row['edition']<0:raise ValueError('invalid release fields')
   if kind=='cfp_selection' and self.allowed_sources[row['source']]!='official_selection':raise ValueError('official selection authority required')
   teams=row['teams'];size=m['playoff_size'] if kind=='cfp_selection' else 25
   if not isinstance(teams,list) or len(teams)!=size or len(set(teams))!=size or any(t not in m['membership'] or not c.execute('SELECT 1 FROM teams WHERE id=?',(t,)).fetchone() for t in teams):raise ValueError('incomplete or unknown release identities')
   if kind!='cfp_selection':_payload({'kind':kind,'season':season,'week':row['edition'],'rankings':[{'rank':i+1,'team':t} for i,t in enumerate(teams)]})
   key=f'{season}:{kind}';old=c.execute('SELECT edition,observed,published,payload FROM releases WHERE id=?',(key,)).fetchone()
   if old:
    if row['edition']<old[0] or observed<utc(old[1]) or published<utc(old[2]):return 'superseded'
    if row['edition']==old[0] and teams!=json.loads(old[3])['teams']:return 'quarantined'
   c.execute('INSERT OR REPLACE INTO releases VALUES(?,?,?,?,?,?)',(key,season,row['edition'],row['observed_at'],row['published_at'],canonical(row).decode()))
  else:raise ValueError('unsupported fact domain')
  return 'accepted'
 def ingest_batch(self,batch_id,observations):
  if not batch_id or not isinstance(observations,list) or not observations:raise ValueError('empty batch')
  content=digest(observations)
  with self.connect() as c:
   c.execute('BEGIN IMMEDIATE');old=c.execute('SELECT input_hash,outcome,result FROM batches WHERE id=?',(batch_id,)).fetchone()
   if old:
    if old[0]!=content:raise ValueError('batch id reused with different bytes')
    return dict(json.loads(old[2]),redelivery=True)
   outcomes=[]
   for row in observations:
    h=digest(row);prior=c.execute('SELECT outcome FROM observations WHERE hash=?',(h,)).fetchone()
    if prior:outcomes.append('duplicate');continue
    c.execute('SAVEPOINT observation')
    try:result=self._accept(c,row);c.execute('RELEASE observation')
    except (ValueError,KeyError,TypeError) as e:
     c.execute('ROLLBACK TO observation');c.execute('RELEASE observation');result='rejected:'+str(e)
    c.execute('INSERT INTO observations VALUES(?,?,?)',(h,result,canonical(row).decode()));outcomes.append(result)
   terminal='succeeded' if 'accepted' in outcomes else 'superseded' if all(x in ('duplicate','superseded') for x in outcomes) else 'rejected'
   r={'batch_id':batch_id,'outcome':terminal,'observations':outcomes,'redelivery':False}
   c.execute('INSERT INTO batches VALUES(?,?,?,?)',(batch_id,content,terminal,canonical(r).decode()));c.commit();return r
 def publish_facts(self,season=None,at=None):
  with self.connect() as c:
   c.execute('BEGIN IMMEDIATE')
   seasons=[x[0] for x in c.execute('SELECT id FROM seasons ORDER BY id')]
   if season is None:
    if len(seasons)!=1:raise ValueError('explicit football season required')
    season=seasons[0]
   m=self._season(c,season)
   games=[]
   for identity,state in c.execute('SELECT identity,state FROM games WHERE season=? ORDER BY id',(season,)):
    g=json.loads(identity)
    if state:g.update(json.loads(state)['events'][0])
    else:g.update(status='scheduled',home_score=None,away_score=None)
    games.append(g)
   releases=[json.loads(x[0]) for x in c.execute('SELECT payload FROM releases WHERE season=? ORDER BY id',(season,))]
   official=next((r['teams'] for r in releases if r['kind']=='cfp_selection'),[])
   phase=self.phase(season,at) if at else None
   facts={'schema':'canonical-facts/1','season':season,'phase':phase,'rules_version':m['rules_version'],'methodology_version':m['methodology_version'],'games':games,'releases':releases,'official_field':official}
   artifact=self._object(facts);prior=c.execute('SELECT revision,manifest FROM facts WHERE hash=? ORDER BY revision DESC',(artifact['sha256'],)).fetchone()
   if prior:return json.loads(prior[1])
   rev=c.execute('SELECT coalesce(max(revision),0)+1 FROM facts').fetchone()[0]
   phase=self.phase(season,at) if at else None
   manifest={'schema':'foundation-facts/1','facts_revision':rev,'facts_sha256':artifact['sha256'],'season':season,'phase':phase,'official_field':official,'artifact':artifact,'methodology_version':m['methodology_version']}
   c.execute('INSERT INTO facts VALUES(?,?,?,?)',(rev,artifact['sha256'],canonical(facts).decode(),canonical(manifest).decode()))
   c.execute('INSERT OR REPLACE INTO pointers VALUES(?,?)',(f'facts:{season}',rev));c.commit();return manifest
 def facts_manifest(self,season):
  with self.connect() as c:
   r=c.execute('SELECT manifest FROM facts WHERE revision=(SELECT revision FROM pointers WHERE name=?)',(f'facts:{season}',)).fetchone()
  if not r:raise ValueError('facts not yet published')
  return json.loads(r[0])
 def ensure_baseline(self,day,now,game_window=False,season=None):
  # Baseline watchdog deliberately independent of the event/game window.
  with self.connect() as c:
   if season is None:
    seasons=[x[0] for x in c.execute('SELECT id FROM seasons')]
    if len(seasons)!=1:raise ValueError('explicit football season required')
    season=seasons[0]
   m=self._season(c,season)
  due=utc(day+'T'+m['baseline_due_utc']+'+00:00')
  if utc(now)<due:return {'outcome':'not_due'}
  ident=f'baseline:{season}:{day}';return self.enqueue_job(ident,{'kind':'baseline','season':season,'day':day,'due_at':due.isoformat()})
 def enqueue_job(self,job_id,payload):
  h=digest(payload)
  with self.connect() as c:
   c.execute('BEGIN IMMEDIATE');old=c.execute('SELECT input_hash,status FROM jobs WHERE id=?',(job_id,)).fetchone()
   if old:
    if old[0]!=h:raise ValueError('job id payload collision')
    return {'job_id':job_id,'outcome':old[1],'redelivery':True}
   c.execute('INSERT INTO jobs VALUES(?,?,?,\'queued\',0,NULL,NULL,NULL)',(job_id,h,canonical(payload).decode()));c.commit()
  return {'job_id':job_id,'outcome':'queued','redelivery':False}
 def run_job(self,job_id,handler,now=None):
  now=now or datetime.now(timezone.utc).isoformat();token=uuid.uuid4().hex
  with self.connect() as c:
   c.execute('BEGIN IMMEDIATE');row=c.execute('SELECT payload,status,attempts,lease_until,result FROM jobs WHERE id=?',(job_id,)).fetchone()
   if not row:raise ValueError('unknown job')
   payload,status,attempts,lease,result=row
   if status in ('succeeded','superseded','rejected','dead_letter'):return {'job_id':job_id,'outcome':status,'executed':False,'result':json.loads(result) if result else None}
   if status=='running' and utc(lease)>utc(now):return {'job_id':job_id,'outcome':'running','executed':False}
   if attempts>=3:
    result={'error':'expired claim retry budget exhausted'}
    c.execute('UPDATE jobs SET status=\'dead_letter\',result=?,lease_until=NULL,claim=NULL WHERE id=?',(canonical(result).decode(),job_id));c.commit()
    return {'job_id':job_id,'outcome':'dead_letter','executed':False,'result':result}
   c.execute('UPDATE jobs SET status=\'running\',attempts=?,lease_until=?,claim=? WHERE id=?',(attempts+1,(utc(now)+timedelta(seconds=60)).isoformat(),token,job_id));c.commit()
  try:
   result=handler(json.loads(payload));outcome=result.get('outcome','succeeded')
   if outcome not in ('succeeded','superseded','rejected'):raise ValueError('invalid handler outcome')
  except Exception as e:result={'error':str(e)};outcome='dead_letter' if attempts+1>=3 else 'retryable'
  with self.connect() as c:
   changed=c.execute('UPDATE jobs SET status=?,result=?,lease_until=NULL WHERE id=? AND claim=?',(outcome,canonical(result).decode(),job_id,token)).rowcount
   if changed!=1:raise ValueError('job lease lost; stale worker cannot commit')
  return {'job_id':job_id,'outcome':outcome,'executed':True,'result':result}
 def pin_analytics(self,job_id,model,facts_revision,base_generation=None):
  if model not in ('official','standard','momentum'):raise ValueError('unknown model')
  with self.connect() as c:
   row=c.execute('SELECT payload,hash FROM facts WHERE revision=?',(facts_revision,)).fetchone()
   if not row:raise ValueError('unknown facts revision')
   facts=json.loads(row[0]);m=self._season(c,facts['season'])
   if not m['prior_version']:raise ValueError('approved priors unavailable; facts remain publishable')
   if model!='official' and not c.execute('SELECT 1 FROM analytics WHERE revision=? AND model=\'official\'',(facts_revision,)).fetchone():raise ValueError('base Official dependency incomplete for same facts revision')
  payload={'kind':'analytics','model':model,'facts_revision':facts_revision,'facts_sha256':row[1],'season':facts['season'],'official_field':facts['official_field'],'methodology_version':m['methodology_version'],'prior_version':m['prior_version']}
  self.enqueue_job(job_id,payload);return payload
 def store_analytics(self,pinned,metrics):
  if not isinstance(metrics,dict) or any(type(v) not in (float,int) or not math.isfinite(v) for v in metrics.values()):raise ValueError('invalid analytical numeric payload')
  with self.connect() as c:
   row=c.execute('SELECT hash,payload FROM facts WHERE revision=?',(pinned['facts_revision'],)).fetchone()
   if not row or row[0]!=pinned['facts_sha256'] or json.loads(row[1])['official_field']!=pinned['official_field']:raise ValueError('analytics facts identity mismatch')
   facts=json.loads(row[1]);m=self._season(c,facts['season'])
   if set(pinned)!={'kind','model','facts_revision','facts_sha256','season','official_field','methodology_version','prior_version'} or pinned['kind']!='analytics' or pinned['model'] not in ('official','standard','momentum') or pinned['season']!=facts['season'] or pinned['methodology_version']!=m['methodology_version'] or pinned['prior_version']!=m['prior_version'] or not m['prior_version']:raise ValueError('analytics configuration mismatch')
   if not c.execute('SELECT 1 FROM jobs WHERE input_hash=?',(digest(pinned),)).fetchone():raise ValueError('analytics not registered')
   if pinned['model']!='official' and not c.execute('SELECT 1 FROM analytics WHERE revision=? AND model=\'official\'',(pinned['facts_revision'],)).fetchone():raise ValueError('base Official dependency incomplete')
   payload=dict(pinned,metrics=metrics);h=digest(payload);old=c.execute('SELECT hash FROM analytics WHERE revision=? AND model=?',(pinned['facts_revision'],pinned['model'])).fetchone()
   if old and old[0]!=h:raise ValueError('immutable analytics result changed')
   c.execute('INSERT OR IGNORE INTO analytics VALUES(?,?,?,?)',(pinned['facts_revision'],pinned['model'],canonical(payload).decode(),h));return payload
 def publish_generation(self,model_outputs=None,facts_revision=None,crash=None):
  with self.connect() as c:
   c.execute('BEGIN IMMEDIATE')
   if facts_revision is None:
    revisions={x['facts_revision'] for x in model_outputs or []}
    if len(revisions)!=1:raise ValueError('one explicit facts revision required')
    facts_revision=revisions.pop()
   rows={m:json.loads(p) for m,p in c.execute('SELECT model,payload FROM analytics WHERE revision=?',(facts_revision,))}
   if set(rows)!= {'official','standard','momentum'}:raise ValueError('generation incomplete')
   fact=c.execute('SELECT manifest FROM facts WHERE revision=?',(facts_revision,)).fetchone();fm=json.loads(fact[0])
   for m,p in rows.items():
    if p['model']!=m or p['facts_revision']!=facts_revision or p['facts_sha256']!=fm['facts_sha256'] or p['official_field']!=fm['official_field']:raise ValueError('mixed facts/model generation')
   previous=c.execute('SELECT manifest FROM generations WHERE id=(SELECT revision FROM pointers WHERE name=?)',(f"analytics:{fm['season']}",)).fetchone()
   if previous:
    previous=json.loads(previous[0])
    if previous['facts_revision']>facts_revision:raise ValueError('stale generation cannot replace newer')
    if previous['facts_revision']==facts_revision:return previous
   gen=c.execute('SELECT coalesce(max(id),0)+1 FROM generations').fetchone()[0]
   artifacts={'facts':fm['artifact']}|{m:self._object(p) for m,p in rows.items()}
   manifest={'schema':'foundation-public/1','generation':gen,'facts_revision':facts_revision,'facts_sha256':fm['facts_sha256'],'official_field':fm['official_field'],'artifacts':artifacts,'season':fm['season'],'phase':fm['phase'],'methodology_version':fm['methodology_version']}
   if crash=='before_pointer':raise RuntimeError('controlled interruption before generation pointer')
   c.execute('INSERT INTO generations VALUES(?,?)',(gen,canonical(manifest).decode()));c.execute('INSERT OR REPLACE INTO pointers VALUES(\'analytics\',?)',(gen,));c.execute('INSERT OR REPLACE INTO pointers VALUES(?,?)',(f"analytics:{fm['season']}",gen));c.commit();return manifest
 def readback_manifest(self,season=None):
  key='analytics' if season is None else f'analytics:{season}'
  with self.connect() as c:r=c.execute('SELECT manifest FROM generations WHERE id=(SELECT revision FROM pointers WHERE name=?)',(key,)).fetchone()
  if not r:raise ValueError('no complete analytics generation')
  return json.loads(r[0])
 def status(self,season):
  facts=self.facts_manifest(season)
  try:gen=self.readback_manifest(season);ar=gen['facts_revision'] if gen['season']==season else None
  except ValueError:ar=None
  return {'schema':'foundation-status/1','season':season,'current_facts_revision':facts['facts_revision'],'analytics_facts_revision':ar,'update_pending':ar!=facts['facts_revision']}
 def export_public(self,target,season):
  """Verify and place immutable objects before atomically advancing each read pointer.
  Facts and analytics pointers are deliberately independent; each is self-contained.
  """
  target=Path(target);(target/'objects').mkdir(parents=True,exist_ok=True)
  existing=target/'facts-manifest.json'
  if existing.exists() and json.loads(existing.read_bytes())['season']!=season:raise ValueError('public export directory already belongs to another season')
  with self.connect() as c:
   c.execute('BEGIN')
   row=c.execute('SELECT manifest FROM facts WHERE revision=(SELECT revision FROM pointers WHERE name=?)',(f'facts:{season}',)).fetchone()
   if not row:raise ValueError('facts not yet published')
   fm=json.loads(row[0]);docs={'facts-manifest.json':fm}
   row=c.execute('SELECT manifest FROM generations WHERE id=(SELECT revision FROM pointers WHERE name=?)',(f'analytics:{season}',)).fetchone()
   ar=None
   if row:docs['manifest.json']=json.loads(row[0]);ar=docs['manifest.json']['facts_revision']
   docs['status.json']={'schema':'foundation-status/1','season':season,'current_facts_revision':fm['facts_revision'],'analytics_facts_revision':ar,'update_pending':ar!=fm['facts_revision']}
   c.commit()
  artifacts=[fm['artifact']]
  if 'manifest.json' in docs:artifacts+=list(docs['manifest.json']['artifacts'].values())
  verified={}
  for a in artifacts:
   if Path(a['path']).parts[0]!='objects' or len(Path(a['path']).parts)!=2:raise ValueError('invalid object path')
   b=(self.object_dir/Path(a['path']).name).read_bytes()
   if hashlib.sha256(b).hexdigest()!=a['sha256']:raise ValueError('object corruption blocks export')
   verified[a['path']]=b
  def atomic(path,b):
   fd,tmp=tempfile.mkstemp(dir=path.parent)
   try:
    with os.fdopen(fd,'wb') as f:f.write(b);f.flush();os.fsync(f.fileno())
    os.replace(tmp,path)
   finally:
    if os.path.exists(tmp):os.unlink(tmp)
  for path,b in verified.items():
   p=target/path
   if p.exists() and p.read_bytes()!=b:raise ValueError('public immutable object corrupted')
   if not p.exists():atomic(p,b)
  for filename,value in docs.items():atomic(target/filename,canonical(value))
  return docs
