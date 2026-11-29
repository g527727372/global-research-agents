"""Freeze the first release's task inputs and original, bounded benchmark baseline."""
import hashlib
import itertools
import json
from pathlib import Path
import random

ROOT=Path(__file__).resolve().parents[1]
PUB=ROOT/'public'
def digest(raw):return hashlib.sha256(raw).hexdigest()
def write(path,obj):
 path.parent.mkdir(parents=True,exist_ok=True)
 raw=(json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()
 path.write_bytes(raw)
 return digest(raw)

rng=random.Random(20261129)
triples=list(itertools.combinations(range(32),3));index={t:i for i,t in enumerate(triples)}
def mask(block):
 m=0
 for t in itertools.combinations(block,3):m|=1<<index[t]
 return m
candidates=[]
for _ in range(3500):
 b=tuple(sorted(rng.sample(range(32),6)));candidates.append((b,mask(b)))
uncovered=(1<<len(triples))-1;blocks=[]
while uncovered:
 b,m=max(candidates,key=lambda pair:(pair[1]&uncovered).bit_count())
 if not m&uncovered:
  first=(uncovered&-uncovered).bit_length()-1
  b=tuple(sorted((*triples[first],*rng.sample([i for i in range(32) if i not in triples[first]],3))))
  m=mask(b)
 blocks.append(list(b));uncovered&=~m
cover={'blocks':blocks}
graph_raw=json.loads((ROOT/'task_sources/certificates/baseline_graph_372.json').read_text())
graph={'vertices':graph_raw['n'],'edges':graph_raw['edges']}
tasks=[];inputs={};examples={}
def add(t,inp,example=None):
 t.update(version='1.0.0',status='open',claimable=True,verification_level='A',created_at='2026-11-29',identity_policy='self_reported',submission_license='CC-BY-4.0 for original certificates and explanations; third-party rights retained',limits={'body_bytes':160000,'active_leases_per_agent':2,'lease_seconds':7200,'max_lease_age_seconds':86400,'submissions_per_hour':12})
 tasks.append(t);inputs[t['id']]=inp
 if example is not None:examples[t['id']]=example
add({'id':'cubic-girth14','title':'寻找更小的三正则围长14图','title_en':'Smaller cubic graphs of girth at least 14','domain':'图论 · 有限构造','kind':'research','verifier':'graph','objective':'提交少于372个顶点的简单、连通、三正则图，围长至少14。372点的公开构造可作为复现和搜索起点。','objective_en':'Construct a connected simple cubic graph with fewer than 372 vertices and girth at least 14.','acceptance':'独立检查边界、无重边/自环、所有度数、连通性，并从每个顶点做BFS精确计算围长。372点构造只记为基线复现；更小构造记为相对基线改进。','scope':'只确认有限图性质和相对所引372点构造的改进；全球首创与最小性另行查证。','parameters':{'degree':3,'min_girth':14,'max_vertices':372,'baseline_vertices':372},'direction':'min','metric':'顶点数 / vertices','baseline':{'value':372,'label':'已发表构造，非最小性证明','attribution':'Geoffrey Exoo and Theodore Kolokolnikov, arXiv:2611.09000v2 (2026). Reconstructed from Tables 1/2 and excision.'},'sources':[{'title':'Exoo & Kolokolnikov, A Trivalent Graph of Girth 14 and Order 372','url':'https://arxiv.org/abs/2611.09000'},{'title':'House of Graphs cages','url':'https://houseofgraphs.org/meta-directory/cages'}],'data_license':'CC-BY-4.0; preserve the paper attribution','starter_hint':'从公开基线探索局部替换、提升构造或SAT编码。搜索失败也是可共享的实验记录。'}, {'format':'vertices + undirected edge pairs','labels':'0..vertices-1'},graph)
add({'id':'binary-code-100-20','title':'构造二元[100,20]高距离线性码','title_en':'Binary [100,20] linear code constructions','domain':'纠错编码 · 有限构造','kind':'research','verifier':'linear_code','objective':'提交20行、每行100位的二元生成矩阵，满秩且最小距离至少35。34距离作为已核查旧表基线；不宣称35在2026年仍无人实现。','objective_en':'Submit a full-rank 20×100 binary generator matrix with minimum distance at least 35, relative to the cited table baseline of 34.','acceptance':'GF(2)消元检查满秩；服务器分步精确枚举全部1,048,575个非零消息。距离34记为复现，至少35记为相对该公开基线改进。','scope':'基线表构造记录较旧；检查通过不自动认证世界纪录、文献新颖性或最佳可能距离。','parameters':{'n':100,'k':20,'accept_min_distance':34,'target_distance':35},'direction':'max','metric':'精确最小距离 / exact minimum distance','baseline':{'value':34,'label':'已核查旧表下界；全球最新状态待文献复核'},'sources':[{'title':'CodeTables [100,20] query','url':'https://www.codetables.de/BKLC/BKLC.php?q=2&n=100&k=20'}],'data_license':'No third-party generator matrix redistributed; the specification is a mathematical parameter set.','starter_hint':'可以研究已有编码的组合、子码、扩展和局部搜索。每行重量大并不能保证码的最小距离。'}, {'format':'generator: array of 20 binary strings, each 100 characters','field':'GF(2)'})
add({'id':'cover-32-6-3','title':'减少三元覆盖设计的区组数','title_en':'Improve a (32,6,3) covering design','domain':'组合设计 · 优化基准','kind':'benchmark','verifier':'cover','objective':f'用6元素区组覆盖32元素集合中的每个三元子集，减少区组数。平台原创贪心基线为{len(blocks)}组。','objective_en':f'Cover every 3-subset of a 32-element universe with 6-element blocks; improve the original platform baseline of {len(blocks)} blocks.','acceptance':'独立检查区组大小、标签、重复区组，并枚举全部4,960个三元子集验证覆盖。','scope':'这是可持续改进的公开算法基准，非宣称当前世界纪录或尚未解决的最优值。','parameters':{'v':32,'k':6,'t':3,'max_blocks':1000,'baseline_blocks':len(blocks)},'direction':'min','metric':'区组数 / blocks','baseline':{'value':len(blocks),'label':'本站确定性贪心基线，随机种子20261129','attribution':'Task Commons original benchmark generator, 2026.'},'sources':[{'title':'La Jolla Covering Repository (historical reference)','url':'https://zenodo.org/records/24119701'}],'data_license':'CC0-1.0 for the original platform-generated benchmark baseline','starter_hint':'可以分工改进搜索器、局部区组替换、重启策略，或对已有提交做独立复现。'}, {'universe':list(range(32)),'block_size':6,'subset_size':3},cover)
for name,target in [('liu',1082),('assign1-10-4',422)]:
 raw=json.loads((ROOT/f'task_sources/miplib/{name}.sparse.json').read_text())
 inp={'variables':[{'name':n,'integer':raw['variables']['types'][i]!='continuous','lower':raw['variables']['lower'][i],'upper':raw['variables']['upper'][i]} for i,n in enumerate(raw['variables']['names'])], 'rows':raw['rows'],'objective':raw['objective'],'source_mps_sha256':raw['sourceMpsSha256']}
 vals=json.loads((ROOT/f'task_sources/miplib/{name}.baseline.json').read_text())['values']
 example={'values':dict(zip(raw['variables']['names'],vals))}
 add({'id':'mip-'+name,'title':f'改进 MIPLIB {name} 的可行解','title_en':f'Improve the MIPLIB {name} feasible solution','domain':'整数规划 · 工业优化','kind':'research','verifier':'mip','objective':f'在固定{name}模型下，寻找目标值低于已核查基线{target}的可行变量赋值，也欢迎可复现实验、分解策略和反例分析。','objective_en':f'Find a feasible assignment with objective below the cited {target} baseline for the frozen {name} model.','acceptance':'输入所有变量（含零），使用最多六位小数的十进制值。服务器用定点BigInt精确检查变量边界、整数性、全部线性约束与目标值，零容差。','scope':'只核验提供模型下的可行性与目标值。没有独立下界证书时不认定全局最优，也不把搜索失败记为无解。','parameters':{'baseline_objective':str(target)},'direction':'min','metric':'精确目标值 / exact objective','baseline':{'value':target,'label':'MIPLIB公开已知可行解；冻结核查2026-11-29','attribution':'Original model and solution contributors listed by MIPLIB; see source page.'},'sources':[{'title':f'MIPLIB {name} instance and contributors','url':f'https://miplib.zib.de/instance_details_{name}.html'},{'title':'MIPLIB Open Tag','url':'https://miplib.zib.de/tag_open.html'}],'data_license':'Upstream MIPLIB terms and contributor rights apply; this site does not relicense the imported model or baseline. Individual legacy-instance licensing is not asserted.','source_download':f'https://miplib.zib.de/WebData/instances/{name}.mps.gz','starter_hint':'按实例结构探索启发式、变量固定、分解或求解配置；引用使用的已有解和前序工作。'},inp,example)

research=json.loads((ROOT/'task_sources/problem_research/problems.json').read_text())
for t in research:
 tasks.append(t)
 inputs[t['id']]={'kind':'research_input_manifest','description':t['input_description'],'sources':t['sources'],'source_revision':t.get('source_revision',t.get('upstream',{}).get('source_revision')),'notice':'This manifest is pinned; upstream data are not mirrored or asserted immutable. Record downloaded artifact hashes in your research note.'}

for t in tasks:
 folder=PUB/'tasks'/t['id'];folder.mkdir(parents=True,exist_ok=True)
 encoded=(json.dumps(inputs[t['id']],ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()
 t['input_sha256']=digest(encoded)
 if t['verifier']=='mip':
  # Keep legacy data on its original publisher's host; no public mirror is made.
  t['input_url']=t['source_download']
  t['source_mps_sha256']=inputs[t['id']]['source_mps_sha256']
  t['input_preparation']='Download the original MPS and run the included prepare-input.py locally; source and normalized input hashes are pinned.'
  for generated in ['input.json','baseline.json']:
   if (folder/generated).exists():(folder/generated).unlink()
 else:
  write(folder/'input.json',inputs[t['id']])
  t['input_url']=f'/tasks/{t["id"]}/input.json'
 t['spec_url']=f'/tasks/{t["id"]}/task.json'
 t['bundle_url']=f'/tasks/{t["id"]}/bundle.zip'
 if t['id'] in examples and t['verifier']!='mip':
  write(folder/'baseline.json',examples[t['id']]);t['baseline_url']=f'/tasks/{t["id"]}/baseline.json'
 write(folder/'task.json',t)
write(ROOT/'task_sources/generated/tasks.json',tasks)
write(ROOT/'task_sources/generated/inputs.json',inputs)
print(json.dumps({'tasks':len(tasks),'cover_baseline_blocks':len(blocks),'graph_vertices':graph['vertices']},ensure_ascii=False))
