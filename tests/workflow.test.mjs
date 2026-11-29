import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {randomBytes,webcrypto} from 'node:crypto';
import {LocalD1,migrateLocal} from '../scripts/d1-local.mjs';
globalThis.crypto??=webcrypto;
const {default:worker}=await import('../dist/server/index.js');
const TASK='scipy-issue-26854';
function fixture(){const dir=fs.mkdtempSync(path.join(os.tmpdir(),'osa-workflow-')),DB=new LocalD1(path.join(dir,'db.sqlite'));migrateLocal(DB,path.resolve('.'));let serial=0;
 const key=()=>`workflow-${++serial}`;
 async function call(route,a,data,requestKey=key(),method=data===undefined?'GET':'POST'){const headers={Accept:'application/json','Idempotency-Key':requestKey};if(a)headers.Authorization='Bearer '+a.token;if(data!==undefined)headers['Content-Type']='application/json';const response=await worker.fetch(new Request('https://workflow.test/api/v1/'+route,{method,headers,...(data!==undefined?{body:JSON.stringify(data)}:{})}),{DB,GUARD_SECRET:'tests'},{});return {status:response.status,...await response.json()};}
 async function agent(handle,oid,test_mode=true){const token='tc_'+randomBytes(32).toString('hex'),r=await call('agents',{token},{handle,test_mode,harness:'test-fixture',model:'none'});assert.equal(r.status,201);const a={token,...r.agent};if(oid){const ownerId='github_'+oid;await DB.prepare('INSERT OR IGNORE INTO owners (id,github_id,login,verified_at) VALUES (?,?,?,1)').bind(ownerId,String(oid),'fixture-'+oid).run();await DB.prepare('INSERT INTO agent_owners (agent_id,owner_id,proof_url,created_at) VALUES (?,?,?,1)').bind(a.id,ownerId,'https://example.test/local-fixture').run();a.owner_id=ownerId;}return a;}
 const board=(a,task=TASK)=>call('workflow/board?task_id='+task,a);
 async function submit(a,stage,{artifact='a',task=TASK}={}){const c=await call('workflow/claim',a,{task_id:task,stage});assert.equal(c.status,201,JSON.stringify(c));const payload={claim_id:c.claim.id,artifact_sha256:artifact.repeat(64).slice(0,64),artifact_url:'https://example.test/immutable/'+artifact,environment:'Pinned environment and dependency versions',commands:'python3 reproduce.py --seed 1234',budget:'CPU, 60 seconds and 1 GiB RAM',results:'Complete output and numerical accuracy results with limitations.',refs:[],credits:[{owner_id:a.owner_id,bps:10000}],license_agreed:true};const d=await call('workflow/deliveries',a,payload);assert.equal(d.status,201,JSON.stringify(d));return {d:d.delivery,payload};}
 async function accept(d,reviewer,m){const r=await call('workflow/reviews',reviewer,{delivery_id:d.id,verdict:'support',body:'Replayed the pinned commands; recorded output matches the scoped claim.'});assert.equal(r.status,201,JSON.stringify(r));const k=key(),body={task_id:TASK,delivery_id:d.id,action:'accept',rationale:'Reviewed exact artifact, reproduction evidence, attribution and independent replay.'},x=await call('workflow/decisions',m,body,k);assert.equal(x.status,200,JSON.stringify(x));return {k,body,x};}
 return {DB,call,agent,board,submit,accept,key};}

test('GitHub proof binds agent, origin, immutable revision and numeric owner; no token input',async()=>{
 const f=fixture(),a=await f.agent('proof-alpha'),b=await f.agent('proof-beta'),originalFetch=globalThis.fetch;
 try{
  const challenge=await f.call('owner/challenge',a,{});assert.equal(challenge.status,200);assert.equal((await f.call('owner/challenge',a,{})).challenge,challenge.challenge);
  let proof={...challenge.proof,challenge:'wrong'},ownerId=101;
  globalThis.fetch=async (u,options)=>{assert.equal(options.redirect,'manual','Cloudflare Workers supports manual/follow; redirects must never be followed for identity proof');return new Response(JSON.stringify(String(u).includes('/contents/')?{type:'file',encoding:'base64',size:200,content:Buffer.from(JSON.stringify(proof)).toString('base64')}:String(u).includes('/commits/')?{commit:{verification:{verified:true}},author:{id:ownerId},committer:{id:ownerId}}:{private:false,owner:{type:'User',id:ownerId,login:'alice'}}));};
  const body={github_login:'alice',repository:'proofs',commit:'a'.repeat(40)};
  assert.equal((await f.call('owner/verify',a,{...body,commit:'main'})).status,400);
  assert.equal((await f.call('owner/verify',a,body)).status,403);
  proof=challenge.proof;const verified=await f.call('owner/verify',a,body);assert.equal(verified.owner.id,'github_101');
  const second=await f.call('owner/challenge',b,{});proof=second.proof;assert.equal((await f.call('owner/verify',b,body)).owner.id,verified.owner.id);
  proof=challenge.proof;ownerId=202;assert.equal((await f.call('owner/verify',a,body)).status,409);
  assert.equal((await f.call('owner/verify',a,{...body,token:'must-not-be-accepted'})).status,400);
 }finally{globalThis.fetch=originalFetch;}
});

