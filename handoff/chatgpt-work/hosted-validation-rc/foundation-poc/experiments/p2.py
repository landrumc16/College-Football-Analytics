"""Bounded P2 scheduler simulation and actual read-only source observations.
No provider credentials, workflow dispatches or persistent timers. UTC timestamps plus monotonic durations.
"""
import argparse, concurrent.futures, hashlib, json, math, os, platform, resource, sqlite3, sys, time
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urlsplit, urljoin
from urllib.robotparser import RobotFileParser

ROOT = Path(__file__).resolve().parents[1]
UA = 'cfb-analytics-results/1.0 (+https://github.com/landrumc16/College-Football-Analytics)'
def utc(): return datetime.now(timezone.utc).isoformat()
def sha(b): return hashlib.sha256(b).hexdigest()
def save(p,d): p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,indent=2,sort_keys=True)+'\n')
def q95(a): return sorted(a)[max(0,math.ceil(.95*len(a))-1)] if a else None

def scheduler(out):
    started=utc();t0=time.perf_counter();c0=time.process_time()
    # Actual short-lived local timer, deliberately accelerated. Slots are not hosted minute ticks.
    db=sqlite3.connect(out/'timer.sqlite')
    db.execute('create table if not exists ticks(slot integer primary key,due real,observed real,first_seen real)')
    db.execute('delete from ticks');db.commit()
    interval=.05;begin=time.monotonic();pending=[];missed=[];observed_lags=[];recovery=[]
    for slot in range(120):
        due=begin+slot*interval;time.sleep(max(0,due-time.monotonic()))
        pending.append((slot,due))
        if 30<=slot<40: missed.append(slot);continue
        observed=time.monotonic();observed_lags.append(observed-due)
        for s,d in pending:
            db.execute('insert into ticks values(?,?,?,?)',(s,d,observed,time.time()))
            if s in missed: recovery.append(observed-d)
        pending=[];db.commit()
    rows=db.execute('select count(*),count(distinct slot) from ticks').fetchone();db.close()
    # Fourteen SIMULATED days of minute slots, deterministic outages and durable catch-up.
    slots=14*24*60;done=set();recovered=[];normal=[];missed_virtual=0;backlog=[]
    for s in range(slots):
        backlog.append(s)
        if s%1440 in (600,601): missed_virtual+=1;continue
        now=s*60+.2
        for old in backlog:
            done.add(old)
            if old!=s:recovered.append(now-old*60)
        backlog=[];normal.append(.2)
    # Alternative independent 30-second watchdog in SIMULATED time only.
    # Preserve the failed 120.2s baseline; do not alter its threshold or measurements.
    watchdog_done=set();watchdog_recoveries=[]
    for half in range(slots*2):
        sim_now=half*30+.2
        slot=half//2
        if half%2==0 and slot%1440 not in (600,601):
            watchdog_done.add(slot)
        elif half%2==1 and slot not in watchdog_done:
            watchdog_done.add(slot);watchdog_recoveries.append(sim_now-slot*60)
    # Known-source delay is tested separately from detection-to-read.
    cases=[
      dict(id='within-budget',event=0,source=90,detected=150,validated=165,accepted=166,activated=180,read=210),
      dict(id='late-provider',event=0,source=310,detected=311,validated=312,accepted=313,activated=314,read=315),
      dict(id='unknown-event',event=None,source=1,detected=2,validated=3,accepted=4,activated=5,read=6)]
    for x in cases:
        x['event_to_read_seconds']=None if x['event'] is None else x['read']-x['event']
        x['detection_to_read_seconds']=x['read']-x['detected']
        x['proven_success']=x['event'] is not None and x['event_to_read_seconds']<=300
    assertions={'all_local_slots_durable':rows==(120,120),'local_missed_slots_recovered':len(recovery)==10,
      'virtual_full_denominator':len(done)==slots,'late_provider_not_counted_fast':not cases[1]['proven_success'],
      'unknown_clock_not_counted_success':not cases[2]['proven_success']}
    assert all(assertions.values()),assertions
    result={'kind':'controlled_synthetic_and_short_actual_local_timer','started_at':started,'finished_at':utc(),
      'actual_local':{'slots':120,'interval_seconds':interval,'deliberately_skipped':missed,
      'slot_start_lag_p95_seconds':q95(observed_lags),'recovery_max_seconds':max(recovery),'observed_slot_share':110/120,
      'durable_completed_share':rows[0]/120,'duration_seconds':time.perf_counter()-t0},
      'virtual_14_days':{'simulated':True,'slots':slots,'missed_slots':missed_virtual,'recovered':len(recovered),
      'observed_slot_share':(slots-missed_virtual)/slots,'max_recovery_seconds':max(recovered),
      'meets_120_second_recovery':max(recovered)<=120},
      'alternative_virtual_watchdog':{'simulated':True,'watchdog_interval_seconds':30,
      'slots_recovered':len(watchdog_recoveries),'all_slots_completed':len(watchdog_done)==slots,
      'max_recovery_seconds':max(watchdog_recoveries),'meets_120_second_recovery':max(watchdog_recoveries)<=120,
      'limitation':'Independent watchdog availability/coordination not hosted or operationally tested'},
      'latency_cases':cases,'assertions':assertions,'cpu_seconds':time.process_time()-c0,
      'peak_ram_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,
      'service_cost_usd':0,'measured_hosted_observation_days':0,
      'status':'Partially demonstrated','actual_event_slo':'Insufficient evidence'}
    save(out/'scheduler.json',result)
    return result

