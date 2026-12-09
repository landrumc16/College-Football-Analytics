"""Bounded local acceptance tests. No cloud accounts, API calls or deployed schedules."""
from contextlib import contextmanager
from datetime import datetime,timezone
import hashlib
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import io
import os
import json
from pathlib import Path
import resource
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

import observer
import cleanup_cron
import publish_evidence
import guarded_segment


def fixture(base):
    facts={'schema':'hosted-facts/1','facts_revision':1,'season':2026,'games':[{'game_id':'synthetic-only','home_score':24,'away_score':21}]}
    raw=observer.canonical(facts)
    manifest={'schema':'hosted-facts-manifest/1','facts_revision':1,'season':2026,'facts_sha256':observer.digest(raw),
              'artifact':{'path':'/v1/facts?revision=1','sha256':observer.digest(raw)}}
    config={'manifest_url':base+'/v1/manifest','stop_at':observer.iso(time.time()+300)}
    return config,manifest,raw


class Tests(unittest.TestCase):
    def test_production_priority_is_read_only_and_fails_closed(self):
        class Response(io.BytesIO):
            def __enter__(self):return self
            def __exit__(self,*args):self.close()
        calls=[]
        def queued(req,**kwargs):
            calls.append(req)
            return Response(json.dumps({'total_count':1,'workflow_runs':[{'id':123}]}).encode())
        self.assertFalse(guarded_segment.production_queue('synthetic-token',queued)['allow'])
        self.assertEqual(len(calls),1);self.assertEqual(calls[0].get_method(),'GET')
        self.assertIn('/College-Football-Analytics/actions/runs?',calls[0].full_url)
        self.assertFalse(guarded_segment.production_queue(None,queued)['allow'])
        def unavailable(*args,**kwargs):raise PermissionError('synthetic unavailable')
        self.assertFalse(guarded_segment.production_queue('synthetic-token',unavailable)['allow'])
    def test_raw_hash_revision_and_unknown_event(self):
        config,manifest,raw=fixture('https://proof.example')
        def read(url,**kwargs):return (observer.canonical(manifest) if 'manifest' in url else raw),{'Cache-Control':'no-store'}
        result=observer.probe(config,read)
        self.assertEqual(result['outcome'],'verified');self.assertIsNone(result['actual_event_at'])
        self.assertFalse(result['actual_event_clock_independent']);self.assertTrue(result['ordinary_cache_path'])
    def test_hash_mismatch_rejected(self):
        config,manifest,raw=fixture('https://proof.example')
        result=observer.probe(config,lambda url,**kw:(observer.canonical(manifest) if 'manifest' in url else raw+b' ',{}))
        self.assertEqual(result['outcome'],'failed');self.assertIn('hash mismatch',result['error'])
    def test_cross_origin_refused_before_second_fetch(self):
        config,manifest,raw=fixture('https://proof.example');manifest['artifact']['path']='https://other.example/facts'
        calls=[]
        def read(url,**kw):calls.append(url);return observer.canonical(manifest),{}
        result=observer.probe(config,read);self.assertEqual(len(calls),1);self.assertEqual(result['outcome'],'failed')
    def test_stop_deadline_no_new_read(self):
        config,_,_=fixture('https://proof.example');config['stop_at']=observer.iso(time.time()-1);calls=[]
        result=observer.probe(config,lambda url,**kw:calls.append(url))
        self.assertEqual(calls,[]);self.assertEqual(result['error_type'],'PermissionError')
    def test_revision_and_season_rejected(self):
        for field,value in [('facts_revision',2),('season',2027)]:
            config,manifest,raw=fixture('https://proof.example');facts=json.loads(raw);facts[field]=value;raw=observer.canonical(facts)
            manifest['facts_sha256']=manifest['artifact']['sha256']=observer.digest(raw)
            result=observer.probe(config,lambda url,**kw:(observer.canonical(manifest) if 'manifest' in url else raw,{}))
            self.assertEqual(result['outcome'],'failed')
    def test_chain_append_and_tamper_detection(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'log.ndjson';c=observer.Chain(p,b'k'*32);c.append('first',value=1);c.append('second',value=2)
            self.assertEqual(observer.Chain(p,b'k'*32).sequence,2)
            p.write_text(p.read_text().replace('"value":1','"value":3'))
            with self.assertRaises(ValueError):observer.Chain(p,b'k'*32)
    def test_prospective_slots_include_real_time_gaps(self):
        config={'start_at':observer.iso(0),'stop_at':observer.iso(180),
                'event_windows':[{'start':observer.iso(60),'stop':observer.iso(120)}]}
        self.assertEqual(list(observer.expected_slots(config)),[0,60,90,120])
    def test_configuration_signature_and_duration(self):
        with tempfile.TemporaryDirectory() as d:
            key=Path(d)/'key';cfg=Path(d)/'config.json';now=time.time()
            argv=[sys.executable,str(Path(observer.__file__)),'configure','--config',str(cfg),'--key',str(key),'--start',observer.iso(now+60),'--stop',observer.iso(now+120),'--run-id','synthetic-config-test','--observer-id','local-test','--host-owner','test','--clock-source','synthetic test clock','--manifest-url','https://proof.example/v1/manifest']
            proc=subprocess.run(argv,capture_output=True,text=True,timeout=5);self.assertEqual(proc.returncode,0,proc.stderr)
            observer.signed_config(cfg,key)
            obj=json.loads(cfg.read_text());obj['config']['stop_at']=observer.iso(now+15*86400);cfg.write_text(json.dumps(obj))
            with self.assertRaises(ValueError):observer.signed_config(cfg,key)
    def test_control_plane_cleanup_mock(self):
        calls=[]
        class Response(io.BytesIO):
            def __enter__(self):return self
            def __exit__(self,*args):self.close()
        def mock(request,**kwargs):
            calls.append((request.method,request.data,request.full_url))
            return Response(json.dumps({'success':True,'result':{'schedules':[]}}).encode())
        result=cleanup_cron.cleanup('0'*32,'not-a-real-token',True,mock)
        self.assertTrue(result['control_plane_configuration_empty']);self.assertFalse(result['physical_propagation_verified'])
        self.assertEqual([c[0] for c in calls],['PUT','GET']);self.assertEqual(calls[0][1],b'[]')
        self.assertTrue(all('cfa-proof-scheduler/schedules' in c[2] for c in calls))
    def test_bundle_excludes_secret_and_has_caps(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/'observations.ndjson').write_text('{}\n');(p/'secret.key').write_text('DO-NOT-EXPORT')
            data=publish_evidence.make_bundle(p)
            import gzip
            self.assertNotIn(b'DO-NOT-EXPORT',gzip.decompress(data))
            (p/'observations.ndjson').write_bytes(os.urandom(1_100_000))
            with self.assertRaisesRegex(ValueError,'compressed segment cap'):
                publish_evidence.make_bundle(p)
            (p/'observations.ndjson').write_bytes(b'x'*8_000_001)
            with self.assertRaisesRegex(ValueError,'uncompressed segment cap'):
                publish_evidence.make_bundle(p)
    def test_actual_loopback_public_read_bounded_process(self):
        # Real separate-process HTTP reading, still entirely synthetic/loopback.
        _,manifest,raw=fixture('http://127.0.0.1')
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*_):pass
            def do_GET(self):
                data=observer.canonical(manifest) if self.path=='/v1/manifest' else raw
                self.send_response(200);self.send_header('Content-Type','application/json');self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(data)
        server=ThreadingHTTPServer(('127.0.0.1',0),Handler);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            with tempfile.TemporaryDirectory() as d:
                p=Path(d);cfg=p/'config';key=p/'key';out=p/'out';now=time.time()
                argv=[sys.executable,str(Path(observer.__file__)),'configure','--config',str(cfg),'--key',str(key),'--start',observer.iso(now-1),'--stop',observer.iso(now+60),'--run-id','synthetic-loopback','--observer-id','separate-local-process','--host-owner','test','--clock-source','local synthetic fixture','--manifest-url',f'http://127.0.0.1:{server.server_port}/v1/manifest','--synthetic-loopback-test']
                made=subprocess.run(argv,capture_output=True,text=True,timeout=5);self.assertEqual(made.returncode,0,made.stderr)
                ran=subprocess.run([sys.executable,str(Path(observer.__file__)),'run','--config',str(cfg),'--key',str(key),'--out',str(out),'--max-probes','1'],capture_output=True,text=True,timeout=5)
                self.assertEqual(ran.returncode,0,ran.stderr)
                c=observer.Chain(out/'observations.ndjson',key.read_bytes());reads=[r for r in c.records if r['kind']=='slot']
                self.assertEqual(len(reads),1);self.assertEqual(reads[0]['outcome'],'verified')
                summary=subprocess.run([sys.executable,str(Path(observer.__file__)),'summarize','--config',str(cfg),'--key',str(key),'--out',str(out)],capture_output=True,text=True,timeout=5)
                self.assertEqual(summary.returncode,0);self.assertFalse(json.loads(summary.stdout)['complete_fourteen_day_elapsed'])
        finally:server.shutdown();server.server_close()


if __name__=='__main__':
    t0=time.perf_counter();suite=unittest.defaultTestLoader.loadTestsFromTestCase(Tests)
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    receipt={'status':'Passed' if result.wasSuccessful() else 'Failed','tests_run':result.testsRun,
             'failures':len(result.failures),'errors':len(result.errors),'elapsed_seconds':time.perf_counter()-t0,
             'peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,
             'network':'loopback synthetic only; Cloudflare cleanup mocked; no GitHub/cloud writes',
             'hosted_soak_or_cleanup_verified':False,'implementation_hashes':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(Path(__file__).parent.glob('*.py'))}}
    Path(__file__).with_name('local-test-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    raise SystemExit(0 if result.wasSuccessful() else 1)
