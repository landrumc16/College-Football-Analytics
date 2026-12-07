"""Owner-held RSA recipient backup envelope. No external I/O, service credentials or key escrow.
Requires cryptography. keygen/decrypt ask through the owner's local terminal only.
"""
from __future__ import annotations
import argparse,base64,getpass,hashlib,json,os,pathlib,secrets,sys,time
from cryptography.hazmat.primitives import hashes,serialization
from cryptography.hazmat.primitives.asymmetric import padding,rsa
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.exceptions import InvalidTag
SCHEMA='cfa-owner-recipient-backup/1';CAP=50_000_000

def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def digest(b):return hashlib.sha256(b).hexdigest()
def b64(b):return base64.b64encode(b).decode()
def un64(s):return base64.b64decode(s,validate=True)
def public_id(key):return digest(key.public_bytes(serialization.Encoding.DER,serialization.PublicFormat.SubjectPublicKeyInfo))
def oaep():return padding.OAEP(mgf=padding.MGF1(algorithm=hashes.SHA256()),algorithm=hashes.SHA256(),label=SCHEMA.encode())
def check_public(key):
 if not isinstance(key,rsa.RSAPublicKey) or key.key_size<3072:raise ValueError('RSA public recipient must have at least3072bits')
def encrypt_objects(objects,public,packet_id):
 check_public(public)
 if sum(map(len,objects.values()))>CAP:raise ValueError('plaintext export cap exceeded')
 key=secrets.token_bytes(32);nonces=set();header={'schema':SCHEMA,'packet_id':packet_id,'recipient_public_sha256':public_id(public),'content_algorithm':'AES-256-GCM','key_wrap':'RSA-OAEP-SHA256','rsa_bits':public.key_size};entries={}
 for name,data in sorted(objects.items()):
  _safe_name(name);nonce=secrets.token_bytes(12)
  if nonce in nonces:raise ValueError('nonce collision; refuse export')
  nonces.add(nonce);meta={'name':name,'sha256':digest(data),'bytes':len(data)};aad=canon({'header':header,'object':meta});entries[name]={'metadata':meta,'nonce':b64(nonce),'ciphertext':b64(AESGCM(key).encrypt(nonce,data,aad))}
 envelope={'header':header,'wrapped_key':b64(public.encrypt(key,oaep())),'objects':entries}
 if len(canon(envelope))>CAP:raise ValueError('encrypted export exceeds50MBpilot snapshot cap')
 return envelope

def decrypt_objects(envelope,private):
 if not isinstance(private,rsa.RSAPrivateKey) or private.key_size<3072:raise ValueError('expected RSA3072+private key')
 header=envelope['header']
 if header['schema']!=SCHEMA or header['recipient_public_sha256']!=public_id(private.public_key()):raise ValueError('wrong recipient or schema')
 key=private.decrypt(un64(envelope['wrapped_key']),oaep())
 if len(key)!=32:raise ValueError('invalid data key')
 restored={};nonces=set()
 for name,entry in envelope['objects'].items():
  _safe_name(name);meta=entry['metadata'];nonce=un64(entry['nonce'])
  if meta['name']!=name or len(nonce)!=12 or nonce in nonces:raise ValueError('unsafe object metadata/nonce')
  nonces.add(nonce);data=AESGCM(key).decrypt(nonce,un64(entry['ciphertext']),canon({'header':header,'object':meta}))
  if len(data)!=meta['bytes'] or digest(data)!=meta['sha256']:raise ValueError('object checksum mismatch')
  restored[name]=data
 if sum(map(len,restored.values()))>CAP:raise ValueError('restored bytes exceed pilot cap')
 return restored

def _safe_name(name):
 p=pathlib.PurePosixPath(name)
 if not name or p.is_absolute() or '..' in p.parts or '\\' in name or any(x in ['', '.'] for x in name.split('/')):raise ValueError('unsafe relative object name')

def write_new(path,data,private=False):
 path=pathlib.Path(path);fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600 if private else 0o644)
 try:
  with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
 except BaseException:
  path.unlink(missing_ok=True);raise

def keygen(args):
 pw=getpass.getpass('New recovery-key passphrase (local terminal; never paste into chat): ')
 if len(pw)<14:raise ValueError('Use at least14characters in recovery passphrase')
 if pw!=getpass.getpass('Confirm recovery-key passphrase: '):raise ValueError('passphrases differ')
 if pathlib.Path(args.private_key).resolve()==pathlib.Path(args.public_key).resolve():raise ValueError('separate private/public files required')
 key=rsa.generate_private_key(public_exponent=65537,key_size=3072);private=key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.BestAvailableEncryption(pw.encode()));public=key.public_key().public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo)
 # Refuse overwrite; encrypted private file is created with0600. Owner makes a separate offline recovery copy.
 write_new(args.private_key,private,True);write_new(args.public_key,public)
 print(json.dumps({'recipient_public_sha256':public_id(key.public_key()),'rsa_bits':3072,'private_key_encrypted':True,'share_only':'public PEM and its fingerprint; keep private key/passphrase off chat and Cloudflare'}))

