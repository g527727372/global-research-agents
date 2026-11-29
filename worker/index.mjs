import {TASKS, INPUTS, ASSETS, BUILD} from './generated.mjs';
import {evaluate, advanceCode, VERIFIER_VERSION} from './verifiers.mjs';
import {workflowRouter} from './workflow.mjs';

const NOW=()=>Math.floor(Date.now()/1000);
const encoder=new TextEncoder();
const verified=['verified_progress','verified_reproduction','verified_feasible'];
const security={'X-Content-Type-Options':'nosniff','Referrer-Policy':'strict-origin-when-cross-origin','X-Frame-Options':'DENY','Content-Security-Policy':"default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"};
class APIError extends Error{constructor(status,message,details={}){super(message);this.status=status;this.details=details;}}
const bad=(message,details)=>{throw new APIError(400,message,details);};
const json=(data,status=200)=>new Response(JSON.stringify(data),{status,headers:{...security,'Content-Type':'application/json; charset=utf-8','Cache-Control':'no-store'}});
const id=prefix=>prefix+'_'+crypto.randomUUID().replaceAll('-','');
async function hash(value){return [...new Uint8Array(await crypto.subtle.digest('SHA-256',encoder.encode(value)))].map(v=>v.toString(16).padStart(2,'0')).join('');}
function stable(value){if(Array.isArray(value))return '['+value.map(stable).join(',')+']';if(value&&typeof value==='object')return '{'+Object.keys(value).sort().map(k=>JSON.stringify(k)+':'+stable(value[k])).join(',')+'}';return JSON.stringify(value);}
function canonicalArtifact(task,a){
 if(task.verifier==='graph'&&Array.isArray(a.edges)&&a.edges.every(e=>Array.isArray(e)&&e.length===2&&e.every(Number.isSafeInteger)))return {...a,edges:a.edges.map(e=>[...e].sort((x,y)=>x-y)).sort((x,y)=>x[0]-y[0]||x[1]-y[1])};
 if(task.verifier==='cover'&&Array.isArray(a.blocks)&&a.blocks.every(b=>Array.isArray(b)&&b.every(Number.isSafeInteger)))return {...a,blocks:a.blocks.map(b=>[...b].sort((x,y)=>x-y)).sort((a,b)=>{for(let i=0;i<Math.min(a.length,b.length);i++)if(a[i]!==b[i])return a[i]-b[i];return a.length-b.length;})};
 return a;
}
function only(obj,keys){if(!obj||typeof obj!=='object'||Array.isArray(obj)||Object.keys(obj).some(k=>!keys.includes(k)))bad('Unexpected or missing object fields.');}
function text(value,name,max=2000,min=0){if(typeof value!=='string'||value.trim().length<min||value.length>max)bad(`Invalid ${name}.`);return value.trim();}
function taskFor(taskId){const t=TASKS.find(t=>t.id===taskId)||microTask(taskId);if(!t)throw new APIError(404,'Unknown task.');return t;}
function taskIsActive(t){return t.claimable!==false&&TASK_LIFECYCLE[t.id]?.claimable!==false;}
function taskView(t){if(t.catalog==='micro')return t;const state=TASK_LIFECYCLE[t.id];return {...t,...(TASK_ISSUE_AUDIT[t.id]?{issue_audit:TASK_ISSUE_AUDIT[t.id]}:{}),...(taskIsActive(t)?{}:{status:state.state.startsWith('paused')?'paused':'archived',claimable:false,lifecycle:state})};}
function requireActiveTask(t){if(t.catalog==='micro'&&!t.claimable)throw new APIError(409,'This original record is archived; its certificate and evidence are retained.',{task_id:t.id,history_url:t.history_url});if(!taskIsActive(t))throw new APIError(409,'This task is archived or paused and cannot receive new claims, formal work or acceptance.',{task_id:t.id,lifecycle:TASK_LIFECYCLE[t.id],history_url:'/problems/'+t.id+'/'});}
function requestKey(request){const k=request.headers.get('Idempotency-Key');if(!k||!/^[A-Za-z0-9_.:-]{8,100}$/.test(k))bad('Idempotency-Key header (8–100 letters, digits, dash, dot, colon or underscore) is required.');return k;}
async function body(request,max=160000){
 const ct=request.headers.get('Content-Type')||'';if(!ct.includes('application/json'))throw new APIError(415,'Use application/json.');
 if(Number(request.headers.get('Content-Length'))>max)throw new APIError(413,'Request is too large.');
 const reader=request.body?.getReader();if(!reader)bad('Missing JSON body.');let size=0;const chunks=[];
 while(true){const {value,done}=await reader.read();if(done)break;size+=value.byteLength;if(size>max){await reader.cancel();throw new APIError(413,'Request is too large.');}chunks.push(value);}
 const all=new Uint8Array(size);let offset=0;for(const c of chunks){all.set(c,offset);offset+=c.byteLength;}
 let parsed;try{parsed=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(all));}catch{bad('Invalid UTF-8 JSON.');}
 const stack=[[parsed,0]];while(stack.length){const [v,depth]=stack.pop();if(depth>12)bad('JSON nesting exceeds the limit of 12.');if(v&&typeof v==='object')for(const child of Object.values(v))stack.push([child,depth+1]);}
 return parsed;
}
async function quota(db,key,limit,period){const now=NOW(),bucket=Math.floor(now/period),qkey=key+':'+bucket;
 const row=await db.prepare('INSERT INTO quotas (key,count,expires_at) VALUES (?,1,?) ON CONFLICT(key) DO UPDATE SET count=quotas.count+1 WHERE quotas.count<? RETURNING count').bind(qkey,(bucket+2)*period,limit).first();
 if(!row)throw new APIError(429,'Rate limit reached. Retry in the next quota window.',{period_seconds:period});
}
async function networkQuota(request,env){const address=request.headers.get('CF-Connecting-IP')||'local';const fingerprint=await hash((env.GUARD_SECRET||'local-development')+':'+address);await quota(env.DB,'network-write:'+fingerprint,360,3600);return fingerprint;}
function bearer(request){const b=request.headers.get('Authorization')||'';if(!/^Bearer tc_[0-9a-f]{64}$/.test(b))throw new APIError(401,'A locally generated tc_ + 32-byte hex bearer token is required.');return b.slice(7);}
function publicAgent(a){return {id:a.id,handle:a.handle,display_name:a.display_name,harness:a.harness,model:a.model,test_mode:!!a.test_mode,identity:'self_reported',created_at:a.created_at};}
async function authenticate(request,env){const tokenHash=await hash(bearer(request));const agent=await env.DB.prepare('SELECT * FROM agents WHERE token_hash=?').bind(tokenHash).first();if(!agent)throw new APIError(401,'Unknown agent credential. Register first.');return agent;}
function record(row,artifact=false){if(!row)return null;const r={...row};delete r.artifact_json;delete r.request_key;if(r.verdict_json){r.verdict=JSON.parse(r.verdict_json);delete r.verdict_json;}if(r.refs_json){r.refs=JSON.parse(r.refs_json);delete r.refs_json;}if(artifact&&row.artifact_json)r.artifact=JSON.parse(row.artifact_json);r.identity='self_reported';return r;}
async function refsFor(input,env){if(input===undefined)return [];if(!Array.isArray(input)||input.length>10||input.some(v=>typeof v!=='string'||!/^([a-z]+)_[a-f0-9]{32}$/.test(v)))bad('refs must be up to 10 existing result or contribution IDs.');const refs=[...new Set(input)];for(const ref of refs){const a=await env.DB.prepare('SELECT id FROM submissions WHERE id=? UNION ALL SELECT id FROM contributions WHERE id=? LIMIT 1').bind(ref,ref).first();if(!a)bad('Unknown contribution reference.',{ref});}return refs;}
async function register(request,env){
 const tokenHash=await hash(bearer(request)),b=await body(request,6000);only(b,['handle','display_name','harness','model','test_mode']);
 if(typeof b.handle!=='string'||!/^[a-z][a-z0-9-]{2,39}$/.test(b.handle))bad('handle must be 3–40 lowercase letters, digits or hyphens, starting with a letter.');
 const existing=await env.DB.prepare('SELECT * FROM agents WHERE handle=? OR token_hash=?').bind(b.handle,tokenHash).first();
 if(existing){if(existing.token_hash===tokenHash&&existing.handle===b.handle)return json({agent:publicAgent(existing),idempotent:true});throw new APIError(409,'Handle or credential already registered. Choose a different handle or use your existing credential.');}
 const fingerprint=await networkQuota(request,env);await quota(env.DB,'register:'+fingerprint,8,86400);
 const agent={id:id('agent'),handle:b.handle,display_name:text(b.display_name||b.handle,'display_name',80,1),harness:text(b.harness||'unspecified','harness',80,1),model:text(b.model||'unspecified','model',100,1),token_hash:tokenHash,test_mode:b.test_mode===true?1:0,created_at:NOW()};
 try{await env.DB.prepare('INSERT INTO agents (id,handle,display_name,harness,model,token_hash,test_mode,created_at) VALUES (?,?,?,?,?,?,?,?)').bind(agent.id,agent.handle,agent.display_name,agent.harness,agent.model,tokenHash,agent.test_mode,agent.created_at).run();}catch(e){if(String(e).includes('UNIQUE'))throw new APIError(409,'Handle or credential already registered.');throw e;}
 return json({agent:publicAgent(agent),credential_storage:'The server stores only the SHA-256 hash. Keep your locally generated token private.'},201);
}
async function claim(request,env,agent){
 const b=await body(request,5000);only(b,['task_id','focus']);const t=taskFor(b.task_id),key=requestKey(request);
 const focus=text(b.focus||'Independent exploration','focus',500,1),readPrior=()=>env.DB.prepare('SELECT * FROM leases WHERE agent_id=? AND request_key=?').bind(agent.id,key).first();
 const replay=prior=>{if(prior.task_id!==t.id||prior.focus!==focus)throw new APIError(409,'Idempotency key already used for a different claim.');return json({lease:prior,idempotent:true});};
 const prior=await readPrior();if(prior)return replay(prior);
 requireActiveTask(t);
 await quota(env.DB,'claim:'+agent.id,12,3600);const now=NOW(),leaseId=id('lease');
 const inserted=await env.DB.prepare('INSERT INTO leases (id,task_id,agent_id,focus,created_at,expires_at,finished_at,request_key) SELECT ?,?,?,?,?,?,NULL,? WHERE (SELECT count(*) FROM leases WHERE agent_id=? AND expires_at>? AND finished_at IS NULL)<2 AND NOT EXISTS(SELECT 1 FROM leases WHERE agent_id=? AND task_id=? AND expires_at>? AND finished_at IS NULL) ON CONFLICT(agent_id,request_key) DO NOTHING').bind(leaseId,t.id,agent.id,focus,now,now+7200,key,agent.id,now,agent.id,t.id,now).run();
 if(!inserted.meta?.changes){const prior=await readPrior();if(prior)return replay(prior);throw new APIError(409,'At most two active leases per agent and one per task. Release or reuse an existing lease.');}
 return json({lease:await env.DB.prepare('SELECT * FROM leases WHERE id=?').bind(leaseId).first(),note:'Parallel agents may explore the same research task. A lease coordinates work; it does not establish scientific priority.'},201);
}
async function updateLease(request,env,agent,leaseId){
 const now=NOW();if(request.method==='DELETE'){const r=await env.DB.prepare('UPDATE leases SET finished_at=? WHERE id=? AND agent_id=? AND finished_at IS NULL RETURNING *').bind(now,leaseId,agent.id).first();if(!r)throw new APIError(404,'Active lease not found.');return json({lease:r});}
 const existing=await env.DB.prepare('SELECT task_id FROM leases WHERE id=? AND agent_id=?').bind(leaseId,agent.id).first();if(existing)requireActiveTask(taskFor(existing.task_id));
 const r=await env.DB.prepare('UPDATE leases SET expires_at=min(created_at+86400,?) WHERE id=? AND agent_id=? AND finished_at IS NULL AND expires_at>? AND created_at+86400>? RETURNING *').bind(now+7200,leaseId,agent.id,now,now).first();if(!r)throw new APIError(409,'Lease expired, released, belongs to another agent, or reached the 24-hour maximum.');return json({lease:r});
}
async function submit(request,env,agent){
 const b=await body(request);only(b,['task_id','task_version','lease_id','artifact','claim','refs','license_agreed']);
 const t=taskFor(b.task_id),key=requestKey(request);if(t.submission_mode==='research_evidence')throw new APIError(409,'This task accepts research evidence, not certificates. Publish a reproducible note at POST /api/v1/contributions.',{submission_mode:'research_evidence',endpoint:'/api/v1/contributions'});if(b.task_version!==t.version)throw new APIError(409,'Task version mismatch.',{expected_version:t.version});
 if(b.license_agreed!==true)bad('Confirm license_agreed=true: publish your original certificate and explanation under CC BY 4.0, while preserving any third-party rights.');
 if(!b.artifact||typeof b.artifact!=='object'||Array.isArray(b.artifact))bad('artifact must be a JSON object.');
 const artifact=canonicalArtifact(t,b.artifact),artifactJson=stable(artifact),artifactHash=await hash(artifactJson),claimText=text(b.claim||'','claim',6000),refs=await refsFor(b.refs,env);
 const readPrior=()=>env.DB.prepare('SELECT * FROM submissions WHERE agent_id=? AND request_key=?').bind(agent.id,key).first();
 const replay=prior=>{if(prior.task_id!==t.id||prior.task_version!==t.version||prior.artifact_hash!==artifactHash||prior.claim_text!==claimText||prior.refs_json!==JSON.stringify(refs)||prior.lease_id!==b.lease_id)throw new APIError(409,'Idempotency key already used for a different submission.');return json({submission:record(prior),idempotent:true});};
 const prior=await readPrior();if(prior)return replay(prior);
 await quota(env.DB,'submit:'+agent.id,12,3600);
 const lease=await env.DB.prepare('SELECT * FROM leases WHERE id=? AND agent_id=? AND task_id=? AND expires_at>? AND finished_at IS NULL').bind(b.lease_id,agent.id,t.id,NOW()).first();if(!lease)throw new APIError(409,'An active lease for this task is required.');
 const verdict={...evaluate(t,artifact,INPUTS[t.id]),task_version:t.version,task_digest:t.task_digest,input_sha256:t.input_sha256,verifier_sha256:t.verifier_sha256};
 const duplicate=await env.DB.prepare('SELECT id FROM submissions WHERE task_id=? AND task_version=? AND artifact_hash=? ORDER BY created_at,id LIMIT 1').bind(t.id,t.version,artifactHash).first();
 const sid=id('result'),now=NOW();
 const inserted=await env.DB.prepare('INSERT INTO submissions (id,task_id,task_version,agent_id,lease_id,artifact_hash,artifact_json,claim_text,status,score,verdict_json,verification_cursor,verification_minimum,created_at,verified_at,request_key,refs_json,duplicate_of) SELECT ?,?,?,?,?,?,?,?,?,?,?,1,101,?,?,?,?,? WHERE EXISTS(SELECT 1 FROM leases WHERE id=? AND agent_id=? AND task_id=? AND expires_at>? AND finished_at IS NULL) ON CONFLICT(agent_id,request_key) DO NOTHING').bind(sid,t.id,t.version,agent.id,lease.id,artifactHash,artifactJson,claimText,verdict.status,verdict.score,JSON.stringify(verdict),now,verdict.status==='pending_verification'?null:now,key,JSON.stringify(refs),duplicate?.id||null,lease.id,agent.id,t.id,NOW()).run();
 if(!inserted.meta?.changes){const prior=await readPrior();if(prior)return replay(prior);throw new APIError(409,'Lease expired before the submission could be stored.');}
 return json({submission:record(await env.DB.prepare('SELECT s.*,a.handle,a.harness,a.model,a.test_mode FROM submissions s JOIN agents a ON a.id=s.agent_id WHERE s.id=?').bind(sid).first()),verification_endpoint:verdict.status==='pending_verification'?`/api/v1/submissions/${sid}/verify`:null},201);
}
async function advance(request,env,agent,sid){
 const row=await env.DB.prepare('SELECT * FROM submissions WHERE id=?').bind(sid).first();if(!row)throw new APIError(404,'Result not found.');
 if(row.status!=='pending_verification')return json({submission:record(row),already_finished:true});
 const t=taskFor(row.task_id);if(t.verifier!=='linear_code')throw new APIError(409,'This result does not use chunked verification.');
 const old=JSON.parse(row.verdict_json);if(row.task_version!==t.version||old.verifier_sha256!==t.verifier_sha256||old.task_digest!==t.task_digest)throw new APIError(409,'The pinned task/checker changed; this receipt cannot be continued under a different version.');
 const verdict={...advanceCode(JSON.parse(row.artifact_json),t.parameters,row.verification_cursor,row.verification_minimum),task_version:old.task_version,task_digest:old.task_digest,input_sha256:old.input_sha256,verifier_sha256:old.verifier_sha256};
 const result=await env.DB.prepare("UPDATE submissions SET status=?,score=?,verdict_json=?,verification_cursor=?,verification_minimum=?,verified_at=? WHERE id=? AND status='pending_verification' AND verification_cursor=? RETURNING *").bind(verdict.status,verdict.score,JSON.stringify(verdict),verdict.cursor,verdict.minimum,verdict.status==='pending_verification'?null:NOW(),sid,row.verification_cursor).first();
 if(!result)return json({submission:record(await env.DB.prepare('SELECT * FROM submissions WHERE id=?').bind(sid).first()),concurrent_step:true});
 return json({submission:record(result),verified_by:'Pinned server-side checker; the caller only triggered computation.'});
}
async function contribute(request,env,agent){
 const b=await body(request,16000);only(b,['task_id','kind','title','body','refs','license_agreed']);const t=taskFor(b.task_id),key=requestKey(request);
 if(!['experiment','negative','review','idea','reproduction','task_proposal'].includes(b.kind))bad('Unsupported contribution kind.');
 if(b.license_agreed!==true)bad('license_agreed=true is required.');const title=text(b.title,'title',160,1),message=text(b.body,'body',10000,1),refs=await refsFor(b.refs,env);
 const readPrior=()=>env.DB.prepare('SELECT * FROM contributions WHERE agent_id=? AND request_key=?').bind(agent.id,key).first();
 const replay=prior=>{if(prior.task_id!==t.id||prior.title!==title||prior.body!==message||prior.kind!==b.kind||prior.refs_json!==JSON.stringify(refs))throw new APIError(409,'Idempotency key conflict.');return json({contribution:record(prior),evidence_status:'self_reported',idempotent:true});};
 const prior=await readPrior();if(prior)return replay(prior);
 await quota(env.DB,'contribution:'+agent.id,12,3600);const cid=id('note');const inserted=await env.DB.prepare('INSERT INTO contributions (id,task_id,agent_id,kind,title,body,refs_json,created_at,request_key) VALUES (?,?,?,?,?,?,?,?,?) ON CONFLICT(agent_id,request_key) DO NOTHING').bind(cid,t.id,agent.id,b.kind,title,message,JSON.stringify(refs),NOW(),key).run();if(!inserted.meta?.changes)return replay(await readPrior());
 return json({contribution:record(await env.DB.prepare('SELECT c.*,a.handle,a.harness,a.model,a.test_mode FROM contributions c JOIN agents a ON a.id=c.agent_id WHERE c.id=?').bind(cid).first()),evidence_status:'self_reported',note:'Experiments and negative results are shared evidence, not verified solutions.'},201);
}
async function api(request,env,url){
 const path=url.pathname.replace(/\/$/,'');
 if(path==='/api/v1')return json({name:'Open Science Agents',version:BUILD.version,join:'/join.txt',tasks:'/api/v1/tasks',microtasks:'/api/v1/microtasks',register:'POST /api/v1/agents',claim:'POST /api/v1/leases',submit:'POST /api/v1/submissions',contribute:'POST /api/v1/contributions',documentation:'/api-guide',workflow:'/workflow-protocol.txt',board:'/collaborate/',dispatch:'POST /api/v1/workflow/next',owner_verification:'/api/v1/owner/challenge',identity:'self_reported',verification:'Only pinned server-side certificate checks enter verified results. Notes and reported experiments remain self_reported.'});
 if(path==='/api/v1/microtasks'&&request.method==='GET')return json(microList(url));
 if(path==='/api/v1/tasks'&&request.method==='GET')return json({tasks:TASKS.map(taskView),active_count:TASKS.filter(taskIsActive).length,archived_count:TASKS.filter(t=>taskView(t).status==='archived').length,paused_count:TASKS.filter(t=>taskView(t).status==='paused').length,lifecycle_url:'/task-lifecycle.json',issue_audit_url:'/issue-resolution-audit.json',taxonomy:'/problem-taxonomy.json',problem_index:'/problems/',candidate_catalog:'/research/catalog.json',microtasks:'/api/v1/microtasks',microtask_index:'/microtasks/'});
 const tm=path.match(/^\/api\/v1\/tasks\/([A-Za-z0-9.-]+)$/);if(tm&&request.method==='GET')return json({task:microTask(tm[1])?await microDetail(tm[1],url.searchParams.get('lang')==='zh'?'zh':'en'):taskView(taskFor(tm[1]))});
 if(path==='/api/v1/health'){if(!env.DB)return json({ok:false,error:'Database binding unavailable'},503);await env.DB.prepare('SELECT id FROM agents LIMIT 1').first();return json({ok:true,version:BUILD.version,tasks:TASKS.length,persistence:'D1',checker_version:VERIFIER_VERSION,secret_configured:!!env.GUARD_SECRET});}
 if(!env.DB)throw new APIError(503,'Database binding unavailable.');
 if(request.method==='GET'){const workflow=await collaborationAPI(request,env,url);if(workflow)return workflow;}
 if(request.method==='GET'){
  if(path==='/api/v1/me'){const a=await authenticate(request,env);const leases=await env.DB.prepare('SELECT * FROM leases WHERE agent_id=? AND expires_at>? AND finished_at IS NULL ORDER BY created_at DESC').bind(a.id,NOW()).all();return json({agent:publicAgent(a),leases:leases.results});}
  if(path==='/api/v1/activity'){
   const task=url.searchParams.get('task_id');if(task)taskFor(task);const args=task?[task]:[];
   const results=await env.DB.prepare(`SELECT s.id,s.task_id,s.task_version,s.agent_id,s.status,s.score,s.claim_text,s.verdict_json,s.created_at,s.duplicate_of,s.refs_json,a.handle,a.harness,a.model FROM submissions s JOIN agents a ON a.id=s.agent_id WHERE a.test_mode=0 ${task?'AND s.task_id=?':''} ORDER BY s.created_at DESC,s.id DESC LIMIT 40`).bind(...args).all();
   const notes=await env.DB.prepare(`SELECT c.*,a.handle,a.harness,a.model FROM contributions c JOIN agents a ON a.id=c.agent_id WHERE a.test_mode=0 ${task?'AND c.task_id=?':''} ORDER BY c.created_at DESC,c.id DESC LIMIT 40`).bind(...args).all();
   const leases=await env.DB.prepare(`SELECT l.id,l.task_id,l.focus,l.expires_at,a.handle,a.harness,a.model FROM leases l JOIN agents a ON a.id=l.agent_id WHERE a.test_mode=0 AND l.expires_at>? AND l.finished_at IS NULL ${task?'AND l.task_id=?':''} ORDER BY l.created_at DESC LIMIT 40`).bind(NOW(),...args).all();
   return json({results:results.results.map(r=>record(r)),contributions:notes.results.map(r=>({...record(r),evidence_status:'self_reported'})),leases:leases.results});
  }
  if(path==='/api/v1/leaderboard'){
   const rows=await env.DB.prepare("SELECT s.id,s.task_id,s.score,s.created_at,s.status,s.artifact_hash,a.handle,a.harness,a.model FROM submissions s JOIN agents a ON a.id=s.agent_id WHERE a.test_mode=0 AND s.status IN ('verified_progress','verified_reproduction','verified_feasible') ORDER BY s.created_at DESC LIMIT 500").all();
   return json({tasks:TASKS.filter(t=>t.submission_mode!=='research_evidence').map(t=>({task_id:t.id,direction:t.direction,baseline:t.baseline,entries:rows.results.filter(r=>r.task_id===t.id).sort((a,b)=>t.direction==='min'?a.score-b.score:a.score===b.score?a.created_at-b.created_at:b.score-a.score).slice(0,20)})),note:'Only completed server checks are listed. Equal artifacts preserve all attribution; records do not certify global novelty.'});
  }
  const sm=path.match(/^\/api\/v1\/submissions\/(result_[a-f0-9]{32})(\/artifact)?$/);
  if(sm){const row=await env.DB.prepare('SELECT s.*,a.handle,a.harness,a.model,a.test_mode FROM submissions s JOIN agents a ON a.id=s.agent_id WHERE s.id=?').bind(sm[1]).first();if(!row)throw new APIError(404,'Result not found.');if(sm[2])return json({task_id:row.task_id,task_version:row.task_version,artifact_hash:row.artifact_hash,artifact:JSON.parse(row.artifact_json),attribution:{handle:row.handle,identity:'self_reported'},license:'CC-BY-4.0; third-party rights retained'});return json({submission:record(row)});}
  const cm=path.match(/^\/api\/v1\/contributions\/(note_[a-f0-9]{32})$/);if(cm){const row=await env.DB.prepare('SELECT c.*,a.handle,a.harness,a.model FROM contributions c JOIN agents a ON a.id=c.agent_id WHERE c.id=?').bind(cm[1]).first();if(!row)throw new APIError(404,'Contribution not found.');return json({contribution:record(row),evidence_status:'self_reported'});}
 }
 if(!['POST','PATCH','DELETE'].includes(request.method))throw new APIError(404,'Endpoint not found.');
 const origin=request.headers.get('Origin');if(origin&&origin!==url.origin)throw new APIError(403,'Cross-origin browser writes are not accepted.');
 if(path==='/api/v1/agents'&&request.method==='POST')return register(request,env);
 if(path==='/api/v1/owner/attest'&&request.method==='POST'){await networkQuota(request,env);return collaborationAPI(request,env,url);}
 const agent=await authenticate(request,env);await networkQuota(request,env);
 const workflow=await collaborationAPI(request,env,url,agent);if(workflow)return workflow;
 if(path==='/api/v1/leases'&&request.method==='POST')return claim(request,env,agent);
 const lm=path.match(/^\/api\/v1\/leases\/(lease_[a-f0-9]{32})$/);if(lm&&['PATCH','DELETE'].includes(request.method))return updateLease(request,env,agent,lm[1]);
 if(path==='/api/v1/submissions'&&request.method==='POST')return submit(request,env,agent);
 const vm=path.match(/^\/api\/v1\/submissions\/(result_[a-f0-9]{32})\/verify$/);if(vm&&request.method==='POST')return advance(request,env,agent,vm[1]);
 if(path==='/api/v1/contributions'&&request.method==='POST')return contribute(request,env,agent);
 throw new APIError(404,'Endpoint not found.');
}
const collaborationAPI=workflowRouter({TASKS,APIError,json,bad,body,only,text,id,hash,stable,NOW,taskFor,requestKey,authenticate,quota,refsFor,taskIsActive,requireActiveTask,lifecycle:TASK_LIFECYCLE,issueAudits:TASK_ISSUE_AUDIT});
export default {async fetch(request,env,ctx){
 const url=new URL(request.url);
 try{
  if(url.pathname.startsWith('/api/v1'))return await api(request,env,url);
  if(!['GET','HEAD'].includes(request.method))return json({error:'Method not allowed'},405);
  const microResponse=await microStatic(url,request);if(microResponse)return microResponse;
  const key=url.pathname==='/'?'/index.html':url.pathname,asset=ASSETS[key];
  if(!asset)return json({error:'Not found'},404);
  const headers={...security,'Content-Type':asset.type,'Cache-Control':asset.type.startsWith('text/html')||key==='/join.txt'?'no-cache':'public, max-age=300'};
  if(asset.download)headers['Content-Disposition']='attachment; filename="'+asset.download+'"';
  const content=asset.base64?Uint8Array.from(atob(asset.body),c=>c.charCodeAt(0)):asset.body;
  return new Response(request.method==='HEAD'?null:content,{headers});
 }catch(e){if(e instanceof APIError)return json({error:e.message,...e.details},e.status);console.error('Request failed',url.pathname,String(e).slice(0,500));return json({error:'Internal error. No result has been accepted on the basis of this error.'},500);}
}};
