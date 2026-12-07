"""Seal genuine evidence and build a bounded reproducible deliverable. Never executes experiments."""
import ast,csv,hashlib,json,platform,shutil,sys,zipfile
from pathlib import Path
from datetime import datetime,timezone
R=Path(__file__).resolve().parent;D=R.parent/'deliverables';D.mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def j(p):return json.loads(p.read_text())
def exclude(p):
 parts=p.relative_to(R).parts
 if any(x in parts for x in ('venv','__pycache__','upstream','runtime','.git')):return True
 # Full data exports/copies are reproducible from the authoritative pinned checkout.
 if 'pass_b' in parts and ('storage' in parts or 'recovery' in parts):
  return p.suffix not in ('.json','.log','.txt') or p.name.startswith('export')
 return False
files=[p for p in R.rglob('*') if p.is_file() and not exclude(p) and p.name not in ('Package-Manifest.json','Execution-Manifest.json')]
for p in files:
 if p.suffix=='.py':ast.parse(p.read_text(),filename=str(p))
 if p.suffix=='.json':j(p)
ledger=list(csv.DictReader((R/'Updated-Product-Requirements.csv').open()))
assert len(ledger)==104 and len({x['ID'] for x in ledger})==104
preservation=j(R/'results/upstream-preservation.json')
assert preservation['differences_from_original']==[]
outcomes=j(R/'results/Experiment-Outcomes.json')
assert len(outcomes['experiments'])==8 and outcomes['production_migration_accepted'] is False
code={str(p.relative_to(R)):sha(p) for p in files if p.suffix=='.py'}
logs={str(p.relative_to(R)):sha(p) for p in files if p.suffix in ('.log','.txt') or 'stdout' in p.name or 'stderr' in p.name}
receipt_paths=['results/p1/receipt.json','results/P2-receipt.json','results/pass_b/P3-receipt.json','results/p4/P4-receipt.json',
 'results/p5/receipt.json','results/pass_b/P6-receipt.json','results/pass_b/P7-receipt.json','results/P8-receipt.json']
e={
 'sealed_at':datetime.now(timezone.utc).isoformat(),'purpose':'Actual bounded local foundational experiments; external acceptance incomplete',
 'source_commit':'439da36db801434d832fc915dbe69f8a7468cbe2',
 'experimental_source_revision_sha256':hashlib.sha256(json.dumps(code,sort_keys=True).encode()).hexdigest(),
 'code_hashes':code,'execution_receipts':{p:{'sha256':sha(R/p),'experiment':j(R/p).get('experiment')} for p in receipt_paths},
 'captured_log_hashes':logs,'host':{'platform':platform.platform(),'python':sys.version,'logical_cpus':__import__('os').cpu_count(),'machines':1,
 'clock':'UTC system clock, monotonic perf_counter; independent actual-event clock not established'},
 'environment_notes':['No GPU used','Actual runtime/build versions and per-process RSS in receipts',
 'Physical memory/hard sandbox limits not independently established',
 'P2/P8 root tools printed stdout to the conversation; P2 JSON stdout files retained; absent stream captures are not invented'],
 'upstream_preservation':{'copied_files_checked':preservation['copied_files_checked'],'differences':[],'original_checkout_clean_at_readback':True},
 'source_preparation':'Original repository remains externally authoritative; source checkout is not duplicated wholesale in delivery. prepare_source.py copies an existing clean pinned checkout.',
 'restrictions':{'production_writes':0,'deployments':0,'new_service_accounts':0,'paid_services':0,'new_persistent_automations':0,
 'cfbd_calls':0,'restricted_media_bytes':0,'methodology_changes':0,'production_merges':0},
 'service_cost_usd':0,'cost_scope':'No new service fee; existing workspace/subscriptions/resources not financially audited',
 'blocked':{'matching_python311':'Automatic approval review rejected runtime acquisition; no retry/bypass',
 'hosted_staging':'Separate account/resource authorization required',
 'fourteen_day_observation':'Not performed; no persistent timer authorized',
 'independent_backup':'No authorized separate device/account destination established'},
 'outcomes':outcomes['experiments'],
 'assertion':'No synthetic timing is substituted for an actual-event SLO, no tolerance hides engine differences, no unapproved media right inferred.',
}
(R/'Execution-Manifest.json').write_text(json.dumps(e,indent=2,sort_keys=True)+'\n')
files.append(R/'Execution-Manifest.json')
manifest={'created_at':e['sealed_at'],'files':{str(p.relative_to(R)):{'sha256':sha(p),'bytes':p.stat().st_size} for p in sorted(files)},
 'excluded':'upstream checkout, virtual environments, transient runtime objects, source-root copies, regenerated full benchmark exports/backups',
 'source_commit':e['source_commit'],'validation':'Python AST, JSON parsing,104-row identity preservation,8 outcomes, unchanged copied upstream hashes,ZIP CRC and manifest SHA256 verification'}
(R/'Package-Manifest.json').write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n')
files.append(R/'Package-Manifest.json')
archive=D/'College-Football-Analytics-Controlled-Proofs.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for p in sorted(files):z.write(p,'foundation-poc/'+str(p.relative_to(R)))
with zipfile.ZipFile(archive) as z:
 assert z.testzip() is None
 for name,m in manifest['files'].items():
  b=z.read('foundation-poc/'+name);assert len(b)==m['bytes'] and hashlib.sha256(b).hexdigest()==m['sha256'],name
for source,name in [('Foundation-Decision.md','Foundation-Decision.md'),('reports/Pass-A.md','Pass-A-Foundational-Viability.md'),
 ('reports/Pass-B.md','Pass-B-Long-Term-Sustainability.md'),('reports/Pass-C.md','Pass-C-Institutional-Intelligence.md'),
 ('Updated-Product-Requirements.csv','Updated-Product-Requirements.csv')]:
 shutil.copyfile(R/source,D/name)
print(json.dumps({'zip':str(archive),'bytes':archive.stat().st_size,'files':len(files),'experimental_source_revision':e['experimental_source_revision_sha256'],
 'validation':'passed: syntax/JSON/requirements/preservation/CRC/hashes; not a new experiment acceptance claim'},indent=2))
