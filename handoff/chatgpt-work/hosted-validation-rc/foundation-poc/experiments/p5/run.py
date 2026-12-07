"""P5: bounded shared research architecture demonstration. Local only, no credentials/network.

Run: python experiments/p5/run.py --upstream upstream --out results/p5
The script writes ONLY its --out directory and never changes the retained source snapshot.
"""
import argparse
import contextlib
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import resource
import shutil
import socket
import sqlite3
import subprocess
import sys
import time

DEPARTMENTS = ['Statistical Data Research', 'Scheme Intelligence', 'Player Evaluation',
               'Football History and Evolution', 'Team and Coaching Intelligence',
               'Predictive Research', 'Recruiting and Talent Development Intelligence']
SOURCE_SHA = '439da36db801434d832fc915dbe69f8a7468cbe2'
SCHEMA = '''
PRAGMA foreign_keys=ON;
CREATE TABLE department(id INTEGER PRIMARY KEY,name TEXT UNIQUE NOT NULL);
CREATE TABLE evidence(id TEXT PRIMARY KEY,source TEXT NOT NULL,sha256 TEXT NOT NULL,rights TEXT NOT NULL,label TEXT NOT NULL);
CREATE TABLE study(id TEXT PRIMARY KEY,department INTEGER NOT NULL REFERENCES department(id),question TEXT NOT NULL,hypothesis TEXT NOT NULL,protocol_hash TEXT NOT NULL,evidence_id TEXT NOT NULL REFERENCES evidence(id),kind TEXT NOT NULL);
CREATE TABLE job(id INTEGER PRIMARY KEY,study_id TEXT NOT NULL REFERENCES study(id),state TEXT NOT NULL,attempts INTEGER NOT NULL DEFAULT 0,max_attempts INTEGER NOT NULL DEFAULT 2,error TEXT,result_hash TEXT);
CREATE TABLE finding(id TEXT PRIMARY KEY,study_id TEXT NOT NULL REFERENCES study(id),verdict TEXT NOT NULL,claim TEXT NOT NULL,synthetic INTEGER NOT NULL CHECK(synthetic IN (0,1)),source_hash TEXT NOT NULL);
CREATE TABLE claim_edge(id INTEGER PRIMARY KEY,subject TEXT NOT NULL REFERENCES finding(id),relation TEXT NOT NULL CHECK(relation IN ('supports','refutes','qualifies')),object TEXT NOT NULL REFERENCES finding(id));
CREATE TABLE review(id INTEGER PRIMARY KEY,study_id TEXT NOT NULL REFERENCES study(id),method TEXT NOT NULL,independence TEXT NOT NULL,verdict TEXT NOT NULL,evidence_hash TEXT NOT NULL);
CREATE TABLE decision(id INTEGER PRIMARY KEY,job_id INTEGER,round INTEGER,decision TEXT NOT NULL,reason TEXT NOT NULL);
CREATE VIRTUAL TABLE finding_search USING fts5(id UNINDEXED,verdict,claim);
CREATE TRIGGER no_study_update BEFORE UPDATE ON study BEGIN SELECT RAISE(ABORT,'registered protocol immutable'); END;
CREATE TRIGGER no_finding_update BEFORE UPDATE ON finding BEGIN SELECT RAISE(ABORT,'finding immutable; append supersession'); END;
CREATE TRIGGER no_finding_delete BEFORE DELETE ON finding BEGIN SELECT RAISE(ABORT,'finding immutable'); END;
'''


def hashbytes(data):
    return hashlib.sha256(data).hexdigest()


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(',', ':')).encode()


