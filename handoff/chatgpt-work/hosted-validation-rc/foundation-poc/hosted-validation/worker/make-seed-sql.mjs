// Prepare private local SQL for a NEW proof database only. No network, account or execution.
import {readFile,writeFile} from 'node:fs/promises';
import {canonical,sha} from './worker.mjs';
const target=process.argv[2];if(!target)throw Error('usage: node make-seed-sql.mjs /absolute/local/seed.sql');
const statements=[];const mock={exec:async sql=>{statements.push(sql)},batch:async prepared=>{for(const p of prepared)statements.push(p.sql.replace(/\?/g,()=>{const v=p.values.shift();return typeof v==='number'?String(v):"'"+String(v).replaceAll("'","''")+"'"})+';')},prepare:sql=>({bind:(...values)=>({sql,values})})};
const {seed}=await import('./seed.mjs');await seed(mock);await writeFile(target,'-- SYNTHETIC PROOF DATABASE ONLY. Creates new tables; never run against production.\n'+statements.join('\n')+'\n');console.log('Wrote synthetic proof seed; no database contacted.');
