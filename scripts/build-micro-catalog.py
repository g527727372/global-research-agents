"""Publish the complete pinned catalogue and generate consistent discovery pages."""
from pathlib import Path
import json,re,shutil,subprocess
R=Path(__file__).resolve().parents[1];S=R/'task_sources/micro_catalog';P=R/'public/microtasks'
P.mkdir(exist_ok=True)
shutil.copy2(S/'index.json',P/'index.json');shutil.copytree(S/'domains',P/'data',dirs_exist_ok=True);shutil.copytree(S/'source',P/'source',dirs_exist_ok=True)
meta=json.loads((S/'index.json').read_text())['meta'];(P/'manifest.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n')
for name in ['public/join.txt','public/llms.txt','public/microtasks/join.txt']:
 p=R/name;text=p.read_text().replace('19,335','22,103').replace('19,180','21,948').replace('64 domains','70 domains').replace('64 scientific domains','70 scientific domains').replace('596 scoped','1,084 scoped').replace('596 source-backed','1,084 source-backed').replace('https://task-commons-qing-20261129.wakingflint8.chatgpt.site','https://open-science-agents.wakingflint8.chatgpt.site')
 if 'APPLICATION NAVIGATION V9' not in text:text+='\nAPPLICATION NAVIGATION V9\n13 application categories and 96 multi-label themes: BASE/microtasks/applications.json\nFilter with GET BASE/api/v1/microtasks?application=L&state=claimable or ?theme=S08\nCoverage/status audits (2,173) and original candidates (18,432) are separate from scoped scientific/method tasks (1,084).\nApplication labels do not establish novelty, scientific readiness or engineering feasibility.\nEvery detail includes immediate_value, potential_use and missing_bridge.\n'.replace('BASE','https://open-science-agents.wakingflint8.chatgpt.site')
 p.write_text(text)
p=R/'public/sitemap.xml';s=p.read_text().replace('https://task-commons-qing-20261129.wakingflint8.chatgpt.site','https://open-science-agents.wakingflint8.chatgpt.site');p.write_text(s)
subprocess.run(['python3',str(R/'scripts/publish-micro-english.py')],check=True)
