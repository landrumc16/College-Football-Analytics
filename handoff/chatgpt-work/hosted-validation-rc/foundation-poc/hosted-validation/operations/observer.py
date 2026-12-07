"""Finite external public observer. No cloud token, control-plane writes or persistent scheduler.

Python 3.11+, standard library. Run this on a named existing owner host, not
inside the publisher. Config is HMAC-authenticated; logs are append-only by
this program and HMAC hash-chained, not physically immutable against an admin.
"""
from __future__ import annotations
import argparse
import bisect
from datetime import datetime, timezone
import hashlib
import hmac
import json
import os
from pathlib import Path
import platform
import secrets
import signal
import sys
import time
from urllib.parse import urljoin, urlparse
from urllib.request import Request, build_opener, HTTPRedirectHandler


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()


def utc(value):
    dt = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if dt.tzinfo is None: raise ValueError('timestamp must include timezone')
    return dt.timestamp()


def iso(value):
    return datetime.fromtimestamp(value, timezone.utc).isoformat()


def digest(value):
    return hashlib.sha256(value).hexdigest()


def private_write(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'xb') as f:
        try: os.chmod(path, 0o600)
        except OSError: pass
        f.write(data); f.flush(); os.fsync(f.fileno())


def signed_config(path, key_path):
    envelope = json.loads(Path(path).read_text())
    key = Path(key_path).read_bytes()
    payload = envelope['config']
    expected = hmac.new(key, canonical(payload), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, envelope['hmac_sha256']):
        raise ValueError('configuration authentication failed')
    start, stop = utc(payload['start_at']), utc(payload['stop_at'])
    if stop <= start or stop - start > 14 * 86400: raise ValueError('duration outside finite 14-day authorization')
    for window in payload.get('event_windows', []):
        if not start <= utc(window['start']) < utc(window['stop']) <= stop: raise ValueError('event window outside run')
    endpoint = urlparse(payload['manifest_url'])
    local = payload.get('synthetic_loopback_test', False) and endpoint.hostname in ('127.0.0.1', 'localhost')
    if endpoint.username or endpoint.password or (endpoint.scheme != 'https' and not local): raise ValueError('HTTPS endpoint required')
    if endpoint.fragment: raise ValueError('fragment forbidden')
    if not payload['clock_source'] or not payload['host_owner']: raise ValueError('named host/clock evidence required')
    return payload, key, digest(canonical(payload))


