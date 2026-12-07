"""Assemble existing genuine results; does not execute experiments or manufacture missing evidence."""
import csv, hashlib, json, platform, resource, sys
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def read(p):return json.loads((ROOT/p).read_text())
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,d):(ROOT/p).write_text(json.dumps(d,indent=2,sort_keys=True)+'\n')
def text(p,s):(ROOT/p).write_text(s.strip()+'\n')
now=datetime.now(timezone.utc).isoformat()
P1=read('results/p1/receipt.json');P2=read('results/p2/scheduler.json');L=read('results/p2/live-followup.json')
P3=read('results/pass_b/P3-receipt.json');P4=read('results/p4/P4-receipt.json')
P5=read('results/p5/receipt.json');P6=read('results/pass_b/P6-receipt.json');P7=read('results/pass_b/P7-receipt.json');P8=read('results/p8/result.json')
metrics=read('results/pass_b/P3-measurements.json')
impl={str(p.relative_to(ROOT)):digest(p) for p in sorted((ROOT/'experiments').rglob('*.py')) if 'venv' not in p.parts and '__pycache__' not in p.parts}
implrevision=hashlib.sha256(json.dumps(impl,sort_keys=True).encode()).hexdigest()
statuses={'P1':'Partially demonstrated','P2':'Partially demonstrated','P3':'Passed','P4':'Failed','P5':'Partially demonstrated','P6':'Partially demonstrated','P7':'Partially demonstrated','P8':'Partially demonstrated'}
limits={
 'P1':'Local loopback only; external staging, authenticated writers, CDN and existing frontend/open-session untested.',
 'P2':'Fourteen-day hosted observation and independent actual-event timestamps absent; 95% real-event objective is Insufficient evidence.',
 'P3':'Bounded retained team-game sample; expanded future institution, hosted storage and private retention not certified.',
 'P4':'Unchanged roots equal, but retained golden Official float leaves differ; exact matching-runtime acceptance blocks migration.',
 'P5':'Shared architecture and limited independent calculation, not seven expert departments, novel science or autonomous AI.',
 'P6':'Manifest/router boundary works; existing season-limited analytical application not fully integrated.',
 'P7':'Local component recovery only; independent account/device backup remains Blocked.',
 'P8':'Eight candidate references; twenty owner-approved entries and media grants absent; zero footage processing.'}
save('results/Experiment-Outcomes.json',{'created_at':now,'upstream_commit':'439da36db801434d832fc915dbe69f8a7468cbe2',
 'experimental_implementation_content_revision':implrevision,'implementation_hashes':impl,
 'experiments':{p:{'outcome':s,'boundary':limits[p]} for p,s in statuses.items()},
 'production_migration_accepted':False,'actual_event_slo_demonstrated':False,'added_service_fees_usd':0})
# Reviewable receipts for root-run experiments preserve unknowns rather than invent pass fields.
host={'platform':platform.platform(),'python':sys.version,'logical_cpus':__import__('os').cpu_count(),
 'machine_count':1,'memory_limit':'not independently established; per-process peak RSS measured',
 'clock':'UTC system clock and monotonic perf_counter; no externally certified actual-event clock'}
