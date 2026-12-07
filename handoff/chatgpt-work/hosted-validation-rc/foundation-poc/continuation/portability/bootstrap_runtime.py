"""Explicitly authorized runtime preparation only. No football requests or account creation."""
import hashlib,json,tarfile,urllib.request
from pathlib import Path
from urllib.parse import urlsplit
p=Path(__file__).resolve().parent;lock=json.loads((p/'Runtime-Acquisition-Lock.json').read_text());assert urlsplit(lock['url']).hostname=='github.com';dest=p/Path(urlsplit(lock['url']).path).name
if not dest.exists():
 with urllib.request.urlopen(lock['url'],timeout=90) as response,dest.open('wb') as out:
  while chunk:=response.read(1024*1024):out.write(chunk)
assert dest.stat().st_size==lock['size'];assert hashlib.sha256(dest.read_bytes()).hexdigest()==lock['sha256']
with tarfile.open(dest) as archive:archive.extractall(p/'python311',filter='data')
print('Trusted pinned runtime archive verified and extracted locally.')
