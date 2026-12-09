from pathlib import Path
import csv,json,hashlib,zipfile,re,shutil,sys
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;D=BASE/'knowledge-deliverables';D.mkdir(exist_ok=True)
docs=['Executive-Decision-Brief.md','CabinetInventory.md','DetailedFolderRecordDirectory.md','docs/Master-Catalog-Specification.md','docs/Universal-Filing-Standards.md','docs/Knowledge-Relationship-Map.md','Application-Retrieval-Guide.md','Research-Integration.md','sourceaudit.md','Missing-Information-And-Acquisition.md','Storage-And-Infrastructure-Decision.md','resources.md','Preservation-And-Reuse-Register.md','Proof-Validation-And-Limits.md','Knowledge-First-Roadmap.md']
slugs={Path(x).name:re.sub(r'[^a-z0-9 -]','',(ROOT/x).read_text().splitlines()[0].removeprefix('# ').lower()).replace(' ','-') for x in docs}
parts=['# College Football Analytics — Master Knowledge Architecture\n\nOwner-approved knowledge-first direction. December 7, 2026. Comprehensive design and bounded local proof; production and new hosted resources untouched.\n\nSee README.md in the package for the complete deliverable index, implementation and reproduction commands.\n']
for name in docs:
 body=(ROOT/name).read_text()
 for filename,slug in slugs.items():body=re.sub(r'\((?:docs/)?'+re.escape(filename)+r'\)', '(#'+slug+')',body)
 parts.append('\n\n---\n\n'+body)
(ROOT/'Master-Knowledge-Architecture.md').write_text(''.join(parts))
# Requirements remain original cells plus append-only new mapping.
old=BASE/'prior/foundation-poc/hosted-validation/Requirements-Hosted-Validation.csv';original=list(csv.DictReader(old.open()));new=list(csv.DictReader((ROOT/'Requirements-Knowledge-Traceability.csv').open()));assert len(original)==len(new)==104;assert all(all(a[k]==b[k] for k in a) for a,b in zip(original,new))
sys.path.insert(0,str(ROOT/'proof'));from catalog import KINDS
(ROOT/'results/Prototype-Scope.json').write_text(json.dumps({'logical_cabinets':15,'target_drawers':45,'target_record_types':162,'prototype_envelope_kinds':KINDS,'warning':'Generic kinds and a few typed validators are not162 implemented acquisition/validation schemas','unit_tests':28,'independent_unit_tests':12,'http_assertions':18,'hosted_resources_created':0,'paid_services_created':0,'actual_five_minute_SLO':'Insufficient evidence'},indent=2))
def keep(p):
 r=p.relative_to(ROOT)
 return p.is_file() and '__pycache__' not in r.parts and 'runtime' not in r.parts and r.parts[:2]!=('audit-evidence','source') and r.as_posix()!='audit-evidence/source.tar.gz' and p.name!='Package-Manifest.json' and p.suffix not in ('.pyc','.sqlite','.db')
files=sorted(p for p in ROOT.rglob('*') if keep(p));selected=[]
for name in ['hosted-validation/Requirements-Hosted-Validation.csv','hosted-validation/parity/Latest-Production-Parity.md','continuation/portability/Numerical-Environment-Lock.json','continuation/portability/Runtime-Acquisition-Lock.json','results/pass_b/P3-receipt.json','results/pass_b/P3-measurements.json']:
 p=BASE/'prior/foundation-poc'/name
 if p.exists():selected.append(p)
selected+=list((BASE/'prior/continuation-inputs').glob('*.md'))
m={'source_commit':'c517803eea0242124cb61c89e1e2370f026bed99','production_changes':0,'hosted_resources_created':0,'scope':'knowledge-first design plus local standard-library proof','files':{str(p.relative_to(BASE)):{'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in files+selected},'exclusions':['complete source checkout and compressed archive','generated SQLite/WAL and content-object copies (reproducible with demo.py)','Python caches','binary runtimes and original full prior package']}
manifest=ROOT/'Package-Manifest.json';manifest.write_text(json.dumps(m,indent=2));files.append(manifest)
zpath=D/'College-Football-Analytics-Master-Knowledge-Architecture.zip'
with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED) as z:
 for p in files+selected:z.write(p,str(p.relative_to(BASE)))
with zipfile.ZipFile(zpath) as z:
 assert z.testzip() is None
 for path,v in m['files'].items():assert hashlib.sha256(z.read(path)).hexdigest()==v['sha256'],path
for name in ['Executive-Decision-Brief.md','Master-Knowledge-Architecture.md','Knowledge-Catalog-Preview.html','Requirements-Knowledge-Traceability.csv']:shutil.copy2(ROOT/name,D/name)
print(json.dumps({'archive':str(zpath),'bytes':zpath.stat().st_size,'files':len(files)+len(selected),'sha256':hashlib.sha256(zpath.read_bytes()).hexdigest()}))
