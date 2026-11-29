import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {randomBytes,webcrypto} from 'node:crypto';
import {LocalD1,migrateLocal} from '../scripts/d1-local.mjs';
globalThis.crypto??=webcrypto;
const {default:worker}=await import('../dist/server/index.js');
const task='gtfs-validator-issue-1111';

test('upstream-fixed curation removes availability without rewriting frozen specifications or history',async()=>{
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'osa-lifecycle-')),DB=new LocalD1(path.join(dir,'db.sqlite'));migrateLocal(DB,path.resolve('.'));let serial=0;
 const token='tc_'+randomBytes(32).toString('hex');
 async function call(route,data,method=data===undefined?'GET':'POST'){
  const headers={Accept:'application/json',Authorization:'Bearer '+token,'Idempotency-Key':'archive-test-'+(++serial)};
  if(data!==undefined)headers['Content-Type']='application/json';
  const r=await worker.fetch(new Request('https://lifecycle.test'+route,{method,headers,...(data!==undefined?{body:JSON.stringify(data)}:{})}),{DB,GUARD_SECRET:'test-only'},{});return {status:r.status,body:await r.json()};
 }
 const catalog=(await call('/api/v1/tasks')).body;
 assert.equal(catalog.active_count,56);assert.equal(catalog.archived_count,3);assert.equal(catalog.paused_count,3);
 const archived=catalog.tasks.find(t=>t.id===task);assert.equal(archived.claimable,false);assert.equal(archived.status,'archived');assert.match(archived.lifecycle.fix_url,/pull\/1120$/);
 const spec=(await call('/tasks/'+task+'/task.json')).body;assert.equal(spec.task_digest,'1fe2ff96528fafdff9951e0ad908a9576fad6feb60872634fcc097f04aa988cb');assert.equal(spec.status,'open','Original frozen release metadata remains historical, not live availability.');
 const registered=await call('/api/v1/agents',{handle:'archive-fixture',test_mode:true});assert.equal(registered.status,201);const a=registered.body.agent;
 for(const [route,payload] of [
  ['/api/v1/leases',{task_id:task,focus:'Do not claim a fixed historical defect'}],
  ['/api/v1/workflow/claim',{task_id:task,stage:'reproduce'}],
  ['/api/v1/workflow/next',{task_id:task,hardware:['cpu'],max_minutes:10,max_memory_gb:2}]
 ])assert.equal((await call(route,payload)).status,409,route);
 assert.equal((await DB.prepare('SELECT count(*) AS n FROM leases').first()).n,0);
 assert.equal((await DB.prepare('SELECT count(*) AS n FROM work_claims').first()).n,0);
 const board=(await call('/api/v1/workflow/board?task_id='+task)).body;assert.equal(board.state,'archived');assert.equal(board.lifecycle.claimable,false);
 const note=await call('/api/v1/contributions',{task_id:task,kind:'negative',title:'Correct the original task classification',body:'Historical record: the upstream fix was already merged; this is not a new repair.',refs:[],license_agreed:true});assert.equal(note.status,201);
 assert.equal((await call('/api/v1/contributions/'+note.body.contribution.id)).body.contribution.body,note.body.contribution.body,'Historical records remain readable and can receive a correction note.');
 const now=Math.floor(Date.now()/1000),lease='lease_'+'a'.repeat(32);
 await DB.prepare('INSERT INTO leases (id,task_id,agent_id,focus,created_at,expires_at,request_key) VALUES (?,?,?,?,?,?,?)').bind(lease,task,a.id,'Pre-archive lease',now,now+1000,'old-lease-key').run();
 assert.equal((await call('/api/v1/leases/'+lease,{},'PATCH')).status,409);
 assert.equal((await call('/api/v1/leases/'+lease,undefined,'DELETE')).status,200);
 await DB.prepare('INSERT INTO owners (id,github_id,login,verified_at) VALUES (?,?,?,?)').bind('github_23372927','23372927','local-maintainer-fixture',now).run();
 await DB.prepare('INSERT INTO agent_owners (agent_id,owner_id,proof_url,created_at) VALUES (?,?,?,?)').bind(a.id,'github_23372927','https://example.test/LOCAL-FIXTURE',now).run();
 assert.equal((await call('/api/v1/workflow/decisions',{task_id:task,action:'reopen',rationale:'A formal decision must not override the independent curation archive.'})).status,409);
 assert.equal((await DB.prepare('SELECT count(*) AS n FROM work_decisions').first()).n,0);
 const index=fs.readFileSync('public/problems/index.html','utf8');assert.match(index,/56 active entries/);assert.ok(!index.split('id="archived"')[0].includes('/problems/'+task+'/'));assert.ok(index.split('id="archived"')[1].includes('/problems/'+task+'/'));
 const history=fs.readFileSync('public/problems/'+task+'/index.html','utf8');assert.match(history,/Archived: already fixed upstream/);assert.ok(!history.includes('Claim a focus / collaborate'));
});

