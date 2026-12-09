import pathlib,json,gzip,hashlib,csv,collections,platform,os
out=pathlib.Path(__file__).resolve().parent;r=pathlib.Path(json.loads((out/'source-acquisition.json').read_text())['source_root']); tree=json.loads((out/'expected-tree.json').read_text())['tree']; rows=[];shapes={};bad=[]
def cabinet(s):
 if 'recruit' in s or 'personnel' in s:return 'RE'
 if 'identit' in s or 'membership' in s:return 'ID'
 if 'poll' in s or 'cfp-selections' in s:return 'RA'
 if 'team-games' in s:return 'ST'
 if 'cfbd-' in s or 'rapid-confirmed' in s or 'postseason-announced' in s:return 'GE'
 if 'foundation' in s:return 'PL'
 if 'conference-championships' in s:return 'SE'
 if s.startswith('research/v10/studies') or 'research-registry' in s:return 'RS'
 if s.startswith(('operations/','docs/')) and any(x in s.lower() for x in ['source','licens','govern','contract','budget']):return 'EV'
 if s.startswith(('src/','data/','research/','web/public/')):return 'AN'
 return 'EV'
for e in tree:
 if e['type']!='blob':continue
 s=e['path'];p=r/s;b=p.read_bytes();git=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
 if git!=e['sha']:bad.append(s)
 role='implementation/configuration'
 if s.startswith('web/public/'):role='derived publication readmodel' 
 elif s.startswith('data/cfbd') or s.startswith('data/poll-') or s.startswith('data/cfp-') or s.startswith('operations/rapid-inbox/'):role='retained source observation'
 elif 'archive' in s or 'pregame' in s or 'frozen/' in s:role='immutable historical evidence; preserve bytes'
 elif s.startswith('research/'):role='derived research evidence or fixture; preserve claim labels'
 elif s.startswith('data/'):role='derived analytical state'
 elif s.startswith('web/'):role='UI/build/test material'
 elif s.startswith('docs/'):role='methodology/governance/acceptance record'
 count=''
 if s.endswith(('.json','.json.gz')):
  try:
   d=json.loads(gzip.decompress(b) if s.endswith('.gz') else b);shape={'type':type(d).__name__,'top_level_count':len(d),'collections':{k:len(v) for k,v in d.items() if isinstance(v,(list,dict))}} if isinstance(d,dict) else {'type':type(d).__name__,'rows':len(d)};shapes[s]=shape;count=json.dumps(shape,separators=(',',':'))
  except Exception:pass
 rows.append({'path':s,'cabinet_candidate':cabinet(s),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':git,'role':role,'migration_action':'retain immutable original; link provenance; normalize separately' if 'evidence' in role or 'observation' in role else 'retain original; do not treat copy as independent fact','record_shape':count})
with (out.parent/'migration.csv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
(out/'record-shapes.json').write_text(json.dumps(shapes,indent=2))
summary={'commit':json.loads((out/'source-acquisition.json').read_text())['commit'],'tracked_blobs':len(rows),'tracked_bytes':sum(x['bytes'] for x in rows),'git_blob_mismatches':bad,'by_prefix':dict(collections.Counter({k:sum(x['bytes'] for x in rows if x['path'].split('/')[0]==k) for k in set(x['path'].split('/')[0] for x in rows)})),'machine':{'python':platform.python_version(),'platform':platform.platform(),'cpu':platform.processor(),'logical_cpus':os.cpu_count()}}
(out/'inventory-summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary,indent=2))
inputs=['data/season-2026-report.json','data/poll-2026-snapshot.json','data/cfp-selections-2026.json','research/v10/studies/R9.json']; docs={s:json.loads((r/s).read_bytes()) for s in inputs}
sample={'scope':'retained-source demonstration; no new provider acquisition; current snapshot is not independently reverified','commit':summary['commit'],'provenance':{s:{'sha256':hashlib.sha256((r/s).read_bytes()).hexdigest(),'url':'https://github.com/landrumc16/College-Football-Analytics/blob/'+summary['commit']+'/'+s} for s in inputs},'games':docs[inputs[0]]['schedule'][:50],'teams':[{k:v for k,v in x.items() if k in ['team','conference','wins','losses']} for x in docs[inputs[0]]['rankings'][:50]],'ranking_release':docs[inputs[1]],'official_field':docs[inputs[2]],'research_finding':docs[inputs[3]]}
(out.parent/'retained-sample.json').write_text(json.dumps(sample,indent=2))
