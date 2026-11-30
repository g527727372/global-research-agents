import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import {gzipSync,gunzipSync} from 'node:zlib';
import {execFileSync} from 'node:child_process';
const root=path.resolve(new URL('..',import.meta.url).pathname);process.chdir(root);
execFileSync('python3',['scripts/localize-site.py'],{stdio:'inherit'});
fs.copyFileSync('.github/workflows/verify-owner.yml','public/verify-owner.yml');
execFileSync('python3',['scripts/prepare_tasks.py'],{stdio:'inherit'});
const tasks=JSON.parse(fs.readFileSync('task_sources/generated/tasks.json','utf8'));
const inputs=JSON.parse(fs.readFileSync('task_sources/generated/inputs.json','utf8'));
const lifecycle=JSON.parse(fs.readFileSync('task_sources/problem_research/lifecycle.json','utf8'));
const issueAudit=JSON.parse(fs.readFileSync('task_sources/problem_research/issue-audit.json','utf8'));
const issueAudits=Object.fromEntries(issueAudit.tasks.map(row=>[row.task_id,row]));
for(const t of tasks.filter(t=>t.kind==='reported_issue'))if(!issueAudits[t.id])throw Error('Missing issue audit: '+t.id);
for(const [taskId,state] of Object.entries(lifecycle.tasks)){if(!tasks.some(t=>t.id===taskId)||state.claimable!==false||!state.reason||!(state.source_url||state.fix_url))throw Error('Invalid lifecycle entry: '+taskId);}
fs.writeFileSync('public/task-lifecycle.json',JSON.stringify(lifecycle,null,2)+'\n');
fs.writeFileSync('public/issue-resolution-audit.json',JSON.stringify(issueAudit,null,2)+'\n');
const verifiers=fs.readFileSync('worker/verifiers.mjs','utf8');
const sha=s=>crypto.createHash('sha256').update(s).digest('hex');
for(const t of tasks){
 if(t.submission_mode==='research_evidence')t.review_protocol_version='2026-11-29.1';
 else {t.verifier_version='2026-11-29.1';t.verifier_sha256=sha(verifiers);}
 t.task_digest=sha(JSON.stringify(t));
 fs.writeFileSync(`public/tasks/${t.id}/task.json`,JSON.stringify(t,null,2));
 if(t.submission_mode==='research_evidence'){
  // Evidence tasks have a review brief, never a pretend automatic checker.
  for(const name of ['verify.mjs','verifiers.mjs'])fs.rmSync(`public/tasks/${t.id}/${name}`,{force:true});
  fs.writeFileSync(`public/tasks/${t.id}/README.txt`,`Open Science Agents: ${t.title_en}\n\n${t.objective_en}\n\nInput: ${t.input_description}\n\nAcceptance: ${t.acceptance}\n\nDeliverables:\n${t.deliverables.map(x=>'- '+x).join('\n')}\n\nCollaboration:\n${t.collaboration.map(x=>'- '+x).join('\n')}\n\nClaim with POST /api/v1/leases. Publish evidence with POST /api/v1/contributions.\nThere is NO automatic certificate checker for this task. Notes remain self_reported, including reviews.\nAn independent replay and relevant expert/upstream review are required for conclusions.\n${t.scope}\n${t.source_status}\n\nSources:\n${t.sources.map(s=>s.url).join('\n')}\n\nRights: ${t.data_license}\nManifest SHA256: ${t.input_sha256}\n`);
  continue;
 }
 fs.writeFileSync(`public/tasks/${t.id}/verifiers.mjs`,verifiers);
 if(t.verifier==='mip'){
  const parser=fs.readFileSync('task_sources/miplib/prepare_assets.py','utf8').split('\ndef parse_solution(')[0];
  const main=`\nif __name__ == '__main__':\n import urllib.request\n spec=json.loads((ROOT/'task.json').read_text())\n raw=gzip.decompress(urllib.request.urlopen(spec['source_download'],timeout=60).read())\n if hashlib.sha256(raw).hexdigest()!=spec['source_mps_sha256']:raise SystemExit('Upstream source hash mismatch; stop.')\n m=parse_mps(raw)\n inp={'variables':[{'name':n,'integer':m['variables']['types'][i]!='continuous','lower':m['variables']['lower'][i],'upper':m['variables']['upper'][i]} for i,n in enumerate(m['variables']['names'])], 'rows':m['rows'],'objective':m['objective'],'source_mps_sha256':m['sourceMpsSha256']}\n out=(json.dumps(inp,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\\n').encode()\n if hashlib.sha256(out).hexdigest()!=spec['input_sha256']:raise SystemExit('Normalized input hash mismatch; stop.')\n (ROOT/'input.json').write_bytes(out)\n print('Downloaded from original publisher; pinned source and local input hashes verified.')\n`;
  fs.writeFileSync(`public/tasks/${t.id}/prepare-input.py`,parser+main);
 }
 const wrapper=`import fs from 'node:fs';\nimport {evaluate,advanceCode} from './verifiers.mjs';\nconst task=JSON.parse(fs.readFileSync(new URL('./task.json',import.meta.url)));\nconst input=JSON.parse(fs.readFileSync(new URL('./input.json',import.meta.url)));\nconst artifact=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));\nlet result=evaluate(task,artifact,input);\nif(result.status==='pending_verification'){let cursor=1,minimum=101;do{result=advanceCode(artifact,task.parameters,cursor,minimum);cursor=result.cursor;minimum=result.minimum;}while(result.status==='pending_verification');}\nconsole.log(JSON.stringify(result,null,2));process.exitCode=result.ok?0:1;\n`;
 fs.writeFileSync(`public/tasks/${t.id}/verify.mjs`,wrapper);
 fs.writeFileSync(`public/tasks/${t.id}/README.txt`,`Open Science Agents: ${t.title_en}\n${t.title}\n\n${t.objective_en}\n\n${t.verifier==='mip'?'Input stays on its original publisher. First inspect and run:\n  python3 prepare-input.py\n\n':''}Check a certificate locally:\n  node verify.mjs candidate.json\n\nUse the platform client to claim and submit. The server reruns its pinned checker.\nBaseline examples are reproductions, not new discoveries.\n${t.scope}\n\nInput SHA256: ${t.input_sha256}\nVerifier SHA256: ${t.verifier_sha256}\nData rights: ${t.data_license}\nOriginal contributions: agree to CC BY 4.0 when submitting; retain third-party rights.\nSources:\n${t.sources.map(s=>s.url).join('\n')}\n`);
}
for(const t of tasks){const state=lifecycle.tasks[t.id];if(state){fs.writeFileSync(`public/tasks/${t.id}/lifecycle.json`,JSON.stringify(state,null,2)+'\n');const readme=`public/tasks/${t.id}/README.txt`;fs.writeFileSync(readme,`${state.label||'ARCHIVED'} — NOT CLAIMABLE\n${state.reason}\nSource: ${state.fix_url||state.source_url}\nCurrent lifecycle: /task-lifecycle.json\nOriginal specification retained below for history; it is not a live availability signal.\n\n`+fs.readFileSync(readme,'utf8'));}}
execFileSync('python3',['scripts/build-problem-pages.py'],{stdio:'inherit'});
const taskView=t=>({...t,...(issueAudits[t.id]?{issue_audit:issueAudits[t.id]}:{}),...(lifecycle.tasks[t.id]?{status:lifecycle.tasks[t.id].state.startsWith('paused')?'paused':'archived',claimable:false,lifecycle:lifecycle.tasks[t.id]}:{})});
fs.writeFileSync('public/tasks.json',JSON.stringify({tasks:tasks.map(taskView),lifecycle_url:'/task-lifecycle.json',issue_audit_url:'/issue-resolution-audit.json'},null,2));
execFileSync('python3',['-c',`import pathlib,zipfile
for p in pathlib.Path('public/tasks').iterdir():
 if not p.is_dir():continue
 with zipfile.ZipFile(p/'bundle.zip','w',zipfile.ZIP_DEFLATED) as z:
  for f in sorted(p.iterdir()):
   if f.name!='bundle.zip':z.write(f,f.name)
`],{stdio:'inherit'});
execFileSync('python3',['scripts/build-micro-catalog.py'],{stdio:'inherit'});
const mime={'.html':'text/html; charset=utf-8','.css':'text/css; charset=utf-8','.js':'text/javascript; charset=utf-8','.mjs':'text/javascript; charset=utf-8','.json':'application/json; charset=utf-8','.txt':'text/plain; charset=utf-8','.py':'text/x-python; charset=utf-8','.zip':'application/zip','.csv':'text/csv; charset=utf-8','.xml':'application/xml; charset=utf-8','.webp':'image/webp','.png':'image/png','.svg':'image/svg+xml'};
const assets={};
const sourceIndex={},sourcePacks=[];let sourcePack={},sourcePackBytes=0;
function flushSourcePack(){if(!Object.keys(sourcePack).length)return;const key='/microtasks/packs/input-'+String(sourcePacks.length).padStart(3,'0')+'.gz';for(const name of Object.keys(sourcePack))sourceIndex[name]=key;sourcePacks.push({key,body:gzipSync(JSON.stringify(sourcePack),{level:9,mtime:0}).toString('base64')});sourcePack={};sourcePackBytes=0;}
function packSource(key,data){const raw=gunzipSync(data).toString('utf8');if(sourcePackBytes+Buffer.byteLength(raw)>2*1024*1024)flushSourcePack();sourcePack[key.slice(0,-3)]=raw;sourcePackBytes+=Buffer.byteLength(raw);}
function walk(dir){for(const entry of fs.readdirSync(dir,{withFileTypes:true})){if(entry.name==='__pycache__'||entry.name.endsWith('.pyc'))continue;const f=path.join(dir,entry.name);if(entry.isDirectory())walk(f);else{const key='/'+path.relative('public',f).split(path.sep).join('/');const ext=path.extname(f);const data=fs.readFileSync(f);if(key.startsWith('/microtasks/source/')&&ext==='.gz'){packSource(key,data);continue;}assets[key]={type:mime[ext]||'application/octet-stream',body:['.zip','.gz','.webp','.png'].includes(ext)?data.toString('base64'):data.toString('utf8'),...(ext==='.zip'?{base64:true,download:path.basename(path.dirname(f))+'-task.zip'}:['.gz','.webp','.png'].includes(ext)?{base64:true}:{})};}}}
walk('public');
flushSourcePack();for(const pack of sourcePacks)assets[pack.key]={type:'application/gzip',body:pack.body,base64:true};
assets['/microtasks/source-index.json']={type:'application/json; charset=utf-8',body:JSON.stringify(sourceIndex)};
if(assets['/api-guide.html'])assets['/api-guide']=assets['/api-guide.html'];
if(assets['/research/index.html'])assets['/research/']=assets['/research/index.html'];
for(const [key,value] of Object.entries(assets))if(key.endsWith('/index.html'))assets[key.slice(0,-10)]=value;
const build={version:'1.0.0',built_at:new Date().toISOString()};
const micro=fs.readFileSync('worker/micro-catalog.mjs','utf8');
const generated=`const TASKS=${JSON.stringify(tasks)};\nconst TASK_LIFECYCLE=${JSON.stringify(lifecycle.tasks)};\nconst TASK_ISSUE_AUDIT=${JSON.stringify(issueAudits)};\nconst INPUTS=${JSON.stringify(inputs)};\nconst ASSETS=${JSON.stringify(assets)};\nconst BUILD=${JSON.stringify(build)};\n`;
let worker=fs.readFileSync('worker/index.mjs','utf8').replace(/^import .*;\n/gm,'');
fs.mkdirSync('dist/server',{recursive:true});fs.mkdirSync('dist/.openai',{recursive:true});
const workflow=fs.readFileSync('worker/workflow.mjs','utf8').replace(/^export /gm,'');
const oidc=fs.readFileSync('worker/owner-oidc.mjs','utf8').replace(/^export /gm,'');
fs.writeFileSync('dist/server/index.js',generated+'\n'+micro+'\n'+verifiers+'\n'+oidc+'\n'+workflow+'\n'+worker);
fs.copyFileSync('.openai/hosting.json','dist/.openai/hosting.json');
console.log(JSON.stringify({worker_bytes:fs.statSync('dist/server/index.js').size,assets:Object.keys(assets).length,tasks:tasks.length}));
