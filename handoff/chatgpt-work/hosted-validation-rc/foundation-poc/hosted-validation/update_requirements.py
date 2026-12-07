import csv,json,hashlib
from pathlib import Path
base=Path(__file__).resolve().parents[1];src=base/'continuation/Requirements-Continuation.csv';target=base/'hosted-validation/Requirements-Hosted-Validation.csv'
with src.open() as f:r=csv.DictReader(f);fields=r.fieldnames;rows=list(r)
for row in rows:
 links=row['Linked Experiments'];notes=[];gates=[]
 if 'P4'in links:notes.append('Latest source793f150 and independently served production payloads reproduced exactly under3.11.18; archives unchanged');gates.append('Future source/runtime changes need their own paired goldens')
 if 'P1'in links:notes.append('Thin Cloudflare Worker/D1 emulator contract passed; canonical seasons/idempotent batches/whole polls/replay protection implemented');gates.append('Actual hosted CPU, D1 concurrency, public end-to-end availability untested')
 if 'P2'in links:notes.append('Finite external observer and automatic cleanup prepared; owner-PC requirement removed');gates.append('Cloudflare account, dedicated public proof repository/access and actual fourteen elapsed days absent; real-event five-minute SLO insufficient evidence')
 if 'P7'in links:notes.append('Prior HTTP timeout diagnosed and corrected; isolated restore and separate reader passed');gates.append('External encrypted export/readback/key custody and account-loss recovery not demonstrated')
 if 'P5'in links:notes.append('Existing7department registry reused; append-only identity/provenance/ambiguity contracts passed synthetic tests');gates.append('No new real player crosswalk or autonomous research acceptance')
 if 'P6'in links:notes.append('Existing phase manifests preserved; hosted canonical seasonal membership extended');gates.append('Complete permanent annual application operation still unaccepted')
 row['Hosted Validation Status']='; '.join(notes) or 'Original assessment preserved; no new individual operational acceptance claim'
 row['Hosted Validation Evidence']='Hosted-Validation-Status.md; Acceptance-Update.csv; Evidence-Manifest.json'
 row['Hosted Validation Remaining Gate']='; '.join(gates) or 'Original product acceptance remains required'
with target.open('w') as f:w=csv.DictWriter(f,fieldnames=fields+['Hosted Validation Status','Hosted Validation Evidence','Hosted Validation Remaining Gate']);w.writeheader();w.writerows(rows)
with target.open() as f:new=list(csv.DictReader(f))
with src.open() as f:old=list(csv.DictReader(f))
assert len(new)==len(old)==104 and all(all(a[k]==b[k] for k in a) for a,b in zip(old,new))
(base/'hosted-validation/Requirements-Preservation.json').write_text(json.dumps({'rows':104,'all_prior_columns_preserved':True,'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'output_sha256':hashlib.sha256(target.read_bytes()).hexdigest()},indent=2))