class Chain:
    def __init__(self, path, key):
        self.path, self.key = Path(path), key
        self.previous, self.sequence = '0' * 64, 0
        self.records = []
        if self.path.exists():
            for line in self.path.read_bytes().splitlines():
                row = json.loads(line)
                mac = row.pop('hmac_sha256')
                if row.get('previous') != self.previous or row.get('sequence') != self.sequence:
                    raise ValueError('log sequence/previous hash changed')
                if not hmac.compare_digest(mac, hmac.new(key, canonical(row), hashlib.sha256).hexdigest()):
                    raise ValueError('log authentication failed')
                row['hmac_sha256'] = mac
                self.previous, self.sequence = digest(canonical(row)), self.sequence + 1
                self.records.append(row)
    def append(self, kind, **data):
        row = {'sequence': self.sequence, 'previous': self.previous, 'kind': kind, **data}
        row['hmac_sha256'] = hmac.new(self.key, canonical(row), hashlib.sha256).hexdigest()
        raw = canonical(row) + b'\n'
        fd = os.open(self.path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
        try:
            os.write(fd, raw); os.fsync(fd)
        finally: os.close(fd)
        self.previous, self.sequence = digest(canonical(row)), self.sequence + 1
        self.records.append(row)
        return row


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise ValueError('redirect forbidden: endpoint change needs prospective configuration')


def fetch(url, timeout=5, maximum=262144):
    request = Request(url, headers={'User-Agent':'cfa-foundation-external-observer/1.0 (nonproduction public-read proof)',
                                   'Accept':'application/json'})
    with build_opener(NoRedirect).open(request, timeout=timeout) as response:
        raw = response.read(maximum + 1)
        if len(raw) > maximum: raise ValueError('public payload exceeded cap')
        if response.status != 200: raise ValueError('unexpected HTTP status')
        return raw, dict(response.headers)


def probe(config, fetcher=fetch):
    began, mono = time.time(), time.monotonic()
    result = {'public_read_started_at': iso(began), 'actual_event_at': None,
              'actual_event_clock_independent': False, 'ordinary_cache_path': True}
    try:
        def permitted_fetch(url):
            remaining = utc(config['stop_at']) - time.time()
            if remaining <= 0: raise PermissionError('STOP_AT reached; no new public read allowed')
            return fetcher(url,timeout=min(5,remaining),maximum=262144)
        manifest_bytes, headers = permitted_fetch(config['manifest_url'])
        manifest = json.loads(manifest_bytes)
        if manifest.get('schema') != 'hosted-facts-manifest/1': raise ValueError('unsupported manifest schema')
        revision = manifest['facts_revision']
        if type(revision) is not int or revision < 0: raise ValueError('invalid revision')
        expected = manifest['facts_sha256']
        artifact = manifest['artifact']
        if artifact['sha256'] != expected or len(expected) != 64: raise ValueError('manifest hash inconsistency')
        source = urlparse(config['manifest_url'])
        artifact_url = urljoin(config['manifest_url'], artifact['path'])
        target = urlparse(artifact_url)
        if (source.scheme, source.netloc) != (target.scheme, target.netloc): raise ValueError('cross-origin artifact forbidden')
        facts_bytes, facts_headers = permitted_fetch(artifact_url)
        if digest(facts_bytes) != expected: raise ValueError('immutable artifact hash mismatch')
        facts = json.loads(facts_bytes)
        # Envelope name is an integration contract; no silent fallback to an unrelated field.
        if facts.get('facts_revision') != revision: raise ValueError('manifest/facts revision mismatch')
        if manifest.get('season') is not None and facts.get('season') != manifest['season']:
            raise ValueError('manifest/facts season mismatch')
        result.update({'outcome':'verified','facts_revision':revision,'season':manifest.get('season'),
                       'facts_sha256':expected,'manifest_sha256':digest(manifest_bytes),
                       'public_read_completed_at':iso(time.time()),'manifest_bytes':len(manifest_bytes),'facts_bytes':len(facts_bytes),
                       'response_date':headers.get('Date'),'cache_control':headers.get('Cache-Control'),
                       'age':headers.get('Age'),'artifact_path':artifact['path']})
    except Exception as e:
        result.update({'outcome':'failed','error_type':type(e).__name__,'error':str(e)[:500],
                       'public_read_completed_at':iso(time.time())})
    result['elapsed_monotonic_seconds'] = time.monotonic() - mono
    return result


def expected_slots(config):
    start, stop = utc(config['start_at']), utc(config['stop_at'])
    windows = [(utc(w['start']),utc(w['stop'])) for w in config.get('event_windows',[])]
    # Freeze every potential due slot prospectively, anchored at START_AT.
    for index in range(int((stop - start) // 30)):
        due = start + index * 30
        if index % 2 == 0 or any(a <= due < b for a,b in windows): yield due


def run(args):
    config, key, config_hash = signed_config(args.config,args.key)
    out = Path(args.out); out.mkdir(parents=True,exist_ok=True)
    lock = out/'observer.lock'
    try: fd = os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    except FileExistsError: raise RuntimeError('observer lock exists; verify no process and preserve evidence before manual unlock')
    os.write(fd,str(os.getpid()).encode()); os.close(fd)
    stop_requested = False
    def stop_signal(*_):
        nonlocal stop_requested
        stop_requested = True
    for name in ('SIGINT','SIGTERM'):
        if hasattr(signal,name): signal.signal(getattr(signal,name),stop_signal)
    try:
        chain = Chain(out/'observations.ndjson',key)
        chain.append('process_start',at=iso(time.time()),config_sha256=config_hash,
                     host=platform.platform(),python=platform.python_version(),run_id=config['run_id'],clock_source=config['clock_source'])
        seen = {r['due_at'] for r in chain.records if r['kind'] in ('slot','slot_missed')}
        slots = list(expected_slots(config)); probes=0
        segment_started=time.time()
        slice_mono=time.monotonic()
        if args.fresh_segment:
            chain.append('segment_start',at=iso(segment_started),earlier_slots_not_observed_here=True,config_sha256=config_hash)
            cursor=bisect.bisect_left(slots,segment_started)
        else:
            cursor=0
            while cursor<len(slots) and iso(slots[cursor]) in seen: cursor+=1
        while True:
            # The signed configuration must remain unchanged during every running session.
            current, _, current_hash = signed_config(args.config,args.key)
            if current_hash != config_hash: raise ValueError('prospective configuration changed during run')
            now=time.time()
            slice_done=bool(args.slice_seconds and time.monotonic()-slice_mono>=args.slice_seconds)
            if stop_requested or (out/'STOP').exists() or now >= utc(config['stop_at']) or slice_done:
                reason='expired' if now>=utc(config['stop_at']) else 'bounded_segment_finished' if slice_done else 'operator_stop'
                chain.append('process_stop',at=iso(now),reason=reason,config_sha256=config_hash)
                break
            end_cursor=bisect.bisect_right(slots,now)
            ready=slots[cursor:end_cursor]
            if not ready:
                time.sleep(min(1,max(0.01,utc(config['stop_at'])-now)));continue
            # Never backfill observations at times when no reader was actually running.
            for due in ready[:-1]:
                chain.append('slot_missed',due_at=iso(due),recorded_at=iso(now),reason='no actual read at intended slot',config_sha256=config_hash)
                seen.add(iso(due))
            due=ready[-1]
            if now-due>60:
                chain.append('slot_missed',due_at=iso(due),recorded_at=iso(now),reason='observer resumed more than 60 seconds late',config_sha256=config_hash)
            else:
                observation=probe(config)
                chain.append('slot',due_at=iso(due),observer_lag_seconds=now-due,config_sha256=config_hash,**observation)
                probes+=1
            seen.add(iso(due))
            cursor=end_cursor
            if args.max_probes and probes>=args.max_probes:
                chain.append('process_stop',at=iso(time.time()),reason='bounded local invocation cap; not completed soak',config_sha256=config_hash);break
        anchor={'run_id':config['run_id'],'config_sha256':config_hash,'records':chain.sequence,'last_record_sha256':chain.previous,
                'log_sha256':digest((out/'observations.ndjson').read_bytes()),'at':iso(time.time()),
                'privileged_local_rewrite_resistance':'requires independent off-host anchor copy; local HMAC alone is not physical immutability'}
        anchor_path=out/f'anchor-{int(time.time()*1000)}.json'
        private_write(anchor_path,canonical(anchor)+b'\n')
        print(json.dumps(anchor))
    finally:
        lock.unlink(missing_ok=True)


def summarize(args):
    config,key,ch=signed_config(args.config,args.key)
    chain=Chain(Path(args.out)/'observations.ndjson',key)
    now=min(time.time(),utc(config['stop_at']))
    due=[s for s in expected_slots(config) if s<=now]
    observed=[r for r in chain.records if r['kind']=='slot']
    verified=[r for r in observed if r['outcome']=='verified']
    due_ids={iso(s) for s in due}; observation_ids={r['due_at'] for r in observed}
    # Include every elapsed due slot, even if its miss record has not been written.
    summary={'run_id':config['run_id'],'config_sha256':ch,'elapsed_expected_slots':len(due_ids),
             'attempted_slots':len(observation_ids & due_ids),'verified_slots':len({r['due_at'] for r in verified}&due_ids),
             'missing_slots':len(due_ids-observation_ids),'explicit_miss_records':sum(r['kind']=='slot_missed' for r in chain.records),
             'failed_reads':sum(r['outcome']=='failed' for r in observed),'complete_fourteen_day_elapsed':now-utc(config['start_at'])>=14*86400,
             'actual_event_slo':'Insufficient evidence: observer does not invent independent actual-event clocks',
             'independent_vantage':config['observer_id'],'production_endpoint_modified':False,'no_cloud_token_required':True}
    print(json.dumps(summary,indent=2))


def configure(args):
    start,stop=utc(args.start),utc(args.stop)
    if stop<=start or stop-start>14*86400:raise ValueError('run must be finite and at most14 days')
    if start<time.time()-60 and not args.synthetic_loopback_test:raise ValueError('prospective start required')
    payload={'schema':'external-observer-run/1','run_id':args.run_id,'observer_id':args.observer_id,'host_owner':args.host_owner,
             'clock_source':args.clock_source,'manifest_url':args.manifest_url,'start_at':iso(start),'stop_at':iso(stop),
             'base_interval_seconds':60,'event_interval_seconds':30,'event_windows':json.loads(Path(args.windows).read_text()) if args.windows else [],
             'synthetic_loopback_test':args.synthetic_loopback_test}
    key=secrets.token_bytes(32)
    private_write(args.key,key)
    envelope={'config':payload,'hmac_sha256':hmac.new(key,canonical(payload),hashlib.sha256).hexdigest()}
    private_write(args.config,canonical(envelope)+b'\n')
    signed_config(args.config,args.key)
    print(json.dumps({'config_sha256':digest(canonical(payload)),'run_id':args.run_id,'scheduled_or_started':False,'cloud_credentials_required':False}))


def parser():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='command',required=True)
    c=sub.add_parser('configure')
    for x in ('config','key','start','stop','run-id','observer-id','host-owner','clock-source','manifest-url'):c.add_argument('--'+x,required=True)
    c.add_argument('--windows');c.add_argument('--synthetic-loopback-test',action='store_true');c.set_defaults(func=configure)
    r=sub.add_parser('run')
    for x in ('config','key','out'):r.add_argument('--'+x,required=True)
    r.add_argument('--max-probes',type=int);r.add_argument('--slice-seconds',type=float);r.add_argument('--fresh-segment',action='store_true');r.set_defaults(func=run)
    s=sub.add_parser('summarize')
    for x in ('config','key','out'):s.add_argument('--'+x,required=True)
    s.set_defaults(func=summarize)
    return p


if __name__=='__main__':
    args=parser().parse_args();args.func(args)
