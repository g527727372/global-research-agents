"""Create an English display layer while keeping scientific source records fixed."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import gzip
import json
import re
import time
import urllib.parse
import urllib.request

R=Path(__file__).resolve().parents[1]
S=R/'task_sources/micro_catalog'
P=R/'locales/micro-en.json'
cjk=re.compile(r'[\u3400-\u9fff]')
strings=set()
def collect(value,question=False):
 if isinstance(value,dict):
  for k,v in value.items():collect(v,k=='question')
 elif isinstance(value,list):
  for v in value:collect(v)
 elif isinstance(value,str) and cjk.search(value):
  if question and ('：' in value or ':' in value) and value.startswith('针对'):
   prefix,suffix=re.split('[:：]',value,maxsplit=1)
   strings.add(prefix);strings.add(suffix)
  else:strings.add(value)
for p in sorted((S/'domains').glob('*.gz')):
 for line in gzip.decompress(p.read_bytes()).splitlines():collect(json.loads(line))
index=json.loads((S/'index.json').read_text());collect(index['parents']);collect(index['domains'])
ui_pattern=re.compile(r'[\u3400-\u9fff][\u3400-\u9fff，。、；：（）！？「」… /·0-9A-Za-z._%–−≥≤\-\[\],]*')
for name in ['public/zh/microtasks/index.html','public/zh/microtasks/catalog.js']:
 for s in ui_pattern.findall((R/name).read_text()):strings.add(s.rstrip())
translations=json.loads(P.read_text()) if P.exists() else {}
pending=sorted(strings-translations.keys())
batches=[];batch=[];length=0
for s in pending:
 if batch and length+len(s)>650:batches.append(batch);batch=[];length=0
 batch.append(s);length+=len(s)+16
if batch:batches.append(batch)
print(json.dumps({'unique_display_strings':len(strings),'pending_strings':len(pending),'batches':len(batches)}),flush=True)
def translate(batch):
 q='\n'.join(f'ZXQ{i} | '+s.replace('\n',' ') for i,s in enumerate(batch))
 u='https://translate.googleapis.com/translate_a/single?client=gtx&sl=zh-CN&tl=en&dt=t&q='+urllib.parse.quote(q)
 for attempt in range(4):
  try:
   req=urllib.request.Request(u,headers={'User-Agent':'OpenScienceAgents-Client/1.0'})
   with urllib.request.urlopen(req,timeout=40) as response:r=json.load(response)
   out=''.join(x[0] for x in r[0] if x[0])
   parts=re.split(r'ZXQ\s*(\d+)\s*[|｜:：]?\s*',out,flags=re.I)
   found={int(parts[i]):parts[i+1].strip() for i in range(1,len(parts),2)}
   if set(found)!=set(range(len(batch))):raise ValueError('Translation markers changed')
   if any(cjk.search(v) for v in found.values()):raise ValueError('Untranslated Chinese in response')
   return {s:found[i] for i,s in enumerate(batch)}
  except Exception:
   if attempt==3:raise
   time.sleep(1+attempt)
with ThreadPoolExecutor(max_workers=4) as pool:
 futures=[pool.submit(translate,b) for b in batches]
 for n,f in enumerate(as_completed(futures),1):
  translations.update(f.result())
  P.write_text(json.dumps(translations,ensure_ascii=False,indent=2)+'\n')
  if n%10==0 or n==len(futures):print(json.dumps({'completed_batches':n,'total_batches':len(futures),'translated_strings':len(translations)}),flush=True)
assert not strings-translations.keys()
print('English display dictionary complete',flush=True)
