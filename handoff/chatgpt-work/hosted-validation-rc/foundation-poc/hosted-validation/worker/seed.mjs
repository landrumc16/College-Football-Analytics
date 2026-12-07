// Local preparation only. Explicit synthetic field/scores, retained canonical school IDs.
import {readFile,writeFile} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
import {canonical,sha} from './worker.mjs';
export async function seed(db){
 const schema=await readFile(new URL('./schema.sql',import.meta.url),'utf8');await db.exec(schema);
 const rows=JSON.parse(await readFile(new URL('../../upstream/research/v6/identities.json',import.meta.url),'utf8')).seasons['2026'];
 const teams=rows.slice(0,25).map(x=>({id:'team:ncaa:'+x.ncaa_team_id,label:x.team}));
 const facts={schema:'hosted-canonical-facts/1',season:2026,phase:'synthetic-proof',synthetic:true,methodology_version:'unchanged-models-not-executed',games:{},rankings:{},official_field:[]};
 const payload=canonical(facts),hash=await sha(payload),prepared=new Date().toISOString();
 await db.batch([
  ...teams.map(t=>db.prepare('INSERT INTO teams VALUES(?,?,?)').bind(t.id,2026,t.label)),
  db.prepare('INSERT INTO games VALUES(?,?,?,?,?)').bind('game:2026:proof-1',2026,teams[0].id,teams[1].id,'2026-01-01T00:00:00Z'),
  db.prepare('INSERT INTO games VALUES(?,?,?,?,?)').bind('game:2026:proof-2',2026,teams[2].id,teams[3].id,'2026-01-01T00:00:00Z'),
  db.prepare('INSERT INTO sources VALUES(?,?,?,?)').bind('fixture:school',1,1,'provisional'),
  db.prepare('INSERT INTO sources VALUES(?,?,?,?)').bind('fixture:verification',1,1,'verified'),
  db.prepare('INSERT INTO sources VALUES(?,?,?,?)').bind('fixture:selection',1,1,'official_selection'),
  db.prepare('INSERT INTO sources VALUES(?,?,?,?)').bind('real:disabled',0,0,'disabled'),
  db.prepare('INSERT INTO heads VALUES(?,?,?,?)').bind(2026,0,payload,hash),
  db.prepare('INSERT INTO revisions VALUES(?,?,?,?,?)').bind(2026,0,payload,hash,prepared),
  db.prepare("UPDATE storage_budget SET revisions_bytes=? WHERE id='pilot'").bind(new TextEncoder().encode(payload).byteLength)
 ]);return {teams,facts};
}
