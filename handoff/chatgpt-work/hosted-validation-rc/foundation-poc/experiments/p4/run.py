"""Reproduce P4 in two copied roots, separate interpreters, no network during engine execution."""
import argparse,hashlib,json,os,shutil,subprocess,sys,time
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--case',choices=['current','pre-championship'],default='current');a=p.parse_args();a.out=a.out.resolve();a.out.mkdir(parents=True,exist_ok=True)
worker=Path(__file__).with_name('worker.py');env={**os.environ,'PYTHONHASHSEED':'0','PYTHONDONTWRITEBYTECODE':'1'};start=time.monotonic();runs=[]
for name in ['reference','portable']:
 root=a.out/name/'root';shutil.copytree(a.source,root,ignore=shutil.ignore_patterns('.git','node_modules','__pycache__','.pytest_cache'),dirs_exist_ok=True)
 
 if a.case=='pre-championship':
  for item in ['cfbd-2026-games.json','season-2026-report.json']:
   shutil.copyfile(root/'tests/fixtures/pre-championship-2026'/item,root/'data'/item)
 dest=a.out/name/'evidence';cmd=[sys.executable,str(worker),'--root',str(root),'--output',str(dest)]
 r=subprocess.run(cmd,env=env,capture_output=True,text=True,timeout=600);(a.out/(name+'.stdout.txt')).write_text(r.stdout);(a.out/(name+'.stderr.txt')).write_text(r.stderr)
 runs.append({'name':name,'command':cmd,'exit_code':r.returncode});print(name,r.returncode,r.stdout,r.stderr[-1500:],flush=True)
 if r.returncode:break
summary={'case':a.case,'source_commit':'439da36db801434d832fc915dbe69f8a7468cbe2','implementation_sha256':{x.name:hashlib.sha256(x.read_bytes()).hexdigest() for x in [worker,Path(__file__)]},'runs':runs,'wall_seconds':time.monotonic()-start,'same_machine_and_python':True,'cost_incremental_service_usd':0}
if len(runs)==2 and all(x['exit_code']==0 for x in runs):
 left=json.loads((a.out/'reference/evidence/outputs.json').read_text());right=json.loads((a.out/'portable/evidence/outputs.json').read_text());receipts=[json.loads((a.out/n/'evidence/receipt.json').read_text()) for n in ['reference','portable']]
 summary.update({'exact_output_equality':left==right,'input_hashes_equal':receipts[0]['input_hashes']==receipts[1]['input_hashes'],'per_component_exact':{k:left[k]==right[k] for k in left},'retained_simulation_exact_all':all(x['retained_simulation_exact'] for x in receipts),'golden_numeric_exact_all':all(x['golden_numeric_exact'] for x in receipts),'archives_unchanged_all':all(x['archive_before']==x['archive_after'] for x in receipts),'overwrite_rejected_all':all(x['archive_overwrite_rejected'] for x in receipts),'runtime_network_attempts':sum(len(x['runtime_network_attempts']) for x in receipts),'unexplained_differences':0 if left==right and all(x['golden_numeric_exact'] for x in receipts) else 1})
 summary['status']='Passed (bounded same-host process/root portability)' if summary['exact_output_equality'] and summary['golden_numeric_exact_all'] else 'Failed'
else:summary['status']='Failed'
(a.out/'summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary,indent=2))
raise SystemExit(0 if summary['status'].startswith('Passed') else 1)
