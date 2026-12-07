"""Independent HTTP reader process. Does not import publisher or its validation code."""
import argparse,hashlib,json,pathlib,time,urllib.request
p=argparse.ArgumentParser();p.add_argument('--url',required=True);p.add_argument('--out',type=pathlib.Path);p.add_argument('--stop',type=pathlib.Path);p.add_argument('--once',action='store_true');p.add_argument('--minimum',type=int,default=0);a=p.parse_args()
reads=0;revision=-1;errors=[];polls=0
while True:
 try:
  with urllib.request.urlopen(a.url,timeout=5) as r:b=r.read();etag=r.headers['ETag']
  assert hashlib.sha256(b).hexdigest()==etag,'content-hash mismatch'
  d=json.loads(b);assert d['revision']>=revision,'revision decreased';revision=d['revision'];assert revision>=a.minimum,'old content'
  assert len({g['game_id'] for g in d['games']})==len(d['games']),'duplicate game'
  for g in d['games']:
   assert type(g['home_score']) is int and type(g['away_score']) is int and min(g['home_score'],g['away_score'])>=0
   assert g['home_score']!=g['away_score']
  for poll in d['polls']:
   assert len(poll['rankings'])==25
   assert {x['rank'] for x in poll['rankings']}==set(range(1,26))
   assert len({x['team'] for x in poll['rankings']})==25
   polls+=1
  reads+=1
 except Exception as e:errors.append(repr(e))
 if a.once or a.stop and a.stop.exists():break
 time.sleep(.005)
result={'reads':reads,'max_revision':revision,'errors':errors,'poll_snapshots':polls}
if a.out:a.out.write_text(json.dumps(result,indent=2)+'\n')
else:print(json.dumps(result))
raise SystemExit(bool(errors))