for ident,source,extra in [
 ('P2',P2,{'observation_days':0,'scheduler_p95_lag_seconds':None,'observed_slot_share':None,
           'skipped_slot_recovery_seconds':None,'actual_event_clock_independent':False,
           'source_latency_budget_compatible':False,'authorized_source_coverage_documented':False}),
 ('P8',P8,{'approved_entries':0,'all_permission_states_present':True,'video_bytes_acquired':0,
           'transcript_bytes_acquired':0,'unknown_rights_processing_blocked':True,
           'tactical_evidence_join_verified':True})]:
 code=ROOT/'experiments'/('p2.py' if ident=='P2' else 'p8.py')
 paths=['upstream/operations/official-feeds.json','upstream/src/cfb_analytics/official_feeds.py'] if ident=='P2' else ['experiments/p8.py']
 receipt={'experiment':ident,'outcome':statuses[ident],'original_question':('Scheduling/source timeliness from actual event' if ident=='P2' else 'Rights-aware reference discovery/catalog'),
 'tested_hypothesis':('Durable catch-up and independent watchdog recover missed slots; external clocks/sources remain required' if ident=='P2' else 'Separate action-specific rights and evidence links prevent media misuse'),
 'code_commit':'content-sha256:'+digest(code),'upstream_commit':'439da36db801434d832fc915dbe69f8a7468cbe2',
 'input_hashes':{p:digest(ROOT/p) for p in paths},'runtime_versions':{'python':platform.python_version(),'sqlite':__import__('sqlite3').sqlite_version},
 'schema_versions':{ident:'controlled-poc/1'},'host':host,'clock_source':host['clock'],
 'started_at':source['started_at'],'finished_at':source['finished_at'],
 'command':'python experiments/'+code.name,'exit_code':0,'permission_allowlist':['retained local inputs','controlled fixtures']+(['existing authorized official calendars and ordinary public application reads'] if ident=='P2' else ['original reference annotations; no media download']),
 'measurements':extra,'local_measurements':source.get('measurements',source),'costs':{'additional_service_fee_usd':0},
 'assertions':source.get('assertions',{}),'failures':[] if ident=='P8' else ['Virtual baseline two skipped slots recovered in120.2s, exceeding120s; alternate simulated watchdog30.2s.','Real hosted/actual-event criteria unavailable, not substituted with simulation'],
 'limitations':[limits[ident]],'evidence_artifacts':['results/'+ident.lower()],
 'cpu_seconds':source.get('cpu_seconds',source.get('measurements',{}).get('cpu_seconds')),
 'peak_ram_bytes':source.get('peak_ram_bytes',source.get('measurements',{}).get('peak_ram_bytes')),
 'public_readbacks_if_applicable':('results/p2/live-initial.json; results/p2/live-followup.json' if ident=='P2' else 'not applicable; local catalog only')}
 save('results/'+ident+'-receipt.json',receipt)

