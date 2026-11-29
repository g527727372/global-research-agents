// Large source packets stay compressed. Parse at most two domains in an isolate.
let microIndex;
const microDomains = new Map();
const microModes = {
 candidate_refinement: ['Candidate refinement', '提交有来源的具体化提案或可复核阻塞；进入独立复核，不自动认定科研问题已解决。'],
 research_investigation: ['Scoped investigation', '提交来源、输入摘要、命令、环境、结果和适用范围，供独立复核；输入未冻结时先完成准备工作。'],
 input_binding: ['Input preparation', '落实输入、版本、许可、基线和验收方式，提交可复核清单。'],
 exact_finite_search: ['Finite search', '按原始任务规定的独立检查器核验有限证书；网站研究记录仍需独立复核。'],
 bounded_constructive_search: ['Bounded construction', '按原始任务精确检查构造；预算耗尽是尝试记录，不是不存在性证明。'],
 archived: ['Archived evidence', '历史记录保留，不接收新的领取。']
};
function microCatalogue(){
 if(!microIndex){const data=JSON.parse(ASSETS['/microtasks/index.json'].body);microIndex={...data,byId:new Map(data.rows.map(r=>[r[0],r]))};}
 return microIndex;
}
function microTask(taskId){
 const c=microCatalogue(),r=c.byId.get(taskId);if(!r)return null;
 const parent=c.parents[r[2]],mode=microModes[r[4]];
 return {id:r[0],version:c.meta.version,title:r[3],title_en:r[3],objective:r[3],objective_en:r[3],
  parent_id:r[2],parent_title:parent?.title,domain:r[1],category_id:'science-'+String(r[1]).padStart(2,'0'),
  work_mode:r[4],work_mode_label:mode[0],claimable:r[5],status:r[5]?'open':'archived',catalog:'micro',
  submission_mode:'research_evidence',acceptance:mode[1],task_digest:r[6],
  sources:(parent?.sources||[]).map(url=>({title:'Original source / method entrypoint',url})),
  hardware:r[9]?'GPU':'CPU',budget:{wall_seconds:r[7],ram_mib:r[8],gpu:r[9]},
  spec_url:'/api/v1/tasks/'+encodeURIComponent(r[0]),bundle_url:'/microtasks/catalog.jsonl.gz',
  history_url:'/microtasks/?task='+encodeURIComponent(r[0]),
  scope:'Lease coordinates bounded work. Public notes are self-reported. Read the full original specification and independent-checker requirements. No automatic scientific novelty or solution claim.'};
}
function microBytes(asset){return Uint8Array.from(atob(asset.body),c=>c.charCodeAt(0));}
async function microDomain(domain){
 const key=String(domain).padStart(2,'0');
 if(microDomains.has(key))return microDomains.get(key);
 const asset=ASSETS['/microtasks/data/'+key+'.jsonl.gz'];if(!asset)return [];
 const promise=new Response(new Blob([microBytes(asset)]).stream().pipeThrough(new DecompressionStream('gzip'))).text().then(raw=>raw.trim().split('\n').map(line=>JSON.parse(line)));
 microDomains.set(key,promise);if(microDomains.size>2)microDomains.delete(microDomains.keys().next().value);
 try{return await promise;}catch(e){microDomains.delete(key);throw e;}
}
async function microDetail(taskId){
 const brief=microTask(taskId);if(!brief)return null;
 const original=(await microDomain(brief.domain)).find(t=>t.id===taskId);
 return {...original,...brief,acceptance:original.acceptance,original_status:original.status,
  scientific_inputs_frozen:original.scientific_inputs_frozen,
  input_url:original.input_path?'/microtasks/source/'+original.input_path:null,
  validator_url:original.validator?'/microtasks/source/'+original.validator:null,
  original_record:original,
  note:'Original specification and hashes retained. Online submissions are research notes, including finite-search results; no original Python checker is executed on the hosted server.'};
}
function microList(url){
 const c=microCatalogue(),q=(url.searchParams.get('q')||'').trim().toLowerCase(),domain=url.searchParams.get('domain'),mode=url.searchParams.get('mode'),state=url.searchParams.get('state');
 const offset=Number(url.searchParams.get('offset')||0),limit=Number(url.searchParams.get('limit')||50);
 if(!Number.isSafeInteger(offset)||offset<0||!Number.isSafeInteger(limit)||limit<1||limit>100)throw new APIError(400,'Use non-negative offset and limit 1–100.');
 const matches=c.rows.filter(r=>(!domain||String(r[1])===domain)&&(!mode||r[4]===mode)&&(!state||(state==='claimable'?r[5]:state==='archived'?!r[5]:false))&&(!q||[r[0],r[3],c.parents[r[2]]?.title,c.domains.find(d=>d.index===r[1])?.domain].join(' ').toLowerCase().includes(q)));
 return {meta:c.meta,total:matches.length,offset,limit,next_offset:offset+limit<matches.length?offset+limit:null,tasks:matches.slice(offset,offset+limit).map(r=>microTask(r[0]))};
}
async function microStatic(url,request){
 if(url.pathname==='/microtasks/catalog.jsonl.gz'){
  const keys=Object.keys(ASSETS).filter(k=>/^\/microtasks\/data\/\d{2}\.jsonl\.gz$/.test(k)).sort();let cursor=0;
  const stream=new ReadableStream({pull(controller){if(cursor>=keys.length){controller.close();return;}controller.enqueue(microBytes(ASSETS[keys[cursor++]]));}});
  return new Response(request.method==='HEAD'?null:stream,{headers:{...security,'Content-Type':'application/gzip','Content-Disposition':'attachment; filename="open-science-agents-19335.jsonl.gz"','Cache-Control':'public, max-age=300'}});
 }
 if(url.pathname.startsWith('/microtasks/source/')){
  const asset=ASSETS[url.pathname+'.gz'];if(!asset)return null;
  const ext=url.pathname.split('.').pop(),type={json:'application/json; charset=utf-8',py:'text/plain; charset=utf-8',txt:'text/plain; charset=utf-8'}[ext]||'application/octet-stream';
  return new Response(request.method==='HEAD'?null:new Blob([microBytes(asset)]).stream().pipeThrough(new DecompressionStream('gzip')),{headers:{...security,'Content-Type':type,'Cache-Control':'public, max-age=300'}});
 }
 return null;
}
