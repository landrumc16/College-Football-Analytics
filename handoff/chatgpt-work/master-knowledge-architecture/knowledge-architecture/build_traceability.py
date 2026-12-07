"""Preserve the complete prior104-row ledger, append knowledge mappings only."""
import csv,hashlib,json,pathlib
HERE=pathlib.Path(__file__).resolve().parent;SOURCE=HERE.parent/'prior/foundation-poc/hosted-validation/Requirements-Hosted-Validation.csv'
CABINETS={'ID','SE','GE','ST','RA','PL','RE','CO','PR','HI','SC','ME','AN','RS','EV'}
# Explicit row-level mapping: canonical owners/references | predetermined consumer contract | meaningful acceptance recipe.
SPEC='''A-01|GE ID SE EV|Home/Teams factual bundle|Accept an authorized final revision, expose it independently of failed analytics, and preserve event/source/readback clocks.
A-02|RA ID SE EV|Rankings official AP release|Accept one complete AP release with stable teams and source authority; no mixed or partial release.
A-03|RA ID SE EV|Rankings official Coaches release|Accept one complete Coaches release and preserve actual release versus detection/publication times.
A-04|RA SE GE ID EV|Playoffs official field; Rankings CFP release|Keep official field/seeds distinct from simulated forecasts and retain season-specific rules/release evidence.
A-05|GE ID SE EV|Home/Teams schedule and shared next-game selector|Version kickoff/site/status changes; retain unknown kickoff, correct football season and canceled-event exclusion.
A-06|ST GE SE ID EV|Teams standings/record view|Reconcile records from accepted eligible results with explicit season/membership definition and correction lineage.
A-07|EV ID|Policy-filtered query/resolve for every page|Require action/scope-specific permissions and provenance families; configuration presence is not permission verification.
A-08|GE RA EV|Every facts-bearing bundle|Preserve provisional/verified/corrected state and withhold unsafe conflict without silently upgrading confidence.
A-09|GE RA EV|Version-pinned facts and update notifications|Duplicate/out-of-order observations cannot regress current truth; legitimate corrections preserve prior versions.
A-10|GE RA SE EV|Historical query/resolve as_of and pinned version|Retrieve exact known-at versions under current rights while preserving retained historical hashes.
A-11|EV GE RA AN|Shared freshness/status envelope|Expose source/event/known/publication/readback clocks separately; old analytics show Update Pending after newer facts.
A-12|GE RA EV|Actual-event SLO observation contract|Measure all eligible events from independently established actual event time; unknown clocks/misses/outages remain in reporting.
B-01|ST GE ID SE EV|Teams statistics|Return defined team-game/season measures with provenance, units, population and missingness; preserve existing calculations.
B-02|ST PL ID GE SE EV|Teams player/statistics detail|Join only verified person/role/game identities; missing snaps or statistics are not zero.
B-03|ST AN GE SE EV|Teams opponent-adjusted analytical packet|Preserve exact approved opponent/population/method and input versions; facts can advance while packet is stale.
B-04|AN GE ST SE EV|Teams schedule-strength packet|Use the same schedule/rating cutoff and supported population as the preserved engine.
B-05|HI SE ST RA EV|Research historical comparison; Teams program context|Compare compatible historical definitions and disclose missing seasons, revisions and changed membership.
B-06|ST SC AN GE EV|Teams offense view|Display supported opponent-adjusted offense and sample limits; tactical inference requires separate SC evidence.
B-07|ST SC AN GE EV|Teams defense view|Retain opposing-offense strength/context and uncertainty rather than treating weak opponents as proven defense quality.
B-08|ST SC GE PL EV|Teams special-teams view|Keep role-specific kicking/punting/return definitions and unsupported blocking/coverage judgments separate.
B-09|AN ST GE SE RS EV|Teams trend/outlook|Distinguish recent form from season strength, opponent/game-state effects and random variation under preserved thresholds.
B-10|RS ST AN EV|Research registered study|Reproduce pinned data/method, retain nulls and record independent-validation type without automatic promotion.
C-01|AN GE ID SE EV|Home/Teams forecast|Preserve exact margin/probability/calculation configuration and input cutoff for the same game.
C-02|AN SC PL ST GE EV|Teams matchup forecast|Return the approved model's supported factors; unknown scheme/personnel does not create an invented adjustment.
C-03|AN SE GE ID EV|Playoffs conference projection|Preserve season-specific conference rules, same schedule/input versions, seed and simulation parameters.
C-04|AN RA SE GE EV|Playoffs simulations and what-if request|Keep official selections versus counterfactual outputs explicit; preserve existing scenario mathematics and uncertainty.
C-05|AN PL RE ST SE EV|Preseason/future-season forecast request|Missing approved future priors blocks forecasts while next-season facts remain readable; never borrow priors silently.
C-06|AN HI RE CO PL ST SE RS EV|Teams program trajectory|Freeze forecast horizon/cutoff and show confidence/confounding; future outcomes cannot leak into past context.
C-07|AN RS EV|Research challenger registry|Separate model IDs/methods/issues and compare identical populations/cutoffs; no automatic replacement of Official.
C-08|RS AN EV|Research validation record|Separate same-code reproduction, independent calculation and fresh confirmation with explicit reviewer/dependence evidence.
C-09|AN GE SE EV|Immutable issued forecast resolve|Attempts to rewrite an issued forecast fail; corrections/evaluations reference the original issue without changing bytes.
C-10|AN GE RS EV|Teams/Research accountability|Score authentic before-kickoff issues against named outcome revisions; exclude unsupported/reconstructed archives.
C-11|RS AN EV|Research model integration status|Require frozen test design, practical/statistical improvement and explicit owner promotion decision before model change.
C-12|AN ST GE SC EV|Teams forecast explanation|Explain exact approved calculations and unsupported inputs; explanation cannot silently recalculate a different forecast.
D-01|SC ST CO ME EV|Research/Teams offensive knowledge|Link cited offensive concept and scope to actual evidence; a pass-rate proxy is not a verified playbook.
D-02|SC ST CO ME EV|Research/Teams defensive knowledge|Keep fronts/coverage statements dated and evidence-backed; incomplete camera views remain uncertain.
D-03|SC ST ME CO EV|Research special-teams systems|Record phase/role/assignment scope and source limits; outcomes alone cannot prove assignments.
D-04|SC GE PL ST RS EV|Research tactical interaction|Preserve comparable game/play/personnel context and contradictory evidence; no fabricated causal matchup effect.
D-05|PL ST SC ME EV|Teams player role; Research evaluation|Use position-specific roles/opportunity and evidence; no universal scouting grade from incomplete statistics.
D-06|CO SC HI ME EV|Teams coaching context; Research philosophy|Attribute philosophy to actual statements/dates and separate observed tactics from interpretation.
D-07|CO ID HI EV|Research coaching tree|Verify employment/mentor relationship and dates; shared school is not proof of mentorship.
D-08|HI SE SC CO EV|Research history/evolution|Preserve chronology, rule version and competing sources; observed_at cannot be mistaken for historical effective date.
D-09|SC ST HI RS EV|Research emerging tactical trend|Compare defined temporal populations with uncertainty and independent source/label evidence.
D-10|SC PL RE ST AN RS EV|Teams supported compatibility; Research study|Separate documented role/scheme fit from experimental predictive hypothesis and absent scouting evidence.
D-11|CO SC ST PL RS EV|Research coaching effectiveness|Control talent/schedule/selection and staff overlap; association cannot become individual causal credit.
E-01|ID SE GE ST RA PL RE CO PR HI SC ME AN RS EV|Teams evolving profile|Assemble one profile over canonical domains with dated coverage and unknowns, without duplicate competing truth.
E-02|PL RE ID GE EV|Teams personnel change|Require documented starter/roster/availability transitions; passing attempts do not prove a QB starter.
E-03|CO ID SE EV|Home/Teams coaching change|Preserve announced versus effective appointments, interim/shared roles and historical staff versions.
E-04|SC ME CO ST RS EV|Teams tactical change; Research evidence|Require actual tactical evidence or clearly labeled style proxy; coach hire alone does not establish scheme change.
E-05|ST AN GE SE RS EV|Teams change-versus-noise packet|Use approved opponent/sample/game-state controls and practical uncertainty thresholds; preserve null changes.
E-06|GE PL CO SC RS AN EV|Shared detect-investigate-validate-update lifecycle|An event can update facts and queue study; no finding automatically promotes a protected prediction adjustment.
F-01|RE PL ID SE EV|Teams recruiting; Research cohort|Preserve rating provider/vintage, recruitment class and nullable athlete links; unrated is not zero talent.
F-02|RE PL ID GE SE EV|Teams recruitment/entry timeline|Distinguish commitment/signing/enrollment, dated source and actual attending-school episode.
F-03|RE PL SC ST RS EV|Research talent acquisition/fit|Compare appropriate position/cohort/entry groups and label scheme compatibility uncertainty.
F-04|PL ST RE CO PR RS EV|Research development timeline|Use mature cohorts and opportunity/position controls; retain nonparticipants and incomplete careers.
F-05|PL ST GE EV|Teams player utilization|Show source-supported snaps/starts/role and coverage; no missing-to-zero transformation.
F-06|PL RE SE ST EV|Teams retention; Research continuity|Define eligible denominator and supported production; distinguish roster membership from starter/production retention.
F-07|RE PL ID SE EV|Teams transfer chronology|Verify person and origin/destination/status; preserve withdrawal/repeated entries and unknown enrollment.
F-08|RE PL EV|Teams documented departure context|Only attributed public reason is factual; destination/opportunity pattern remains context or hypothesis.
F-09|ST PL GE SE EV|Teams college player performance|Preserve role/opponent/team/season context and missing measurements for unsupported positions.
F-10|PR PL RE ID RA EV|Research college-to-draft outcome|Verify identifier namespace and nullable joins; draft-only tables cannot cover undrafted professionals.
F-11|PR ST PL RA EV|Research professional development outcome|Include undrafted route and defined1/3/5/10-year windows, right censoring, position and career opportunity limits.
F-12|RE PL CO PR ST AN RS EV|Research program/staff talent effectiveness|Separate acquisition/development/utilization and multi-school exposure; disclose confounding and credit sensitivity.
G-01|ME EV ID GE|Research film/resource discovery|Catalog official resource identity and provenance through permitted metadata access; no automatic acquisition right.
G-02|ME EV|Research permitted media reference|Record link/embed/metadata/download/process/retain/republish grants separately and withhold disallowed action.
G-03|ME SC HI CO EV|Research coaching presentation reference|Keep authorized original notes/source reference and concept context; do not copy restricted transcript/clinic content.
G-04|ME SC ST GE RS EV|Research tactical/statistical evidence|Join actual observation to game/stat context with uncertainty; association cannot become causal or predictive fact.
G-05|ME SC PL RS EV|Separately authorized film evaluation experiment|Require footage processing rights, independent labels and held-out accuracy/abstention evidence before useful evaluation claim.
G-06|ME ST PL RS EV|Separately authorized tracking experiment|Verify licensed footage, player identities, camera/occlusion robustness and computing envelope on unseen clips.
G-07|ME ST PL SC GE RS EV|Future pluggable full-game evaluation workload|Require national rights/corpus, expert labels, demonstrated role accuracy and approved resources; architecture slot is not viability proof.
H-01|RS ST GE AN EV|Research statistical department tag|A registered retained-data study shares canonical inputs, reproduces results and retains nulls without blocking facts.
H-02|RS SC ME CO ST EV|Research scheme department tag|A source-backed tactical study shares the same concepts/evidence and exposes contradictory observations.
H-03|RS PL ST RE ID EV|Research player department tag|A position-specific study shares person/role IDs and preserves coverage limits and ambiguity.
H-04|RS HI SE CO SC EV|Research history department tag|A dated chronology study preserves effective/known time and competing historical sources.
H-05|RS CO PL GE ST EV|Research team/coaching department tag|A change study shares staff/roster/season data and distinguishes association from causation.
H-06|RS AN GE SE EV|Research predictive department tag|A frozen challenger uses identical cutoff/population and immutable shadow issues without promotion authority.
H-07|RS RE PL PR CO ST EV|Research recruiting/development department tag|A mature cohort retains entrant denominator, transfers/non-NFL observation category and censoring.
H-08|RS EV ID SE|Research registry/coordination|Shared queue enforces prerequisites, rights, resource ceiling, bounded retries and essential priority across departments.
H-09|RS ST AN EV|Research question/agenda|Disclose predefined trigger/template versus independent discovery; freeze any novel method before confirmation.
H-10|RS EV ME SC|Optional approved AI-assisted adapter|Require actual inference entitlement/terms/cost, grounded evidence and human validation; no factual authority from model output.
H-11|RS EV HI AN|Research institutional memory|Preserve versioned claims, support/refutation/qualification edges, method/input hashes and restore-ready exports.
H-12|RS EV AN|Research all-verdict search|Keep failed/null/contradictory/inconclusive/superseded findings visible and distinguish independence level.
I-01|EV ID|Public audience retrieval across all pages|Verify public access, no required paid account and no private data/credential leakage; catalog design alone does not prove affordability.
I-02|ID EV|Preserved five-page frontend reading shared bundles|Run affected mobile/desktop appearance and accessibility acceptance; no new style system implied.
I-03|ID SE GE EV|Shared favorite selector and page context|Preserve saved favorite storage and explicit choices; all school selectors use same validated precedence.
I-04|ID SE GE RA AN RS EV|Home/Rankings/Teams/Playoffs/Research bundles|Verify every preserved feature has one primary destination and coherent shared knowledge context.
I-05|ID EV|Presentation adapter on all five bundles|Audit visible headings/dropdowns/tables/charts against shared Title Case helper without changing canonical source names.
I-06|AN RS EV|Compact bundle summary plus expandable details|Keep essential numbers visible and explanations expandable; verify phone height/scroll rather than assuming schema proves UX.
I-07|ID ST RA AN EV|Shared table presentation over retrieval rows|Verify Top12 frames, sticky headings/team column and responsive internal scroll across viewport cases.
I-08|RS EV HI SC ME AN|Research searchable registry|Search real authorized team/person/topic/date/verdict records and preserve null/contradictory results; no generic academy.
I-09|ID GE SE AN EV|Shared school search/comparison/matchup selector|Resolve aliases to canonical IDs, distinct comparison teams and favorite live/next-known game without invented kickoff.
I-10|EV GE RA AN|Manifest/foreground/PWA reader adapter|Verify offline shell, network-data freshness, compatible revision swap, old-response rejection and installation recovery.
I-11|AN RA HI ST EV|Preserved informational-only market/program packets|Retain existing market license boundaries, hype/report-card/ranking-depth methods and historical labels.
I-12|ID GE RA PL CO AN RS EV|Home/Teams briefing/analyst/accountability|Preserve exact structured answers and provenance; unknown inputs remain unknown and newer facts do not imply refreshed analytics.
ENG-01|GE RA EV AN RS|Independent facts bundle/publication contract|Accepted facts remain readable through optional research/prediction/browser failures; valid-only publication and actual readback required.
ENG-02|ID SE GE RA ST AN EV|Versioned query/resolve/bundle schema|Reject deep malformed types/identities/numerics/references and incompatible manifests; shallow required fields are insufficient.
ENG-03|GE RA EV|Idempotent observation and version admission|Duplicate key replay is stable, collisions fail, stale observations cannot overwrite newer facts, conflicts remain explicit.
ENG-04|SE ID GE RA AN EV|Season-aware page/research request|January/overlap/new-season cases use configured season/rules/membership; absent priors block predictions only.
ENG-05|EV ID ME RS AN|Permission-filtered public/internal/research retrieval|Test scoped rights, revocation/expiry and no path/secret leak; separately review actual credentials/private retention.
ENG-06|EV ID SE GE ST AN RS|Versioned catalog/objects export and restore|Restore exact facts/identities/methods/archives/publication state from an actually independent allowed copy and verify content.
ENG-07|EV RS AN|Resource/cost-governed scheduling and adapters|Refuse unknown/exceeded allowance, protect essential resources and audit actual account limits before paid or hosted work.
ENG-08|EV ID SE GE ST AN RS|Stable logical resolver plus SQLite/file/JSON/Parquet adapters|Relocate without changing logical identity/version/payload/hash or queries; verify exports and target-runtime behavior separately.
ENG-09|GE RA AN EV|Consistent manifest refresh and shared stale badge|An ordinary open session receives new compatible facts and cannot let stale cache/old response regress them.
ENG-10|EV RS GE RA AN|Bounded recovery/defer/escalation operating model|Routine retries and maintenance stay bounded; actionable exceptions do not silently create ongoing owner duties.
'''