original=list(csv.DictReader((ROOT/'inputs/Product-Requirements.csv').open()))
assert len(original)==104 and len({r['ID'] for r in original})==104
fields=list(original[0])+['Linked Experiments','Experimental Outcome','Evidence Kind','Remaining Acceptance']
with (ROOT/'Updated-Product-Requirements.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
 for r in original:
  family=r['ID'].split('-')[0];ident=r['ID']
  if family=='A':ps=['P1','P2','P6'];out='Partially demonstrated';kind='Controlled publication and timing fixtures; limited actual source/public reads';gate=limits['P2']
  elif family=='B':ps=['P3','P5'];out='Partially demonstrated';kind='Actual retained team-game storage/reproduction, not all player/unit science';gate='Per-domain coverage/method validation and expanded production integration.'
  elif family=='C':ps=['P4','P7'];out='Failed exact golden gate' if ident in ('C-01','C-02','C-03','C-04','C-07','C-12') else 'Partially demonstrated';kind='Actual unchanged engines and archives; no methodology change';gate=limits['P4']
  elif family in ('D','E','F'):ps=['P5','P6','P8'];out='Insufficient evidence for complete capability';kind='Architecture accommodation only; cited references or explicitly synthetic records';gate='Authorized domain data, identity accuracy, expert/scientific validation; no complete institutional claim.'
  elif family=='G':ps=['P8'];out='Not executed / outside authorization' if ident in ('G-05','G-06','G-07') else 'Partially demonstrated';kind='Local original-annotation reference catalog; no footage';gate=limits['P8']
  elif family=='H':ps=['P5'];out='Partially demonstrated';kind='Shared SQL registry, actual R5 reproduction, synthetic departmental examples';gate=limits['P5']
  elif family=='I':ps=['P1','P5'] if ident=='I-08' else [];out='No fresh UX acceptance';kind='Prior accepted UX evidence preserved; no reconstructed frontend';gate='Future five-destination/width/accessibility/PWA parity at integration.'
  else:
   ps={'ENG-01':['P1'],'ENG-02':['P1'],'ENG-03':['P1'],'ENG-04':['P6'],'ENG-05':['P1','P8'],'ENG-06':['P7'],'ENG-07':['P2','P5'],'ENG-08':['P3','P4'],'ENG-09':['P1','P2'],'ENG-10':['P2','P7']}[ident]
   out='Partially demonstrated';kind='Controlled local interfaces/fault tests';gate='Hosted integration, operational observation and independent acceptance remain.'
  if ident=='A-12':out='Insufficient evidence';kind='No independent actual-event sample; synthetic cannot prove SLO'
  r.update({'Linked Experiments':';'.join(ps),'Experimental Outcome':out,'Evidence Kind':kind,'Remaining Acceptance':gate})
  w.writerow(r)
save('results/Requirements-Coverage.json',{'original_rows':104,'updated_rows':104,'requirements_removed':[],
 'original_ledger_sha256':digest(ROOT/'inputs/Product-Requirements.csv'),'updated_ledger_sha256':digest(ROOT/'Updated-Product-Requirements.csv'),
 'note':'Prior classifications preserved as prior evidence. Experimental outcome is separate and does not promote untouched capabilities.'})

table='\n'.join(f'| {p} | {s} | {limits[p]} |' for p,s in statuses.items())
ten=[x for x in metrics if x['years']==10]
storage='\n'.join(f"| {x['format']} | {x['rows']:,} | {x['stored_bytes']:,} | {x['query_p95_seconds']*1000:.2f} ms |" for x in ten)
text('reports/Pass-A.md',f"""
# Pass A — Foundational Viability

December 6, 2026. **Local execution completed; Pass A acceptance remains blocked.** No production change, deployment, external account or new persistent schedule.

## P1 Independent Essential Publication

Actual local HTTP publication with separate-process readers, SQLite accepted-state transactions, immutable objects and an outbox survived the injected research, prediction, browser and historical failures. One thousand controlled observations exercised duplicates, ordering and eight concurrent writers. The final run passed {len(P1['assertions'])} assertions and independently read {P1['measurements']['independent_reader_reads']} snapshots; local p95 write-through-read latency was {P1['measurements']['publication_p95_seconds']:.6f} seconds. No unsafe overwrite, partial poll or unrecovered accepted outbox event was observed.

Independent review found lexical timestamp comparisons and older source-publication ordering gaps in the first prototype. They were corrected using normalized timestamps and additional adverse cases, then rerun. Prior receipts remain; no threshold changed. See P1.md for all cases and exact revision.

This is a controlled local mechanism, not public/CDN/PWA acceptance or a five-minute event-clock result. Reader and publisher have separate processes/code, not separate organizations or external hosts.

## P2 Scheduling and Source Reliability

The actual short local timer recovered ten deliberately missed slots. A fourteen-day virtual schedule is clearly synthetic: its baseline two-slot outage recovered in120.2 seconds and failed the120-second rule. A separate30-second virtual watchdog recovered in30.2 seconds, a justified alternative requiring hosted testing.

Actual read-only checks found three previously authorized official calendars available and parseable after honoring robots delays; two ordinary public snapshots remained on the same retained deployment. There were six official-source HTTP requests, six public reads and zero CFBD calls. No first-available or actual-final clock was known.

The retained ledger's seven detection/publication pairs had p95 1.336049 seconds, but zero independent actual-event timestamps among ten ledger items. It cannot establish actual-event success. Fourteen hosted observation days, complete source coverage, independent clocks and multi-vantage/cache/open-session acceptance remain unmeasured. Detailed outputs are in P2.md and results/p2.

## P4 Exact Analytical Portability

The unchanged full engines, Standard/Momentum, conference/CFP calculations and accountability ran in two copied roots/processes for current and pre-championship snapshots. Two roots matched each other exactly. Both retained10,000-draw CFP replays matched exactly at seed2026. All293 forecast files remained byte-identical;966 ledger keys were retained.

**Strict retained-golden acceptance Failed:** current Official output had654 differing float leaves; pre-championship had701. Largest difference was7.105427357601002e-15. No tolerance, rounding change or methodology change was accepted. Python3.12.16 was available; production pins3.11. A runtime-summation difference is a plausible lead, not a proven root cause.

Automatic approval review rejected an attempted Python3.11 runtime download because it conflicted with the offline experiment boundary. No retry or workaround occurred. A separately approved pinned matching runtime is needed to settle exact equivalence.

## Pass A Decision

P1 supports a real independent facts boundary. P2 leaves the actual-event SLO unproved. P4 blocks any analytical migration until exact production-runtime reproduction. Architecture B remains a leading hypothesis rather than an accepted stack. The results justify further controlled validation, not reconstruction or production cutover.

All detailed commands, inputs, code/data hashes, versions, failures, timing, CPU/RSS, costs and output hashes are retained in component receipts and the aggregate execution manifest. Added service fees:$0. Existing hardware/subscriptions/maintenance are not audited as cost-free.
""")
text('reports/Pass-C.md',f"""
# Pass C — Institutional Intelligence

December 6, 2026. **Partially demonstrated in a local nonproduction architecture.**

## P5 Shared Research

The real SQLite registry/evidence graph/search index/queue represents seven research responsibilities. Every study has registration/evidence references; jobs have bounded rounds/retries. Actual retained R5 output reproduced exactly twice. A separate raw-file/statistics calculation confirmed sample counts and correlations for all three R5 measures. This is independent calculation of those descriptive values, not independent reproduction of bootstrap inference or fresh-data confirmation.

The prototype retained null, contradictory, unresolved and deliberately failed findings. An initial search-index test could not find a null result under the word null; the failure was recorded and search synonyms corrected without altering study findings or criteria. Findings/protocol immutability checks and source hashes remain visible.

The final run passed16 assertions, took approximately5.48 seconds, and reached46.9MB peak worker RSS. Under an exclusive research-database lock a separate essential reader still succeeded. No essential provider call, model promotion, AI inference or production write occurred.

Other departments use explicitly synthetic examples or catalog retained research records. This demonstrates shared infrastructure, not completed seven-department expertise, player-career coverage, reliable scheme recognition or autonomous scientific discovery. Same-code repeatability is not relabeled independent science.

## P8 Rights-Aware Film/Coaching Catalog

Eight candidate official/coaching references are stored with original annotations, provenance, resource type, unknown completeness, separate action rights and expiry. Local SQL joins connect tactical/history reference examples to study/evidence records with uncertainty.

Ten checks passed: duplicate, expiry, unknown-action blocking, URL restrictions, unavailable-item preservation and evidence integration. Video bytes, transcript bytes and media-processing runs were all zero.

The twenty-owner-approved-entry gate remains unmet; no approvals or processing grants were invented. Official public resources and a real AFCA presentation provide a practical starting point for manual discovery. Automated full-game evaluation was not attempted. See P8.md and results/p8.

## Pass C Decision

Shared computing, evidence and coordination are locally workable without seven permanent agents. Keep source admission, scientific validation and protected-model promotion as separate gates. A rights-aware link catalog can start small; it is not a film-processing license. Hosting, durability, domain data and expert validation remain separate. No recurring service fee or external account was introduced.
""")
text('Foundation-Decision.md',f"""
# Foundational Proof-of-Concept Decision

Prepared December 6, 2026, Central time. **Architecture B remains the preferred hypothesis. Reconstruction and migration are NO-GO until the open acceptance gates are resolved.**

This phase performed actual isolated implementations and bounded workloads rather than another theoretical investigation. The approved104 requirements and all eight original protocols were reviewed before execution; minor evidence/schema issues were clarified without weakening acceptance. All104 requirements remain in Updated-Product-Requirements.csv, with new evidence/outcome/gate columns.

## Experiment Outcomes

| Experiment | Outcome | Boundary |
|---|---|---|
{table}

P3's Passed means its bounded retained-data experiment passed, not that all future institutional storage has been certified. P4's Failed is the strict retained-golden criterion; successful same-host relocation and CFP equality remain useful partial evidence. No prototype or green test alone establishes production readiness.

## Most Important Results

- Independent facts publication actually worked locally despite unrelated failures and real terminated publication subprocesses. It rejected unsafe scores, identities, sources, stale payloads, conflicts and partial polls. The final81-check run included independent review fixes.
- The five-minute actual-event objective remains unchanged and **Insufficient evidence**. Local timer speed or1.336-second inherited detection metrics cannot replace final-whistle/official-release timing.
- Analytical roots matched each other exactly, but retained Official float values did not match bit-for-bit on the available interpreter. Even a7.1e-15 difference blocks acceptance. Production-matching runtime reproduction is required; the cause is unproven.
- Four storage formats preserved full tested nested rows/keys and independent aggregates over actual1/5/10-season archives. JSON remains useful publication interchange; SQLite suits the tested transactional/query workload; Parquet compresses historical projections.
- Configured season/phase routing worked and missing future priors correctly blocked forecasts. The current analytical application has not been fully ported to that boundary.
- Local corruption/deletion recovery restored known checksums and tested analytical outputs. Same-filesystem copies cannot prove independent-account/device disaster recovery.
- Seven research responsibilities shared a registry/queue/evidence store; one real study reproduced with limited independently coded validation. This is deterministic research architecture, not autonomous expert research.
- Eight rights-aware references provide a film/coaching starting point with zero media acquisition. No unknown right was promoted to permission.

## Measured Storage Comparison

All rows below use the same17,266 retained team-game records across2016–2025, preserving full canonical payloads plus typed query columns. Reopened query timings include connection setup,21 repetitions, but do not purge the OS cache; these are local workload observations.

| Format | Rows | Stored Bytes | Query p95 |
|---|---:|---:|---:|
{storage}

These are not complete normalized player/institution databases. No larger synthetic scaling was executed. Future expansion by100 times is arithmetic, not a measured workload; field/revision/backups/source retention growth remains a planning condition.

## Updated Architecture Comparison

| Dimension | A — Modernize Existing | B — Independent Facts + Incremental Reconstruction | C — Wholesale Parallel Foundation |
|---|---|---|---|
| Facts failure isolation | Local mechanism supports an A-compatible dedicated path | Local mechanism supports intended B boundary | Same mechanism applies; no added proof from a rewrite |
| Independence from GitHub availability | Remains weak if sole runtime | Still plausible, but external host untested | Same external-runtime gate as B |
| Exact analytical preservation | Must resolve matching-runtime golden gate | Same gate; existing Python engines can remain batch jobs | Same gate plus broader behavior/migration risk |
| Historical data | Can adopt tested SQL/columnar interfaces | Matches measured role-based storage split | No demonstrated advantage requiring full rewrite |
| Season management | Config contract can be added | Incremental domain contract fits | Possible, but not separately demonstrated |
| Institutional research | Shared architecture works locally | Same shared core with isolation | No need for seven services or total rewrite |
| Zero additional recurring cost | Existing operational bridge | Local pilot fees$0; hosted long-run budget unknown | Duplicate hosted resource budget unknown |
| Migration risk | Lowest immediate change | Controlled incremental risk | Highest parity and duplicate-state burden |
| Decision | Retain as operational bridge | Preferred hypothesis, not stack approval | No evidence justifies full reconstruction now |

Recommendation: preserve the app, methods, archives and source discipline; keep a narrow transactional facts boundary and immutable versioned publications; use portable structured history and shared research. Do not commit to Workers/D1/R2 until their actual account/runtime semantics and zero-charge envelope are tested. A/B/C cannot repair delayed source publication.

## Resource and Cost Assessment

No purchases, accounts, paid API use, source quota credentials, recurring timers, deployments or production writes. Additional service fees incurred:$0; existing subscriptions/hardware/maintenance were not financially audited.

The four final engine workers consumed34.499 CPU seconds, peak38.35MB per process. The research demonstration used about5.48 seconds wall and46.9MB peak worker RSS. P1 used about3.60 seconds wall and77.65MB main-process RSS. P3/P6/P7 measurements are in Pass-B.md; storage worker peak was about401MB. These are per-process figures, not a claimed simultaneous-host peak.

DuckDB2.0.1 and PyArrow26.0.1 were installed in an isolated local environment; no football-service acquisition or account was involved. Dependency wheels were about80MB; installed environment about251MB, excluded from the deliverable. Generated benchmark/relocation copies are transient and reproducible. No GPU or large computing workload was used.

Ten-year team-stat storage under11.3MB JSON or1.5MB Parquet does not certify the complete ten-year institution, video, full raw-response retention or hosted free tiers. Actual audience, hosted CPU/quota/billing/backup capacity and maintenance remain unresolved.

## Concrete Decisions Needed Before Further Reconstruction

1. **Matching analytical runtime:** provide an already available pinned production-matching Python3.11 environment, or separately approve obtaining that runtime for an offline rerun. No model/tolerance change. Exact patch/build and package/config hashes must be captured; this does not authorize production changes.
2. **External nonproduction proving account:** approve one named staging provider/account/project only after plan/terms/billing review. Candidate scope is one lightweight facts endpoint, one transactional store and a finite fourteen-day timer observation, separate credentials and source allowlist, no production writes, no paid upgrades. Cloudflare Workers/D1 remains a candidate, not the accepted technology.
3. **Operational observation:** authorize finite hosted scheduling and two-vantage public-read measurements using existing permitted inputs. Keep at least100 completed games and six publisher-separated real ranking/selection releases as a representative acceptance target when calendar opportunity permits. Independent actual-event clocks, unknown/miss accounting and confidence intervals are mandatory.
4. **Independent private backup:** designate an existing permitted device/account/destination, quota, key custodian and recovery access. Then rehearse actual loss-of-primary access. No destination or credentials were fabricated.
5. **Film reference expansion:** review the delivered candidates and source-specific rights if expanding toward the original20-approved-item gate. No footage acquisition or evaluation follows from approving a reference catalog.
6. **Production transition:** remains a separate decision after exact parity, hosted facts acceptance, source timing, reader/PWA compatibility, independent restore and rollback. No experiment success authorizes migration.

No routine local implementation approval was needed. The deliverable is concrete and reviewable; all remaining restrictions and failed gates are preserved.

Automatic approval review rejected the attempted Python3.11 download from releases.astral.sh, citing conflict with the offline experiment. It was not retried or bypassed. This explicit blocker is why matching-runtime proof requires a separate decision.
""")
print(json.dumps({'implementation_content_revision':implrevision,'requirements':len(original),'outcomes':statuses},indent=2))
