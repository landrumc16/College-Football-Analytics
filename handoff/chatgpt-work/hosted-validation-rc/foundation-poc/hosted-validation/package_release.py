from pathlib import Path
import json,hashlib,zipfile,shutil
ROOT=Path(__file__).resolve().parents[2];POC=ROOT/'foundation-poc';C=POC/'hosted-validation';D=ROOT/'hosted-validation-deliverables';D.mkdir(exist_ok=True)
def keep(p):
 r=p.relative_to(C)
 if not p.is_file() or any(x in ('node_modules','__pycache__','runtime','browser-runtime','synthetic-restored','reproduced-results') for x in r.parts):return False
 if r.parts[:2]==('parity','source') or r.as_posix()=='parity/source.tar.gz':return False
 return p.suffix not in ('.pyc','.sqlite','.db') and p.name!='Evidence-Manifest.json'
files=sorted(p for p in C.rglob('*') if keep(p))
base=ROOT/'continuation-deliverables/College-Football-Analytics-Validation-Continuation.zip'
m={'scope':'Local nonproduction hosted-adapter release candidate; hosted observation not started','production_revision':'793f150bb2c9998db44df019641c97a1fe3e42bc','prior_package_sha256':hashlib.sha256(base.read_bytes()).hexdigest(),'files':{str(p.relative_to(POC)):{'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size} for p in files},'exclusions':['reconstructible source checkout and runtime binaries','npm installation','disposable plaintext recovery/work directories','generated databases'],'external_deployments':0,'private_backup_writes':0}
manifest=C/'Evidence-Manifest.json';manifest.write_text(json.dumps(m,indent=2));files.append(manifest)
zpath=D/'College-Football-Analytics-Hosted-Validation-RC.zip'
with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED) as z:
 with zipfile.ZipFile(base) as old:
  for item in old.infolist():z.writestr(item.filename,old.read(item))
 for p in files:z.write(p,str(p.relative_to(ROOT)))
for src,name in [(C/'Hosted-Validation-Status.md','Hosted-Validation-Status.md'),(C/'Reconstruction-Roadmap-Update.md','Reconstruction-Roadmap-Update.md'),(C/'Requirements-Hosted-Validation.csv','Requirements-Hosted-Validation.csv'),(C/'operations/Operations-Runbook.md','Hosted-Operations-Runbook.md')]:shutil.copy2(src,D/name)
with zipfile.ZipFile(zpath) as z:
 assert z.testzip() is None
 for name,meta in m['files'].items():assert hashlib.sha256(z.read('foundation-poc/'+name)).hexdigest()==meta['sha256']
print(json.dumps({'path':str(zpath),'bytes':zpath.stat().st_size,'new_files':len(files),'sha256':hashlib.sha256(zpath.read_bytes()).hexdigest()}))
