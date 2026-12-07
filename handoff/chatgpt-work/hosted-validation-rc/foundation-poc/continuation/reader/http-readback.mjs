import {createServer} from 'node:http';
import {readFile,writeFile} from 'node:fs/promises';
import {resolve,sep} from 'node:path';
import assert from 'node:assert/strict';
import {Reader} from './reader.mjs';
const parent=resolve('foundation-poc/continuation/core/results');let mode='previous';let requests=0;
const server=createServer(async(req,res)=>{try{const root=resolve(parent,mode==='previous'?'public-stale':mode),p=resolve(root,'.'+req.url);if(!p.startsWith(root+sep))throw Error('path');let b=await readFile(p);if(mode==='previous'&&req.url==='/facts-manifest.json'){const fm=JSON.parse(b),m=JSON.parse(await readFile(resolve(root,'manifest.json')));b=Buffer.from(JSON.stringify({...fm,facts_revision:m.facts_revision,facts_sha256:m.facts_sha256,artifact:m.artifacts.facts,official_field:m.official_field}));}requests++;res.writeHead(200,{'Content-Type':'application/json','Cache-Control':'no-store'});res.end(b)}catch{res.writeHead(404);res.end()}});
await new Promise(r=>server.listen(0,'127.0.0.1',r));const base=`http://127.0.0.1:${server.address().port}/`;
try {
 const reader=new Reader(async(path,options)=>{const r=await fetch(base+path,options);if(!r.ok)throw Error('HTTP '+r.status);return r.text()});
 await reader.refresh();assert.equal(reader.state.status,'Current');const completeRevision=reader.state.analytics.manifest.facts_revision;
 mode='public-stale';await reader.refresh();assert.equal(reader.state.status,'Analytics Pending');assert.ok(reader.state.facts.revision>completeRevision);assert.equal(reader.state.analytics.manifest.facts_revision,completeRevision);
 mode='public';await reader.refresh();assert.equal(reader.state.status,'Current');
 mode='public-unapproved';const fresh=new Reader(reader.get);await fresh.refresh();assert.equal(fresh.state.status,'Analytics Pending');assert.equal(fresh.state.analytics,null);assert.ok(fresh.state.facts);
 await writeFile(new URL('./http-results.json',import.meta.url),JSON.stringify({passed:true,checks:8,requests,transport:'ordinary loopback HTTP, separate independent Node consumer of Python publisher files',external_public:false,complete_revision:completeRevision},null,2));console.log('8 independent HTTP checks passed;',requests,'ordinary requests');
} finally {server.closeAllConnections();await new Promise(r=>server.close(r))}
