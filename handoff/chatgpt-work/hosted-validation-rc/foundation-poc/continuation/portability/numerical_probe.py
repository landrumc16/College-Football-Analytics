"""Diagnostic only: log native sum arguments/results; never replace their arithmetic."""
import argparse,hashlib,json,os,platform,socket,sys,sysconfig,resource
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();sys.path[:0]=[str(a.source/'src'),str(a.source)]
def denied(*args,**kw):raise PermissionError('network denied')
socket.socket.connect=denied;socket.create_connection=denied;socket.getaddrinfo=denied
from cfb_analytics import ratings
from cfb_analytics.parity import load_baseline
from cfb_analytics.forecast_ledger import ALIASES
native_sum=sum;trace=[]
def measured_sum(xs,start=0):
 values=list(xs);result=native_sum(values,start);trace.append({'input_hex':[float(x).hex() for x in values],'start':start,'result_hex':float(result).hex()});return result
ratings.sum=measured_sum
roster,_=load_baseline(a.source/'tests/fixtures');snap=json.loads((a.source/'data/cfbd-2026-games.json').read_text());teams=[ratings.Team(r['name'],r['conference'],r['prior']) for r in roster];games=[ratings.Game(ALIASES.get(g['home'],g['home']),ALIASES.get(g['away'],g['away']),g['home_score'],g['away_score'],g['week']) for g in snap['games'] if g['completed']]
result=ratings.calculate_ratings(teams,games)
exe=Path(sys.executable);lib=Path(sysconfig.get_config_var('LIBDIR'))/sysconfig.get_config_var('LDLIBRARY');sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
receipt={'python':sys.version,'executable':str(exe),'executable_sha256':sha(exe),'python_library':str(lib),'python_library_sha256':sha(lib) if lib.exists() else None,'libc':platform.libc_ver(),'platform':platform.platform(),'machine':platform.machine(),'float_info':str(sys.float_info),'rounds':sys.float_info.rounds,'sysconfig':{k:sysconfig.get_config_var(k) for k in ['CONFIG_ARGS','CC','CFLAGS','SOABI','MULTIARCH','Py_DEBUG','WITH_PYMALLOC']},'environment':{k:os.environ.get(k) for k in ['PYTHONHOME','LD_LIBRARY_PATH','PYTHONHASHSEED','PYTHONDONTWRITEBYTECODE','OPENBLAS_NUM_THREADS','OMP_NUM_THREADS']},'trace':trace,'team_rating_hex':{k:v.adaptive_rating.hex() for k,v in result.items()},'methodology_modified':False,'instrumentation':'Module-global sum name wraps native builtin solely to record ordered arguments and returned float hex. Both versions still use their native builtin arithmetic. Diagnostic only, not accepted golden run.'}
a.out.write_text(json.dumps(receipt,indent=2));print(json.dumps({'version':platform.python_version(),'native_sum_calls':len(trace),'executable_sha256':receipt['executable_sha256'],'libc':receipt['libc']}))
