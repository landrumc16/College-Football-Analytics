"""Separate-process ordinary HTTP consumer; verifies bytes independently of catalog helpers."""
import json,hashlib,subprocess,sys,time,urllib.request,urllib.parse
from pathlib import Path
from catalog import Catalog
ROOT=Path(__file__).resolve().parents[1];run=ROOT/'results/runtime';snap=json.loads((ROOT/'results/catalog-snapshot.json').read_text());game=next(x['record_id'] for x in snap['scenarios'] if x['scenario']=='completed game');t=time.perf_counter()
proc=subprocess.Popen([sys.executable,str(Path(__file__).with_name('serve.py')),'--db',str(run/'catalog.sqlite'),'--objects',str(run/'objects')],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
checks=[]
def check(name,v):assert v,name;checks.append(name)
try:
 base=json.loads(proc.stdout.readline())['url']
 def get(path,params):
  with urllib.request.urlopen(base+path+'?'+urllib.parse.urlencode(params),timeout=5) as response:
   check('ordinary HTTP response '+path,response.status==200);return json.load(response)
 before=get('/api/record',{'id':game});body=json.dumps(before['payload'],ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode();check('independent payload checksum',hashlib.sha256(body).hexdigest()==before['sha256'])
 for page in ['Home','Rankings','Teams','Playoffs','Research']:
  r=get('/api/page',{'page':page,'school':snap['favorite_program'],'season':2026} if page!='Research' else {'page':page});check('shared page contract '+page,r['retrieval_contract']=='cfa-page/1' and r['page']==page)
 Catalog(run/'catalog.sqlite',run/'objects').relocate(game,2,'sqlite');after=get('/api/record',{'id':game});check('physical relocation invisible to HTTP client',before==after)
 private=get('/api/public/catalog',{});check('public reader hides all retained source content',all(r['synthetic'] for r in private['records']))
 record=get('/api/record',{'id':game,'version':1});check('history preserved independently',record['payload']['completed'] is False and record['version']==1)
 Catalog(run/'catalog.sqlite',run/'objects').relocate(game,2,'file')
 (ROOT/'results/HTTP-Receipt.json').write_text(json.dumps({'status':'Passed','checks':len(checks),'cases':checks,'wall_seconds':time.perf_counter()-t,'evidence_kind':'real loopback HTTP with separate server process; not hosted public internet','scope':'No model arithmetic or source acquisition; default internal endpoint is loopback owner-review only','external_calls':0},indent=2));print(len(checks),'independent HTTP checks passed')
finally:
 proc.terminate()
 try:proc.wait(timeout=5)
 except subprocess.TimeoutExpired:proc.kill();proc.wait()