def encrypt(args):
 public=serialization.load_pem_public_key(pathlib.Path(args.recipient).read_bytes());check_public(public);root=pathlib.Path(args.source_dir).resolve();manifest=json.loads(pathlib.Path(args.manifest).read_bytes());objects={}
 for name,entry in manifest.items():
  _safe_name(name);path=root/name
  if path.is_symlink() or root not in path.resolve().parents:raise ValueError('object escapes source directory')
  data=path.read_bytes()
  if digest(data)!=entry['sha256'] or len(data)!=entry['bytes']:raise ValueError('input manifest mismatch '+name)
  objects[name]=data
 envelope=encrypt_objects(objects,public,args.packet_id);raw=canon(envelope);write_new(args.output,raw,True)
 print(json.dumps({'bytes':len(raw),'objects':len(objects),'recipient_public_sha256':public_id(public),'envelope_sha256':digest(raw),'producer_identity_authenticated':False}))

def decrypt(args):
 raw=pathlib.Path(args.envelope).read_bytes()
 if len(raw)>CAP or digest(raw)!=args.expected_envelope_sha256:raise ValueError('envelope differs from independently retained expected hash or cap')
 pw=getpass.getpass('Recovery-key passphrase (local terminal only): ');private=serialization.load_pem_private_key(pathlib.Path(args.private_key).read_bytes(),password=pw.encode());objects=decrypt_objects(json.loads(raw),private);target=pathlib.Path(args.output_dir)
 if target.exists():raise ValueError('restore requires a new empty directory')
 target.mkdir(parents=True,mode=0o700)
 for name,data in objects.items():path=target/name;path.parent.mkdir(parents=True,exist_ok=True);write_new(path,data,True)
 print(json.dumps({'restored_objects':len(objects),'restored_bytes':sum(map(len,objects.values())),'envelope_sha256':digest(raw),'recipient_public_sha256':public_id(private.public_key())}))

def selftest():
 start=time.perf_counter();key1=rsa.generate_private_key(public_exponent=65537,key_size=3072);key2=rsa.generate_private_key(public_exponent=65537,key_size=3072);objects={'facts.json':b'{"verified":true}','methodology.txt':b'unchanged-local-method','forecasts.json':b'{"immutable":true}'}
 public_pem=key1.public_key().public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo);public_only=serialization.load_pem_public_key(public_pem);env=encrypt_objects(objects,public_only,'CFA-FOUNDATION-HOSTED-PROOF-1');assert decrypt_objects(env,key1)==objects
 assertions={'rsa3072_public_only_encrypt':True,'exact_plaintext_roundtrip':True,'random_nonce_per_object':len({e['nonce'] for e in env['objects'].values()})==len(objects),'private_key_persisted':False}
 try:decrypt_objects(env,key2);raise AssertionError('wrong recipient accepted')
 except ValueError:assertions['wrong_recipient_rejected']=True
 try:key2.decrypt(un64(env['wrapped_key']),oaep());raise AssertionError('wrong OAEP private key accepted')
 except ValueError:assertions['wrong_oaep_private_key_rejected']=True
 for label,tampered in [('tampered_ciphertext',json.loads(canon(env))),('tampered_aad',json.loads(canon(env)))]:
  e=tampered['objects']['facts.json']
  if label=='tampered_ciphertext':v=bytearray(un64(e['ciphertext']));v[-1]^=1;e['ciphertext']=b64(v)
  else:e['metadata']['sha256']='0'*64
  try:decrypt_objects(tampered,key1);raise AssertionError('tampered object accepted')
  except InvalidTag:assertions[label+'_rejected']=True
 # Encrypted PKCS8 roundtrip uses an ephemeral local passphrase only; it is not the owner's key.
 pw=secrets.token_bytes(32);encrypted=key1.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.BestAvailableEncryption(pw));reopened=serialization.load_pem_private_key(encrypted,pw);assert decrypt_objects(env,reopened)==objects;assertions['encrypted_private_key_memory_roundtrip']=True
 return {'outcome':'Passed — bounded ephemeral public-recipient envelope test','assertions':assertions,'wall_seconds':time.perf_counter()-start,'envelope_bytes':len(canon(env)),'objects':len(objects),'implementation_sha256':digest(pathlib.Path(__file__).read_bytes()),'secret_persistence':'No test private key, passphrase or unwrapped AES key written to disk; only this nonsecret receipt may be retained','limits':['Owner has not supplied a real public recipient or verified offline private-key custody.','Encryption is not producer-authentication or append-only storage; independently trusted export hash still required.','No cloud credential or external storage write performed.']}

if __name__=='__main__':
 ap=argparse.ArgumentParser();sub=ap.add_subparsers(dest='command',required=True);p=sub.add_parser('keygen');p.add_argument('--private-key',required=True);p.add_argument('--public-key',required=True);p=sub.add_parser('encrypt');p.add_argument('--recipient',required=True);p.add_argument('--source-dir',required=True);p.add_argument('--manifest',required=True);p.add_argument('--output',required=True);p.add_argument('--packet-id',default='CFA-FOUNDATION-HOSTED-PROOF-1');p=sub.add_parser('decrypt');p.add_argument('--private-key',required=True);p.add_argument('--envelope',required=True);p.add_argument('--expected-envelope-sha256',required=True);p.add_argument('--output-dir',required=True);sub.add_parser('selftest');args=ap.parse_args()
 if args.command=='selftest':print(json.dumps(selftest(),indent=2))
 else:globals()[args.command](args)
