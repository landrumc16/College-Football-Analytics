// V10 M9: briefings, since-last-visit changes and the Structured Football Analyst answer only from published evidence.
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {buildSync} from 'esbuild'
// Bundled (briefing.ts imports the shared hypothetical-matchup helper); same approach as analyst-golden.mjs.
const bundle=buildSync({entryPoints:['web/src/briefing.ts'],bundle:true,format:'cjs',platform:'node',write:false,logLevel:'silent',resolveExtensions:['.ts','.js']})
const mod={exports:{}}
new Function('module','exports',bundle.outputFiles[0].text)(mod,mod.exports)
const {snapshot,changesSince,briefing,answer,QUESTIONS}=mod.exports
const J=x=>JSON.parse(JSON.stringify(x))   // values from the VM realm

const report={generated_at:'2026-12-03T17:00:00Z',retrieved_at:'2026-12-03T17:00:00Z',data_changed_at:'2026-12-02T09:00:00Z',
  rankings:[{team:'Texas Tech',rank:7,rating:18.7,wins:11,losses:1},{team:'Utah',rank:9,rating:21,wins:12,losses:0}],
  schedule:[{game_id:1,week:1,home:'Texas Tech',away:'Baylor',completed:true,home_score:30,away_score:20},
            {game_id:2,week:14,home:'Utah',away:'Texas Tech',completed:false,home_score:null,away_score:null}],
  predictions:[{game_id:2,week:14,home:'Utah',away:'Texas Tech',home_win_probability:0.57,home_margin:2.3,confidence:'Lean',neutral_site:true}],
  cfp:{teams:[{team:'Texas Tech',cfp_field:1},{team:'Utah',cfp_field:1}]}}
const poll={ap_top25:[{team:'Texas Tech',rank:9}],cfp_top25:[{team:'Texas Tech',rank:9},{team:'Utah',rank:2}]}
const paths={generated_at:'2026-12-03T17:05:00Z',status:'projection',teams:[{team:'Texas Tech',cfp_field:1,
  conference_path:{status:'in championship game',statement:'Plays Utah for the Big 12 title; model chance to win 42.8%.'},
  cfp_path:{status:'undecided',statement:'Model chance to make the field 100.0%; selection is decided by the committee.'},
  own_games:[{game:'Texas Tech vs Utah (Big 12 Championship)',opponent:'Utah',win:{cfp_field:1,first_round_bye:0.4},loss:{cfp_field:1,first_round_bye:0}}],
  other_results:[]}]}
const s={report,poll,paths}

// Snapshots and changes since the last visit
const now=snapshot('Texas Tech',s)
assert.deepEqual([now.rank,now.committee_rank,now.ap_rank,now.completed,now.cfp_field],[7,9,9,1,1])
assert.equal(snapshot('Nobody',s),null)
assert.deepEqual(J(changesSince(null,now,report)),[])
assert.deepEqual(J(changesSince(now,now,report)),[])
const earlier={...now,rank:10,committee_rank:null,cfp_field:0.62,completed:0}
const changes=J(changesSince(earlier,now,report).map(c=>c.text))
assert.deepEqual(changes,['Won 30–20 vs. Baylor','Model rank #10 → #7','Committee rank unranked → #9','Playoff chance 62% → 100%'])
assert.deepEqual(J(changesSince({...now,team:'Utah'},now,report)),[],'a different team is never compared')

// Briefing line
const b=briefing('Texas Tech',s)
assert.equal(b.headline,'Committee #9 · Playoff chance 100%')   // record, rank and next game are already in the My Teams row
assert.equal(b.next,undefined)
assert.match(b.path,/a win means 100% to make the field, a loss 100%/)

// Every question: evidence, uncertainty, freshness and a link to an existing section
for (const q of QUESTIONS) {
  const a=answer(q.id,'Texas Tech',{...s,outlook:{teams:[{team:'Texas Tech',answers:{record:'11–1 against 9.1 wins expected.',how_good:'14th of 138.',
      direction:'Trending up over the last four games.',strengths:'Offense 9th.',weaknesses:'Defense 40th.'}}]},
    accountability:{outcomes_as_of:'2026-12-03T13:00:00Z',incumbent_baseline:{games:259,winner_accuracy:0.6795,brier:0.20175}}},earlier,'Utah')
  assert.ok(a.answer && a.uncertainty && a.freshness && a.link.tab, q.id)
  assert.ok(['profile','cfp','predictions','validation','compare','history'].includes(a.link.tab))
  // Answered questions name their evidence; a source that is not published is reported as unavailable, never estimated.
  if (['history','personnel'].includes(q.id)) assert.equal(a.available,false,`${q.id} without its published file is unavailable`)
  else assert.ok(a.available && a.evidence.length>0, `${q.id} names its evidence`)
}
const playoff=answer('playoff','Texas Tech',s)
assert.match(playoff.answer,/Beat Utah: 100%; lose: 100%/)
assert.match(playoff.uncertainty,/simulated 0% is not elimination/)
assert.match(answer('next','Texas Tech',s).uncertainty,/43% underdog would still win about 43 of 100/)
const withOutlook=answer('next','Texas Tech',{...s,outlook:{teams:[{team:'Texas Tech',answers:{next_matchup:'vs Utah: 43% official win chance. Utah is 9th in model strength (12–0).'}}]}}).answer
assert.equal((withOutlook.match(/official win chance/g)||[]).length,1,'the chance is stated once')
assert.match(withOutlook,/Utah is 9th in model strength/)
assert.match(answer('next','Utah',s).uncertainty,/57% favorite would still lose about 43 of 100/)
assert.match(answer('reliability','Texas Tech',{...s,accountability:{incumbent_baseline:{games:259,winner_accuracy:0.6795,brier:0.20175}}}).answer,/259 completed games.*68%.*0\.202/)

// Missing evidence stays unknown: nothing is estimated in its place
for (const q of ['record','strength','reliability']) {
  const a=answer(q,'Texas Tech',s)
  assert.equal(a.available,false); assert.match(a.answer,/Nothing is estimated/); assert.deepEqual(J(a.evidence),[])
}
assert.equal(answer('playoff','Utah',s).available,false)
const helped={...paths,teams:[{...paths.teams[0],team:'BYU',own_games:[],other_results:[{helps:'Indiana beats UCLA',measure:'cfp_field',if_helps:1,if_hurts:0}]}]}
assert.equal(briefing('BYU',{report,poll,paths:helped}).path,'Result that helps most: Indiana beats UCLA (0% → 100%).')
assert.equal(briefing('Utah',{report,poll}).path,null)
assert.match(answer('changes','Texas Tech',s,null).answer,/No earlier visit/)
assert.match(answer('next','Baylor',s).answer,/No upcoming game/)
console.log('briefing unit: PASSED')
