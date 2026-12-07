"""Append-only canonical identity evidence. No fuzzy merge or player motivation inference."""
import hashlib,json,re,sqlite3
from datetime import date

def dump(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False)
class Identities:
 def __init__(self,path):
  self.db=sqlite3.connect(path);self.db.execute('PRAGMA foreign_keys=ON');self.db.executescript('''
CREATE TABLE IF NOT EXISTS entity(id TEXT PRIMARY KEY,kind TEXT CHECK(kind IN ('team','player','game')),label TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS provider_key(provider TEXT,key TEXT,scope TEXT,entity TEXT REFERENCES entity(id),evidence TEXT,PRIMARY KEY(provider,key,scope));
CREATE TABLE IF NOT EXISTS alias(name TEXT,entity TEXT REFERENCES entity(id),evidence TEXT,PRIMARY KEY(name,entity));
CREATE TABLE IF NOT EXISTS evidence(id TEXT PRIMARY KEY,payload TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS relation(id TEXT PRIMARY KEY,subject TEXT REFERENCES entity(id),object TEXT REFERENCES entity(id),kind TEXT,start TEXT,end TEXT,evidence TEXT REFERENCES evidence(id));
CREATE TRIGGER IF NOT EXISTS entity_no_update BEFORE UPDATE ON entity BEGIN SELECT RAISE(ABORT,'explicit reviewed identity migration required');END;
CREATE TRIGGER IF NOT EXISTS relation_no_update BEFORE UPDATE ON relation BEGIN SELECT RAISE(ABORT,'append corrected evidence; no silent rewrite');END;
''')
 def proof(self,payload):
  if set(payload)!={'url','sha256','retention_allowed','publish_allowed','synthetic'} or any(type(payload[k]) is not bool for k in ['retention_allowed','publish_allowed','synthetic']) or payload['retention_allowed'] is not True or not re.fullmatch('[0-9a-f]{64}',payload['sha256']):raise ValueError('retention evidence required')
  if not payload['synthetic'] and not payload['url'].startswith('https://'):raise ValueError('source provenance')
  h=hashlib.sha256(dump(payload).encode()).hexdigest();self.db.execute('INSERT OR IGNORE INTO evidence VALUES(?,?)',(h,dump(payload)));self.db.commit();return h
 def add(self,ident,kind,label):
  if not re.fullmatch(r'(team|player|game):[A-Za-z0-9:_-]+',ident) or not ident.startswith(kind+':') or not label:raise ValueError('canonical identity')
  self.db.execute('INSERT INTO entity VALUES(?,?,?)',(ident,kind,label));self.db.commit()
 def bind(self,provider,key,scope,entity,evidence):
  if any(not isinstance(v,str) or not v.strip() for v in [provider,key,scope]):raise ValueError('explicit provider key and scope required')
  if not self.db.execute('SELECT 1 FROM evidence WHERE id=?',(evidence,)).fetchone():raise ValueError('unregistered provenance')
  self.db.execute('INSERT INTO provider_key VALUES(?,?,?,?,?)',(provider,key,scope,entity,evidence));self.db.commit()
 def alias(self,name,entity,evidence):
  if not self.db.execute('SELECT 1 FROM evidence WHERE id=?',(evidence,)).fetchone():raise ValueError('unregistered provenance')
  self.db.execute('INSERT INTO alias VALUES(?,?,?)',(name.casefold().strip(),entity,evidence));self.db.commit()
 def resolve(self,name):
  matches=[x[0] for x in self.db.execute('SELECT entity FROM alias WHERE name=?',(name.casefold().strip(),))]
  return {'outcome':'exact_alias' if len(matches)==1 else 'ambiguous' if matches else 'unmatched','candidates':sorted(matches)}
 def relation(self,subject,obj,kind,start,end,evidence):
  if kind not in ('enrolled_at','played_for','coached_by','scheduled_against'):raise ValueError('unsupported relationship')
  if not self.db.execute('SELECT 1 FROM evidence WHERE id=?',(evidence,)).fetchone():raise ValueError('unknown evidence')
  if start is not None:date.fromisoformat(start)
  if end is not None:date.fromisoformat(end)
  if start and end and end<start:raise ValueError('reversed interval')
  payload=[subject,obj,kind,start,end,evidence];ident=hashlib.sha256(dump(payload).encode()).hexdigest();self.db.execute('INSERT OR IGNORE INTO relation VALUES(?,?,?,?,?,?,?)',(ident,*payload));self.db.commit();return ident
 def public_entity(self,entity):
  rows=self.db.execute('SELECT p.provider,p.key,p.scope,e.payload FROM provider_key p JOIN evidence e ON e.id=p.evidence WHERE p.entity=?',(entity,)).fetchall()
  return [{'provider':p,'key':k,'scope':s} for p,k,s,e in rows if json.loads(e)['publish_allowed']]
