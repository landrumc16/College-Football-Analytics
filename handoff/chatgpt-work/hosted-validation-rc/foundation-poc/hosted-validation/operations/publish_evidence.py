"""Publish only bounded public proof evidence to the dedicated proof repository.

Dry-run by default. Never permits the production repository or reads cloud secrets.
No Actions artifact/cache service is used.
"""
import argparse
import base64
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import re
import tarfile
from urllib.request import Request,urlopen

ALLOWED_REPO='landrumc16/College-Football-Analytics-Foundation-Proof'


def make_bundle(directory):
    directory=Path(directory)
    files=[directory/'observations.ndjson']+sorted(directory.glob('anchor-*.json'))
    # Cleanup receipts are optional and contain no account identifier or token.
    if (directory/'cleanup-receipt.json').exists():files.append(directory/'cleanup-receipt.json')
    if (directory/'guard-receipt.json').exists():files.append(directory/'guard-receipt.json')
    files=[p for p in files if p.exists()]
    if not files:raise ValueError('no public proof evidence to preserve')
    if sum(p.stat().st_size for p in files)>8_000_000:raise ValueError('uncompressed segment cap exceeded')
    stream=io.BytesIO()
    with tarfile.open(fileobj=stream,mode='w') as tar:
        for p in files:
            info=tarfile.TarInfo(p.name);raw=p.read_bytes();info.size=len(raw);info.mode=0o600
            tar.addfile(info,io.BytesIO(raw))
    bundle=gzip.compress(stream.getvalue(),mtime=0)
    if len(bundle)>1_000_000:raise ValueError('compressed segment cap exceeded')
    return bundle


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--directory',type=Path,required=True);p.add_argument('--segment',required=True);p.add_argument('--execute',action='store_true');a=p.parse_args()
    if not re.fullmatch('[A-Za-z0-9_-]{1,100}',a.segment):raise ValueError('invalid segment name')
    data=make_bundle(a.directory);receipt={'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'executed':a.execute}
    if a.execute:
        repo=os.environ.get('GITHUB_REPOSITORY');token=os.environ.get('GITHUB_TOKEN')
        if repo!=ALLOWED_REPO or not token:raise ValueError('dedicated public proof repository/token required; production forbidden')
        path='evidence/'+a.segment+'.tar.gz'
        payload={'message':'Retain finite proof observer segment '+a.segment,'content':base64.b64encode(data).decode()}
        request=Request('https://api.github.com/repos/'+repo+'/contents/'+path,data=json.dumps(payload).encode(),method='PUT',
                        headers={'Authorization':'Bearer '+token,'Content-Type':'application/json','Accept':'application/vnd.github+json','User-Agent':'cfa-foundation-proof-observer/1.0'})
        with urlopen(request,timeout=20) as response:result=json.loads(response.read(262144))
        receipt['path']=path;receipt['commit']=result['commit']['sha']
    print(json.dumps(receipt))
