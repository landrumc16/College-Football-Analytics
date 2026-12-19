// 24-team (2027-28) College Football Playoff: the browser what-if engine must match cfp.py exactly under the 2027 rules,
// fill all 24 places and crown one champion. The fixture is the retained 2026 scenario input with the 2027 rules applied
// (synthetic, for testing only; tests/test_cfp_24_team.py checks the Python side against the same fixture).
import assert from 'node:assert/strict'
import {readFile} from 'node:fs/promises'
import ts from 'typescript'
const source=await readFile('web/src/scenarios.ts','utf8')
const js=ts.transpileModule(source,{compilerOptions:{module:ts.ModuleKind.ESNext,target:ts.ScriptTarget.ES2022}}).outputText
const {simulate}=await import('data:text/javascript,'+encodeURIComponent(js))
const fixture=JSON.parse(await readFile('web/tests/fixtures/scenario-24-team-fixture.json','utf8'))
assert.equal(fixture.input.selection_rules.field_size,24)
for(const c of fixture.cases){
  const result=simulate(fixture.input,c.overrides,fixture.now)
  const teams=result.teams.map(({team,conference_title,cfp_field,national_title})=>({team,conference_title,cfp_field,national_title}))
  assert.deepEqual(teams,c.teams,'24-team browser simulation must match Python exactly')
  assert.ok(Math.abs(teams.reduce((s,t)=>s+t.cfp_field,0)-24)<.003)
  assert.ok(Math.abs(teams.reduce((s,t)=>s+t.national_title,0)-1)<.003)
}
console.log(JSON.stringify({cfp24PythonBrowserParity:'exact',cases:fixture.cases.length}))
