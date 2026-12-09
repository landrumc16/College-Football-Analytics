"""Sterile restore worker: kernel denies file opens/IP sockets after trusted imports.
Only encrypted backup FD, output FDs, stdin/stdout/stderr and prebound loopback listener survive.
"""
import multiprocessing.popen_fork,multiprocessing.connection
import base64,ctypes,dataclasses,errno,gzip,hashlib,http.server,json,math,multiprocessing,os,platform,resource,socket,socketserver,sqlite3,sys,threading,time,types
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def digest(b):return hashlib.sha256(b).hexdigest()
class Filter(ctypes.Structure):_fields_=[('code',ctypes.c_ushort),('jt',ctypes.c_ubyte),('jf',ctypes.c_ubyte),('k',ctypes.c_uint)]
class Program(ctypes.Structure):_fields_=[('len',ctypes.c_ushort),('filter',ctypes.POINTER(Filter))]
def seal():
 if platform.machine()!='x86_64':raise RuntimeError('seccomp syscall table only reviewed on x86_64')
 # audit architecture, then reject every file-open syscall. Socket domains other than AF_UNIX denied.
 b=[(0x20,0,0,4),(0x15,1,0,0xc000003e),(0x06,0,0,0x80000000),(0x20,0,0,0)]
 for n in [2,85,257,437]:b.extend([(0x15,0,1,n),(0x06,0,0,0x50000|errno.EPERM)])
 for n in [41,53]:
  b.extend([(0x15,0,4,n),(0x20,0,0,16),(0x15,1,0,socket.AF_UNIX),(0x06,0,0,0x50000|errno.EPERM),(0x06,0,0,0x7fff0000)])
 b.append((0x06,0,0,0x7fff0000));a=(Filter*len(b))(*[Filter(*x) for x in b]);l=ctypes.CDLL(None,use_errno=True)
 if l.prctl(38,1,0,0,0) or l.prctl(22,2,ctypes.byref(Program(len(b),a))):raise OSError(ctypes.get_errno(),'seccomp installation failed')

def read_fd(fd):
 out=[];pos=0
 while True:
  b=os.pread(fd,65536,pos)
  if not b:return b''.join(out)
  out.append(b);pos+=len(b)

def model_outputs(method,facts):
 m=types.ModuleType('restored_model');sys.modules[m.__name__]=m;exec(compile(method,'<restored-backup-model>','exec'),m.__dict__)
 rows=json.loads(facts)['rankings'];out=[]
 for a,b in zip(rows[:16],rows[1:17]):
  for neutral in [False,True]:
   margin=m.model_home_margin(a['rating'],b['rating'],neutral=neutral)
   out.append({'home':a['team'],'away':b['team'],'neutral':neutral,'margin':margin,'probability':m.win_probability_from_rating_gap(margin)})
 return out

def independent_reader(reader_fds,expected_manifest,pipe):
 # Separate OS process; fetches bytes through actual loopback HTTP using preconnected descriptors and verifies physical output FDs indirectly.
 cache={}
 def fetch(route):
  if route in cache:return cache[route]
  print('reader requesting '+route,file=sys.stderr,flush=True)
  s=socket.socket(fileno=reader_fds[route]);s.settimeout(3);s.sendall(('GET '+route+' HTTP/1.0\r\nHost: isolated\r\n\r\n').encode());data=b''
  while True:
   b=s.recv(65536)
   if not b:break
   data+=b
  s.close();head,body=data.split(b'\r\n\r\n',1)
  if b'200 OK' not in head:raise AssertionError(head)
  cache[route]=body
  return body
 try:
  manifest=json.loads(fetch('/manifest.json'));assert manifest==expected_manifest
  results={}
  for route,entry in manifest['files'].items():
   body=fetch(route);assert digest(body)==entry['sha256'];results[route]={'sha256':digest(body),'bytes':len(body)}
  facts=json.loads(fetch('/current-facts.json'));assert facts['sequence']==2 and facts['journal_replayed']==1
  pipe.send({'passed':True,'pid':os.getpid(),'routes':results,'fact_count':len(facts['games'])})
 except BaseException as e:pipe.send({'passed':False,'error':repr(e)})
 finally:pipe.close()

