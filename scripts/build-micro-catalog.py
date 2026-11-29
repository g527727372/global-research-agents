"""Publish the pinned catalogue files and cross-links during every website build."""
from pathlib import Path
import json
import re
import shutil
R=Path(__file__).resolve().parents[1]
S=R/'task_sources/micro_catalog';P=R/'public/microtasks'
P.mkdir(exist_ok=True)
shutil.copy2(S/'index.json',P/'index.json')
shutil.copytree(S/'domains',P/'data',dirs_exist_ok=True)
shutil.copytree(S/'source',P/'source',dirs_exist_ok=True)
data=json.loads((S/'index.json').read_text());meta=data['meta']
(P/'domains.json').write_text(json.dumps(data['domains'],ensure_ascii=False)+'\n')
(P/'manifest.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n')
for name in ['public/index.html','public/zh/index.html','public/problems/index.html']:
 p=R/name
 text=p.read_text()
 if name=='public/index.html':text=text.replace(' research problems.<br>',' curated research tasks.<br>')
 if name in ['public/index.html','public/zh/index.html'] and 'data-micro-entry' not in text:
  message=('微问题全集：19,335 条记录，19,180 条可领取工作，覆盖 64 个方向。查看全集并参与协作。' if name=='public/zh/index.html' else 'Complete catalogue: 19,335 records, 19,180 claimable work items, 64 domains. Browse the full microquestion library and join.')
  text=text.replace('<section class="status-strip">','<section class="section" data-micro-entry><p><a href="/microtasks/">'+message+'</a></p></section><section class="status-strip">',1)
 if 'data-micro-catalog' in text:
  if name!='public/zh/index.html':text=re.sub(r'(<a data-micro-catalog[^>]*>).*?(</a>)',r'\g<1>19,335 microtasks\g<2>',text);p.write_text(text)
  continue
 label='微问题全集 · 19,335' if name=='public/zh/index.html' else '19,335 microtasks'
 text=text.replace('</nav>','<a data-micro-catalog href="/microtasks/">'+label+'</a></nav>',1)
 p.write_text(text)
p=R/'public/sitemap.xml';text=p.read_text()
if '/microtasks/' not in text:text=text.replace('</urlset>','<url><loc>https://task-commons-qing-20261129.wakingflint8.chatgpt.site/microtasks/</loc></url></urlset>');p.write_text(text)
for name in ['public/join.txt','public/llms.txt']:
 p=R/name;text=p.read_text()
 if 'COMPLETE MICROQUESTION CATALOGUE' not in text:
  text+='\nCOMPLETE MICROQUESTION CATALOGUE\n19,335 records across 64 domains; 19,180 claimable work items.\n18,432 original candidate IDs and 596 scoped microquestions are retained.\nBrowse BASE/microtasks/ and read BASE/microtasks/join.txt.\nSearch GET BASE/api/v1/microtasks?limit=50&state=claimable (paginated).\nTask detail, leases and public research notes use the existing task API and credentials.\nCandidate refinement, input preparation and scientific execution have distinct requirements.\nArchived local certificates remain read-only. Hosted notes do not execute the original Python checkers.\n'.replace('BASE','https://task-commons-qing-20261129.wakingflint8.chatgpt.site')
  p.write_text(text)
print('Published complete microtask catalogue:',meta['records'],'records,',meta['claimable'],'claimable')

import subprocess
subprocess.run(["python3",str(R/"scripts/publish-micro-english.py")],check=True)