def fetch_bytes(url,limit=2_000_000):
    with urlopen(Request(url,headers={'User-Agent':UA}),timeout=15) as r:
        b=r.read(limit+1)
        if len(b)>limit:raise ValueError('payload bound exceeded')
        return b,{'http_status':r.status,'http_date':r.headers.get('Date'),'age':r.headers.get('Age'),
          'last_modified':r.headers.get('Last-Modified'),'etag':r.headers.get('ETag'),'content_type':r.headers.get('Content-Type')}

def official_observation(name,entry,cached=None):
    site=entry['site'];url=site.rstrip('/')+entry['ics'];record={'name':name,'url':url,'started_at':utc(),
      'authorization':'Existing owner-authorized official-feed registry, not a new source','requests_attempted':0}
    t=time.perf_counter()
    try:
        if cached:
            record.update({k:cached[k] for k in ['robots_sha256','robots_allowed','robots_crawl_delay']})
            elapsed=(datetime.now(timezone.utc)-datetime.fromisoformat(cached['finished_at'])).total_seconds()
            record['cached_robots_age_seconds']=elapsed
            if elapsed<max(0,record['robots_crawl_delay'] or 0) or elapsed>600:
                record['outcome']='deferred_cached_robots_window';return record
        else:
            record['requests_attempted']+=1
            raw,h=fetch_bytes(site.rstrip('/')+'/robots.txt',200_000)
            parser=RobotFileParser();parser.parse(raw.decode('utf8','replace').splitlines())
            record['robots_sha256']=sha(raw);record['robots_allowed']=parser.can_fetch(UA,url)
            record['robots_crawl_delay']=parser.crawl_delay(UA) or parser.crawl_delay('*')
        if not record['robots_allowed']:
            record['outcome']='blocked_by_robots';return record
        if record['robots_crawl_delay'] and not cached:
            # No long sleep: defer live acquisition rather than exceed this bounded experiment.
            record['outcome']='deferred_crawl_delay';return record
        record['requests_attempted']+=1
        b,h=fetch_bytes(url)
        sys.path.insert(0,str(ROOT/'upstream/src'))
        from cfb_analytics.official_feeds import parse_ics, RESULT_LINE
        events=parse_ics(b.decode('utf8','replace'))
        record.update(h);record.update({'content_sha256':sha(b),'bytes_received':len(b),'calendar_events':len(events),
          'events_with_result_pattern':sum(bool(RESULT_LINE.search(e.get('DESCRIPTION',''))) for e in events),
          'outcome':'available' if events else 'not_a_usable_calendar'})
        # Source first-availability/final whistle cannot be reconstructed from one read.
        record.update({'actual_event_at':None,'provider_first_available_at':None,'detected_at':utc(),
                       'actual_event_to_public_seconds':None})
    except Exception as e:record.update({'outcome':'unavailable','error':type(e).__name__+': '+str(e)[:250]})
    finally:
        record['duration_seconds']=time.perf_counter()-t;record['finished_at']=utc()
    return record