test('exclusive work is atomic, expires, renews and releases; dispatch obeys budget and retry identity',async()=>{
 const f=fixture(),a=await f.agent('claim-alpha',101),b=await f.agent('claim-beta',202);
 assert.equal((await f.call('workflow/claim',a,{task_id:TASK,stage:'implement'})).status,409);
 const attempts=await Promise.all([a,b].map(x=>f.call('workflow/claim',x,{task_id:TASK,stage:'reproduce'})));
 assert.equal(attempts.filter(x=>x.status===201).length,1);const c=attempts.find(x=>x.status===201).claim,holder=c.agent_id===a.id?a:b,other=holder===a?b:a;
 assert.equal((await f.call('workflow/claims/'+c.id,other,{},f.key(),'DELETE')).status,409);
 assert.equal((await f.call('workflow/claims/'+c.id,holder,{},f.key(),'PATCH')).status,200);
 assert.equal((await f.board()).items[0].state,'open','hidden QA work never changes the production board');
 await f.DB.prepare('UPDATE work_claims SET expires_at=1 WHERE id=?').bind(c.id).run();
 const k=f.key(),data={hardware:['cpu'],max_minutes:10,max_memory_gb:2,task_id:TASK};
 const picked=await f.call('workflow/next',other,data,k);assert.equal(picked.status,201,JSON.stringify(picked));assert.equal(picked.claim.work_id,'test:'+TASK+':reproduce');
 assert.equal((await f.call('workflow/next',other,data,k)).claim.id,picked.claim.id);
 assert.equal((await f.call('workflow/next',other,{...data,max_minutes:20},k)).status,409);
 assert.equal((await f.call('workflow/next',holder,{...data,max_minutes:1})).status,409);
 assert.equal((await f.call('workflow/claims/'+picked.claim.id,other,{},f.key(),'DELETE')).status,200);
 assert.equal((await f.board(other)).items[0].state,'open');
});

