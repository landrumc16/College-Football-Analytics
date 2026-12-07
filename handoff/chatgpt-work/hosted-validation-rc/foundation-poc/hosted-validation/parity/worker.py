"""Offline P4 adapter: unchanged source engines in an isolated copied root."""
import argparse,builtins,hashlib,json,os,platform,resource,socket,sys,time
from pathlib import Path
from datetime import datetime,timezone
started_at=datetime.now(timezone.utc).isoformat()
p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
root=a.root.resolve();os.chdir(root);sys.path[:0]=[str(root/'src'),str(root)]
network_attempts=[]
def denied(*args,**kwargs):
 network_attempts.append(repr(args)[:200]);raise PermissionError('P4 network denied')
socket.socket.connect=denied;socket.socket.connect_ex=denied;socket.create_connection=denied;socket.getaddrinfo=denied
try:socket.create_connection(('127.0.0.1',9))
except PermissionError:network_denial_self_test=True
else:raise AssertionError('Network denial absent')
network_attempts.clear()
import urllib.request
urllib.request.urlopen=denied
from cfb_analytics.pipeline import build_season_report,build_prediction_accuracy,build_performance_against_expectations
from cfb_analytics.parity import load_baseline
from cfb_analytics import dual_publish,model_accountability,forecast_ledger,forecast_sync,cfp_selections,postseason
from cfb_analytics.v6_scenarios import scenario_input
from cfb_analytics.cfp import simulate_cfp
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
archive_paths=sorted([root/'data/pregame-2026-history.json']+list((root/'docs/evidence/v9/pregame').glob('*.json'))+list((root/'docs/evidence/v10/synchronized').glob('*.jsonl')))
archive_before={str(p.relative_to(root)):sha(p) for p in archive_paths}
inputs={str(p.relative_to(root)):sha(p) for p in sorted(root.rglob('*')) if p.is_file() and p.suffix!='.pyc' and '__pycache__' not in p.parts}
start=time.monotonic();cpu=time.process_time();roster,_=load_baseline(root/'tests/fixtures')
snapshot=json.loads((root/'data/cfbd-2026-games.json').read_text());retained=json.loads((root/'data/season-2026-report.json').read_text());history=json.loads((root/'data/pregame-2026-history.json').read_text())
report=build_season_report(snapshot,roster)
# Reproduce the current existing report wrapper's post-selection state (not a methodology change).
report['generated_at']=retained.get('generated_at')
report['data_freshness']={'status':'current','retrieved_at':snapshot['retrieved_at'],'data_changed_at':snapshot.get('data_changed_at')}
report['performance']=build_performance_against_expectations(snapshot,roster,history)
report['prediction_accuracy']=build_prediction_accuracy(snapshot,history,{t['name'] for t in roster})
report=cfp_selections.apply(report)
report=cfp_selections.official_bracket_odds(report,snapshot)

# Require exact golden equality on fields computed by this engine. No float tolerance.
golden={k:retained.get(k)==v for k,v in report.items()}
golden_numeric_fields=['rankings','predictions','conference_standings','conference_strength','cfp','archived_projected_bracket','official_cfp_selections']
# Independently invoke simulation via retained-report adapter; provenance is attached by pipeline.
base=scenario_input(retained,snapshot);expected=dict(retained['cfp']);expected.pop('title_game_verification',None)
replayed=simulate_cfp(base['teams'],base['games'],simulations=10000,seed=2026,scale=base['scale'],home_edge=base['home_edge'],fcs_rating=base['fcs_rating'],title_games=base['title_games'],selection_rules=base.get('selection_rules'),official_field=base.get('official_field'))
report['generated_at']=retained.get('generated_at')
evaldata=json.loads((root/'research/dual/evaluation.json').read_text());membership=json.loads((root/'research/v8/fbs-membership.json').read_text())
# Rebuild the current postseason read model from retained inputs only, without fetch().
post_snapshot=json.loads((root/'data/cfbd-2026-postseason.json').read_text())
postdoc=postseason.public(post_snapshot,report)
postdoc=postseason.merge_official(postdoc,cfp_selections.official(),report)
postdoc=postseason.merge_announced(postdoc,json.loads((root/'data/postseason-announced-2026.json').read_text()),report,[(g['home'],g['away']) for g in snapshot['games']])
dual=dual_publish.build(report,snapshot,evaldata,membership,postdoc)
# Preserve alternate committed-materialization result to diagnose dependency mismatch, not to force a pass.
stored_post=json.loads((root/'web/public/postseason-2026.json').read_text())
stored_post_dual=dual_publish.build(retained,snapshot,evaldata,membership,stored_post)

accountability=model_accountability.build(root)
accuracy=build_prediction_accuracy(snapshot,history,{t['name'] for t in roster});performance=build_performance_against_expectations(snapshot,roster,history)
# Exercise real immutable-first-observation policy: an attempted replacement must be ignored.
key=next(iter(history));candidate={**history[key],'home_win_probability':0.123456789,'home_margin':99999};candidate_report={**report,'predictions':[candidate]}
merged=forecast_ledger.archive_pending(history,candidate_report,snapshot)
archive_overwrite_rejected=merged[key]==history[key] and candidate!=history[key]
archive_after={str(p.relative_to(root)):sha(p) for p in archive_paths}
assert archive_before==archive_after
output={'report':report,'dual':dual,'accountability':accountability,'accuracy':accuracy,'performance':performance,'postseason':postdoc,'committed_post_dual':stored_post_dual}
# Only these declared volatile display timestamps are excluded from comparison.
volatile={}
for name in ['dual','accountability','committed_post_dual']:
 volatile[name+'.generated_at']=output[name].pop('generated_at',None)
# Root-independent full output; raw discarded timestamps preserved in receipt.
a.output.mkdir(parents=True,exist_ok=True)
(a.output/'outputs.json').write_text(json.dumps(output,sort_keys=True,allow_nan=False))
metrics={'started_at':started_at,'finished_at':datetime.now(timezone.utc).isoformat(),'clock_source':'UTC wall clock and time.monotonic/process_time','host_cpu_count':os.cpu_count(),'python':sys.version,'platform':platform.platform(),'hash_seed':os.environ.get('PYTHONHASHSEED'),'root':str(root),'wall_seconds':time.monotonic()-start,'cpu_seconds':time.process_time()-cpu,'peak_ram_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,'network_denial_self_test':network_denial_self_test,'runtime_network_attempts':network_attempts,'golden_field_comparisons':golden,'golden_numeric_exact':all(golden[x] for x in golden_numeric_fields),'retained_simulation_exact':replayed==expected,'draws':10000,'seed':2026,'volatile_exclusions':volatile,'archive_overwrite_rejected':archive_overwrite_rejected,'archive_before':archive_before,'archive_after':archive_after,'input_hashes':inputs,'output_sha256':sha(a.output/'outputs.json'),'counts':{'ratings':len(report['rankings']),'official_predictions':len(report['predictions']),'standard_momentum_games':len(dual['games']),'model_teams':len(dual['teams']),'ledger_games':len(history),'archive_files':len(archive_paths),'accountability_games':accountability['incumbent_baseline']['games']}}
(a.output/'receipt.json').write_text(json.dumps(metrics,indent=2));print(json.dumps({k:metrics[k] for k in ['wall_seconds','cpu_seconds','peak_ram_bytes','golden_numeric_exact','retained_simulation_exact','archive_overwrite_rejected','counts']}))
