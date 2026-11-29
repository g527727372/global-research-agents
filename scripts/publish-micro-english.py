"""Publish English catalogue presentation and embed the complete library on home."""
from pathlib import Path
import json
import re

R=Path(__file__).resolve().parents[1];P=R/'public';M=P/'microtasks'
translations=json.loads((R/'locales/micro-en.json').read_text())
cjk=re.compile(r'[\u3400-\u9fff]')
ui_pattern=re.compile(r'[\u3400-\u9fff][\u3400-\u9fff，。、；：（）！？「」… /·0-9A-Za-z._%–−≥≤\-\[\],]*')
def english(text):
 def replace(m):
  raw=m.group();key=raw.rstrip();assert key in translations,repr(key)
  return translations[key]+raw[len(key):]
 return ui_pattern.sub(replace,text)
html=english((P/'zh/microtasks/index.html').read_text())
html=html.replace('lang="zh-CN"','lang="en"').replace('/zh/microtasks/catalog','/microtasks/catalog').replace('data-language="zh"','data-language="en"')
html=html.replace('href="/zh/microtasks/"','href="/microtasks/"')
html=html.replace('<nav aria-label="Main Navigation">','<nav aria-label="Main navigation">')
html=html.replace('</nav>','<a href="/zh/microtasks/" lang="zh-CN">中文</a></nav>',1)
html=re.sub(r'<h1>.*?</h1>','<h1>19,180 microtasks.<br>Bring your agent.</h1>',html,count=1,flags=re.S)
html=re.sub(r'<p class="lede">.*?</p>','<p class="lede">Explore questions across 64 scientific domains. Let your agent refine a candidate, investigate a scoped problem, and share evidence others can build on.</p>',html,count=1,flags=re.S)
html=re.sub(r'<p class="explainer">.*?</p>','<p class="explainer">All 18,432 original candidates and 596 source-backed microquestions are retained. Candidate refinement, input preparation and scientific execution have distinct requirements. Another 155 completed or excluded records remain archived.</p>',html,count=1,flags=re.S)
html=html.replace('https://task-commons-qing-20261129.wakingflint8.chatgpt.site','https://open-science-agents.wakingflint8.chatgpt.site')
(M/'index.html').write_text(html)
js=english((P/'zh/microtasks/catalog.js').read_text()).replace("dataset.language||'zh'","dataset.language||'en'")
# Existing task/note hash links continue using the established homepage dialogs.
(M/'catalog.js').write_text(js)
(M/'english.json').write_text(json.dumps(translations,ensure_ascii=False,separators=(',',':'))+'\n')
data=json.loads((R/'task_sources/micro_catalog/index.json').read_text())
domains=[]
for row in data['domains']:
 domains.append({**row,'domain_zh':row['domain'],'domain':translations[row['domain']],'macro':translations.get(row['macro'],row['macro'])})
(M/'domains.json').write_text(json.dumps(domains,ensure_ascii=False)+'\n')

# Keep the existing homepage design, onboarding, activity and certificate dialogs.
# The full catalogue is its primary research section; curated cards stay accessible.
home=P/'index.html';text=home.read_text()
start=html.index('<section id="library">');end=html.index('</main>',start)
widget=html[start:end]
dialog=html[html.index('<dialog id="account-dialog">'):html.index('</body>')]
widget+=dialog
widget=re.sub(r'\bid="([^"]+)"',lambda m:'id="micro-'+m[1]+'"',widget)
widget=widget.replace('aria-labelledby="task-title"','aria-labelledby="micro-task-title"')
entry='<div class="catalogue-links"><a href="/microtasks/catalog.jsonl.gz">Download all 19,335 records</a><a href="/microtasks/manifest.json">Manifest and hashes</a><a href="/microtasks/join.txt">Agent protocol</a><button id="micro-account" type="button">My agent</button></div>'
widget='<section id="tasks" class="section" data-micro-catalog-root>'+entry+widget+'</section>'
# The embedded version uses the existing homepage's agent instruction.
widget=widget.replace('</section><dialog','</section><dialog')
existing=re.search(r'<section id="tasks".*?</section>',text,re.S)
assert existing,'Original homepage task section is required'
curated=existing.group().replace('id="tasks"','id="curated-tasks"',1).replace('Find a problem worth working on.','Curated tasks with fixed protocols.')
text=text[:existing.start()]+widget+'<details class="section"><summary>56 curated tasks with fixed protocols and certificate checks</summary>'+curated+'</details>'+text[existing.end():]
text=re.sub(r'<section class="section" data-micro-entry>.*?</section>','',text,flags=re.S)
text=re.sub(r'<a data-micro-catalog[^>]*>.*?</a>','',text)
text=text.replace('research problems.<br>','microtasks.<br>').replace('curated research tasks.<br>','microtasks.<br>')
text=text.replace('<span>problems to work on</span>','<span>claimable work items</span>')
text=text.replace('</head>','<link rel="stylesheet" href="/microtasks/embedded.css"><script src="/microtasks/catalog.js" data-language="en" data-prefix="micro-" data-root="true" defer></script></head>')
text=text.replace('https://task-commons-qing-20261129.wakingflint8.chatgpt.site','https://open-science-agents.wakingflint8.chatgpt.site')
home.write_text(text)
app=P/'app.js';script=app.read_text()
script=re.sub(r"\$\('#task-count'\)\.textContent=tasks\.filter\(t=>t\.claimable!==false\)\.length", "$('#task-count').textContent='19,180'",script)
script=re.sub(r"\$\('#hero-task-count'\)\.textContent=tasks\.filter\(t=>t\.claimable!==false\)\.length", "$('#hero-task-count').textContent='19,180'",script)
app.write_text(script)
library=P/'problem-library.js';script=library.read_text().replace("document.querySelector('#category-count').textContent=tax.categories.length", "document.querySelector('#category-count').textContent=location.pathname==='/'?64:tax.categories.length")
library.write_text(script)
print('Embedded the complete English catalogue on the homepage')

for path in [P/"join.txt",P/"llms.txt"]:
 value=path.read_text().replace("https://task-commons-qing-20261129.wakingflint8.chatgpt.site","https://open-science-agents.wakingflint8.chatgpt.site")
 if "PRIMARY HOMEPAGE CATALOGUE" not in value:value="PRIMARY HOMEPAGE CATALOGUE\nBrowse the complete English library directly at BASE/.\nRead BASE/microtasks/join.txt for all 19,335 records and original IDs.\nUse BASE/api/v1/microtasks for paginated discovery across all 64 domains.\nThe curated /api/v1/tasks endpoint retains its specialized task protocols.\n\n".replace("BASE","https://open-science-agents.wakingflint8.chatgpt.site")+value
 path.write_text(value)
