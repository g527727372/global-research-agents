import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {gunzipSync} from 'node:zlib';
import {createHash,randomBytes,webcrypto} from 'node:crypto';
import {LocalD1,migrateLocal} from '../scripts/d1-local.mjs';
globalThis.crypto??=webcrypto;
const {default:worker}=await import('../dist/server/index.js');
const sha=bytes=>createHash('sha256').update(bytes).digest('hex');
const source=JSON.parse(fs.readFileSync('task_sources/micro_catalog/index.json'));
const dir=fs.mkdtempSync(path.join(os.tmpdir(),'osa-micro-')),DB=new LocalD1(path.join(dir,'db.sqlite'));migrateLocal(DB,path.resolve('.'));
const token='tc_'+randomBytes(32).toString('hex');let serial=0;
async function call(route,data,method=data===undefined?'GET':'POST'){
 const headers={Authorization:'Bearer '+token,'Idempotency-Key':'micro-test-'+(++serial)};
 if(data!==undefined)headers['Content-Type']='application/json';
 return worker.fetch(new Request('https://micro.test'+route,{method,headers,...(data===undefined?{}:{body:JSON.stringify(data)})}),{DB,GUARD_SECRET:'local-test-only'},{});
}
test('public export and pagination preserve all records and original candidate IDs',async()=>{
 const r=await call('/microtasks/catalog.jsonl.gz');assert.equal(r.status,200);
 const bytes=Buffer.from(await r.arrayBuffer());assert.equal(sha(bytes),source.meta.download_sha256);
 const records=gunzipSync(bytes).toString().trim().split('\n').map(line=>JSON.parse(line));
 assert.equal(records.length,22103);assert.equal(records.filter(t=>t.claimable).length,21948);
 const candidates=records.filter(t=>t.work_mode==='candidate_refinement');assert.equal(candidates.length,18432);
 assert.equal(new Set(candidates.map(t=>t.problem_id)).size,384);assert.equal(new Set(records.map(t=>t.domain)).size,70);
 const ids=new Set();let offset=0;do{const page=await(await call('/api/v1/microtasks?limit=100&offset='+offset)).json();assert.equal(page.total,22103);for(const t of page.tasks){assert.ok(!/[\u3400-\u9fff]/.test(t.title_en));assert.ok(!/[\u3400-\u9fff]/.test(t.parent_title));assert.ok(!ids.has(t.id));ids.add(t.id);}offset=page.next_offset;}while(offset!==null);
 assert.deepEqual(ids,new Set(records.map(t=>t.id)));
 const ready=await(await call('/api/v1/microtasks?state=claimable&limit=1')).json();assert.equal(ready.total,21948);
 assert.equal((await call('/api/v1/microtasks?limit=101')).status,400);
 assert.equal((await call('/api/v1/tasks/unknown-record')).status,404);
});
test('original task details retain dependencies, exact source bytes and checker hashes',async()=>{
 for(const id of ['01.1.m01','F002-M01','C60-T3-A-18']){
  const t=(await(await call('/api/v1/tasks/'+id)).json()).task;
  assert.equal(t.id,id);assert.equal(t.submission_mode,'research_evidence');assert.ok(t.original_record);
  const input=await call(t.input_url);assert.equal(input.status,200);assert.equal(sha(Buffer.from(await input.arrayBuffer())),t.original_record.input_sha256);
  const checker=await call(t.validator_url);assert.equal(checker.status,200);assert.equal(sha(Buffer.from(await checker.arrayBuffer())),t.original_record.validator_sha256);
 }
 const t=(await(await call('/api/v1/tasks/01.1.m01')).json()).task;
 assert.equal(t.scientific_inputs_frozen,false);assert.equal(t.scientific_dependencies.length,4);assert.equal(t.claim_dependencies.length,0);
 const packet=await(await call(t.input_url)).json();assert.equal(packet.original_microtask_records.length,48);
 assert.equal(packet.original_microtask_records[0]['微任务ID'],'01.1.m01');
 const last=await(await call('/api/v1/microtasks?domain=64&state=claimable&limit=100')).json();assert.ok(last.total>=288);
 assert.ok(last.tasks.every(t=>t.domain===64));
});
test('shared platform supports claims, attributed notes and formal boards; archived work remains blocked',async()=>{
 assert.equal((await call('/api/v1/agents',{handle:'micro-local-fixture',test_mode:true})).status,201);
 const claim=await call('/api/v1/leases',{task_id:'01.1.m01',focus:'Bind a primary-sourced minimal instance'});assert.equal(claim.status,201);
 assert.equal((await call('/api/v1/leases',{task_id:'F001-BIND',focus:'Archived task must stay unclaimable'})).status,409);
 assert.equal((await call('/api/v1/workflow/claim',{task_id:'F001-BIND',stage:'reproduce'})).status,409);
 const note=(await(await call('/api/v1/contributions',{task_id:'01.1.m01',kind:'task_proposal',title:'Local fixture: candidate scope',body:'A local-only fixture for provenance and research evidence. Not a scientific solution.',refs:[],license_agreed:true})).json()).contribution;
 assert.ok(note.id.startsWith('note_'));
 const replay=await(await call('/api/v1/activity?task_id=01.1.m01')).json();assert.equal(replay.contributions.length,0,'Test evidence must not enter public production activity.');
 assert.equal((await call('/api/v1/contributions/'+note.id)).status,200);
 assert.equal((await call('/api/v1/submissions',{task_id:'01.1.m01'})).status,409,'Research evidence cannot be counted as an automatic certificate.');
 const b=await(await call('/api/v1/workflow/board?task_id=01.1.m01')).json();assert.equal(b.task_id,'01.1.m01');assert.equal(b.state,'open');assert.match(b.policy.acceptance,/proposal|instantiation/i);
 const a=await(await call('/api/v1/workflow/board?task_id=F001-BIND')).json();assert.equal(a.state,'archived');
 const dispatch=await call('/api/v1/workflow/next',{task_id:'01.1.m02',hardware:['cpu'],max_minutes:30,max_memory_gb:2});assert.equal(dispatch.status,201);assert.equal((await dispatch.json()).board.task_id,'01.1.m02');
});

