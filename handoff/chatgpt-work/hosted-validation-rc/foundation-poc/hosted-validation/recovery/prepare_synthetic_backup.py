"""Prepare a secret-free synthetic-only proof bundle. No external upload or keys."""
import hashlib,json,pathlib,shutil,subprocess,sys,time,zipfile
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[1]
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
VERIFY='''import hashlib,importlib.util,json,pathlib,sys
root=pathlib.Path(sys.argv[1]);manifest=json.loads((root/'Manifest.json').read_bytes())
for name,entry in manifest['files'].items():
 data=(root/name).read_bytes();assert len(data)==entry['bytes'] and hashlib.sha256(data).hexdigest()==entry['sha256']
spec=importlib.util.spec_from_file_location('fixture_method',root/'model.py');m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
p=json.loads((root/'Synthetic-Predictions.json').read_bytes());margin=m.model_home_margin(p['home_rating'],p['away_rating']);assert margin==p['home_margin'] and m.win_probability_from_rating_gap(margin)==p['home_win_probability']
facts=json.loads((root/'Synthetic-Facts.json').read_bytes());assert facts['fixture_only'] is True
print(json.dumps({'passed':True,'files':len(manifest['files']),'source_scope':'synthetic fixtures and public owner code only','forecast_formula_exact':True}))
'''
def main():
 start=time.perf_counter();primary=HERE/'synthetic-preparation';restored=HERE/'synthetic-restored'
 for p in [primary,restored]:
  if p.exists():shutil.rmtree(p)
 primary.mkdir();objects={
 'Synthetic-Facts.json':canon({'fixture_only':True,'schema':'synthetic-facts/1','sequence':1,'games':[{'game_id':'fixture-game-1','home_id':'fixture-school-A','away_id':'fixture-school-B','home_score':24,'away_score':17,'state':'verified_fixture'}]}),
 'Synthetic-Identities.json':canon({'fixture_only':True,'schools':[{'id':'fixture-school-A','name':'Fictional School A'},{'id':'fixture-school-B','name':'Fictional School B'}],'people':[{'id':'fixture-person-1','name':'Fictional Athlete One'}]}),
 'Synthetic-Research.json':canon({'fixture_only':True,'finding':'Controlled null-result record for backup integrity; no football conclusion','status':'null_fixture'}),
 'Synthetic-Publication.json':canon({'fixture_only':True,'schema':'synthetic-manifest/1','sequence':1,'facts':'Synthetic-Facts.json'}),
 'Synthetic-Predictions.json':canon({'fixture_only':True,'disclaimer':'Not a real game, official forecast or authentic historical prediction','home_rating':10.0,'away_rating':0.0,'home_margin':13.0,'home_win_probability':1.0/(1.0+10.0**(-13.0/18.0))}),
 'model.py':(ROOT/'upstream/src/cfb_analytics/model.py').read_bytes(),
 'verify_synthetic_bundle.py':VERIFY.encode(),
 'README.md':b'# Synthetic-only recovery proof\n\nThis bundle has fictional fixtures and public owner code only. No actual athlete data, source snapshots, private keys, passphrases, credentials or production state. It needs no encryption or owner key custody.\n\nVerify after extraction: python verify_synthetic_bundle.py .\n\nA copy saved outside GitHub could support a fixture restore if GitHub is unavailable. It does not establish recovery of the real institution, an external provider restore, account recovery or a durable backup schedule.\n'}
 for name,b in objects.items():(primary/name).write_bytes(b)
 manifest={'scope':'Synthetic fixtures/public owner code only; no sensitive or private-source information','packet_id':'CFA-FOUNDATION-HOSTED-PROOF-1','files':{name:{'bytes':len(b),'sha256':sha(b)} for name,b in objects.items()}}
 (primary/'Manifest.json').write_bytes(canon(manifest));bundle=HERE/'Synthetic-Only-Recovery-Pilot.zip'
 with zipfile.ZipFile(bundle,'w',zipfile.ZIP_DEFLATED) as z:
  for p in sorted(primary.iterdir()):z.write(p,p.name)
 assert bundle.stat().st_size<100_000_000
 # Exact loss of the local preparation directory before independent subprocess restore verification.
 shutil.rmtree(primary);restored.mkdir()
 with zipfile.ZipFile(bundle) as z:z.extractall(restored)
 r=subprocess.run([sys.executable,str(restored/'verify_synthetic_bundle.py'),str(restored)],capture_output=True,text=True,timeout=10);assert r.returncode==0,r.stderr
 receipt={'outcome':'Passed — local synthetic-only bundle loss/restore','bundle':bundle.name,'bundle_bytes':bundle.stat().st_size,'bundle_sha256':sha(bundle.read_bytes()),'restored_manifest_sha256':sha((restored/'Manifest.json').read_bytes()),'independent_subprocess_result':json.loads(r.stdout),'primary_preparation_removed':not primary.exists(),'wall_seconds':time.perf_counter()-start,'persistent_encryption_keys':0,'source_data_requests':0,'external_backup_writes':0,'scope_limit':'No external copy/readback yet. An independent Library copy is provider-separated from GitHub but still requires access to the owner ChatGPT account. Not actual institutional data disaster recovery.','implementation_sha256':sha(pathlib.Path(__file__).read_bytes())}
 (HERE/'Synthetic-Only-Recovery-Receipt.json').write_bytes(canon(receipt)+b'\n');print(json.dumps(receipt))
if __name__=='__main__':main()
