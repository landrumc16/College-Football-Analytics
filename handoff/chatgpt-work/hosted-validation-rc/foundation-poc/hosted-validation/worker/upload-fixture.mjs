// Explicit-send staging helper. No default network; never contacts football providers.
import {readFile} from 'node:fs/promises';
import {canonical,signedHeaders} from './worker.mjs';
const [origin,path,flag]=process.argv.slice(2);
if(!origin||!path)throw Error('usage: node upload-fixture.mjs https://cfa-proof-facts.<stage>.workers.dev batch.json [--send]');
const url=new URL(origin);if(url.protocol!=='https:'||!url.hostname.startsWith('cfa-proof-facts.')||!url.hostname.endsWith('.workers.dev')||url.pathname!=='/'||url.search||url.hash)throw Error('only exact cfa-proof-facts staging origin allowed');
const input=JSON.parse(await readFile(path,'utf8'));if(input.observations?.some(r=>r.provenance!=='synthetic'||!r.source_id.startsWith('fixture:')))throw Error('synthetic fixtures only');
if(flag!=='--send'){console.log('Prepared fixture contract; dry run, no requests. Review expected_revision and use --send only after staging approval.');process.exit(0);}
const secret=process.env.INGEST_SECRET;if(!secret||secret.length<32)throw Error('temporary INGEST_SECRET missing');
const body=canonical(input),headers=await signedHeaders(secret,'POST','/v1/ingest',body);
const r=await fetch(url.origin+'/v1/ingest',{method:'POST',headers,body});console.log(JSON.stringify({status:r.status,receipt:await r.json()}));if(!r.ok)process.exitCode=1;
