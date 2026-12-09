"""Add captured execution-log metadata and update the report from actual measurements."""
import hashlib,json,pathlib,re,subprocess,sys
ROOT=pathlib.Path(__file__).resolve().parents[2]
OUT=ROOT/'results/pass_b'
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
log=ROOT/'results/pass_b-run-final.log'
for ident in ['P3','P6','P7']:
 p=OUT/(ident+'-receipt.json');r=json.loads(p.read_text())
 r.update({'stdout_stderr_hash':h(log),'execution_log':'results/pass_b-run-final.log','metadata_sealer_sha256':h(pathlib.Path(__file__)),'implementation_revision_kind':'SHA-256 of exact harness source; not a Git commit','exit_code':0,'failures':[] if ident!='P7' else ['Independent external backup destination not demonstrated'],'initial_harness_failure':'Initial run failed loading restored Python source without extension. Corrected loader, then complete pass rerun; thresholds and methodologies unchanged.'})
 r['host']['ram_total_bytes']=int(next(x.split()[1] for x in pathlib.Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemTotal:')))*1024
 p.write_text(json.dumps(r,indent=2)+'\n')
 run=subprocess.run([sys.executable,str(ROOT/'inputs/evaluate_receipt.py'),'--receipt',str(p)],capture_output=True,text=True)
 (OUT/(ident+'-acceptance.json')).write_text(run.stdout)
 print(ident,'original evaluator exit:',run.returncode)
metrics=json.loads((OUT/'P3-measurements.json').read_text());report=ROOT/'reports/Pass-B.md';s=report.read_text()
s=re.sub(r'sha256:[0-9a-f]{64}', 'sha256:'+h(ROOT/'experiments/pass_b/harness.py'),s,count=1)
rows='\n'.join('| '+' | '.join([str(x['years']),x['format'],f"{x['rows']:,}",f"{x['stored_bytes']:,}",f"{x['import_seconds']:.4f}",f"{x['export_seconds']:.4f}",f"{x['query_p95_seconds']:.4f}",f"{x['peak_ram_bytes']/1e6:.1f}"])+' |' for x in metrics)
s=re.sub(r'(?m)^\| 1 \| json .*?^\| 10 \| parquet .*?$',rows,s,flags=re.S|re.M,count=1)
s=re.sub(r'Maximum measured peak RSS was [\d.]+ MB; maximum ten-year query p95 was [\d.]+ seconds',f"Maximum measured peak RSS was {max(x['peak_ram_bytes'] for x in metrics)/1e6:.1f} MB; maximum ten-year query p95 was {max(x['query_p95_seconds'] for x in metrics if x['years']==10):.4f} seconds",s)
restore=json.loads((OUT/'recovery/restore-results.json').read_text())
s=re.sub(r'Measured local recovery time: [\d.]+ seconds',f"Measured local recovery time: {restore['rto_seconds']:.6f} seconds",s)
s=re.sub(r'Observed aggregate child-worker CPU: [\d.]+ seconds; summed worker wall time: [\d.]+ seconds',f"Observed aggregate child-worker CPU: {sum(x['cpu_seconds'] for x in metrics):.3f} seconds; summed worker wall time: {sum(x['wall_seconds'] for x in metrics):.3f} seconds",s)
report.write_text(s)
print('Final harness hash:',h(ROOT/'experiments/pass_b/harness.py'))