def status(row):
 ident=row['ID'];family=ident.split('-')[0]
 if ident=='A-12':return 'Not demonstrated by catalog architecture: representative actual-event timing and authorized national source coverage remain operational gates.'
 if ident=='G-07':return 'Future architectural plug point retained; national full-game evaluation remains not currently viable under established data/rights/resources; no experiment authorized here.'
 if ident in {'G-05','G-06','H-10'}:return 'Experimental capability preserved; no new media processing or AI inference executed; rights/accuracy/resource gates remain.'
 if family=='I':return 'Preservation and integration acceptance requirement; original labels/evidence retained. Catalog/retrieval design does not newly verify the mobile UI, PWA or complete application behavior.'
 if family=='A':return 'Controlled filing/retrieval architecture support only; prior experiment evidence retained. Live authority, event timing and operational acceptance remain separate.'
 if family=='B':return 'Canonical inputs/retrieval mapped; prior analytical evidence retained. This architecture work does not establish additional data coverage or recompute approved methods.'
 if family=='C':return 'Protected analytical/forecast contracts mapped; prior parity/archive evidence retained. No methodology change, automatic promotion or new predictive gain established.'
 if family in {'D','E','F'}:return 'Knowledge/relationship coverage designed; representative controlled records can exercise the contract. National evidence, identity, expert and scientific acceptance are not established by the schema.'
 if family=='H':return 'Shared deterministic registry/evidence architecture mapped; prior bounded research proof retained. Full institutional expertise and autonomous discovery are not declared complete.'
 if ident=='ENG-08':return 'Local logical-location abstraction and portable exports are architecture acceptance targets; provider-specific portability remains separately gated.'
 if ident=='ENG-06':return 'Prior local recovery evidence retained; this knowledge architecture does not establish real provider/account loss recovery.'
 return 'Engineering contract mapped to prior evidence and targeted local checks; full production/hosted/integration acceptance remains separate.'

