from pathlib import Path
import hashlib,json,zipfile,shutil
ROOT=Path(__file__).resolve().parents[2];BASE=ROOT/'foundation-poc';C=BASE/'continuation';D=ROOT/'continuation-deliverables'
D.mkdir(exist_ok=True)
def keep(p):
 rel=p.relative_to(C)
 return p.is_file() and not any(x in ('__pycache__','python311','runtime','venv') for x in rel.parts) and p.suffix not in ('.gz','.sqlite','.db','.pyc') and not p.name.endswith('.tar.gz')
files=sorted(p for p in C.rglob('*') if keep(p) and p.name!='Continuation-Manifest.json')
manifest={'scope':'nonproduction controlled continuation','source_snapshot':'439da36db801434d832fc915dbe69f8a7468cbe2','current_readonly_reference':'793f150bb2c9998db44df019641c97a1fe3e42bc','files':{str(p.relative_to(BASE)):{'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in files},'exclusions':['downloaded binary runtime','generated databases','disposable restore/work directories','virtual environments'],'prior_package_sha256':hashlib.sha256((ROOT/'deliverables/College-Football-Analytics-Controlled-Proofs.zip').read_bytes()).hexdigest()}
m=C/'Continuation-Manifest.json';m.write_text(json.dumps(manifest,indent=2));files.append(m)
zpath=D/'College-Football-Analytics-Validation-Continuation.zip'
with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED) as z:
 with zipfile.ZipFile(ROOT/'deliverables/College-Football-Analytics-Controlled-Proofs.zip') as old:
  for item in old.infolist():z.writestr(item.filename,old.read(item))
 for p in files:z.write(p,str(p.relative_to(ROOT)))
 for p in (ROOT/'continuation-inputs').glob('*.md'):z.write(p,'continuation-inputs/'+p.name)
for src,name in [(C/'Continuation-Decision.md','Continuation-Decision.md'),(C/'hosting/Hosting-Approval-Proposal.md','Hosting-Approval-Proposal.md'),(C/'recovery/Recovery-Approval-Proposal.md','Recovery-Approval-Proposal.md'),(C/'Reconstruction-Roadmap.md','Reconstruction-Roadmap.md'),(C/'Requirements-Continuation.csv','Requirements-Continuation.csv')]:shutil.copy2(src,D/name)
with zipfile.ZipFile(zpath) as z:assert z.testzip() is None
print(json.dumps({'path':str(zpath),'bytes':zpath.stat().st_size,'continuation_files':len(files),'sha256':hashlib.sha256(zpath.read_bytes()).hexdigest()}))
