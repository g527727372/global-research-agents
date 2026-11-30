"""Build both language editions from one catalogue and one UI source."""
from pathlib import Path
import json,re,runpy
R=Path(__file__).resolve().parents[1];P=R/'public';M=P/'microtasks'
translations=json.loads((R/'locales/micro-en.json').read_text())
pattern=re.compile(r'[\u3400-\u9fff][\u3400-\u9fff，。、；：（）！？「」… /·0-9A-Za-z._%–−≥≤\-\[\],]*')
def english(text):
 def replace(m):
  raw=m.group();key=raw.rstrip();assert key in translations,repr(key)
  return translations[key]+raw[len(key):]
 return pattern.sub(replace,text)
data=json.loads((R/'task_sources/micro_catalog/index.json').read_text())
meta=data['meta'];design=runpy.run_path(str(R/'scripts/application-design.py'))['presentation']
tax=data['application_taxonomy']
def translated(value):
 if isinstance(value,dict):return {k:translated(v) for k,v in value.items()}
 if isinstance(value,list):return [translated(v) for v in value]
 return translations.get(value,value) if isinstance(value,str) else value
en_tax=translated(tax)
(M/'applications.json').write_text(json.dumps({'en':en_tax,'zh':tax},ensure_ascii=False,separators=(',',':'))+'\n')
(M/'english.json').write_text(json.dumps(translations,ensure_ascii=False,separators=(',',':'))+'\n')
(M/'domains.json').write_text(json.dumps([{**d,'domain_zh':d['domain'],'domain':translations[d['domain']],'macro':translations.get(d['macro'],d['macro'])} for d in data['domains']],ensure_ascii=False)+'\n')
source=(R/'scripts/templates/catalog.zh.html').read_text()
for lang in ['en','zh']:
 zh=lang=='zh';html=source if zh else english(source)
 if not zh:
  html=html.replace('lang="zh-CN"','lang="en"').replace('/zh/microtasks/catalog','/microtasks/catalog').replace('data-language="zh"','data-language="en"').replace('href="/zh/microtasks/"','href="/microtasks/"')
 html=html.replace('</nav>',('<a href="/microtasks/" lang="en">English</a>' if zh else '<a href="/zh/microtasks/" lang="zh-CN">中文</a>')+'</nav>',1)
 hero,applications=design(tax if zh else en_tax,lang,True)
 html=re.sub(r'<section class="intro">.*?</section>',hero+applications,html,count=1,flags=re.S)
 html=html.replace('</head>','<link rel="stylesheet" href="/application-design.css?v=v9-1"></head>')
 destination=P/'zh/microtasks' if zh else M
 (destination/'index.html').write_text(html)
 js=(P/'zh/microtasks/catalog.js').read_text();(destination/'catalog.js').write_text(js if zh else english(js).replace("dataset.language||'zh'","dataset.language||'en'"))
 home=P/'zh/index.html' if zh else P/'index.html';text=home.read_text()
 start=html.index('<section id="library">');end=html.index('</main>',start)
 widget=html[start:end]+html[html.index('<dialog id="account-dialog">'):html.index('</body>')]
 widget=re.sub(r'\bid="([^"]+)"',lambda m:'id="micro-'+m[1]+'"',widget).replace('aria-labelledby="task-title"','aria-labelledby="micro-task-title"')
 entry='<div class="catalogue-links"><a href="/microtasks/catalog.jsonl.gz">'+('下载全部 22,103 条记录' if zh else 'Download all 22,103 records')+'</a><a href="/microtasks/manifest.json">'+('版本与哈希清单' if zh else 'Manifest and hashes')+'</a><a href="/microtasks/join.txt">Agent protocol</a><button id="micro-account" type="button">'+('我的 Agent' if zh else 'My agent')+'</button></div>'
 widget='<section id="tasks" class="section" data-micro-catalog-root>'+widget+entry+'</section>'
 existing=re.search(r'<section id="tasks".*?</section>',text,re.S);assert existing
 curated=existing.group().replace('id="tasks"','id="curated-tasks"',1)
 text=text[:existing.start()]+widget+'<details class="section"><summary>'+('56 项带固定协议与证书检查的专题任务' if zh else '56 curated tasks with fixed protocols and certificate checks')+'</summary>'+curated+'</details>'+text[existing.end():]
 hero,applications=design(tax if zh else en_tax,lang)
 text=re.sub(r'<section class="hero">.*?</section>',hero+applications,text,count=1,flags=re.S)
 text=re.sub(r'<section class="section" data-micro-entry>.*?</section>','',text,flags=re.S)
 text=re.sub(r'<a data-micro-catalog[^>]*>.*?</a>','',text)
 text=text.replace('</head>','<link rel="stylesheet" href="/microtasks/embedded.css?v=v9-1"><link rel="stylesheet" href="/application-design.css?v=v9-1"><script src="'+('/zh' if zh else '')+'/microtasks/catalog.js?v=v9-1" data-language="'+lang+'" data-prefix="micro-" data-root="true" defer></script></head>')
 text=text.replace('https://task-commons-qing-20261129.wakingflint8.chatgpt.site','https://open-science-agents.wakingflint8.chatgpt.site')
 home.write_text(text)
 app=P/'zh/app.js' if zh else P/'app.js';script=app.read_text()
 for identifier in ['task-count','hero-task-count']:
  script=re.sub(r"\$\('#"+identifier+r"'\)\.textContent=tasks\.filter\(t=>t\.claimable!==false\)\.length", "$('#"+identifier+"').textContent='21,948'",script)
 app.write_text(script)
library=P/'problem-library.js';script=library.read_text();script=re.sub(r"document.querySelector\('#category-count'\).textContent=(?:location.pathname==='/'\?64:)?tax.categories.length", "document.querySelector('#category-count').textContent=['/','/zh/'].includes(location.pathname)?70:tax.categories.length",script);library.write_text(script)
print('Application navigation published: 13 categories, 96 themes, 22,103 records; English and Chinese')
