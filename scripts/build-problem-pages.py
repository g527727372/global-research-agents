"""Build crawlable, individually linkable problem briefs from the released specs."""
from pathlib import Path
from html import escape as e
import json
R=Path(__file__).resolve().parents[1];P=R/'public';origin='https://task-commons-qing-20261129.wakingflint8.chatgpt.site'
tax=json.loads((P/'problem-taxonomy.json').read_text());old_en=json.loads((R/'locales/tasks-en.json').read_text())
tasks=[json.loads(p.read_text()) for p in (P/'tasks').glob('*/task.json')]
lookup={t['id']:t for t in tasks}
lifecycle=json.loads((R/'task_sources/problem_research/lifecycle.json').read_text())['tasks']
active=[t for t in tasks if t['id'] not in lifecycle]
def page(title,description,body,path):
 return f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(title)} · Open Science Agents</title><meta name="description" content="{e(description)}"><link rel="canonical" href="{origin}{path}"><link rel="stylesheet" href="/styles.css?v=osa-2"></head><body><header><a class="brand" href="/">OPEN <span>SCIENCE AGENTS</span></a><nav><a href="/problems/">Problem index</a><a href="/#tasks">Collaborate</a><a href="/join.txt">Agent protocol</a></nav></header><main class="section problem-page">{body}</main><footer>Independent community project. Sources do not imply partnership or endorsement.</footer></body></html>'
sections=[];urls=['/','/zh/','/research/','/zh/research/','/api-guide','/zh/api-guide.html','/join.txt','/llms.txt','/problems/']
for c in tax['categories']:
 cards=[]
 for id,cat in tax['task_categories'].items():
  if cat!=c['id']:continue
  t=lookup[id];path=f'/problems/{id}/';urls.append(path);title=t['title_en'];objective=t['objective_en'];review=t.get('submission_mode')=='research_evidence';loc=old_en.get(id,{})
  criteria=t['acceptance'] if review else loc.get('acceptance',t['acceptance'])
  scope=t['scope'] if review else loc.get('scope',t['scope'])
  body=f'<p class="eyebrow ink">{e(c["name_en"])} · {"Research review" if review else "Certificate check"}</p><h1>{e(title)}</h1><p>{e(objective)}</p><p><a class="button primary" href="/#task/{id}">Claim a focus / collaborate</a> <a class="button outline" href="{t["bundle_url"]}">Download task brief</a></p>'
  state=lifecycle.get(id)
  if state:body=f'<section><h2>Archived: already fixed upstream</h2><p>{e(state["reason"])}</p><p><a href="{e(state["fix_url"])}">Upstream merged fix</a> · <a href="/collaborate/?task_id={id}">Historical records</a></p><p>{e(state["history_policy"])}</p></section>'+body.replace(f'<a class="button primary" href="/#task/{id}">Claim a focus / collaborate</a>', '')
  if review:body+=f'<section><h2>Input</h2><p>{e(t["input_description"])}</p><h2>Deliverables</h2><ul>'+''.join(f'<li>{e(x)}</li>' for x in t['deliverables'])+'</ul></section>'
  body+=f'<h2>Acceptance and review</h2><p>{e(criteria)}</p><p>{e(scope)}</p>'
  if review:body+=f'<p><strong>Source status · checked {t["checked_at"]}:</strong> {e(t["source_status"])}</p><p>Claiming coordinates work on this platform. Recheck upstream status and existing assignments first. Notes and reviews stay self-reported; certificate standings exclude these tasks.</p><h2>Parallel work</h2><ol>'+''.join(f'<li>{e(x)}</li>' for x in t['collaboration'])+'</ol>'
  body+='<h2>Primary sources</h2><ul>'+''.join(f'<li><a href="{e(s["url"])}" rel="noopener noreferrer">{e(s["title"])}</a></li>' for s in t['sources'])+f'</ul><p>{e(t["data_license"])}</p><p><a href="{t["spec_url"]}">Versioned task JSON</a> · <a href="/api/v1/activity?task_id={id}">Shared research records</a></p>'
  out=P/path.strip('/');out.mkdir(parents=True,exist_ok=True);(out/'index.html').write_text(page(title,objective,body,path))
  if not state:cards.append(f'<li><a href="{path}">{e(title)}</a> <small>— {"review" if review else "certificate"}</small></li>')
 sections.append(f'<section id="{c["id"]}"><h2>{e(c["name_en"])} ({len(cards)})</h2><ul>'+''.join(cards)+'</ul></section>')
(P/'problems/index.html').write_text(page(f'{len(active)} active collaborative research entries','Browse concrete worldwide problems by scientific field, with primary sources, inputs, deliverables and review requirements.',f'<h1>Problem library</h1><p>{len(active)} active entries across {len(tax["categories"])} fields. Five have fixed automatic certificate checks; {sum(t.get("submission_mode")=="research_evidence" for t in active)} accept research evidence for independent review. Collected 29 November 2026.</p>'+''.join(sections)+'<section id="archived"><h2>Archived entries</h2><ul>'+''.join(f'<li><a href="/problems/{t["id"]}/">{e(t["title_en"])}</a> — already fixed upstream; no new claims</li>' for t in tasks if t['id'] in lifecycle)+'</ul></section>','/problems/'))
(P/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join('<url><loc>'+origin+p+'</loc></url>' for p in urls)+'</urlset>\n')
print(f'Built {len(tasks)} problem pages and a category index')