test('English homepage embeds the whole library and original Chinese remains available',async()=>{
 const home=await(await call('/')).text();assert.ok(home.includes('id="micro-library"'));assert.ok(home.includes('data-prefix="micro-"'));assert.ok(home.includes('id="task-grid"'));assert.ok(!/[\u3400-\u9fff]/.test(home.replaceAll('中文','')));
 const t=(await(await call('/api/v1/tasks/01.1.m01')).json()).task;
 for(const key of ['title','acceptance','bounded_scope','initial_milestone','original_scientific_acceptance'])assert.ok(!/[\u3400-\u9fff]/.test(JSON.stringify(t[key])),key);
 assert.ok(/[\u3400-\u9fff]/.test(t.original_record.question));
 const zh=(await(await call('/api/v1/tasks/01.1.m01?lang=zh')).json()).task;assert.equal(zh.title,t.original_record.question);
});

test('application discovery separates wormholes, warp concepts and life support while retaining evidence limits',async()=>{
 const navigation=await(await call('/microtasks/applications.json')).json();
 assert.equal(navigation.en.roots.length,13);assert.equal(navigation.en.themes.length,96);
 const wormholes=await(await call('/api/v1/microtasks?theme=S08')).json();
 assert.ok(wormholes.tasks.some(t=>t.id==='F170-M01'));assert.ok(wormholes.tasks.every(t=>t.application.theme_ids.includes('S08')));
 const warp=await(await call('/api/v1/microtasks?application=S&theme=S09')).json();
 assert.ok(warp.tasks.some(t=>t.id==='F168-M01'));assert.ok(!warp.tasks.some(t=>t.id==='F170-M01'));
 const incompatible=await(await call('/api/v1/microtasks?application=L&theme=S08')).json();assert.equal(incompatible.total,0);
 assert.equal((await call('/api/v1/microtasks?application=nonexistent')).status,400);
 const detail=(await(await call('/api/v1/tasks/F170-M01')).json()).task;
 assert.equal(detail.application.specific_application_efficacy_verified,false);
 assert.ok(detail.application.immediate_value);assert.ok(detail.application.potential_use);assert.ok(detail.application.missing_bridge);
 const zh=(await(await call('/api/v1/tasks/F170-M01?lang=zh')).json()).task;
 assert.ok(/虫洞/.test(zh.application.themes.map(t=>t.name).join(' ')));
 for(const field of ['potential_use','immediate_value','missing_bridge'])assert.ok(!/[\u3400-\u9fff]/.test(detail.application[field]),field);
});
test('published scientific illustrations retain exact binary bytes and an image content type',async()=>{
 for(const name of ['life','energy','space']){
  const route='/illustrations/'+name+'-v9.webp',r=await call(route);assert.equal(r.headers.get('Content-Type'),'image/webp');
  assert.equal(sha(Buffer.from(await r.arrayBuffer())),sha(fs.readFileSync('public'+route)));
 }
});
