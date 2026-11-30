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
 coverage_audit: ['Source & status audit', 'Audit sources, later results, subquestions and evidence gaps. Proposals require review before becoming research questions.'],
 archived: ['Archived evidence', 'Original evidence is retained. New claims are disabled.']
};
function microCatalogue(){
 if(!microIndex){const data=JSON.parse(ASSETS['/microtasks/index.json'].body);microIndex={...data,byId:new Map(data.rows.map(r=>[r[0],r])),profiles:new Map(data.application_profiles.map(p=>[p.id,p])),themeMap:new Map(data.application_taxonomy.themes.map(t=>[t.id,t])),rootMap:new Map(data.application_taxonomy.roots.map(t=>[t.id,t]))};}
 return microIndex;
}
function microApplication(row,language='en',full=false){
 const c=microCatalogue(),p=c.profiles.get(row[10]),display=language==='zh'?v=>v:microEnglish;
 const summary={profile_id:p.id,root_ids:p.root_ids,theme_ids:p.theme_ids,primary_theme:p.primary_theme,
  roots:p.root_ids.map(id=>({id,name:display(c.rootMap.get(id).name)})),
  themes:p.theme_ids.map(id=>({id,name:display(c.themeMap.get(id).name)})),
  mapping_scope:p.mapping_scope,mapping_scope_label:display(p.mapping_scope_label),work_stage:display(row[12]),
  immediate_value:display(c.immediate_values[row[11]]),potential_use:display(p.potential_use),
  missing_bridge:display(p.missing_bridge),feasibility:p.feasibility,feasibility_label:display(p.feasibility_label),
  specific_application_efficacy_verified:false};
 return full?{...summary,path_to_application:display(p.path_to_application),attribution:display(p.attribution),scientific_openness_or_novelty_established_by_tags:false}:summary;
}
function microApplicationSelector(value){
 if(!value)return null;
 const c=microCatalogue(),key=value.trim().toLowerCase();
 const matches=[...c.application_taxonomy.roots,...c.application_taxonomy.themes].filter(t=>[t.id,t.name,microEnglish(t.name),...(t.aliases||[])].some(v=>v.toLowerCase()===key));
 if(matches.length!==1)throw new APIError(400,'Unknown or ambiguous application category. Use one exact category or theme ID.');
 return matches[0];
}
function microApplicationMatches(row,selected){if(!selected)return true;const p=microCatalogue().profiles.get(row[10]);return (selected.root_id?p.theme_ids:p.root_ids).includes(selected.id);}
function microTask(taskId,language='en'){
 const c=microCatalogue(),r=c.byId.get(taskId);if(!r)return null;
 const parent=c.parents[r[2]],mode=microModes[r[4]],display=language==='zh'?v=>v:microEnglish;
 return {id:r[0],version:c.meta.version,title:display(r[3]),title_en:microEnglish(r[3]),objective:display(r[3]),objective_en:microEnglish(r[3]),
  parent_id:r[2],parent_title:display(parent?.title),domain:r[1],category_id:'science-'+String(r[1]).padStart(2,'0'),application:microApplication(r,language),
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
  application:microApplication(microCatalogue().byId.get(taskId),language,true),
  note:'Original specification and hashes retained. Online submissions are research notes, including finite-search results; no original Python checker is executed on the hosted server.'};
}
function microList(url){
 const c=microCatalogue(),q=(url.searchParams.get('q')||'').trim().toLowerCase(),domain=url.searchParams.get('domain'),mode=url.searchParams.get('mode'),state=url.searchParams.get('state');
 const application=microApplicationSelector(url.searchParams.get('application')),theme=microApplicationSelector(url.searchParams.get('theme'));
 const offset=Number(url.searchParams.get('offset')||0),limit=Number(url.searchParams.get('limit')||50);
 if(!Number.isSafeInteger(offset)||offset<0||!Number.isSafeInteger(limit)||limit<1||limit>100)throw new APIError(400,'Use non-negative offset and limit 1–100.');
 const matches=c.rows.filter(r=>{
  if((domain&&String(r[1])!==domain)||(mode&&r[4]!==mode)||(state&&(state==='claimable'?!r[5]:state==='archived'?r[5]:true))||!microApplicationMatches(r,application)||!microApplicationMatches(r,theme))return false;
  if(!q)return true;
  const p=c.profiles.get(r[10]),routes=p.theme_ids.map(id=>c.themeMap.get(id));
  return [r[0],r[3],c.parents[r[2]]?.title,microEnglish(r[3]),microEnglish(c.parents[r[2]]?.title),c.domains.find(d=>d.index===r[1])?.domain,microEnglish(c.domains.find(d=>d.index===r[1])?.domain),...routes.flatMap(t=>[t.name,microEnglish(t.name),...t.aliases]),...p.root_ids.flatMap(id=>{const t=c.rootMap.get(id);return[t.name,microEnglish(t.name)];})].join(' ').toLowerCase().includes(q);
 });
 const priority={research_investigation:0,exact_finite_search:1,bounded_constructive_search:2,input_binding:3,coverage_audit:4,candidate_refinement:5,archived:6};
 matches.sort((a,b)=>priority[a[4]]-priority[b[4]]);
 return {meta:c.meta,total:matches.length,offset,limit,next_offset:offset+limit<matches.length?offset+limit:null,tasks:matches.slice(offset,offset+limit).map(r=>microTask(r[0],url.searchParams.get('lang')==='zh'?'zh':'en'))};
}
const microInputPacks=new Map();
let microSourceIndex;
async function microSource(path){
 microSourceIndex??=JSON.parse(ASSETS['/microtasks/source-index.json'].body);
 const key=microSourceIndex[path];if(!key)return null;
 if(!microInputPacks.has(key)){
  const pending=new Response(new Blob([microBytes(ASSETS[key])]).stream().pipeThrough(new DecompressionStream('gzip'))).json();
  microInputPacks.set(key,pending);if(microInputPacks.size>2)microInputPacks.delete(microInputPacks.keys().next().value);
  pending.catch(()=>microInputPacks.delete(key));
 }
 return (await microInputPacks.get(key))[path];
}
async function microStatic(url,request){
 if(url.pathname==='/microtasks/catalog.jsonl.gz'){
  const keys=Object.keys(ASSETS).filter(k=>/^\/microtasks\/data\/\d{2}\.jsonl\.gz$/.test(k)).sort();let cursor=0;
  const stream=new ReadableStream({pull(controller){if(cursor>=keys.length){controller.close();return;}controller.enqueue(microBytes(ASSETS[keys[cursor++]]));}});
  return new Response(request.method==='HEAD'?null:stream,{headers:{...security,'Content-Type':'application/gzip','Content-Disposition':'attachment; filename="open-science-agents-22103.jsonl.gz"','Cache-Control':'public, max-age=300'}});
 }
 if(url.pathname.startsWith('/microtasks/source/')){
  const content=await microSource(url.pathname);if(content===null)return null;
  const ext=url.pathname.split('.').pop(),type={json:'application/json; charset=utf-8',py:'text/plain; charset=utf-8',txt:'text/plain; charset=utf-8'}[ext]||'application/octet-stream';
  return new Response(request.method==='HEAD'?null:content,{headers:{...security,'Content-Type':type,'Cache-Control':'public, max-age=300'}});
 }
 return null;
}