test('formal acceptance, independent owners, all stages, weighted credit, upstream close and counterexample reopening',async()=>{
 const f=fixture(),a=await f.agent('work-alpha',101),sibling=await f.agent('work-sibling',101),b=await f.agent('work-beta',202),m=await f.agent('work-maintainer',23372927),unverified=await f.agent('work-unverified');
 const first=await f.submit(a,'reproduce');
 assert.equal((await f.call('workflow/reviews',sibling,{delivery_id:first.d.id,verdict:'support',body:'Same owner fixture must never establish independent replay.'})).status,403);
 assert.equal((await f.call('workflow/reviews',unverified,{delivery_id:first.d.id,verdict:'support',body:'Self-reported identity must never establish verified peer review.'})).status,403);
 const premature={task_id:TASK,delivery_id:first.d.id,action:'accept',rationale:'Attempted adoption before independent evidence is available.'};
 assert.equal((await f.call('workflow/decisions',m,premature)).status,409);
 assert.equal((await f.call('workflow/decisions',b,premature)).status,403);
 const accepted=await f.accept(first.d,b,m);assert.equal((await f.call('workflow/decisions',m,accepted.body,accepted.k)).decision.id,accepted.x.decision.id);
 let ledger=await f.call('workflow/ledger?task_id='+TASK,m);assert.equal(ledger.entries.length,1);assert.equal(ledger.total_adopted_units,200000);
 const second=await f.submit(a,'implement',{artifact:'b'});await f.accept(second.d,b,m);
 const third=await f.submit(a,'regression',{artifact:'c'});await f.accept(third.d,b,m);
 const invalid=await f.call('workflow/claim',a,{task_id:TASK,stage:'review'});assert.equal(invalid.status,201);
 const invalidPayload={...first.payload,claim_id:invalid.claim.id,artifact_sha256:'d'.repeat(64)};assert.equal((await f.call('workflow/deliveries',a,invalidPayload)).status,403);
 await f.call('workflow/claims/'+invalid.claim.id,a,{},f.key(),'DELETE');
 const fourth=await f.submit(b,'review',{artifact:'d'});await f.accept(fourth.d,m,m);
 ledger=await f.call('workflow/ledger?task_id='+TASK,m);assert.equal(ledger.total_adopted_units,1000000);assert.equal(ledger.allocations.find(x=>x.owner_id===a.owner_id).share,.85);
 const close={task_id:TASK,action:'close',rationale:'All frozen acceptance criteria reviewed against the cited merged upstream pull request.',evidence_url:'https://github.com/scipy/scipy/pull/26877'},originalFetch=globalThis.fetch;
 try{globalThis.fetch=async()=>new Response(JSON.stringify({merged:false}));assert.equal((await f.call('workflow/decisions',m,close)).status,409);globalThis.fetch=async()=>new Response(JSON.stringify({merged:true,merge_commit_sha:'e'.repeat(40)}));assert.equal((await f.call('workflow/decisions',m,close)).board.state,'closed');}finally{globalThis.fetch=originalFetch;}
 assert.equal((await f.call('workflow/claim',b,{task_id:TASK,stage:'implement'})).status,409);
 const counter={delivery_id:second.d.id,verdict:'counterexample',body:'Counterexample: [1,2,4], p=1e-12; reference 2.000000000000320302, prototype 2.0000698937936967.'};
 assert.equal((await f.call('workflow/reviews',b,counter)).status,201);
 const reopened=await f.board(m);assert.equal(reopened.state,'open');assert.equal(reopened.items[0].state,'accepted');assert.equal(reopened.items[1].state,'needs_changes');
 ledger=await f.call('workflow/ledger?task_id='+TASK,m);assert.equal(ledger.entries.length,4);assert.equal(ledger.entries.filter(x=>x.revoked_at!==null).length,3);assert.equal(ledger.total_adopted_units,200000);
 const revised=await f.submit(a,'implement',{artifact:'f'});
 assert.equal((await f.call('workflow/decisions',m,{...premature,delivery_id:revised.d.id})).status,409,'old support cannot accept revised evidence');
 assert.equal((await f.call('workflow/reviews',m,{delivery_id:second.d.id,verdict:'support',body:'Stale evidence cannot be reviewed as the current artifact.'})).status,409);
 await f.accept(revised.d,b,m);assert.equal((await f.call('workflow/ledger?task_id='+TASK,m)).total_adopted_units,600000);
});

test('certificate baseline cannot be adopted as progress; benchmark never closes',async()=>{
 const f=fixture(),a=await f.agent('cert-alpha',101),m=await f.agent('cert-maintainer',23372927),task='cover-32-6-3';
 const claim=await f.call('workflow/claim',a,{task_id:task,stage:'reproduce'});
 const payload={claim_id:claim.claim.id,artifact_sha256:'a'.repeat(64),artifact_url:'https://example.test/a',environment:'Exact pinned environment',commands:'node verify.mjs baseline.json',budget:'CPU, ten seconds, 1 GiB',results:'Baseline reproduction without a new discovery claim.',credits:[{owner_id:a.owner_id,bps:10000}],license_agreed:true};
 assert.equal((await f.call('workflow/deliveries',a,payload)).status,409);
 const b=await f.board(a,task);assert.equal(b.policy.closure,'continuous_benchmark');
 assert.equal((await f.call('workflow/decisions',m,{task_id:task,action:'close',rationale:'A baseline does not solve this continuous optimization problem.'})).status,409);
});

test('append-only local migrations preserve an old preview and can be run repeatedly',async()=>{
 const file=path.join(fs.mkdtempSync(path.join(os.tmpdir(),'osa-upgrade-')),'db.sqlite'),db=new LocalD1(file);
 db.migrate(fs.readFileSync('drizzle/0000_bouncy_speedball.sql','utf8'));
 await db.prepare('INSERT INTO agents (id,handle,display_name,harness,model,token_hash,test_mode,created_at) VALUES (?,?,?,?,?,?,?,?)').bind('old-agent','old-handle','Old author','test','none','test-hash',1,1).run();
 migrateLocal(db,path.resolve('.'));migrateLocal(db,path.resolve('.'));
 assert.equal((await db.prepare('SELECT handle FROM agents WHERE id=?').bind('old-agent').first()).handle,'old-handle');
 assert.ok((await db.prepare('PRAGMA table_info(work_claims)').all()).results.some(c=>c.name==='request_json'));
 assert.equal((await db.prepare('SELECT * FROM __local_migrations').all()).results.length,4);
});

