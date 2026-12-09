"""Bounded reversible SQLite schema transition on the prior 17,266 retained rows.
No new data acquisition or repeat four-format benchmark.
"""
import hashlib,json,pathlib,resource,sqlite3,time
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[1]
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def payloads(c,table):return [json.loads(x[0]) for x in c.execute('select payload from '+table+' order by season,game_id,team')]
def main():
 start=time.perf_counter();src=ROOT/'results/pass_b/storage/10-year/json-export.json';rows=json.loads(src.read_bytes());sourcehash=sha(canon(rows));db=HERE/'schema-migration.sqlite';db.unlink(missing_ok=True);c=sqlite3.connect(db);c.execute('pragma foreign_keys=on');c.execute('create table schema_version(version integer not null)');c.execute('insert into schema_version values(1)');c.execute('create table games_v1(season integer,game_id text,team text,payload text,primary key(season,game_id,team))');c.executemany('insert into games_v1 values(?,?,?,?)',[(r['season'],r['game_id'],r['team'],canon(r).decode()) for r in rows]);c.commit()
 # Failed migration must not leave a half-populated new table or advance version.
 try:
  c.execute('begin');c.execute('create table interrupted_copy as select * from games_v1 limit 100');c.execute('update schema_version set version=2');raise RuntimeError('controlled interruption')
 except RuntimeError:c.rollback()
 assert c.execute("select count(*) from sqlite_master where name='interrupted_copy'").fetchone()[0]==0
 assert c.execute('select version from schema_version').fetchone()[0]==1
 assert sha(canon(payloads(c,'games_v1')))==sourcehash
 c.execute('begin');c.execute('create table seasons(year integer primary key)');c.executemany('insert into seasons values(?)',[(s,) for s in sorted({r['season'] for r in rows})]);c.execute('create table games_v2(season integer not null references seasons(year),game_id text not null check(length(game_id)>0),team text not null check(length(team)>0),payload text not null check(json_valid(payload)),observed_at text,source_export_sha256 text not null,primary key(season,game_id,team))');c.execute('insert into games_v2 select season,game_id,team,payload,NULL,? from games_v1',(sourcehash,));c.execute('update schema_version set version=2');c.commit();up_hash=sha(canon(payloads(c,'games_v2')));assert up_hash==sourcehash
 rejected=[]
 for label,args in [('duplicate',(rows[0]['season'],rows[0]['game_id'],rows[0]['team'],'{}',None,sourcehash)),('unknown_season',(2999,'fixture-bad','fixture-team','{}',None,sourcehash)),('invalid_json',(2016,'fixture-bad','fixture-team','{',None,sourcehash))]:
  try:c.execute('insert into games_v2 values(?,?,?,?,?,?)',args);raise AssertionError(label+' admitted')
  except sqlite3.IntegrityError:rejected.append(label);c.rollback()
 assert c.execute('select count(*) from games_v2 where observed_at is not null').fetchone()[0]==0
 # Reversible export/downmigration preserves original payload; richer nullable metadata discarded only by explicit downgrade.
 c.execute('begin');c.execute('create table downgraded_v1(season integer,game_id text,team text,payload text,primary key(season,game_id,team))');c.execute('insert into downgraded_v1 select season,game_id,team,payload from games_v2');c.execute('update schema_version set version=1');c.commit();down_hash=sha(canon(payloads(c,'downgraded_v1')));assert down_hash==sourcehash;integrity=c.execute('pragma integrity_check').fetchone()[0];fk=c.execute('pragma foreign_key_check').fetchall();assert integrity=='ok' and fk==[];c.close()
 receipt={'status':'Passed — bounded reversible schema contract','question':'Can adding season FK, source receipt and nullable observation time avoid data loss and false historical timestamps?','reason_for_test':'New hosted proof export contract requires versioned season identities/provenance; previous P3 tested formats only.','rows':len(rows),'source':str(src.relative_to(ROOT)),'source_sha256':sha(src.read_bytes()),'canonical_before':sourcehash,'canonical_after_upgrade':up_hash,'canonical_after_downgrade':down_hash,'unknown_observed_at_remained_null':True,'interrupted_migration_rolled_back':True,'negative_constraint_cases_rejected':rejected,'sqlite_integrity_check':integrity,'foreign_key_errors':fk,'wall_seconds':time.perf_counter()-start,'peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,'db_bytes':db.stat().st_size,'implementation_sha256':sha(pathlib.Path(__file__).read_bytes()),'limitation':'No hosted D1 migration, new provider data, identity matching or four-format P3 rerun. Schema downgrade preserves original fields but explicitly drops additional metadata; operational downgrade must export that metadata separately.'}
 (HERE/'Schema-Migration-Receipt.json').write_bytes(canon(receipt)+b'\n');print(json.dumps(receipt))
if __name__=='__main__':main()
