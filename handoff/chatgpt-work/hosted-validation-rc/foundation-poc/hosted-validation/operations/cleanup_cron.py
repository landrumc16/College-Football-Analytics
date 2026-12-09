"""Finite proof cleanup. Dry-run unless --execute; never uses production account/token.

The dedicated account ID and scoped cleanup token are injected by approved GitHub
secrets. No credential is accepted on the command line or written into receipts.
"""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import time
from urllib.request import Request, urlopen


def cleanup(account, token, execute=False, opener=urlopen):
    if not re.fullmatch('[a-fA-F0-9]{32}',account or ''):raise ValueError('dedicated proof account ID missing/invalid')
    path='https://api.cloudflare.com/client/v4/accounts/'+account+'/workers/scripts/cfa-proof-scheduler/schedules'
    receipt={'kind':'proof_cron_cleanup','at':datetime.now(timezone.utc).isoformat(),
             'script':'cfa-proof-scheduler','mode':'execute' if execute else 'dry_run',
             'control_plane_configuration_empty':False,'physical_propagation_verified':False,
             'production_target':False,'token_exposed':False}
    if not execute:return receipt
    if not token:raise ValueError('approved scoped cleanup credential unavailable')
    def api(method):
        request=Request(path,data=b'[]' if method=='PUT' else None,method=method,
                        headers={'Authorization':'Bearer '+token,'Content-Type':'application/json',
                                 'User-Agent':'cfa-foundation-proof-cleanup/1.0'})
        with opener(request,timeout=10) as response:
            body=json.loads(response.read(262144))
        if body.get('success') is not True:raise RuntimeError('Cloudflare rejected proof schedule operation')
        return body
    failures=[]
    for attempt in range(1,4):
        try:
            api('PUT')
            response=api('GET')
            schedules=response.get('result',{}).get('schedules')
            if schedules!=[]:raise RuntimeError('proof cron configuration not empty')
            receipt.update({'control_plane_configuration_empty':True,'attempts':attempt,
                            'note':'STOP_AT independently prevents real work; schedule removal can still take provider propagation time.'})
            return receipt
        except Exception as e:
            failures.append(type(e).__name__)
            if attempt<3:time.sleep(2**attempt)
    receipt.update({'attempts':3,'failure_types':failures,
                    'note':'No owner on-call assumption. Cleanup did not verify; retain failed state. Worker STOP_AT must prohibit real work, but inert cron may remain until control-plane recovery.'})
    return receipt


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--execute',action='store_true');p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    result=cleanup(os.environ.get('CF_PROOF_ACCOUNT_ID'),os.environ.get('CF_PROOF_CLEANUP_TOKEN'),a.execute)
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result));raise SystemExit(0 if not a.execute or result['control_plane_configuration_empty'] else 1)
