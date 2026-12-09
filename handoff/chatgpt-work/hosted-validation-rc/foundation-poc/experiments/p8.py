"""Local rights-aware reference catalog. No network or media acquisition implementation."""
import hashlib, json, resource, sqlite3, time
from datetime import datetime,timezone,timedelta
from pathlib import Path
from urllib.parse import urlsplit,urlunsplit
ROOT=Path(__file__).resolve().parents[1]
def now():return datetime.now(timezone.utc).isoformat()
def normalized(url):
    u=urlsplit(url)
    if u.scheme!='https' or not u.hostname or u.username or u.password:raise ValueError('https public reference required')
    if u.hostname in ('localhost','127.0.0.1','169.254.169.254') or ':' in u.hostname:raise ValueError('nonpublic host')
    return urlunsplit((u.scheme,u.netloc.lower(),u.path.rstrip('/'),u.query,''))
REFERENCES=[
 ('texas-tech-channel','https://www.youtube.com/channel/UCeGcdO4Xell4mdc_RLIjEew','Texas Tech official video channel','official_channel','Texas Tech','prior official university/channel reference; no video page fetched'),
 ('texas-tech-brand','https://www.youtube.com/watch?v=qQ9Uy68N0wg','Texas Tech documentary episode reference','documentary_reference','Texas Tech','prior official channel search result; not full-game film'),
 ('texas-tech-fan','https://texastech.com/sports/2026/5/19/fan-zone','University fan video directory','official_directory','Texas Tech','official university directory reference'),
 ('afca-situational','https://www.afca.com/building-an-efficient-offensive-game-plan-through-organization-and-situational-football/','Situational game-planning coaching presentation reference','coaching_presentation','AFCA','primary AFCA page inspected December 6, 2026'),
 ('afca-video','https://www.youtube.com/watch?v=pGSkfNYeV8A','AFCA game-planning presentation video reference','coaching_video_reference','AFCA','primary AFCA presentation discovery; video not fetched'),
 ('ncaa-rules','https://www.ncaa.org/championships/playing-rules/football-playing-rules/','Official football rules and review resources','rules_education','NCAA','primary NCAA resource page inspected December 6, 2026'),
 ('usa-resources','https://usafootball.com/resources','Football coaching resource directory','coaching_directory','USA Football','primary resource hub inspected December 6, 2026'),
 ('usa-coaches','https://fdm.usafootball.com/coaches/coach-resources','Coach education resource references','coaching_directory','USA Football','primary search result; access may require account for some material')]
def require_action(db,ident,action,at):
    row=db.execute('select state,expires from rights where resource=? and action=?',(ident,action)).fetchone()
    if not row or row[0]!='allowed' or row[1]<=at:raise PermissionError('action not explicitly authorized or expired')
    return True
def main():
    t=time.perf_counter();c=time.process_time();out=ROOT/'results/p8';out.mkdir(parents=True,exist_ok=True)
    db=sqlite3.connect(out/'catalog.sqlite');db.executescript('''
    drop table if exists resource;drop table if exists rights;drop table if exists evidence_link;
    create table resource(id text primary key,url text unique,title text,kind text,publisher text,provenance text,checked_at text,completeness text);
    create table rights(resource text,action text,state text,expires text,authority text,primary key(resource,action));
    create table evidence_link(resource text,study text,relation text,claim_scope text,uncertainty text);
    ''')
    checked=now();expiry=(datetime.now(timezone.utc)+timedelta(days=30)).isoformat()
    actions=['reference_link','embed','metadata_cache','transcript','download','process','retain_media','republish_media']
    for ident,url,title,kind,publisher,provenance in REFERENCES:
        db.execute('insert into resource values(?,?,?,?,?,?,?,?)',(ident,normalized(url),title,kind,publisher,provenance,checked,'unknown / not a complete-game assertion'))
        for a in actions:
            db.execute('insert into rights values(?,?,?,?,?)',(ident,a,'allowed' if a=='reference_link' else 'unknown',expiry,
              'Owner-authorized local reference catalog only' if a=='reference_link' else 'No affirmative grant established'))
    db.execute('insert into evidence_link values(?,?,?,?,?)',('afca-situational','scheme-demo','qualifies',
      'A cited planning reference can inform a registered tactical question; no scheme effectiveness conclusion',
      'Presentation reference is not game evidence or proof of predictive improvement'))
    db.execute('insert into evidence_link values(?,?,?,?,?)',('ncaa-rules','history-demo','supports',
      'Rule changes can be cataloged as historical context','Specific rule/year must be verified before use'))
    tests={}
    try:db.execute('insert into resource select * from resource limit 1');tests['duplicate_rejected']=False
    except sqlite3.IntegrityError:tests['duplicate_rejected']=True
    tests['reference_link_permitted']=require_action(db,'afca-situational','reference_link',checked)
    denied=0
    for ident,*_ in REFERENCES:
        for a in actions[1:]:
            try:require_action(db,ident,a,checked)
            except PermissionError:denied+=1
    tests['unknown_media_actions_blocked']=denied==len(REFERENCES)*7
    future=(datetime.now(timezone.utc)+timedelta(days=31)).isoformat()
    try:require_action(db,'afca-situational','reference_link',future);tests['expiry_blocks']=False
    except PermissionError:tests['expiry_blocks']=True
    for u in ['file:///etc/passwd','http://localhost/x','https://user:pass@example.com','https://127.0.0.1/a']:
        try:normalized(u);tests['unsafe_url_'+u]=False
        except ValueError:tests['unsafe_url_'+u]=True
    tests['tactical_evidence_join']=db.execute('select count(*) from evidence_link e join resource r on e.resource=r.id where e.study=?',('scheme-demo',)).fetchone()[0]==1
    # Synthetic unavailable-item state is preserved rather than dropped from the catalogue.
    db.execute('create table observation(resource text,status text,synthetic integer)')
    db.execute('insert into observation values(?,?,?)',('texas-tech-brand','unavailable simulated',1))
    tests['unavailable_item_retained']=db.execute('select count(*) from resource where id=?',('texas-tech-brand',)).fetchone()[0]==1
    db.commit()
    resources=[dict(zip([x[0] for x in db.execute('select * from resource').description],r)) for r in db.execute('select * from resource')]
    rights=[dict(zip([x[0] for x in db.execute('select * from rights').description],r)) for r in db.execute('select * from rights')]
    db.close()
    assert all(tests.values()),tests
    result={'experiment':'P8','status':'Partially demonstrated','resources':resources,'rights':rights,'assertions':tests,
      'measurements':{'candidate_references':len(REFERENCES),'owner_approved_entries_supplied':0,
      'explicit_media_processing_grants':0,'video_bytes_acquired':0,'transcript_bytes_acquired':0,
      'media_processing_runs':0,'external_requests_by_harness':0,'cpu_seconds':time.process_time()-c,
      'wall_seconds':time.perf_counter()-t,'peak_ram_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024},
      'source_discovery':'Manual primary-source lookup and existing official reference records; no autonomous discovery claim',
      'evidence_kind':'actual local catalog plus explicitly marked synthetic rights/expiry/unavailability tests',
      'cost_usd':0,'started_at':checked,'finished_at':now(),
      'limitations':['Twenty owner-approved entries not supplied; not invented',
        'No complete-game, All-22 or processing license established',
        'Original annotations only; no copied articles, thumbnails, transcripts or video',
        'Publisher grant for media use is unknown; presentation does not establish tactical result']}
    (out/'result.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({'status':result['status'],'references':len(REFERENCES),'checks':len(tests),'video_bytes':0}))
if __name__=='__main__':main()