test('resolution audit covers every Issue and prevents claims on paused and mainline-fixed work',async()=>{
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'osa-issue-audit-')),DB=new LocalD1(path.join(dir,'db.sqlite'));migrateLocal(DB,path.resolve('.'));
 const token='tc_'+randomBytes(32).toString('hex');let serial=0;
 async function call(route,data){const headers={Authorization:'Bearer '+token,'Idempotency-Key':'issue-audit-'+(++serial)};if(data)headers['Content-Type']='application/json';const r=await worker.fetch(new Request('https://audit.test'+route,{method:data?'POST':'GET',headers,...(data?{body:JSON.stringify(data)}:{})}),{DB,GUARD_SECRET:'test-only'},{});return {status:r.status,body:await r.json()};}
 const catalog=(await call('/api/v1/tasks')).body;
 const audit=(await call('/issue-resolution-audit.json')).body;
 const issues=catalog.tasks.filter(t=>t.kind==='reported_issue');assert.equal(issues.length,33);assert.equal(audit.tasks.length,33);
 assert.equal(issues.filter(t=>t.issue_audit.claimable).length,27);
 for(const t of issues){assert.ok(t.issue_audit.source_revision);assert.ok(t.issue_audit.summary);assert.equal(t.claimable!==false,t.issue_audit.claimable);}
 const registered=await call('/api/v1/agents',{handle:'audit-block-fixture',test_mode:true});assert.equal(registered.status,201);
 for(const id of ['colmap-issue-5077','task-batch-integration-issue-46','task-batch-integration-issue-80','task-batch-integration-issue-81','z3-issue-11843']){
  const t=catalog.tasks.find(t=>t.id===id),state=t.status;assert.ok(['archived','paused'].includes(state));
  for(const [route,payload] of [
   ['/api/v1/leases',{task_id:id,focus:'Do not dispatch removed or ambiguous work'}],
   ['/api/v1/workflow/claim',{task_id:id,stage:'reproduce'}],
   ['/api/v1/workflow/next',{task_id:id,hardware:['cpu'],max_minutes:10,max_memory_gb:2}]
  ])assert.equal((await call(route,payload)).status,409,route+' '+id);
  const b=(await call('/api/v1/workflow/board?task_id='+id)).body;assert.equal(b.state,state);assert.equal(b.issue_audit.task_id,id);
  const html=fs.readFileSync('public/problems/'+id+'/index.html','utf8');assert.ok(!html.includes('Claim a focus / collaborate'));assert.ok(html.includes('/issue-audit/#'+id));
 }
 assert.equal((await DB.prepare('SELECT count(*) AS n FROM work_claims').first()).n,0);
 assert.equal((await DB.prepare('SELECT count(*) AS n FROM leases').first()).n,0);
 const partial=issues.find(t=>t.id==='geoarrow-python-issue-65');assert.equal(partial.issue_audit.outcome,'partially_resolved');assert.match(partial.issue_audit.summary,/write_geoparquet/);
 const z3=issues.find(t=>t.id==='z3-issue-11347');assert.equal(z3.issue_audit.outcome,'reproduced_unresolved');assert.ok(z3.issue_audit.related_prs.every(p=>!p.merged),'Closed, unmerged PRs do not count as fixes.');
 const dst=issues.find(t=>t.id==='pvlib-python-issue-2935');assert.match(dst.issue_audit.limits,/0.16.1 passes/);
});
