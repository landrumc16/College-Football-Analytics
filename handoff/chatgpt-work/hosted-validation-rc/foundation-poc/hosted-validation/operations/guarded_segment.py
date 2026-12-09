"""Run one finite observer segment only while production is not queued.

Public read-only production observation; never dispatches/cancels production jobs.
Any queue/permission/observation uncertainty aborts the proof chain and leads to
its final cleanup. Must be used only by the approved dedicated proof workflow.
"""
import argparse
from datetime import datetime,timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from urllib.request import Request,urlopen
from observer import signed_config,utc

PRODUCTION='landrumc16/College-Football-Analytics'


def production_queue(token,opener=urlopen):
    if not token:return {'allow':False,'reason':'production visibility credential unavailable'}
    try:
        for status in ('queued','pending','waiting'):
            url='https://api.github.com/repos/'+PRODUCTION+'/actions/runs?status='+status+'&per_page=1'
            req=Request(url,headers={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json',
                                    'User-Agent':'cfa-proof-production-priority-guard/1.0'})
            with opener(req,timeout=10) as response:obj=json.loads(response.read(262144))
            if type(obj.get('total_count')) is not int or obj['total_count']<0:return {'allow':False,'reason':'production queue response invalid'}
            if obj['total_count']:
                return {'allow':False,'reason':'production '+status+' work takes priority','queued_status':status,
                        'sample_run_ids':[r['id'] for r in obj.get('workflow_runs',[]) if 'id' in r]}
        return {'allow':True,'reason':'no queued/pending/waiting runs observed at this check'}
    except Exception as e:return {'allow':False,'reason':'production visibility failed closed','error_type':type(e).__name__}


def main():
    p=argparse.ArgumentParser()
    for name in ('config','key','out'):p.add_argument('--'+name,required=True)
    p.add_argument('--slice-seconds',type=float,default=20700)
    a=p.parse_args();out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    config,key,config_hash=signed_config(a.config,a.key)
    record={'kind':'production_priority_guard','config_sha256':config_hash,'started_at':datetime.now(timezone.utc).isoformat(),
            'go_next':False,'checks':[],'production_mutations':0,'pre_runner_priority_guaranteed':False}
    proc=None
    try:
        if time.time()>=utc(config['stop_at']):record['reason']='absolute STOP_AT elapsed';return
        preflight=production_queue(os.environ.get('GITHUB_TOKEN'));record['checks'].append(preflight)
        if not preflight['allow']:record['reason']=preflight['reason'];return
        # A separate process permits prompt release of this runner when production queues.
        cmd=[sys.executable,str(Path(__file__).with_name('observer.py')),'run','--config',a.config,'--key',a.key,'--out',a.out,'--fresh-segment','--slice-seconds',str(min(a.slice_seconds,20700))]
        proc=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
        next_check=time.monotonic()+60
        while proc.poll() is None:
            if time.monotonic()>=next_check:
                state=production_queue(os.environ.get('GITHUB_TOKEN'));record['checks'].append(state)
                if not state['allow']:
                    (out/'STOP').write_text('production priority or visibility uncertainty\n')
                    record['reason']=state['reason']
                    try:proc.wait(timeout=10)
                    except subprocess.TimeoutExpired:proc.terminate();proc.wait(timeout=5)
                    break
                next_check=time.monotonic()+60
            time.sleep(.5)
        text=proc.communicate(timeout=5)[0];(out/'observer-process.log').write_text(text)
        record['observer_exit_code']=proc.returncode
        if 'reason' not in record:
            record['go_next']=proc.returncode==0 and time.time()<utc(config['stop_at'])
            record['reason']='bounded segment completed' if record['go_next'] else 'deadline or observer failure stops chain'
    finally:
        if proc and proc.poll() is None:proc.terminate()
        record['finished_at']=datetime.now(timezone.utc).isoformat()
        (out/'guard-receipt.json').write_text(json.dumps(record,indent=2)+'\n')
        github_output=os.environ.get('GITHUB_OUTPUT')
        if github_output:
            with open(github_output,'a') as f:f.write('go_next='+str(record['go_next']).lower()+'\n')
        print(json.dumps({'go_next':record['go_next'],'reason':record.get('reason'),'production_mutations':0}))


if __name__=='__main__':main()
