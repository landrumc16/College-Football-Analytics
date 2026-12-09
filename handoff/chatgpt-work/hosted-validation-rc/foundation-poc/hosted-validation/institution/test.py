import tempfile,sqlite3,json,time,hashlib,importlib.util
from pathlib import Path
from identities import Identities
start=time.perf_counter();checks=[]
def check(n,v):assert v,n;checks.append(n)
def reject(n,fn):
 try:fn()
 except (ValueError,sqlite3.IntegrityError):checks.append(n);return
 raise AssertionError(n)
with tempfile.TemporaryDirectory() as d:
 ids=Identities(Path(d)/'identities.sqlite')
 proof=ids.proof({'url':'fixture:athletic-record','sha256':'0'*64,'retention_allowed':True,'publish_allowed':False,'synthetic':True})
 for ident,kind,label in [('player:synthetic:1','player','Alex Same'),('player:synthetic:2','player','Alex Same'),('team:synthetic:a','team','School A'),('team:synthetic:b','team','School B')]:ids.add(ident,kind,label)
 ids.alias('Alex Same','player:synthetic:1',proof);ids.alias('Alex Same','player:synthetic:2',proof);check('duplicate names are ambiguous',ids.resolve('ALEX SAME')['outcome']=='ambiguous')
 ids.bind('fixture','123','2026','player:synthetic:1',proof)
 reject('provider identity collision rejected',lambda:ids.bind('fixture','123','2026','player:synthetic:2',proof))
 ids.bind('fixture','123','2027','player:synthetic:2',proof);check('season-scoped unstable keys kept separate',ids.db.execute('SELECT count(*) FROM provider_key').fetchone()[0]==2)
 check('retained-only evidence never republished',ids.public_entity('player:synthetic:1')==[])
 reject('unauthorized retention rejected',lambda:ids.proof({'url':'https://example.invalid','sha256':'0'*64,'retention_allowed':False,'publish_allowed':False,'synthetic':True}))
 reject('string false cannot grant republication',lambda:ids.proof({'url':'fixture:x','sha256':'0'*64,'retention_allowed':True,'publish_allowed':'false','synthetic':True}))
 reject('empty provider scope rejected',lambda:ids.bind('fixture','key','','player:synthetic:1',proof))
 reject('unregistered provenance rejected',lambda:ids.bind('fixture','x','all','player:synthetic:1','missing'))
 ids.relation('player:synthetic:1','team:synthetic:a','played_for','2025-08-01','2026-01-01',proof);ids.relation('player:synthetic:1','team:synthetic:b','played_for',None,None,proof)
 check('transfers preserve both universities',ids.db.execute('SELECT count(*) FROM relation').fetchone()[0]==2)
 check('unknown relationship dates stay null',ids.db.execute('SELECT count(*) FROM relation WHERE start IS NULL AND end IS NULL').fetchone()[0]==1)
 reject('unsupported departure motivation rejected',lambda:ids.relation('player:synthetic:1','team:synthetic:a','left_for_nil',None,None,proof))
 reject('reversed time interval rejected',lambda:ids.relation('player:synthetic:1','team:synthetic:a','played_for','2027-01-01','2026-01-01',proof))
 reject('unknown team foreign key rejected',lambda:ids.relation('player:synthetic:1','team:missing','played_for',None,None,proof))
 ids.db.rollback();reject('canonical rekey rejected',lambda:ids.db.execute("UPDATE entity SET id='player:new' WHERE id='player:synthetic:1'"));ids.db.rollback()
 # Reuse accepted P5 schema and department names. This tests durable registry compatibility, not new research findings.
 root=Path(__file__).resolve().parents[2];spec=importlib.util.spec_from_file_location('p5',root/'experiments/p5/run.py');p5=importlib.util.module_from_spec(spec);spec.loader.exec_module(p5)
 db=sqlite3.connect(Path(d)/'research.sqlite');db.executescript(p5.SCHEMA)
 for i,name in enumerate(p5.DEPARTMENTS,1):db.execute('INSERT INTO department VALUES(?,?)',(i,name))
 db.execute('INSERT INTO evidence VALUES(?,?,?,?,?)',('fixture','fixture://retained','0'*64,'controlled synthetic only','synthetic'))
 for i in range(1,8):db.execute('INSERT INTO study VALUES(?,?,?,?,?,?,?)',(f'study:{i}',i,f'Fixture question {i}','controlled protocol test','a'*64,'fixture','deterministic automation'))
 db.commit();check('seven responsibilities share existing registry',db.execute('SELECT count(*) FROM study').fetchone()[0]==7)
 reject('registered protocol immutable',lambda:db.execute("UPDATE study SET question='changed' WHERE id='study:1'"));db.rollback()
 check('research state isolated from facts store',db.execute('PRAGMA database_list').fetchone()[2]!=ids.db.execute('PRAGMA database_list').fetchone()[2])
 receipt={'status':'Passed bounded contracts','checks':checks,'count':len(checks),'wall_seconds':time.perf_counter()-start,'data':'entirely fictional player fixtures; no real source acquisition','capability_limit':'No nationwide player crosswalk, development attribution or completed new research study demonstrated','reuse':'experiments/p5/run.py SCHEMA and seven department constants','source_sha256':hashlib.sha256(Path(__file__).with_name('identities.py').read_bytes()).hexdigest()}
 Path(__file__).with_name('Institution-Receipt.json').write_text(json.dumps(receipt,indent=2));print(json.dumps(receipt))