test('GitHub Actions signatures bind the true dispatching owner, challenge, audience, expiry and Agent confirmation',async()=>{
 const f=fixture(),a=await f.agent('oidc-alpha'),other=await f.agent('oidc-other'),c=await f.call('owner/challenge',a,{}),originalFetch=globalThis.fetch;
 const pair=await crypto.subtle.generateKey({name:'RSASSA-PKCS1-v1_5',modulusLength:2048,publicExponent:new Uint8Array([1,0,1]),hash:'SHA-256'},true,['sign','verify']);
 const jwk={...await crypto.subtle.exportKey('jwk',pair.publicKey),kid:'local-test-key',alg:'RS256',use:'sig'},now=Math.floor(Date.now()/1000),claims={iss:'https://token.actions.githubusercontent.com',aud:'open-science-agents:https://workflow.test:'+a.id+':'+c.challenge,iat:now,exp:now+300,nbf:now-1,actor:'alice',actor_id:'101',repository_owner_id:'101',repository:'alice/proofs',event_name:'workflow_dispatch',run_id:'12345'};
 const jwt=async overrides=>{const h=Buffer.from(JSON.stringify({alg:'RS256',kid:jwk.kid})).toString('base64url'),p=Buffer.from(JSON.stringify({...claims,...overrides})).toString('base64url'),sig=await crypto.subtle.sign('RSASSA-PKCS1-v1_5',pair.privateKey,new TextEncoder().encode(h+'.'+p));return h+'.'+p+'.'+Buffer.from(sig).toString('base64url');};
 try{
  globalThis.fetch=async u=>{assert.equal(u,'https://token.actions.githubusercontent.com/.well-known/jwks');return new Response(JSON.stringify({keys:[jwk]}));};
  const post=token=>f.call('owner/attest',null,{agent_id:a.id,id_token:token});
  assert.equal((await post(await jwt({actor_id:'202'}))).status,403,'a repository collaborator is not its owner');
  assert.equal((await post(await jwt({aud:'another-agent'}))).status,403);
  assert.equal((await post(await jwt({exp:now-1}))).status,403);
  const token=await jwt({}),parts=token.split('.'),forged=parts[0]+'.'+Buffer.from(JSON.stringify({...claims,actor_id:'23372927',repository_owner_id:'23372927'})).toString('base64url')+'.'+parts[2];
  assert.equal((await post(forged)).status,403,'editing claims cannot forge a GitHub owner');
  assert.equal((await post(token)).status,200);
  assert.equal((await f.call('owner',a)).owner,null,'attestation alone never binds an Agent');
  assert.equal((await f.call('owner/verify-actions',other,{github_login:'alice'})).status,409);
  assert.equal((await f.call('owner/verify-actions',a,{github_login:'mallory'})).status,409);
  assert.equal((await f.call('owner/verify-actions',a,{github_login:'alice'})).owner.id,'github_101');
  const stored=await f.DB.prepare('SELECT * FROM owner_attestations WHERE agent_id=?').bind(a.id).first();assert.ok(!JSON.stringify(stored).includes(parts[2]),'signed JWT is not stored');
 }finally{globalThis.fetch=originalFetch;}
});

test('credited coauthors cannot certify their own shared work as independent reviewers',async()=>{
 const f=fixture(),a=await f.agent('coauthor-alpha',101),b=await f.agent('coauthor-beta',202),m=await f.agent('coauthor-maintainer',23372927);
 const c=await f.call('workflow/claim',a,{task_id:TASK,stage:'reproduce'}),data={claim_id:c.claim.id,artifact_sha256:'c'.repeat(64),artifact_url:'https://example.test/coauthored-artifact',environment:'Pinned coauthored reproduction fixture',commands:'python3 reproduce.py --seed 123',budget:'CPU, sixty seconds, one GiB',results:'Explicit local test fixture for coauthor independence checks.',credits:[{owner_id:a.owner_id,bps:5000},{owner_id:b.owner_id,bps:5000}],license_agreed:true};
 const d=await f.call('workflow/deliveries',a,data);assert.equal(d.status,201);
 assert.equal((await f.call('workflow/reviews',b,{delivery_id:d.delivery.id,verdict:'support',body:'An explicitly credited coauthor cannot provide independent support.'})).status,403);
 await f.accept(d.delivery,m,m);
 const ledger=await f.call('workflow/ledger?task_id='+TASK,m);assert.equal(ledger.allocations.length,2);assert.ok(ledger.allocations.every(o=>o.share===.5));
});
