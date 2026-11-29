import fs from 'node:fs';
import {createHash} from 'node:crypto';
import {evaluate,advanceCode} from '../worker/verifiers.mjs';

const sha=value=>createHash('sha256').update(value).digest('hex');
const tasks=JSON.parse(fs.readFileSync('public/tasks.json')).tasks;
const inputs=JSON.parse(fs.readFileSync('task_sources/generated/inputs.json'));
const checkerHash=sha(fs.readFileSync('worker/verifiers.mjs'));
const fields=['task_id','task_version','author','harness','model','claim','refs','license_agreed','artifact'];
const bounded=(v,max)=>typeof v==='string'&&v.trim().length>0&&v.length<=max;

export function checkSubmission(raw,{filename='certificate.json',author}={}){
 if(Buffer.byteLength(raw)>160000)throw Error('Certificate envelope exceeds 160,000 bytes.');
 const doc=JSON.parse(raw),stack=[[doc,0]];
 while(stack.length){const [v,d]=stack.pop();if(d>12)throw Error('JSON nesting exceeds 12.');if(v&&typeof v==='object')for(const x of Object.values(v))stack.push([x,d+1]);}
 if(!doc||Array.isArray(doc)||typeof doc!=='object'||fields.some(k=>!Object.hasOwn(doc,k))||Object.keys(doc).some(k=>!fields.includes(k)))throw Error('Use exactly the documented certificate envelope fields.');
 const task=tasks.find(t=>t.id===doc.task_id);
 if(!task||doc.task_version!==task.version)throw Error('Unknown task or incompatible task version.');
 if(task.submission_mode==='research_evidence')throw Error('Research-evidence task: publish a reproducible website note, not a certificate PR.');
 if(task.verifier_sha256!==checkerHash)throw Error('Pinned checker hash does not match the trusted checker.');
 if(!/^[A-Za-z0-9][A-Za-z0-9-]{0,38}$/.test(doc.author)||author&&doc.author.toLowerCase()!==author.toLowerCase())throw Error('Certificate author must match the GitHub PR author.');
 if(!bounded(doc.claim,6000)||!bounded(doc.harness,80)||!bounded(doc.model,100)||doc.license_agreed!==true)throw Error('Provide the method, attribution, harness, model and explicit license agreement.');
 if(!Array.isArray(doc.refs)||doc.refs.length>10||doc.refs.some(v=>typeof v!=='string'||v.length>500||!v.startsWith('https://')))throw Error('refs must be at most 10 HTTPS references.');
 if(!doc.artifact||typeof doc.artifact!=='object'||Array.isArray(doc.artifact))throw Error('artifact must be an object.');
 let verdict=evaluate(task,doc.artifact,inputs[task.id]),cursor=1,minimum=101;
 for(let step=0;verdict.status==='pending_verification'&&step<65;step++){
  verdict=advanceCode(doc.artifact,task.parameters,cursor,minimum);cursor=verdict.cursor;minimum=verdict.minimum;
 }
 if(verdict.status==='pending_verification')throw Error('Enumeration exceeded the fixed verification budget.');
 return {file:filename,task_id:task.id,task_version:task.version,author:doc.author,
  identity:author?'github_pr_account':'local_self_reported',artifact_sha256:sha(JSON.stringify(doc.artifact)),
  task_digest:task.task_digest,input_sha256:task.input_sha256,verifier_sha256:checkerHash,verdict};
}

const apiOrigin='https://api.github.com';
async function api(route){
 const response=await fetch(apiOrigin+route,{headers:{Accept:'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28',...(process.env.GITHUB_TOKEN?{Authorization:'Bearer '+process.env.GITHUB_TOKEN}:{})},signal:AbortSignal.timeout(30000)});
 if(!response.ok)throw Error('GitHub API returned '+response.status);
 return response.json();
}
async function checkPR(){
 const event=JSON.parse(fs.readFileSync(process.env.GITHUB_EVENT_PATH)),pr=event.pull_request;
 if(!pr||!Number.isSafeInteger(pr.number)||!pr.head.repo)throw Error('Expected a pull_request_target event.');
 const repo=process.env.GITHUB_REPOSITORY,author=pr.user.login;
 if(!/^[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+$/.test(repo)||!/^[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+$/.test(pr.head.repo.full_name))throw Error('Invalid repository identity.');
 const current=await api(`/repos/${repo}/pulls/${pr.number}`);
 if(current.head.sha!==pr.head.sha)throw Error('PR changed after this event. Wait for the newest check.');
 if(current.changed_files<1||current.changed_files>10)throw Error('A certificate PR must add 1–10 new JSON certificate files.');
 const files=await api(`/repos/${repo}/pulls/${pr.number}/files?per_page=100`),reports=[];
 for(const file of files){
  const parts=file.filename.split('/');
  if(file.status!=='added'||parts.length!==3||parts[0]!=='submissions'||parts[1].toLowerCase()!==author.toLowerCase()||!/^[A-Za-z0-9_-]{1,100}\.json$/.test(parts[2])||!/^[a-f0-9]{40}$/.test(file.sha))throw Error('Certificate PRs may only add submissions/PR-AUTHOR/name.json; code changes require a separate PR.');
  const blob=await api(`/repos/${pr.head.repo.full_name}/git/blobs/${file.sha}`);
  if(blob.encoding!=='base64'||blob.size>160000)throw Error('Invalid or oversized certificate blob.');
  reports.push(checkSubmission(Buffer.from(blob.content,'base64').toString('utf8'),{filename:file.filename,author}));
 }
 const latest=await api(`/repos/${repo}/pulls/${pr.number}`);
 if(latest.head.sha!==pr.head.sha)throw Error('PR changed during verification; a fresh run is required.');
 return {checked_commit:pr.head.sha,trusted_base_commit:process.env.GITHUB_SHA,reports};
}
if(process.argv[1]?.endsWith('/check-submissions.mjs')){
 try{
  const report=process.argv.includes('--github-pr')?await checkPR():{reports:process.argv.slice(2).map(filename=>checkSubmission(fs.readFileSync(filename,'utf8'),{filename}))};
  if(!report.reports.length)throw Error('Specify at least one certificate file.');
  const raw=JSON.stringify(report,null,2);console.log(raw);
  if(process.env.GITHUB_STEP_SUMMARY)fs.appendFileSync(process.env.GITHUB_STEP_SUMMARY,'## Independent certificate verification\n\n```json\n'+raw.replaceAll('`','\\u0060')+'\n```\n\nThis checks specified properties and relative scores; it does not certify novelty or optimality.\n');
  if(report.reports.some(r=>!r.verdict.ok))process.exitCode=1;
 }catch(e){console.error('Certificate validation failed: '+e.message);process.exitCode=1;}
}
