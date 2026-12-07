"""Prepare only the owner-authorized pinned public repository snapshot; no provider requests."""
from pathlib import Path
import hashlib,json,tarfile,urllib.request
p=Path(__file__).resolve().parent;lock=json.loads((p/'source-acquisition.json').read_text());tree=json.loads((p/'expected-source-tree.json').read_text());dest=p/'source.tar.gz'
if not dest.exists():
 count=0
 with urllib.request.urlopen(lock['url'],timeout=60) as r,dest.open('wb') as out:
  while chunk:=r.read(1024*1024):
   count+=len(chunk)
   if count>100000000:raise RuntimeError('source download exceeds100MB bound')
   out.write(chunk)
assert dest.stat().st_size==lock['bytes'];assert hashlib.sha256(dest.read_bytes()).hexdigest()==lock['archive_sha256']
with tarfile.open(dest) as archive:archive.extractall(p/'source',filter='data')
roots=[x for x in (p/'source').iterdir() if x.is_dir()];assert len(roots)==1
for row in tree['blobs']:
 b=(roots[0]/row['path']).read_bytes();assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\x00'+b).hexdigest()==row['sha'],row['path']
print(roots[0])