def main():
 cfg=json.loads(sys.stdin.buffer.readline());key=base64.b64decode(cfg.pop('key'))
 # Warm standard library and cryptographic runtime before the FS-open restriction; no primary data is read.
 AESGCM(bytes(32)).decrypt(bytes(12),AESGCM(bytes(32)).encrypt(bytes(12),b'warm',None),None)
 c=sqlite3.connect(':memory:');c.close()
 keep={0,1,2,cfg['backup_fd'],cfg['listener_fd']}|set(cfg['write_fds'].values())|set(cfg['read_fds'].values())|set(cfg['reader_fds'].values())
 inherited=[int(x) for x in os.listdir('/proc/self/fd') if x.isdigit()]
 for fd in inherited:
  if fd not in keep:
   try:os.close(fd)
   except OSError:pass
 seal();start=time.perf_counter();denied={};print('sealed',file=sys.stderr,flush=True)
 for path in cfg['denied_paths']:
  try:open(path,'rb');raise AssertionError('unexpected file read '+path)
  except PermissionError:denied[path]='EPERM'
 for domain in [socket.AF_INET,socket.AF_INET6]:
  try:socket.socket(domain,socket.SOCK_STREAM);raise AssertionError('IP socket allowed')
  except PermissionError:denied['socket_domain_'+str(domain)]='EPERM'
 envelope=json.loads(read_fd(cfg['backup_fd']));aad=canonical(envelope['header']);plaintext=AESGCM(key).decrypt(base64.b64decode(envelope['nonce']),base64.b64decode(envelope['ciphertext']),aad);pack=json.loads(gzip.decompress(plaintext))
 assert digest(canonical(pack['manifest']))==envelope['header']['manifest_sha256']
 print('decrypted',file=sys.stderr,flush=True);restored={}
 for name,entry in pack['manifest'].items():
  assert name in cfg['write_fds'];b=base64.b64decode(pack['objects'][name]);assert digest(b)==entry['sha256'];restored[name]=b
  fd=cfg['write_fds'][name];os.write(fd,b);os.fsync(fd)
 assert set(restored)==set(pack['objects'])
 # Verify actual on-disk objects through separately opened read-only descriptors, not merely in-memory plaintext.
 assert all(digest(read_fd(cfg['read_fds'][name]))==entry['sha256'] for name,entry in pack['manifest'].items())
 print('objects restored',file=sys.stderr,flush=True);model=model_outputs(restored['methodology.py'],restored['facts.json']);assert model==cfg['expected_model_outputs']
 stats=json.loads(gzip.decompress(restored['statistics.json.gz']))['rows'];db=sqlite3.connect(':memory:');db.execute('pragma temp_store=memory');db.execute('create table stats(season int,team text,pf int,pa int)');db.executemany('insert into stats values(?,?,?,?)',[(r['season'],r['team'],r['pf'],r['pa']) for r in stats]);agg=[list(x) for x in db.execute('select season,team,count(*),sum(pf),sum(pa) from stats group by season,team order by season,team')];db.close();assert agg==cfg['expected_stat_aggregates']
 db=sqlite3.connect(':memory:');db.deserialize(restored['hotfacts.sqlite']);journal=json.loads(restored['facts-journal.json']);
 for event in journal:db.execute('insert into games values(?,?,?,?,?,?,?)',(event['game_id'],event['home'],event['away'],event['home_score'],event['away_score'],event['state'],event['sequence']))
 games=[dict(zip(['game_id','home','away','home_score','away_score','state','sequence'],r)) for r in db.execute('select * from games order by game_id')];db.close()
 current=canonical({'sequence':2,'journal_replayed':len(journal),'games':games});fd=cfg['write_fds']['current-facts.json'];os.write(fd,current);os.fsync(fd)
 routes={'/current-facts.json':'current-facts.json','/forecasts.json':'forecasts.json','/research.json':'research.json','/identities.json':'team-identities.json'}
 manifest={'schema':'recovery-reader/1','sequence':2,'files':{route:{'sha256':digest(read_fd(cfg['read_fds'][name])),'bytes':len(read_fd(cfg['read_fds'][name]))} for route,name in routes.items()}}
 raw_manifest=canonical(manifest);os.write(cfg['write_fds']['public-manifest.json'],raw_manifest);os.fsync(cfg['write_fds']['public-manifest.json'])
 print('analytics restored',file=sys.stderr,flush=True)
 class Handler(http.server.BaseHTTPRequestHandler):
  def log_message(self,*a):pass
  def do_GET(self):
   print('server handling '+self.path,file=sys.stderr,flush=True)
   name='public-manifest.json' if self.path=='/manifest.json' else routes.get(self.path)
   if name is None:self.send_error(404);return
   body=read_fd(cfg['read_fds'][name]);self.send_response(200);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
 server_type=http.server.HTTPServer if cfg['server_mode']=='sequential' else http.server.ThreadingHTTPServer
 server=object.__new__(server_type);socketserver.BaseServer.__init__(server,tuple(cfg['server_address']),Handler);server.socket=socket.socket(fileno=cfg['listener_fd']);server.server_name='isolated';server.server_port=cfg['server_address'][1]
 thread=threading.Thread(target=server.serve_forever,daemon=True)
 print('server ready',file=sys.stderr,flush=True)
 rfd,wfd=os.pipe();pid=os.fork()
 if pid==0:
  os.close(rfd)
  class Pipe:
   def send(self,v):os.write(wfd,canonical(v))
   def close(self):os.close(wfd)
  independent_reader(cfg['reader_fds'],manifest,Pipe());os._exit(0)
 os.close(wfd);thread.start();os.waitpid(pid,0);verification=json.loads(os.read(rfd,65536));os.close(rfd);assert verification['passed'],verification
 server.shutdown();thread.join();
 print(json.dumps({'passed':True,'restore_pid':os.getpid(),'independent_reader':verification,'kernel_denials':denied,'only_preopened_fds':sorted(keep),'all_original_object_hashes_equal':True,'model_outputs_equal':True,'model_cases':len(model),'statistical_aggregates_equal':True,'statistical_groups':len(agg),'forecast_sha256':digest(restored['forecasts.json']),'recovery_seconds_including_public_reader':time.perf_counter()-start,'peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,'network_scope':'Preconnected loopback HTTP descriptors only; new IP socket creation denied in kernel','primary_fs_access':'all file-open syscalls denied after trusted imports; backup/output access only through inherited descriptors','server_mode':cfg['server_mode']}))
if __name__=='__main__':main()
