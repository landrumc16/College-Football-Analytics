"""Record an explicit independent event-time attestation; never infer from provider detection.

This utility stores the operator's evidence, not proof that the evidence is true.
It does not acquire data or contact the publisher.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
from observer import Chain, signed_config, utc

p=argparse.ArgumentParser()
for name in ('config','key','out','event-id','earliest','latest','evidence-uri','observer-person','basis'):p.add_argument('--'+name,required=True)
a=p.parse_args();config,key,config_hash=signed_config(a.config,a.key)
if utc(a.earliest)>utc(a.latest):raise ValueError('event bounds reversed')
if a.basis not in ('independent_official_release','appropriately_observed_final','unknown'):
    raise ValueError('unsupported evidence basis; source update is not an independent event clock')
out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
chain=Chain(out/'events.ndjson',key)
chain.append('event_attestation',event_id=a.event_id,event_earliest=a.earliest,event_latest=a.latest,
             evidence_uri=a.evidence_uri,observer_person=a.observer_person,basis=a.basis,
             recorded_at=datetime.now(timezone.utc).isoformat(),config_sha256=config_hash,
             independent_clock_verified_by_software=False)
print(json.dumps({'recorded':True,'evidence_truth_independently_verified':False,'event_id':a.event_id}))
