"""Request local observer stop; no cloud API or production action is performed."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path

p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args()
a.out.mkdir(parents=True,exist_ok=True)
target=a.out/'STOP'
with open(target,'a',encoding='utf-8') as f:
    f.write(json.dumps({'requested_at':datetime.now(timezone.utc).isoformat(),'reason':'operator shutdown request'})+'\n')
    f.flush();os.fsync(f.fileno())
print('Local STOP marker written. Verify process_stop/anchor. This does NOT delete the Cloudflare cron.')