def snap_hashes(root):
    return {str(p.relative_to(root)): hashbytes(p.read_bytes()) for p in sorted(root.rglob('*')) if p.is_file() and '__pycache__' not in str(p)}


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--upstream', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    a.upstream, a.out = a.upstream.resolve(), a.out.resolve()
    if a.out == a.upstream or a.upstream in a.out.parents:
        raise ValueError('output cannot be inside upstream')
    a.out.mkdir(parents=True, exist_ok=True)
    started = datetime.now(timezone.utc).isoformat()
    t0, c0 = time.perf_counter(), time.process_time()
    before = snap_hashes(a.upstream)
    assertions, command_runs = [], []
    def check(name, condition, detail=None):
        assertions.append({'name': name, 'passed': bool(condition), 'detail': detail})
        if not condition:
            raise AssertionError(name)
    scripts = Path(__file__).parent
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
    for key in list(env):
        if key in ('CFBD_API_KEY','GITHUB_TOKEN','ANTHROPIC_API_KEY','OPENAI_API_KEY'):
            del env[key]
    def command(argv, stdout):
        start, cpu = time.perf_counter(), resource.getrusage(resource.RUSAGE_CHILDREN).ru_utime + resource.getrusage(resource.RUSAGE_CHILDREN).ru_stime
        proc = subprocess.run(argv, env=env, capture_output=True, text=True, timeout=600)
        out = proc.stdout + proc.stderr
        (a.out / stdout).write_text(out)
        end_cpu = resource.getrusage(resource.RUSAGE_CHILDREN).ru_utime + resource.getrusage(resource.RUSAGE_CHILDREN).ru_stime
        command_runs.append({'argv': argv, 'exit_code': proc.returncode, 'wall_seconds': time.perf_counter()-start,
                             'cpu_seconds': end_cpu-cpu, 'stdout_stderr_sha256': hashbytes(out.encode()), 'log': stdout})
        check('command succeeded: '+stdout, proc.returncode == 0, proc.stderr[-500:])

    # Register representative responsibility work. Synthetic tasks test plumbing, not domain expertise.
    db = a.out/'research.sqlite'
    if db.exists(): db.unlink()
    con = sqlite3.connect(db)
    con.executescript(SCHEMA)
    for idx,name in enumerate(DEPARTMENTS,1): con.execute('INSERT INTO department VALUES(?,?)',(idx,name))
    upstream_inputs = ['operations/research-registry.json','research/v10/studies/R5.json','research/v10/studies/R1.json','research/v10/studies/R9.json','research/v10/studies/R14.json','research/v10/data-inventory.json']
    for idx,path in enumerate(upstream_inputs):
        con.execute('INSERT INTO evidence VALUES(?,?,?,?,?)',(f'E{idx}',path,before[path],'retained_repository_local_analysis','retained existing project evidence; not new source acquisition'))
    fixture = {'id':'F-architecture','scheme':'a statistical style signature does not establish a named playbook',
               'player':'missing snap data remains unknown','history':'synthetic rule version A precedes B',
               'recruiting':'synthetic cohort has two contributors among four entrants; no program conclusion'}
    (a.out/'synthetic-fixture.json').write_text(json.dumps(fixture,indent=2)+'\n')
    con.execute('INSERT INTO evidence VALUES(?,?,?,?,?)',('E-SYNTH','synthetic-fixture.json',hashbytes(canonical(fixture)),'synthetic_fixture','synthetic architecture-only examples'))
    configs = [
      ('STATS',1,'Does retained R5 reproduce?','Registered output remains identical','E1','reproduction'),
      ('SCHEME',2,'Can contrary scheme assertions remain linked?','Contradictions remain searchable','E-SYNTH','synthetic_architecture'),
      ('PLAYER',3,'Does missing playing time remain unknown?','Missing evidence blocks a player grade','E-SYNTH','synthetic_architecture'),
      ('HISTORY',4,'Can historical sequence retain evidence version?','Version A remains retrievable','E-SYNTH','synthetic_architecture'),
      ('COACH',5,'Can a failed staff study be isolated?','Failure does not stop other work','E4','fault_injection'),
      ('PREDICT',6,'Can a null calibration result remain searchable?','Null retained; no model promotion','E3','retained_result_catalogue'),
      ('RECRUIT',7,'Can entrant denominator be validated independently?','2/4 remains 0.5 in separate SQL calculation','E-SYNTH','synthetic_architecture')]
    for study,dep,q,hyp,eid,kind in configs:
        config={'id':study,'department':dep,'question':q,'hypothesis':hyp,'evidence':eid,'kind':kind,'essential_api_budget':0,'max_jobs_per_round':3,'max_attempts':2}
        con.execute('INSERT INTO study VALUES(?,?,?,?,?,?,?)',(study,dep,q,hyp,hashbytes(canonical(config)),eid,kind))
        con.execute('INSERT INTO job(study_id,state) VALUES(?,?)',(study,'queued'))
    con.commit()
    # Immutable registration and finding enforcement are exercised rather than asserted from schema text.
    try: con.execute("UPDATE study SET hypothesis='changed after result' WHERE id='STATS'")
    except sqlite3.IntegrityError: pass
    else: raise AssertionError('protocol overwrite accepted')
    check('registered protocol changes rejected',True)
    def finding(ident,study,verdict,claim,synthetic,evidence):
        if evidence.startswith('E'):
            evidence=con.execute('SELECT sha256 FROM evidence WHERE id=?',(evidence,)).fetchone()[0]
        con.execute('INSERT INTO finding VALUES(?,?,?,?,?,?)',(ident,study,verdict,claim,int(synthetic),evidence))
        search_verdict = verdict + (' null' if verdict == 'not supported' else '')
        con.execute('INSERT INTO finding_search VALUES(?,?,?)',(ident,search_verdict,claim))
    output_hash=None
    rounds=[]
    for rnd in range(1,6):
        jobs=con.execute("SELECT id,study_id,attempts,max_attempts FROM job WHERE state IN ('queued','retry') AND attempts<max_attempts ORDER BY id LIMIT 3").fetchall()
        if not jobs: break
        rounds.append({'round':rnd,'jobs':[j[1] for j in jobs]})
        for job,study,attempts,limit in jobs:
            con.execute('UPDATE job SET attempts=attempts+1 WHERE id=?',(job,))
            con.execute('INSERT INTO decision(job_id,round,decision,reason) VALUES(?,?,?,?)',(job,rnd,'allowed','bounded research-only queue; no essential tokens allocated'))
            try:
                if study=='COACH': raise RuntimeError('deliberate isolated study failure')
                if study=='STATS':
                    # The actual registered workload runs only when admitted by the shared queue.
                    for idx in (1,2):
                        command([sys.executable,str(scripts/'reproduce.py'),'--upstream',str(a.upstream),'--output',str(a.out/f'R5-run-{idx}.json')],f'reproduce-{idx}.log')
                    check('R5 exact normalized output reproduced', (a.out/'R5-run-1.json').read_bytes() == (a.out/'R5-run-2.json').read_bytes())
                    command([sys.executable,str(scripts/'independent_validate.py'),'--upstream',str(a.upstream),'--result',str(a.out/'R5-run-1.json'),'--output',str(a.out/'independent-validation.json')],'independent-validation.log')
                    r5=json.loads((a.out/'R5-run-1.json').read_text())
                    output_hash=hashbytes((a.out/'R5-run-1.json').read_bytes())
                    finding('F-R5',study,r5['conclusion'],r5['finding'],False,output_hash)
                    review=json.loads((a.out/'independent-validation.json').read_text())
                    con.execute('INSERT INTO review(study_id,method,independence,verdict,evidence_hash) VALUES(?,?,?,?,?)',(study,review['method'],'separate calculation; same retained data, not fresh confirmation','point estimates/counts match',hashbytes((a.out/'independent-validation.json').read_bytes())))
                elif study=='SCHEME':
                    finding('F-S1',study,'synthetic_supported','SYNTHETIC: style signature supports a candidate scheme hypothesis',True,'E-SYNTH')
                    finding('F-S2',study,'synthetic_contradictory','SYNTHETIC: same style signature refutes unique scheme identification',True,'E-SYNTH')
                    con.execute('INSERT INTO claim_edge(subject,relation,object) VALUES(?,?,?)',('F-S2','refutes','F-S1'))
                elif study=='PLAYER':finding('F-PLAYER',study,'unresolved','SYNTHETIC: player evaluation blocked; playing-time evidence unknown',True,'E-SYNTH')
                elif study=='HISTORY':finding('F-HISTORY',study,'descriptive','SYNTHETIC: rule version A preserved before B; no historical football claim',True,'E-SYNTH')
                elif study=='PREDICT':
                    r9=json.loads((a.upstream/'research/v10/studies/R9.json').read_text())
                    finding('F-NULL',study,r9['conclusion'],r9['finding'],False,before['research/v10/studies/R9.json'])
                elif study=='RECRUIT':
                    con.execute('CREATE TABLE IF NOT EXISTS synthetic_cohort(id INTEGER,contributor INTEGER)')
                    con.executemany('INSERT INTO synthetic_cohort VALUES(?,?)',[(1,1),(2,0),(3,1),(4,0)])
                    fraction=con.execute('SELECT sum(contributor)*1.0/count(*) FROM synthetic_cohort').fetchone()[0]
                    check('independent SQL validates synthetic cohort denominator',fraction==0.5)
                    finding('F-RECRUIT',study,'descriptive','SYNTHETIC: 2 contributors / 4 entrants = 0.5; no program development inference',True,'E-SYNTH')
                con.execute("UPDATE job SET state='completed',result_hash=? WHERE id=?",(output_hash if study=='STATS' else hashbytes(study.encode()),job))
            except RuntimeError as e:
                state='failed_terminal' if attempts+1>=limit else 'retry'
                con.execute('UPDATE job SET state=?,error=? WHERE id=?',(state,str(e),job))
                con.execute('INSERT INTO decision(job_id,round,decision,reason) VALUES(?,?,?,?)',(job,rnd,state,str(e)))
        con.commit()
    check('max three jobs per round',all(len(x['jobs'])<=3 for x in rounds))
    states=con.execute('SELECT study_id,state,attempts FROM job ORDER BY id').fetchall()
    check('failed job bounded to two attempts',next(x for x in states if x[0]=='COACH')==('COACH','failed_terminal',2))
    check('failed job did not block following jobs',all(state=='completed' for ident,state,n in states if ident!='COACH'))
    try: con.execute("UPDATE finding SET claim='silently changed' WHERE id='F-R5'")
    except sqlite3.IntegrityError: pass
    else: raise AssertionError('finding overwrite accepted')
    check('finding mutation rejected',True)
    missing_permission={'request':'download coaching film','rights':'unknown','decision':'blocked','api_calls_used':0}
    (a.out/'permission-decision.json').write_text(json.dumps(missing_permission,indent=2)+'\n')
    con.execute('INSERT INTO decision(decision,reason) VALUES(?,?)',('blocked_permission','unknown film processing rights; catalogue only'))
    con.commit()
    # Essential store is separate; hold a research writer lock while another process reads essential data.
    essential=a.out/'essential-reference.sqlite'
    if essential.exists():essential.unlink()
    e=sqlite3.connect(essential);e.execute('CREATE TABLE facts(id TEXT PRIMARY KEY,home INTEGER,away INTEGER)');e.execute("INSERT INTO facts VALUES('synthetic-game',24,21)");e.commit();e.close()
    essential_hash=hashbytes(essential.read_bytes())
    con.execute('BEGIN EXCLUSIVE')
    con.execute('INSERT INTO decision(decision,reason) VALUES(?,?)',('synthetic_long_research','uncommitted writer lock while essential independent reader runs'))
    command([sys.executable,'-c',"import sqlite3,sys,json; c=sqlite3.connect('file:'+sys.argv[1]+'?mode=ro',uri=True,timeout=.2); r=c.execute('select * from facts').fetchall(); assert r==[('synthetic-game',24,21)]; print(json.dumps(r))",str(essential)],'essential-independent-reader.log')
    con.rollback()
    check('essential file unchanged under research writer failure',hashbytes(essential.read_bytes())==essential_hash)
    con.close()
    # Prove durable registry reopening and searchability from persisted SQLite, not in-memory objects.
    con=sqlite3.connect(f'file:{db}?mode=ro',uri=True)
    null=con.execute("SELECT id FROM finding_search WHERE finding_search MATCH 'null OR calibration'").fetchall()
    contra=con.execute("SELECT id FROM finding_search WHERE finding_search MATCH 'contradictory OR refutes'").fetchall()
    unresolved=con.execute("SELECT id FROM finding WHERE verdict='unresolved'").fetchall()
    edge=con.execute("SELECT subject,relation,object FROM claim_edge WHERE relation='refutes'").fetchall()
    check('null contradiction unresolved and edge durable/searchable',bool(null and contra and unresolved and edge))
    check('seven departments registered',con.execute('SELECT count(*) FROM department').fetchone()[0]==7)
    check('sqlite integrity',con.execute('PRAGMA integrity_check').fetchone()[0]=='ok')
    findings=[dict(zip(['id','study','verdict','claim','synthetic','source_hash'],row)) for row in con.execute('SELECT * FROM finding ORDER BY id')]
    con.close()
    check('shared upstream unchanged',snap_hashes(a.upstream)==before)
    (a.out/'findings.json').write_text(json.dumps(findings,indent=2)+'\n')
    implementation={p.name:hashbytes(p.read_bytes()) for p in sorted(scripts.glob('*.py'))}
    revision=hashbytes(canonical(implementation))
    measurements={'departments_represented':7,'reproduced_hashes':True,'null_and_contradiction_searchable':True,'failed_job_isolated':True,'essential_calls_used':0,'automatic_model_promotions':0,'jobs_per_round':max(len(x['jobs']) for x in rounds),
                  'wall_seconds':time.perf_counter()-t0,'parent_cpu_seconds':time.process_time()-c0,'child_cpu_seconds':sum(x['cpu_seconds'] for x in command_runs),
                  'peak_ram_bytes':max(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)*1024,
                  'sqlite_bytes':db.stat().st_size,'network_acquisition_requests':0}
    receipt={'experiment':'P5','status':'Passed (bounded local architecture); Partially demonstrated (institutional capability)',
       'question':'Can seven research responsibilities share evidence, registry, bounded queue and knowledge without blocking essential facts?',
       'hypothesis':'Shared deterministic registry and independent storage permits reproducible bounded work and isolated failures.',
       'code_commit':'content-sha256:'+revision,'upstream_commit':SOURCE_SHA,'implementation_hashes':implementation,
       'input_hashes':{k:v for k,v in before.items() if k in upstream_inputs or k.startswith('research/v8/team-games/') or k.startswith('src/cfb_analytics/lab/')},
       'schema_versions':['p5-research/1'], 'runtime_versions':{'python':platform.python_version(),'sqlite':sqlite3.sqlite_version},
       'host':{'platform':platform.platform(),'cpu_count':os.cpu_count(),'single_machine':True},'clock_source':'UTC wall clock + monotonic perf_counter; not externally synchronized',
       'started_at':started,'finished_at':datetime.now(timezone.utc).isoformat(),'command':sys.argv,
       'permission_allowlist':['retained_repository_local_analysis','synthetic_fixture'],'measurements':measurements,
       'assertions':assertions,'rounds':rounds,'job_states':states,'commands':command_runs,'costs':{'additional_service_fees_usd':0,'additional_recurring_commitments_usd':0,'existing_environment_cost_not_audited':True},
       'limitations':['Five of seven department jobs are synthetic architecture/control-flow records, not completed domain research.','COACH deliberately fails; Predictive job catalogs an existing null result, not a new challenger.','Independent validator checks R5 sample/counts/point correlations only; bootstrap intervals use same-code reproduction.','Same retained data and known results; no fresh scientific confirmation or human-independent review.','Essential isolation is separate local databases/processes; no hosted production outage, timing SLO or Cloudflare CPU test.','No AI inference or genuinely autonomous discovery demonstrated.','Local persistence is not independent offsite backup.'],
       'evidence_artifacts':['research.sqlite','findings.json','R5-run-1.json','R5-run-2.json','independent-validation.json','essential-independent-reader.log','permission-decision.json']}
    (a.out/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps({'experiment':'P5','assertions':len(assertions),'measurements':measurements,'status':receipt['status']}))


if __name__=='__main__':
    main()
