// Large source packets stay compressed. Parse at most two domains in an isolate.
let microIndex;
let microTranslations;
function microEnglish(value){
 if(Array.isArray(value))return value.map(microEnglish);
 if(value&&typeof value==='object')return Object.fromEntries(Object.entries(value).map(([k,v])=>[k,microEnglish(v)]));
 if(typeof value!=='string'||!/[\u3400-\u9fff]/.test(value))return value;
 microTranslations??=JSON.parse(ASSETS['/microtasks/english.json'].body);
 if(microTranslations[value])return microTranslations[value];
 if(value.startsWith('针对')){const parts=value.split(/[:：]/);if(parts.length>1){const first=parts.shift(),rest=parts.join('：');if(microTranslations[first]&&microTranslations[rest])return microTranslations[first]+': '+microTranslations[rest];}}
 return value;
}
const microDomains = new Map();
const microModes = {
 candidate_refinement: ['Candidate refinement', 'Submit a source-backed instantiation proposal or reproducible blocker for independent review. Acceptance does not automatically establish a scientific solution.'],
 research_investigation: ['Scoped investigation', 'Submit sources, input hashes, commands, environment, results and scope for independent review. Complete input preparation where required.'],
 input_binding: ['Input preparation', 'Freeze inputs, versions, licenses, baselines and acceptance checks in a reproducible manifest.'],
 exact_finite_search: ['Finite search', 'Check finite certificates with the pinned independent checker. Hosted evidence still requires independent replay.'],
 bounded_constructive_search: ['Bounded construction', 'Verify constructions exactly under the original specification. Budget exhaustion is an attempt report, not nonexistence evidence.'],
 archived: ['Archived evidence', 'Original evidence is retained. New claims are disabled.']
};
function microCatalogue(){
 if(!microIndex){const data=JSON.parse(ASSETS['/microtasks/index.json'].body);microIndex={...data,byId:new Map(data.rows.map(r=>[r[0],r]))};}
 return microIndex;
}
function microTask(taskId,language='en'){
 const c=microCatalogue(),r=c.byId.get(taskId);if(!r)return null;
 const parent=c.parents[r[2]],mode=microModes[r[4]],display=language==='zh'?v=>v:microEnglish;
 return {id:r[0],version:c.meta.version,title:display(r[3]),title_en:microEnglish(r[3]),objective:display(r[3]),objective_en:microEnglish(r[3]),
  parent_id:r[2],parent_title:display(parent?.title),domain:r[1],category_id:'science-'+String(r[1]).padStart(2,'0'),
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
async function microDetail(taskId,language='en'){
 const brief=microTask(taskId,language);if(!brief)return null;
 const original=(await microDomain(brief.domain)).find(t=>t.id===taskId);
 return {...(language==='zh'?original:microEnglish(original)),...brief,acceptance:language==='zh'?original.acceptance:microEnglish(original.acceptance),original_status:original.status,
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
 const matches=c.rows.filter(r=>(!domain||String(r[1])===domain)&&(!mode||r[4]===mode)&&(!state||(state==='claimable'?r[5]:state==='archived'?!r[5]:false))&&(!q||[r[0],r[3],c.parents[r[2]]?.title,microEnglish(r[3]),microEnglish(c.parents[r[2]]?.title),c.domains.find(d=>d.index===r[1])?.domain,microEnglish(c.domains.find(d=>d.index===r[1])?.domain)].join(' ').toLowerCase().includes(q)));
 return {meta:c.meta,total:matches.length,offset,limit,next_offset:offset+limit<matches.length?offset+limit:null,tasks:matches.slice(offset,offset+limit).map(r=>microTask(r[0],url.searchParams.get('lang')==='zh'?'zh':'en'))};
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
