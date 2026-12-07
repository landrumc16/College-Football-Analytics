"""Exact comparison against independently retrieved public payloads; no numeric tolerance."""
import json,copy,argparse
from pathlib import Path
p=Path(__file__).resolve().parent;parser=argparse.ArgumentParser();parser.add_argument('--results',type=Path,default=p/'final-results');parser.add_argument('--out',type=Path,default=p/'public-parity-comparison.json');args=parser.parse_args();actual=json.loads((args.results/'reference/evidence/outputs.json').read_text());results={}
def diffs(a,b,path=''):
 if type(a)!=type(b):return [{'path':path,'actual':a,'public':b}]
 if isinstance(a,dict):return sum((diffs(a.get(k),b.get(k),path+'.'+k) for k in sorted(set(a)|set(b))),[])
 if isinstance(a,list):return sum((diffs(x,y,path+f'[{i}]') for i,(x,y) in enumerate(zip(a,b))),[]) if len(a)==len(b) else [{'path':path,'actual_length':len(a),'public_length':len(b)}]
 return [] if a==b else [{'path':path,'actual':a,'public':b}]
for name,file in [('report','season-report.json'),('dual','dual-projections.json'),('accountability','v10-model-accountability.json'),('postseason','postseason-2026.json')]:
 a=copy.deepcopy(actual[name]);b=json.loads((p/'public'/file).read_text());removed={}
 if name in ['report','dual','accountability']:removed={'actual':a.pop('generated_at',None),'public':b.pop('generated_at',None)}
 d=diffs(a,b,name);results[name]={'exact_except_declared_display_timestamp':not d,'differences':d,'volatile_exclusions':{'generated_at':removed} if removed else {}};print(name,len(d),json.dumps(d[:2])[:600])
# The committed materialization is a different input; report it as a diagnostic, not an exclusion.
a=copy.deepcopy(actual['committed_post_dual']);b=json.loads((p/'public/dual-projections.json').read_text());a.pop('generated_at',None);b.pop('generated_at',None);d=diffs(a,b,'committed_post_dual');results['committed_postseason_materialization_diagnostic']={'exact':not d,'differences':d};print('committed materialization diagnostic',len(d))
args.out.write_text(json.dumps(results,indent=2));raise SystemExit(0 if all(results[n]['exact_except_declared_display_timestamp'] for n in ['report','dual','accountability','postseason']) else 1)
