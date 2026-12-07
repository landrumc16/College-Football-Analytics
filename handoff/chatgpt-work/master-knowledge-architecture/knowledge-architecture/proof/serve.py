"""Read-only loopback owner-review server. Not an authenticated public deployment."""
import argparse,json
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlparse,parse_qs
from pathlib import Path
from catalog import Catalog,canonical

def serve(db,objects,port=0):
 catalog=Catalog(db,objects)
 class Handler(BaseHTTPRequestHandler):
  def log_message(self,*args):pass
  def do_GET(self):
   if self.headers.get('Host') not in {f'127.0.0.1:{self.server.server_port}',f'localhost:{self.server.server_port}'}:self.send_error(403);return
   u=urlparse(self.path);q=parse_qs(u.query)
   def arg(k,default=None):return q.get(k,[default])[0]
   try:
    public=u.path.startswith('/api/public/');path=u.path.replace('/api/public/','/api/',1) if public else u.path;audience='public' if public else 'internal'
    if path=='/api/record':v=catalog.resolve(arg('id'),version=int(arg('version')) if arg('version') else None,audience=audience,as_of=arg('as_of'))
    elif path=='/api/catalog':
     filters={k:[arg(k)] for k in ['school','season','subject','information_type','player','coach','period','competition','scheme','discipline','source','related_record'] if arg(k)}
     v=catalog.query(filters,text=arg('q',''),audience=audience)
    elif path=='/api/page':v=catalog.bundle(arg('page','Home'),school=arg('school'),season=arg('season'),audience=audience)
    elif u.path=='/':
     raw=(Path(__file__).resolve().parents[1]/'Knowledge-Catalog-Preview.html').read_bytes();self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.end_headers();self.wfile.write(raw);return
    else:self.send_error(404);return
    raw=canonical(v);self.send_response(200);self.send_header('Content-Type','application/json');self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.end_headers();self.wfile.write(raw)
   except (ValueError,TypeError) as e:self.send_error(400,str(e))
 return ThreadingHTTPServer(('127.0.0.1',port),Handler)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--db',required=True);p.add_argument('--objects',required=True);p.add_argument('--port',type=int,default=0);a=p.parse_args();s=serve(a.db,a.objects,a.port);print(json.dumps({'url':f'http://127.0.0.1:{s.server_port}','scope':'loopback read-only owner review'}),flush=True);s.serve_forever()