def main():
 rows=list(csv.DictReader(SOURCE.open(newline='')));fields=list(rows[0]);mapping={}
 for line in SPEC.strip().splitlines():
  ident,cabs,contract,test=line.split('|',3);assert ident not in mapping;assert set(cabs.split())<=CABINETS;mapping[ident]=(cabs,contract,test)
 assert len(rows)==104 and len({r['ID'] for r in rows})==104 and set(mapping)=={r['ID'] for r in rows}
 additions=['Cabinets','RetrievalContract','AcceptanceTest','CurrentStatus'];assert not set(additions)&set(fields)
 target=HERE/'Requirements-Knowledge-Traceability.csv'
 with target.open('w',newline='') as f:
  writer=csv.DictWriter(f,fieldnames=fields+additions);writer.writeheader()
  for row in rows:
   cabs,contract,test=mapping[row['ID']];writer.writerow({**row,'Cabinets':';'.join(cabs.split()),'RetrievalContract':contract,'AcceptanceTest':'TC-'+row['ID']+': '+test+' Architectural acceptance recipe; not a claim that the complete product requirement passed.','CurrentStatus':status(row)})
 reread=list(csv.DictReader(target.open(newline='')));assert [{k:r[k] for k in fields} for r in reread]==rows
 manifest={'source':str(SOURCE.relative_to(HERE.parent)),'source_sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),'output':target.name,'output_sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'rows':len(rows),'original_column_count':len(fields),'appended_columns':additions,'original_ids_order_and_all_cells_preserved':True,'cabinet_count':len(CABINETS),'code_sha256':hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest(),'scope':'Architecture traceability and acceptance recipes; prior feasibility and experiment fields unchanged; no blanket completion declaration.'}
 (HERE/'Requirements-Preservation.json').write_text(json.dumps(manifest,indent=2)+'\n');print(json.dumps(manifest,indent=2))
if __name__=='__main__':main()