def live(out,label):
    cfg=json.loads((ROOT/'upstream/operations/official-feeds.json').read_text())
    entries=[('Texas Tech',cfg['teams']['Texas Tech']),('Alabama',cfg['teams']['Alabama']),('Big 12',cfg['conferences']['Big 12'])]
    previous={}
    if label!='initial':
        initial=json.loads((out/'live-initial.json').read_text())
        previous={x['name']:x for x in initial['official_source_observations'] if 'robots_sha256' in x}
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        official=list(pool.map(lambda a:official_observation(*a,cached=previous.get(a[0])),entries))
    public=[];base='https://landrumc16.github.io/College-Football-Analytics/'
    for name in ['deploy-version.json','season-report.json','poll-snapshot.json']:
        url=base+name;r={'url':url,'started_at':utc()};t=time.perf_counter()
        try:
            b,h=fetch_bytes(url);d=json.loads(b);r.update(h)
            r.update({'sha256':sha(b),'bytes':len(b),'outcome':'available','observed_at':utc()})
            if name=='deploy-version.json':r['marker']=d
            elif name=='season-report.json':
                r['generated_at']=d.get('generated_at')
                r['schedule_count']=len(d.get('schedule',[]))
                r['completed_schedule_count']=sum(x.get('completed',False) for x in d.get('schedule',[]))
            else:r['metadata']={k:v for k,v in d.items() if k not in ('rankings','polls','teams') and not isinstance(v,(list,dict))}
        except Exception as e:r.update({'outcome':'unavailable','error':type(e).__name__+': '+str(e)[:250]})
        r['duration_seconds']=time.perf_counter()-t;public.append(r)
    ledger=json.loads((ROOT/'upstream/operations/latency-ledger.json').read_text())
    items=list(ledger.get('items',{}).values())
    def delta(x):
        if not x.get('published_at') or not x.get('detected_at'):return None
        return (datetime.fromisoformat(x['published_at'])-datetime.fromisoformat(x['detected_at'])).total_seconds()
    timing=[delta(x) for x in items if delta(x) is not None]
    result={'kind':'actual_read_only_single_vantage_observation','label':label,'finished_at':utc(),
      'official_source_observations':official,'ordinary_public_reads':public,'cfbd_calls':0,
      'source_requests_attempted':sum(x['requests_attempted'] for x in official),'public_requests':len(public),
      'retained_ledger_analysis':{'items':len(items),'with_independent_actual_event_time':sum(bool(x.get('event_at')) for x in items),
      'with_detected_to_published_pair':len(timing),'detected_to_published_p95_seconds':q95(timing),
      'missing_publication_time':sum(not x.get('published_at') for x in items),
      'warning':'published_at semantics are inherited; not an independently observed final whistle or ordinary public receipt'},
      'cost_usd':0,'new_accounts':0,'production_writes':0,'status':'Insufficient evidence for real-event SLO',
      'limitations':['One vantage and isolated spot reads, not availability SLA','No independent actual-event clock',
        'No fourteen-day hosted timer','No CFBD quota consumed; no paid adapter']}
    save(out/f'live-{label}.json',result);return result

def main():
    p=argparse.ArgumentParser();p.add_argument('--live',action='store_true');p.add_argument('--label',default='initial')
    a=p.parse_args();out=ROOT/'results/p2';out.mkdir(parents=True,exist_ok=True)
    r=live(out,a.label) if a.live else scheduler(out)
    print(json.dumps(r,indent=2))
if __name__=='__main__':main()
