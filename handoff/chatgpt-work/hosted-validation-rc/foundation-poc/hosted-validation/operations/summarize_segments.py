"""Union genuine observer segments against the full prospective slot denominator."""
import argparse
import json
from pathlib import Path
import time
from observer import Chain,signed_config,expected_slots,utc,iso

p=argparse.ArgumentParser()
for name in ('config','key','segments'):p.add_argument('--'+name,required=True)
a=p.parse_args();config,key,config_hash=signed_config(a.config,a.key)
logs=sorted(Path(a.segments).rglob('observations.ndjson'))
rows=[]
for path in logs:
    chain=Chain(path,key)
    if any(r.get('config_sha256')!=config_hash for r in chain.records):raise ValueError('segment configuration hash mismatch')
    rows.extend(r for r in chain.records if r['kind']=='slot')
now=min(time.time(),utc(config['stop_at']));due={iso(s) for s in expected_slots(config) if s<=now}
attempted={r['due_at'] for r in rows}&due
verified={r['due_at'] for r in rows if r['outcome']=='verified'}&due
lags=sorted(r['observer_lag_seconds'] for r in rows if r['due_at'] in due)
summary={'run_id':config['run_id'],'configuration_sha256':config_hash,'segments':len(logs),
         'elapsed_expected_slots':len(due),'attempted_unique_slots':len(attempted),'verified_unique_slots':len(verified),
         'missed_due_slots':len(due-attempted),'unverified_due_slots':len(due-verified),
         'verified_slot_fraction':len(verified)/len(due) if due else None,
         'observer_p95_start_lag_seconds':lags[min(len(lags)-1,int(.95*len(lags)))] if lags else None,
         'full_fourteen_days_elapsed':now-utc(config['start_at'])>=14*86400,
         'synthetic_loopback_test':config.get('synthetic_loopback_test',False),
         'actual_event_slo':'Insufficient evidence unless separately matched to independent actual-event timestamps',
         'clock_precision':'runner clock/source evidence must be reviewed; response Date is not a final whistle clock',
         'cloudflare_scheduler_reliability_inferred_from_this_observer':False}
print(json.dumps(summary,indent=2))
